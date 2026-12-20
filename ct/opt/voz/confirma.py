"""Segunda checagem da palavra de ativacao, antes de acordar.

Os ultimos 2,5 s vao para o detector do 107 (rapido); se ele nao reconhecer, o Whisper diz se foi mesmo "Kronos".
O "Hey Quiron" vai direto para o Whisper; se ele nao entender nada ou nao responder, so vale um sinal forte do modelo.
No meio da resposta a conferencia tambem vale: sem ela, a propria voz da caixinha soava como a palavra e se interrompia.
Se os dois estiverem fora do ar, vale so a primeira deteccao. O audio nao e gravado em lugar nenhum.
"""
import collections, json, logging, os, re, socket, threading, time, unicodedata

log = logging.getLogger("confirma")
SERVIDOR = os.environ.get("VOZ_CONFIRMA", "192.168.3.107")
FORMATO = {"rate": 16000, "width": 2, "channels": 1}
JANELA = int(2.5 * 32000)
PALAVRA = re.compile(r"\b[ck]r[ao]n(os?|us|oz)\b")
QUIRON = re.compile(r"\b(h?e[iy]|rei|e ai)[\s,.!]*(k[iey]+[rdtl]|qui+r[ou])|\b(he|re)[iy]?k[iy]+r[ou]")
NAO_ENTENDEU = re.compile(r"^\W*$|comandos de voz da caixinha|despausar musica")   # sem fala clara, o Whisper repete a frase de dica


def _onde(chave, porta):
    """(servidor, porta) salvos em Ajustes > Conexoes > ia-local, ou o padrao."""
    try:
        with open("/etc/multimidia/conexoes.env", encoding="utf8") as f:
            m = re.search(rf"^{chave}=\w+://([^/:\s]+):(\d+)", f.read(), re.M)
        if m:
            return m.group(1), int(m.group(2))
    except OSError:
        pass
    return SERVIDOR, porta


def _limpa(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def e_kronos(texto):
    return bool(PALAVRA.search(_limpa(texto)))


def e_quiron(texto):
    t = _limpa(texto)
    return True if QUIRON.search(t) else None if NAO_ENTENDEU.search(t) else False     # None: em duvida


def _pergunta(porta, inicio, dados, pcm, prazo):
    onde = _onde({10400: "IA_PALAVRA", 10300: "IA_WHISPER"}.get(porta, "?"), porta)
    with socket.create_connection(onde, 1) as s:
        s.settimeout(prazo); f = s.makefile("rb")
        for tipo, d, p in ((inicio, dados, b""), ("audio-start", FORMATO, b""), ("audio-chunk", FORMATO, pcm), ("audio-stop", {}, b"")):
            b = json.dumps(d).encode()
            s.sendall(json.dumps({"type": tipo, "version": "1.5.4", "data_length": len(b), "payload_length": len(p)}).encode() + b"\n" + b + p)
        while True:
            h = json.loads(f.readline()); d = h.get("data") or {}
            if h.get("data_length"):
                d.update(json.loads(f.read(h["data_length"])))
            if h.get("payload_length"):
                f.read(h["payload_length"])
            if h["type"] in ("detection", "not-detected", "transcript"):
                return h["type"], d


class Confirma:
    def __init__(self):
        self.som, self.tam = collections.deque(), 0
        self.espera = None      # (palavra, deteccao) em conferencia
        self.depois, self.veredito = [], None
        self.notas, self.desde, self.dado, self.falando = [], 0.0, 0.0, False

    def ouve(self, limpo, a, b):
        """Guarda os ultimos segundos e, durante a conferencia, o que a pessoa continuou falando."""
        self.som.append(limpo); self.tam += len(limpo)
        while self.tam - len(self.som[0]) >= JANELA:
            self.tam -= len(self.som.popleft())
        if self.espera:
            self.depois.append((a, b))
            if time.monotonic() - self.desde > 8 or (self.veredito is not None and time.monotonic() - self.dado > 1):
                self.espera, self.depois, self.veredito = None, [], None      # passou da hora: nao acorda atrasado

    def pede(self, palavra, deteccao, falando=False):
        nota = getattr(deteccao, "score", 0) or 0
        if self.espera:
            if self.espera[0] is palavra:
                self.notas.append(nota)
            return
        self.notas, self.desde, self.falando = [nota], time.monotonic(), falando
        self.espera, self.depois, self.veredito = (palavra, deteccao), [], None
        nome = getattr(deteccao, "wake_word_id", "Kronos")
        nome = "quiron" if "quiron" in _limpa(nome) else nome
        if nome != "quiron" and "kronos" not in nome.lower():    # a segunda checagem so conhece essas duas: as outras acordam direto
            log.info("ativacao sem segunda checagem (%s, nota %.2f)", nome, getattr(deteccao, "score", 0) or 0)
            self.veredito, self.dado = True, time.monotonic()
            return
        threading.Thread(target=self._confere, args=(b"".join(self.som), getattr(deteccao, "score", 0), nome == "quiron"), daemon=True).start()

    def _confere(self, pcm, nota, quiron=False):
        t, ok, quem = time.time(), None, "ninguem respondeu"
        try:
            if not quiron and _pergunta(10400, "detect", {"names": ["kronos"]}, bytes(32000) + pcm + bytes(8000), 1)[0] == "detection":
                ok, quem = True, "detector"
        except (OSError, ValueError) as e:
            log.warning("detector: %s", e)
        if ok is None:
            try:
                ok = (e_quiron if quiron else e_kronos)(_pergunta(10300, "transcribe", {"language": "pt"}, pcm, 3)[1].get("text", "")); quem = "whisper"
            except (OSError, ValueError) as e:
                log.warning("whisper: %s", e)
        if ok is None and (quiron or self.falando):
            time.sleep(max(0, t + .7 - time.time()))       # espera o resto da palavra passar pelo modelo
            ok = len(self.notas) >= 3 and max(self.notas) >= (.995 if quiron else .85); quem += ", em duvida"
        ok = True if ok is None else ok
        log.info("ativacao %s%s (%s, nota %.2f, maior %.3f em %d, %.2f s)", "confirmada" if ok else "descartada",
                 " durante a fala" if self.falando else "", quem, nota or 0, max(self.notas), len(self.notas), time.time() - t)
        self.dado, self.veredito = time.monotonic(), ok

    def resolve(self, pipeline):
        """Chamado a cada bloco de audio: acorda se a palavra foi confirmada e entrega o que foi dito no meio-tempo."""
        if not self.espera or self.veredito is None:
            return
        (palavra, deteccao), ok, resto = self.espera, self.veredito, self.depois
        self.espera, self.depois, self.veredito = None, [], None
        if ok and pipeline.falando:
            pipeline.interrompe()
        elif pipeline.active:
            ok = False
        if ok:
            pipeline.wakeup(palavra, deteccao)
            for a, b in resto:
                pipeline.handle_audio(a, b)
