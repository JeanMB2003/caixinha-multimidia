"""Controles da camera pelo app do Windows: casa_pc e o motor de verdade, com uma camera de mentira. So no Linux, sem instalar nada: python3 -B testes/casa/camera.py"""
import json, os, socket, sys, tempfile, threading, time
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ct", "opt"); T = tempfile.mkdtemp(); S = T + "/motor.sock"; ruim = 0
sys.path[:0] = [R + "/dispositivos", R + "/caixinha-bt", R + "/multimidia"]
os.environ.update(DISP_DADOS=T, DISP_SOQUETE=S, CX_VAR=T, CREDENTIALS_DIRECTORY=T, CAIXINHA_PC_PASTA=T)
CAM = {"138": False, "159": False, "160": 60, "105": False, "124": "auto", "161": False, "103": False, "104": True, "134": True, "106": "1", "139": False, "119": "1", "116": True, "178": "{}"}


class Fio:
    recebidos, surdo = [], False

    def __init__(self, a, acha, avisa):
        self.a, self.avisa, self.vals, self.ligado, self.texto, self.desde, self.olhado = a, avisa, {} if a["tipo"] == "cam" else {"1": True}, a["tipo"] != "cam", "Toque para ver" if a["tipo"] == "cam" else "", time.monotonic(), 0

    def manda(self, c):
        self.recebidos.append(c)
        if not self.surdo:
            self.vals = {**self.vals, **c}; threading.Timer(.05, self.avisa, (self, list(c))).start()

    def agora(self): return self.vals

    def acorda(self):      # a camera so liga quando alguem olha
        self.vals, self.ligado, self.texto = dict(CAM), True, "Ligado direto"; threading.Timer(.05, self.avisa, (self, list(CAM))).start()

    def fecha(self): pass


for n, x in (("tinytuya", {}), ("fio", {"Fio": Fio}), ("rede", {"Escuta": type("E", (), {"__init__": lambda s, a: setattr(s, "vistos", {})})}), ("conta", {"Falha": Exception})):
    sys.modules[n] = type(sys)(n); vars(sys.modules[n]).update(x)
K = {"chave": "CHAVESECRETA1234", "produto": "", "modelo": "", "categoria": "", "local": True, "central": False}
json.dump({"r1": {**K, "id": "luz1", "nome": "Garagem", "tipo": "int", "area": "Garagem", "teclas": {"1": {"num": "aa01"}}},
           "r2": {**K, "id": "cam1", "nome": "Câmera", "tipo": "cam", "area": "Garagem", "pontos": [{"id": "p1", "n": "1", "nome": "Portão", "apelidos": []}, {"id": "p2", "n": "", "nome": "Sem lugar", "apelidos": []}]}}, open(T + "/aparelhos.json", "w"))
import motor  # noqa: E402
m, ouve = motor.Motor(), socket.socket(socket.AF_UNIX); ouve.bind(S); ouve.listen(4)


def atende():
    while True:
        threading.Thread(target=motor.atende, args=(m, ouve.accept()[0]), daemon=True).start()


threading.Thread(target=atende, daemon=True).start()
import casa_pc  # noqa: E402
C, chegou = "camera.r2", Fio.recebidos


def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)


def ate(f, t=4):
    fim = time.time() + t
    while time.time() < fim:
        if f(): return True
        time.sleep(.03)
    return False


def recusa(d):
    try: casa_pc.faz({"id": C, **d}); return ""
    except casa_pc.Falha as e: return str(e)
    except ValueError: return "invalido"


cam = lambda: casa_pc.le()["cameras"].get(C) or {}      # noqa: E731
op = lambda dp: next((o["v"] for o in cam()["opcoes"] if o["dp"] == dp), None)      # noqa: E731
v("a camera vem a parte, com comodo e so as posicoes que tem lugar", ate(lambda: cam()) and cam()["area"] == "Garagem" and [p["nome"] for p in cam()["posicoes"]] == ["Portão"] and list(casa_pc.le()["itens"]) == ["light.aa01"], casa_pc.le())
v("dormindo nao e fora do ar, e nao aceita ligar nada", not cam()["fora"] and not cam()["ligado"] and "não respondeu" in recusa({"dp": "138", "v": True}) and not chegou, (cam(), chegou))
x = casa_pc.le()["v"]; casa_pc.faz({"id": C, "olha": True}); r = casa_pc.le(x, 5)
v("olhar acorda e as opcoes chegam sozinhas", r["v"] != x and ate(lambda: cam()["ligado"] and len(cam()["opcoes"]) == 11 and cam()["gira"]), cam())
casa_pc.faz({"id": C, "dp": "138", "v": True}); v("holofote", ate(lambda: op("138") is True) and chegou == [{"138": True}], chegou)
casa_pc.faz({"id": C, "dp": "124", "v": "ir_mode"}); casa_pc.faz({"id": C, "dp": "160", "v": 35}); v("visao noturna e volume", ate(lambda: op("124") == "ir_mode" and op("160") == 35), cam())
n = len(chegou); v("valor torto, opcao que ela nao tem e formatar cartao: recusa", all("não faz isso" in recusa(d) for d in ({"dp": "138", "v": 1}, {"dp": "160", "v": 0}, {"dp": "160", "v": True}, {"dp": "124", "v": "x"}, {"dp": "188", "v": "1"}, {"dp": "111", "v": True}, {"dp": ["138"], "v": True}, {"gira": "2"})) and len(chegou) == n, chegou[n:])
v("pedido vazio e camera que nao existe", recusa({}) == "invalido" and recusa({"on": True}) == "invalido" and "não está" in recusa({"id": "camera.nada", "olha": True}))
casa_pc.faz({"id": C, "gira": "3"}); v("gira e para sozinha sem renovar", ate(lambda: {"119": "3"} in chegou) and ate(lambda: chegou[-1] == {"116": True}, 6), chegou[n:])
n = len(chegou); casa_pc.faz({"id": C, "gira": "7"}); casa_pc.faz({"id": C, "gira": ""}); v("para ao soltar", ate(lambda: len(chegou) == n + 2 and chegou[-1] == {"116": True}, 1.5), chegou[n:])
casa_pc.faz({"id": C, "posicao": "p1"}); v("vai para a posicao", ate(lambda: '"mpId":"1"' in str(chegou[-1].get("178"))), chegou[-1]); v("posicao sem lugar", "não existe" in recusa({"posicao": "p2"}))
casa_pc.faz({"id": "light.aa01", "on": False}); v("as luzes seguem iguais", ate(lambda: chegou[-1] == {"1": False} and not casa_pc.le()["itens"]["light.aa01"]["on"]))
print("ruins", ruim, flush=True); os._exit(ruim > 0)
