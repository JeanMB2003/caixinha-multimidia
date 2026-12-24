"""Mudo e ajustes do microfone contra o codigo de verdade do programa de voz (uma copia, em portas so da prova). O microfone em uso nao e tocado.
/opt/voz/lva/.venv/bin/python prova.py <pasta do repositorio> <copia do lva>"""
import asyncio, json, os, sys, tempfile, threading, time
from unittest.mock import MagicMock
R, L = sys.argv[1:3]; D = os.environ.get("VOZ_PASTA") or tempfile.mkdtemp(prefix="cxvoz-"); PORTA = 37655
os.environ.update(VOZ_URL=f"ws://127.0.0.1:{PORTA}/", QUIRON_VOZ_AJUSTES=D + "/aj.sock", QUIRON_VOZ_PREF=D + "/preferences.json")
sys.path[:0] = [R + "/ct/opt/quiron", R + "/ct/opt/multimidia", L]
from pathlib import Path
from aioesphomeapi import APIClient
from websockets.asyncio.server import serve
from linux_voice_assistant.models import AvailableWakeWord, Preferences, WakeWordType
from linux_voice_assistant.peripheral_api.server import PeripheralAPIServer
from linux_voice_assistant.satellite import VoiceSatelliteProtocol
import importlib, pkgutil, linux_voice_assistant.wake_word as _w
wake_word_selections_for_ids = next(f for m in pkgutil.iter_modules(_w.__path__) if (f := getattr(importlib.import_module(_w.__name__ + "." + m.name), "wake_word_selections_for_ids", None)))
from tests.unit.conftest import make_state
import ajustes_voz, voz_local as vl
ok = ruim = 0
def v(n, c, x=""):
    global ok, ruim
    ok, ruim = ok + bool(c), ruim + (not c)
    if not c: print("FALHOU", n, "->", x, flush=True)
class Rolo:      # o laco do programa de voz, numa linha so dele, como na vida real
    def __init__(self): self.l = asyncio.new_event_loop(); threading.Thread(target=self.l.run_forever, daemon=True).start()
    def faz(self, c, t=10): return asyncio.run_coroutine_threadsafe(c, self.l).result(t)
def ate(f, t=6):
    fim = time.time() + t
    while time.time() < fim:
        try:
            if f(): return True
        except (KeyError, TypeError, AttributeError): pass
        time.sleep(.02)
    return False
lp, avisos = Rolo(), []
PAL = [["hey_quiron", "Hey Quíron"], ["alexa", "Alexa"]]
class Palavra(AvailableWakeWord):
    def load(self): return MagicMock(id=self.id, wake_word=self.wake_word)
def palavra(i, nome): return Palavra(i, WakeWordType.OPEN_WAKE_WORD, nome, ["pt"], Path(D) / i, .7, "custom", i)
disp = {i: palavra(i, n) for i, n in PAL}; PAL = [[i, n + " (OWW)"] for i, n in PAL]      # o programa poe "(OWW)" no nome
class Tocador(MagicMock):      # toca nada e avisa que acabou, como o mpv
    def play(self, url, done_callback=None, **k):
        if done_callback: threading.Timer(.1, done_callback).start()
    def stop(self, **k): pass
async def sobe():
    pref = Preferences(); pref.active_wake_words = wake_word_selections_for_ids([None, "hey_quiron"], disp); pref.wake_word_1_sensitivity, pref.wake_word_2_sensitivity = .85, .97
    st = make_state(Path(D), available_wake_words=dict(disp), wake_words={"hey_quiron": MagicMock(id="hey_quiron")}, active_wake_words={"hey_quiron"}, preferences=pref, tts_player=Tocador(), listen_during_wake_sound=True, wake_word_1_threshold=.85, wake_word_2_threshold=.97)
    pref.save(st.preferences_path); st.peripheral_api = p = PeripheralAPIServer(port=PORTA); p.set_state(st); await p.start()
    feitos = []
    def novo(): s = VoiceSatelliteProtocol(st); st.satellite = s; feitos.append(s); return s
    srv = await lp.l.create_server(novo, "127.0.0.1", 0); return st, p, srv, feitos
st, api, srv, feitos = lp.faz(sobe()); esp = srv.sockets[0].getsockname()[1]; assert esp != 6053
som = []
async def conduz():
    async def ini(*_a): return 0
    async def ouve(d, *_a): som.append(len(d))
    async def para(_x): pass
    c = APIClient("127.0.0.1", esp, None); await c.connect(login=True); c.subscribe_voice_assistant(handle_start=ini, handle_stop=para, handle_audio=ouve)
    return c, asyncio.ensure_future(ajustes_voz.cuida(c))
cli, tarefa = lp.faz(conduz())
if "--fica" in sys.argv: time.sleep(70); os._exit(0)      # so o programa de voz de mentira, para as telas
p = vl.VozLocal(lambda _e: None, avisos.append); E = vl.DEMAIS
est = lambda e: (p.estados.get(e) or {}).get("state")
salvo = lambda: json.load(open(D + "/preferences.json"))
v("le o mudo", ate(lambda: est(vl.MUDO) == "off")); v("le o resto", ate(lambda: p.ok and len(p.estados) == 8), p.estados)
# -- mudo
sat = feitos[-1]
async def manda(n=8):
    for _ in range(n): sat.pipeline.handle_audio(b"\1\0" * 1024); await asyncio.sleep(.02)
def fala(fica=False):      # chama pelo nome e manda som, como o programa faria
    som.clear()
    async def f():
        sat.pipeline.wakeup(MagicMock(id="hey_quiron", wake_word="Hey Quiron"), None); await asyncio.sleep(.4); await manda()
    lp.faz(f()); time.sleep(.2); n = sum(som)
    if not fica: lp.l.call_soon_threadsafe(sat.pipeline.stop_listening); time.sleep(.3)
    return n
try:
    n = fala(); v("com o microfone ligado, o som chega ao Quiron", n > 0, n)
    t = time.time(); v("desliga e confirma", p.mudo(True) is True and time.time() - t < 1.5); v("o programa esta mudo de verdade", st.muted is True and salvo()["muted"] == 1, st.muted)
    n = fala(); v("mudo: chamar pelo nome nao manda som nenhum", n == 0, n)
    v("a tela mostra mudo", est(vl.MUDO) == "on"); p.mudo(False)
    n = fala(True); p.mudo(True); som.clear(); lp.faz(manda()); time.sleep(.2); v("mudo no meio da conversa corta na hora", n > 0 and sum(som) == 0, (n, sum(som)))
except AttributeError as e: v("caminho do som", False, e)
p.servico("switch/turn_off", {"entity_id": vl.MUDO}); v("liga pela tela", ate(lambda: st.muted is False and est(vl.MUDO) == "off") and salvo()["muted"] == 0)
lp.l.call_soon_threadsafe(sat._set_muted, True); v("mudado por fora: a tela acompanha", ate(lambda: est(vl.MUDO) == "on")); p.mudo(False)
p.servico("switch/turn_on", {"entity_id": vl.MUDO}); p.servico("switch/turn_off", {"entity_id": vl.MUDO}); p.servico("switch/turn_on", {"entity_id": vl.MUDO}); time.sleep(.8)
v("tela e programa sempre de acordo", (est(vl.MUDO) == "on") == bool(st.muted) and not avisos, avisos); p.mudo(False)
# -- volume, ganho, ruido, palavra, sensibilidade
num = lambda k, x: p.servico("number/set_value", {"entity_id": E[k], "value": x}); esc = lambda k, x: p.servico("select/select_option", {"entity_id": E[k], "option": x})
num("volume", 60); v("volume", ate(lambda: st.mic_volume == 60 and float(est(E["volume"])) == 60), st.mic_volume)
num("volume", 900); v("volume nao passa do limite", ate(lambda: st.mic_volume == 100), st.mic_volume)
num("agc", 8); v("ganho", ate(lambda: st.mic_auto_gain == 8 and float(est(E["agc"])) == 8)); esc("ruido", "High"); v("ruido", ate(lambda: st.mic_noise_suppression == 3 and est(E["ruido"]) == "High"))
v("palavra no segundo lugar aparece como a primeira", est(E["palavra1"]) == dict(PAL)["hey_quiron"] and est(E["palavra2"]) == vl.__dict__.get("NADA", "no_wake_word"), p.estados.get(E["palavra1"]))
v("sensibilidade certa: a do segundo lugar", abs(float(est(E["sens1"])) - .97) < .01, est(E["sens1"])); num("sens1", .7); v("muda so a dela", ate(lambda: abs(salvo()["wake_word_2_sensitivity"] - .7) < .01 and abs(salvo()["wake_word_1_sensitivity"] - .85) < .01), salvo())
esc("palavra2", dict(PAL)["alexa"]); v("segunda palavra", ate(lambda: st.active_wake_words == {"hey_quiron", "alexa"}), st.active_wake_words)
v("as duas aparecem", ate(lambda: {est(E["palavra1"]), est(E["palavra2"])} == {dict(PAL)["hey_quiron"], dict(PAL)["alexa"]}), p.estados)
for k in ("palavra2", "palavra1"): esc(k, "no_wake_word"); time.sleep(.6)
v("sem palavra nenhuma", ate(lambda: st.active_wake_words == set() and est(E["palavra1"]) == "no_wake_word"), st.active_wake_words)
esc("palavra1", dict(PAL)["hey_quiron"]); v("e de volta", ate(lambda: st.active_wake_words == {"hey_quiron"} and est(E["palavra1"]) == dict(PAL)["hey_quiron"]))
v("nada reclamou ate aqui", not avisos, avisos); esc("palavra1", "nao existe"); esc("ruido", "x"); v("valor errado: avisa e nao muda", ate(lambda: len(avisos) == 2) and st.active_wake_words == {"hey_quiron"} and st.mic_noise_suppression == 3, avisos); avisos.clear()
# -- o Quiron cai: o mudo continua
lp.l.call_soon_threadsafe(tarefa.cancel); v("sem o Quiron os ajustes somem", ate(lambda: not p.ok and list(p.estados) == [vl.MUDO]), p.estados); v("e o mudo continua valendo", p.mudo(True) and st.muted); p.mudo(False)
num("volume", 10); v("ajuste sem dono avisa", len(avisos) == 1 and st.mic_volume == 100, avisos); avisos.clear()
cli2, tarefa = lp.faz(conduz()); v("Quiron volta: ajustes voltam sozinhos", ate(lambda: p.ok and len(p.estados) == 8, 8)); v("soquete so do dono", oct(os.stat(D + "/aj.sock").st_mode)[-3:] == "600")
# -- o programa de voz cai
async def derruba(): api._server.close(); await api._server.wait_closed()
lp.faz(derruba()); v("programa caiu: nao finge estado", ate(lambda: vl.MUDO not in p.estados)); v("mudo nao confirmado diz que nao deu", p.mudo(True) is False)
p.servico("switch/turn_on", {"entity_id": vl.MUDO}); v("e a pessoa e avisada", ate(lambda: avisos and "pode estar ouvindo" in avisos[0]), avisos); avisos.clear()
# -- um que aceita a ligacao e nao obedece; tambem ping e mensagem grande
pongs = []
async def surdo(w):
    await w.send(json.dumps({"event": "snapshot", "data": {"muted": False, "last_stt_text": "á" * 40000}})); await (await w.ping()); pongs.append(1); await w.wait_closed()
async def _sobe(): return await serve(surdo, "127.0.0.1", PORTA)
falso = lp.faz(_sobe()); v("volta sozinho, com mensagem grande", ate(lambda: est(vl.MUDO) == "off", 8)); v("responde ao ping", ate(lambda: pongs))
t = time.time(); p.servico("switch/turn_on", {"entity_id": vl.MUDO}); time.sleep(.5); v("enquanto nao confirma, a tela NAO diz mudo", est(vl.MUDO) == "off"); v("depois avisa", ate(lambda: avisos) and 2 < time.time() - t < 4, avisos)
print("ok", ok, "falhas", ruim, flush=True); os._exit(bool(ruim))
