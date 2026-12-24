"""Casa Web pelo motor, sem o Home Assistant: o motor e o servidor web de verdade, com aparelhos de mentira. So no Linux (soquete unix).
python3 testes/casa_motor.py          prova
python3 testes/casa_motor.py PORTA    deixa a pagina aberta 3 minutos, para olhar e tirar fotos"""
import json
import os
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ct", "opt")
pasta = tempfile.mkdtemp()
SOQ = pasta + "/motor.sock"
sys.dont_write_bytecode = True
sys.path[:0] = [R + "/caixinha-web", R + "/dispositivos"]


class Fio:
    """No lugar de fio.py: o aparelho e um dicionario e confirma depois de um instante."""
    VALS = {"luz3": {"1": True, "2": False, "3": True}, "lamp": {"20": True, "21": "white", "22": 604, "23": 500, "24": "000003e803e8"}, "toma": {"1": True}, "fora": {}, "novo": {"1": False, "2": False, "3": False},
            "olho": {"138": False, "159": False, "160": 60, "105": False, "124": "auto", "134": True, "119": "1", "116": True, "178": "", "110": "x"}}
    surdo, recebidos = False, []

    def __init__(self, a, acha, avisa):
        self.a, self.avisa, self.vals, self.ligado, self.texto, self.desde, self.olhado = a, avisa, dict(self.VALS[a["id"]]), a["id"] not in ("fora", "olho"), "Toque para ver" if a["id"] == "olho" else "Ligado direto", time.monotonic(), 0

    def manda(self, c):
        self.recebidos.append((self.a["id"], c))
        if not self.surdo:
            threading.Timer(.05, self.muda, (c,)).start()

    def muda(self, c):
        self.vals = {**self.vals, **c}
        self.avisa(self, list(c))

    def agora(self):
        return self.vals

    def acorda(self):
        if self.a["id"] == "olho":
            self.ligado, self.texto = True, "Ligado direto"
            threading.Timer(.1, self.avisa, (self, [])).start()

    def fecha(self):
        pass


class Escuta:
    def __init__(self, avisa):
        self.vistos = {}


for nome, tem in (("tinytuya", {}), ("fio", {"Fio": Fio}), ("rede", {"Escuta": Escuta}), ("conta", {"Falha": Exception})):
    sys.modules[nome] = type(sys)(nome)
    vars(sys.modules[nome]).update(tem)
K = {"chave": "CHAVESECRETA1234", "produto": "", "modelo": "", "categoria": "", "local": True, "central": False}
MEUS = {"r1": {**K, "id": "luz3", "nome": "Interruptor da frente", "tipo": "int", "area": "Cozinha", "teclas": {
            "1": {"num": "aa01", "nome": "Lâmpada Cozinha"}, "2": {"num": "aa02", "nome": "Spot"}, "3": {"num": "aa03", "nome": "Corredor", "area": "Corredor"}}},
        "r2": {**K, "id": "lamp", "nome": "Lâmpada do quarto", "tipo": "lam", "area": "Quarto", "teclas": {"20": {"num": "aa04"}}},
        "r3": {**K, "id": "toma", "nome": "Cafeteira", "tipo": "tom", "area": "Cozinha", "teclas": {"1": {"num": "aa05"}}},
        "r4": {**K, "id": "fora", "nome": "Spot", "tipo": "int", "area": "Quintal", "teclas": {"1": {"num": "aa06"}}},
        "r5": {**K, "id": "olho", "nome": "Câmera Garagem", "tipo": "cam", "area": "Garagem", "teclas": {}, "pontos": [{"id": "p1", "n": "2", "nome": "Portão", "apelidos": []}]}}
json.dump(MEUS, open(pasta + "/aparelhos.json", "w"))
os.environ.update(DISP_DADOS=pasta, DISP_SOQUETE=SOQ, CXWEB_MOTOR=SOQ, CREDENTIALS_DIRECTORY=pasta, STATE_DIRECTORY=pasta, CXWEB_VAR=pasta, CXWEB_BT=R + "/caixinha-bt", CXWEB_MULTI=R + "/multimidia", CXWEB_CX="http://127.0.0.1:9", CXWEB_PC="http://127.0.0.1:9")
import dados  # noqa: E402
import entrada  # noqa: E402
import motor  # noqa: E402
import servidor  # noqa: E402
import troca  # noqa: E402

m = motor.Motor()
ouve, ligados = socket.socket(socket.AF_UNIX), []


def atende():
    ouve.bind(SOQ)
    ouve.listen(8)
    while True:
        try:
            c = ouve.accept()[0]
        except OSError:
            return
        ligados.append(c)
        threading.Thread(target=motor.atende, args=(m, c), daemon=True).start()


threading.Thread(target=atende, daemon=True).start()
servidor.H.porta, servidor.H.casa = entrada.Entrada("24681357", pasta), dados.Casa(pasta)
porta = int(sys.argv[1]) if len(sys.argv) > 1 else 0
s = servidor.Servidor(("127.0.0.1", porta), servidor.H)
threading.Thread(target=s.serve_forever, daemon=True).start()
if porta:
    Fio.surdo = "surdo" in sys.argv      # aparelhos que nao confirmam
    print("pronto", flush=True)
    time.sleep(180)
    sys.exit()
W = f"http://127.0.0.1:{s.server_port}"


def pede(rota, d=None, ck=""):
    c = {"Cookie": ck, **({"Content-Type": "application/json", "X-Caixinha": "1", "Origin": W} if d is not None else {})}
    try:
        with urllib.request.urlopen(urllib.request.Request(W + rota, None if d is None else json.dumps(d).encode(), c), timeout=8) as f:
            return f.status, json.loads(f.read()), f.headers
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), e.headers


def confere(nome, certo):
    print("ok  " if certo else "ERRO", nome)
    confere.erros += not certo


confere.erros = 0
time.sleep(.5)
confere("sem PIN nao ve nem manda", pede("/api/estado")[0] == 401 and pede("/api/luz", {"id": "aa02", "on": True})[0] == 401 and not Fio.recebidos)
ck = pede("/api/entrar", {"pin": "24681357"})[2]["Set-Cookie"].split(";")[0]
ve = lambda: pede("/api/estado", ck=ck)[1]      # noqa: E731
luz = lambda i, on, **k: pede("/api/luz", {"id": i, "on": on, **k}, ck)      # noqa: E731
uma = lambda i: next(x for x in ve()["luzes"] if x["id"] == i)      # noqa: E731
e = ve()
confere("luzes pelo num; nome repetido ganha o comodo", [(x["id"], x["nome"]) for x in e["luzes"]] == [("aa03", "Corredor"), ("aa01", "Lâmpada Cozinha"), ("aa04", "Lâmpada do quarto"), ("aa02", "Spot (Cozinha)"), ("aa06", "Spot (Quintal)")])
confere("aparelho sumido aparece sem resposta", uma("aa06")["fora"] and not uma("aa06")["on"])
confere("tomada so para ver, e o que falta aparece", [x["nome"] for x in e["casa"]["tomadas"]] == ["Cafeteira"] and [x["nome"] for x in e["casa"]["falta"]] == ["Portões", "Energia", "Sensores"])
confere("chave, ID, ref e QR nao chegam ao navegador", not any(x in json.dumps(e) for x in ("CHAVESECRETA", "luz3", '"r1"', '"qr"', '"ref"')))
confere("acende e confirma", luz("aa02", True)[0] == 200 and Fio.recebidos[-1] == ("luz3", {"2": True}) and uma("aa02")["on"])
confere("apaga", luz("aa02", False)[0] == 200 and not uma("aa02")["on"])
confere("brilho", luz("aa04", True, brilho=30)[0] == 200 and Fio.recebidos[-1] == ("lamp", {"20": True, "22": 300}) and abs(uma("aa04")["brilho"] - 30) <= 1)
confere("brilho no minimo e no maximo", all(luz("aa04", True, brilho=b)[0] == 200 for b in (1, 100, 60)))
confere("cor", luz("aa04", True, cor="#00ff00")[0] == 200 and Fio.recebidos[-1] == ("lamp", {"20": True, "21": "colour", "24": "007703e80258"}) and uma("aa04")["cor"])
confere("tom", luz("aa04", True, tom=.25)[0] == 200 and Fio.recebidos[-1] == ("lamp", {"20": True, "21": "white", "23": 250}) and uma("aa04")["cor"] == "" and uma("aa04")["tom"] == .25)
n = len(Fio.recebidos)
confere("ja estava assim: nao manda de novo", luz("aa01", True)[0] == 200 and len(Fio.recebidos) == n)
confere("inventada, sumida e pedido torto nao passam", [luz(*x)[0] for x in (("zz", True), ("aa06", True), ("aa01", 1))] == [400, 409, 400] and len(Fio.recebidos) == n)
toma = lambda: next(x for x in ve()["casa"]["tomadas"] if x["id"] == "aa05")      # noqa: E731
era = toma()["on"]
confere("tomada liga e desliga, confirmada", all(luz("aa05", v)[0] == 200 and Fio.recebidos[-1] == ("toma", {"1": v}) and toma()["on"] == v for v in (not era, era)) and toma()["tm"] and not uma("aa01")["tm"])
n = len(Fio.recebidos)
confere("tomada so liga e desliga", luz("aa05", True, brilho=50)[0] == 400 and len(Fio.recebidos) == n)
cm = lambda **d: pede("/api/camera", {"id": "r5", **d}, ck)[0]      # noqa: E731
tuya = lambda: ve()["casa"]["cameras"][0]      # noqa: E731
op = lambda dp: next(o["v"] for o in tuya()["opcoes"] if o["dp"] == dp)      # noqa: E731
da = lambda: [c for i, c in Fio.recebidos if i == "olho"]      # noqa: E731
confere("camera: acorda e liga o holofote", tuya()["sit"] == "dorme" and cm(faz="muda", dp="138", v=True) == 200 and da() == [{"138": True}] and op("138") is True)
confere("camera: sirene so com o sim; desliga direto", cm(faz="muda", dp="159", v=True) == 409 and len(da()) == 1 and cm(faz="muda", dp="159", v=True, sim=True) == 200 and op("159") is True and cm(faz="muda", dp="159", v=False) == 200 and op("159") is False)
confere("camera: volume e noite", cm(faz="muda", dp="160", v=25) == 200 and cm(faz="muda", dp="124", v="ir_mode") == 200 and (op("160"), op("124")) == (25, "ir_mode"))
k = len(da())
confere("camera: o que nao e da lista nao sai", [cm(faz="muda", dp=d, v=v) for d, v in (("110", "y"), ("116", True), ("138", "on"), ("160", 200))] == [400] * 4 and len(da()) == k)
confere("camera: gira e o motor manda parar", [pede("/api/gira", {"cam": "r5", "para": p}, ck)[0] for p in ("cima", "para")] == [200, 200] and time.sleep(.6) is None and da()[k:] == [{"119": "1"}, {"116": True}])
confere("camera: vai para a posicao", cm(faz="vai", posicao="p1") == 200 and time.sleep(.4) is None and json.loads(da()[-1]["178"]) == {"type": 3, "data": {"mpId": "2"}})
n = len(Fio.recebidos)
confere("nada alem de luz chega ao motor", all(400 <= pede("/api/" + r, {"ref": "r1", "faz": "tira"}, ck)[0] < 500 for r in ("tira", "qr", "configura", "manda", "luz")) and set(m.meus) == set(MEUS))
Fio.surdo = True
confere("aparelho que nao confirma: avisa", luz("aa02", True) [:2] == (409, {"erro": "Spot não respondeu"}) and not uma("aa02")["on"])
Fio.surdo = False
m.p_configura("r1", nome="Outro nome", teclas={"2": {"nome": "Balcão"}})
time.sleep(.2)
confere("renomeou: mesma luz", uma("aa02")["nome"] == "Balcão" and luz("aa02", True)[0] == 200)
nome = lambda i, n: pede("/api/nome", {"id": i, "nome": n}, ck)[0]      # noqa: E731
confere("nome pela pagina: so a tecla", nome("aa02", "Pia") == 200 and uma("aa02")["nome"] == "Pia" and uma("aa01")["nome"] == "Lâmpada Cozinha" and m.meus["r1"]["nome"] == "Outro nome")
confere("nome da lampada: o do aparelho, e fica no disco", nome("aa04", "Abajur") == 200 and uma("aa04")["nome"] == "Abajur" and json.load(open(pasta + "/aparelhos.json"))["r2"]["nome"] == "Abajur")
confere("aparelho de uma luz, mesmo fora do ar", nome("aa06", "Varanda") == 200 and uma("aa06")["nome"] == "Varanda" and m.meus["r4"]["nome"] == "Varanda")
confere("nome repetido: o comodo aparece, o puro nao muda", nome("aa06", "Pia") == 200 and (uma("aa06")["nome"], uma("aa06")["puro"]) == ("Pia (Quintal)", "Pia"))
confere("tomada nao troca por aqui", nome("aa05", "X") == 400)
m._muda("r1", troca.aplica(m.meus["r1"], {**K, "id": "novo", "nome": "N", "tipo": "int"}, Fio.VALS["novo"], {"aa01": "3", "aa02": "1", "aa03": "2"}))
m.avisa()
time.sleep(.2)
confere("substituiu o aparelho e a tecla: mesma luz", luz("aa02", True)[0] == 200 and Fio.recebidos[-1] == ("novo", {"1": True}) and uma("aa02")["on"])
m.fios["r1"].muda({"3": True})
time.sleep(.2)
confere("mudou no interruptor da parede: aparece", uma("aa01")["on"])
confere("luz no inicio", pede("/api/arrumacao", {"icones": ["luz:aa02"]}, ck)[0] == 200 and ve()["icones"] == ["luz:aa02"])
ouve.close()
os.unlink(SOQ)
motor.corta(ligados[0])
time.sleep(.5)
e = ve()
confere("motor caiu: tudo sem resposta, nada inventado", all(x["fora"] and not x["on"] for x in e["luzes"]) and "luzes" in e["erros"] and luz("aa02", False)[0] == 409 and nome("aa02", "Y") == 409)
ouve = socket.socket(socket.AF_UNIX)
threading.Thread(target=atende, daemon=True).start()
time.sleep(3.5)
confere("motor voltou: a pagina volta sozinha", not uma("aa02")["fora"] and "luzes" not in ve()["erros"])
print("tudo certo" if not confere.erros else f"{confere.erros} erro(s)")
sys.stdout.flush()
os._exit(bool(confere.erros))
