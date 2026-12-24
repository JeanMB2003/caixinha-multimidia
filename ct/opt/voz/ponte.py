#!/usr/bin/env python3
"""Ponte da voz: pausa a musica (MPD) e abaixa os outros sons quando a palavra e detectada, e devolve tudo depois.

Escuta os eventos do linux-voice-assistant (porta local 6055) e publica o estado para a telinha em /run/voz/estado.json.
"""
import asyncio, json, logging, os, re, subprocess, sys, time
from pathlib import Path
import websockets
import ritmo

URL = os.environ.get("VOZ_URL", "ws://127.0.0.1:6055/")
MPD = ("127.0.0.1", 6600)
DIR = Path(os.environ.get("RUNTIME_DIRECTORY", "/run/voz"))
QUIRON, QUEM = os.environ.get("QUIRON_PASTA", "/opt/quiron"), Path(os.environ.get("QUIRON_QUEM", "/var/lib/quiron/quem.json"))
ESTADO, ABAIXADOS = DIR / "estado.json", DIR / "abaixados.json"
POSICAO, DESCARTE = DIR / "posicao.json", DIR / "descarte.json"
AGORA = Path(os.environ.get("VOZ_AGORA", "/run/quiron-voz/agora.json"))      # o Quiron conta a etapa, o que ja ouviu e por que acabou (satelite.py)
LER = 4             # segundos para ler um aviso de erro
ESPERA = 0.8        # silencio antes de retomar (a conversa pode continuar)
LIMITE = 180        # se o programa travar no meio, a musica volta sozinha
NIVEL = 0.25        # volume dos outros sons durante a conversa
ATIVOS = {"wake_word_detected": "ouvindo", "listening": "ouvindo", "thinking": "pensando", "tts_speaking": "respondendo"}
# "pausa a musica": ela ja esta pausada por nos, entao so nao retomamos
PARAR = re.compile(r"\b(paus\w+|par[ae]r?|deslig\w+|silenci\w+)\b.*\b(m[uú]sica|som|r[aá]dio|caixinha|tocar|player)\b|^\W*(pausa|pause|pausar|silêncio)\W*$", re.I)
log = logging.getLogger("ponte")


async def mpd(*cmds):
    r, w = await asyncio.wait_for(asyncio.open_connection(*MPD), 2)
    try:
        await asyncio.wait_for(r.readline(), 2)
        d = {}
        for c in cmds:
            w.write((c + "\n").encode())
            while True:
                l = (await asyncio.wait_for(r.readline(), 2)).decode(errors="replace").rstrip("\n")
                if not l or l.startswith("OK"):
                    break
                if l.startswith("ACK"):
                    raise RuntimeError(l)
                k, _, v = l.partition(": ")
                d[k] = v
        return d
    finally:
        w.close()


def _pactl(*a):
    return subprocess.run(["pactl", *a], capture_output=True, text=True, timeout=3).stdout


# a propria voz (mpv do assistente) e a musica (o MPD e pausado, nao abaixado)
NUNCA = {"mpv", "linux_voice_assistant", "Music Player Daemon"}


def _sons():
    r = []
    for s in json.loads(_pactl("-f", "json", "list", "sink-inputs") or "[]"):
        nome = s.get("properties", {}).get("application.name", "")
        vol = max((c["value"] for c in s.get("volume", {}).values()), default=0)
        r.append({"id": str(s["index"]), "nome": nome, "vol": vol, "parado": bool(s.get("corked"))})
    return r


def abaixa():
    sobras = json.loads(ABAIXADOS.read_text() or "[]") if ABAIXADOS.exists() else []
    alvos = [s for s in _sons() if s["nome"] and s["vol"] and not s["parado"] and not any(n in s["nome"] for n in NUNCA)]
    nomes = {s["nome"]: s["vol"] for s in sobras}
    for s in alvos:
        s["vol"] = nomes.get(s["nome"], s["vol"])
    ABAIXADOS.write_text(json.dumps(alvos + [s for s in sobras if s["nome"] not in {a["nome"] for a in alvos}]))
    for s in alvos:
        _pactl("set-sink-input-volume", s["id"], str(int(s["vol"] * NIVEL)))


def levanta():
    """Devolve os volumes. Um som que acabou no meio fica anotado: o sistema lembra o volume baixo por programa,
    entao ele e corrigido assim que esse programa tocar de novo. Devolve True se ainda falta algum."""
    if not ABAIXADOS.exists():
        return False
    agora, faltam = _sons(), []
    for a in json.loads(ABAIXADOS.read_text() or "[]"):
        alvo = [s for s in agora if s["id"] == a["id"]] or [s for s in agora if s["nome"] == a["nome"]]
        for s in alvo:
            _pactl("set-sink-input-volume", s["id"], str(a["vol"]))
        if not alvo:
            faltam.append(a)
    if faltam:
        ABAIXADOS.write_text(json.dumps(faltam))
    else:
        ABAIXADOS.unlink()
    return bool(faltam)


def _novo(arq, desde):
    """O conteudo de um recado escrito depois de "desde", ou None."""
    try:
        d = json.loads(arq.read_text(encoding="utf8"))
        return d if d["em"] > desde else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def tocando():
    """Endereco do ultimo audio que o programa de voz tocou (continua la depois que a fala acaba)."""
    try:
        return json.loads(POSICAO.read_text()).get("url", "")
    except (OSError, ValueError):
        return ""


def _nome():
    """Como ele se chama, para a faixa daqui, a telinha e o Windows. Sem o Quiron instalado, ou com defeito nele, a ponte segue."""
    try:
        if QUIRON not in sys.path:
            sys.path.append(QUIRON)
        import chamado
        return chamado.nome(json.loads(QUEM.read_text(encoding="utf8")) if QUEM.exists() else {})
    except Exception as e:
        log.warning("nome: %s", type(e).__name__)
        return "Quíron"


class Ponte:
    def __init__(self):
        self.vez, self.conta = 0, None
        self.musica = None      # songid que nos pausamos
        self.ativa = False
        self.volta = None
        self.antiga = ""        # audio da resposta anterior: nao serve para medir a nova
        self.dados = {"estado": "parado", "fala": "", "resposta": ""}      # e mais: etapa, aviso {titulo, texto, leve}, cartao {tipo, ...}
        self.lido = time.time()      # recados ate aqui ja foram vistos
        self.trava = asyncio.Lock()

    def publica(self, **k):
        self.dados.update(k, em=time.time(), nome=_nome())
        t = ESTADO.with_suffix(".tmp")
        t.write_text(json.dumps(self.dados, ensure_ascii=False))
        t.replace(ESTADO)

    async def comeca(self):
        self.agenda(LIMITE)
        if self.ativa:
            return
        self.ativa = True
        async with self.trava:
            try:
                d = await mpd("status")
                if d.get("state") == "play":
                    await mpd("pause 1")
                    self.musica = d.get("songid")
                    log.info("musica pausada")
            except Exception as e:
                log.warning("MPD: %s", e)
            try:
                await asyncio.to_thread(abaixa)
            except Exception as e:
                log.warning("volume dos outros sons: %s", e)

    def agenda(self, s):
        if self.volta:
            self.volta.cancel()
        self.volta = asyncio.create_task(self._termina(s))

    async def _termina(self, s):
        await asyncio.sleep(s)
        self.volta = None
        async with self.trava:
            musica, self.musica, self.ativa = self.musica, None, False
            try:
                await asyncio.to_thread(levanta)
            except Exception as e:
                log.warning("volume dos outros sons: %s", e)
            if musica:
                try:
                    d = await mpd("status")
                    # se a conversa trocou ou parou a musica, nao mexe
                    if d.get("state") == "pause" and d.get("songid") == musica:
                        await mpd("pause 0")
                        log.info("musica retomada")
                except Exception as e:
                    log.warning("MPD: %s", e)
        self.publica(estado="parado", etapa="", aviso=None)

    async def _ritmo(self, palavras, vez):
        """Troca o ritmo estimado pelo medido no audio, assim que ele estiver todo gerado."""
        try:
            for _ in range(150):
                if vez != self.vez:
                    return
                url = tocando()
                if "/tts_proxy/" in url and url != self.antiga:
                    break
                await asyncio.sleep(.1)
            else:
                return
            t0 = time.time()
            x = await asyncio.to_thread(ritmo.decodifica, url, str(DIR / f"fala{vez}.wav"))
            t = await asyncio.to_thread(ritmo.tempos, palavras, x)
            if vez == self.vez and len(t) == len(palavras):
                self.publica(tempos=t)
                log.info("ritmo medido: %d palavras, %.1f s de fala, pronto em %.1f s", len(t), len(x) / 16000, time.time() - t0)
        except Exception as e:
            log.warning("ritmo: %s", e)

    def recado(self):
        """Mostra o que o Quiron contou entre um evento e outro. Nunca abre a tela nem muda o estado: so completa."""
        d = _novo(AGORA, self.lido)
        if not d or not self.ativa:
            return
        self.lido = d["em"]
        if d.get("etapa") == "fim":
            self.publica(aviso={"titulo": d.get("titulo", ""), "texto": d.get("texto", ""), "leve": bool(d.get("leve"))})
        elif d.get("etapa") == "responde":
            self.publica(cartao=d.get("cartao"))      # o que aparece em cima da fala: previsao, paginas (pedido.py)
        elif self.dados["estado"] in ("ouvindo", "pensando"):
            self.publica(etapa=d.get("etapa", ""), **({"fala": d["fala"]} if d.get("fala") and self.dados["estado"] == "ouvindo" else {}))

    async def evento(self, nome, dados):
        if nome == "idle" and self.dados["estado"] == "ouvindo" and _novo(DESCARTE, time.time() - 2):
            DESCARTE.unlink(missing_ok=True)      # abriu com o nome, e a segunda conferencia negou: diz, sem som
            self.publica(estado="erro", aviso={"titulo": "Achei que era comigo", "texto": "Se era, chame de novo.", "leve": True})
            return self.agenda(2)
        if nome == "idle" and self.dados["estado"] == "ouvindo":
            self.recado()
            if (self.dados.get("aviso") or {}).get("leve"):      # ele perguntou e ninguem respondeu
                self.publica(estado="erro")
                return self.agenda(2)
        if nome in ATIVOS:
            self.dados.update(etapa="", aviso=None)
            if nome == "wake_word_detected":
                self.vez += 1
                self.dados.update(fala="", resposta="", tempos=[], cartao=None)
            elif nome in ("listening", "thinking"):     # conversa que continua: some o texto da vez anterior
                self.antiga = tocando()
                self.dados.update(resposta="", tempos=[], antiga=self.antiga, **({"fala": "", "cartao": None} if nome == "listening" else {}))
            self.publica(estado=ATIVOS[nome])
            await self.comeca()
        elif nome == "stt_text":
            self.publica(fala=dados.get("text", ""))
            if PARAR.search(dados.get("text", "")):
                self.musica = None
        elif nome == "tts_text":
            t = ritmo.limpa(dados.get("text", "")); self.vez += 1
            self.publica(resposta=t, tempos=ritmo.estimado(t.split()))
            self.conta = asyncio.create_task(self._ritmo(t.split(), self.vez))
        elif nome == "pipeline_error":
            self.recado()
            self.publica(estado="erro")
            if self.ativa:
                self.agenda(LER)
        elif nome in ("idle", "disconnected") and self.ativa and self.dados["estado"] != "erro":
            self.agenda(ESPERA)


async def principal():
    DIR.mkdir(exist_ok=True)
    await asyncio.to_thread(levanta)    # sobra de uma queda anterior
    p = Ponte()
    p.publica()

    async def sobras():
        while True:
            await asyncio.sleep(2)
            if not p.ativa and ABAIXADOS.exists():
                async with p.trava:
                    if not p.ativa:
                        try:
                            await asyncio.to_thread(levanta)
                        except Exception as e:
                            log.warning("volume dos outros sons: %s", e)
    vigia = asyncio.create_task(sobras())  # noqa: F841

    async def recados():
        while True:
            await asyncio.sleep(.15)
            if p.ativa:
                try:
                    p.recado()
                except OSError as e:
                    log.warning("recado: %s", e)
    le = asyncio.create_task(recados())  # noqa: F841
    while True:
        try:
            async with websockets.connect(URL) as ws:
                log.info("ligada ao programa de voz")
                async for m in ws:
                    d = json.loads(m)
                    await p.evento(d.get("event"), d.get("data") or {})
        except (OSError, websockets.WebSocketException) as e:
            log.debug("sem ligacao: %s", e)
        if p.ativa:
            p.agenda(ESPERA)
        await asyncio.sleep(2)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    asyncio.run(principal())
