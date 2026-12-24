"""Motor de verdade (aparelhos de mentira) + servico Quiron de verdade, juntos. Tela e YT Music de mentira, IA fora do ar. Nada real e acionado.
Uso, como som: python3 motor_quiron.py PASTA PORTA   (PASTA tem falso.py, os .py do motor e libs; os testes do Quiron ficam em ../quiron)"""
import json, os, socket, subprocess, sys, tempfile, threading, time
B, A = os.path.abspath(sys.argv[1]), os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [A, A + "/../quiron", A + "/../../ct/opt/quiron"]; sys.dont_write_bytecode = True
D = tempfile.mkdtemp(prefix="cxint-"); M = D + "/motor.sock";
os.environ.update(QUIRON_SOQUETE=D + "/q.sock", QUIRON_CAIXINHA=D + "/tela.sock", DISP_SOQUETE=M, QUIRON_SAIDAS="http://127.0.0.1:9", QUIRON_BLUETOOTH="unix:path=/nao-existe", QUIRON_DADOS=D, QUIRON_HUB="127.0.0.1:9", QUIRON_OLLAMA="127.0.0.1:9")
import lugares, musica, servico  # noqa: E402,E401
from casa_falsa import SomFalso, TelaFalsa, YTFalso  # noqa: E402
assert all(x.startswith(D) for x in (lugares.SOQUETE, lugares.CAIXINHA, lugares.DISPOSITIVOS))
from casa import CASA  # noqa: E402
json.dump(CASA, open(D + "/aparelhos.json", "w"))
ruim = 0
def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)
def motor():
    return subprocess.Popen([sys.executable, "-B", B + "/falso.py"], env={**os.environ, "DISP_DADOS": D, "TUYA_CLIENTE": "x"}, stdout=subprocess.DEVNULL, stderr=open(D + "/err", "a"))
def ate(f, t=12):
    fim = time.time() + t
    while time.time() < fim:
        if f(): return True
        time.sleep(.1)
    return False
def ordem(a, o, **k):
    c = socket.create_connection(("127.0.0.1", int(sys.argv[2]))); c.sendall(json.dumps(dict(ap=a, o=o, **k)).encode()); r = json.loads(c.recv(9999)); c.close(); return r
m = motor(); tela = TelaFalsa(D + "/tela.sock"); yt = YTFalso(); ym = musica.YTMusic(lambda: None, espera=2); ym.y.YTM = yt.url
s = servico.Servico(musica=ym, som=lambda *a: None, aparelhos=SomFalso().aparelhos()); s.comeca()
def diz(t, ensaio=False, **k):
    p = {"texto": t, "ensaio": ensaio, "voz": "nao", **k}; s.conversa.atende(p); return p["resposta"]
dps = lambda a="id-interruptor-1": ordem(a, "x")[1]
try:
    v("o Quiron ve as luzes ligadas", ate(lambda: sum(l["ligado"] for l in s.motor.lista()) == 5), s.motor.lista())
    r = diz("acende o corredor"); v("acende e confirma", dps()["3"] is True and "Acendi" in r, r)
    r = diz("acende o balcão"); v("apelido chega na tecla certa", dps()["2"] is True, r)
    r = diz("apaga a luz do quarto"); v("ja apagada, nao mente", "já" in r, r)
    ordem("id-interruptor-1", "mexe", m={"1": False}); time.sleep(.5); r = diz("quais luzes estão acesas"); v("mexida por fora aparece", "Cozinha" not in r and "Corredor" in r, r)
    r = diz("acende a varanda"); v("aparelho mudo desde o inicio: diz que nao responde", "respond" in r, r)
    n = dict(dps()); diz("apaga o corredor", True); v("ensaio nao aciona", dps() == n)
    m.terminate(); m.wait(); ate(lambda: not s.motor.vivo); r = diz("apaga o corredor"); v("motor caiu: avisa", "não está respondendo" in r or "não respondeu" in r, r)
    m = motor(); v("motor voltou: religa sozinho", ate(lambda: s.motor.vivo and sum(l["ligado"] for l in s.motor.lista()) == 5))
    r = diz("acende o spot"); v("comanda de novo", dps()["2"] is True and "Acendi" in r, r)
    n = len(tela.ordens); diz("reinicia a interface", True); r = diz("sim"); v("pergunta feita em ensaio nao vira acao", not any("reinicia" in x for x in tela.ordens[n:]), r)
finally:
    m.terminate(); m.wait()
print("tudo certo" if not ruim else f"{ruim} falhas"); import shutil; shutil.rmtree(D, ignore_errors=True); os._exit(bool(ruim))
