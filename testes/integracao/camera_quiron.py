"""Camera por voz: Quiron de verdade + motor de verdade + camera de mentira. Uso, como som: python3 camera_quiron.py PASTA PORTA (como motor_quiron.py)"""
import json, os, shutil, socket, subprocess, sys, tempfile, time
B, A = os.path.abspath(sys.argv[1]), os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [A, A + "/../quiron", A + "/../../ct/opt/quiron"]; sys.dont_write_bytecode = True
D = tempfile.mkdtemp(prefix="cxcam-"); M = D + "/motor.sock"
os.environ.update(QUIRON_SOQUETE=D + "/q.sock", QUIRON_CAIXINHA=D + "/tela.sock", DISP_SOQUETE=M, QUIRON_SAIDAS="http://127.0.0.1:9", QUIRON_BLUETOOTH="unix:path=/nao-existe", QUIRON_DADOS=D, QUIRON_HUB="127.0.0.1:9", QUIRON_OLLAMA="127.0.0.1:9")
import lugares, musica, servico  # noqa: E402,E401
from casa_falsa import SomFalso, TelaFalsa, YTFalso  # noqa: E402
assert all(x.startswith(D) for x in (lugares.SOQUETE, lugares.CAIXINHA, lugares.DISPOSITIVOS))
json.dump({"camref000001": {"id": "id-camera-0001", "chave": "abcdefghij012345", "nome": "EKAZA", "categoria": "sp", "produto": "", "modelo": "", "local": True, "central": False, "tipo": "cam"}}, open(D + "/aparelhos.json", "w"))
ruim = 0
def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)
def ate(f, t=8):
    fim = time.time() + t
    while time.time() < fim:
        if f(): return True
        time.sleep(.1)
    return False
def ordem(o, **k):
    c = socket.create_connection(("127.0.0.1", int(sys.argv[2]))); c.sendall(json.dumps(dict(ap="id-camera-0001", o=o, **k)).encode()); r = json.loads(c.recv(65536)); c.close(); return r[0]
idas = lambda: [json.loads(x["178"])["data"]["mpId"] for x in ordem("x") if "178" in x and json.loads(x["178"])["type"] == 3]
liga = lambda: subprocess.Popen([sys.executable, "-B", B + "/falso.py"], env={**os.environ, "DISP_DADOS": D, "TUYA_CLIENTE": "x"}, stdout=subprocess.DEVNULL, stderr=open(D + "/err", "a"))
m = liga()
tela = TelaFalsa(D + "/tela.sock"); yt = YTFalso(); ym = musica.YTMusic(lambda: None, espera=2); ym.y.YTM = yt.url
s = servico.Servico(musica=ym, som=lambda *a: None, aparelhos=SomFalso().aparelhos()); s.comeca()
def diz(t, origem="microfone", ensaio=False):
    p = {"texto": t, "ensaio": ensaio, "voz": "nao", "origem": origem}; s.conversa.atende(p); return p["resposta"]
try:
    v("Quiron ligado ao motor", ate(lambda: s.motor.vivo))
    r = diz("vira a câmera para a garagem"); v("sem posicao guardada, diz isso", "nenhuma posição" in r and not idas(), r)
    for n, q, a in (("Garagem", "2", "carro"), ("Portão", "3", "")):
        s.motor._s.sendall((json.dumps({"faz": "ponto", "quer": "guarda", "ref": "camref000001", "nome": n, "apelidos": a, "v": q}) + "\n").encode())
    v("Quiron ve as posicoes do motor", ate(lambda: [p["nome"] for p in s.motor.pontos()] == ["Garagem", "Portão"]), s.motor.pontos())
    for t, n in (("vai para a garagem", "2"), ("vira a câmera para o portão", "3"), ("câmera no carro", "2")):
        a = len(idas()); i = time.time(); r = diz(t); v(f"{t} ({time.time() - i:.1f} s)", ate(lambda: len(idas()) > a, 3) and idas()[a:] == [n] and "Virando" in r, (r, idas()))
    a = idas()
    r = diz("vira a câmera para a piscina"); v("posicao que nao existe", "Não achei" in r and idas() == a, r)
    for o in ("alexa", "outra"):
        r = diz("vai para a garagem", o); v(f"de fora nao vira ({o})", "direto na caixinha" in r, r)
    r = diz("vai para a garagem", ensaio=True); v("ensaio nao vira", "Viraria" in r, r)
    m.terminate(); m.wait(); d = json.load(open(D + "/aparelhos.json"))      # como fica quando a camera apaga o lugar velho e nao confirma o novo
    for p in d["camref000001"]["pontos"]: p["n"] = "" if p["nome"] == "Garagem" else p["n"]
    json.dump(d, open(D + "/aparelhos.json", "w")); m = liga()
    v("a posicao ficou so com o nome", ate(lambda: any(p["nome"] == "Garagem" and p["sem_lugar"] for p in s.motor.pontos()), 20), s.motor.pontos()); a = idas()
    for e in (False, True):
        r = diz("vai para a garagem", ensaio=e); v("sem lugar: diz e nao vira", r == "A posição Garagem está sem lugar. Salve o lugar dela na página da câmera." and idas() == a, (r, idas()))
    # opcoes, do pedido falado ate a camera (de mentira) receber; ela comeca dormindo
    chegou = lambda dp: [x[dp] for x in ordem("x") if dp in x]
    for t, dp, quer in (("liga o holofote", "138", True), ("o holofote está ligado?", "138", None), ("desliga o holofote", "138", False), ("detecta som", "139", True), ("segue o movimento", "161", True), ("para de seguir movimento", "161", False), ("volume da câmera em 40", "160", 40), ("visão noturna em cores", "124", "color_mode"), ("sensibilidade do movimento alta", "106", "2")):
        n = len(chegou(dp)); i = time.time(); r = diz(t); novas = chegou(dp)[n:]; v(f"{t} ({time.time() - i:.1f} s) -> {r}", novas == ([] if quer is None else [quer]) and "não" not in r, novas)
    r = diz("liga a sirene"); v("sirene pergunta e nao toca", "Ligo mesmo?" in r and True not in chegou("159"), r); diz("não"); v("nao: nao toca", True not in chegou("159"))
    diz("liga a sirene"); r = diz("sim"); v("sim: a camera de mentira recebe", chegou("159") == [True], r); diz("para a sirene"); v("para a sirene", chegou("159") == [True, False], chegou("159"))
    for o in ("alexa", "outra"):
        n = len(ordem("x")); r = diz("liga o holofote", o); v(f"de fora nao mexe ({o})", "direto na caixinha" in r and len(ordem("x")) == n, r)
    n = len(chegou("116")); r = diz("vira a câmera um pouco para a esquerda"); v("gira e para", chegou("119")[-1:] == ["7"] and ate(lambda: len(chegou("116")) > n, 4), (r, ordem("x")[-3:])); a = idas()
    diz("acende a garagem"); time.sleep(.5); v("nada disso virou a camera", idas() == a, idas())
finally:
    m.terminate(); m.wait()
print("tudo certo" if not ruim else f"{ruim} falhas"); shutil.rmtree(D, ignore_errors=True); os._exit(bool(ruim))
