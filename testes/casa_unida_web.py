"""Casa Web com o Tuya Local dentro: motor, regras (aparelhos_pc.py) e servidor de verdade; aparelhos e conta Tuya de mentira. So no Linux (soquete unix).
python3 testes/casa_unida_web.py          prova
python3 testes/casa_unida_web.py PORTA    deixa a pagina aberta 4 minutos. Em PORTA+1, /escaneou, /mexe?id=&dp=&v=, /some?id=, /volta?id= e /fez mexem nos aparelhos de mentira"""
import json
import os
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ct", "opt")
pasta = tempfile.mkdtemp()
SOQ = pasta + "/motor.sock"
sys.dont_write_bytecode = True
sys.path[:0] = [R + "/caixinha-web", R + "/dispositivos"]
VALS = {"luz3": {"1": True, "2": False, "3": False, "16": True}, "lamp": {"20": True, "21": "white", "22": 604, "23": 500, "24": "000003e803e8"}, "toma": {"1": True, "19": 8420}, "vara": {"1": True}, "cort": {"1": "stop"}, "port": {"1": "stop"},
        "sens": {"18": 3310, "19": 4200, "20": 1270}, "olho": {"138": False, "159": False, "160": 60, "105": False, "124": "auto", "134": True, "119": "1", "116": True, "178": "{}", "110": "x"},
        "nova": {"20": False, "21": "white", "22": 500, "23": 500}, "tres": {"1": False, "2": False, "3": False}, "var2": {"1": False}}
vistos = {i: {"ip": "127.0.0.1", "versao": 3.3, "produto": "pvar" if i.startswith("var") else "", "quando": 0} for i in VALS if i != "vara"}


class Fio:
    """No lugar de fio.py: o aparelho e um dicionario e confirma depois de um instante."""
    recebidos, todos = [], {}

    def __init__(self, a, acha, avisa):
        self.a, self.i, self.avisa, self.vals, self.desde, self.olhado = a, a["id"], avisa, dict(VALS[a["id"]]), time.monotonic(), 0
        self.sono = a["tipo"] == "cam"
        self.ligado, self.texto = False, "Toque para ver" if self.sono else "Fora da rede"
        self.todos.setdefault(self.i, []).append(self)
        if self.i in vistos and not self.sono:
            threading.Timer(.1, self.liga).start()

    def liga(self):
        if self.i in vistos:
            self.ligado, self.texto = True, "Ligado direto"
            self.avisa(self, [])

    acorda = liga

    def cai(self):
        self.ligado, self.texto, self.desde = False, "Fora da rede", time.monotonic()
        self.avisa(self, [])

    def manda(self, c):
        self.recebidos.append((self.i, c))
        p = json.loads(c["178"])["type"] if "178" in c else 0
        c = {"178": json.dumps({"type": p, "data": {"error": 0, "num": 1, "sum": 1, "mpId": "5"}})} if p else c
        threading.Timer(1 if p in (1, 2) else .05, self.muda, (c,)).start()

    def muda(self, c):
        self.vals = {**self.vals, **c}
        VALS[self.i] = self.vals
        self.avisa(self, list(c))

    def agora(self):
        return self.vals

    def fecha(self):
        self.avisa = lambda *a: None


class Escuta:
    def __init__(self, avisa):
        self.vistos = vistos


class Conta:
    class Falha(Exception):
        pass
    escaneado = False

    @staticmethod
    def pede_qr(codigo):
        if codigo == "errado1":
            raise Conta.Falha("A Tuya não aceitou esse código. Confira no app e tente de novo")
        return "FICHA" + "x" * 30

    @staticmethod
    def escaneou(q, codigo):
        return {"ok": 1} if Conta.escaneado else None

    @staticmethod
    def aparelhos(r, codigo):
        a = lambda i, nome, cat, **k: {"id": i, "chave": "CHAVESECRETA5678", "nome": nome, "categoria": cat, "produto": "", "modelo": "", "local": True, "central": False, **k}      # noqa: E731
        return [a("nova", "Lâmpada nova", "dj"), a("tres", "Interruptor novo", "kg"), a("var2", "Interruptor branco", "kg", produto="pvar"), a("luz3", "Interruptor da frente", "kg", chave=K["chave"]), a("ima", "Sensor de porta", "mcs", central=True)]


for nome, tem in (("tinytuya", {}), ("fio", {"Fio": Fio}), ("rede", {"Escuta": Escuta}), ("conta", {k: getattr(Conta, k) for k in ("Falha", "pede_qr", "escaneou", "aparelhos")})):
    sys.modules[nome] = type(sys)(nome)
    vars(sys.modules[nome]).update(tem)
K = {"chave": "CHAVESECRETA1234", "produto": "", "modelo": "", "categoria": "", "local": True, "central": False, "pronto": True}
MEUS = {"r1": {**K, "id": "luz3", "nome": "Interruptor da frente", "tipo": "int", "categoria": "kg", "area": "Cozinha", "teclas": {"1": {"num": "aa01", "nome": "Cozinha"}, "2": {"num": "aa02", "nome": "Bancada", "apelidos": ["balcão"]}, "3": {"num": "aa03"}}},
        "r2": {**K, "id": "lamp", "nome": "Abajur", "tipo": "lam", "area": "Quarto", "teclas": {"20": {"num": "aa04"}}},
        "r3": {**K, "id": "toma", "nome": "Cafeteira", "tipo": "tom", "area": "Cozinha", "teclas": {"1": {"num": "aa05"}}},
        "r4": {**K, "id": "vara", "nome": "Varanda", "tipo": "int", "produto": "pvar", "area": "Quintal", "teclas": {"1": {"num": "aa06"}}},
        "r5": {**K, "id": "olho", "nome": "Câmera Garagem", "tipo": "cam", "area": "Garagem", "teclas": {}, "pontos": [{"id": "p1", "n": "2", "nome": "Portão", "apelidos": []}]},
        "r6": {**K, "id": "cort", "nome": "Cortina da sala", "tipo": "cor", "area": "Sala", "teclas": {}},
        "r7": {**K, "id": "port", "nome": "Portão da garagem", "tipo": "cor", "area": "Garagem", "teclas": {}},
        "r8": {**K, "id": "sens", "nome": "Medidor da caixa", "tipo": "out", "area": "Quintal", "teclas": {}}}
json.dump(MEUS, open(pasta + "/aparelhos.json", "w"))
os.environ.update(DISP_DADOS=pasta, DISP_SOQUETE=SOQ, CXWEB_MOTOR=SOQ, CREDENTIALS_DIRECTORY=pasta, STATE_DIRECTORY=pasta, CXWEB_VAR=pasta, CXWEB_BT=R + "/caixinha-bt", CXWEB_MULTI=R + "/multimidia", CXWEB_CX="http://127.0.0.1:9", CXWEB_PC="http://127.0.0.1:9")


def foto():
    """Um Frigate de mentira com a camera Garagem e uma foto parada."""
    class F(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            c = self.path.split("?")[0]
            b = open(os.environ["FOTO"], "rb").read() if c.endswith(".jpg") and os.environ.get("FOTO") else json.dumps({"cameras": {"garagem": {"detect": {"width": 640, "height": 360}}}} if c == "/api/config" else [] if "events" in c else {}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
    s = ThreadingHTTPServer(("127.0.0.1", 0), F)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_port


open(pasta + "/frigate.env", "w").write(f"FRIGATE_URL=http://127.0.0.1:{foto()}\n")
import dados  # noqa: E402
import entrada  # noqa: E402
import motor  # noqa: E402
import servidor  # noqa: E402

motor.SUMIDO = 1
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


def mexe(o, **k):
    """O que uma pessoa ou a rede fariam com os aparelhos de mentira."""
    i = k.get("id")
    if o == "escaneou":
        Conta.escaneado = k.get("v", "true") == "true"
    elif o == "mexe":
        Fio.todos[i][-1].muda({k["dp"]: json.loads(k["v"])})
    elif o == "some":
        vistos.pop(i, None)
        for f in Fio.todos[i]:
            f.cai()
    elif o == "volta":
        vistos[i] = {"ip": "127.0.0.1", "versao": 3.3, "produto": "", "quando": 0}
        Fio.todos[i][-1].liga()
    return Fio.recebidos


threading.Thread(target=atende, daemon=True).start()
servidor.H.porta, servidor.H.casa = entrada.Entrada("24681357", pasta), dados.Casa(pasta)
porta = int(sys.argv[1]) if len(sys.argv) > 1 else 0
s = servidor.Servidor(("127.0.0.1", porta), servidor.H)
threading.Thread(target=s.serve_forever, daemon=True).start()
if porta:
    class Ordens(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            b = json.dumps(mexe(u.path[1:], **dict(urllib.parse.parse_qsl(u.query)))).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", porta + 1), Ordens).serve_forever, daemon=True).start()
    print("pronto", flush=True)
    time.sleep(240)
    os._exit(0)
W, tudo = f"http://127.0.0.1:{s.server_port}", []


def pede(rota, d=None, ck=""):
    c = {"Cookie": ck, **({"Content-Type": "application/json", "X-Caixinha": "1", "Origin": W} if d is not None else {})}
    try:
        with urllib.request.urlopen(urllib.request.Request(W + rota, None if d is None else json.dumps(d).encode(), c), timeout=30) as f:
            r = f.status, f.read(), f.headers
    except urllib.error.HTTPError as e:
        r = e.code, e.read(), e.headers
    tudo.append(r[1].decode())
    return r[0], json.loads(r[1]), r[2]


def confere(nome, certo, x=""):
    print("ok  " if certo else "ERRO", nome, "" if certo else str(x)[:700], flush=True)
    confere.erros += not certo


def ate(f, t=6):
    fim = time.time() + t
    while time.time() < fim:
        try:
            if f():
                return True
        except (KeyError, TypeError, StopIteration, IndexError):
            pass
        time.sleep(.05)
    return False


confere.erros = 0
entra = lambda: pede("/api/entrar", {"pin": "24681357"})[2]["Set-Cookie"].split(";")[0]      # noqa: E731
A, B = entra(), entra()
le = lambda k=A, q="": pede("/api/aparelhos" + q, ck=k)[1]      # noqa: E731
um = lambda ref: next(a for a in le()["aparelhos"] if a["ref"] == ref)      # noqa: E731
cad = lambda k=A: le(k)["cadastro"]      # noqa: E731
F = lambda faz, k=A, **d: pede("/api/aparelhos", {**d, "faz": faz}, k)[:2]      # noqa: E731
casa = lambda: pede("/api/estado", ck=A)[1]["casa"]      # noqa: E731
outro = lambda i: next(x for x in casa()["outros"] if x["id"] == i)      # noqa: E731
cortina = lambda **d: pede("/api/cortina", d, A)[:2]      # noqa: E731

confere("sem entrar nao ve nem pede", pede("/api/aparelhos")[0] == 401 and pede("/api/aparelhos", {"faz": "olha", "ref": "r1"})[0] == 401 and pede("/api/cortina", {"id": "r6", "faz": "abre"})[0] == 401)
confere("a senha do PC nao entra aqui", pede("/api/aparelhos", ck="Bearer x")[0] == 401 and pede("/pc/aparelhos", ck=A)[0] == 404)
confere("pronto", ate(lambda: um("r1")["ligado"] and um("r6")["ligado"] and um("r4")["fora"]), le())
t = {x["dp"]: x for x in um("r1")["teclas"]}
confere("o id da tecla e o da luz na pagina", t["2"]["id"] == "aa02" and t["2"]["apelidos"] == ["balcão"] and t["3"]["sem_nome"], t)
# cortina, portao e medidor
o = {x["id"]: x for x in casa()["outros"]}
confere("cortina e medidor na Casa, sem ref nem chave", list(o) == ["r6", "r8", "r7"] and o["r8"]["medidas"] and not any("ref" in x for x in o.values()) and [o[i]["pergunta"] for i in ("r6", "r7", "r8")] == [False, True, False], o)
confere("consumo na tomada", casa()["tomadas"][0]["consumo"] == "842 W", casa()["tomadas"])
confere("cortina abre, para e fecha", [cortina(id="r6", faz=x)[0] for x in ("abre", "para", "fecha")] == [200] * 3 and [c for i, c in Fio.recebidos if i == "cort"] == [{"1": "open"}, {"1": "stop"}, {"1": "close"}], Fio.recebidos)
confere("portao: sem o sim nao abre nem fecha", [cortina(id="r7", faz=x) for x in ("abre", "fecha")] == [(409, {"erro": "Confirme antes"})] * 2 and not any(i == "port" for i, _ in Fio.recebidos))
confere("portao: parar vai direto, abrir com o sim", cortina(id="r7", faz="para")[0] == 200 and cortina(id="r7", faz="abre", sim=True)[0] == 200 and [c for i, c in Fio.recebidos if i == "port"] == [{"1": "stop"}, {"1": "open"}])
confere("portao: nao da a volta pelo teste", F("testa", ref="r7", dp="1", v="open")[0] == 400 and len([1 for i, _ in Fio.recebidos if i == "port"]) == 2)
confere("cortina torta", [cortina(**x)[0] for x in ({"id": "r6", "faz": "x"}, {"id": "r1", "faz": "abre"}, {"faz": "abre"}, {"id": ["r6"], "faz": ["abre"]})] == [400] * 4)
# ajustes
r = F("configura", ref="r1", teclas={"3": {"nome": "Pia", "area": "Copa", "apelidos": "torneira, cuba", "uso": "luz"}})
confere("nome, comodo e apelidos da tecla", r[0] == 200 and (x := {y["dp"]: y for y in um("r1")["teclas"]}["3"])["nome"] == "Pia" and x["area"] == "Copa" and x["apelidos"] == ["torneira", "cuba"], r)
confere("nome vazio, tipo e pedido que nao existem", [F("configura", ref="r1", nome=" ")[0], F("configura", ref="r1", tipo="x")[0], F("nada")[0], F("_manda")[0], F("configura", ref="r1", teclas=[1])[0]] == [409, 400, 400, 400, 400])
confere("a mao, so na tela da caixinha", F("amao", id="x" * 20, chave="y" * 16)[0] == 409)
confere("inverter", F("configura", ref="r6", inverte=True)[0] == 200 and cortina(id="r6", faz="abre")[0] == 200 and ate(lambda: Fio.recebidos[-1] == ("cort", {"1": "close"})), Fio.recebidos[-1])
# espera
time.sleep(.3)
v = le()["v"]
threading.Timer(.4, mexe, ("mexe",), {"id": "luz3", "dp": "2", "v": "true"}).start()
t0 = time.time()
x = le(q=f"?v={v}&espera=10")
confere("a espera responde quando alguem mexe", x["v"] != v and .3 < time.time() - t0 < 3 and ate(lambda: um("r1")["apertou"]["dp"] == "2"), (x["v"], v, time.time() - t0))
# um cadastro por vez, da sessao que comecou
r = F("comeca", codigo="errado1")
confere("codigo recusado: o motivo da Tuya", ate(lambda: "não aceitou" in (cad().get("erro") or r[1].get("erro", ""))), (r, cad()))
confere("comeca e mostra o QR", F("comeca", codigo="certo123")[0] == 200 and ate(lambda: cad()["fase"] == "qr" and cad()["qr"].startswith("tuyaSmart")), cad())
confere("a outra sessao so sabe que ha um: nada de QR", cad(B) == {"ativo": True, "meu": False, "onde": "computador"}, cad(B))
r = F("comeca", B, codigo="certo123")
confere("a outra e recusada e o primeiro continua", r[0] == 409 and r[1]["ocupado"] == "computador" and cad()["fase"] == "qr", r)
confere("quem nao comecou nao guarda nem cancela", F("guarda", B, refs=["x"])[1].get("acabou") is True and F("cancela", B)[0] == 200 and cad()["fase"] == "qr")
confere("mesmo assim: a outra assume e a primeira sabe", F("comeca", B, codigo="certo123", mesmo_assim=True)[0] == 200 and ate(lambda: cad(B)["fase"] == "qr") and not cad()["meu"] and cad()["erro"], cad())
pede("/api/sair", {}, B)
confere("saiu da pagina: o cadastro dela acaba", ate(lambda: not cad()["ativo"] and m.fase == ""), cad())
# adicionar
mexe("escaneou")
F("comeca", codigo="certo123")
confere("achados", ate(lambda: cad()["fase"] == "achados", 8), cad())
a = {x["nome"]: x for x in cad()["achados"]}
confere("novo, guardado e o que nao da", a["Lâmpada nova"]["pode"] and a["Interruptor da frente"]["guardado"] and not a["Sensor de porta"]["pode"], a)
r = F("guarda", refs=[a["Lâmpada nova"]["ref"], a["Interruptor novo"]["ref"]])
confere("guarda e diz quem entrou", r[0] == 200 and len(r[1]["novos"]) == 2 and not cad()["ativo"], r)
nova = next(x for x in r[1]["novos"] if um(x)["tipo"] == "lam")
confere("da nome", ate(lambda: um(nova)["ligado"]) and F("configura", ref=nova, nome="Corredor", area="Sala", pronto=True)[0] == 200 and any(x["nome"] == "Corredor" and x["area"] == "Sala" for x in pede("/api/estado", ck=A)[1]["luzes"]))
confere("aparelho novo nao entra no deck sozinho", pede("/api/estado", ck=A)[1]["deck"] is None)
confere("deck aceita cortina e medidor", pede("/api/deck", {"itens": ["musica", "ap:r6", "ap:r8"]}, A)[0] == 200 and pede("/api/deck", {"itens": ["ap:../x"]}, A)[0] == 400)
# substituir
confere("sugere o parecido que apareceu", ate(lambda: um("r4")["sugere"]), um("r4"))
F("comeca", codigo="certo123", lugar="r4")
confere("substituir: escolher", ate(lambda: cad()["fase"] == "achados" and cad()["lugar"] == "r4", 8), cad())
novo = next(x for x in cad()["achados"] if x["nome"] == "Interruptor branco")
confere("o do mesmo modelo serve", novo["igual"] == "modelo" and not novo["motivo"], novo)
confere("confere", F("escolhe", novo=novo["ref"])[0] == 200 and ate(lambda: cad()["troca"]["ligado"] and cad()["troca"]["mapa"]), cad())
confere("prova o novo", F("prova", dp="1", v=True)[0] == 200 and ate(lambda: ("var2", {"1": True}) in Fio.recebidos))
mapa = cad()["troca"]["mapa"]
r = F("troca", mapa=mapa)
confere("trocar sem certeza: recusado no servidor", r[0] == 409 and r[1]["confirma"] is True and cad()["fase"] == "confere" and m.meus["r4"]["id"] == "vara", r)
confere("troca, e a luz e a mesma", F("troca", mapa=mapa, certeza=True)[0] == 200 and cad()["fase"] == "trocado" and um("r4")["teclas"][0]["id"] == "aa06" and um("r4")["trocado"] and m.meus["r4"]["id"] == "var2", cad())
F("cancela")
confere("desfazer: recusado sem certeza, feito com ela", F("desfaz", ref="r4")[1].get("confirma") is True and m.meus["r4"]["id"] == "var2" and F("desfaz", ref="r4", certeza=True)[0] == 200 and m.meus["r4"]["id"] == "vara")
# posicoes da camera
F("olha", ref="r5")
P = lambda **d: F("posicao", ref="r5", **d)      # noqa: E731
nomes = lambda: [p["nome"] for p in um("r5")["posicoes"]]      # noqa: E731
confere("olhar acorda a camera", ate(lambda: um("r5")["ligado"]))
confere("salva o lugar de agora", P(quer="salva", nome="Carro")[0] == 200 and ate(lambda: "Carro" in nomes()), um("r5"))
r = P(quer="guarda", v="2", nome="Outro")
confere("numero que ja tem nome: motivo", r[0] == 409 and "já é" in r[1]["erro"], r)
i = next(p["id"] for p in um("r5")["posicoes"] if p["nome"] == "Carro")
n = len(Fio.recebidos)
confere("trocar, apagar e tirar da lista: so com certeza", all(P(quer=q, id=i)[1].get("confirma") is True for q in ("troca", "apaga", "esquece")) and len(Fio.recebidos) == n and "Carro" in nomes())
confere("apaga", P(quer="apaga", id=i, certeza=True)[0] == 200 and ate(lambda: "Carro" not in nomes()), nomes())
# tirar
confere("tirar sem certeza: recusado", F("tira", ref=nova)[1].get("confirma") is True and nova in m.meus and F("tira", ref=nova, certeza="sim")[0] == 409 and nova in m.meus)
confere("tira", F("tira", ref=nova, certeza=True)[0] == 200 and nova not in m.meus and F("tira", ref=nova, certeza=True)[0] == 409)
confere("NENHUMA CHAVE saiu em resposta nenhuma", not any("CHAVESECRETA" in x or '"chave"' in x or '"luz3"' in x for x in tudo))
F("comeca", codigo="certo123")
ouve.close()
for c in ligados:
    c.shutdown(2)
confere("motor caiu: diz, e o cadastro acaba", ate(lambda: not le()["ok"] and not cad()["ativo"] and "contato" in cad()["erro"] and all(x["fora"] for x in casa()["outros"])), cad())
confere("pedido sem motor: motivo", F("olha", ref="r1")[0] == 409 and cortina(id="r6", faz="abre")[0] == 409)
print(f"{confere.erros} erro(s)" if confere.erros else "tudo certo")
os._exit(bool(confere.erros))
