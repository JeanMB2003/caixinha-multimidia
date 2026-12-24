"""O Quiron no lugar do Home Assistant, contra o codigo de verdade do programa de voz (/opt/voz/lva), numa porta so da prova.
Tocadores de mentira, casa de mentira, microfone = Piper. Nunca liga no programa em uso (porta 6053). Rodar com /opt/voz/lva/.venv/bin/python, como som."""
import array
import asyncio
import json
import os
import random
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from unittest.mock import MagicMock, patch

A = os.path.dirname(os.path.abspath(__file__))
D = tempfile.mkdtemp(prefix="quiron-mic-")
sys.dont_write_bytecode = True
sys.path[:0] = [A, os.environ.get("QUIRON_CODIGO", os.path.join(A, "../../ct/opt/quiron")), os.environ.get("QUIRON_LVA_COPIA", "/opt/voz/lva")]
os.environ.update(QUIRON_SOQUETE=D + "/q.sock", RUNTIME_DIRECTORY=D)
import satelite  # noqa: E402
import wyoming  # noqa: E402
from aioesphomeapi import APIClient  # noqa: E402
from websockets.asyncio.server import broadcast, serve as ws_serve  # noqa: E402
from fim_de_fala import FimDeFala  # noqa: E402
for n in ("WakeWord1SensitivityNumberEntity", "WakeWord2SensitivityNumberEntity", "StopWordSensitivityNumberEntity"):
    patch("linux_voice_assistant.satellite." + n, MagicMock()).start()
from linux_voice_assistant.satellite import VoiceSatelliteProtocol  # noqa: E402
from tests.unit.conftest import make_state  # noqa: E402

erros = certas = 0


def certo(nome, ok, veio=""):
    global erros, certas
    certas += bool(ok); erros += not ok
    if not ok:
        print("ERRO", nome, "->", veio, flush=True)


def r16(rate, pcm):
    a = array.array("h", pcm)
    return array.array("h", [a[min(len(a) - 1, int(i * rate / 16000))] for i in range(int(len(a) * 16000 / rate))])


def mistura(fala, antes, depois, ruido, semente=1):
    """Fala no meio de um chiado de forca "ruido"."""
    g = random.Random(semente)
    x = array.array("h", [0] * int(antes * 16000)) + fala + array.array("h", [0] * int(depois * 16000))
    return array.array("h", [max(-32768, min(32767, int(v + g.gauss(0, ruido)))) for v in x])


def detector():
    f = {q: r16(*wyoming.fala(q)[:2]) for q in ("Pausa a música.", "Acende a luz da cozinha.", "Toca Evidências, do Chitãozinho e Xororó.")}
    demora = []
    for q, s in f.items():
        while abs(s[-1]) < 200:
            s.pop()
        for ruido in (5, 150, 500):
            for antes in (0, 1.0):
                x = mistura(s, antes, 3, ruido)
                d, fala, fim = FimDeFala(), [], None
                for i in range(0, len(x), 1024):
                    o = d.ouve(x[i:i + 1024].tobytes())
                    if o:
                        fala.append(o)
                    if o in ("acabou", "nada"):
                        fim = (i + 1024) / 16000 - antes - len(s) / 16000
                        break
                certo(f"fim de fala {q} ruido {ruido} antes {antes}", fala == ["comecou", "acabou"] and .3 < fim < 1.5, (fala, fim))
                demora.append(fim or 9)
                certo("nao corta a fala", len(d.audio()) / 32000 > len(s) / 16000 - .1, (len(d.audio()) / 32000, len(s) / 16000))
    p = f["Acende a luz da cozinha."]
    x = mistura(p + array.array("h", [0] * 8000) + p, .2, 3, 100)      # meio segundo pensando no meio
    d = FimDeFala(); o = [r for i in range(0, len(x), 1024) if (r := d.ouve(x[i:i + 1024].tobytes()))]
    certo("pausa no meio nao encerra", o[:2] == ["comecou", "acabou"] and len(d.audio()) / 32000 > 2 * len(p) / 16000, (o, len(d.audio()) / 32000))
    for ruido in (0, 50, 500):
        d = FimDeFala(); x = mistura(array.array("h"), 6.2, 0, ruido); o = [r for i in range(0, len(x), 1024) if (r := d.ouve(x[i:i + 1024].tobytes()))]
        certo(f"so ruido {ruido}", o[:1] == ["nada"], o)
    print("fim de fala: percebe em mediana", round(statistics.median(demora), 2), "s, maior", round(max(demora), 2), "s", flush=True)


class Tocador(MagicMock):
    """Anota o que tocaria e avisa que acabou, como o mpv."""
    def play(self, url, done_callback=None, **k):
        self.lista.append(url)
        self.feito = done_callback
        if done_callback:
            threading.Timer(.15, self._acabou, (done_callback,)).start()

    def _acabou(self, f):
        if self.feito is f:
            self.feito = None; f()

    def stop(self, **k):
        f, self.feito = self.feito, None
        if f:
            f()


async def espera(f, prazo=8):
    fim = time.monotonic() + prazo
    while not f() and time.monotonic() < fim:
        await asyncio.sleep(.01)
    return bool(f())


async def conversas(parte):
    serv = subprocess.Popen([sys.executable, "-B", A + "/servico_falso.py", D], stdout=subprocess.DEVNULL)
    lp = asyncio.get_running_loop()
    toc = Tocador(); toc.lista, toc.feito = [], None
    eventos = []
    st = make_state(tts_player=toc, continue_conversation_delay=.1, listen_during_wake_sound=True)
    ouvintes = set()

    async def avisos(w):
        ouvintes.add(w); await w.send('{"event": "snapshot", "data": {}}'); await w.wait_closed(); ouvintes.discard(w)
    wsrv = await ws_serve(avisos, "127.0.0.1", 0)
    url = f"ws://127.0.0.1:{wsrv.sockets[0].getsockname()[1]}/"

    def emite(e, d=None):
        eventos.append((e.value, d or {}))
        lp.call_soon_threadsafe(broadcast, set(ouvintes), json.dumps({"event": e.value, "data": d or {}}))
    st.peripheral_api = MagicMock(); st.peripheral_api.emit_event_sync = emite
    srv = await lp.create_server(lambda: VoiceSatelliteProtocol(st), "127.0.0.1", 0)
    porta = srv.sockets[0].getsockname()[1]
    assert porta != 6053
    # o "Home Assistant" ja esta ligado, como na vida real
    ha, chamou_ha = APIClient("127.0.0.1", porta, None), []

    async def ha_comeca(*_a):
        chamou_ha.append(1)
        return 0

    async def nada(*_a):
        pass
    await ha.connect(login=True)
    ha.subscribe_voice_assistant(handle_start=ha_comeca, handle_stop=nada, handle_audio=nada)
    await espera(lambda: st.satellite)
    do_ha = st.satellite
    await espera(lambda: os.path.exists(D + "/q.sock"))

    async def sempre():
        while True:
            await satelite.liga(("127.0.0.1", porta), False, url)
    q = asyncio.create_task(sempre())
    certo("Quiron assume a voz", await espera(lambda: st.satellite is not do_ha and st.satellite._voice_subscription_flags is not None), st.satellite)
    vozes = {}

    async def microfone(frase, fim=1.6, ate=lambda: False, resto=None):
        """Manda como o microfone: 64 ms por vez, no tempo real."""
        if frase and frase not in vozes:
            vozes[frase] = r16(*(await asyncio.to_thread(wyoming.fala, frase))[:2])
        x = mistura(vozes.get(frase, array.array("h")), .3, fim, 30)
        if resto:      # o que ficou guardado durante a conferencia do nome chega de uma vez
            for i in range(0, len(resto), 1024):
                st.satellite.pipeline.handle_audio(resto[i:i + 1024].tobytes())
        prox = lp.time()
        t_fala = lp.time() + .3 + len(vozes.get(frase, ())) / 16000
        for i in range(0, len(x), 1024):
            if ate():
                break
            st.satellite.pipeline.handle_audio(x[i:i + 1024].tobytes())
            prox += .064
            await asyncio.sleep(max(0, prox - lp.time()))
        return t_fala

    def tem(n):
        return [d for e, d in eventos if e == n]
    palavra = MagicMock(); palavra.wake_word = "Hey Quíron"

    async def conversa(frase, chama=True, resto=None):
        eventos.clear() if chama else None
        toc.lista.clear()
        if chama:
            st.satellite.pipeline.wakeup(palavra)
            certo("ouvindo: " + frase, await espera(lambda: tem("listening")))
        m = asyncio.create_task(microfone(frase, resto=resto))
        await espera(lambda: any("tts_proxy" in u for u in toc.lista), 12)
        t = lp.time()
        return (tem("stt_text") or [{}])[-1].get("text"), (tem("tts_text") or [{}])[-1].get("text"), t - await m

    if parte == 1:
        T = []
        for frase, resp in (("Acende a luz do quarto.", "Acendi a lâmpada do quarto."), ("Próxima música.", "Próxima música."), ("Abre o portão.", "Isso eu não faço, por segurança."), ("Deixa o quarto no escuro.", "Apaguei a lâmpada do quarto.")):
            ouviu, disse, t = await conversa(frase); T.append(t)
            print(f"  {t:.2f} s  {ouviu!r} -> {disse!r}", flush=True)
            certo(frase, disse == resp, (ouviu, disse, eventos))
            certo("audio existe", all(os.path.exists(u) for u in toc.lista if "tts_proxy" in u) and any("tts_proxy" in u for u in toc.lista), toc.lista)
            certo("volta ao descanso", await espera(lambda: tem("idle") and not st.satellite.pipeline.active, 3), eventos)
        ordem = [e for e, _ in eventos]
        certo("ordem dos avisos", ordem == ["wake_word_detected", "listening", "speech_detected", "stt_text", "thinking", "tts_text", "tts_speaking", "tts_finished", "idle"], ordem)
        print("do fim da fala ate a voz: mediana", round(statistics.median(T), 2), "s", flush=True)

        # o nome inteiro ou o restinho dele antes do pedido, com a pessoa ainda pensando: nao pode encerrar
        nome = r16(*(await asyncio.to_thread(wyoming.fala, "Hey Quíron."))[:2])
        while abs(nome[-1]) < 200:
            nome.pop()
        for corte in (0, .5):
            resto = mistura(nome[int(len(nome) * corte):], 0, 1.3, 30)
            _, disse, _ = await conversa("Próxima música.", resto=resto); certo(f"nome antes do pedido {corte}", disse == "Próxima música.", (disse, eventos)); await espera(lambda: not st.satellite.pipeline.active, 3)
        # so o nome e mais nada: encerra calado, sem fazer nem dizer nada
        eventos.clear(); toc.lista.clear(); st.satellite.pipeline.wakeup(palavra); await microfone("", 7.5, resto=mistura(nome, 0, 1.3, 30), ate=lambda: bool(tem("idle")))
        certo("so o nome nao responde", await espera(lambda: tem("idle"), 4) and not any("tts_proxy" in u for u in toc.lista) and not tem("tts_text"), (eventos, toc.lista))

    elif parte == 3:
        # o nome: sinal na hora, som retido ate a segunda checagem, cancelamento calado. Codigo de verdade do confirma e do programa de voz; so a resposta do Whisper e de mentira
        from linux_voice_assistant import confirma
        nome = r16(*(await asyncio.to_thread(wyoming.fala, "Hey Quíron."))[:2])
        det = MagicMock(); det.wake_word_id, det.slot, det.threshold = "hey_quiron", 1, .97
        pipe = lambda: st.satellite.pipeline

        async def chama(notas, whisper, demora, frase, fim=1.6):
            """O laco do programa de voz: um bloco de 64 ms por vez, com o nome, as notas do detector e a frase colada."""
            eventos.clear(); toc.lista.clear(); c = confirma.Confirma(); t = {}

            def pergunta(*_a):
                time.sleep(demora)
                if whisper is None:
                    raise OSError
                return "transcript", {"text": whisper}
            if frase and frase not in vozes:
                vozes[frase] = r16(*(await asyncio.to_thread(wyoming.fala, frase))[:2])
            x = mistura(vozes.get(frase, array.array("h")), .35, fim, 30); prox = lp.time(); notas = list(notas)
            with patch.object(confirma, "_pergunta", pergunta), patch.object(confirma, "GUARDA_DIAS", 0):
                for i in range(0, len(x), 1024):
                    b = x[i:i + 1024].tobytes()
                    if not c.adiantado:
                        pipe().handle_audio(b)
                    c.ouve(b, b, b)
                    if notas and (not pipe().active or c.adiantado):
                        det.score = notas.pop(0); t.setdefault("nota", lp.time()); c.pede(palavra, det)
                    c.resolve(pipe())
                    if tem("wake_word_detected"):
                        t.setdefault("sinal", lp.time())
                    if c.adiantado:
                        certo("nada chega ao Quiron antes da checagem", not tem("speech_detected") and not tem("stt_text"), eventos)
                    prox += .064; await asyncio.sleep(max(0, prox - lp.time()))
            return t
        bom = [.98, .9999, 1.0, 1.0, 1.0, .9999]
        t = await chama(bom, " Ei, Kiro!", 1.0, "Próxima música.")
        certo("sinal em ate 0,3 s", t["sinal"] - t["nota"] < .3, t)
        certo("pedido colado no nome nao se perde", await espera(lambda: tem("tts_text"), 8) and tem("tts_text")[-1]["text"] == "Próxima música.", eventos); certo("volta ao descanso", await espera(lambda: tem("idle"), 5), eventos)
        for texto, demora in ((" Obrigado. Obrigado.", 1.0), (" Se inscreva no canal e ative o sininho.", 2.5)):
            t = await chama(bom, texto, demora, "Acende a luz do quarto.", 2.5)
            certo("negou: apaga", await espera(lambda: tem("idle"), 4) and not pipe().active, eventos)
            certo("negou: calado e sem pedido", len(toc.lista) == 1 and not tem("stt_text") and not tem("tts_text"), (toc.lista, eventos))
        t = await chama(bom, " Ei, Guido!", 1.0, "Próxima música."); certo("nome mal transcrito vale", await espera(lambda: tem("tts_text"), 8), eventos); await espera(lambda: not pipe().active, 5)
        t = await chama(bom, None, 3.0, "Próxima música.", 3.5); certo("Whisper fora do ar: vale o detector", await espera(lambda: tem("tts_text"), 8), eventos); await espera(lambda: not pipe().active, 5)
        t = await chama([.98, .99], " Só sei que eu te amo.", 1.0, "", 2); certo("nota fraca nem acende", "sinal" not in t and not eventos, eventos)
        t = await chama([.98, .999, .99], " Hey, Kiro!", 1.0, "Próxima música."); certo("nota fraca confirmada acorda", await espera(lambda: tem("tts_text"), 8), eventos); await espera(lambda: not pipe().active, 5)

    else:
        # pergunta: escuta de novo, sem chamar o nome
        _, disse, _ = await conversa("Acende a luz da cozinha."); certo("pergunta qual", "qual luz" in (disse or ""), disse)
        certo("escuta de novo sozinho", await espera(lambda: st.satellite.pipeline._is_streaming_audio, 3))
        _, disse, _ = await conversa("A da bancada.", chama=False); certo("completa", disse == "Acendi a luz da bancada.", (disse, eventos))
        await espera(lambda: not st.satellite.pipeline.active, 3)

        # despedida: sem resposta
        eventos.clear(); toc.lista.clear(); st.satellite.pipeline.wakeup(palavra); await microfone("Pode parar.", 3)
        certo("despedida nao responde", await espera(lambda: tem("idle"), 5) and not any("tts_proxy" in u for u in toc.lista), (eventos, toc.lista))
        # interromper no meio de ouvir, e chamar de novo em seguida
        eventos.clear(); st.satellite.pipeline.wakeup(palavra); await espera(lambda: st.satellite._run_open); st.satellite.pipeline.interrompe()
        certo("interrompe", await espera(lambda: not st.satellite.pipeline.active, 3))
        _, disse, _ = await conversa("Próxima música."); certo("funciona depois de interromper", disse == "Próxima música.", (disse, eventos)); await espera(lambda: not st.satellite.pipeline.active, 3)
        # microfone desligado no meio: nao fica preso
        eventos.clear(); st.satellite.pipeline.wakeup(palavra); certo("sem audio nao prende", await espera(lambda: tem("idle"), 8), eventos)
        # servico Quiron fora do ar
        serv.terminate(); serv.wait()
        os.path.exists(D + "/q.sock") and os.unlink(D + "/q.sock")
        _, disse, _ = await conversa("Próxima música."); certo("servico fora do ar avisa", disse == "O Quíron não está rodando.", (disse, eventos)); await espera(lambda: not st.satellite.pipeline.active, 3)
        # IA fora do ar: acaba com erro, sem prender
        os.environ["QUIRON_HUB"] = "127.0.0.1:9"; eventos.clear(); st.satellite.pipeline.wakeup(palavra); await microfone("Próxima música.", 1.6)
        certo("IA fora do ar nao prende", await espera(lambda: tem("pipeline_error") and tem("idle"), 6), eventos)
        certo("guarda poucos audios", len(os.listdir(satelite.PASTA)) <= 3, os.listdir(satelite.PASTA))
        # o Home Assistant reinicia: vira o ultimo, e o Quiron retoma sozinho
        await ha.disconnect(); await asyncio.sleep(.5)
        ha = APIClient("127.0.0.1", porta, None); await ha.connect(login=True); ha.subscribe_voice_assistant(handle_start=ha_comeca, handle_stop=nada, handle_audio=nada)
        do_ha = st.satellite
        certo("retoma depois que o HA reinicia", await espera(lambda: st.satellite is not do_ha and st.satellite._voice_subscription_flags is not None, 6), st.satellite)
        fica = st.satellite; await asyncio.sleep(3); certo("sem ficar religando", st.satellite is fica)
        # o Quiron cai: a voz volta para o Home Assistant, sem ninguem fazer nada
        certo("HA quieto ate aqui", not chamou_ha, chamou_ha)
        q.cancel(); certo("voz volta ao HA", await espera(lambda: st.satellite is do_ha, 5), st.satellite)
        st.satellite.pipeline.wakeup(palavra); certo("HA atende", await espera(lambda: chamou_ha, 3))
    await ha.disconnect(force=True); srv.close()


async def tudo():
    if "detector" in sys.argv[1:]:
        for t, q in {"": 1, "Quíron.": 1, "Hey Quíron": 1, "Ei, Kiron!": 1, "Iron": 1, "Ei, Kirum.": 1, "próxima": 0, "quarto": 0, "pausa": 0, "Hey Quíron, pausa": 0, "sim": 0, "cinco": 0, "não": 0}.items():
            certo("so o nome: " + t, satelite.so_o_nome(t) == bool(q))
    if "detector" in sys.argv[1:]:
        for t, q in {"Eu quero.": 1, "Hey Quíron": 1, "Iron": 1, "pausa": 0, "acende o spot": 0, "tchau": 0, "que horas são": 0, "volume 30": 0}.items():
            certo("resto do nome: " + t, satelite.resto_do_nome(t) == bool(q))
    if "conversas" not in sys.argv[1:] and "falhas" not in sys.argv[1:] and "ativacao" not in sys.argv[1:]:
        detector()
    if "conversas" in sys.argv[1:]:
        await conversas(1)
    if "falhas" in sys.argv[1:]:
        await conversas(2)
    if "ativacao" in sys.argv[1:]:
        await conversas(3)


try:
    asyncio.run(asyncio.wait_for(tudo(), 70))
except BaseException as e:
    import traceback
    traceback.print_exc(); erros += 1; print("ERRO", type(e).__name__)
import shutil  # noqa: E402
shutil.rmtree(D, ignore_errors=True)
subprocess.run(["pkill", "-f", "servico_falso.py " + D], check=False)
print(certas, "certas,", erros, "erradas"); sys.stdout.flush(); os._exit(bool(erros))
