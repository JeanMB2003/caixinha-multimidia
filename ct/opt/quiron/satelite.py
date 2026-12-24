#!/usr/bin/env python3
"""Ocupa o lugar do Home Assistant diante do programa de voz da caixinha (linux-voice-assistant, porta 6053), sem mudar nada nele.
No programa de voz, quem liga por ultimo conduz a conversa. Quando este servico para ou cai, a voz volta sozinha para o Home Assistant.
Roda com o Python do programa de voz (/opt/voz/lva/.venv), que ja tem as bibliotecas. Sem QUIRON_AGE=1, so ensaia: responde, mas nao aciona nada."""
import asyncio
import itertools
import json
import os
import re
import socket
import sys
import time
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import websockets.asyncio.client as ws  # noqa: E402
from websockets.exceptions import WebSocketException  # noqa: E402
from aioesphomeapi import APIClient, APIConnectionError  # noqa: E402
from aioesphomeapi.model import VoiceAssistantEventType as T  # noqa: E402
import ajustes_voz  # noqa: E402
import continua_ia  # noqa: E402
import convite  # noqa: E402
import lugares  # noqa: E402
import regras  # noqa: E402
import saudacao  # noqa: E402
import wyoming  # noqa: E402
from fim_de_fala import FimDeFala  # noqa: E402
from texto import palavras, parece, plano  # noqa: E402

sys.path.append("/opt/voz")
try:
    from encerra import encerra, repete_dicas      # "tchau", "esquece": o programa de voz encerra sozinho e nao espera resposta
except ImportError:
    def encerra(_t):
        return False
    repete_dicas = encerra

PASTA = os.path.join(os.environ.get("RUNTIME_DIRECTORY", "/run/quiron-voz"), "tts_proxy")      # a ponte da voz so mede a fala em enderecos com esse nome
SEM_AUDIO, LIMITE = 5, 25      # o som fica retido ate a segunda checagem do nome (3 s, no pior caso)
AGORA = os.path.join(os.path.dirname(PASTA), "agora.json")      # o que a tela mostra entre um evento e outro do programa de voz (quem le e /opt/voz/ponte.py)
TRECHO, TRECHOS = 4, 5      # sem pausa nenhuma, escreve o que ja ouviu a cada 4 s; no maximo 5 transcricoes de rascunho por conversa
ABERTA = 20      # voltas quando a pessoa pediu para ele nao fechar; calada, ele fecha como sempre
CONVERSA = 8      # ele perguntou, a pessoa responde sem chamar de novo. Tantas vezes seguidas, no maximo: a TV nao pode conversar com ele a tarde toda
PRIMEIRO = 2.5      # o primeiro rascunho vem antes: com musica ou TV nao ha pausa que o chame
MESMO, IGUAL = 1.5, 3      # o texto nao mudou depois de mais tanto de som: a pessoa acabou, e o que sobra e musica ou TV. O primeiro vale para pedido que ja esta completo
DUVIDA = 250      # 2,5 s de espera depois de uma fala curta que pode ser so o nome mal ouvido; se nada mais vier, responde a ela
PERTO = "Chame de novo e fale mais perto."
PORQUE = {"nada": ("Não ouvi nada", PERTO), "nome": ("Só ouvi o meu nome", "Chame de novo e diga o que você quer."), "confuso": ("Não entendi", PERTO),
          "mic": ("O microfone parou", "Veja se ele não está no mudo."), "demorou": ("Demorou demais", "Tente de novo daqui a pouco."),
          "ia": ("A IA está fora do ar", "Tente de novo daqui a pouco."), "defeito": ("Algo deu errado", "Tente de novo daqui a pouco.")}
AVISOS = os.environ.get("QUIRON_LVA_AVISOS", "ws://127.0.0.1:6055/")


def endereco():
    """QUIRON_LVA=endereco:porta, ou "auto": o programa de voz atende no endereco da placa de rede, nao no 127.0.0.1.
    Sem ela nao liga: rodar este arquivo por engano tomaria a voz do Home Assistant."""
    v = os.environ.get("QUIRON_LVA")
    if not v:
        sys.exit("falta QUIRON_LVA")
    if v != "auto":
        h, p = v.rsplit(":", 1)
        return h, int(p)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(lugares.hub())      # UDP: nada e enviado, so diz por qual endereco sairia
        return s.getsockname()[0], 6053


def mostra(**k):
    """Conta para a tela a etapa, o que ja foi ouvido ou por que acabou. Falhar aqui nunca atrapalha a conversa."""
    try:
        with open(AGORA + ".novo", "w", encoding="utf8") as f:
            json.dump({"em": time.time(), **k}, f, ensure_ascii=False)
        os.replace(AGORA + ".novo", AGORA)
    except OSError as e:
        print("tela", type(e).__name__, flush=True)


async def pede(texto, ouvir, ensaio):
    """Manda o texto ao servico Quiron e espera o pedido terminar."""
    procura = False
    r, w = await asyncio.open_unix_connection(lugares.SOQUETE, limit=1 << 21)
    try:
        marca = os.urandom(6).hex()
        w.write((json.dumps({"faz": "pede", "texto": texto, "ensaio": ensaio, "marca": marca, "ouvir": ouvir, "origem": "microfone"}) + "\n").encode())
        await w.drain()
        while l := await r.readline():
            for p in json.loads(l)["estado"]["pedidos"]:
                if p.get("marca") == marca and p["fase"] == "pronto":
                    return p
                if p.get("marca") == marca and p.get("procurando") and not procura:
                    procura = True; mostra(etapa="procurando")
        raise OSError("o servico fechou")
    finally:
        w.close()


NOME_TORTO = re.compile(r"(?:(?:e ai|h?e[iy]|rei|pei|ok) )+(?:k\w+|qui[rdt]\w*|guido|guilherme|tito)")      # como o Whisper escreve "Hey Quiron": Hey kiddo, Ei Kido, Hey Kittle, Hey Keto, Rei Guido


def so_o_nome(texto):
    """Vazio, ou so "Hey Quiron" (inteiro ou o restinho): a pessoa ainda vai pedir."""
    return bool(NOME_TORTO.fullmatch(" ".join(palavras(texto)))) or all(p in ("hey", "hei", "ei", "oi", "e", "a", "o", "ok") or max(parece(p, n) for n in ("quiron", "kiron", "quirum", "kirum", "kronos")) >= .75 for p in palavras(texto))


def conhece(texto):
    """Um pedido completo, que a casa entende sem a IA."""
    return regras.entende(texto, []) is not None


def resto_do_nome(texto):
    """Fala curta colada na ativacao que talvez seja so o nome: sozinho, ele as vezes vira "Eu quero" na transcricao. "Ola, tudo bem?" ja e conversa."""
    return so_o_nome(texto) or not (encerra(texto) or conhece(texto) or len(palavras(texto)) >= 3 or saudacao.CUMPRIMENTA.search(plano(texto)))


class Rodada:
    def __init__(self):
        self.fim, self.ouvindo, self.audio = FimDeFala(), True, time.monotonic()
        self.tarefas, self.antes, self.espia, self.avisou, self.texto, self.curta = [], b"", None, False, None, ""      # curta: por que a fala curta nao valeu
        self.rascunho, self.vez, self.vozes, self.ate, self.quantos = None, 0, (0, 0), 0, 0      # rascunho: tarefa que transcreve o que ja foi dito. vozes: de que fala ele e (vez) e quanta voz tem. ate: em que quadro foi feito
        self.seguiu = False
        self.duvida, self.visto = "", ("", 0, False)      # duvida: fala curta que pode ser so o nome. visto: (texto, quanto som tinha, se e pedido completo) de quando o texto mudou pela ultima vez
        self.colada, self.inicio, self.guardado = False, 0, 0      # inicio: quando chegou o primeiro som. guardado: quadros que chegaram de uma vez, ditos durante a conferencia do nome


class Satelite:
    def __init__(self, cli, ensaio):
        self.cli, self.ensaio, self.r, self.conta, self.perguntou = cli, ensaio, None, itertools.count(), False

        self.fica = False      # "continue falando comigo": vale ate ela se calar, se despedir ou chamar de novo
        self.seguidas, self.perdido, self.ate = 0, False, 0      # seguidas: voltas de conversa sem chamar. perdido: a ultima resposta foi "Não entendi". ate: quando a pergunta dele deixa de valer

    def diz(self, tipo, **dados):
        self.cli.send_voice_assistant_event(tipo, dados)

    async def comeca(self, _conversa, _marcas, _ajustes, _palavra):
        self._larga()
        r = self.r = Rodada()
        r.seguiu = self.perguntou and time.monotonic() < self.ate      # continuacao, e nao um chamado novo
        if not r.seguiu:
            self.perguntou, self.seguidas, self.perdido, self.fica = False, 0, False, False
        mostra(etapa="ouvindo")
        self.diz(T.VOICE_ASSISTANT_RUN_START)
        self.diz(T.VOICE_ASSISTANT_STT_START)
        r.tarefas.append(asyncio.create_task(self._vigia(r)))
        return 0      # o audio vem pela mesma ligacao

    async def som(self, dados, _dados2=None):
        r = self.r
        if not r or not r.ouvindo:
            return
        r.audio = time.monotonic()
        r.inicio = r.inicio or r.audio
        if r.audio - r.inicio < .15:
            r.guardado += len(dados) // 320
        o = r.fim.ouve(bytes(dados))
        if o == "comecou":
            if not r.avisou:
                r.avisou = True
                self.diz(T.VOICE_ASSISTANT_STT_VAD_START)
        elif o == "pausa":
            self._rascunha(r)
        elif o == "acabou" and r.fim.curta() and not r.antes:
            # fala curta: confere o que foi dito sem parar de ouvir. Se era so o nome, segue esperando o pedido
            vozes = r.vez, r.fim.vozes
            r.antes, r.colada = r.fim.audio(), r.guardado > 40 and r.fim.desde < r.guardado and not self.perguntou
            r.fim.continua(); r.vez += 1; r.ate = 0
            r.espia = asyncio.create_task(self._espia(r, vozes))
            r.tarefas.append(r.espia)
        elif o:
            self._parou(r, o == "acabou" or bool(r.antes))
        elif r.fim.comecou and r.fim.n - max(r.ate, r.fim.ini) > (MESMO if r.visto[2] else TRECHO if r.quantos else PRIMEIRO) * 100:
            self._rascunha(r)

    def _rascunha(self, r):
        """Vai escrevendo o que a pessoa diz. Se ela nao falar mais nada, este mesmo texto e o final: a resposta sai antes."""
        if r.quantos >= TRECHOS or r.rascunho and not r.rascunho.done():
            return
        r.quantos += 1; r.vozes, r.ate = (r.vez, r.fim.vozes), r.fim.n
        r.rascunho = asyncio.create_task(self._escreve(r, r.antes + r.fim.audio()))
        r.tarefas.append(r.rascunho)

    async def _escreve(self, r, pcm):
        try:
            texto = await asyncio.to_thread(wyoming.transcreve, pcm)
        except (OSError, ValueError):
            return None
        if r is self.r and r.ouvindo and texto and not repete_dicas(texto) and not so_o_nome(texto) and not encerra(texto):
            mostra(etapa="ouvindo", fala=texto)
            self._repetiu(r, texto, len(pcm) / 32000)
        return texto

    def _repetiu(self, r, texto, tem):
        """Mais som e nenhuma palavra nova: nao espera a musica ou a TV se calar."""
        antes, tinha, completo = r.visto
        if palavras(texto) != palavras(antes):
            r.visto = texto, tem, conhece(texto)
        elif tem - tinha >= (MESMO if completo else IGUAL) - .1:
            print(f"fim: o texto parou de mudar ({tem - tinha:.1f} s)", flush=True)
            r.texto = texto
            self._parou(r, True)

    async def _ouvido(self, r, vozes, pcm):
        """O texto do que foi dito: o do rascunho, se depois dele ninguem falou mais nada."""
        if r.rascunho and vozes[0] == r.vozes[0] and vozes[1] - r.vozes[1] <= 5:
            t = await r.rascunho
            if t is not None:
                return t
        return await asyncio.to_thread(wyoming.transcreve, pcm)

    async def _espia(self, r, vozes):
        try:
            texto = await self._ouvido(r, vozes, r.antes)
        except (OSError, ValueError):
            texto = None      # _conversa tenta de novo e, se for o caso, diz que nao conseguiu
        if r is not self.r or not r.ouvindo:
            return
        if texto is not None and (resto_do_nome if r.colada else so_o_nome)(texto):
            r.antes = b""
            r.curta = "nome" if palavras(texto) else "confuso"
            if not so_o_nome(texto):
                r.duvida, r.fim.espera = texto, DUVIDA
        elif r.fim.comecou:
            if texto:
                r.visto = texto, len(r.antes) / 32000, conhece(texto)
        else:      # se ja voltou a falar, o comeco fica guardado e vai junto
            r.texto = texto
            self._parou(r, True)

    def _parou(self, r, falou):
        r.ouvindo = False
        if not falou and r.duvida:      # nada mais veio: era a fala, e nao o nome
            r.texto, falou = r.duvida, True
        if r.espia and r.espia is not asyncio.current_task():
            r.espia.cancel()
        self.diz(T.VOICE_ASSISTANT_STT_VAD_END)
        if falou:
            mostra(etapa="entendendo")
            r.tarefas.append(asyncio.create_task(self._responde(r)))
        else:
            porque = "mic" if time.monotonic() - r.audio > SEM_AUDIO else r.curta or "nada"
            if r.seguiu and porque == "nada":      # ele perguntou e a pessoa nao quis responder: fecha sem som de erro
                mostra(etapa="fim", titulo="Fico por aqui", texto="Se precisar, é só chamar.", leve=True)
                porque = ""
            self._acaba(r, porque)

    async def _vigia(self, r):
        """O microfone foi desligado no meio: o audio para de chegar e a conversa nao pode ficar aberta."""
        while r is self.r and r.ouvindo:
            await asyncio.sleep(.5)
            if r.ouvindo and time.monotonic() - r.audio > SEM_AUDIO:
                self._parou(r, r.fim.comecou or bool(r.antes))

    def _acaba(self, r, porque=""):
        """porque: chave de PORQUE. A conversa nunca acaba sem resposta e sem dizer o motivo."""
        if r is self.r:
            self.r = None
            if porque:
                print("fim:", porque, flush=True)
                mostra(etapa="fim", titulo=PORQUE[porque][0], texto=PORQUE[porque][1])
                self.diz(T.VOICE_ASSISTANT_ERROR, code=porque, message=PORQUE[porque][0])
            self.diz(T.VOICE_ASSISTANT_RUN_END)

    def _larga(self):
        r, self.r = self.r, None
        if r:
            r.ouvindo = False
            for t in r.tarefas:
                if t is not asyncio.current_task():
                    t.cancel()

    async def para(self, abortou):
        """A pessoa mandou parar, ou chamou de novo por cima."""
        if abortou and self.r:
            self._larga()
            self.diz(T.VOICE_ASSISTANT_RUN_END)

    async def _responde(self, r):
        porque = ""
        try:
            porque = await asyncio.wait_for(self._conversa(r), LIMITE)
        except asyncio.TimeoutError:
            porque = "demorou"
        except Exception as e:      # nunca deixa o programa de voz esperando
            print("conversa", type(e).__name__, flush=True)
            porque = "ia" if isinstance(e, OSError) else "defeito"
        finally:
            self._acaba(r, porque)

    async def _conversa(self, r):
        ini = time.monotonic()
        try:
            texto = r.texto if r.texto is not None else await self._ouvido(r, (r.vez, r.fim.vozes), r.antes + (r.fim.audio() if r.fim.comecou else b""))
        except (OSError, ValueError) as e:
            print("ouvir", type(e).__name__, flush=True)
            return await self._fala("Não consegui ouvir: a transcrição está fora do ar.") or ""
        self.perguntou = False
        ouvir = round((time.monotonic() - ini) * 1000)
        if repete_dicas(texto):
            texto = ""
        self.diz(T.VOICE_ASSISTANT_STT_END, text=texto)
        if encerra(texto):
            return ""      # "tchau": quem encerrou foi a pessoa
        mudo = so_o_nome(texto)
        if mudo and (not r.seguiu or self.perdido):
            return "nome" if palavras(texto) else "confuso"
        self.diz(T.VOICE_ASSISTANT_INTENT_START)
        pedido, pediu = convite.fica(texto)
        self.fica = self.fica or pediu
        try:
            p = {"resposta": "Não entendi. Pode repetir?", "texto": texto} if mudo else await pede(pedido, ouvir, self.ensaio) if palavras(pedido) else {"resposta": "Combinado, continuo te ouvindo.", "texto": texto}
        except (OSError, ValueError, KeyError) as e:
            print("pedir", type(e).__name__, flush=True)
            p = {"resposta": "O Quíron não está rodando."}
        # o texto inteiro, com o "não fecha": o servico recebeu sem essa parte
        livre = None if mudo or self.fica or p.get("pergunta") else await asyncio.to_thread(continua_ia.decide, {**p, "texto": texto})
        self.perguntou = self._continua(p, livre)
        if p.get("cartao"):
            mostra(etapa="responde", cartao=p["cartao"])
        self.diz(T.VOICE_ASSISTANT_INTENT_END, continue_conversation="1" if self.perguntou else "0")
        await self._fala(p["resposta"])
        return ""

    def _continua(self, p, livre=None):
        """livre: a pessoa ainda vai falar? (continua_ia.py). Ouve a resposta sem precisar chamar de novo."""
        livre, perdido = convite.segue(p) if livre is None else livre, p["resposta"].startswith("Não entendi")
        if p.get("pergunta"):      # falta algo para o pedido ("Qual luz?")
            self.seguidas, self.perdido = 0, False
            return True
        aberta = self.fica and not convite.TCHAU.search(plano(p.get("texto") or ""))
        fica = (livre or aberta) and self.seguidas < (ABERTA if aberta else CONVERSA) and not (perdido and self.perdido)      # duas vezes sem entender: provavelmente nao e com ele
        self.seguidas, self.perdido = self.seguidas + 1 if fica else 0, perdido and fica
        return fica

    async def _fala(self, texto):
        self.diz(T.VOICE_ASSISTANT_TTS_START, text=texto)
        rate, pcm, _ = await asyncio.to_thread(wyoming.fala, texto)
        self.ate = time.monotonic() + len(pcm) / 2 / rate + 6
        self.diz(T.VOICE_ASSISTANT_TTS_END, url=await asyncio.to_thread(self._guarda, rate, pcm))

    def _guarda(self, rate, pcm):
        """O tocador do programa de voz abre arquivo local. Ficam so os tres ultimos."""
        os.makedirs(PASTA, 0o700, exist_ok=True)
        for a in sorted(os.scandir(PASTA), key=lambda a: a.stat().st_mtime)[:-2]:
            os.unlink(a.path)
        c = os.path.join(PASTA, f"{int(time.time())}-{next(self.conta)}.wav")
        with wave.open(c, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
        return c


async def outro_ligou(avisos):
    """Volta quando mais alguem se liga ao programa de voz (o Home Assistant que reiniciou): ele passa a conduzir, e e preciso ligar de novo.
    Cada ligacao gera um aviso "zeroconf"; o primeiro e o da nossa. Aqui so se escuta, nada e mandado."""
    n = 0
    async for l in avisos:
        e = json.loads(l)
        if e.get("event") == "zeroconf" and (e.get("data") or {}).get("status") == "connected":
            n += 1
            if n > 1:
                return


async def liga(onde, ensaio, avisos=AVISOS):
    """Uma ligacao com o programa de voz, do comeco ao fim. Volta quando cai ou quando outro toma a vez."""
    async with ws.connect(avisos, open_timeout=5) as a:
        await a.recv()      # o estado de agora; daqui em diante vem os avisos
        await _conduz(onde, ensaio, a)


async def _conduz(onde, ensaio, avisos):
    caiu = asyncio.Event()

    async def fim(_esperado):
        caiu.set()
    cli = APIClient(*onde, None, client_info="Quiron", noise_psk=os.environ.get("QUIRON_LVA_CHAVE") or None)
    await cli.connect(on_stop=fim, login=True)
    aj = None
    try:
        s = Satelite(cli, ensaio)
        cli.subscribe_voice_assistant(handle_start=s.comeca, handle_stop=s.para, handle_audio=s.som)
        print("conduzindo a voz,", "ensaio" if ensaio else "agindo", flush=True)
        aj = asyncio.create_task(ajustes_voz.cuida(cli))
        esperas = [asyncio.create_task(caiu.wait()), asyncio.create_task(outro_ligou(avisos))]
        try:
            await asyncio.wait(esperas, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for t in esperas:
                t.cancel()
        if not caiu.is_set():
            print("outro se ligou; retomo a voz", flush=True)
            await asyncio.sleep(1)
            while s.r:      # a conversa que ja comecou termina antes
                await asyncio.sleep(.2)
        s._larga()
    finally:
        if aj:
            aj.cancel()
        await cli.disconnect(force=True)


async def principal():
    ensaio = os.environ.get("QUIRON_AGE") != "1"
    while True:
        try:
            await liga(endereco(), ensaio)
        except (APIConnectionError, OSError, WebSocketException, ValueError) as e:
            print("sem ligacao:", type(e).__name__, flush=True)
            await asyncio.sleep(5)
        await asyncio.sleep(1)


if __name__ == "__main__":
    os.umask(0o077)
    asyncio.run(principal())
