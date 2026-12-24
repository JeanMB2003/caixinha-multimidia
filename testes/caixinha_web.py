"""Caixinha Web sem tocar em nada de verdade: caixinha, conector do PC, Proxmox, Frigate e MQTT de mentira.  python testes/caixinha_web.py
Com uma porta no fim, deixa a pagina aberta 10 minutos para olhar e tirar fotos (PIN 24681357). FALSO_VIDEO=arquivo.mp4 da um video aos clipes.
As lampadas sao de mentira, com as contas de verdade do motor (funcoes, troca). O motor inteiro se prova em testes/casa_motor.py"""
import json
import io
import os
import re
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__))
pasta = tempfile.mkdtemp()
WEB = os.path.join(pasta, "web")
os.mkdir(WEB)
chegou, codigo = [], {"vale": "123456"}


VIDEO = open(os.environ["FALSO_VIDEO"], "rb").read() if os.environ.get("FALSO_VIDEO") else b""


def caixa(nome, dentro):
    return (8 + len(dentro)).to_bytes(4, "big") + nome + dentro


HEV = caixa(b"ftyp", b"isom" * 3) + caixa(b"mdat", b"hev1 aqui nao" * 9000) + caixa(b"moov", caixa(b"trak", caixa(b"stsd", bytes(7) + b"\x01" + caixa(b"hev1", b"x" * 40))))
JPG = b"\xff\xd8" + b"0" * 50


def imagem(texto, cor=(38, 62, 80), tam=(1280, 720)):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return JPG
    i = Image.new("RGB", tam, cor)
    d = ImageDraw.Draw(i)
    d.rectangle((tam[0] * .3, tam[1] * .45, tam[0] * .62, tam[1] * .8), fill=(120, 120, 130))
    d.text((40, tam[1] - 90), texto, fill="white", font=ImageFont.load_default(48) if tam[0] > 600 else None)
    b = io.BytesIO()
    i.save(b, "JPEG", quality=70)
    return b.getvalue()


class Px:
    """Proxmox: aceita o pedido, a tarefa roda um instante e so entao a maquina muda."""
    maquinas = {100: ["npm", "running"], 101: ["frigate", "running"], 102: ["searxng", "stopped"], 103: ["windows", "running"], 113: ["caixinha-2", "running"]}
    pedidos, tarefas, demora, falha, canceladas, presas = [], {}, .3, False, set(), set()

    @classmethod
    def get(cls, p):
        if p.endswith("/status") and "/tasks/" not in p:
            return {"cpu": .21, "uptime": 400000, "memory": {"used": 20 << 30, "total": 32 << 30}, "rootfs": {"used": 60 << 30, "total": 200 << 30}, "loadavg": ["0.42"], "cpuinfo": {"model": "AMD Ryzen 5", "cpus": 12}}
        if p.startswith("/cluster/resources"):
            return [{"vmid": i, "name": n, "status": s, "type": "qemu" if i == 103 else "lxc", "cpu": .03 if s == "running" else 0, "mem": 1 << 30 if s == "running" else 0, "maxmem": 4 << 30} for i, (n, s) in cls.maquinas.items()]
        if "/tasks/" in p:
            t = urllib.parse.unquote(p.split("/")[4])
            em, i, para = cls.tarefas[t]
            if t in cls.canceladas:
                return {"status": "stopped", "exitstatus": "unexpected status"}
            if t in cls.presas:
                return {"status": "stopped", "exitstatus": "can't lock file - got timeout"}
            if time.time() - em < cls.demora:
                return {"status": "running"}
            if not cls.falha:
                cls.maquinas[i][1] = para
            return {"status": "stopped", "exitstatus": "command failed" if cls.falha else "OK"}
        return []

    @classmethod
    def post(cls, p):
        _, _, no, tipo, i, _, acao = p.split("/")
        cls.pedidos.append((tipo, int(i), acao))
        t = f"UPID:{no}:0001:vz{acao}:{i}:root@pam:"
        if any(j == int(i) and time.time() - em < cls.demora and x not in cls.canceladas for x, (em, j, _p) in cls.tarefas.items()):
            cls.presas.add(t)      # como o de verdade: uma tarefa andando prende a maquina
        cls.tarefas[t] = (time.time(), int(i), "stopped" if acao in ("shutdown", "stop") else "running")
        return t


HOJE = time.mktime(time.strptime(time.strftime("%Y-%m-%d"), "%Y-%m-%d"))
EVENTOS = [{"id": f"{HOJE - 86400 * d + 3600 * h + 7:.5f}-ab{d}{h}", "camera": "garagem", "label": r, "start_time": HOJE - 86400 * d + 3600 * h + 7, "end_time": HOJE - 86400 * d + 3600 * h + 7 + 12 * (h % 4 + 1), "has_clip": True, "zones": ["portao"] if h % 3 == 0 else [], "data": {"top_score": .87}}
           for d in range(3) for h, r in enumerate(("person", "car", "dog", "person", "motorcycle", "car", "person", "cat", "car", "person", "truck", "person", "car", "person", "dog", "person", "car", "person", "car", "person", "person", "car", "person"))]
EVENTOS = sorted((e for e in EVENTOS if e["end_time"] < time.time()), key=lambda e: -e["start_time"])


class LinksCx:
    """A rota 8095/links da caixinha, pelo contrato: v 2, campo que nao veio fica como estava, porta fechada para navegador."""
    modo, pedidos, n = "nova", [], 0

    @staticmethod
    def le():
        return [x for p in json.load(open(pasta + "/links.json"))["paginas"] for x in p if x]

    @classmethod
    def diz(cls):
        return {"links": [{k: x.get(k, "") for k in ("id", "nome", "url", "glifo", "cor", "grupo")} for x in cls.le()], **({"v": 2} if cls.modo != "sem v" else {})}

    @classmethod
    def poe(cls, d):
        l, chave = cls.le(), lambda u: u.lower().rstrip("/")
        cls.pedidos.append(d)
        if d["op"] == "salvar":
            x = next((x for x in l if x["id"] == d.get("id") or not d.get("id") and chave(x["url"]) == chave(d["url"])), None)
            if not x:
                cls.n += 1
                x = {"id": f"n{cls.n}"}
                l.append(x)
            x.update({k: v for k, v in d.items() if k not in ("op", "id")})
        elif d["op"] == "tirar":
            l = [x for x in l if x["id"] != d["id"]]
        elif d["op"] == "ordem":
            l.sort(key=lambda x: d["ids"].index(x["id"]) if x["id"] in d["ids"] else 999)
        elif d["op"] == "juntar":
            for y in d["links"]:
                if chave(y["url"]) not in {chave(x["url"]) for x in l}:
                    cls.n += 1
                    l.append({"id": f"n{cls.n}", **y})
        with open(pasta + "/links.novo", "w") as f:
            json.dump({"paginas": [l[:24], l[24:]]}, f)
        for _ in range(50):      # no Windows a troca falha enquanto alguem le
            try:
                return os.replace(pasta + "/links.novo", pasta + "/links.json")
            except OSError:
                time.sleep(.01)

    @classmethod
    def atende(cls, h, d=None):
        if h.headers.get("Origin") or h.headers.get("Sec-Fetch-Site") or h.headers.get("Cookie") or h.headers["Host"].split(":")[0] not in ("127.0.0.1", "localhost"):
            return h._r({"erro": "?"}, 403)
        if d is not None and h.headers.get("Content-Type") != "application/json":
            return h._r({"erro": "?"}, 415)
        if cls.modo == "velha":
            return h._r({"erro": "?"}, 404)
        if cls.modo == "muda" or cls.modo == "cai no meio" and d is not None:
            return h.connection.shutdown(socket.SHUT_RDWR)
        if cls.modo == "recusa" and d is not None:
            return h._r({"erro": "A lista está cheia"}, 409)
        if d is not None:
            cls.poe(d)
        h._r(cls.diz())


class Falso(BaseHTTPRequestHandler):
    frigate = []

    def _b(self, b, tipo="image/jpeg", s=200):
        self.send_response(s)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _frigate(self, p, q):
        self.frigate.append(p)
        if p == "/api/config":
            return self._r({"cameras": {"garagem": {"record": {"enabled": True}, "detect": {"enabled": True}}, "impressora": {"record": {"enabled": True}, "detect": {"enabled": False}}}})
        if p.endswith("/ptz/info"):
            return self._r({"features": ["pt", "zoom"]} if "garagem" in p else {})
        if p == "/api/stats":
            return self._r({"service": {"storage": {"/media/frigate/recordings": {"used": 300000, "total": 900000}}}})
        if p == "/api/events":
            l = [e for e in EVENTOS if ("cameras" not in q or e["camera"] in q["cameras"]) and ("labels" not in q or e["label"] in q["labels"].split(",")) and float(q.get("after", 0)) < e["start_time"] < float(q.get("before", 1e12))]
            return self._r(l[:int(q.get("limit", 100))])
        if p.endswith("/recordings/summary"):
            return self._r([{"day": time.strftime("%Y-%m-%d"), "hours": [{"hour": f"{h:02}", "duration": 3600 if h % 7 else 1500} for h in range(time.localtime().tm_hour + 1)]}])
        if p.endswith("/clip.mp4"):
            return self._r({"message": "No recordings found"}, 400) if "impressora" in p else self._b(VIDEO or HEV, "video/mp4")
        if p.endswith(("/latest.jpg", "/snapshot.png")):
            return self._b(imagem(p.split("/")[2] + time.strftime(" %H:%M:%S")))
        if p.endswith("/thumbnail.jpg"):
            return self._b(imagem("", (60, 70 + int(p.split("-")[1][2]) * 40, 90), (320, 180)))
        self._r({"message": "?"}, 404)

    def log_message(self, *a):
        pass

    def _r(self, o, s=200):
        b = json.dumps(o).encode()
        self.send_response(s)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        if u.path.startswith("/api2/json"):
            return self._r({"data": Px.get(u.path.removeprefix("/api2/json"))})
        if u.path == "/olha":      # para os testes de toque: a camera viu algo
            return self._r({"ok": bool(servidor.H.casa.avisos.viu(ve_algo(**{k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()})))})
        if u.path == "/diz":      # para os testes de toque: o que chegou a cada um
            return self._r({"px": Px.pedidos, "mqtt": Musica.saiu, "cx": [x[1] for x in chegou], "frigate": self.frigate[-40:], "cam": Motor.fez})
        if u.path == "/links":
            return LinksCx.atende(self)
        if u.path.startswith("/fr/"):
            return self._frigate(u.path[3:], dict(urllib.parse.parse_qsl(u.query)))
        self._r({"volume": 30, "saidas": [{"id": "x", "nome": "Caixas"}], "saida_atual": "x"})

    def do_DELETE(self):
        Px.canceladas.add(urllib.parse.unquote(self.path.split("/")[-1]))
        self._r({"data": None})

    def do_POST(self):
        if self.path.startswith("/api2/json"):
            return self._r({"data": Px.post(self.path.removeprefix("/api2/json"))})
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/links":
            return LinksCx.atende(self, d)
        if self.path == "/pc/parear":
            return self._r({"chave": "k"}) if d["codigo"] == codigo["vale"] else self._r({"erro": "Código errado ou vencido"}, 403)
        chegou.append((self.path, d, self.headers.get("Authorization")))
        if d.get("comando") == "ytbuscar" and Musica.fala:
            threading.Thread(target=Musica.acha, args=(d["valor"],), daemon=True).start()
        self._r({"ok": True})


def ve_algo(rot="person", cam="garagem", tipo="new", ident="", parado=False):
    """O que o Frigate publica em frigate/events."""
    return json.dumps({"type": tipo, "before": {}, "after": {"id": ident or f"{time.time():.6f}-ab12cd", "camera": cam, "label": rot, "start_time": time.time(), "end_time": None, "has_clip": False, "stationary": parado}}).encode()


class Musica:
    """O MQTT: quem publica e quem responde a busca."""
    fala, saiu = True, []

    @staticmethod
    def acha(q):
        r = lambda d: servidor.H.casa.musica._achou(json.dumps({"q": q, **d}).encode())      # noqa: E731
        r({"abrindo": True})
        time.sleep(.3)
        r({"itens": [] if q == "nada" else [{"id": f"abcDEF{i:05}", "t": f"{q} número {i}", "a": "Artista de teste • 3:20"} for i in range(1, 9)]})

    def publish(self, topico, valor):
        self.saiu.append((topico, valor))
        return type("R", (), {"rc": 0})


falso = ThreadingHTTPServer(("127.0.0.1", 0), Falso)
threading.Thread(target=falso.serve_forever, daemon=True).start()
F = f"http://127.0.0.1:{falso.server_port}"
os.environ.update(CREDENTIALS_DIRECTORY=pasta, STATE_DIRECTORY=WEB, CXWEB_CX=F, CXWEB_PC=F, CXWEB_VAR=pasta, CXWEB_BT=os.path.join(AQUI, "..", "ct", "opt", "caixinha-bt"), CXWEB_MULTI=os.path.join(AQUI, "..", "ct", "opt", "multimidia"))
open(pasta + "/pin", "w").write("24681357\n")
open(pasta + "/ajustes.json", "w").write('{"vol_max": 80}')
open(pasta + "/barra.json", "w").write('{"fixados": ["ytmusic", "casa", "chromium", "radio", "cameras"]}')
open(pasta + "/frigate.env", "w").write(f"FRIGATE_URL={F}/fr\n")
open(pasta + "/proxmox.env", "w").write(f"PVE_URL={F}\nPVE_NODE=pve\nPVE_TOKEN=segredoPVE\n")
json.dump({"paginas": [[{"id": "l1", "nome": "Reddit", "url": "https://reddit.com", "glifo": "forum"}, None, {"id": "l2", "nome": "Roteador", "url": "http://192.168.0.1", "glifo": "router", "grupo": "Rede"}, {"id": "l3", "nome": "Ruim", "url": "javascript:alert(1)"}]]}, open(pasta + "/links.json", "w"))
sys.path[:0] = [os.path.join(AQUI, "..", "ct", "opt", x) for x in ("caixinha-web", "dispositivos")]
sys.dont_write_bytecode = True
import camera  # noqa: E402  o do motor: as opcoes de verdade, com aparelho de mentira
import cameras_web  # noqa: E402
import casa_motor  # noqa: E402
import dados  # noqa: E402
import entrada  # noqa: E402
import funcoes  # noqa: E402
import links_web  # noqa: E402
import maquinas_web  # noqa: E402
import servidor  # noqa: E402
import troca  # noqa: E402


class Motor:
    """A conversa do motor, com um interruptor e duas lampadas: uma com tom e cor, outra so com brilho."""
    casa = [({"ref": "r1", "pronto": True, "tipo": "int", "nome": "Sala", "teclas": {"1": {"num": "aa01"}}}, {"1": False}),
            ({"ref": "r2", "pronto": True, "tipo": "lam", "nome": "Quarto", "teclas": {"20": {"num": "aa02"}}}, {"20": True, "21": "white", "22": 604, "23": 500, "24": "000003e803e8"}),
            ({"ref": "r3", "pronto": True, "tipo": "lam", "nome": "Abajur", "teclas": {"20": {"num": "aa03"}}}, {"20": True, "22": 604})]
    mandou, surdo, c, espera = [], False, None, .05
    cam = {"ref": "cam1", "tipo": "cam", "nome": "Câmera Garagem", "area": "Garagem", "ligado": False, "texto": "Toque para ver", "luzes": [], "pontos": [{"id": "p1", "n": "1", "nome": "Portão", "apelidos": []}, {"id": "p2", "n": "2", "nome": "Carro", "apelidos": []}, {"id": "p3", "n": "", "nome": "Sem lugar", "apelidos": []}]}
    olho = {"138": False, "159": False, "160": 60, "105": False, "124": "auto", "161": False, "103": False, "104": True, "188": "0", "134": True, "106": "1", "139": False, "119": "1", "116": True, "178": "", "110": "formata"}
    fez, some = [], False

    def camera(self, m):
        """Como o motor: dorme ate alguem olhar; so aceita o que camera.comando aceita."""
        if m["faz"] == "olha" and not self.some:
            self.cam.update(ligado=True, texto="Ligado direto")
        elif m["faz"] == "manda" and self.cam["ligado"]:
            c = camera.comando(self.olho, m["dp"], m["v"])
            self.fez.append(c)
            if not self.surdo:
                self.olho.update(c or {})
        elif m["faz"] in ("gira", "ponto"):
            self.fez.append((m["faz"], m.get("lado", m.get("id"))))

    def __init__(self):
        self.p = socket.create_server(("127.0.0.1", 0))
        threading.Thread(target=self.roda, daemon=True).start()

    def conta(self):
        self.c.sendall((json.dumps({"estado": {"meus": [{**a, "luzes": troca.luzes(a, v, True), "funcoes": funcoes.lista(a, v)} for a, v in self.casa] + [{**self.cam, "camera": camera.lista(self.olho) if self.cam["ligado"] else [], "gira": self.cam["ligado"], "posicoes": self.cam["pontos"]}]}}) + "\n").encode())

    def roda(self):
        self.c = self.p.accept()[0]
        self.conta()
        for x in self.c.makefile():
            m = json.loads(x)
            self.mandou.append(m)
            time.sleep(self.espera)
            if m.get("ref") == "cam1":
                self.camera(m)
                self.conta()
                continue
            if m["faz"] == "configura":      # como o p_configura do motor
                a = next(a for a, _ in self.casa if a["ref"] == m["ref"])
                if not self.surdo:
                    a["nome"] = m.get("nome") or a["nome"]
                    for d, c in m["teclas"].items():
                        a["teclas"][d].update(c)
                self.conta()
                continue
            for a, v in self.casa:
                for l in troca.luzes(a, v):
                    if not self.surdo and (m.get("num") == l["num"] or m.get("ref") == a["ref"]):
                        v.update(funcoes.comando(a, v, m.get("dp") or l["dp"], m["v"]) or {})
            self.conta()


def casa_cheia():
    """Para ver a pagina: uma casa do tamanho de uma de verdade, com tomadas e um aparelho fora do ar."""
    def tecla(n, nome, area, uso="luz", v=False):
        return {"ref": f"c{n}", "pronto": True, "tipo": "tom" if uso == "tomada" else "int", "nome": nome, "area": area, "teclas": {"1": {"num": f"bb{n:02}"}}}, {"1": v}
    for (a, _), area in zip(Motor.casa, ("Sala", "Quarto", "Sala")):
        a["area"] = area
    Motor.casa += [tecla(1, "Cozinha", "Cozinha", v=True), tecla(2, "Spot", "Cozinha"), tecla(3, "Cafeteira", "Cozinha", "tomada", True), tecla(4, "Quintal", "Quintal"), tecla(5, "Churrasqueira", "Quintal"),
                   tecla(6, "Banheiro", "Banheiro"), tecla(7, "Corredor", "Corredor Externo"), tecla(8, "Garagem", "Garagem", v=True), tecla(9, "Lavanderia", "Lavanderia"), tecla(10, "Ventilador", "Quarto", "tomada", None)]


if len(sys.argv) > 1:
    casa_cheia()
M = Motor()
casa_motor.abre = lambda: socket.create_connection(M.p.getsockname())
servidor.H.porta, servidor.H.casa = entrada.Entrada("24681357", pasta), dados.Casa(WEB)
casa = servidor.H.casa
casa.musica.cli, casa.musica.ligado, casa.maq.passo = Musica(), True, .1
casa.musica.faixa, casa.musica.em = {"player": "YT Music", "estado": "Playing", "titulo": "Música de teste", "artista": "Alguém", "pos": 40, "dur": 200}, time.time()
avisos_web = sys.modules["avisos_web"]
maquinas_web.socket.gethostname = lambda: "caixinha-2"
__import__("sistema_pc")._esta = lambda: 102      # configuracao que ficou apontando para outro conteiner
PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 0
s = servidor.Servidor(("127.0.0.1", PORTA), servidor.H)
threading.Thread(target=s.serve_forever, daemon=True).start()
if PORTA:
    Px.demora = 3
    print("pronto", F, flush=True)
    time.sleep(600)
    sys.exit()
W = f"http://127.0.0.1:{s.server_port}"


def pede(rota, d=None, ck="", **cab):
    c = {"Cookie": ck, **({"Content-Type": "application/json", "X-Caixinha": "1", "Origin": W} if d is not None else {}), **cab}
    try:
        with urllib.request.urlopen(urllib.request.Request(W + rota, None if d is None else json.dumps(d).encode(), c), timeout=8) as f:
            return f.status, json.loads(f.read()), f.headers
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), e.headers


def confere(nome, certo):
    print("ok  " if certo else "ERRO", nome)
    confere.erros += not certo


confere.erros = 0
LUZ = {"id": "aa01", "on": True}
confere("sem entrar nao ve", pede("/api/estado")[0] == 401)
confere("sem entrar nao manda", pede("/api/luz", LUZ)[0] == 401)
confere("PIN errado", pede("/api/entrar", {"pin": "1"})[0] == 403)
r = pede("/api/entrar", {"pin": "24681357"})
ck = r[2]["Set-Cookie"].split(";")[0]
confere("PIN certo", r[0] == 200 and "HttpOnly" in r[2]["Set-Cookie"] and "SameSite=Strict" in r[2]["Set-Cookie"])
confere("outro site nao manda", pede("/api/luz", LUZ, ck, Origin="http://mal.example")[0] == 403
        and pede("/api/luz", LUZ, ck, **{"Sec-Fetch-Site": "cross-site"})[0] == 403)
pede("/api/estado", ck=ck)
time.sleep(1)
e = pede("/api/estado", ck=ck)[1]
chegou.clear()
confere("liga luz", pede("/api/luz", LUZ, ck)[0] == 200 and M.mandou == [{"faz": "manda", "num": "aa01", "v": True}])
n = len(chegou)
NEGADOS = (("luz", {"id": "portao", "on": True}), ("luz", {"id": "tomada", "on": True}), ("sistema", {"alvo": "servidor", "acao": "reboot"}), ("maquina", {"id": "servidor", "acao": "reiniciar"}), ("maquina", {"id": True, "acao": "reiniciar"}), ("maquina", {"id": 100, "acao": "apagar"}), ("maquina", {"id": 999, "acao": "ligar"}),
           ("abrir", {"app": "terminal"}), ("musica", {"acao": "Quit"}))
confere("portao, tomada e energia nao", all(400 <= pede("/api/" + a, b, ck)[0] < 500 for a, b in NEGADOS) and len(chegou) == n and len(M.mandou) == 1 and not Px.pedidos)


def luz(i, **k):
    """Pede e devolve (codigo, o que foi ao motor, como a luz ficou na pagina)."""
    n = len(M.mandou)
    r = pede("/api/luz", {"id": i, **k}, ck)
    return r[0], [(m.get("ref"), m.get("dp"), m["v"]) for m in M.mandou[n:]], next(x for x in pede("/api/estado", ck=ck)[1]["luzes"] if x["id"] == i), r[1]


q, a = luz("aa02", on=True)[2], luz("aa03", on=True)[2]
confere("so a lampada que tem mostra tom e cor", (q["quente"], q["colorida"], q["tom"], q["cor"]) == (True, True, .5, "") and not a["quente"] and not a["colorida"] and a["regula"])
r = luz("aa02", cor="#0000ff")
confere("cor: matiz de 0 a 100", r[:2] == (200, [("r2", "24", 67)]) and r[2]["cor"] and abs(int(r[2]["cor"][5:], 16) - 255) < 3)
confere("brilho com cor: a cor fica", (r := luz("aa02", brilho=30))[0] == 200 and r[2]["cor"] and abs(r[2]["brilho"] - 30) <= 1)
r = luz("aa02", tom=.2)
confere("tom: volta a ser branca", r[:2] == (200, [("r2", "23", 20)]) and r[2]["cor"] == "" and r[2]["tom"] == .2)
confere("cor clara vira luz branca", [luz("aa02", cor=c)[1] for c in ("#FFFFFF", "#ffd9a8", "#cfe3ff")] == [[("r2", "23", v)] for v in (60, 15, 100)])
confere("as 8 cores e a volta da faixa", all(luz("aa02", cor=c)[0] == 200 for c in ("#FF5252", "#FF9800", "#FFEB3B", "#4CAF50", "#26C6DA", "#448AFF", "#9C5CFF", "#FFFFFF", "#ff000f", "#ff0000")))
luz("aa02", on=False)
confere("mexer na cor acende", (r := luz("aa02", cor="#00ff00"))[0] == 200 and r[2]["on"])
n = len(M.mandou)
ruins = [luz("aa03", cor="#ff0000"), luz("aa03", tom=.5), luz("aa01", brilho=50), *(luz("aa02", **k) for k in ({"cor": "red"}, {"cor": 3}, {"tom": 2}, {"tom": True}, {"brilho": "9"}, {}, {"on": False, "brilho": 5}, {"brilho": 5, "tom": .5}))]
confere("o que a lampada nao faz e pedido torto nao chegam ao motor", all(x[0] == 400 for x in ruins) and len(M.mandou) == n)
antes, M.surdo = luz("aa02", on=True)[2], True
r = luz("aa02", cor="#ff0000")
confere("nao respondeu: avisa e a pagina mostra o real", r[0] == 409 and r[3] == {"erro": "Quarto não respondeu"} and r[2] == antes)
M.surdo = False
confere("musica", pede("/api/musica", {"acao": "Next"}, ck)[0] == 200 and chegou[-1][:2] == ("/comando", {"comando": "midia", "valor": "Next"}))
confere("volume respeita o maximo", pede("/api/volume", {"v": 100}, ck)[0] == 200 and chegou[-1][1] == {"comando": "volume", "valor": 80})
confere("saida", pede("/api/saida", {"id": "x"}, ck)[0] == 200 and pede("/api/saida", {"id": "y"}, ck)[0] == 400)
confere("abre app", pede("/api/abrir", {"app": "radio"}, ck)[0] == 200 and chegou[-1][1] == {"comando": "abrir", "valor": "radio"})
nome = lambda i, n: pede("/api/nome", {"id": i, "nome": n}, ck)      # noqa: E731
ve = lambda i: next((x["nome"], x["puro"]) for x in pede("/api/estado", ck=ck)[1]["luzes"] if x["id"] == i)      # noqa: E731
confere("nome: sem entrar nao troca", pede("/api/nome", {"id": "aa02", "nome": "X"})[0] == 401)
confere("nome da lampada", nome("aa02", "  Luz   do quarto ")[0] == 200 and M.mandou[-1] == {"faz": "configura", "ref": "r2", "nome": "Luz do quarto", "teclas": {"20": {"nome": ""}}} and ve("aa02") == ("Luz do quarto", "Luz do quarto"))
n = len(M.mandou)
confere("nome ruim nao chega ao motor", all(nome("aa02", x)[0] == 400 for x in ("", "  ", "Tecla 2", "Ligar", "a" * 41, 5, None, ["x"])) and nome("zz", "X")[0] == 400 and len(M.mandou) == n)
confere("mesmo nome: nada a fazer", nome("aa02", "Luz do quarto")[0] == 200 and len(M.mandou) == n)
M.surdo = True
r = nome("aa02", "Outro")
confere("o motor nao confirmou o nome: avisa e fica o antigo", r[:2] == (409, {"erro": "A caixinha não confirmou o nome novo"}) and ve("aa02")[1] == "Luz do quarto")
M.surdo = False
ORDEM = ["casa", "luz:aa01"]
confere("ordem guardada", pede("/api/arrumacao", {"icones": ORDEM}, ck)[0] == 200 and pede("/api/estado", ck=ck)[1]["icones"] == ORDEM and dados.Casa(WEB).icones == ORDEM)
confere("volta a ordem", pede("/api/arrumacao", {"icones": None}, ck)[0] == 200 and not pede("/api/estado", ck=ck)[1].get("icones"))

# ---- conteineres
def espera(f, ate=6):
    fim = time.time() + ate
    while time.time() < fim and not f():
        time.sleep(.1)
    return bool(f())


maq = lambda i, a: pede("/api/maquina", {"id": i, "acao": a}, ck)[:2]      # noqa: E731
vm = lambda i: next(m for m in pede("/api/estado", ck=ck)[1]["servidor"]["maquinas"] if m["id"] == i)      # noqa: E731
confere("conteiner: sem entrar nao manda", pede("/api/maquina", {"id": 100, "acao": "desligar"})[0] == 401 and not Px.pedidos)
confere("conteiner: a lista diz quem e a caixinha", [m["id"] for m in pede("/api/estado", ck=ck)[1]["servidor"]["maquinas"] if m["eu"]] == [113])
confere("conteiner: iniciar", maq(102, "ligar")[0] == 200 and Px.pedidos[-1] == ("lxc", 102, "start") and espera(lambda: vm(102)["on"] and not vm(102)["fazendo"]))
confere("conteiner: desligar uma VM", maq(103, "desligar")[0] == 200 and Px.pedidos[-1] == ("qemu", 103, "shutdown") and espera(lambda: not vm(103)["on"]))
Px.demora = 1.5
confere("conteiner: reiniciar mostra que esta fazendo, e um pedido por vez", maq(100, "reiniciar")[0] == 200 and Px.pedidos[-1] == ("lxc", 100, "reboot") and espera(lambda: vm(100)["fazendo"] == "Reiniciando", 1.2) and maq(100, "desligar")[0] == 409 and Px.pedidos[-1][2] == "reboot")
confere("conteiner: forcar passa na frente", maq(100, "forcar")[0] == 200 and Px.pedidos[-1] == ("lxc", 100, "stop") and len(Px.canceladas) == 1 and espera(lambda: not vm(100)["on"] and not vm(100)["fazendo"]))
n = len(Px.pedidos)
confere("conteiner: a caixinha nao se desliga por aqui", [maq(113, a)[0] for a in ("desligar", "forcar", "ligar")] == [409] * 3 and maq(102, "ligar")[0] == 409 and len(Px.pedidos) == n)
Px.demora, Px.falha = .2, True
confere("conteiner: a tarefa falhou, a pagina diz", maq(101, "desligar")[0] == 200 and espera(lambda: vm(101)["recado"] == "Não deu para desligar") and vm(101)["on"])
Px.falha = False
confere("a chave do Proxmox nao sai do servidor", "segredoPVE" not in json.dumps(pede("/api/estado", ck=ck)[1]))


# ---- cameras
def cru(rota, metodo="GET", **cab):
    try:
        with urllib.request.urlopen(urllib.request.Request(W + rota, headers={"Cookie": ck, **cab}, method=metodo), timeout=8) as f:
            return f.status, f.read(), f.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


espera(lambda: pede("/api/estado", ck=ck)[1]["cameras"])
c = {x["id"]: x for x in pede("/api/estado", ck=ck)[1]["cameras"]}
confere("camera: o que cada uma faz", (c["garagem"]["gira"], c["garagem"]["zoom"], c["garagem"]["grava"], c["impressora"]["gira"], c["impressora"]["detecta"]) == (True, True, True, False, False))
hoje = time.strftime("%Y-%m-%d")
d = pede(f"/api/dia?cam=garagem&dia={hoje}", ck=ck)
confere("camera: o dia, so com eventos dele", d[0] == 200 and d[1]["de"] == HOJE and d[1]["horas"][0] == [0, 1500] and all(HOJE <= e["t"] < HOJE + 86400 for e in d[1]["ev"]) and len(d[1]["ev"]) == sum(e["start_time"] >= HOJE for e in EVENTOS))
r = pede(f"/api/eventos?antes={time.time():.0f}&tipo=pessoa", ck=ck)[1]
r2 = pede(f"/api/eventos?antes={time.time():.0f}&tipo=outro", ck=ck)[1]
confere("camera: explorar por tipo", r["ev"] and {e["k"] for e in r["ev"]} == {"pessoa"} and {e["nome"] for e in r2["ev"]} == {"Moto"} and r["ate"] == 0)
T = int(time.time()) - 600
g = cru(f"/api/gravacao/garagem.mp4?de={T}&ate={T + 60}")
confere("camera: gravacao abre no iPhone (hvc1), sem mexer no resto", g[0] == 200 and g[1] == HEV[:-60] + HEV[-60:].replace(b"hev1", b"hvc1") and len(g[1]) == len(HEV))
confere("camera: aceita pedacos e HEAD", cru(f"/api/gravacao/garagem.mp4?de={T}&ate={T + 60}", Range="bytes=0-9")[:2] == (206, g[1][:10]) and cru(f"/api/gravacao/garagem.mp4?de={T}&ate={T + 60}", "HEAD")[0] == 200)
n = sum(p.endswith("clip.mp4") for p in Falso.frigate)
for k in range(5):
    cru(f"/api/gravacao/garagem.mp4?de={T - k}&ate={T + 60}")
confere("camera: guarda so os ultimos 3 videos", sum(p.endswith("clip.mp4") for p in Falso.frigate) == n + 4 and sum(x.startswith("clipe") for x in os.listdir(WEB)) == 3)
b = cru(f"/api/gravacao/garagem.mp4?de={T}&ate={T + 600}&baixa=1")
confere("camera: baixar trecho", b[0] == 200 and b[1] == HEV and b[2]["Content-Disposition"].startswith('attachment; filename="garagem-20'))
confere("camera: sem gravacao avisa", cru(f"/api/gravacao/impressora.mp4?de={T}&ate={T + 60}")[0] == 404 and cru(f"/api/gravacao/impressora.mp4?de={T}&ate={T + 60}&baixa=1")[0] == 502)
n = len(Falso.frigate)
tortos = [x for x in (f"gravacao/x.mp4?de={T}&ate={T + 9}", f"gravacao/garagem.mp4?de={T}&ate={T + 900}", f"gravacao/garagem.mp4?de={T - 1900}&ate={T}&baixa=1", "gravacao/garagem.mp4?de=nan&ate=nan", "gravacao/garagem.mp4", f"gravacao/garagem.mp4?de={T}&ate={T}", "dia?cam=garagem&dia=../x", "dia?cam=x&dia=" + hoje, "eventos?antes=nan", "momento/garagem.png?t=99999999999", "alerta/..%2Fconfig.jpg", "alerta/abc.jpg") if not 400 <= cru("/api/" + x)[0] < 500]
confere("camera: pedido torto nao chega ao Frigate " + " ".join(tortos), not tortos and len(Falso.frigate) == n)
confere("camera: sem entrar nao ve", all(pede(x)[0] == 401 for x in (f"/api/dia?cam=garagem&dia={hoje}", "/api/eventos?antes=1", f"/api/momento/garagem.png?t={T}", f"/api/gravacao/garagem.mp4?de={T}&ate={T + 9}")))
confere("camera: foto do instante", cru(f"/api/momento/garagem.png?t={T}")[0] == 200 and Falso.frigate[-1] == f"/api/garagem/recordings/{T}.0/snapshot.png")
gira = lambda c, p: pede("/api/gira", {"cam": c, "para": p}, ck)[0]      # noqa: E731
P = "frigate/garagem/ptz"
confere("camera: gira, renova sem repetir e para", [gira("garagem", x) for x in ("cima", "cima", "para")] == [200] * 3 and Musica.saiu == [(P, "MOVE_UP"), (P, "STOP")])
confere("camera: o que ela nao faz nao sai", [gira(*x) for x in (("impressora", "cima"), ("garagem", "voa"), ("x", "cima"), ("garagem", ["cima"]))] == [400] * 4 and len(Musica.saiu) == 2)
gira("garagem", "perto")
confere("camera: o navegador sumiu, para sozinha", espera(lambda: Musica.saiu[2:] == [(P, "ZOOM_IN"), (P, "STOP")], 3))
casa.musica.ligado = False
confere("camera: sem MQTT avisa", gira("garagem", "cima") == 409)
casa.musica.ligado = True

# ---- links
def lk(**k):
    return pede("/api/link", k, ck)[0]


def ls():
    return pede("/api/estado", ck=ck)[1]["links"]


def nada(modo, **k):
    """A caixinha nesse modo: a resposta, e a lista tem de continuar igual."""
    antes, quantos, LinksCx.modo = ls(), len(LinksCx.pedidos), modo
    r = pede("/api/link", k, ck)
    LinksCx.modo = "nova"
    return r[0], r[1].get("erro", ""), ls() == antes and len(LinksCx.pedidos) == quantos


CX = LinksCx.le
confere("links: os da caixinha, sem endereco perigoso", [(x["id"], x["grupo"]) for x in ls()] == [("l1", ""), ("l2", "Rede")] and "escondidos" not in pede("/api/estado", ck=ck)[1])
confere("links: novo vai para a caixinha, com nome tirado do endereco", lk(op="salvar", url="youtube.com/feed", grupo=" Lazer ") == 200 and {**CX()[-1], "id": 0} == {"id": 0, "nome": "youtube.com", "url": "https://youtube.com/feed", "grupo": "Lazer"} and ls()[-1]["nome"] == "youtube.com")
novo = ls()[-1]["id"]
confere("links: endereco e pedido ruins nao entram", [lk(op="salvar", url=u) for u in ("", "javascript:alert(1)", "ftp://x.com", "a b.com", "http://", 5, "https://user:x@mal.com")] == [400] * 7 and [lk(op="salvar", url="a.com", cor="red"), lk(op="salvar", url="a.com", id="zz"), lk(op="salvar", url="a.com", id=["l1"]), lk(op="x"), lk(op="volta"), lk(op="juntar", links=[]), lk(op="tirar", id="zz", sim=True), lk(op="tirar", sim=True), lk(op="ordem", ids=[1])] == [400] * 9 and len(ls()) == 3)
confere("links: mudar so o nome nao mexe no resto", lk(op="salvar", id="l2", nome="Wi-Fi", url="http://192.168.0.1") == 200 and [(x["nome"], x["glifo"], x["grupo"]) for x in CX() if x["id"] == "l2"] == [("Wi-Fi", "router", "Rede")])
confere("links: tirar a cor tambem vale", lk(op="salvar", id="l1", nome="Reddit", url="https://reddit.com", cor="#E62117") == 200 and CX()[0]["cor"] == "#E62117" and lk(op="salvar", id="l1", nome="Reddit", url="https://reddit.com", cor="") == 200 and CX()[0]["cor"] == "")
confere("links: endereco repetido atualiza o que existe", lk(op="salvar", url="https://reddit.com/", nome="Fórum") == 200 and len(ls()) == 3 and ls()[0]["nome"] == "Fórum" and ls()[0]["glifo"] == "forum")
confere("links: ordem", lk(op="ordem", ids=[novo, "l2", "l1", "zz"]) == 200 and [x["id"] for x in CX() if x["id"] != "l3"] == [novo, "l2", "l1"] and LinksCx.pedidos[-1]["ids"] == [novo, "l2", "l1"])
confere("links: apagar pede confirmacao no servidor", lk(op="tirar", id=novo) == 409 and lk(op="tirar", id=novo, sim="sim") == 409 and len(ls()) == 3 and lk(op="tirar", id=novo, sim=True) == 200 and novo not in [x["id"] for x in CX()] and len(ls()) == 2)
for modo, cod, texto in (("velha", 409, "ainda não deixa"), ("sem v", 409, "ainda não deixa"), ("muda", 502, "não respondeu"), ("cai no meio", 502, "não confirmou"), ("recusa", 409, "lista está cheia")):
    r = [nada(modo, **k) for k in ({"op": "salvar", "url": "x.com"}, {"op": "tirar", "id": "l1", "sim": True}, {"op": "ordem", "ids": ["l1", "l2"]})]
    confere(f"links: caixinha '{modo}' mostra a lista e nao finge que salvou", all(x[0] == cod and texto in x[1] and x[2] for x in r))
confere("links: sem entrar, nada", pede("/api/link", {"op": "tirar", "id": "l1", "sim": True})[0] == 401 and len(ls()) == 2)
# o que so existia na pagina entra uma vez, e o que se apaga depois nao volta
W2 = tempfile.mkdtemp()
json.dump({"meus": {"m1": {"nome": "Meu", "url": "https://meu.com", "glifo": "star", "cor": "", "grupo": "Casa"}, "m2": {"nome": "Repetido", "url": "https://REDDIT.com/", "glifo": "", "cor": "", "grupo": ""}}, "mudou": {}, "some": ["l2"], "ordem": []}, open(W2 + "/links.json", "w"))
json.dump({"icones": ["monitor", "link:m1", "link:m2", "link:l2"], "grade": {}, "deck": None}, open(W2 + "/arrumacao.json", "w"))
LinksCx.modo = "velha"
c2 = dados.Casa(W2)
time.sleep(.3)
confere("juntar: com a caixinha antiga, os daqui continuam a vista e guardados", [x["nome"] for x in c2.links.lista()] == ["Wi-Fi", "Fórum", "Meu"] and os.path.exists(W2 + "/links.json"))
LinksCx.modo = "nova"
r = c2.links.faz({"op": "salvar", "id": "m1", "url": "https://meu.com", "nome": "Meu novo"})
meu = CX()[-1]
confere("juntar: entra uma vez, com tudo, e a mudanca acha o numero novo", r is None and (meu["nome"], meu["glifo"], meu["grupo"]) == ("Meu novo", "star", "Casa") and [x["op"] for x in LinksCx.pedidos][-2:] == ["juntar", "salvar"] and len(c2.links.lista()) == 3)
confere("juntar: os icones do inicio seguem o link", c2.icones == ["monitor", "link:" + meu["id"], "link:l1", "link:l2"] and dados.Casa(W2).icones == c2.icones)
c2.links.faz({"op": "tirar", "id": meu["id"], "sim": True})
c3 = dados.Casa(W2)
time.sleep(.3)
confere("juntar: o apagado nao volta depois de reiniciar", [x["nome"] for x in c3.links.lista()] == ["Wi-Fi", "Fórum"] and [x["op"] for x in LinksCx.pedidos].count("juntar") == 1 and not os.path.exists(W2 + "/links.json"))
LinksCx.poe({"op": "ordem", "ids": ["l1", "l2"]})
LinksCx.poe({"op": "salvar", "id": "l1", "nome": "Reddit"})

# ---- busca de musica
def busca(q):
    a = pede("/api/buscamus", {"q": q}, ck)[0]
    r = lambda: pede("/api/achados?" + urllib.parse.urlencode({"q": q}), ck=ck)[1]      # noqa: E731
    espera(lambda: "itens" in r() and not r()["abrindo"], 3)
    return a, r()


a = busca("  Tim   Maia ")
confere("musica: busca", a[0] == 200 and chegou[-1][1] == {"comando": "ytbuscar", "valor": "Tim Maia"} and len(a[1]["itens"]) == 8)
n = len(chegou)
confere("musica: a mesma busca nao incomoda a caixinha de novo", busca("Tim Maia")[1] == a[1] and len(chegou) == n)
i = a[1]["itens"][2]["id"]
confere("musica: tocar e por na fila", pede("/api/tocamus", {"id": i}, ck)[0] == 200 and chegou[-1][1] == {"comando": "yttocar", "valor": i} and pede("/api/filamus", {"id": i}, ck)[0] == 200 and chegou[-1][1] == {"comando": "ytfila", "valor": i})
n = len(chegou)
confere("musica: so toca o que uma busca trouxe", [pede("/api/" + r, d, ck)[0] for r, d in (("tocamus", {"id": "zzzzzzzzzzz"}), ("filamus", {"id": 3}), ("buscamus", {"q": " "}), ("buscamus", {"q": 3}))] == [400] * 4 and len(chegou) == n)
confere("musica: nada encontrado e resposta torta", busca("nada")[1]["itens"] == [] and casa.musica._achou(b"[1]") is None and casa.musica._achou(b"\xff") is None)

# ---- grade
# ---- controles da camera, sem imagem
cm = lambda **d: pede("/api/camera", {"id": "cam1", **d}, ck)[:2]      # noqa: E731
tuya = lambda: pede("/api/estado", ck=ck)[1]["casa"]["cameras"][0]      # noqa: E731
op = lambda dp: next(o["v"] for o in tuya()["opcoes"] if o["dp"] == dp)      # noqa: E731
confere("camera: sem entrar nao manda", pede("/api/camera", {"id": "cam1", "faz": "olha"})[0] == 401)
confere("camera: dormindo", (tuya()["sit"], tuya()["opcoes"], [p["nome"] for p in tuya()["posicoes"]]) == ("dorme", [], ["Portão", "Carro"]))
confere("camera: dormindo nao gira", pede("/api/gira", {"cam": "cam1", "para": "cima"}, ck)[0] == 409 and not M.fez)
confere("camera: acorda sozinha e liga o holofote", cm(faz="muda", dp="138", v=True)[0] == 200 and M.fez == [{"138": True}] and op("138") is True and tuya()["sit"] == "ligada")
confere("camera: as 12 opcoes, e so elas", len(tuya()["opcoes"]) == 12 and "110" not in [o["dp"] for o in tuya()["opcoes"]])
n = len(M.fez)
confere("camera: a sirene nao liga sem o sim", cm(faz="muda", dp="159", v=True) == (409, {"erro": "Confirme antes"}) and cm(faz="muda", dp="159", v=True, sim="x")[0] == 409 and len(M.fez) == n and op("159") is False)
confere("camera: privado e deteccao tambem perguntam", [cm(faz="muda", dp=d, v=v)[0] for d, v in (("105", True), ("134", False))] == [409] * 2 and len(M.fez) == n)
confere("camera: com o sim liga; desligar vai direto", cm(faz="muda", dp="159", v=True, sim=True)[0] == 200 and op("159") is True and cm(faz="muda", dp="159", v=False)[0] == 200 and op("159") is False)
confere("camera: escolha e nivel", cm(faz="muda", dp="124", v="color_mode")[0] == 200 and cm(faz="muda", dp="160", v=30)[0] == 200 and (op("124"), op("160")) == ("color_mode", 30))
n = len(M.fez)
confere("camera: nada fora da lista passa", [cm(**{"faz": "muda", **x})[0] for x in ({"dp": "110", "v": "x"}, {"dp": "119", "v": "1"}, {"dp": "138", "v": 1}, {"dp": "138"}, {"dp": "124", "v": "x"}, {"dp": "124", "v": ["auto"]}, {"dp": "160", "v": 0}, {"dp": "160", "v": 101}, {"dp": "160", "v": True}, {"dp": ["138"], "v": True}, {"faz": "manda", "dp": "138", "v": False},
                                                              {"faz": "ponto"}, {"faz": "vai", "posicao": "p3"}, {"faz": "vai", "posicao": "x"}, {"id": "r1", "dp": "1", "v": True}, {"id": ["cam1"], "dp": "138", "v": True})] == [400] * 16 and len(M.fez) == n)
confere("camera: vai para a posicao", cm(faz="vai", posicao="p2")[0] == 200 and espera(lambda: M.fez[-1] == ("ponto", "p2")))
gt = lambda p: pede("/api/gira", {"cam": "cam1", "para": p}, ck)[0]      # noqa: E731
confere("camera: gira pelo motor e para; zoom ela nao faz", [gt(x) for x in ("cima", "direita", "para", "perto", "voa")] == [200] * 3 + [400] * 2 and espera(lambda: M.fez[-3:] == [("gira", "1"), ("gira", "3"), ("gira", "")]))
M.surdo = True
confere("camera: nao confirmou, avisa e mostra o real", cm(faz="muda", dp="138", v=False) == (409, {"erro": "Câmera Garagem não confirmou"}) and op("138") is True)
M.surdo, M.some = False, True
M.cam.update(ligado=False, texto="Fora da rede")
casa.f["luzes"].camera({"id": "cam1", "faz": "olha"})
confere("camera: fora da rede", espera(lambda: tuya()["sit"] == "fora") and casa.f["luzes"].camera({"id": "cam1", "faz": "muda", "dp": "138", "v": True}, sono=.3) == (409, "A câmera não respondeu"))

# ---- meu deck da pagina Casa
dk = lambda i: pede("/api/deck", {"itens": i}, ck)[0]      # noqa: E731
ed = lambda: (lambda e: (e["deck"], e["fixos"]))(pede("/api/estado", ck=ck)[1])      # noqa: E731
with open(pasta + "/casa_local.json", "w") as f:
    f.write('{"luzes": {"light.velha": "aa02"}}')
with open(pasta + "/ajustes.json", "w") as f:
    f.write('{"vol_max": 80, "casa_fixos": ["light.aa03"], "deck": [{"t": "player"}, {"t": "ha", "k": "light.velha"}, {"t": "ha", "k": "switch.aa09"}]}')
confere("deck: comeca com o da caixinha, pelo num", ed() == (None, ["luz:aa02", "luz:aa09"]))
with open(pasta + "/ajustes.json", "w") as f:
    f.write('{"vol_max": 80, "casa_fixos": ["light.aa03"]}')
confere("deck: sem deck, as fixadas", ed()[1] == ["luz:aa03"])
confere("deck: sem entrar nao muda", pede("/api/deck", {"itens": []})[0] == 401)
confere("deck: guarda sem perder o resto", dk(["musica", "cam:garagem", "luz:aa01", "luz:aa01"]) == 200 and ed()[0] == ["musica", "cam:garagem", "luz:aa01"] == dados.Casa(WEB).deck and dados.Casa(WEB).icones == casa.icones)
confere("deck: pedido torto nao entra", [dk(x) for x in ("musica", [1], ["portao:x"], ["luz:../x y"], ["musica"] * 61)] == [400] * 5 and ed()[0][0] == "musica")
confere("deck: vazio e vazio, e volta ao da caixinha", dk([]) == 200 and ed()[0] == [] and dk(None) == 200 and ed()[0] is None)
W1 = [{"t": "relogio", "c": 0, "l": 0, "w": 3, "h": 3}, {"t": "links", "c": 3, "l": 0, "w": 5, "h": 4}]
gr = lambda m, i: pede("/api/grade", {"modo": m, "itens": i}, ck)[0]      # noqa: E731
eg = lambda: pede("/api/estado", ck=ck)[1]["grade"]      # noqa: E731
confere("grade: comeca de fabrica", eg() == {})
confere("grade: guarda cada tela separada, sem perder os icones", gr("pe", W1) == 200 and eg() == {"pe": W1} and pede("/api/arrumacao", {"icones": ORDEM}, ck)[0] == 200 and (dados.Casa(WEB).grade, dados.Casa(WEB).icones) == ({"pe": W1}, ORDEM))
confere("grade: pedido torto nao entra", [gr(m, i) for m, i in (("x", W1), ([], W1), ("pe", W1 + W1), ("pe", [{**W1[0], "t": "x"}]), ("pe", [{**W1[0], "w": 9}]), ("pe", [{**W1[0], "c": -1}]), ("pe", [{**W1[0], "h": 2.5}]), ("pe", [{**W1[0], "z": 1}]), ("pe", 5))] == [400] * 9 and eg() == {"pe": W1})
confere("grade: volta a de fabrica", gr("pe", None) == 200 and eg() == {})
confere("pede codigo", pede("/api/codigo", {})[0] == 200 and chegou[-1][0] == "/pc/codigo")
confere("codigo errado", pede("/api/entrar", {"codigo": "000000"})[0] == 403)
r = pede("/api/entrar", {"codigo": "123456"})
confere("codigo certo entra e devolve a chave do PC", r[0] == 200 and chegou[-1][0] == "/pc/sair" and chegou[-1][2] == "Bearer k")
ck2 = r[2]["Set-Cookie"].split(";")[0] if r[0] == 200 else ck
confere("sessao no disco so com resumo", ck2.split("=")[1] not in open(pasta + "/sessoes.json").read())
av = lambda: pede("/api/estado", ck=ck)[1]["avisos"]      # noqa: E731
manda = lambda **k: casa.musica._chegou(None, None, type("M", (), {"topic": "frigate/events", "payload": ve_algo(**k)}))      # noqa: E731
aj = lambda **k: open(pasta + "/ajustes.json", "w").write(json.dumps({"vol_max": 80, **k})) and (casa.avisos.ultimas.clear(), casa.avisos.visitas.clear())      # noqa: E731
manda(tipo="update"), manda(tipo="end"), manda(ident="../../x"), manda(rot="dog"), casa.avisos.viu(b"lixo"), casa.avisos.viu(b"[1]"), casa.avisos.viu(b'{"type":"new","after":{"camera":"x","id":"1798067913.6-ab","start_time":"x"}}')
confere("aviso: so o que e novo, e bicho nao", av() == [])
aj(), manda()
a = av()
confere("aviso: pessoa aparece", len(a) == 1 and (a[0]["nome"], a[0]["cam"], a[0]["segundos"]) == ("Pessoa", "garagem", 12) and urllib.request.urlopen(urllib.request.Request(f"{W}/api/alerta/{a[0]['id']}.jpg", headers={"Cookie": ck}), timeout=8).read(2) == b"\xff\xd8")
manda(), manda(rot="car")
confere("aviso: a mesma coisa uma vez a cada 90 s, outra coisa passa", [x["nome"] for x in av()] == ["Pessoa", "Carro"])
casa.avisos.l = []
for x in casa.avisos.ultimas:
    casa.avisos.ultimas[x] -= 100
manda()
confere("aviso: a mesma visita com outro numero nao repete, mesmo depois de 90 s", av() == [])
for x in casa.avisos.visitas.values():
    x["t"] -= 200
manda()
confere("aviso: outra visita avisa", len(av()) == 1)
casa.avisos.l = []
aj(), manda(rot="car", tipo="update", parado=True), manda(rot="car", parado=True), manda(rot="car")
confere("aviso: carro estacionado nao avisa nem segura o que chega", len(av()) == 1)
casa.avisos.l = []
aj(notif_carro=False, notif_outros=True), manda(rot="car"), manda(rot="dog")
confere("aviso: segue os ajustes da caixinha", [x["nome"] for x in av()] == ["Cachorro"])
aj(dnd_agora=True, dnd_cam_urgente=False), manda()
confere("aviso: calado no Nao perturbe", len(av()) == 1)
aj(dnd_agora=True, dnd_cam_urgente=True), manda(rot="car"), manda()
confere("aviso: pessoa fura o Nao perturbe se a caixinha deixa", [x["nome"] for x in av()] == ["Cachorro", "Pessoa"])
p, h = {**avisos_web.PADRAO, "dnd_prog": True, "dnd_dias": [4]}, lambda dia, hora: time.struct_time((2026, 1, 1, hora, 0, 0, dia, 1, 0))
confere("aviso: horario do Nao perturbe", [avisos_web.calado(p, h(*x)) for x in ((4, 22), (4, 23), (5, 6), (5, 7), (4, 6))] == [False, True, True, False, False])
casa.avisos.l[-1]["em"] -= 60
confere("aviso: o velho some", [x["nome"] for x in av()] == ["Cachorro"])
aj()
confere("sair", pede("/api/sair", {}, ck2)[0] == 200 and pede("/api/estado", ck=ck2)[0] == 401 and pede("/api/estado", ck=ck)[0] == 200)
confere("sair em todos", pede("/api/sair", {"todos": True}, ck)[0] == 200 and pede("/api/estado", ck=ck)[0] == 401)
ult = [pede("/api/entrar", {"pin": "0"})[0] for _ in range(6)]
confere("trava depois de 5 erros, mesmo com o PIN certo", ult[-1] == 429 and pede("/api/entrar", {"pin": "24681357"})[0] == 429)
relogio = time.monotonic      # a maquina acabou de ligar: a primeira leitura nao espera a idade da lista
time.monotonic = lambda: 5.0
novo = dados.Fonte("nova", lambda: "lido", 120)
novo.pega()
time.monotonic = relogio
time.sleep(.3)
confere("maquina recem-ligada le na hora", novo.valor == "lido")
print("tudo certo" if not confere.erros else f"{confere.erros} erro(s)")
sys.exit(bool(confere.erros))
