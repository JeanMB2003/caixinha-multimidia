#!/usr/bin/env python3
"""Ocupa o lugar do Home Assistant diante do programa de voz da caixinha (linux-voice-assistant, porta 6053), sem mudar nada nele.
No programa de voz, quem liga por ultimo conduz a conversa. Quando este servico para ou cai, a voz volta sozinha para o Home Assistant.
Roda com o Python do programa de voz (/opt/voz/lva/.venv), que ja tem as bibliotecas. Sem QUIRON_AGE=1, so ensaia: responde, mas nao aciona nada."""
import asyncio
import itertools
import json
import os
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
import lugares  # noqa: E402
import regras  # noqa: E402
import wyoming  # noqa: E402
from fim_de_fala import FimDeFala  # noqa: E402
from texto import palavras, parece  # noqa: E402

sys.path.append("/opt/voz")
try:
    from encerra import encerra      # "tchau", "esquece": o programa de voz encerra sozinho e nao espera resposta
except ImportError:
    def encerra(_t):
        return False

PASTA = os.path.join(os.environ.get("RUNTIME_DIRECTORY", "/run/quiron-voz"), "tts_proxy")      # a ponte da voz so mede a fala em enderecos com esse nome
SEM_AUDIO, LIMITE = 5, 45      # o som fica retido ate a segunda checagem do nome (3 s, no pior caso)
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


async def pede(texto, ouvir, ensaio):
    """Manda o texto ao servico Quiron e espera o pedido terminar."""
    r, w = await asyncio.open_unix_connection(lugares.SOQUETE, limit=1 << 21)
    try:
        marca = os.urandom(6).hex()
        w.write((json.dumps({"faz": "pede", "texto": texto, "ensaio": ensaio, "marca": marca, "ouvir": ouvir, "origem": "microfone"}) + "\n").encode())
        await w.drain()
        while l := await r.readline():
            for p in json.loads(l)["estado"]["pedidos"]:
                if p.get("marca") == marca and p["fase"] == "pronto":
                    return p
        raise OSError("o servico fechou")
    finally:
        w.close()


def so_o_nome(texto):
    """Vazio, ou so "Hey Quiron" (inteiro ou o restinho): a pessoa ainda vai pedir."""
    return all(p in ("hey", "hei", "ei", "oi", "e", "a", "o", "ok") or max(parece(p, n) for n in ("quiron", "kiron", "quirum", "kirum", "kronos")) >= .75 for p in palavras(texto))


def resto_do_nome(texto):
    """Fala curta colada na ativacao: so vale se for um pedido conhecido. O nome sozinho as vezes vira "Eu quero" na transcricao."""
    return so_o_nome(texto) or not encerra(texto) and regras.entende(texto, []) is None


class Rodada:
    def __init__(self):
        self.fim, self.ouvindo, self.audio = FimDeFala(), True, time.monotonic()
        self.tarefas, self.antes, self.espia, self.avisou, self.texto = [], b"", None, False, None
        self.colada, self.inicio, self.guardado = False, 0, 0      # inicio: quando chegou o primeiro som. guardado: quadros que chegaram de uma vez, ditos durante a conferencia do nome


class Satelite:
    def __init__(self, cli, ensaio):
        self.cli, self.ensaio, self.r, self.conta, self.perguntou = cli, ensaio, None, itertools.count(), False

    def diz(self, tipo, **dados):
        self.cli.send_voice_assistant_event(tipo, dados)

    async def comeca(self, _conversa, _marcas, _ajustes, _palavra):
        self._larga()
        r = self.r = Rodada()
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
        elif o == "acabou" and r.fim.curta() and not r.antes:
            # fala curta: confere o que foi dito sem parar de ouvir. Se era so o nome, segue esperando o pedido
            r.antes, r.colada = r.fim.audio(), r.guardado > 40 and r.fim.desde < r.guardado and not self.perguntou
            r.fim.continua()
            r.espia = asyncio.create_task(self._espia(r))
            r.tarefas.append(r.espia)
        elif o:
            self._parou(r, o == "acabou" or bool(r.antes))

    async def _espia(self, r):
        try:
            texto = await asyncio.to_thread(wyoming.transcreve, r.antes)
        except (OSError, ValueError):
            texto = None      # _conversa tenta de novo e, se for o caso, diz que nao conseguiu
        if r is not self.r or not r.ouvindo:
            return
        if texto is not None and (resto_do_nome if r.colada else so_o_nome)(texto):
            r.antes = b""
        elif not r.fim.comecou:      # se ja voltou a falar, o comeco fica guardado e vai junto
            r.texto = texto
            self._parou(r, True)

    def _parou(self, r, falou):
        r.ouvindo = False
        if r.espia and r.espia is not asyncio.current_task():
            r.espia.cancel()
        self.diz(T.VOICE_ASSISTANT_STT_VAD_END)
        if falou:
            r.tarefas.append(asyncio.create_task(self._responde(r)))
        else:
            self._acaba(r)

    async def _vigia(self, r):
        """O microfone foi desligado no meio: o audio para de chegar e a conversa nao pode ficar aberta."""
        while r is self.r and r.ouvindo:
            await asyncio.sleep(.5)
            if r.ouvindo and time.monotonic() - r.audio > SEM_AUDIO:
                self._parou(r, r.fim.comecou or bool(r.antes))

    def _acaba(self, r):
        if r is self.r:
            self.r = None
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
        try:
            await asyncio.wait_for(self._conversa(r), LIMITE)
        except Exception as e:      # nunca deixa o programa de voz esperando
            print("conversa", type(e).__name__, flush=True)
            if r is self.r:
                self.diz(T.VOICE_ASSISTANT_ERROR, code="quiron", message=type(e).__name__)
        finally:
            self._acaba(r)

    async def _conversa(self, r):
        ini = time.monotonic()
        try:
            texto = r.texto if r.texto is not None else await asyncio.to_thread(wyoming.transcreve, r.antes + (r.fim.audio() if r.fim.comecou else b""))
        except (OSError, ValueError) as e:
            print("ouvir", type(e).__name__, flush=True)
            return await self._fala("Não consegui ouvir: a transcrição está fora do ar.")
        self.perguntou = False
        ouvir = round((time.monotonic() - ini) * 1000)
        self.diz(T.VOICE_ASSISTANT_STT_END, text=texto)
        if so_o_nome(texto) or encerra(texto):
            return
        self.diz(T.VOICE_ASSISTANT_INTENT_START)
        try:
            p = await pede(texto, ouvir, self.ensaio)
        except (OSError, ValueError, KeyError) as e:
            print("pedir", type(e).__name__, flush=True)
            p = {"resposta": "O Quíron não está rodando."}
        self.perguntou = bool(p.get("pergunta"))
        self.diz(T.VOICE_ASSISTANT_INTENT_END, continue_conversation="1" if p.get("pergunta") else "0")
        await self._fala(p["resposta"])

    async def _fala(self, texto):
        self.diz(T.VOICE_ASSISTANT_TTS_START, text=texto)
        rate, pcm, _ = await asyncio.to_thread(wyoming.fala, texto)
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
