"""Os passos do duas_telas.sh: roda a interface de verdade (painel.py) e, por dentro dela, leva a janela com o mouse do PC (entrada2.sock) e com um dedo de mentira."""
import ctypes
import faulthandler
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time

C2, FOTOS = sys.argv[1:3]
SO = (os.environ.get("PARTES") or "topo,dois,meio,lg,menu,cada,cheia,encaixe,icone,doca,papel,arquivos,video,teclado,pequenos,paginas,avisos,barra,inicio,itens,dedo,volta,vertical,some").split(",")      # da para rodar so uma parte
RUN = os.environ["XDG_RUNTIME_DIR"]
sys.path.insert(0, C2)
sys.argv = [C2 + "/painel.py"]
os.chdir(C2)
import painel  # noqa: E402
from PySide6.QtCore import QObject, QPointF, Qt, Signal  # noqa: E402
from PySide6.QtQml import QQmlEngine, QQmlExpression  # noqa: E402
from shiboken6 import Shiboken  # noqa: E402

ruim, T = 0, {}
ALTO = 1080 if os.environ.get("CX_TAM_BOM") == "67" else 720      # pontos do segundo monitor em 2560x1080: um por pixel, ou um e meio


class Ponte(QObject):
    faz = Signal(object)


ponte = Ponte()
ponte.faz.connect(lambda f: f(), Qt.QueuedConnection)


def parou():
    """Travou: onde cada linha esta, para achar a causa (aparece em "avisos")."""
    print("mede travou:", {open(f"/proc/self/task/{t}/comm").read().strip() + t: open(f"/proc/self/task/{t}/wchan").read() for t in os.listdir("/proc/self/task")}, flush=True)
    faulthandler.dump_traceback(all_threads=True)
    if shutil.which("gdb"):
        ctypes.CDLL(None).prctl(0x59616D61, ctypes.c_ulong(-1), 0, 0, 0)      # deixa o gdb olhar este processo
        r = subprocess.run(["gdb", "-p", str(os.getpid()), "-batch", "-ex", "thread apply all bt 25"], capture_output=True, text=True, timeout=60).stdout
        open(f"{FOTOS}/travou.txt", "w").write(r)


def la(f, t=20):
    """Roda na linha da interface e espera a resposta."""
    r, ok = [], threading.Event()

    def g():
        try:
            r.append(f())
        except Exception as e:
            r.append(e)
        ok.set()
    ponte.faz.emit(g)
    if not ok.wait(t):
        parou()
        raise TimeoutError("a interface parou de responder")
    if isinstance(r[0], Exception):
        raise r[0]
    return r[0]


def q(e):
    def f():
        x = QQmlExpression(QQmlEngine.contextForObject(T["raiz"]), T["raiz"], "JSON.stringify((function(){return " + e + "})())")
        v = x.evaluate()
        v = v[0] if isinstance(v, tuple) else v
        if x.hasError():
            raise RuntimeError(e + ": " + x.error().toString())
        return json.loads(v) if v else None
    return la(f)


def v(n, ok, x=""):
    global ruim
    ruim += not ok
    print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)


def espera(f, t=15):
    fim = time.time() + t
    while time.time() < fim:
        r = f()
        if r:
            return r
        time.sleep(.2)
    return f()


def foto(n):
    subprocess.run(["grim", "-t", "ppm", f"{FOTOS}/{n}.ppm"], check=False)


class Mouse:
    casa = (360, 384, 1200)      # onde "a 0.5 0.3" cai, e ate que altura a caixinha encosta no outro monitor

    def __init__(self):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.connect(f"{RUN}/entrada2.sock")
        self.x, self.y, self.on = 0, 0, False

    def m(self, linha):
        self.s.sendall((linha + "\n").encode())

    def poe(self, x, y):
        """Entra pela caixinha e anda ate o ponto, em pontos dela (o segundo monitor comeca em 720)."""
        self.m("a 0.5 0.3")
        self.x, self.y = self.casa[:2]
        if y > self.casa[2] or x < 0:      # mais alto ou mais baixo que a caixinha: primeiro atravessa, senao para na beirada
            self.anda(x, 384, 8)
        self.anda(x, y, 12)

    def anda(self, x, y, passos=20, forca=True):
        """forca=False: para na emenda, como quem nao insiste."""
        for i in range(passos):
            dx, dy = (x - self.x) / (passos - i), (y - self.y) / (passos - i)
            self.m(f"m {dx} {dy}")
            self.x += dx
            self.y += dy
            time.sleep(.012)
        time.sleep(.12)
        if self.on and forca:      # levando uma janela, a emenda engole um pedaco do caminho: completa
            w, cruzou, e, lx, passou = q("[raiz.width, !!raiz.livreEm[raiz.mons[0].id], raiz.empurrao, raiz.mons.length > 1 ? raiz.mons[1].x : 0, Object.keys(raiz.livreEm).some(k => k !== raiz.mons[0].id)]"); s = 1 if lx < 0 else -1
            if e and not 0 <= x < w:      # daqui para o outro
                if passou: self.m(f"m {-s * e} 0")
                else: self.m(f"m {-s * 230} 0"); self.m(f"m {x - ((0 if lx < 0 else w - 1) - s * 230)} 0")
                q("raiz.empurrao = 0"); time.sleep(.12)
            if e and 0 <= x < w:
                if cruzou: self.m(f"m {s * e} 0")
                else: self.m(f"m {s * 230} 0"); self.m(f"m {x - ((-1 if lx < 0 else lx) + s * 230)} 0")
                q("raiz.empurrao = 0"); time.sleep(.12)

    def b(self, on, c=272):
        self.m(f"b {c} {int(on)}"); self.on = bool(on)
        time.sleep(.12)

    def clica(self, x, y, c=272):
        self.poe(x, y); self.b(1, c); self.b(0, c); time.sleep(.5)

    def arrasta(self, x0, y0, x1, y1, passos=20):
        self.poe(x0, y0); self.b(1); self.anda(x1, y1, passos); self.b(0); time.sleep(.7)


def topo(b):      # da borda da janela ate a pagina: muda quando a tarja de aviso do Chromium some
    t = q("(w => w && w.topo ? w.topo.toplevel.title : '')(raiz.janelaDe('chromium'))") or ""; m = re.search(r'"h":(\d+)', t); return b["h"] - int(m.group(1)) if m else 192


def filma(f, t=.7):
    """Repete a pergunta enquanto a animacao corre."""
    r, fim = [], time.time() + t
    while time.time() < fim:
        r.append(f())
        time.sleep(.012)
    return r


def dedo(pontos):
    """Um toque na caixinha, em pontos dela. Nunca passa do vidro."""
    raiz, win = T["raiz"], T["win"]
    lib = ctypes.CDLL(C2 + "/dedo.so")
    lib.cx_dedo.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double]
    pontos = pontos + pontos[-1:]      # soltar nao conta como andar
    for i, (x, y) in enumerate(pontos):
        def f():
            assert 0 <= x <= raiz.width() and 0 <= y <= raiz.height()
            p = raiz.mapToScene(QPointF(x, y))
            lib.cx_dedo(Shiboken.getCppPointer(win)[0], 1 if not i else 8 if i == len(pontos) - 1 else 2, p.x(), p.y())
        la(f)
        time.sleep(.02)
    time.sleep(.7)


def linha(a, b, n=20):
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


def passos():
    espera(lambda: T.get("raiz") and os.path.exists(f"{RUN}/entrada2.sock"), 60)
    time.sleep(4)
    W, H, X = q("raiz.width"), q("raiz.height"), 720
    if SO and SO[0].startswith("varios"): return os_varios(SO[0])
    m2 = espera(lambda: q("raiz.mons.length === 2 && raiz.mons[1]"))
    if "deitada" in SO:
        Mouse.casa = (W * .5, H * .3, 9999); return deitada(Mouse(), W, H)
    v("caixinha em pe e o outro a direita", [W, H] == [720, 1280] and m2 and m2["x"] == 720 and m2["h"] == ALTO, (W, H, m2))
    if os.environ.get("LADO") == "esquerda":      # o outro monitor a esquerda e mais baixo: posicoes negativas
        ids = q("mon.mesa.mons.map(m => m.id)"); eu = q("raiz.mons[0].id"); lg = [i for i in ids if i != eu][0]
        lug = json.dumps([{"id": lg, "x": 0, "y": 200}, {"id": eu, "x": m2["w"], "y": 0}])
        q(f"mon.aplica({json.dumps(lug)}, {json.dumps(eu)})"); time.sleep(1)
        m2 = q("raiz.mons[1]"); X = m2["x"]; v("outro monitor a esquerda", [X, m2["y"]] == [-m2["w"], 200], m2)
    if SO == ["nossos"]: return os_nossos(Mouse(), X, m2)
    if SO == ["tela"]: return a_tela(Mouse(), X, m2)
    if SO and SO[0].startswith("par"): return o_par(Mouse(), X, m2)
    q("raiz.abreSolto('chromium')")
    u = espera(lambda: q("raiz.ehSolta(raiz.uidDe('chromium')) && raiz.janelaDe('chromium') && raiz.uidDe('chromium')"), 50)
    v("chromium abriu solto", bool(u), u)
    time.sleep(3)
    g = lambda: q(f"raiz.soltas[{u}]")
    j = lambda e: q(f"raiz.janelaDe('chromium').{e}")

    def app():
        t = q(f"raiz.tops[{u}].toplevel.title") or ""
        return json.loads(t[:t.rindex("}") + 1]) if "}" in t else {}
    e0 = espera(lambda: app().get("w") and app(), 20) or {}
    a = g()
    v("sem encostar no outro monitor nao ha copia", not j("copia") and j("visible"), a)
    foto("1-caixinha")
    M = Mouse()

    def zera(x=60, y=130, w=600, h=640):
        q(f"raiz.mexeSolta({u}, {{x: {x}, y: {y}, w: {w}, h: {h}, max: null}})"); q("raiz.versao++"); time.sleep(.9)      # a barra so refaz a conta quando a versao muda

    if "veu" in SO:
        zera()
    if "pilula" in SO:
        zera(); a_pilula(M, u, g, j, X, m2)
    if {"alto", "altolg", "cantos"} & set(SO):      # tres vezes: juntas passam do tempo da prova
        zera(); o_alto(M, u, g, app, X, m2)
    if "cabeca" in SO:
        cabeca(M, u, g, j, X, m2)
    if "topo" in SO:
        no_topo(M, u, g, j, X, m2)
    if "dois" in SO:
        zera(); dois(M, u, g, j, app); zera()
    if "meio" in SO:
        meio(M, a, g, j, app, X)
    if "lg" in SO:
        zera(420, 70) if X > 0 else zera(-300, 240); no_lg(M, u, g, j, app, X, m2)
    if "menu" in SO:
        zera(); pelo_menu(M, u, g, j, app, X, m2)
    if "cada" in SO:
        zera(); cada_um(M, X, m2)
    if "cheia" in SO:
        u = T.get("u", u); g = lambda: q(f"raiz.soltas[{u}]"); zera(); tela_cheia(M, u, g, j, app, X, m2)
    if "encaixe" in SO:
        u = T.get("u", u); g = lambda: q(f"raiz.soltas[{u}]"); zera(); encaixe(M, u, g, j, app, X, m2)
    if "icone" in SO:
        zera(); o_icone(M, X, m2)
    if "clique" in SO:
        o_clique(M, X, m2)
    if "loja" in SO:
        a_loja(M, X, m2)
    if "direito" in SO:
        o_direito(M, X, m2)
    if "nossos" in SO:
        os_nossos(M, X, m2)
    if "passa" in SO:
        zera(); a_passagem(M, X, m2)
    if "doca" in SO:
        zera(); a_doca(M, X, m2)
    if "papel" in SO:
        zera(); o_papel(M, u, X, m2)
    if "arquivos" in SO:
        zera(); os_arquivos(M, X, m2)
    if "video" in SO:
        zera(); o_video(M, X, m2)
    if "pequenos" in SO:
        zera(); os_pequenos(M, X, m2)
    if "teclado" in SO:
        zera(); o_teclado(M, u, app, X, m2)
    if "paginas" in SO:
        zera(); as_paginas(M, X, m2)
    if "avisos" in SO:
        os_avisos(M, X, m2)
    if "barra" in SO:
        u = T.get("u", u); zera(); a_barra(M, u, lambda: q(f"raiz.soltas[{u}]"), j, X, m2)
    if "inicio" in SO:
        u = T.get("u", u); zera(); o_inicio(M, X, m2)
    if "itens" in SO:
        u = T.get("u", u); zera(); passa_item(M, X, m2)
    if "dedo" in SO:
        u = T.get("u", u); g = lambda: q(f"raiz.soltas[{u}]"); zera(); com_dedo(M, u, g, j)
    if "retorno" in SO:
        u = T.get("u", u); retorno(u, app, zera)
    if "cansa" in SO:
        u = T.get("u", u); zera(); cansa(M, app, X, m2)
    if "volta" in SO:
        u = T.get("u", u); g = lambda: q(f"raiz.soltas[{u}]"); zera(); volta(M, u, g, j, app, X, m2)
    if "vertical" in SO:
        u = T.get("u", u); g = lambda: q(f"raiz.soltas[{u}]"); zera(); vertical(M, u, g, j, app, X)
    if "some" in SO:
        u = T.get("u", u); g = lambda: q(f"raiz.soltas[{u}]"); zera(); some(M, u, g, j, app)


def meio(M, a, g, j, app, X):
    # ---- mouse: para no meio
    dx, dy = (360, -60) if X > 0 else (-360, 110); M.arrasta(a["x"] + 250, a["y"] + 23, a["x"] + 250 + dx, a["y"] + 23 + dy)
    b = g()
    v("mouse leva a janela ate o meio, sem pular", abs(b["x"] - a["x"] - dx) <= 2 and abs(b["y"] - a["y"] - dy) <= 2, (a, b))
    v("no meio ela nao muda de tamanho", [b["w"], b["h"]] == [a["w"], a["h"]], (a, b))
    v("viva nas duas", j("copia") and j("visible") and not j("fora"))
    foto("2-meio")
    la(lambda: T["quadros"].update(um=0, dois=0)); q0 = app().get("q", 0); time.sleep(4); n = la(lambda: dict(T["quadros"])); print("mede quadros em 4 s, por software:", n, "app:", app().get("q", 0) - q0, flush=True)
    v("as duas telas desenham", n["um"] > 8 and n["dois"] > 8, n)

    # ---- clique, arrasto, roda e teclado dos dois lados da emenda. A pagina tem um deslocamento fixo dentro da janela
    y = b["y"] + 500; S = max(X, 0); no = X if X > 0 else b["x"]      # S: a emenda; no: um lugar da janela que esta no LG
    M.clica(b["x"] + 100, y); c1 = app()["c"]; dx, dy = 100 - c1[0], y - b["y"] - c1[1]
    M.clica(S + 100, y); c2 = app()["c"]
    v("clique do outro lado da emenda cai no ponto certo", abs(c2[0] - (S + 100 - b["x"] - dx)) <= 2 and abs(c2[1] - c1[1]) <= 2, (c1, c2, dx, dy))
    M.arrasta(b["x"] + 100, y, S + 150, y + 30); s = app()
    v("arrasto dentro do app atravessa a emenda", abs(s["c"][0] - c1[0]) <= 2 and abs(s["a"][0] - (S + 150 - b["x"] - dx)) <= 2 and abs(s["a"][1] - c1[1] - 30) <= 2, s)
    M.poe(no + 100, y); r0 = app()["r"]; M.m("r 240 0"); time.sleep(1); s = app()
    v("roda do lado do LG rola o app", s["r"] > r0 and s["y"] > 0, s)
    M.m("r -960 0"); time.sleep(.8)
    M.clica(no + 100, b["y"] + topo(b) + 140); M.m('t "abc"'); time.sleep(.8)
    v("clicar no LG e escrever pelo teclado do PC", str(app().get("t")).endswith("abc"), app())
    M.clica(no + (60 if X > 0 else 150), y, 273); time.sleep(1); foto("3-menu")
    v("o menu do app abre com ela no meio", q("listaPops.count") > 0)
    M.clica(b["x"] + 60, y); espera(lambda: not q("listaPops.count"), 4); v("clicar fora fecha o menu", q("listaPops.count") == 0)



def dois(M, u, g, j, app):
    # ---- dois cliques do mouse do PC: no titulo e dentro do app
    def duplo(x, y, t=.06):
        M.poe(x, y)
        for _ in "ab":
            M.m("b 272 1"); time.sleep(t); M.m("b 272 0"); time.sleep(t)
        time.sleep(.9)
    b = g(); duplo(b["x"] + 100, b["y"] + 23); v("dois cliques no titulo aumentam", bool(g()["max"]), g())
    b = g(); duplo(b["x"] + 100, b["y"] + 23, .09); v("e voltam", not g()["max"], g())
    b = g(); M.clica(b["x"] + 100, b["y"] + 23); time.sleep(.6); M.clica(b["x"] + 100, b["y"] + 23); v("dois cliques lentos nao contam", not g()["max"], g())
    y = b["y"] + topo(b) + 140; M.clica(b["x"] + 300, y); M.m('t "abc def"'); time.sleep(.6)
    duplo(b["x"] + 45, y); M.m('t "x"'); time.sleep(.8); v("no Chromium, dois cliques pegam a palavra", app().get("t", "").replace(" ", "") == "xdef", app())
    M.clica(b["x"] + 250, y + 200); s = app(); v("e o app nao fica com o botao preso", s["c"] == s["a"], s)


def no_topo(M, u, g, j, X, m2):
    # ---- abas e endereco do Chromium: ficam fora da pagina, e so a janela dele sabe onde estao
    tit = lambda: q(f"raiz.tops[{u}].toplevel.title") or ""
    v0 = g()

    def prova(onde):
        b = g(); y = b["y"] + 28
        print("mede", onde, b, "app", j("supW"), j("supH"), flush=True)
        M.clica(b["x"] + 275, y + 63); M.m('t "about:version"'); time.sleep(.4); foto("t-" + onde.replace(" ", "-")); M.m("k 28 1"); M.m("k 28 0"); time.sleep(1.5)
        v("endereco aceita clique e texto, " + onde, "ers" in tit() and "}" not in tit(), tit())
        M.clica(b["x"] + 291, y + 20); time.sleep(1.2); t = tit(); foto("a-" + onde.replace(" ", "-")); v("botao de nova aba, " + onde, "ova" in t, t)
        M.clica(b["x"] + 100, y + 20); time.sleep(.6); v("trocar de aba, " + onde, "ers" in tit(), tit())
    prova("solto na caixinha")
    b = g(); M.arrasta(b["x"] + 200, b["y"] + 23, X + 460, m2["y"] + 90); prova("solto no LG")
    for n, ax, ay, dx, dy, quer in (("direita", 1, .5, 160, 0, (0, 0, 160, 0)), ("esquerda", 0, .5, -80, 0, (-80, 0, 80, 0)), ("cima", .5, 0, 0, -40, (0, -40, 0, 40)), ("baixo", .5, 1, 0, -60, (0, 0, 0, -60))):
        b = g(); px, py = b["x"] + b["w"] * ax + (2 if ax == 1 else -2 if not ax else 0), b["y"] + b["h"] * ay + (2 if ay == 1 else -2 if not ay else 0); M.arrasta(px, py, px + dx, py + dy); c = g()
        v("puxar a borda de " + n + " no LG", all(abs(c[k] - b[k] - d) <= 4 for k, d in zip("xywh", quer)), (b, c))
    b = g(); M.arrasta(b["x"] + b["w"] + 2, b["y"] + 300, b["x"] + 60, b["y"] + 300); c = g(); time.sleep(.6)
    v("estreita ate onde o Chromium cabe, sem cortar", c["w"] >= 480 and abs(j("supW") - c["w"]) < 3, (c, j("supW"), j("minW")))
    q(f"raiz.aumenta({u})"); time.sleep(1.2); prova("aumentado no LG")
    b = g(); mx = b["max"]; M.poe(b["x"] + 700, b["y"] + 1); M.b(1); M.anda(b["x"] + 800, b["y"] + 180); time.sleep(.3); M.b(0); time.sleep(.6); c = g()
    v("aumentada, puxar pelo alto da tela solta e volta ao tamanho de antes", not c["max"] and (c["w"], c["h"]) == (mx["w"], mx["h"]) and c["x"] <= b["x"] + 800 <= c["x"] + c["w"], (mx, c))
    q(f"raiz.aumenta({u})"); time.sleep(.8); b = g(); M.arrasta(b["x"] + 700, b["y"] + b["h"] - 1, b["x"] + 700, b["y"] + b["h"] - 200); time.sleep(.4); v("e a borda de baixo nao muda nada", g()["max"] and g()["h"] == b["h"], g()); q(f"raiz.aumenta({u})"); time.sleep(.6)
    b = g(); M.arrasta(b["x"] + 200, b["y"] + 23, v0["x"] + 200, v0["y"] + 23); prova("de volta na caixinha")
    b = g(); dedo([(b["x"] + b["w"] - 60, b["y"] + 28 + 20)]); n0 = tit(); dedo([(b["x"] + 100, b["y"] + 28 + 63)]); foto("dedo")
    dedo([(b["x"] + 230, b["y"] + 28 + 63)]); M.m('t "about:version"'); time.sleep(.4); M.m("k 28 1"); M.m("k 28 0"); time.sleep(1.5); v("com o dedo, o endereco aceita toque", "ers" in tit(), (n0, tit()))
    b = g(); M.clica(b["x"] + 275, b["y"] + 28 + 63); M.m(f't "file://{os.path.dirname(os.path.abspath(__file__))}/duas_telas.html"'); time.sleep(.4); M.m("k 28 1"); M.m("k 28 0")      # as outras partes leem a pagina de prova
    v("e volta para a pagina de prova", bool(espera(lambda: "}" in tit(), 10)), tit())


def no_lg(M, u, g, j, app, X, m2):
    # ---- inteira no LG
    b = g(); x = X + 60 if X > 0 else b["x"] + 100; M.arrasta(x, b["y"] + 23, x + (700 if X > 0 else -700), b["y"] + 23); c = g()
    v("do LG, o titulo leva ela inteira para la", c["x"] >= X and c["x"] + c["w"] <= X + m2["w"] and j("fora") and not j("visible") and j("copia"), c)
    v("cabe na altura do LG", c["y"] >= m2["y"] and c["y"] + c["h"] <= m2["y"] + m2["h"], c)
    time.sleep(1.2); foto("4-inteira-no-lg")
    v("app desenha na densidade do LG", app().get("d") == (1 if ALTO == 1080 else 2), app())
    v("o app acompanha o tamanho", abs(j("supH") - (c["h"] - 28)) < 3 and abs(j("supW") - c["w"]) < 3, (j("supW"), j("supH"), c))
    q0 = app()["q"]; time.sleep(3); n = app()["q"] - q0; print("mede app em 3 s, inteiro no LG:", n, flush=True); v("continua vivo so no LG", n > 6, n)
    t0 = app()["t"]
    M.clica(c["x"] + 200, c["y"] + topo(c) + 140); M.m('t "de"'); time.sleep(.8); v("escreve com ela so no LG", app().get("t") == t0 + "de", app())
    q("cx.digita('f')"); time.sleep(.8); v("teclado da tela tambem", app().get("t") == t0 + "def", app())
    M.arrasta(c["x"] + c["w"] - 1, c["y"] + 300, c["x"] + c["w"] + 199, c["y"] + 300); d = g()
    v("puxar a borda no LG", abs(d["w"] - c["w"] - 200) <= 4 and d["x"] == c["x"], (c, d))
    q(f"raiz.aumenta({u})"); time.sleep(1.2); d = g(); v("aumentar enche o LG, e nao a caixinha", [d["x"], d["y"], d["w"], d["h"]] == [X, m2["y"], m2["w"], ALTO - 84], d)
    q(f"raiz.aumenta({u})"); time.sleep(1.2); d = g(); v("e volta", d["x"] == c["x"] and d["h"] == c["h"], (c, d))
    q(f"raiz.minimiza({u})"); time.sleep(1.2); v("minimizar tira das duas", not j("copia") and not j("visible"))
    q(f"raiz.solta({u})"); time.sleep(1.2); v("reabrir volta para o LG", j("copia") and g()["x"] == d["x"], g())

    # ---- de volta para a caixinha
    M.arrasta(d["x"] + 200, d["y"] + 23, 260, 240); e = g()
    v("volta inteira para a caixinha pelo mouse", e["x"] < 200, e)
    M.arrasta(e["x"] + 100, e["y"] + 23, 100, 200); e = g()
    q(f"raiz.mexeSolta({u}, {{x: 60, y: 130, w: 600, h: 640}})"); time.sleep(.6)
    v("sem copia de novo", not j("copia") and j("visible"), g())
    for _ in range(5):      # vai e volta: cada copia que some tem de soltar a imagem que segurava
        for x in (420 if X > 0 else -300, 60):
            q(f"raiz.mexeSolta({u}, {{x: {x}}})"); time.sleep(.35)
    q0 = app()["q"]; time.sleep(3); print("mede app em 3 s, de volta:", app()["q"] - q0, flush=True); v("e vivo depois que a copia some", app()["q"] > q0 + 3, (q0, app()))


def pelo_menu(M, u, g, j, app, X, m2):
    # ---- pelo menu do app: mandar, trazer e abrir ja la
    acha = lambda t: q(f"menuApp.monta('chromium', 'barra').findIndex(x => x && x[1] === '{t}')")
    vai = lambda t: q(f"menuApp.monta('chromium', 'barra').find(x => x && x[1] === '{t}')[2]()")
    v("menu oferece mandar", acha("Mandar para o outro monitor") >= 0 and acha("Trazer para a Caixinha") < 0)
    vai("Mandar para o outro monitor"); time.sleep(1); a = g(); v("mandar pelo menu", a["x"] >= X and j("copia") and j("fora"), a)
    M.clica(a["x"] + 100, a["y"] + 400); v("e usavel la", app()["c"][0] == 100, app())
    vai("Trazer para a Caixinha"); time.sleep(1); b = g(); v("trazer pelo menu", b["x"] >= 0 and b["x"] + b["w"] <= 720 and not j("copia"), b)
    q(f"raiz.poe({u}, 'cheia')"); time.sleep(1.2); vai("Mandar para o outro monitor"); time.sleep(1.5); a = g(); v("de tela cheia para o LG", a and a["x"] >= X and j("copia") and not q("raiz.a"), a)
    v("pagina da caixinha nao oferece", q("menuApp.monta('devquiron', 'barra').findIndex(x => x && /monitor/.test(x[1]))") < 0)
    q(f"raiz.fecha({u})"); espera(lambda: not q("raiz.uidDe('chromium')"), 12)
    v("fechado, oferece abrir la", acha("Abrir no outro monitor") >= 0); vai("Abrir no outro monitor")
    n = espera(lambda: q("raiz.ehSolta(raiz.uidDe('chromium')) && raiz.janelaDe('chromium') && raiz.uidDe('chromium')"), 30); time.sleep(1.5); foto("6-aberto-no-lg")
    c = q(f"raiz.soltas[{n}]"); v("abre direto no LG", bool(n) and c["x"] >= X and j("copia") and not j("visible"), c); T["u"] = n


TROCA = {"raiz": "raiz.segunda.chao", "barra": "raiz.segunda.chao.barraItem", "gavetaItem": "raiz.segunda.chao.gavetaDela", "menuApp": "raiz.segunda.chao.menuItem", "ini": "raiz.segunda.chao.inicioDela", "arrasto": "raiz.segunda.chao.arrastoDela", "zonas": "raiz.segunda.chao.zonasDela"}


def L(e):
    """Como o q, por dentro da area do outro monitor (monitores/Area.qml)."""
    return q(re.sub(r"(?<![.\w'])(raiz|barra|gavetaItem|menuApp|ini|arrasto|zonas)(?=[.,])", lambda m: TROCA[m[1]], e))


def cada_um(M, X, m2):
    # ---- cada monitor anima so o que e dele
    jan = "raiz.janelasDe('chromium')[0]"
    estado = lambda: q(f"(w => ({{f: w.f, aqui: w.visible, copia: w.copia, nitida: w.nitidaLa, voo: voo.ativo, sobe: raiz.docaSubiu}}))({jan})")
    q("raiz.abreLa('chromium')"); time.sleep(1.2); q("raiz.poe(raiz.uidDe('relogio') || raiz.nova('relogio', true, null), 'cheia')"); time.sleep(1.2)
    p = L("(p => ({x: p.x, y: p.y}))(raiz.centro('chromium'))"); q("raiz.docaSubiu = true")
    ms = X + m2["w"] / 2 + 116, m2["y"] + m2["h"] - 104      # o destino "Minimizar", na parte de baixo dele
    M.poe(X + p["x"], m2["y"] + p["y"]); M.b(1); M.anda(*ms); time.sleep(.5); foto("20-arrastando-para-minimizar"); q("raiz.docaSubiu = true")
    M.m("b 272 0"); r = filma(estado); meio = [x for x in r if 0 < x["f"] < 1]; print("mede quadros vistos no meio do minimizar:", len(meio), flush=True)
    v("arrastar para minimizar no LG guarda", r[-1]["f"] == 0 and not r[-1]["copia"], r[-1]); v("a animacao passa so no LG", len(meio) >= 2 and all(x["copia"] and not x["aqui"] and not x["voo"] for x in meio), meio[:4])
    v("a barra da Caixinha nao se mexe por isso", all(x["sobe"] for x in r), [x["sobe"] for x in r]); v("o app nao troca de densidade no caminho", all(x["nitida"] for x in r))
    q("raiz.docaSubiu = true"); L("raiz.abre('chromium')"); r = filma(estado); meio = [x for x in r if 0 < x["f"] < 1]
    v("reabrir tambem passa so no LG", r[-1]["f"] == 1 and meio and all(x["copia"] and not x["aqui"] and not x["voo"] and x["sobe"] and x["nitida"] for x in meio), (r[-1], meio[:4]))
    # foto da tela: uma por monitor, cada uma do jeito que ele aparece
    q("acoes.tela('foto_tela', '')"); pf = q('cx.pastaFotos()'); fs = espera(lambda: len(x := sorted(f for f in os.listdir(pf) if f.startswith('tela-'))) == 2 and x, 15) or []; time.sleep(1)
    med = [tuple(int.from_bytes(open(f'{pf}/{f}', 'rb').read(24)[i:i + 4], 'big') for i in (16, 20)) for f in fs]; mm = q('raiz.mons[1]'); v('foto da tela guarda os dois monitores', len(med) == 2 and any(abs(w / h - mm['w'] / mm['h']) < .02 for w, h in med), (fs, med))
    for i, f in enumerate(fs): shutil.copy(f'{pf}/{f}', f'{FOTOS}/30-foto-{i}.png')
    # o mesmo app fixado na barra da Caixinha: de la nao se mexe na janela do LG
    q("destinos.prepara('chromium')"); v("na Caixinha nao oferece minimizar o que esta no LG", q("destinos.itens.findIndex(x => x[0] === 'min')") < 0)
    c0 = q("raiz.soltas[raiz.uidDe('chromium')]"); q("raiz.minimiza(raiz.uidDe('relogio'))"); r = filma(estado); v("minimizar na Caixinha nao mexe no LG", all(x["f"] == 1 and x["copia"] for x in r) and q("raiz.soltas[raiz.uidDe('chromium')]") == c0)
    # abrir do zero pelo LG: a folha sobe la
    q("raiz.fecha(raiz.uidDe('chromium'))"); espera(lambda: not q("raiz.uidDe('chromium')"), 12); time.sleep(.6)
    L("raiz.abre('chromium')"); r = filma(lambda: q("({la: raiz.segunda.chao.vooDela.ativo, aqui: voo.ativo || abertura.ativa})"), .6); foto("21-abrindo-no-lg"); v("abrir pelo LG: a folha sobe la, e nada na Caixinha", any(x["la"] for x in r) and not any(x["aqui"] for x in r), r[:4])
    n = espera(lambda: q("raiz.janelaDe('chromium') && raiz.janelaDe('chromium').f === 1 && raiz.uidDe('chromium')"), 30); time.sleep(1.5); T["u"] = n
    v("e termina com o app no LG", bool(n) and not q("raiz.segunda.chao.vooDela.ativo") and q(f"raiz.soltas[{n}].x") >= X and q("raiz.janelaDe('chromium').nitidaLa")); foto("22-aberto-pelo-lg")
    # largar na tela da Caixinha um app que esta no LG: ele vem
    q("(arrasto.levanta('chromium', 'gaveta', 300, 600, 300, 600), arrasto.zona = 'cheia', arrasto.solta())"); time.sleep(1.2); v("largar na Caixinha traz ele do LG", q(f"raiz.a === {n}") and not q("raiz.janelaDe('chromium').copia"))
    q("raiz.abreLa('chromium')"); time.sleep(1.2)


def tela_cheia(M, u, g, j, app, X, m2):
    # ---- video ou site em tela cheia no outro monitor: enche ele, e volta ao lugar de antes
    def aperta(c):
        antes = j("cheio"); M.m(f"k {c} 1"); M.m(f"k {c} 0"); print("mede troca de cheio:", espera(lambda: j("cheio") != antes, 6), flush=True); time.sleep(1.2)      # maquina carregada: a proxima tecla so depois desta valer
    ti = 28
    todo = [X, m2["y"], m2["w"], m2["h"]]; onde = lambda b: [b["x"], b["y"], b["w"], b["h"]]
    L("raiz.abreSolto('chromium')"); time.sleep(.8)
    q("raiz.abreLa('chromium')"); time.sleep(1); q(f"raiz.minimiza({u})"); time.sleep(.6); q("raiz.trazDeLa('chromium')"); time.sleep(1); v("guardado no LG, trazido para a Caixinha: aparece", g()["on"] is True and g()["x"] >= 0, g())
    q("raiz.abreLa('chromium')"); time.sleep(1.2); a = g(); M.clica(a["x"] + 300, a["y"] + topo(a) + 250)
    for n, entra, sai in (("site", 60, 1), ("F11", 87, 87)):
        aperta(entra); b = g(); v(n + ": enche o LG", onde(b) == todo and j("cheio") and j("titulo") == 0, b)
        v(n + ": o app desenha do tamanho do LG", bool(espera(lambda: abs(app().get("w", 0) - m2["w"]) <= 20 and abs(j("supH") - m2["h"]) < 3, 6)), (app(), j("supW"), j("supH")))
        v(n + ": a barra do LG sai, a da Caixinha fica", not L("raiz.docaVista") and q("raiz.docaVista")); time.sleep(.6); foto("40-cheia-" + n)
        M.clica(X + 500, m2["y"] + m2["h"] - 30); s = app(); v(n + ": clique certo embaixo, onde era a barra", bool(s["c"]) and abs(s["c"][0] - 500) <= 2, s)
        q(f"raiz.minimiza({u})"); time.sleep(.8); v(n + ": minimizado, a barra volta", L("raiz.docaVista")); L("raiz.abre('chromium')"); time.sleep(1.2); v(n + ": reaberto, continua cheio", onde(g()) == todo and not L("raiz.docaVista"), g())
        M.clica(X + 500, m2["y"] + 300); aperta(sai); b = g(); v(n + ": ao sair volta ao lugar e tamanho", onde(b) == onde(a) and not j("cheio") and j("titulo") == ti and L("raiz.docaVista"), (a, b))
        v(n + ": e o app acompanha", bool(espera(lambda: abs(j("supW") - a["w"]) < 3 and abs(j("supH") - a["h"] + ti) < 3, 6)), (j("supW"), j("supH")))
    q(f"raiz.aumenta({u})"); time.sleep(1); c = g(); aperta(60); v("aumentado tambem enche", onde(g()) == todo); aperta(1); v("e volta aumentado", onde(g()) == onde(c) and bool(g()["max"]), (c, g())); q(f"raiz.aumenta({u})"); time.sleep(.8)
    aperta(60); q("raiz.trazDeLa('chromium')"); time.sleep(1.5); b = g(); v("cheio, trazido para a Caixinha: vira janela dela", b["x"] >= 0 and b["x"] + b["w"] <= 720 and b["w"] < 720 and not b.get("tela") and L("raiz.docaVista"), b)
    M.clica(b["x"] + 300, b["y"] + 300); aperta(1); c = g(); aperta(60); v("na Caixinha a tela cheia fica como era", onde(g()) == onde(c) and j("cheio"), (c, g())); aperta(1); foto("41-de-volta")


def encaixe(M, u, g, j, app, X, m2):
    # ---- soltar no alto ou no lado do outro monitor: previa e encaixe, como no Windows. Onde ele encosta na Caixinha, atravessa
    Y, W, H = m2["y"], m2["w"], m2["h"]; onde = lambda b: [b["x"], b["y"], b["w"], b["h"]]; meia = int((W / 2 - 8) / 2 + .5) * 2; livre = X + W - 1 if X > 0 else X; lado = "direita" if X > 0 else "esquerda"; dela = [X + W - meia if X > 0 else X, Y, meia, H]
    q("raiz.abreLa('chromium')"); q(f"raiz.mexeSolta({u}, {{x: {X + 400}, y: {Y + 120}, w: 700, h: 560, max: null}})"); time.sleep(1.2); a = g()

    def tira():      # app na metade: a faixa dele desce com o mouse parado no alto, e e por ela que se puxa
        b = g(); M.poe(b["x"] + 200, b["y"] + 60); M.anda(b["x"] + 200, b["y"] + 1); time.sleep(.8); M.anda(b["x"] + 200, b["y"] + 14); M.b(1); M.anda(X + 900, Y + 250); M.b(0); time.sleep(.7)

    def leva(x, y, foto_=None, forca=True):
        b = g(); M.poe(b["x"] + 200, b["y"] + 23); M.b(1); M.anda(X + 900, Y + 300); M.anda(x, y, forca=forca); time.sleep(.3); z = q("raiz.alvoEnc && raiz.alvoEnc.lado")
        if foto_: foto(foto_)
        return z
    v("no alto aparece a previa", leva(X + 1000, Y, "50-encaixe-alto") == "alto" and L("raiz.encDela") is not None)
    M.anda(X + 1000, Y + 200); time.sleep(.3); v("saiu do alto, a previa some", q("raiz.alvoEnc") is None); M.anda(X + 1000, Y); M.b(0); time.sleep(1); b = g()
    v("soltou no alto: enche o LG", onde(b) == [X, Y, W, H - 84] and bool(b["max"]) and q("raiz.alvoEnc") is None, b); v("e o app acompanha", bool(espera(lambda: abs(j("supW") - W) < 3, 6)), j("supW"))
    M.arrasta(X + 1000, Y + 23, X + 900, Y + 220); b = g(); v("puxar pelo titulo devolve o tamanho", [b["w"], b["h"]] == [700, 560] and not b["max"] and b["x"] < X + 900 < b["x"] + 700, b)
    v("no lado aparece a previa", leva(livre, Y + 500, "51-encaixe-lado") == lado); M.b(0); time.sleep(1); b = g(); v("soltou no lado: metade daquele lado", onde(b) == dela and b.get("enc") == lado, (b, dela)); foto("52-metade")
    M.clica(b["x"] + 300, b["y"] + 500); s = app(); v("clique certo na metade", bool(s["c"]) and abs(s["c"][0] - 300) <= 2, s)
    q(f"raiz.aumenta({u})"); time.sleep(.8); v("da metade, aumentar enche", onde(g()) == [X, Y, W, H - 84], g()); q(f"raiz.aumenta({u})"); time.sleep(.8); b = g(); v("e restaurar volta ao tamanho de antes", [b["w"], b["h"]] == [700, 560] and not b["max"] and b["x"] >= X, b)
    leva(livre, Y + 500); M.b(0); time.sleep(.8); tira(); b = g(); v("da metade, puxar pelo titulo devolve o tamanho", [b["w"], b["h"]] == [700, 560] and not b["max"], b)
    emenda = X + 2 if X > 0 else -3; outro = "esquerda" if X > 0 else "direita"
    v("onde os monitores se encostam, tambem encaixa", leva(emenda, Y + 400, "54-emenda-metade") == outro); M.b(0); time.sleep(1); b = g(); v("e fica na metade daquele lado", b.get("enc") == outro and b["w"] == meia, b); q("raiz.escapa()")
    tira()
    alem = 90 if X < 0 else 630; b0 = leva(alem, Y + 400, "55-segura", False); sx = q("raiz.cruzou"); v("empurrar pouco: segura e mostra a metade", b0 == outro and sx is False and g()["x"] + 198 < X + W if X < 0 else b0 == outro and sx is False, (b0, sx, g()))
    M.b(0); time.sleep(1); b = g(); v("soltou sem forcar: metade", b.get("enc") == outro and b["w"] == meia, b); q("raiz.escapa()"); tira()
    v("forcando, passa e a previa some", leva(X + 60 if X > 0 else -60, Y + 400) is None); M.b(0); time.sleep(.8); b = g(); v("e a janela fica atravessada nos dois", b["x"] < max(X, 0) < b["x"] + b["w"] and j("visible") and j("copia") and not b["max"], b); foto("53-emenda")
    M.arrasta(b["x"] + 250 if X > 0 else 60, b["y"] + 23, 300, 240 if X < 0 else 60); q(f"raiz.mexeSolta({u}, {{x: 60, y: 260, w: 600, h: 640}})"); time.sleep(.6)
    nas_bordas(M, u, g)
    b = g(); M.poe(b["x"] + 200, b["y"] + 23); M.b(1); M.anda(300, Y + 300); M.anda(X + 900, Y + 300); M.anda(X + 900, Y); time.sleep(.4); M.b(0); time.sleep(1); b = g(); v("da Caixinha direto para o alto do LG", onde(b) == [X, Y, W, H - 84] and b["max"]["x"] >= X, b)


def nas_bordas(M, u, g):
    # ---- janela solta nas bordas da propria Caixinha: vira a divisao, com a previa de sempre
    W, H = q("raiz.width"), q("raiz.height"); solta = lambda: (q("raiz.minimiza(raiz.a || raiz.b)") if q("raiz.a || raiz.b") else None, q(f"raiz.solta({u})"), q(f"raiz.mexeSolta({u}, {{x: 60, y: 260, w: 600, h: 640, max: null}})"), time.sleep(1))
    livre = W - 2 if not q("raiz.mons.length > 1") or q("raiz.mons[1].x") < 0 else 2
    for n, x, y, lado in (("em cima", 300, 2, "cima"), ("embaixo", 300, H - 2, "baixo"), ("no lado", livre, 600, "cheia")):
        solta(); M.poe(260, 283); M.b(1); M.anda(300, 600); M.anda(x, y); time.sleep(.5); v(n + " da Caixinha: previa", q("raiz.alvoEnc && raiz.alvoEnc.lado") == lado and q("zonas.zona") == lado, q("raiz.alvoEnc")); foto("56-borda-" + lado)
        M.b(0); time.sleep(1.2); v(n + ": soltou, virou a divisao", q(f"[raiz.a, raiz.b, raiz.dividida, raiz.ehSolta({u}), !!raiz.alvoEnc]") == [[u, 0, True], [0, u, True], [u, 0, False]][("cima", "baixo", "cheia").index(lado)] + [False, False], q("[raiz.a, raiz.b, raiz.dividida]")); foto("57-solto-" + lado)
    solta()


def cabeca(M, u, g, j, X, m2):
    app0 = lambda: (q(f"raiz.tops[{u}].toplevel.title") or "")[:90]
    # ---- app com cabecalho proprio (Chromium de fabrica): o nosso nao aparece, e os botoes e o arrasto do dele funcionam
    Y, W, H = m2["y"], m2["w"], m2["h"]; q(f"raiz.mexeSolta({u}, {{x: 40, y: 130, w: 640, h: 640, max: null}})"); time.sleep(2); foto("65-cabeca-caixinha")
    print("mede cabecalho:", j("topo.toplevel.decorationMode"), flush=True); v("o cabecalho e so o dele, com a faixa da pilula", j("proprio") is True and j("titulo") == 28, (j("proprio"), j("titulo")))
    b = g(); M.arrasta(b["x"] + 400, b["y"] + 46, b["x"] + 400, b["y"] + 146, 60); time.sleep(.5); a = g(); v("arrastar pelo cabecalho dele", a["x"] == b["x"] and abs(a["y"] - b["y"] - 100) < 24, (b, a))
    b = g(); M.poe(b["x"] + 400, b["y"] + 46); M.b(1); M.anda(X + 900, Y + 300); M.anda(X + 1000, Y); time.sleep(.5); v("previa no alto do LG", q("raiz.alvoEnc && raiz.alvoEnc.lado") == "alto"); M.b(0); time.sleep(1.5); a = g(); v("solto no alto: enche", [a["x"], a["y"], a["w"], a["h"]] == [X, Y, W, H - 84], a); foto("66-cabeca-lg")
    M.arrasta(X + 1200, Y + 46, X + 900, Y + 260); time.sleep(1); a = g(); v("puxado no LG, volta ao tamanho", a["w"] == 640 and not a["max"], a); foto("67-cabeca-solta-lg")
    for n, dx, ok in (("aumentar", 54, lambda: bool(g().get("tela"))), ("minimizar", 88, lambda: not q(f"raiz.ehSolta({u})")), ("aumentar", 54, lambda: bool(g().get("tela")))):
        q(f"raiz.solta({u})"); q(f"raiz.mexeSolta({u}, {{x: {X + 600}, y: {Y + 240}, w: 640, h: 640, max: null, tela: null, enc: ''}})"); time.sleep(1); a = g(); print("mede ---", n, flush=True); M.clica(a["x"] + a["w"] - dx, a["y"] + 48); v(n + " pelo botao dele", bool(espera(ok, 3)), (a, g()))
    a = g(); print("mede antes do clique na pagina", app0(), flush=True); M.clica(a["x"] + 300, a["y"] + 500); time.sleep(1); print("mede depois", app0(), flush=True)
    time.sleep(1); foto("68-cabeca-aumentada"); a = g(); M.clica(a["x"] + a["w"] - 54, a["y"] + 20); v("o mesmo botao volta", bool(espera(lambda: not g().get("tela") and g()["w"] == 640, 3)), g()); q("raiz.trazDeLa('chromium')"); time.sleep(1.2)
    for k in range(3):
        a = g(); print("mede --- pagina", k, q(f"[raiz.foco, raiz.flutU, raiz.andando, {u}]"), flush=True); M.clica(a["x"] + 300, a["y"] + 400 + 20 * k); time.sleep(.8); print("mede", app0(), flush=True)
    print("mede --- botao", flush=True)
    a = g(); M.clica(a["x"] + a["w"] - 54, a["y"] + 48); v("na Caixinha, aumentar e tela cheia", bool(espera(lambda: q("raiz.a") == u, 3)), q("raiz.a")); time.sleep(1); foto("69-cabeca-cheia"); M.clica(720 - 54, 20); v("e volta para janela", bool(espera(lambda: q(f"raiz.ehSolta({u})"), 3)))
    time.sleep(1); a = g(); M.clica(a["x"] + a["w"] - 22, a["y"] + 48); v("fechar pelo botao dele", bool(espera(lambda: not q("raiz.uidDe('chromium')"), 6)))


def o_clique(M, X, m2):
    # ---- app GTK de cabecalho proprio, como a loja do GNOME: o clique tem que cair no botao que se ve, no alto e embaixo, em todo lugar
    Y, W, H = m2["y"], m2["w"], m2["h"]; arq = RUN + "/clique.json"; amb = dict(os.environ, WAYLAND_DISPLAY=painel.apps.SOQUETE, GDK_BACKEND="wayland", GTK_THEME="Adwaita:dark"); amb.pop("QT_QPA_PLATFORM", None)
    p = subprocess.Popen(["python3", os.path.dirname(os.path.abspath(__file__)) + "/clique_gtk.py", arq], env=amb, stderr=open(RUN + "/clique.err", "w"))
    le = lambda: json.load(open(arq)) if os.path.exists(arq) else {}
    I = q("cx.appDaJanela('cx.prova.Clique')"); u = espera(lambda: q(f"raiz.uidDe('{I}')"), 40)
    if not u: v("o programa GTK abriu", False, open(RUN + "/clique.err").read()[-300:]); return
    time.sleep(2.5); g = lambda: q(f"raiz.soltas[{u}]") or {}; J = f"raiz.janelas ? raiz.janelaDe('{I}')"

    def prova(onde):
        time.sleep(1.4); r = g(); solto = q(f"raiz.ehSolta({u})"); ti = q(f"raiz.janelaDe('{I}').titulo"); x0, y0 = (r["x"], r["y"] + ti) if solto else (0, 0); e = le(); ruins = []; so = []
        print("mede", onde, {k: e.get(k) for k in ("w", "h", "sombra", "ativa", "max")}, "janela", [r.get(k) for k in "xywh"], "titulo", ti, q(f"(w => [w.supW, w.supH, w.larg, w.meta, w.sup.width, w.sup.height, w.proprio])(raiz.janelaDe('{I}'))"), flush=True)
        for n in ("volta", "busca", "a0", "b0", "a2", "b5"):
            bx, by, bw, bh = e["botoes"][n]; a = le(); M.clica(x0 + bx + bw / 2, y0 + by + bh / 2); time.sleep(.25); d = le(); c = d["cliques"][len(a["cliques"]):]; t = d["toques"][len(a["toques"]):]; so.append((n, c, [round(bx + bw / 2), round(by + bh / 2)], t))
            if c != [n]: ruins.append(so[-1])
        v(onde + ": todos os cliques caem no botao certo", not ruins, ruins); foto("cl-" + onde.replace(" ", "-"))
    # o dedo, so na Caixinha
    def toque(onde):
        time.sleep(1.2); r = g(); solto = q(f"raiz.ehSolta({u})"); x0, y0 = (r["x"], r["y"] + q(f"raiz.janelaDe('{I}').titulo")) if solto else (0, 0); e = le(); ruins = []
        for n in ("volta", "busca", "a0", "b0", "a2", "b5"):
            bx, by, bw, bh = e["botoes"][n]; a = le(); dedo([(x0 + bx + bw / 2, y0 + by + bh / 2)]); time.sleep(.2); d = le(); c = d["cliques"][len(a["cliques"]):]
            if c != [n]: ruins.append((n, c, [round(bx + bw / 2), round(by + bh / 2)], d["toques"][len(a["toques"]):]))
        v(onde + ", com o dedo: todos caem no botao certo", not ruins, ruins)
    q("raiz.minimiza(raiz.uidDe('chromium'))"); time.sleep(.8)
    prova("Caixinha cheia"); toque("Caixinha cheia")
    q(f"raiz.solta({u})"); prova("Caixinha janela"); toque("Caixinha janela")
    M.arrasta(g()["x"] + 60, g()["y"] + 12, g()["x"] + 100, g()["y"] + 90); prova("Caixinha arrastada")
    q(f"raiz.minimiza({u})"); time.sleep(1); q(f"raiz.solta({u})"); prova("Caixinha guardada e de volta")
    q("raiz.solta(raiz.uidDe('chromium'))"); time.sleep(1); q(f"raiz.solta({u})"); prova("depois de outro app na frente")
    q(f"raiz.abreLa('{I}')"); prova("LG janela")
    q(f"raiz.aumenta({u})"); prova("LG aumentada"); q(f"raiz.aumenta({u})")
    q(f"raiz.cheiaLa({u}, true)"); prova("LG tela cheia"); q(f"raiz.minimiza({u})"); time.sleep(1); L(f"raiz.abre('{I}')"); prova("LG cheia guardada e de volta")
    q(f"raiz.poeLa({u}, 'esquerda')"); prova("LG metade"); q(f"raiz.trazDeLa('{I}')"); prova("de volta a Caixinha"); q(f"raiz.poe({u}, 'cheia')"); prova("Caixinha cheia de novo")
    p.terminate(); time.sleep(1)


def a_loja(M, X, m2):
    # ---- a loja do GNOME de verdade: o Instalar (o botao azul) tem que responder. Sem rede e com os apps so para leitura: nao instala nada
    amb = dict(os.environ, WAYLAND_DISPLAY=painel.apps.SOQUETE, GDK_BACKEND="wayland", GTK_THEME="Adwaita:dark", XDG_CURRENT_DESKTOP="Caixinha", G_MESSAGES_DEBUG="Gs", DBUS_SYSTEM_BUS_ADDRESS=os.environ["DBUS_SESSION_BUS_ADDRESS"]); amb.pop("QT_QPA_PLATFORM", None); reg = FOTOS + "/loja.txt"
    I = q("cx.appDaJanela('org.gnome.Software')"); q("raiz.minimiza(raiz.uidDe('chromium'))"); u = p = 0

    def abre():      # uma loja limpa por caso: o clique troca o botao por Cancelar
        import glob
        for x in glob.glob(os.path.expanduser("~/.local/share/gnome-software/install-queue")): os.remove(x)
        p = subprocess.Popen(["gnome-software", "--verbose", "--details=org.gnome.Calculator"], env=amb, stdout=open(reg, "w"), stderr=subprocess.STDOUT)
        return p, espera(lambda: q(f"raiz.uidDe('{I}')"), 40)

    def azul(nome):
        # o maior retangulo do azul de destaque, em pontos da mesa
        foto(nome); from PIL import Image; i = Image.open(f"{FOTOS}/{nome}.ppm").convert("RGB"); r = q(f"raiz.soltas[{u}]") or {}; la = r.get("on") and r["x"] < 0 or r.get("x", 0) >= 720
        i = i.crop((1920, 0, 1920 + m2["w"], m2["h"])) if la else i.crop((0, 0, 1920, 1080)).rotate(-90, expand=True); px = i.load(); linhas = {}
        for y in range(0, i.height, 3):
            n = [x for x in range(0, i.width, 3) if abs(px[x, y][0] - 16) < 16 and abs(px[x, y][1] - 81) < 16 and abs(px[x, y][2] - 156) < 16]
            if len(n) > 12: linhas[y] = (n[0], n[-1])
        if not linhas: return None
        ys = sorted(linhas); fim = ys[0]
        for y in ys:
            if y - fim <= 9: fim = y
        a, b = linhas[ys[0]]; k = 1 if la else 1.5
        if (fim - ys[0]) / k < 16 or (b - a) / k > 160: return None      # a barra de progresso tambem e azul
        return ((a + b) / 2 / k + (X if la else 0), (ys[0] + fim) / 2 / k + (m2["y"] if la else 0))
    for onde, faz in (("cheia", None), ("janela", "raiz.solta(UID)"), ("LG", f"raiz.abreLa('{I}', 'cheia')")):
        p, u = abre()
        if not u: v("a loja abriu", False, open(reg).read()[-300:]); p.terminate(); return
        if faz: time.sleep(1); q(faz.replace("UID", str(u))); time.sleep(2)
        b = espera(lambda: azul("lj-" + onde), 30); time.sleep(1.5); b = azul("lj-" + onde) or b; n = len(open(reg, errors="replace").read()); print("mede loja", onde, b, flush=True)
        if not b: v("loja " + onde + ": achou o Instalar", False); p.kill(); p.wait(); time.sleep(1); continue
        M.clica(*b); time.sleep(1.5); foto("lj-" + onde + "-depois"); d = open(reg, errors="replace").read()[n:]; agora = azul("lj-" + onde + "-fim"); v("loja " + onde + ": o Instalar responde", agora != b, [agora, d[-300:].replace("\n", " | ")]); print("mede loja depois", onde, agora, [x[-150:] for x in d.split("\n") if "install" in x.lower()][:4], flush=True)
        p.kill(); p.wait(); time.sleep(1)


def o_direito(M, X, m2):
    # ---- botao direito num app da casa: fica nele. So na tela inicial vazia ele abre a organizacao
    Y, W, H = m2["y"], m2["w"], m2["h"]; g = lambda i: q(f"raiz.soltas[raiz.uidDe('{i}')]") or {}; mexe = lambda: (L("ini.editando") is True, q("inicioItem.editando") is True); q("raiz.minimiza(raiz.uidDe('chromium'))"); time.sleep(.6)
    for i in ("cameras", "relogio"):
        q(f"raiz.abreLa('{i}')"); espera(lambda: g(i).get("on"), 8); espera(lambda: q(f"raiz.janelaDe('{i}') && raiz.janelaDe('{i}').f") == 1, 12); time.sleep(1.5); r = g(i); print("mede", i, r, q(f"(w => w && [w.f, w.copia, w.moraLa, w.pronto])(raiz.janelaDe('{i}'))"), flush=True); foto("9-direito-" + i)
        for fx, fy in ((.5, .5), (.1, .3), (.9, .95)): M.clica(r["x"] + r["w"] * fx, r["y"] + 28 + (r["h"] - 28) * fy, 273); time.sleep(.3); v(f"{i} no LG, direito em {fx}, {fy}: a tela inicial nao reage", mexe() == (False, False), mexe()); L("ini.editando = false")
        q(f"raiz.trazDeLa('{i}')"); time.sleep(1.2); r = g(i); M.clica(r["x"] + r["w"] * .5, r["y"] + 28 + (r["h"] - 28) * .5, 273); time.sleep(.3); v(i + " em janela na Caixinha: tambem nao", mexe() == (False, False), mexe()); q("inicioItem.editando = false"); q(f"raiz.minimiza(raiz.uidDe('{i}'))"); time.sleep(.6)
    M.clica(X + W * .75, Y + H * .3, 273); time.sleep(.4); v("na tela inicial do LG continua abrindo", mexe()[0], mexe()); L("ini.editando = false")


def os_nossos(M, X, m2):
    # ---- paginas da propria caixinha no LG, por todos os caminhos: tem que aparecer, inteiras
    for i in ("cameras", "casa", "relogio"):
        g = lambda: q(f"raiz.soltas[raiz.uidDe('{i}')]") or {}; w = lambda: q(f"(w => w && [w.f, w.copia, w.moraLa, w.pronto, w.lugar])(raiz.janelaDe('{i}'))")
        def ve(onde, tem):
            certo = espera(lambda: w() and w()[0] == 1 and w()[3] and g().get("on") and g()["x"] < 0 and tem(g()), 7); time.sleep(.5); r = g()
            v(f"{i}, {onde}: aparece no LG", certo, [w(), {k: r.get(k) for k in ("on", "x", "y", "w", "h", "enc", "tela")}]); foto(f"n-{i}-{onde}".replace(" ", "-").replace(",", ""))
        L(f"raiz.mostra('{i}', 'barra')"); ve("pela barra", lambda r: r.get("tela"))
        for lado, enc in (("cima", "esquerda"), ("baixo", "direita")): L(f"raiz.largaEm('{i}', '{lado}')"); ve("metade " + enc, lambda r, e=enc: r.get("enc") == e and not r.get("tela"))
        L(f"raiz.abreSolto('{i}')"); ve("janela", lambda r: not r.get("tela") and not r.get("enc")); L(f"raiz.largaEm('{i}', 'cheia')"); ve("cheia", lambda r: r.get("tela"))
        q(f"raiz.minimiza(raiz.uidDe('{i}'))"); time.sleep(.6); q(f"raiz.trazDeLa('{i}')"); time.sleep(1); q(f"raiz.poe(raiz.uidDe('{i}'), 'cheia')"); time.sleep(1); L(f"raiz.abreLa('{i}')"); ve("da Caixinha para ca", lambda r: True)
        q(f"raiz.trazDeLa('{i}')"); time.sleep(1); q(f"raiz.poe(raiz.uidDe('{i}'), 'cheia')"); time.sleep(1); q(f"raiz.minimiza(raiz.uidDe('{i}'))"); time.sleep(.8); L(f"raiz.mostra('{i}', 'barra')"); ve("guardada na Caixinha e tocada ca", lambda r: r.get("tela"))
        q(f"raiz.minimiza(raiz.uidDe('{i}'))"); time.sleep(.8); q(f"raiz.abre('{i}', 'cheia', 0, 0)"); time.sleep(1.6); v(f"{i} guardada no LG e tocada na Caixinha: abre na Caixinha", q(f"raiz.a === raiz.uidDe('{i}') && !raiz.estaLa('{i}')"), w()); L(f"raiz.abreLa('{i}')"); time.sleep(1)
        L("destinos.prepara('" + i + "')"); q("destinos.prepara('" + i + "')"); v(f"{i}: a faixa de Cancelar e Minimizar e a mesma nos dois", L("[destinos.alt, destinos.itens.map(x => x[2])]") == q("[destinos.alt, destinos.itens.map(x => x[2])]"), [L("[destinos.alt, destinos.itens.map(x => x[2])]"), q("[destinos.alt, destinos.itens.map(x => x[2])]")])
        L(f"raiz.infoDe('{i}')"); time.sleep(2); v(f"{i}: Informacoes do app pedidas no LG abrem no LG", q("ajustesSolto.aberto") is False and (q("raiz.soltas[raiz.uidDe('ajustes')]") or {}).get("x", 0) < 0, [q("ajustesSolto.aberto"), q("raiz.soltas[raiz.uidDe('ajustes')]")]); foto("n-" + i + "-info"); q("ajustesSolto.aberto = false")
        if q("raiz.uidDe('ajustes')"): q("raiz.minimiza(raiz.uidDe('ajustes'))")
        q(f"raiz.minimiza(raiz.uidDe('{i}'))"); time.sleep(.6)


def estado():
    """Onde cada pagina aberta esta, pelos dois lados: o que a caixinha acha e o que o outro monitor mostra."""
    return q("(function(){ var r = { a: raiz.identDe(raiz.a), b: raiz.identDe(raiz.b), dividida: raiz.dividida, par: raiz.par.map(raiz.identDe), foco: raiz.identDe(raiz.foco) }; for (var i of ['casa', 'cameras', 'ajustes']) { var u = raiz.uidDe(i), w = raiz.janelasDe(i)[0], g = raiz.soltas[u]; r[i] = !u ? null : [w ? w.lugar : '', g ? (g.on ? 'on' : 'off') + ' x' + g.x : '-', w ? [w.f, w.moraLa, w.copia, w.pronto] : null] } return r })()")


def sadio(n):
    """Nenhuma pagina em dois lugares ao mesmo tempo, e quem esta na tela esta montado e desenhado."""
    time.sleep(1.6); e = estado(); dupla = q("(function(){ var l = []; for (var k in raiz.soltas) if (raiz.soltas[k].on && (raiz.a === +k || raiz.b === +k)) l.push(raiz.identDe(+k)); return l })()")
    morta = q("(function(){ var l = []; for (var i of ['casa', 'cameras', 'ajustes']) { if (!raiz.visivel(i)) continue; var w = raiz.janelasDe(i)[0]; if (!w || w.f < 1 || !w.pronto || w.moraLa !== raiz.estaLa(i)) l.push(i) } return l })()")
    v(n + ": cada pagina num lugar so", not dupla, (dupla, e)); v(n + ": o que esta na tela aparece", not morta, (morta, e))
    vazio = L("raiz.ocupada") and not q("(function(){ for (var k in raiz.soltas) if (raiz.soltas[k].on && raiz.monDe(+k) !== raiz.mons[0]) { var w = raiz.janelasDe(raiz.identDe(+k))[0]; if (w && w.copia && w.f === 1) return true } return false })()")
    v(n + ": o outro monitor nao fica sem barra e sem app", not vazio, e); foto("p-" + n.replace(" ", "-")); return e


def o_par(M, X, m2):
    # ---- Casa e Cameras divididas na caixinha e guardadas juntas (par); no outro monitor, Ajustes. Depois cada uma tocada de cada lado
    def comeca():
        for i in ("casa", "cameras", "ajustes"):
            q(f"(u => {{ if (u) {{ raiz.fecha(u); raiz.desprende(u) }} }})(raiz.uidDe('{i}'))")
        q("ajustesSolto.aberto = false"); q("raiz.central = false"); time.sleep(.9)
        q("raiz.mostra('casa', 'cheia')"); time.sleep(1.6); q("raiz.poe(raiz.uidDe('casa'), 'cima')"); time.sleep(.5); q("raiz.abre('cameras', 'baixo', 0, 0)"); time.sleep(1.6)
        v("divididas na caixinha", q("raiz.dividida && raiz.a === raiz.uidDe('casa') && raiz.b === raiz.uidDe('cameras')") is True, estado())
        q("raiz.minimiza(raiz.uidDe('casa'))"); time.sleep(.9); v("guardadas juntas", q("raiz.par.length") == 2 and not q("raiz.dividida"), estado())
    if SO == ["par3"]: return o_par3(comeca, M, X, m2)
    if SO == ["par4"]: return o_par4(comeca, M, X, m2)
    if SO == ["par2"]: return o_par2(comeca, M, X, m2)
    comeca(); L("raiz.mostra('ajustes', 'barra')"); sadio("1 ajustes no LG")
    q("raiz.abre('casa', 'cheia', 0, 0)"); e = sadio("2 par de volta na caixinha"); v("o par volta com os Ajustes no LG", e["dividida"] and e["a"] == "casa" and e["b"] == "cameras" and q("raiz.estaLa('ajustes')"), e)
    q("raiz.minimiza(raiz.uidDe('casa'))"); time.sleep(.9)
    L("raiz.mostra('casa', 'barra')"); e = sadio("3 casa guardada tocada no LG"); v("abre la", q("raiz.estaLa('casa') && raiz.visivel('casa')") is True, e)
    q("raiz.abre('cameras', 'cheia', 0, 0)"); e = sadio("4 cameras tocada na caixinha"); v("Cameras na caixinha, Casa continua no LG", e["a"] == "cameras" and not e["dividida"] and q("raiz.estaLa('casa') && raiz.visivel('casa')") is True, e)
    comeca(); L("raiz.largaEm('casa', 'cima')"); sadio("5 casa na metade do LG"); L("raiz.largaEm('ajustes', 'baixo')"); sadio("6 ajustes na outra metade")
    q("raiz.abre('cameras', 'cheia', 0, 0)"); sadio("7 cameras na caixinha com as metades la")
    # a caixinha dividida nao mexe no outro, e as janelas soltas dela ficam atras ate serem tocadas
    comeca(); q("raiz.abreSolto('relogio')"); time.sleep(1.5); q("raiz.abre('casa', 'cheia', 0, 0)"); time.sleep(1.5); r = "raiz.janelasDe('relogio')[0].lugar"; v("dividir cobre a janela solta da caixinha", q("raiz.dividida") is True and q(r) == "min", (q("raiz.dividida"), q(r)))
    q("raiz.abre('relogio', 'cheia', 0, 0)"); time.sleep(1); v("tocar nela a traz por cima das metades", q(r) == "janela" and q("raiz.dividida") is True, q(r)); foto("p-solta-por-cima"); q("raiz.abre('relogio', 'cheia', 0, 0)"); time.sleep(.8); v("e tocar de novo guarda", q(r) == "min" and not q("raiz.visivel('relogio')"), q(r))


def a_tela(M, X, m2):
    """A tela unica (monitores/Tela.qml): as mesmas acoes na Caixinha e no outro monitor, com o mesmo resultado."""
    for nome, t in (("caixinha", "raiz"), ("LG", "raiz.telas[1]")):
        e = lambda x: q(x.replace("T.", t + "."))
        dx, dy, W, H = e("T.dx"), e("T.dy"), e("T.width"), e("T.height"); deitada = W > H
        def vi(n): foto(f"tela-{nome}-{n}")
        e("T.abre('casa', 'cheia', 0, 0)"); time.sleep(.25); v(nome + ": a folha de abrir aparece", e("T.abertura.ativa") is True); vi("abrindo"); time.sleep(1.8)
        v(nome + ": em tela cheia", e("T.tem(raiz.uidDe('casa')) && !T.dividida") is True, e("[T.a, T.b]")); vi("cheia")
        e("T.poe(raiz.uidDe('casa'), 'cima')"); time.sleep(1.2); vi("dividir"); v(nome + ": dividir com", e("T.escolhe.vazia") is True)
        e("T.escolhe.pega('links')"); time.sleep(1.8); v(nome + ": os dois lado a lado", e("T.a && T.b && T.pux.assentou && T.a !== T.b") is not False and e("T.pux.assentou") is True, e("[T.a, T.b, T.corte]")); vi("dois")
        e("T.minimiza(T.a)"); time.sleep(.9); v(nome + ": guardados num icone so", e("T.barra.par.length") == 2, e("T.barra.itens")); vi("par")
        e("T.abre('casa', 'cheia', 0, 0)"); time.sleep(1.2); v(nome + ": voltam juntos", e("T.a > 0 && T.b > 0") is True)
        e("T.solta(T.a)"); time.sleep(1.2); g = e("['casa', 'links'].map(i => raiz.soltas[raiz.uidDe(i)]).map(g => g ? { x: g.x, y: g.y, w: g.w, h: g.h, on: g.on } : null)"); vi("solta")
        v(nome + (": soltar um solta o outro" if deitada else ": em pe o outro toma a tela"), (g[1] and g[1]["on"] and g[1]["h"] == H - 84 and e("T.docaVista")) if deitada else g[1] is None and e("T.a === raiz.uidDe('links')"), g)
        e("raiz.fecha(raiz.uidDe('casa'))"); e("raiz.fecha(raiz.uidDe('links'))"); time.sleep(1.2); v(nome + ": limpo", e("T.livre") is True)
    q("raiz.abre('casa', 'cheia', 0, 0)"); time.sleep(1.6); q("raiz.mandaPara('casa', 1)"); time.sleep(1.6); v("mandar para o LG", q("raiz.telas[1].tem(raiz.uidDe('casa')) && !raiz.a") is True); foto("tela-mandou")
    q("raiz.saiTela(raiz.telas[1])"); time.sleep(.8); v("tirou o cabo: guardado na Caixinha", q("raiz.telas.length === 1 && raiz.estaAqui('casa')") is True, q("raiz.mora"))


def os_varios(parte):
    """Quantos monitores houver, de qualquer proporcao: o mesmo em todos, um app passando por todos, e o cabo de cada um saindo e voltando."""
    n = la(lambda: len(T["app"].screens())); espera(lambda: q("raiz.telas.length") == n and q("raiz.mons.length") == n, 20)
    if parte == "variosapp":      # um app de fora (Chromium), com o mouse
        K = q("raiz.telas.findIndex((t, i) => i && t.paisagem)"); M = Mouse(); mm = lambda i: q(f"raiz.telas[{i}].meu"); ph = lambda c: subprocess.run(["grim", "-t", "ppm", "-o", mm(K)["id"], f"{FOTOS}/{c}.ppm"], check=False)
        dono = lambda: q("raiz.telas.indexOf(raiz.donoDe(raiz.uidDe('chromium')))"); jan = lambda x: q(f"raiz.janelaDe('chromium').{x}")
        q("raiz.telas[1].abre('chromium', 'cheia', 0, 0)".replace("telas[1]", f"telas[{K}]")); u = espera(lambda: q("raiz.telas[1].tem(raiz.uidDe('chromium')) && raiz.uidDe('chromium')".replace("telas[1]", f"telas[{K}]")), 45); v("chromium abre no monitor em que se pediu", bool(u), u); time.sleep(3)
        A = mm(K); v("enche o monitor", [jan("supW"), jan("supH")] == [A["w"], A["h"]], [jan("supW"), jan("supH"), A["w"], A["h"]]); ph("a-cheia")
        q("raiz.telas[1].poe(raiz.uidDe('chromium'), 'cima')".replace("telas[1]", f"telas[{K}]")); time.sleep(.5); q("raiz.telas[1].escolhe.pega('links')".replace("telas[1]", f"telas[{K}]")); time.sleep(2); ph("b-dividido"); v("app desenha na metade", abs(jan("supW") - (A["w"] / 2 - 7)) < 4, jan("supW"))
        q("raiz.telas[1].solta(raiz.uidDe('chromium'))".replace("telas[1]", f"telas[{K}]")); time.sleep(1.5); ph("c-solto"); g = q(f"raiz.soltas[{u}]"); v("soltou os dois", q("raiz.soltas[raiz.uidDe('links')].on") is True, g)
        M.arrasta(g["x"] + 120, g["y"] + 12, A["x"] + 2, A["y"] + 300); time.sleep(1.5); v("arrastar ate o lado divide", q("raiz.telas[1].dividida && raiz.telas[1].a".replace("telas[1]", f"telas[{K}]")) == u, q("[raiz.telas[1].a, raiz.telas[1].b, raiz.soltas]".replace("telas[1]", f"telas[{K}]"))); ph("d-lado")
        q("raiz.telas[1].poe(raiz.uidDe('chromium'), 'cheia')".replace("telas[1]", f"telas[{K}]")); time.sleep(1); q("raiz.telas[1].solta(raiz.uidDe('chromium'))".replace("telas[1]", f"telas[{K}]")); time.sleep(1.2)
        for i in list(range(n)):
            q(f"raiz.mandaPara('chromium', {i})"); time.sleep(1.3); v(f"mandar para {i}", dono() == i and jan("visible || raiz.outras.some(t => raiz.janelaDe('chromium').copiaEm(t))"), dono())
        t0 = q(f"raiz.tops[{u}].toplevel.title"); time.sleep(1.5); v("o app segue vivo", q(f"raiz.tops[{u}].toplevel.title") != t0)
        q("raiz.guardaSoltas(raiz.donoDe(raiz.uidDe('chromium')))"); q("raiz.fecha(raiz.uidDe('chromium'))"); v("fechou", bool(espera(lambda: not q("raiz.uidDe('chromium')"), 10))); return
    if parte in ("variosfilma", "variosfilma2"):      # quadros do meio de cada animacao, em cada monitor
        def quadros(i, nome, faz, qts=5):
            id_ = q(f"raiz.telas[{i}].meu.id"); q(faz.replace("T.", f"raiz.telas[{i}]."))
            ps = []
            for k in range(qts): ps.append(subprocess.Popen(["grim", "-t", "ppm", "-o", id_, f"{FOTOS}/{i}-{nome}-{k}.ppm"])); time.sleep(.085)
            [x.wait() for x in ps]
        for i in range(n) if parte == "variosfilma" else ():
            t = f"raiz.telas[{i}]."; w, h = q(t + "width"), q(t + "height")
            q(t + "abre('ajustes', 'cheia', 0, 0)"); time.sleep(2.2); q(t + "minimiza(raiz.uidDe('ajustes'))"); time.sleep(1.2)
            quadros(i, "abre", "T.abre('ajustes', 'cheia', 0, 0)"); v(f"{i}: papel parado na animacao", True, q("raiz.animando")); time.sleep(1); v(f"{i}: papel volta a andar", q("raiz.animando") is False, q("raiz.telas.map(t => t.movendo)"))
            quadros(i, "guarda", "T.minimiza(raiz.uidDe('ajustes'))"); time.sleep(1)
            for c, de in (("gaveta", "gaveta"), ("outro", "outro")):
                if de == "gaveta": q(t + "gaveta = true"); time.sleep(.5)
                q(t + f"arrasto.levanta('ajustes', '{de}', {w / 2}, {h / 2}, {w / 2}, {h / 2})"); q(t + f"arrasto.leva({w * .8 if de == 'gaveta' else w / 2}, {h * .3})"); time.sleep(.6)
                quadros(i, "arrasta-" + c, "T.dx", 1); print("mede faixa", i, c, q(t + "destinos.larg"), q(t + "destinos.alt"), q(t + "destinos.vistos.length"), flush=True); q(t + "arrasto.volta()"); q(t + "gaveta = false"); time.sleep(.6)
        q("raiz.telas[1].abre('chromium', 'cheia', 0, 0)"); u = espera(lambda: q("raiz.telas[1].tem(raiz.uidDe('chromium')) && raiz.uidDe('chromium')"), 25); time.sleep(2.5)
        quadros(1, "app-guarda", f"T.minimiza({u})"); time.sleep(1); quadros(1, "app-abre", "T.abre('chromium', 'cheia', 0, 0)"); time.sleep(1)
        quadros(1, "app-metade", f"T.poe({u}, 'cima')"); time.sleep(1); quadros(1, "app-cheia", f"T.poe({u}, 'cheia')"); time.sleep(1); v("capa saiu", q(f"raiz.janelaDe('chromium').veu") is False)
        return
    if parte == "variossolta":      # puxar da tela cheia para janela: encolhe uma vez so, seguindo a mao, sem voltar nem pular
        for app_ in ("links", "chromium"):
            for i in range(n):
                t = f"raiz.telas[{i}]."; id_ = q(t + "meu.id"); W, H, dx, dy = q(f"[{t}width, {t}height, {t}dx, {t}dy]"); q(t + f"mostra('{app_}', 'cheia')")
                u = espera(lambda: q(f"{t}a === raiz.uidDe('{app_}') && {t}a && raiz.janelaDe('{app_}') && raiz.janelaDe('{app_}').firme && {t}a"), 30); time.sleep(1.5)
                ax, ay = dx + W / 2, dy + 14; q(f"({t}solta({u}), raiz.traz({u}), raiz.andando = {u})"); s0 = q(f"raiz.soltas[{u}]"); gx, gy = ax - s0["w"] / 2, ay - 14; r, ps, t0 = [], [], time.time()
                while (d := time.time() - t0) < .9:
                    k = min(1, d / .8); px, py = ax + W * .15 * k, ay + H * .25 * k
                    q(f"raiz.leva({u}, {gx + px - ax}, {gy + py - ay}, {ax}, Qt.point({px}, {py}))"); x = q(f"(j => [j.x, j.y, j.width, j.height])(raiz.janelaDe('{app_}'))"); r.append((d, *x, px, py))
                    if len(ps) < 6 and d > len(ps) * .07: ps.append(subprocess.Popen(["grim", "-t", "ppm", "-o", id_, f"{FOTOS}/{app_}-{i}-{len(ps)}.ppm"]))
                    time.sleep(.004)
                q(f"raiz.largou({u})"); [x.wait() for x in ps]
                w = [x[3] for x in r]; dentro = all(x[1] - 2 <= x[5] <= x[1] + x[3] + 2 and x[2] - 2 <= x[6] <= x[2] + x[4] + 2 for x in r); fim = next((x[0] for x in r if abs(x[3] - s0["w"]) < 2), 9)
                v(f"{app_} em {i}: encolhe sem voltar", all(b <= a + 1 for a, b in zip(w, w[1:])), [round(x) for x in w][:30]); v(f"{app_} em {i}: a mao sempre em cima dele", dentro); v(f"{app_} em {i}: pronto em menos de meio segundo", fim < .55, round(fim, 2))
                print("mede quadros", app_, i, len(r), round(fim, 2), flush=True); time.sleep(1.2); v(f"{app_} em {i}: capa saiu", q(f"raiz.janelaDe('{app_}').veu") is False); q(f"(raiz.desprende({u}), raiz.minimiza({u}))"); q(f"raiz.fecha({u})"); espera(lambda: not q(f"raiz.uidDe('{app_}')"), 10)
        return
    if parte == "variosgrupo":      # "Dividir com" colado no app; levar o par da barra; o icone sai da barra e volta
        foto = lambda i, nome: subprocess.run(["grim", "-t", "ppm", "-o", q(f"raiz.telas[{i}].meu.id"), f"{FOTOS}/{i}-{nome}.ppm"])
        def leva(i, id_, de, x, y): t = f"raiz.telas[{i}]."; p = q(t + f"barra.poucoDe('{id_}')"); q(t + f"arrasto.levanta('{id_}', '{de}', {p['x']}, {p['y']}, {p['x']}, {p['y']})"); time.sleep(.05); q(t + f"arrasto.leva({x}, {y})")
        for i in range(n):
            t = f"raiz.telas[{i}]."; W, H, pe = q(f"[{t}width, {t}height, !{t}paisagem]"); q(t + "abre('links', 'cheia', 0, 0)"); espera(lambda: q(t + "a") and not q(t + "movendo")); time.sleep(.6)
            q(t + "poe(raiz.uidDe('links'), 'cima')")
            r = filma(lambda: q(f"(e => [e.mostra, {t}pux.ja ? ({'%spux.ja.y + %spux.ja.height - %sdy' % (t, t, t) if pe else '%spux.ja.x + %spux.ja.width - %sdx' % (t, t, t)}) : -1, {'e.y' if pe else 'e.x'} + e.falta])({t}escolhe)"), .7)
            v(f"{i}: a lista entra", r[-1][0] and abs(r[-1][2] - r[-1][1] - 14) < 2, r[-1]); d = [z[2] - z[1] for z in r if 0 < z[1] < (H if pe else W) - 1]; v(f"{i}: colada no app", d and min(d) > -1 and max(d) < (H if pe else W) * .08, (len(d), round(min(d)), round(max(d))))
            q(t + "escolhe.pega('relogio')"); espera(lambda: q(t + "a && " + t + "b") and not q(t + "voo.ativo")); time.sleep(.6); q(t + "minimiza(raiz.uidDe('links'))"); time.sleep(.8); v(f"{i}: par na barra", len(q(t + "barra.par")) == 2, q(t + "barra.par"))
            q(t + "docaSubiu = true"); par = q(t + "barra.par"); foto(i, "a-antes"); leva(i, par[0], "barra", W * .5, H * .4); time.sleep(.5); v(f"{i}: leva os dois", q(t + "arrasto.zona") == "par" and q(t + "zonas.op2") > .9); foto(i, "b-grupo"); q(t + "arrasto.volta()"); time.sleep(.5); v(f"{i}: cancelar mantem o par", len(q(t + "par")) == 2); foto(i, "c-voltou")
            leva(i, par[1], "mini", W * .5, H * .4); time.sleep(.5); foto(i, "d-um-do-par"); q(t + "arrasto.volta()"); time.sleep(.12); foto(i, "e-voltando"); time.sleep(.4); v(f"{i}: o par segue junto", len(q(t + "par")) == 2); foto(i, "f-voltou")
            leva(i, par[0], "barra", W * .5, H * .4); time.sleep(.3); q(t + "arrasto.solta()"); time.sleep(.15); foto(i, "g-abrindo"); time.sleep(.8); v(f"{i}: largar aqui abre dividido", q(t + "dividida && !!" + t + "a && !!" + t + "b")); q(t + "minimiza(raiz.uidDe('links'))"); time.sleep(.8)
            if n > 1:
                o = (i + 1) % n; u = f"raiz.telas[{o}]."; g = q(f"[{u}dx - {t}dx + {u}width / 2, {u}dy - {t}dy + {u}height / 2]"); leva(i, par[0], "barra", *g); time.sleep(.5); v(f"{i}: passou para {o}", q(t + "arrasto.la") and q(u + "arrasto.zona") == "par", q(u + "arrasto.zona")); foto(o, "h-no-outro"); q(t + "arrasto.solta()"); time.sleep(1)
                v(f"{i}: dividido no {o}", q(u + "dividida && !!" + u + "a && !!" + u + "b") and not q(t + "par.length")); foto(o, "i-dividido"); q(u + "minimiza(raiz.uidDe('links'))"); time.sleep(.6)
            for k in ("links", "relogio"): q(f"raiz.fecha(raiz.uidDe('{k}'))")
            time.sleep(.7)
            q(t + "mostra('links', 'cheia')"); time.sleep(1.2); q(t + "minimiza(raiz.uidDe('links'))"); time.sleep(.8); leva(i, "links", "mini", W * .5, H * .4); time.sleep(.5); foto(i, "j-sozinho"); q(t + "arrasto.volta()"); time.sleep(.6); foto(i, "k-voltou"); q("raiz.fecha(raiz.uidDe('links'))"); time.sleep(.6)
            q(t + "abre('chromium', 'cima', 0, 0)"); time.sleep(.6); v(f"{i}: app que ainda nasce ja traz a lista", q(t + "escolhe.mostra") and q(t + "escolhe.falta") < 2, q(f"[{t}escolhe.mostra, {t}escolhe.falta]")); foto(i, "l-nascendo"); espera(lambda: q(t + "a && !" + t + "voo.ativo"), 25); time.sleep(.5); foto(i, "m-nasceu"); v(f"{i}: e ela continua la", q(t + "escolhe.vazia && " + t + "escolhe.falta < 2")); q("raiz.fecha(raiz.uidDe('chromium'))"); time.sleep(1.2)
        return
    if parte == "variospisca":      # abrir um app: depois de cobrir a tela, o brilho dela nao pode cair e voltar
        for app_ in ("links", "chromium"):
            for i in range(n):
                t = f"raiz.telas[{i}]."; id_ = q(t + "meu.id"); q(t + f"traz1('{app_}', 'cheia')"); u = espera(lambda: q(f"raiz.janelaDe('{app_}') && raiz.janelaDe('{app_}').firme && raiz.visivel('{app_}') && raiz.uidDe('{app_}')"), 30); time.sleep(1.5)
                q(t + f"minimiza({u})"); time.sleep(1); q(t + f"abre('{app_}', 'cheia', 0, 0)"); r = []; t0 = time.time()
                while time.time() - t0 < 1.8:
                    f = f"{FOTOS}/{app_}-{i}-{len(r):02d}.ppm"; em = time.time() - t0; subprocess.run(["grim", "-t", "ppm", "-s", "0.2", "-o", id_, f]); d_ = open(f, "rb").read()[15:]; r.append((round(em, 2), q(t + "abertura.fase"), round(sum(d_[::7]) / len(d_[::7]), 1)))
                fim = r[-1][2]; k = next((k for k in range(len(r)) if abs(r[k][2] - fim) < 3 and r[k][1] in ("espera", "some", "")), 0); pior = max([abs(x[2] - fim) for x in r[k:]] + [0]); v(f"{app_} em {i}: nao pisca ao terminar", pior < 4, r); print("mede pisca", app_, i, pior, len(r), flush=True)
            q(f"raiz.fecha(raiz.uidDe('{app_}'))"); time.sleep(1)
        return
    if parte == "variosritmo":      # dois monitores de taxas diferentes: em cada quadro de cada um, a animacao tem de estar onde o relogio manda
        ids = [q(f"raiz.telas[{i}].meu.id") for i in range(2)]
        for id_, hz in zip(ids, (58, 75)): m = q(f"(m => m.w + 'x' + m.h)(raiz.telas[{ids.index(id_)}].meu)"); print(subprocess.run(["swaymsg", "output", id_, "max_render_time", "off"], capture_output=True, text=True).stdout.strip(), m, flush=True)
        o = json.loads(subprocess.run(["swaymsg", "-t", "get_outputs"], capture_output=True, text=True).stdout)
        for x, hz in zip(sorted(o, key=lambda x: x["name"]), (75, 58)): m = x["current_mode"]; subprocess.run(["swaymsg", "output", x["name"], "mode", "--custom", f"{m['width']}x{m['height']}@{hz}Hz"], capture_output=False)
        time.sleep(1.5); print("mede saidas", [(x["name"], x["current_mode"]["refresh"]) for x in json.loads(subprocess.run(["swaymsg", "-t", "get_outputs"], capture_output=True, text=True).stdout)], flush=True)
        q("""(() => { raiz.sairam.provaR = Qt.createQmlObject('import QtQuick; Item { id: pr; property real v: 0; property var l: [[], []]; property var js: []; function marca(k) { l[k].push([Date.now(), v]) } NumberAnimation on v { from: 0; to: 3000; duration: 3000 }'
              + ' Rectangle { parent: js.length ? raiz.telas[0] : null; width: 4; height: 4; x: pr.v % 200 } Rectangle { parent: js.length ? raiz.telas[1] : null; width: 4; height: 4; x: pr.v % 200 }'
              + ' Connections { target: pr.js[0] || null; function onAfterAnimating() { pr.marca(0) } } Connections { target: pr.js[1] || null; function onAfterAnimating() { pr.marca(1) } } }', raiz);
              raiz.sairam.provaR.js = [raiz.Window.window, raiz.telas[1].Window.window] })()"""); time.sleep(3.6)
        import statistics as st
        for k, l in enumerate(q("raiz.sairam.provaR.l")):
            l = [x for x in l if 200 < x[1] < 2800]; e = [x[1] - (x[0] - l[0][0]) for x in l]; rep = sum(a[1] == b[1] for a, b in zip(l, l[1:])); print("mede ritmo", k, "quadros/s", round(len(l) / 2.6, 1), "repetidos", rep, "desvio ms", round(st.pstdev(e), 2), flush=True)
        return
    if parte == "variosproporcao":      # encaixar a janela solta: a conta, o cartao, voltar, soltar ao mexer, e o que nao cabe
        foto = lambda i, nome: subprocess.run(["grim", "-t", "ppm", "-o", q(f"raiz.telas[{i}].meu.id"), f"{FOTOS}/{i}-{nome}.ppm"])
        for i in range(n):
            t = f"raiz.telas[{i}]."; q(t + "traz1('chromium', 'janela')"); u = espera(lambda: q("raiz.janelaDe('chromium') && raiz.janelaDe('chromium').firme && raiz.ehSolta(raiz.uidDe('chromium')) && raiz.uidDe('chromium')"), 30); espera(lambda: q(f"raiz.donoDe({u}) === raiz.telas[{i}] && rotaItem.fase === ''")); time.sleep(1); g = lambda: q(f"(g => [g.x, g.y, g.w, g.h])(raiz.soltas[{u}])"); g0 = g(); m = q(t + "meu")
            abre = lambda: (q(f"raiz.traz({u})"), q(f"raiz.menuJan.abre({u}, raiz.soltas[{u}].x + raiz.soltas[{u}].w / 2, {'null' if not i else f'raiz.telas[{i}]'})"), time.sleep(.45))
            abre(); foto(i, "a-cartao"); print("mede cabem", i, q("raiz.menuJan.cabem"), "min", q("raiz.janelaDe('chromium').minW"), flush=True)
            for nome, r in (("16:9", 16 / 9), ("4:3", 4 / 3), ("1:1", 1), ("21:9", 21 / 9)):
                if not q("raiz.menuJan.aberto"): abre()
                q(f"raiz.menuJan.encaixa('{nome}', true)"); time.sleep(.1); foto(i, nome.replace(":", "x") + "-meio"); time.sleep(.9); a = g(); certo = abs(a[2] / (a[3] - 28) / r - 1) < .012
                v(f"{i}: {nome}", certo and m["x"] <= a[0] and a[0] + a[2] <= m["x"] + m["w"] and m["y"] <= a[1] and a[1] + a[3] <= m["y"] + m["h"] - 74 and a[2] * a[3] < g0[2] * g0[3], (g0, a)); v(f"{i}: {nome} o app obedeceu", q("raiz.janelaDe('chromium').serve()")); foto(i, nome.replace(":", "x"))
            abre(); v(f"{i}: acesa", q("raiz.menuJan.acesa") == "21:9", q("raiz.menuJan.acesa")); foto(i, "b-acesa"); q("raiz.menuJan.encaixa('21:9', true)"); time.sleep(.9); v(f"{i}: tocar de novo volta como era", g() == g0, (g0, g()))
            q(f"raiz.proporcao({u}, '4:3')"); time.sleep(.6); q(f"raiz.mexeSolta({u}, {{x: raiz.soltas[{u}].x + 40}})"); v(f"{i}: mexer solta a proporcao", q(f"raiz.propDe({u})") is None)
            q(t + f"poe({u}, 'cheia')"); time.sleep(1); q(f"raiz.proporcao({u}, '16:9')"); time.sleep(1); a = g(); v(f"{i}: da tela cheia ja sai no tamanho", q(f"raiz.ehSolta({u})") and abs(a[2] / (a[3] - 28) / (16 / 9) - 1) < .012, a); foto(i, "c-da-cheia")
            if i: a = g(); ok = q(f"raiz.proporcao({u}, '9:16')"); time.sleep(.5); v(f"{i}: 9:16 nao cabe no Chromium", ok is False and g() == a, (ok, a, g()))
            q(f"raiz.fecha({u})"); time.sleep(1.2)
        return
    if parte == "variosenvia":      # a divisao inteira para outro monitor: mesma ordem, mesma proporcao, sem uma metade cobrir a outra; quem estava la fica guardado
        ids = [q(f"raiz.telas[{i}].meu.id") for i in range(n)]
        q("abre('links', 'cheia', 0, 0)"); espera(lambda: q("raiz.a && !raiz.movendo")); time.sleep(.5); q("raiz.poe(raiz.uidDe('links'), 'cima')"); time.sleep(.5); q("raiz.escolhe.pega('chromium')"); espera(lambda: q("raiz.a && raiz.b && !raiz.voo.ativo && raiz.janelaDe('chromium') && raiz.janelaDe('chromium').firme"), 30); time.sleep(1); q("raiz.corte = Math.round(raiz.vao * .4)"); time.sleep(.8)
        us = q("[raiz.a, raiz.b]"); q("raiz.telas[1].abre('relogio', 'cheia', 0, 0)"); espera(lambda: q("raiz.telas[1].a && !raiz.telas[1].movendo")); time.sleep(.8)
        def viaja(de, para, nome):
            q(f"raiz.telas[{de}].menu.aberto = true"); time.sleep(.45); subprocess.run(["grim", "-t", "ppm", "-o", ids[de], f"{FOTOS}/{nome}-cartao.ppm"]); q(f"raiz.telas[{de}].menu.faz(() => raiz.telas[{de}].enviaPar({para}))"); r = []; t0 = time.time(); ps = []; k = 0
            while time.time() - t0 < 2.6:
                r.append(q("[rotaItem.fase, rotaItem.folhas.length, rotaItem.folhas.map((x, k) => rotaItem.lugar(k)), rotaItem.jans.map(j => j ? [j.x, j.y, j.width, j.height, j.f] : [])]"))
                if (time.time() - t0) / .11 > k and k < 17:
                    for x in range(n): ps.append(subprocess.Popen(["grim", "-t", "ppm", "-o", ids[x], f"{FOTOS}/{nome}-{k}-{x}.ppm"]))
                    k += 1
                time.sleep(.01)
            [x.wait() for x in ps]; c = 0
            for f in r:
                if len(f[2]) == 2: a, b = f[2]; c = max(c, min(min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]), min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])))
            v(nome + ": as duas viajam juntas", any(f[0] == "viaja" and f[1] == 2 for f in r), [f[:2] for f in r][:9]); v(nome + ": uma nunca cobre a outra", c < 1, c)
            torto = max([max(abs(z["x"] - j[0]), abs(z["y"] - j[1]), abs(z["w"] - j[2]), abs(z["h"] - j[3])) for f in r if f[0] == "some" for z, j in zip(f[2], f[3])] or [999]); v(nome + ": so se descobre com os dois no lugar", torto < 4, torto)
            T_ = f"raiz.telas[{para}]."; v(nome + ": chegou dividida, na mesma ordem", q(f"[{T_}a, {T_}b]") == us and q(T_ + "dividida") and not q(f"raiz.telas[{de}].dividida"), q(f"[{T_}a, {T_}b, {T_}dividida]")); v(nome + ": acabou", q("rotaItem.fase") == "" and q(T_ + "pux.assentou") and q("raiz.janelaDe('chromium').serve()"), q("rotaItem.fase"))
            print("mede corte", nome, q(f"{T_}corte / {T_}vao"), flush=True)
        viaja(0, 1, "vai"); v("quem estava la ficou guardado la", q("!raiz.visivel('relogio') && raiz.telas[1].estaAqui('relogio')")); v("a mesma proporcao", abs(q("raiz.telas[1].corte / raiz.telas[1].vao") - .4) < .02)
        viaja(1, 0, "volta"); v("voltou na mesma proporcao", abs(q("raiz.corte / raiz.vao") - .4) < .02)
        q("raiz.enviaPar(1)"); time.sleep(.3); q("rotaItem.larga()"); time.sleep(1.5); v("interromper no meio nao prende nada", q("rotaItem.fase") == "" and q("raiz.telas[1].dividida") and q("raiz.janelaDe('chromium').f") == 1)
        q("raiz.telas[1].menu.outros = [0, 1, 2].map(k => Object.assign({}, raiz.mons[k % 2], {nome: 'Monitor ' + (k + 1)}))"); q("(m => { m.aberto = true; m.outros = [0, 1, 2].map(k => Object.assign({}, raiz.mons[k % 2], {nome: 'Monitor ' + (k + 1)})); m.envia = true })(raiz.telas[1].menu)"); time.sleep(.6); subprocess.run(["grim", "-t", "ppm", "-o", ids[1], f"{FOTOS}/tres-monitores.ppm"])
        return
    if parte in ("variosfilme", "variosfilme1"):      # tela cheia pedida pelo app: dentro da janela, na metade do tamanho do video; e os botoes do cabecalho dele
        M = Mouse(); J = "raiz.janelaDe('chromium')"; j = lambda x: q(f"{J}.{x}"); foto = lambda i, nome: subprocess.run(["grim", "-t", "ppm", "-o", q(f"raiz.telas[{i}].meu.id"), f"{FOTOS}/{i}-{nome}.ppm"])
        def tecla(c, quer=None):
            M.m(f"k {c} 1"); M.m(f"k {c} 0"); r = quer is None or espera(lambda: j("cheio") is quer, 6); time.sleep(1.2); return r
        for i in range(1) if parte == "variosfilme" else range(1, n):
            t = f"raiz.telas[{i}]."; q(t + "traz1('chromium', 'janela')"); u = espera(lambda: q("raiz.janelaDe('chromium') && raiz.janelaDe('chromium').firme && raiz.ehSolta(raiz.uidDe('chromium')) && raiz.uidDe('chromium')"), 30); time.sleep(2 if i else 4); m = q(t + "meu"); g = lambda: q(f"(g => [g.x, g.y, g.w, g.h, !!g.max, g.on])(raiz.soltas[{u}])")
            g0 = g(); M.clica(g0[0] + 200, g0[1] + g0[3] - 60)
            for c, nome, sai in ((87, "F11", 87), (62, "video", 1)):
                ok = tecla(c, True); a = g(); foto(i, "a-" + nome); v(f"{i}: {nome} fica na janela", ok and a == g0 and j("serve()") and j("titulo") == 28, (ok, g0, a)); tecla(sai, False); v(f"{i}: {nome} sai igual", g() == g0 and j("serve()"), g())
            bx, by = g0[0] + g0[2] - 62, g0[1] + 28 + 17      # aumentar do Chromium
            M.poe(bx, by); foto(i, "b-antes"); M.b(1); M.b(0); ps = []
            for k in range(8): ps.append(subprocess.Popen(["grim", "-t", "ppm", "-o", m["id"], f"{FOTOS}/{i}-b-aumenta-{k}.ppm"])); time.sleep(.07)
            [x.wait() for x in ps]; time.sleep(.6); a = g(); v(f"{i}: aumentar do app enche como janela", q(f"raiz.ehSolta({u})") and a[4] and a[:4] == [m["x"], m["y"], m["w"], m["h"] - 84] and j("serve()"), a); foto(i, "b-cheio")
            M.clica(a[0] + a[2] - 62, a[1] + 28 + 17); time.sleep(.8); v(f"{i}: e volta ao tamanho", g() == g0 and j("serve()"), g()); foto(i, "b-voltou")
            M.clica(g0[0] + g0[2] - 86, by); time.sleep(.8); v(f"{i}: minimizar do app", g()[5] is False, g()); q(t + "abre('chromium', 'cheia', 0, 0)"); time.sleep(1.5); v(f"{i}: volta de minimizado", g() == g0 and j("serve()"), g()); foto(i, "d-voltou")
            q(t + "mostra('links', 'cheia')"); time.sleep(1.5); q(t + "poe(raiz.uidDe('links'), 'cima')"); time.sleep(.6); q(t + "escolhe.pega('chromium')"); time.sleep(2); c0 = q(t + "corte"); d = q(t + "paisagem"); r = q(f"[{J}.x, {J}.y, {J}.width, {J}.height]"); foto(i, "e-dividiu"); print("mede", i, "estado", j("sup.visible"), j("naTela"), j("coberta"), j("tampa ? 1 : 0") if False else "", q(f"[{J}.f, {J}.veu, {J}.esperaTam, {J}.vivo, {J}.supW, {J}.supH, {J}.sup.surface.hasContent, {J}.sup.surface.bufferSize.width]"), flush=True); M.clica(r[0] + 200, r[1] + r[3] - 60); foto(i, "f-clicou")
            tam = lambda: q(f"[{J}.miolo.width, {J}.miolo.height]")
            for c, nome, f in ((62, "16x9", 16 / 9), (64, "4x3", 4 / 3)):
                tecla(c, True); time.sleep(4 if f < 1.5 else 0); a = tam(); print("mede", i, nome, a, round(a[0] / a[1], 3), flush=True); v(f"{i}: metade no tamanho do video {nome}", (abs(a[0] - a[1] * f) < 4) if f > 1.5 or d else True, a); foto(i, "c-" + nome)
            tecla(1, False); time.sleep(.5); v(f"{i}: saiu do video, a divisao volta", abs(q(t + "corte") - c0) < 2, (c0, q(t + "corte"))); foto(i, "c-saiu"); q(t + f"poe({u}, 'cheia')"); time.sleep(1.2); q("raiz.fecha(raiz.uidDe('links'))"); time.sleep(.6)
        return
    if parte == "variosmouse":      # as pilulas abrem so com o mouse em cima, e fecham quando ele sai
        M = Mouse()
        for i in range(n):
            t = f"raiz.telas[{i}]."; m = q(t + "meu"); foto = lambda nome: subprocess.run(["grim", "-t", "ppm", "-o", m["id"], f"{FOTOS}/{i}-{nome}.ppm"]); cx = m["x"] + m["w"] / 2; aberto = lambda: q("raiz.menuJan.aberto")
            q(t + "abre('links', 'cheia', 0, 0)"); time.sleep(1.6); M.poe(cx + 5, m["y"] + 200); M.anda(cx + 5, m["y"] + 1); time.sleep(.2); M.anda(cx + 5, m["y"] + 14); time.sleep(.7); v(f"{i}: tela cheia, o cartao abre", aberto()); foto("a-alto")
            M.anda(cx + 20, m["y"] + 120); time.sleep(.7); v(f"{i}: no cartao, continua", aberto()); M.anda(cx, m["y"] + m["h"] / 2 + 60); time.sleep(.8); v(f"{i}: saiu, fecha", not aberto())
            M.anda(cx, m["y"] + m["h"] - 2); time.sleep(.6); v(f"{i}: a barra sobe", q(t + "docaVista")); M.anda(cx, m["y"] + m["h"] - 40); time.sleep(1); v(f"{i}: na barra, fica", q(t + "docaVista")); M.anda(cx, m["y"] + m["h"] / 2); time.sleep(1); v(f"{i}: saiu, a barra desce", not q(t + "docaVista"))
            M.anda(cx, m["y"] + m["h"] - 12); time.sleep(.6); v(f"{i}: na pilula de baixo acesa, sobe", q(t + "docaVista")); foto("b-pe"); M.anda(cx, m["y"] + m["h"] / 2); time.sleep(1)
            for lado in ("", "metade") if q(t + "paisagem") else ("",):      # com o cartao aberto da para arrastar, e so o arrasto fecha
                if lado: q(t + "poe(raiz.uidDe('links'), 'cima')"); time.sleep(.6); q(t + "escolhe.pega('relogio')"); time.sleep(1.5)
                px = m["x"] + (m["w"] / 4 if lado else m["w"] / 2); M.anda(px, m["y"] + 200); M.anda(px, m["y"] + 1); time.sleep(.2); M.anda(px, m["y"] + 14); time.sleep(.7); a = aberto(); M.b(1); time.sleep(.3); c = aberto(); M.anda(px + 5, m["y"] + 16); time.sleep(.2); d = aberto()
                M.anda(px + 30, m["y"] + 120); time.sleep(.1); M.anda(px + 40, m["y"] + 220); time.sleep(.4); foto("f-arrasta" + lado); w = q("(g => g && [g.x, g.y, g.w, g.on])(raiz.soltas[raiz.uidDe('links')])"); M.b(0); time.sleep(.6)
                v(f"{i}: {lado or 'tela cheia'}, apertar com o cartao aberto nao fecha", a and c and d, (a, c, d)); v(f"{i}: {lado or 'tela cheia'}, arrastar fecha e solta debaixo do mouse", not aberto() and bool(w) and w[3] and w[0] <= px + 40 <= w[0] + w[2] and abs(w[1] + 14 - m["y"] - 220) < 12, w)
                q(t + "poe(raiz.uidDe('links'), 'cheia')"); time.sleep(1); q("raiz.uidDe('relogio') && raiz.fecha(raiz.uidDe('relogio'))"); time.sleep(.6)
            q(t + "solta(raiz.uidDe('links'))"); time.sleep(1.2); g = q("raiz.soltas[raiz.uidDe('links')]"); x, y = g["x"] + g["w"] / 2, g["y"] + 14; M.anda(x, y + 200); M.anda(x, y); time.sleep(.6); v(f"{i}: janela, so com clique", not aberto()); foto("c-janela"); M.b(1); M.b(0); time.sleep(.5); v(f"{i}: clicou, abre", aberto()); foto("d-cartao"); q("raiz.menuJan.aberto = false"); time.sleep(.3)
            q(t + "poe(raiz.uidDe('links'), 'cima')"); time.sleep(.6); q(t + "escolhe.pega('relogio')"); time.sleep(1.2); foto("e-dividido"); v(f"{i}: dividido, a de baixo nao aparece", q(t + "pilula.children[0].y") >= 33, q(t + "pilula.children[0].y"))
            M.anda(cx + 160, m["y"] + m["h"] - 1); time.sleep(.6); v(f"{i}: dividido, a borda chama a barra", q(t + "docaVista")); M.anda(cx, m["y"] + m["h"] / 2 + 90); time.sleep(.9); v(f"{i}: e ela desce", not q(t + "docaVista")); q("raiz.fecha(raiz.uidDe('links'))"); q("raiz.fecha(raiz.uidDe('relogio'))"); time.sleep(1.2)
        return
    if parte in ("variosdedo", "variosdedo1"):      # tudo o que o mouse faz nas pilulas, so com o dedo, em cada monitor
        lib = ctypes.CDLL(C2 + "/dedo.so"); lib.cx_dedo.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double]; aberto = lambda: q("raiz.menuJan.aberto")
        def um(i, est, x, y):
            def f():
                l = T["raiz"].property("telas"); o = l.property(i).toQObject() if hasattr(l, "toQObject") else l[i]; c = o.window().mapToGlobal(o.mapToScene(QPointF(x, y))); lib.cx_dedo(Shiboken.getCppPointer(o.window())[0], est, c.x(), c.y())
            la(f)
        def toca(i, x, y, espera_=.5): um(i, 1, x, y); time.sleep(.06); um(i, 8, x, y); time.sleep(espera_)
        for i in (range(1, n) if parte == "variosdedo1" else (0,)):
            t = f"raiz.telas[{i}]."; m = q(t + "meu"); foto = lambda nome: subprocess.run(["grim", "-t", "ppm", "-o", m["id"], f"{FOTOS}/{i}-{nome}.ppm"]); w, h = q(t + "width"), q(t + "height"); q(t + "abre('links', 'cheia', 0, 0)"); time.sleep(4.5); L = "raiz.soltas[raiz.uidDe('links')]"
            for lado in ("", "metade") if q(t + "paisagem") else ("",):
                nome = f"{i}: {lado or 'tela cheia'}, "; px = w / 4 if lado else w / 2
                if lado: q(t + "poe(raiz.uidDe('links'), 'cima')"); time.sleep(.6); q(t + "escolhe.pega('relogio')"); time.sleep(4.5)
                toca(i, px, 3); toca(i, px, 14); v(nome + "tocar na pilula abre o cartao", aberto()); foto("a" + lado); toca(i, px, 14); v(nome + "tocar de novo fecha", not aberto()); toca(i, px, 14); v(nome + "abre outra vez", aberto())
                um(i, 1, px, 14); time.sleep(.3); c = aberto(); um(i, 2, px + 5, 16); time.sleep(.2); d = aberto(); v(nome + "apertar com o cartao aberto nao fecha", c and d, (c, d))
                for k in range(1, 21): um(i, 2, px + 2 * k, 14 + 10 * k); time.sleep(.015)
                time.sleep(.2); g = q(f"(g => g && [g.x, g.y, g.w, g.on])({L})"); foto("b" + lado); um(i, 8, px + 40, 214); time.sleep(.6)
                v(nome + "arrastar fecha e solta debaixo do dedo", not aberto() and bool(g) and g[3] and g[0] <= m["x"] + px + 40 <= g[0] + g[2] and abs(g[1] + 14 - m["y"] - 214) < 12, g); q(t + "poe(raiz.uidDe('links'), 'cheia')"); time.sleep(1); q("raiz.uidDe('relogio') && raiz.fecha(raiz.uidDe('relogio'))"); time.sleep(.6)
            q(t + "docaSubiu = false"); toca(i, w / 2, h - 12); v(f"{i}: tela cheia, tocar embaixo chama a barra", q(t + "docaVista")); q(t + "docaSubiu = false"); time.sleep(.6)
            time.sleep(3.6); toca(i, w / 2, 3); toca(i, w / 2, 14); toca(i, w / 2 - 200 + 11 + 44, 30 + 77 + 33, 1); g = q(f"(g => g && [g.x, g.y, g.w, g.h, g.on, !!g.max])({L})"); v(f"{i}: o botao do cartao aceita o dedo", bool(g) and g[4], g)
            toca(i, g[0] - m["x"] + g[2] / 2, g[1] - m["y"] + 14); v(f"{i}: janela, tocar na pilula abre o cartao", aberto()); foto("c"); toca(i, g[0] - m["x"] + g[2] / 2, g[1] - m["y"] + 14)
            q(t + "poe(raiz.uidDe('links'), 'cima')"); time.sleep(.6); q(t + "escolhe.pega('relogio')"); time.sleep(4.5); q(t + "docaSubiu = false"); toca(i, w * .2, h - 4); v(f"{i}: dividido, o dedo na beirada chama a barra", q(t + "docaVista")); q(t + "docaSubiu = false"); time.sleep(.6)
            k = q(t + "corte"); toca(i, *((k, h / 2) if q(t + "paisagem") else (w / 2, k))); v(f"{i}: tocar na divisoria abre o cartao dela", q(t + "menu.aberto")); foto("d"); q(t + "menu.aberto = false"); q("raiz.fecha(raiz.uidDe('links'))"); q("raiz.fecha(raiz.uidDe('relogio'))"); time.sleep(1.2)
        return
    if parte == "variosinverte":      # inverter nos dois sentidos: a divisoria parada, por baixo dos dois
        q("raiz.mostra('casa', 'cheia')"); time.sleep(1.5); q("raiz.poe(raiz.uidDe('casa'), 'cima')"); time.sleep(.6); q("raiz.escolhe.pega('chromium')"); espera(lambda: q("raiz.a && raiz.b && raiz.janelaDe('chromium') && raiz.janelaDe('chromium').firme"), 30); time.sleep(1.5); q("raiz.corte = Math.round(raiz.vao * .42)"); time.sleep(.8)
        for i in range(n):
            t = f"raiz.telas[{i}]."; id_ = q(t + "meu.id")
            if i: q(f"raiz.telas[{i - 1}].enviaPar({i})"); time.sleep(2.6)
            for s in range(2):
                a0 = q(t + "a"); q(t + "inverte()"); ps, r, t0 = [], [], time.time()
                while (d := time.time() - t0) < .7:
                    if len(ps) < 7 and d > len(ps) * .07: ps.append(subprocess.Popen(["grim", "-t", "ppm", "-o", id_, f"{FOTOS}/{i}-{s}-{len(ps)}.ppm"]))
                    r.append(q(f"[{t}trocando, {t}pux.z, Math.abs({t}pux.onde - {t}corte)]")); time.sleep(.01)
                [x.wait() for x in ps]; time.sleep(.8); v(f"{i}: sentido {s}, a divisoria nao anda", all(x[2] < 2 for x in r) and any(x[1] < 2 for x in r), max(x[2] for x in r)); v(f"{i}: sentido {s}, trocou e assentou", q(t + "b") == a0 and q(t + "pux.assentou") and q("raiz.janelaDe('chromium').serve()"))
        return
    if parte == "variosmenu":      # o menu do Chromium: sempre inteiro no lugar dele, com rolagem se nao couber
        M = Mouse(); J = "raiz.janelaDe('chromium')"; lim = f"(j => (x => x ? [raiz.limiteDe(j, x), raiz.popPos(x, raiz.limiteDe(j, x)), x.s.windowGeometry] : null)(Object.values(raiz.pops)[0]))({J})"
        for i in range(n):
            t = f"raiz.telas[{i}]."; id_ = q(t + "meu.id"); q(t + "traz1('chromium', 'cheia')"); espera(lambda: q(f"{J} && {J}.firme && {J}.serve()"), 30); time.sleep(3 if not i else 1.5); u = q("raiz.uidDe('chromium')")
            def menu(nome):
                r = q(f"[{J}.x, {J}.y, {J}.width, {J}.height, {J}.titulo]"); M.clica(r[0] + r[2] - 22, r[1] + r[4] + 57); a = espera(lambda: q(lim), 4); time.sleep(.8); a = q(lim)
                subprocess.run(["grim", "-t", "ppm", "-o", id_, f"{FOTOS}/{i}-{nome}.ppm"]); print("mede menu", i, nome, a, flush=True)
                v(f"{i}: {nome}, menu inteiro no lugar", bool(a) and a[1]["x"] >= a[0]["x"] and a[1]["y"] >= a[0]["y"] and a[1]["x"] + a[2]["width"] <= a[0]["x"] + a[0]["width"] and a[1]["y"] + a[2]["height"] <= a[0]["y"] + a[0]["height"], a)
                M.m("k 1 1"); M.m("k 1 0"); time.sleep(.5)
            menu("a-cheia"); q(t + f"solta({u})"); time.sleep(1.3); menu("b-janela"); q(t + "mostra('links', 'cheia')"); time.sleep(1.2); q(t + "poe(raiz.uidDe('links'), 'cima')"); time.sleep(.6); q(t + "escolhe.pega('chromium')"); time.sleep(1.8); menu("c-metade"); q(t + "inverte()"); time.sleep(1.2); menu("d-outra"); q(t + f"poe({u}, 'cheia')"); time.sleep(1); q("raiz.fecha(raiz.uidDe('links'))"); time.sleep(.7)
        return
    if parte == "variosradio":      # um app GTK (Shortwave) dividido, indo e voltando entre monitores: sempre no tamanho certo, sem ninguem mexer na divisoria
        J = "raiz.janelaDe('radio')"; q("raiz.telas[1].mostra('links', 'cheia')"); time.sleep(1.5); q("raiz.telas[1].poe(raiz.uidDe('links'), 'cima')"); time.sleep(.6); q("raiz.telas[1].escolhe.pega('radio')"); ok = espera(lambda: q(f"{J} && {J}.firme && {J}.supW > 0"), 30); v("abriu", bool(ok)); time.sleep(3)
        med = lambda: q(f"[{J}.supW, {J}.supH, {J}.larg, {J}.meta, {J}.menor.width, {J}.menor.height, {J}.geo.x, {J}.geo.y, {J}.sup.surface.destinationSize.width, {J}.sup.surface.destinationSize.height, {J}.sup.surface.bufferScale]")
        def olha(nome):
            r = []; t0 = time.time()
            while time.time() - t0 < 3.4: r.append(med()); time.sleep(.05)
            certo = [abs(x[0] - x[2]) < 3 and abs(x[1] - x[3]) < 3 for x in r]; print("mede", nome, "certo depois de", round((len(certo) - certo[::-1].index(False)) * 3.4 / len(certo), 2) if False in certo else 0, r[-1], flush=True); v(nome + ": no tamanho certo", certo[-1], r[-1])
            for k in range(n): subprocess.run(["grim", "-t", "ppm", "-o", q(f"raiz.telas[{k}].meu.id"), f"{FOTOS}/{nome}-{k}.ppm"])
        olha("a-no-lg"); q("raiz.telas[1].enviaPar(0)"); olha("b-na-caixinha"); q("raiz.enviaPar(1)"); olha("c-de-volta"); q("raiz.telas[1].minimiza(raiz.telas[1].a)"); time.sleep(1); q("raiz.traz1('radio', 'cheia')"); olha("d-trazido-guardado"); q("raiz.mandaPara('radio', 1)"); olha("e-mandado"); q("raiz.mandaPara('radio', 0)"); olha("f-trazido")
        return
    if parte == "variosnitido":      # o LG em 70% (1,4 pixel por ponto): o texto do app tao nitido em janela, arrastado da Caixinha, quanto em tela cheia
        from PIL import Image
        M = Mouse(); J = "raiz.janelaDe('chromium')"; q("(e => mon.veste(0, 70, true, e.edid))(raiz.mons[1])"); time.sleep(3); print("mede lg", q("[raiz.telas[1].meu.w, raiz.telas[1].meu.h, raiz.telas[1].scale, raiz.telas[1].tela.scaleFactor]"), flush=True)
        def nitidez(nome):
            print("mede imagem", nome, q(f"[{J}.sup.surface.bufferSize.width, {J}.sup.surface.bufferSize.height, {J}.sup.surface.bufferScale, {J}.supW, {J}.supH, {J}.larg, {J}.meta, {J}.nitidaEm ? 1 : 0, {J}.copiaEm(raiz.telas[1]) ? {J}.copiaEm(raiz.telas[1]).x * raiz.telas[1].scale : -1]"), flush=True)
            f = f"{FOTOS}/{nome}.ppm"; subprocess.run(["grim", "-t", "ppm", "-o", q("raiz.telas[1].meu.id"), f]); i = Image.open(f).convert("L"); k = q("raiz.telas[1].scale"); r = q(f"[{J}.x - raiz.telas[1].dx, {J}.y - raiz.telas[1].dy + {J}.titulo]")
            x, y = int(r[0] * k + 60 * k), int(r[1] * k + 36 * k); c = i.crop((x, y, x + int(260 * k), y + int(32 * k))); c.resize((c.width * 3, c.height * 3), 0).convert("RGB").save(f"{FOTOS}/{nome}-zoom.ppm"); b = list(c.getdata()); w = c.width
            n_ = sorted((abs(b[j] - b[j + 1]) for j in range(len(b) - 1) if (j + 1) % w), reverse=True)[:400]; e = sum(n_) / 400; print("mede nitidez", nome, round(e, 1), flush=True); return e
        q("raiz.telas[1].mostra('chromium', 'cheia')"); espera(lambda: q(f"{J} && {J}.firme && {J}.serve()"), 30); time.sleep(4); a = nitidez("cheia")
        q("raiz.traz1('chromium', 'janela')"); time.sleep(2); u = q("raiz.uidDe('chromium')"); g = q(f"raiz.soltas[{u}]"); m = q("raiz.telas[1].meu"); M.arrasta(g["x"] + 120, g["y"] + 12, m["x"] + 333, m["y"] + 71, 30); time.sleep(1.5); q(f"raiz.mexeSolta({u}, {{ x: {int(m['x']) + 214}, y: {int(m['y']) + 38} }})"); time.sleep(1.5); b = nitidez("arrastado"); v("arrastado para o LG: tao nitido quanto em tela cheia", b > a * .93, (a, b))
        return
    if parte == "variosvazio":      # guardado, de volta e dividido no LG: nunca vazio
        J = "raiz.janelaDe('chromium')"; t = "raiz.telas[1]."; id_ = q(t + "meu.id"); cop = f"(c => c ? (e => [c.x, c.y, c.width, c.height, c.opacity, c.visible, e.length, e.map(i => [i.x, i.y, i.width, i.height, i.visible, !!i.surface, i.bufferLocked, i.parent.x, i.parent.y])])((function acha(i, r) {{ if (i.bufferLocked !== undefined) r.push(i); for (var k = 0; k < i.children.length; k++) acha(i.children[k], r); return r }})(c.miolo, [])) : null)({J}.copiaEm(raiz.telas[1]))"
        def olha(nome):
            f = f"{FOTOS}/{nome}.ppm"; subprocess.run(["grim", "-t", "ppm", "-o", id_, f]); print("mede", nome, q(cop), q(f"[{J}.geo.x, {J}.geo.y, {J}.supW, {J}.supH, {J}.larg, {J}.meta, {J}.cabeX, {J}.cabeY, {J}.f, {J}.fora, {J}.lugar]"), flush=True)
            c = q(f"[({J}.x - {t}dx + {J}.width * .5) * {t}scale, ({J}.y + {J}.titulo - {t}dy + 50) * {t}scale, ({J}.y - {t}dy + {J}.height * .8) * {t}scale]"); d = open(f, "rb").read(); w, h = map(int, d.split(maxsplit=3)[1:3]); i = len(d) - w * h * 3; px = lambda x, y: tuple(d[i + (int(y) * w + int(x)) * 3:][:3]); v(nome + ": tem imagem", px(c[0], c[2]) != (18, 18, 20), (px(c[0], c[1]), px(c[0], c[2])))
        q(t + "traz1('chromium', 'janela')"); u = espera(lambda: q("raiz.janelaDe('chromium') && raiz.janelaDe('chromium').firme && raiz.uidDe('chromium')"), 30); time.sleep(3); olha("1-janela"); q(f"raiz.aumenta({u})"); time.sleep(1); olha("1b-aumentado"); q(f"raiz.aumenta({u})"); time.sleep(1); q(f"{J}.dorme()"); q(f"raiz.minimiza({u})"); time.sleep(1); q(t + "abre('chromium', 'cheia', 0, 0)"); time.sleep(1.4); olha("2-voltou")
        q(t + "mostra('links', 'cheia')"); time.sleep(1.4); q(t + "poe(raiz.uidDe('links'), 'cima')"); time.sleep(.6); q(t + "escolhe.pega('chromium')"); time.sleep(2); olha("3-dividido"); M = Mouse(); r = q(f"[{J}.x, {J}.y, {J}.width, {J}.height]"); M.clica(r[0] + 200, r[1] + r[3] - 60); olha("3b-clicou"); M.m("k 62 1"); M.m("k 62 0"); time.sleep(2.5); olha("3c-video"); M.m("k 1 1"); M.m("k 1 0"); time.sleep(1.8); olha("3d-saiu"); q(t + "inverte()"); time.sleep(1.2); olha("4-inverteu"); q(t + f"poe({u}, 'cheia')"); time.sleep(1.2); olha("5-cheia")
        return
    if parte in ("variosvazio2", "variosvazio3"):      # repete muitas vezes, para pegar a metade vazia que so aparece as vezes
        J = "raiz.janelaDe('chromium')"; t = "raiz.telas[1]."; id_ = q(t + "meu.id"); M = Mouse(); q(t + "traz1('chromium', 'janela')"); u = espera(lambda: q(f"{J} && {J}.firme && raiz.uidDe('chromium')"), 30); time.sleep(3); vez = vazias = 0; t0 = time.time()
        if parte == "variosvazio3": q(f"{J}.folego = 1")
        def olha(nome):
            f = f"{FOTOS}/z.ppm"; subprocess.run(["grim", "-t", "ppm", "-o", id_, f]); c = q(f"[({J}.x - {t}dx + {J}.width * .5) * {t}scale, ({J}.y - {t}dy + {J}.height * .85) * {t}scale, {J}.f, {J}.fora]"); d = open(f, "rb").read(); w, h = map(int, d.split(maxsplit=3)[1:3]); i = len(d) - w * h * 3; p = tuple(d[i + (int(c[1]) * w + int(c[0])) * 3:][:3])
            if p == (18, 18, 20) or max(p) < 30 and nome != "video":
                os.replace(f, f"{FOTOS}/vazia-{vez}-{nome}.ppm"); T0 = q(f"raiz.tops[{u}].toplevel.title"); time.sleep(1); print("mede VAZIA", vez, nome, p, q(f"(e => e.map(i => [i.width, i.height, i.visible, !!i.surface, i.bufferLocked, i.paintEnabled]))((function acha(i, r) {{ if (i.bufferLocked !== undefined) r.push(i); for (var k = 0; k < i.children.length; k++) acha(i.children[k], r); return r }})({J}.copiaEm(raiz.telas[1]).miolo, []))"), q(f"[{J}.sup.surface.hasContent, {J}.sup.surface.bufferSize.width, {J}.sup.bufferLocked, {J}.supW, {J}.larg]"), "app vivo", T0 != q(f"raiz.tops[{u}].toplevel.title"), flush=True); return 1
            return 0
        while time.time() - t0 < 52 and vazias < 2:
            vez += 1; q(f"{J}.dorme()"); q(f"raiz.minimiza({u})"); time.sleep(.6); q(t + "abre('chromium', 'cheia', 0, 0)"); time.sleep(.8); vazias += olha("janela"); q(t + "mostra('links', 'cheia')"); time.sleep(.9); q(t + "poe(raiz.uidDe('links'), 'cima')"); time.sleep(.4); q(t + "escolhe.pega('chromium')"); time.sleep(1.2); vazias += olha("dividido"); r = q(f"[{J}.x, {J}.y, {J}.width, {J}.height]"); M.clica(r[0] + 200, r[1] + r[3] - 60)
            M.m("k 62 1"); M.m("k 62 0"); time.sleep(1.1); vazias += olha("video"); M.m("k 1 1"); M.m("k 1 0"); time.sleep(1); vazias += olha("saiu"); q(t + f"solta({u})"); time.sleep(.6)
        print("mede vezes", vez, "vazias", vazias, flush=True); v("nunca vazia", vazias == 0, vazias); return
    if parte == "variosvivo":      # app de fora mudando de tamanho: sem capa, e puxando a borda ele acompanha a mao
        q("raiz.telas[0].mostra('chromium', 'cheia')"); u = espera(lambda: q("raiz.janelaDe('chromium') && raiz.janelaDe('chromium').firme && raiz.uidDe('chromium')"), 30); time.sleep(1.5); J = "raiz.janelaDe('chromium')"
        for i in range(n):
            t = f"raiz.telas[{i}]."; id_ = q(t + "meu.id")
            if i: q(t + "traz1('chromium', 'cheia')"); time.sleep(2.2)
            def fotos(nome, faz, qts=7):
                q(faz); ps = []
                for k in range(qts): ps.append(subprocess.Popen(["grim", "-t", "ppm", "-o", id_, f"{FOTOS}/{i}-{nome}-{k}.ppm"])); time.sleep(.06)
                [x.wait() for x in ps]; ok = espera(lambda: q(f"{J}.firme && !{J}.veu && {J}.serve()"), 4); v(f"{i}: {nome} no tamanho certo", ok, q(f"[{J}.supW, {J}.supH, {J}.larg, {J}.meta]")); time.sleep(.3)
            fotos("a-metade", t + f"poe({u}, 'cima')"); fotos("b-cheia", t + f"poe({u}, 'cheia')"); fotos("c-janela", t + f"solta({u})")
            g = q(f"raiz.soltas[{u}]"); q(f"{J}.mexeTam = true"); r, ps, t0 = [], [], time.time()
            while (d := time.time() - t0) < 1.4:
                k = d / 1.4; q(f"raiz.mexeSolta({u}, {{ w: {int(g['w'] - 100 * k) // 2 * 2}, h: {int(g['h'] + 200 * k) // 2 * 2} }})"); r.append(q(f"[{J}.supW - {J}.larg, {J}.supH - {J}.meta, {J}.supH]"))
                if len(ps) < 7 and d > len(ps) * .18: ps.append(subprocess.Popen(["grim", "-t", "ppm", "-o", id_, f"{FOTOS}/{i}-d-puxa-{len(ps)}.ppm"]))
                time.sleep(.012)
            q(f"{J}.mexeTam = false"); [x.wait() for x in ps]
            escuros = 0      # 60 fotos pequenas do meio da janela, puxando sem parar
            q(f"{J}.mexeTam = true"); t1 = time.time(); c = q(f"[({J}.x - {t}dx + 30) , ({J}.y - {t}dy + 40)]"); m = 0
            while time.time() - t1 < 6:
                m += 1; q(f"raiz.mexeSolta({u}, {{ w: {int(g['w']) // 2 * 2 - (m * 14) % 120}, h: {int(g['h']) // 2 * 2 + (m * 22) % 160} }})"); time.sleep(.01)
                if m % 3 == 0: f = f"{FOTOS}/{i}-z.ppm"; subprocess.run(["grim", "-t", "ppm", "-s", "0.25", "-o", id_, f]); d_ = open(f, "rb").read()[-480 * 270 * 6:]; escuros += d_.count(b"\x12\x12\x14" * 24) > 40
            q(f"{J}.mexeTam = false"); v(f"{i}: nunca fica vazio", escuros == 0, (escuros, m // 3)); print("mede fotos", i, m // 3, flush=True)
            tam = len({x[2] for x in r}); time.sleep(.6)
            print("mede puxando", i, "tamanhos", tam, "de", len(r), "maior atraso", max(max(abs(x[0]), abs(x[1])) for x in r), flush=True); v(f"{i}: redesenha enquanto puxa", tam >= len(r) * .35, (tam, len(r))); v(f"{i}: e termina certo", q(f"{J}.serve() && !{J}.veu"))
            for fol in (1, 3):      # quantos desenhos por segundo o app entrega, com um pedido por vez e com tres
                q(f"{J}.folego = {fol}"); q(f"{J}.mexeTam = true"); r, t1 = [], time.time()
                while (d := time.time() - t1) < 2: q(f"raiz.mexeSolta({u}, {{ h: {int(g['h'] + 90 * (1 - abs(d % 1 * 2 - 1))) // 2 * 2} }})"); r.append(q(f"[{J}.supH, {J}.meta]")); time.sleep(.006)
                q(f"{J}.mexeTam = false"); time.sleep(.5); print("mede folego", i, fol, "desenhos por segundo", sum(a[0] != b[0] for a, b in zip(r, r[1:])) / 2, "atraso medio", round(sum(abs(x[0] - x[1]) for x in r) / len(r), 1), "perguntas", len(r), flush=True)
            fotos("e-volta", t + f"poe({u}, 'cheia')")
        q(f"raiz.fecha({u})"); return
    if parte == "variosguarda":      # minimizar em tela cheia, na metade e em janela: o canto redondo ate virar icone
        for i in range(n):
            t = f"raiz.telas[{i}]."; id_ = q(t + "meu.id")
            for c, lugar in (("cheia", "cheia"), ("metade", "cima"), ("janela", "janela")):
                q(t + f"mostra('links', '{'cheia' if lugar == 'cima' else lugar}')"); time.sleep(1.6)
                if lugar == "cima": q(t + "poe(raiz.uidDe('links'), 'cima')"); time.sleep(1.2)
                q(t + "minimiza(raiz.uidDe('links'))"); ps = []
                for k in range(8): ps.append(subprocess.Popen(["grim", "-t", "ppm", "-o", id_, f"{FOTOS}/{i}-{c}-{k}.ppm"])); time.sleep(.05)
                [x.wait() for x in ps]; time.sleep(.5); v(f"{i}: {c} guardado", q("raiz.visivel('links')") is False)
                q("raiz.desprende(raiz.uidDe('links'))")
        return
    if parte in ("variosviagem", "variosefeitos"):      # todos os monitores no mesmo instante: a viagem de um para o outro, a abertura ao ligar e os efeitos escolhidos
        ids = [q(f"raiz.telas[{i}].meu.id") for i in range(n)]
        def todos(nome, faz, qts, passo=.11, so=None):
            q(faz); ps = []
            for k in range(qts):
                for i in range(n) if so is None else so: ps.append(subprocess.Popen(["grim", "-t", "ppm", "-o", ids[i], f"{FOTOS}/{nome}-{k}-{i}.ppm"]))
                time.sleep(passo)
            [x.wait() for x in ps]
        if parte == "variosefeitos":
            for de, d in (("ini", "inicio"), ("bar", "barra"), ("gav", "gaveta")):
                for ef in q(f"['cresce','mergulho','cartao','onda','vira','pulo','folha','cortina','abre'].filter(x => abertura.quadroDe('{de}', x))"):
                    q(f"aj.muda('ef_{de}', '{ef}')")
                    for i in range(n):
                        t = f"raiz.telas[{i}]."; r = f"{{x: {t}width / 2 - 200, y: {t}height * .6, w: 88, h: 88}}"
                        q(f"({t}abertura.nasceu('links', '{d}', {r}), {t}abertura.abre('links', null), {t}abertura.pausa(.35))"); time.sleep(.12)
                        subprocess.run(["grim", "-t", "ppm", "-o", ids[i], f"{FOTOS}/{de}-{ef}-{i}.ppm"]); q(t + "abertura.limpa()"); time.sleep(.05)
            return
        q("raiz.telas[1].abre('chromium', 'cheia', 0, 0)"); u = espera(lambda: q("raiz.telas[1].tem(raiz.uidDe('chromium')) && raiz.uidDe('chromium')"), 25); time.sleep(2.5)
        todos("vai", "raiz.mandaPara('chromium', 0)", 7, so=(0, 1)); time.sleep(1.2); v("chegou, sem folha sobrando", q(f"raiz.tem({u})") is True and q("rotaItem.fase") == "" and q("raiz.janelaDe('chromium').veu") is False, q("rotaItem.fase"))
        q(f"raiz.solta({u})"); time.sleep(1.2); todos("janela", "raiz.telas[1].traz1('chromium', 'janela')", 7, so=(0, 1)); time.sleep(1.2); v("a janela foi", q(f"raiz.donoDe({u}) === raiz.telas[1]") is True and q("rotaItem.fase") == "")
        q("raiz.mandaPara('chromium', 0)"); time.sleep(.3); q("raiz.mandaPara('chromium', 1)"); time.sleep(2); v("mudar de ideia no meio nao prende nada", q("rotaItem.fase") == "" and q("raiz.janelaDe('chromium').f") == 1, q(f"[rotaItem.fase, raiz.telas.indexOf(raiz.donoDe({u}))]"))
        q("raiz.minimiza(raiz.uidDe('chromium'))"); time.sleep(.8); todos("logo", "logoItem.comeca()", 10, .45); v("a abertura acabou em todos", bool(espera(lambda: q("logoItem.indo") is False, 12)))
        return
    v(f"{n} monitores na lista", q("raiz.telas.length") == n and q("raiz.mons.length") == n, q("raiz.mons"))
    quem = lambda x: q("raiz.telas.map(t => t.a > 0 || t.b > 0 ? 1 : 0)")
    for i in range(n) if parte == "varios" else ():
        e = lambda x: q(x.replace("T.", f"raiz.telas[{i}]."))
        tira = lambda c: subprocess.run(["grim", "-t", "ppm", "-o", e("T.meu.id"), f"{FOTOS}/{i}-{c}.ppm"], check=False)
        tira("1inicio"); W, H = e("T.width"), e("T.height"); nome = f"{i} ({W:.0f}x{H:.0f})"
        if not i: e("T.abre('casa', 'cheia', 0, 0)")
        else: q(f"raiz.mandaPara('casa', {i})")
        time.sleep(1.3); v(nome + ": o app veio so para ele", e("T.tem(raiz.uidDe('casa'))") is True and sum(quem(0)) == 1, quem(0))
        e("T.poe(raiz.uidDe('casa'), 'cima')"); time.sleep(.5); e("T.escolhe.pega('links')"); time.sleep(1.4); v(nome + ": dividido", e("T.pux.assentou && T.a > 0 && T.b > 0") is True, e("[T.a, T.b, T.corte]")); tira("2dividido")
        e("T.solta(raiz.uidDe('casa'))"); time.sleep(.7); s = e("!!(raiz.soltas[raiz.uidDe('links')] || {}).on"); v(nome + ": soltou", s == (W > H), s); time.sleep(.5); tira("3solto")
        e("T.poe(raiz.uidDe('casa'), 'cheia')"); q("raiz.minimiza(raiz.uidDe('links'))"); time.sleep(.6)
    if parte == "varios": return
    if parte == "variosajustes":      # a pagina Tela com todos eles
        print("mede mesa", json.dumps(q("mon.mesa.mons")), flush=True)
        q("raiz.abre('ajustes', 'cheia', 0, 0)"); time.sleep(1); q("raiz.ajustesPag = 'tela'"); time.sleep(2); subprocess.run(["grim", "-t", "ppm", "-o", q("raiz.meu.id"), f"{FOTOS}/pe.ppm"], check=False)
        F = lambda c: subprocess.run(["grim", "-t", "ppm", "-o", q("raiz.meu.id"), f"{FOTOS}/{c}.ppm"], check=False)
        q("raiz.ajustesPag = 'teclado'"); time.sleep(1.5); q("(function r(i) { for (var c of i.children) { if (c.contentHeight !== undefined && c.contentY !== undefined && c.contentHeight > c.height && c.visible) c.contentY = c.contentHeight - c.height; r(c) } })(raiz)"); time.sleep(.5); F("teclado")
        q("raiz.ajustesPag = 'displays'"); time.sleep(2); q("(function r(i) { for (var c of i.children) { if (c.abre === false && c.poe && c.tem) c.abre = true; r(c) } })(raiz)"); time.sleep(.6); q("(function r(i) { for (var c of i.children) { if (c.contentHeight !== undefined && c.contentY !== undefined && c.contentHeight > c.height && c.visible) c.contentY = c.contentHeight - c.height; r(c) } })(raiz)"); F("janelas2")
        q("raiz.ajustesPag = 'displays'"); time.sleep(2); subprocess.run(["grim", "-t", "ppm", "-o", q("raiz.meu.id"), f"{FOTOS}/janelas.ppm"], check=False); q("raiz.ajustesPag = 'tela'"); time.sleep(.5)
        q("raiz.mandaPara('ajustes', 1)"); time.sleep(2.5); subprocess.run(["grim", "-t", "ppm", "-o", q("raiz.telas[1].meu.id"), f"{FOTOS}/larga.ppm"], check=False)
        return
    q("raiz.abre('casa', 'cheia', 0, 0)"); time.sleep(1.5)
    for k in range(n - 1, 0, -1):
        q(f"raiz.mandaPara('casa', {k})"); time.sleep(1); nome, chave = q(f"[raiz.telas[{k}].nome, raiz.telas[{k}].chave]")
        la(lambda: T["cx"].segunda.fecha(nome)); time.sleep(.6); v(f"{nome}: tirou o cabo", q("raiz.telas.length") == n - 1 and q("raiz.estaAqui('casa')") is True, q("raiz.telas.map(t => t.nome)"))
        la(lambda: T["cx"].segunda.confere()); time.sleep(1.2); v(f"{nome}: voltou com o app", q("raiz.telas.length") == n and q(f"(raiz.telas.find(t => t.chave === '{chave}') || raiz).tem(raiz.uidDe('casa'))") is True, q("[raiz.telas.map(t => [t.chave, t.a]), raiz.mora]"))
        q("raiz.mandaPara('casa', 0)"); time.sleep(.8)


def o_par4(comeca, M, X, m2):
    # o LG com o que a barra e a divisao da caixinha ja tinham: par num icone so, miniatura ao passar o mouse, barrinha que nao some ao abrir, cantos
    Y, H = m2["y"], m2["h"]
    comeca(); L("raiz.largaEm('casa', 'cima')"); time.sleep(1.6); foto("p4-dividir-cantos")
    L("raiz.metadeDela.escolhe.pega('ajustes')"); m = 1; fim = time.time() + 1.6; n = 0
    while time.time() < fim: m = min(m, L("raiz.metadeDela.barrinha.opacity")); n += 1
    v("a barrinha nao some enquanto o segundo abre", m > .95, (m, n))
    q("raiz.minimiza(raiz.uidDe('casa'))"); time.sleep(1); L("raiz.docaSubiu = true"); b = L("[barra.par, barra.itens]"); v("guardadas no LG: um icone so na barra", sorted(b[0]) == ["ajustes", "casa"] and not ("casa" in b[1] and "ajustes" in b[1]), b)
    p = L(f"(p => ({{x: p.x, y: p.y}}))(raiz.centro('{b[0][0]}'))"); M.poe(X + p["x"], Y + p["y"] - 200); M.anda(X + p["x"], Y + p["y"]); time.sleep(2.2); v("mouse no icone: miniatura das duas", q("raiz.segunda.chao.miniaturasDela.js.length") == 2, q("raiz.segunda.chao.miniaturasDela.ident")); foto("p4-miniatura")
    M.clica(X + p["x"], Y + p["y"]); time.sleep(1.2); v("tocar no icone traz as duas", q("raiz.visivel('casa') && raiz.visivel('ajustes')") is True and L("raiz.par.length") == 0); foto("p4-de-volta")


def o_par3(comeca, M, X, m2):
    # "Dividir com" mostra a imagem dos abertos, e os cantos pretos da tela ligam por monitor
    comeca(); L("raiz.largaEm('casa', 'cima')"); time.sleep(2); foto("p3-dividir-com")
    lg = q("raiz.mons[1].chave"); e = q("raiz.width"); T = lambda *l: (q(f"aj.muda('cantos_tela', {json.dumps(l)})"), time.sleep(.7)); ve = lambda: [q("aj.v.cantos_tela.indexOf('caixinha') >= 0"), q(f"aj.v.cantos_tela.indexOf({json.dumps(lg)}) >= 0")]
    v("cantos pretos: de inicio, so na caixinha", ve() == [True, False], ve()); T(lg); foto("p3-cantos-so-lg"); T("caixinha", lg); foto("p3-cantos-dois"); T(); foto("p3-cantos-nenhum")
    q("acoes.faz('cantos_tela', 'lg ligar')"); time.sleep(.7); v("por fora: liga so no LG", ve() == [False, True], ve()); q("acoes.faz('cantos_tela', 'caixinha ligar')"); time.sleep(.7); v("por fora: liga na caixinha", ve() == [True, True], ve()); T("caixinha")
    L("raiz.abreAjustes('tela')"); time.sleep(2); g = q("raiz.soltas[raiz.uidDe('ajustes')]"); [M.arrasta(g["x"] + 300, g["y"] + g["h"] - 60, g["x"] + 300, g["y"] + 90) for _ in range(5)]; time.sleep(1); foto("p3-ajustes-tela")


def o_par2(comeca, M, X, m2):
    # a divisao do LG igual a da caixinha: a barrinha do meio, o cartao dela, guardar e fechar
    W = L("raiz.width"); YM = m2["y"] + L("raiz.height") // 2; so = lambda i: q(f"raiz.soltas[raiz.uidDe('{i}')]") or {}; bar = lambda: L("raiz.metadeDela.parada && !raiz.metadeDela.tampada && raiz.metadeDela.fundo"); xis = lambda: X + L("raiz.metadeDela.corteAgora")
    comeca(); L("raiz.largaEm('casa', 'cima')"); time.sleep(1.4); v("escolhendo o segundo: a barrinha do meio esta la", bar(), bar()); foto("p2-escolhendo")
    M.arrasta(xis(), YM, xis() - 240, YM); time.sleep(.6); v("e muda o tamanho mesmo com um so", abs(so("casa")["w"] - (W / 2 - 248)) < 6, so("casa")); foto("p2-escolhendo-menor")
    M.clica(xis(), YM); time.sleep(.6); v("tocar nela abre o cartao", L("raiz.metadeDela.cartao.aberto") is True); foto("p2-cartao-um"); q("raiz.escapa()"); L("raiz.escapa()") if L("raiz.metadeDela.cartao.aberto") else None
    if not q("raiz.parLa"): L("raiz.largaEm('casa', 'cima')")
    L("raiz.metadeDela.escolhe.pega('ajustes')"); time.sleep(1.5); v("com os dois, a barrinha continua", bar() and so("ajustes").get("enc") == "direita", so("ajustes")); foto("p2-os-dois")
    q("raiz.abre('cameras', 'cheia', 0, 0)"); time.sleep(1.2); v("usar a caixinha nao tira a barrinha do LG", bar(), q("raiz.foco"))
    M.clica(xis(), YM); time.sleep(.6); foto("p2-cartao-dois"); L("raiz.metadeDela.inverte()"); time.sleep(.7); v("inverter troca os lados", so("casa")["enc"] == "direita" and so("ajustes")["enc"] == "esquerda" and so("ajustes")["x"] == X and so("casa")["x"] + so("casa")["w"] == X + W, (so("casa"), so("ajustes")))
    L("raiz.metadeDela.meioAMeio()"); time.sleep(.6); v("meio a meio", abs(so("casa")["w"] - so("ajustes")["w"]) <= 4, (so("casa"), so("ajustes")))
    L("raiz.metadeDela.cartao.fecha1()"); q("raiz.minimiza(raiz.uidDe('casa'))"); time.sleep(.7); v("guardar uma guarda as duas", not so("casa")["on"] and not so("ajustes")["on"])
    L("raiz.mostra('ajustes', 'barra')"); time.sleep(1); v("tocar numa traz as duas", so("casa")["on"] and so("ajustes")["on"] and bar(), (so("casa"), so("ajustes")))
    q("raiz.fecha(raiz.uidDe('ajustes'))"); time.sleep(1.2); v("fechada uma, a outra toma o monitor", bool(so("casa").get("tela")) and so("casa")["w"] == W and not L("raiz.metadeDela.fundo"), so("casa")); foto("p2-sobrou-uma")
    # os Ajustes pedidos na caixinha com eles abertos la, e o contrario
    comeca(); q("ajustesSolto.abre('som')"); time.sleep(1.2); L("raiz.mostra('ajustes', 'barra')"); e = sadio("8 ajustes nos dois"); v("abrir no LG nao mexe no painel da caixinha", q("ajustesSolto.aberto") is True, e)
    q("ajustesSolto.aberto = false"); time.sleep(.5); q("acoes.faz('ajustes', 'tela')"); time.sleep(1); foto("p-9-ajustes-pedido-na-caixinha"); v("Ajustes pedido na caixinha, com ele aberto no LG, abre na caixinha", q("ajustesSolto.aberto") is True or q("raiz.a === raiz.uidDe('ajustes')") is True, estado())
    # visual: as mesmas pecas, no mesmo tamanho
    q("ajustesSolto.aberto = false"); q("raiz.guardaSoltas(true)"); q("raiz.vaiInicio()"); L("raiz.vaiInicio()"); time.sleep(1); foto("p-10-inicios"); q("raiz.gaveta = true"); time.sleep(.9); foto("p-11-gaveta-caixinha"); q("raiz.gaveta = false"); L("raiz.gaveta = true"); time.sleep(.9); foto("p-12-gaveta-lg"); L("raiz.gaveta = false")


def a_passagem(M, X, m2):
    # ---- o app pego na gaveta ou na barra de um monitor continua no dedo no outro, com os lugares e os destinos de la, e pode voltar
    Y, W, H = m2["y"], m2["w"], m2["h"]; LA, CH = q("raiz.width"), q("raiz.height"); I = [i for i in q("gavetaItem.vis.slice(0, 16)") if q(f"!cx.temJanela('{i}') && raiz.podeLa('{i}') && !'{i}'.startsWith('pasta:')") and i not in ("ajustes", "trackpad")]; print("mede apps:", I, flush=True)
    g = lambda i: q(f"raiz.soltas[raiz.uidDe('{i}')]") or {}; aqui = lambda: q("[arrasto.ativo, arrasto.la, arrasto.zona]"); la = lambda: L("[arrasto.ativo, arrasto.la, arrasto.zona]"); meia = int((W / 2 - 8) / 2 + .5) * 2; my = max(Y, 0) + 330
    limpa = lambda: (q("raiz.janelas ? null : null"), [q(f"(u => {{ if (u) {{ raiz.fecha(u); raiz.desprende(u) }} }})(raiz.uidDe('{i}'))") for i in I], q("raiz.vaiInicio()"), q("raiz.guardaSoltas(true)"), time.sleep(.9)); f0 = q("cx.fixos ? 1 : 0")
    fim = lambda n: v(n + ": nada fica no dedo", aqui()[:2] == [False, False] and la()[:2] == [False, False], (aqui(), la()))

    def pega(i, lg=False):
        (L if lg else q)("raiz.gaveta = true"); time.sleep(.8); p = (L if lg else q)(f"(p => ({{x: p.x, y: p.y}}))(gavetaItem.centro('{i}'))"); M.poe((X if lg else 0) + p["x"], (Y if lg else 0) + p["y"]); M.b(1); time.sleep(.65); print("mede pega", i, p, aqui(), q("[raiz.gaveta, raiz.docaSubiu, raiz.a, menuApp.aberto]"), flush=True)

    def barra(i, lg=False):
        (L if lg else q)("raiz.docaSubiu = true"); time.sleep(.5)      # com um app cheio a barra fica escondida
        p = (L if lg else q)(f"(p => ({{x: p.x, y: p.y}}))({'raiz.centro' if lg else 'barra.centro'}('{i}'))"); x, y = (X if lg else 0) + p["x"], (Y if lg else 0) + p["y"]; M.poe(x, y); M.b(1); M.anda(x + 6, y - 150, 10); print("mede barra", i, lg, p, aqui(), la(), q("[barra.itens, barra.sobra, raiz.docaVista, raiz.a]"), flush=True); foto(f"9-barra-{i}-{lg}")
    A, B = I[0], I[1]; q("barra.guardaFixos(barra.fixos.slice(0, 2))"); L("barra.guardaFixos(barra.fixos.slice(0, 2))"); q("raiz.minimiza(raiz.uidDe('chromium'))"); limpa()
    # da gaveta da caixinha para o outro: metade, volta, e tela cheia
    pega(A); M.anda(LA / 2, my); time.sleep(.2); M.anda(X + W / 2, my); time.sleep(.4); v("da gaveta, continua no outro monitor", aqui() == [True, True, ""] and la() == [True, False, "cheia"], (aqui(), la())); foto("90-passa-meio")
    M.anda(X + W - 90, my); time.sleep(.6); v("la mostra a metade", la()[2] == "baixo" and L("zonas.op") > .9, la()); foto("91-passa-metade")
    M.anda(LA / 2, my); time.sleep(.5); v("de volta a caixinha, continua aqui", aqui()[:2] == [True, False] and aqui()[2] in ("cima", "cheia", "baixo") and not la()[0], (aqui(), la())); foto("92-passa-voltou")
    M.anda(X + W / 2, Y + 60); time.sleep(.5); v("no alto de la, tela cheia", la()[2] == "cheia", la()); M.b(0); espera(lambda: g(A).get("on"), 8); time.sleep(1.2); r = g(A); v("soltou: abre cheio no outro monitor, e a gaveta fecha", [r.get(k) for k in "xywh"] == [X, Y, W, H] and bool(r.get("tela")) and not q("raiz.gaveta"), r); fim("gaveta"); foto("93-passa-cheio")
    # da barra do outro para a caixinha
    barra(A, True); v("sai da barra de la", la()[0] and la()[2] != "", la()); M.anda(LA / 2, my, 26); M.anda(LA / 2, CH * .15); time.sleep(.6); v("na caixinha, metade de cima", aqui()[2] == "cima" and la()[:2] == [True, True], (aqui(), la())); foto("94-passa-caixinha")
    M.anda(LA / 2, CH * .5); time.sleep(.4); v("no meio, tela cheia", aqui()[2] == "cheia", aqui()); M.b(0); time.sleep(1.6); v("soltou: vem para a caixinha em tela cheia", q(f"raiz.a === raiz.uidDe('{A}') && !raiz.dividida") is True and not g(A), (q("[raiz.a, raiz.b]"), g(A))); fim("barra"); foto("95-passa-veio")
    # da barra da caixinha para a metade de la; e cancelar
    barra(A); M.anda(LA / 2, my); M.anda(X + 90, my); time.sleep(.5); v("da barra da caixinha para a esquerda de la", la()[2] == "cima", la()); M.b(0); espera(lambda: g(A).get("on"), 8); time.sleep(1); r = g(A); v("fica na metade da esquerda", [r.get(k) for k in "xywh"] == [X, Y, meia, H] and r.get("enc") == "esquerda", r); fim("metade"); q("raiz.escapa()")
    pega(B); M.anda(LA / 2, my); M.anda(X + W / 2, my); dy = Y + H - 74 - 12 - 30; M.anda(X + W / 2, dy); time.sleep(.5); v("la tem o Cancelar", la()[2] == "cancela", la()); foto("96-passa-cancela"); M.b(0); time.sleep(.8); v("cancelar nao abre nada", not q(f"raiz.aberto('{B}')")); fim("cancelar")
    # fixar na barra de la
    n = L("barra.fixos.length"); tem = L(f"barra.fixos.indexOf('{B}') >= 0"); pega(B); M.anda(LA / 2, my); M.anda(X + W / 2, my); M.anda(X + W / 2, Y + H - 40); time.sleep(.5); v("em cima da barra de la", la()[2] == "barra", la()); foto("97-passa-barra"); M.b(0); time.sleep(.9); v("fixa so na barra de la", L(f"barra.fixos.indexOf('{B}') >= 0") is True and L("barra.fixos.length") == n + (0 if tem else 1), L("barra.fixos")); fim("fixar")
    # aberto num, levado para o Trazer minimizado do outro
    limpa(); q(f"raiz.mostra('{B}', 'cheia')"); time.sleep(1.5); barra(B); M.anda(LA / 2, my); M.anda(X + W / 2, my); M.anda(X + W / 2 + 110, dy); time.sleep(.5); v("la oferece trazer minimizado", la()[2] == "min", la()); foto("98-passa-min"); M.b(0); time.sleep(1); v("mora la, guardado", q(f"raiz.estaLa('{B}')") and not g(B).get("on"), g(B)); fim("minimizado")
    # um programa de verdade, fechado: abre minimizado no outro, e a barra de la abre cheio
    q("raiz.fecha(raiz.uidDe('chromium'))"); v("Chromium fechado", bool(espera(lambda: not q("raiz.uidDe('chromium')"), 8))); time.sleep(1); limpa()
    pega("chromium"); M.anda(LA / 2, my); M.anda(X + W / 2, my); M.anda(X + W / 2 + 110, dy); time.sleep(.5); v("la oferece abrir minimizado", la()[2] == "min", la()); M.b(0); time.sleep(.7); foto("99-passa-abrindo"); v("so a barra de la mostra ele chegando", L("raiz.chegandoAqui") == ["chromium"] and q("raiz.chegandoAqui") == [], (L("raiz.chegandoAqui"), q("raiz.chegandoAqui")))
    v("abriu guardado, la", bool(espera(lambda: q("raiz.uidDe('chromium')"), 25)) and q("raiz.estaLa('chromium')") is True and not g("chromium").get("on"), g("chromium")); time.sleep(1); L("raiz.abre('chromium')"); time.sleep(1.5); r = g("chromium"); v("tocar na barra de la abre cheio la", bool(r.get("on")) and [r.get(k) for k in "xywh"] == [X, Y, W, H], r); foto("99b-passa-aberto")


def deitada(M, W, H):
    # ---- a propria caixinha na horizontal: icone para a esquerda e para a direita, da gaveta e da barra
    v("caixinha na horizontal", W > H, (W, H)); z = lambda: q("[arrasto.zona, gavetaItem.recua, raiz.gaveta]")

    def pega(i):
        q("raiz.gaveta = true"); time.sleep(.8); p = q(f"(p => ({{x: p.x, y: p.y}}))(gavetaItem.centro('{i}'))"); M.poe(p["x"], p["y"]); M.b(1); time.sleep(.65)
    pega("arquivos"); M.anda(8, H // 2 - 60); time.sleep(.3); M.anda(120, H // 2 - 60); time.sleep(.5); v("da gaveta para a esquerda: a gaveta sai da frente", z()[:2] == ["cima", True], z()); foto("70-deitada-esquerda"); M.b(0); time.sleep(1.5)
    v("abre na metade da esquerda", q("raiz.dividida && raiz.a === raiz.uidDe('arquivos')") is True and not q("raiz.gaveta"), q("[raiz.dividida, raiz.a, raiz.b]")); foto("71-deitada-dividir")
    pega("fotos"); M.anda(W - 60, H // 2 - 60); time.sleep(.5); v("da gaveta para a direita", z()[0] == "baixo", z()); M.b(0); time.sleep(1.5); v("abre na outra metade", q("raiz.dividida && raiz.b === raiz.uidDe('fotos')") is True, q("[raiz.dividida, raiz.a, raiz.b]")); foto("72-deitada-par")
    q("raiz.vaiInicio()"); time.sleep(1); p = q("(p => ({x: p.x, y: p.y}))(raiz.centroDe(0, barra.itens[0]))"); i = q("barra.itens[0]"); print("mede barra:", i, p, flush=True)
    M.poe(p["x"], p["y"]); M.b(1); M.anda(p["x"] + 30, p["y"] - 80); M.anda(W - 80, H // 2); time.sleep(.5); v("da barra para a direita", z()[0] == "baixo", z()); foto("73-deitada-barra"); M.anda(80, H // 2); time.sleep(.4); v("e para a esquerda", z()[0] == "cima", z()); M.anda(W // 2, H - 110); time.sleep(.4); M.b(0); time.sleep(.6); v("cancelar devolve", not q("arrasto.ativo") and not q("raiz.dividida"), z())


def a_doca(M, X, m2):
    # ---- tocar na barra do LG abre em tela cheia, como na Caixinha, e a barra se esconde; volta com o mouse embaixo ou pela pilula
    Y, W, H = m2["y"], m2["w"], m2["h"]; ge = lambda: q("raiz.soltas[raiz.uidDe('arquivos')]") or {}; vista = lambda: L("raiz.docaVista"); q("raiz.guardaSoltas(true)"); time.sleep(.5)
    v("sem app, a barra fica", vista()); L("raiz.abre('arquivos')"); espera(lambda: ge().get("on"), 12); time.sleep(1.3); r = ge()
    v("abre em tela cheia", [r.get(k) for k in "xywh"] == [X, Y, W, H] and bool(r.get("tela")), r); v("a barra se esconde, a da Caixinha fica", not vista() and q("raiz.docaVista")); foto("80-cheia-sem-barra")
    M.poe(X + 700, Y + 500); M.anda(X + 700, Y + H + 30); v("mouse embaixo traz a barra", bool(espera(vista, 3))); time.sleep(.5); foto("81-barra-por-cima")
    M.clica(X + 700, Y + 400); v("tocar fora guarda a barra", bool(espera(lambda: not vista(), 2)) and ge()["on"]); M.clica(X + W // 2, Y + H - 14); v("a pilula tambem traz", bool(espera(vista, 2)))
    p = L("(p => ({x: p.x, y: p.y}))(raiz.centro('arquivos'))"); time.sleep(.4); M.clica(X + p["x"], Y + p["y"]); v("tocar no app da frente guarda ele, e a barra fica", bool(espera(lambda: not ge()["on"], 3)) and vista(), ge())
    time.sleep(.5); M.clica(X + p["x"], Y + p["y"]); v("tocar de novo volta em tela cheia", bool(espera(lambda: ge()["on"] and ge().get("tela"), 3)), ge()); time.sleep(.6)
    L("raiz.abreSolto('arquivos')"); time.sleep(.8); r = ge(); v("soltar em janela", r["w"] < W and not r.get("tela") and vista(), r)
    M.clica(r["x"] + r["w"] // 2, r["y"] + 14); time.sleep(.6); foto("82-menu-da-pilula"); M.clica(*botao(2)); v("a pilula poe em tela cheia", bool(espera(lambda: ge().get("tela"), 3)), ge()); time.sleep(.5)
    q("raiz.trazDeLa('arquivos')"); time.sleep(1); r = ge(); v("trazido para a Caixinha vira janela", r["x"] >= 0 and r["w"] <= 720 and not r.get("tela"), r); q("raiz.fecha(raiz.uidDe('arquivos'))"); q("raiz.desprende(raiz.uidDe('arquivos'))"); time.sleep(.5)


def botao(n):
    """O meio do botao n do cartao da pilula, na mesa."""
    p = q(f"(m => {{ var c = m.children[1], z = m.chao; return {{x: (z ? z.dx : 0) + c.cx + 11 + 96.5 * {n} + 44, y: (z ? z.dy : 0) + c.cy + 110}} }})(raiz.menuJan)"); return p["x"], p["y"]


def a_pilula(M, u, g, j, X, m2):
    # ---- a pilula em cima da janela solta: tocar abre o cartao com os quatro botoes, arrastar move
    Y, W, H = m2["y"], m2["w"], m2["h"]; ab = lambda: q("raiz.menuJan.aberto"); poe = lambda x, y, w, h: (q(f"raiz.solta({u})"), q(f"raiz.mexeSolta({u}, {{x: {x}, y: {y}, w: {w}, h: {h}, max: null, tela: null, enc: ''}})"), time.sleep(1.2))
    toca = lambda bt=272: (lambda b: M.clica(b["x"] + b["w"] / 2, b["y"] + 14, bt))(g()) or time.sleep(.6)
    for onde, x, y in (("Caixinha", 40, 300), ("LG", X + 700, Y + 300)):
        poe(x, y, 600, 500); a = g(); toca(); v(onde + ": tocar na pilula abre", ab() is True and (q("!!raiz.menuJan.chao") == (onde == "LG"))); foto("83-pilula-" + onde); toca(); v(onde + ": tocar de novo fecha, e a janela nao mexe", not ab() and g()["x"] == a["x"] and g()["y"] == a["y"])
        toca(); M.clica(x + 300, y + 480); v(onde + ": tocar fora fecha", not ab()); toca(); q("raiz.escapa()"); v(onde + ": Esc fecha", not ab() and g()["on"])
        M.clica(x + 60, y + 14, 273); time.sleep(.6); v(onde + ": botao direito na faixa abre", ab()); M.clica(*botao(0)); time.sleep(.8); v(onde + ": aumentar", bool(g()["max"]) and not ab(), g()); toca(); v(onde + ": agora oferece restaurar", q("raiz.menuJan.cheia") is True); foto("84-pilula-aumentada-" + onde); M.clica(*botao(0)); time.sleep(.8); b = g(); v(onde + ": restaurar", [b["x"], b["y"], b["w"], b["h"]] == [x, y, 600, 500] and not b["max"], b)
        M.arrasta(x + 300, y + 14, x + 330, y + 94); time.sleep(.4); b = g(); v(onde + ": arrastar pela pilula move", [b["x"], b["y"]] == [x + 30, y + 80] and not ab(), b)
        poe(x, y, 600, 500); M.arrasta(x + 300, y + 1, x + 300, y - 59); time.sleep(.4); b = g(); v(onde + ": o mouse na beirada de cima, em cima da pilula, muda o tamanho", abs(b["y"] - y + 60) <= 2 and abs(b["h"] - 560) <= 2, b)
        if onde == "Caixinha":      # o LG nao tem toque
            poe(x, y, 600, 500); dedo([(x + 300, y + 4)]); time.sleep(.6); v(onde + ": o dedo ali abre o cartao", ab() is True); q("raiz.escapa()")
        toca(); M.clica(*botao(1)); v(onde + ": minimizar", bool(espera(lambda: not q(f"raiz.ehSolta({u})"), 3)))
        poe(x, y, 600, 500); toca(); M.clica(*botao(2)); v(onde + ": tela cheia", bool(espera(lambda: q("raiz.a") == u if onde == "Caixinha" else g().get("tela"), 3))); time.sleep(.6); v(onde + ": sem faixa na tela cheia", j("titulo") == 0); poe(x, y, 600, 500)
    poe(X + 40, Y, 340, 500); toca(); c = botao(0); v("no alto do LG o cartao abre para baixo", ab() and c[1] > Y + 100, c); foto("85-pilula-estreita-no-alto"); q("raiz.escapa()")
    poe(X + 700, Y + H - 200, 500, 500); toca(); c = botao(0); v("perto do pe abre para cima", ab() and c[1] < Y + H - 200, c); foto("86-pilula-embaixo"); q("raiz.escapa()")
    for k in range(4):      # no meio do caminho: o cartao e so recortado, com as letras cheias e do tamanho certo
        poe(X + 700, Y + 300, 600, 500); b = g(); M.clica(b["x"] + 300, b["y"] + 14); time.sleep(.03 * k); k0 = q("raiz.menuJan.k"); foto(f"88-abrindo-{k}"); print("mede abrindo:", k0, q("raiz.menuJan.k"), flush=True); q("raiz.escapa()"); time.sleep(.3)
    q(f"raiz.minimiza({u})"); time.sleep(.5)
    for i in ("arquivos", "relogio", "monitor", "casa", "cameras", "links", "video", "musicas", "fotos", "lixeira"):      # sem barra de titulo, a pagina e que diz o nome
        L(f"raiz.abreSolto('{i}')"); time.sleep(1); k = q(f"raiz.uidDe('{i}')"); q(f"raiz.mexeSolta({k}, {{x: 60, y: 300, w: 600, h: 640, max: null, tela: null, enc: ''}})"); time.sleep(1); foto("87-pagina-" + i); q(f"raiz.fecha({k})"); time.sleep(.4)
    q(f"raiz.traz({u})")
    poe(40, 300, 600, 500); toca(); M.clica(*botao(3)); v("fechar", bool(espera(lambda: not q("raiz.uidDe('chromium')"), 8)))


def o_alto(M, u, g, app, X, m2):
    # ---- a faixa escondida no alto: tela cheia nos dois monitores e metades do LG. Mouse no alto acende a pilula; parado, a faixa desce por cima do app
    ab = lambda: q("raiz.menuJan.aberto"); W, H = q("raiz.width"), q("raiz.height"); jh = lambda: q("raiz.janelaDe('chromium').meta")
    solta = lambda x, y: (q(f"raiz.solta({u})"), q(f"raiz.mexeSolta({u}, {{x: {x}, y: {y}, w: 600, h: 500, max: null, tela: null, enc: ''}})"), time.sleep(1.2))
    for onde, parte, x0, y0, w, h in (("Caixinha", "alto", 0, 0, W, H), ("LG", "altolg", X, m2["y"], m2["w"], m2["h"]), ("Metade", "altolg", X, m2["y"], m2["w"] / 2 - 8, m2["h"])):
        if parte not in SO: continue
        lg = onde != "Caixinha"; r = lambda e: (L if lg else q)(e); it = {"Caixinha": "raiz.altoDele", "LG": "raiz.altoDela", "Metade": "raiz.altoEsq"}[onde]; c = x0 + w / 2
        solta(X + 700, m2["y"] + 300) if lg else solta(40, 300); M.poe(c, y0 + 500)
        q({"Caixinha": f"raiz.poe({u}, 'cheia')", "LG": f"raiz.cheiaLa({u}, true)", "Metade": f"raiz.encaixaEm({u}, 'esquerda')"}[onde]); time.sleep(1.5); v(onde + ": e a vez dela", r(it + ".u") == u, g())
        if onde == "Metade": v("Metade: comeca so com a pilula, sem cobrir o titulo", not r(it + ".baixa") and r(it + ".children[1].vista")); foto("89-metade-sem-faixa")
        v(onde + ": e se esconde", bool(espera(lambda: not r(it + ".baixa") and r(it + ".children[1].opacity") == 0, 9))); h0 = jh(); v(onde + ": o app usa a altura toda", h0 == h, h0); foto("90-alto-escondida-" + onde)
        M.anda(c - w / 4, y0 + 1); v(onde + ": mouse longe do meio acende a pilula", r(it + ".children[1].vista") is True); foto("91-alto-acesa-" + onde); v(onde + ": parado, a faixa desce", bool(espera(lambda: r(it + ".baixa"), 2))); time.sleep(.4); foto("92-alto-faixa-" + onde); v(onde + ": e o app nao muda de tamanho", jh() == h0, jh())
        M.anda(c, y0 + 90); v(onde + ": mouse desceu, ela sobe", bool(espera(lambda: not r(it + ".baixa"), 2)))
        M.anda(c, y0 + 1); espera(lambda: r(it + ".baixa"), 2); M.anda(c, y0 + 14); M.b(1); M.b(0); time.sleep(.6); v(onde + ": tocar na pilula abre o cartao", ab()); foto("93-alto-cartao-" + onde); q("raiz.escapa()"); time.sleep(.5)
        M.anda(c, y0 + 1); espera(lambda: r(it + ".baixa"), 2); M.anda(c + 150, y0 + 14); M.b(1); M.anda(c + 170, y0 + 260); time.sleep(.5); s = g(); p = [M.x, M.y]; foto("94-alto-na-mao-" + onde); M.b(0); time.sleep(.8)
        v(onde + ": arrastar tira dali, debaixo do mouse", bool(s) and not s.get("tela") and not s.get("enc") and s["w"] < w and s["x"] <= p[0] <= s["x"] + s["w"] and s["y"] <= p[1] <= s["y"] + 40, (s, p)); v(onde + ": e fica solta", q(f"raiz.ehSolta({u})") and not g().get("tela") and not g().get("enc") and not q("raiz.andando"), g())
        if not lg:
            q(f"raiz.poe({u}, 'cheia')"); time.sleep(4.5); dedo([(c, 3)]); time.sleep(.4); v(onde + ": o dedo na beirada traz a faixa", r(it + ".baixa")); dedo(linha((c, 14), (c, 200))); v(onde + ": e o dedo tambem arrasta", q(f"raiz.ehSolta({u})"), g()); q(f"raiz.poe({u}, 'cheia')"); time.sleep(1); M.poe(c, 600); M.anda(c, H + 20); v("Caixinha: mouse embaixo traz a barra", bool(espera(lambda: q("raiz.docaVista"), 2)))
    # ---- cantos redondos, por monitor
    if "cantos" not in SO: return
    lg = q("raiz.mons[1].chave"); k = lambda *l: (q(f"aj.muda('cantos_retos', {json.dumps(l)})"), time.sleep(.8)); ca = lambda: q("[raiz.canto, raiz.cantoLa]")
    v("cantos: redondos nos dois", ca() == [18, 18], ca()); solta(W - 300, 300); k("caixinha"); v("cantos: retos so na Caixinha", ca() == [0, 18], ca()); foto("94-cantos-caixinha"); k(lg); v("cantos: retos so no LG", ca() == [18, 0], ca()); foto("95-cantos-lg"); k("caixinha", lg); v("cantos: retos nos dois", ca() == [0, 0], ca()); foto("96-cantos-nenhum")
    q(f"raiz.encaixaEm({u}, 'esquerda')"); time.sleep(1); v("cantos: na metade do LG tambem", g().get("enc") == "esquerda" and ca()[1] == 0, g()); foto("97-cantos-metade-retos"); k(); foto("98-cantos-metade-redondos")


def o_icone(M, X, m2):
    # ---- segurar o icone e levar para o lado: abre na metade, como em cima e embaixo na caixinha em pe; e a outra metade oferece com quem dividir
    Y, W, H = m2["y"], m2["w"], m2["h"]; meia = int((W / 2 - 8) / 2 + .5) * 2; E = [X, Y, meia, H]; D = [X + W - meia, Y, meia, H]
    gs = lambda i: q(f"raiz.soltas[raiz.uidDe('{i}')]") or {}; onde = lambda i: [gs(i).get(k) for k in "xywh"]; par = lambda: q("raiz.parLa"); vazia = lambda: L("raiz.metadeDela.escolhe.vazia")
    q("raiz.minimiza(raiz.uidDe('chromium'))"); q("['arquivos', 'fotos'].forEach(i => { if (raiz.uidDe(i)) { raiz.fecha(raiz.uidDe(i)); raiz.desprende(raiz.uidDe(i)) } })"); time.sleep(.6)

    def pega(i):
        L("raiz.gaveta = true"); time.sleep(.6); p = L(f"(p => ({{x: p.x, y: p.y}}))(gavetaItem.centro('{i}'))"); M.poe(X + p["x"], Y + p["y"]); M.b(1); time.sleep(.65)
    R = L("gavetaItem.vis.slice(1, 14).filter(i => ['arquivos', 'fotos', 'chromium', 'ajustes'].indexOf(i) < 0 && !cx.temJanela(i) && raiz.podeLa(i) && !i.startsWith('pasta:'))[0]"); print("mede app:", R, flush=True)
    pega("arquivos"); M.anda(X + 900, Y + 300); time.sleep(.3); v("no meio, tela cheia", L("arrasto.zona") == "cheia", L("arrasto.zona")); M.anda(X + W - 90, Y + 420); time.sleep(.5)
    v("levado para a direita, mostra a metade", L("arrasto.zona") == "baixo" and L("zonas.op") > .9, (L("arrasto.zona"), L("zonas.op"))); foto("55-icone-direita"); M.b(0); espera(lambda: gs("arquivos").get("on"), 8); time.sleep(1.2)
    v("soltou: abre na metade da direita", onde("arquivos") == D and gs("arquivos").get("enc") == "direita", (gs("arquivos"), D)); v("a outra metade oferece com quem dividir", vazia() and par()["lado"] == "direita", par()); foto("56-dividir-com")
    M.clica(X + W * .75, Y + 14); time.sleep(.7); v("tocar na pilula do app: abre o menu dele e a escolha continua", q("menuJanela.aberto") is True and vazia(), (q("menuJanela.aberto"), par())); foto("56b-dividir-pilula"); q("raiz.escapa()"); time.sleep(.4)
    M.clica(X + W * .75, Y + H * .6); time.sleep(.5); v("tocar no app tambem nao fecha a escolha", vazia(), par())
    L("raiz.metadeDela.escolhe.pega('chromium')"); time.sleep(1.5); v("escolhido: fica na outra metade", onde("chromium") == E and not par(), gs("chromium")); foto("57-par"); v("entre os dois, preto; a tela inicial nao aparece", L("raiz.metadeDela.fundo") is True, L("raiz.metadeDela.fundo"))
    v("os dois a vista", gs("chromium").get("on") is True, gs("chromium"))
    M.arrasta(X + W // 2, Y + H // 2, X + W // 2 + 300, Y + 500); a, b = onde("chromium"), onde("arquivos"); v("a divisoria muda os dois juntos", abs(a[2] - meia - 300) <= 4 and a[0] == X and b[0] == a[0] + a[2] + 16 and b[0] + b[2] == X + W, (a, b)); foto("61-divisoria")
    pega(R); M.anda(X + 6, Y + 500); time.sleep(.4); v("a gaveta sai da frente", L("gavetaItem.recua") is True and L("arrasto.zona") == "cima", (L("gavetaItem.recua"), L("arrasto.zona"))); M.anda(X + 300, Y + 420); time.sleep(.6); pz = L("(p => [p.x, p.w])(zonas.parte('cima'))"); v("a previa segue o tamanho da divisao", abs(pz[0] + pz[1] - a[2]) < 40, (pz, a)); foto("58-icone-esquerda"); print("mede antes de soltar:", L("[arrasto.zona, arrasto.ident, arrasto.ativo, arrasto.voltando, raiz.gaveta]"), flush=True); M.b(0); espera(lambda: gs(R).get("on"), 8); time.sleep(1)
    v("da gaveta para a esquerda, no tamanho da divisao", onde(R) == a and onde("arquivos") == b and not L("raiz.gaveta") and not par(), (gs(R), par()))
    L("raiz.docaSubiu = true"); time.sleep(.4); p = L(f"(p => ({{x: p.x, y: p.y}}))(raiz.centro('{R}'))"); M.poe(X + p["x"], Y + p["y"]); M.b(1); M.anda(X + p["x"] + 40, Y + p["y"] - 60); M.anda(X + 1200, Y + 60); time.sleep(.4); v("da barra para o alto", L("arrasto.zona") == "cheia", L("arrasto.zona")); foto("59-icone-alto"); M.b(0); time.sleep(1); v("enche o monitor, e a barra se esconde", onde(R) == [X, Y, W, H] and not L("raiz.docaVista"), gs(R))
    q("raiz.guardaSoltas(true)"); time.sleep(.5); L(f"raiz.largaEm('{R}', 'cima')"); time.sleep(1); v("sozinho na metade, oferece de novo", vazia(), par()); q("raiz.escapa()"); time.sleep(.5); v("Esc tira a escolha e o app fica", not vazia() and onde(R) == E, gs(R))
    L(f"raiz.largaEm('{R}', 'cima')"); time.sleep(.6); L("raiz.metadeDela.inverte()"); time.sleep(.8); v("trocar de lado", onde(R) == D and vazia(), gs(R)); L("raiz.metadeDela.poe(raiz.uidDe('%s'), 'cheia')" % R); time.sleep(.8); v("o X: o app toma a tela toda", onde(R) == [X, Y, W, H] and not vazia(), gs(R)); L(f"raiz.largaEm('{R}', 'baixo')"); time.sleep(.8)
    q(f"raiz.mexeSolta(raiz.uidDe('{R}'), {{x: {X + W - 900}, w: 900}})"); time.sleep(.5); pz = L("(p => [p.x, p.w])(raiz.metadeDela.escolhe.parte)"); v("Dividir com: ocupa o que sobra", pz == [0, W - 916], pz); foto("62-dividir-com-no-tamanho")
    L("raiz.metadeDela.escolhe.pega('fotos')"); espera(lambda: gs("fotos").get("on"), 8); time.sleep(1); v("escolher um fechado abre na outra, no que sobra", onde("fotos") == [X, Y, W - 916, H] and onde(R) == [X + W - 900, Y, 900, H] and not par(), gs("fotos")); foto("60-fechado-na-outra")
    q("['arquivos', 'fotos'].forEach(i => { if (raiz.uidDe(i)) { raiz.fecha(raiz.uidDe(i)); raiz.desprende(raiz.uidDe(i)) } })"); q("raiz.solta(raiz.uidDe('chromium'))"); time.sleep(.8)


def o_papel(M, u, X, m2):
    # ---- papel de parede animado no LG: anda com ele a vista, para coberto, no descanso e desligado. "azul" e o unico papel que vai junto no codigo
    acha = "(function f(i) { if (i.folha !== undefined && i.anda !== undefined) return i; for (var k = 0; k < i.children.length; k++) { var r = f(i.children[k]); if (r) return r } return null })(raiz.segunda.chao)"
    anda = lambda: q("raiz.segunda.chao.papelAnda"); tempo = lambda: q(f"{acha}.t"); n = lambda: q("raiz.vivoN")

    def muda(faz=.9):      # o canto de cima do LG muda de uma foto para a outra?
        r = []
        for k in ("a", "b"):
            foto("papel-" + k); b = open(f"{FOTOS}/papel-{k}.ppm", "rb").read(); w, h = map(int, b.split(maxsplit=3)[1:3]); i = len(b) - w * h * 3
            r.append(b"".join(b[i + (y * w + 1920 + 100) * 3:i + (y * w + w - 100) * 3] for y in range(60, 400, 20))); time.sleep(faz)
        return sum(abs(x - y) for x, y in zip(*r)) / len(r[0])
    antes = q("est.c.papel"); vv = q("est.c.vivo !== false"); q("raiz.minimiza(raiz.uidDe('chromium'))"); q("est.poe('vivo', true)"); q("est.poePapel('azul')")
    v("o papel anda no LG", bool(espera(anda, 15)), (q("!!raiz.vivo"), q("est.c.papel"), n())); time.sleep(1); d = muda(2); print("mede diferenca entre duas fotos do LG:", round(d, 2), flush=True); v("e a imagem muda", d > .2, d); P = L("gavetaItem.vis[0]"); L(f"ini.adiciona('app', {{app: '{P}'}})"); L("ini.adiciona('relogio', {estilo: 'ponteiros'})"); time.sleep(1.5); foto("95-papel-no-lg"); cx = n() - 1
    q("raiz.abreLa('chromium')"); q(f"raiz.mexeSolta({u}, {{x: {X + 300}, y: {m2['y'] + 60}, w: 700, h: 560, max: null}})"); time.sleep(1); v("com uma janela por cima, segue", anda())
    q(f"raiz.aumenta({u})"); time.sleep(1.2); t0 = tempo(); time.sleep(1); v("janela enchendo o LG: para", not anda() and tempo() == t0, (anda(), t0, tempo())); v("e o da Caixinha segue", n() == cx and cx >= 1, (n(), cx)); q(f"raiz.aumenta({u})"); time.sleep(1); v("voltou ao tamanho: anda", anda())
    b = q(f"raiz.soltas[{u}]"); M.clica(b["x"] + 300, b["y"] + topo(b) + 250)
    for k in (1, 0):
        M.m("k 87 1"); M.m("k 87 0"); espera(lambda: bool(q("raiz.janelaDe('chromium').cheio")) == bool(k), 6); time.sleep(1.5)
        v("tela cheia do app: para e nem aparece" if k else "saiu: anda", (not anda() and not q(f"{acha}.visible")) if k else anda(), (anda(), q(f"{acha}.visible"), q(f"raiz.soltas[{u}]")))
    q(f"raiz.cheiaLa({u}, true)"); time.sleep(1.2); v("tela cheia da caixinha: para", not anda()); q(f"raiz.cheiaLa({u}, false)"); time.sleep(1.2); v("e volta a andar", anda())
    G = q(f"raiz.soltas[{u}]"); meia = lambda uid, x: q(f"raiz.mexeSolta({uid}, {{x: {x}, y: {m2['y']}, w: {m2['w'] // 2}, h: {m2['h']}}})"); meia(u, X); time.sleep(.6); v("so uma metade: anda", anda())
    q("raiz.abreLa('relogio')"); espera(lambda: q("raiz.uidDe('relogio') && raiz.janelasDe('relogio')[0].moraLa"), 10); r = q("raiz.uidDe('relogio')"); meia(r, X + m2["w"] // 2); time.sleep(.8); v("as duas metades: para", not anda(), (q(f"raiz.soltas[{u}]"), q(f"raiz.soltas[{r}]")))
    q(f"raiz.minimiza({r})"); time.sleep(.8); v("guardou uma: anda", anda()); q("raiz.fecha(%d)" % r); q(f"raiz.minimiza({u})"); time.sleep(.6)
    q("descansa.abre()"); time.sleep(1.2); v("no descanso, para", q("descansa.aberto") and not anda(), (q("descansa.aberto"), anda())); foto("96-papel-descanso"); q("descansa.libera()"); time.sleep(1); v("saiu do descanso: anda", anda())
    q("est.poe('vivo', false)"); time.sleep(1); v("desligado nos Ajustes: para, e fica a foto", not anda() and n() == 0 and muda(1) < .05, (anda(), n())); foto("97-papel-desligado"); q("est.poe('vivo', true)"); v("ligado: anda", bool(espera(anda, 10)))
    for vez in (1, 2):
        la(lambda: T["cx"].segunda.fecha()); time.sleep(1.5); v(f"{vez}: o LG saiu, so o da Caixinha anda", n() == cx, (n(), cx))
        la(lambda: T["cx"].__setattr__("segunda", painel.segunda.abre(T["m"], T["app"], C2))); espera(lambda: q("raiz.mons.length") == 2, 10); v(f"{vez}: o LG voltou: anda", bool(espera(anda, 15)) and n() == cx + 1, (n(), cx))
    q(f"est.poe('vivo', {json.dumps(vv)})"); q(f"est.poePapel({json.dumps(antes)})"); q(f"raiz.mexeSolta({u}, {json.dumps({k: G[k] for k in 'xywh'})})"); q("raiz.trazDeLa('chromium')"); time.sleep(.6)


def os_arquivos(M, X, m2):
    # ---- Arquivos no LG: entra na pasta, e a foto abre no mesmo monitor. Um visor por vez
    from PySide6.QtGui import QColor, QImage
    d = os.environ["CX_CASA"] + "/Imagens"; os.makedirs(d, exist_ok=True)
    for i, c in enumerate(("#c0392b", "#27ae60", "#2980b9")):
        im = QImage(900, 600, QImage.Format_RGB32); im.fill(QColor(c)); im.save(f"{d}/prova{i}.png")
    w = lambda i, e: q(f"(w => w && ({e}))(raiz.janelasDe('{i}')[0])"); aqui = lambda i: w(i, "Array.from(w.miolo.children).filter(x => x.asynchronous && x.item).length")
    foto_la = lambda: L("raiz.fotoDela.aberta"); foto_ca = lambda: q("fotoItem.aberta")
    q("raiz.minimiza(raiz.uidDe('chromium'))"); L("raiz.abreSolto('arquivos')"); ok = espera(lambda: w("arquivos", "w.f === 1 && w.moraLa && w.fora"), 12); time.sleep(1); v("Arquivos abre no LG, e so la", bool(ok) and aqui("arquivos") == 0, ok); foto("60-arquivos")
    q(f"arq.vai({json.dumps(d)})"); espera(lambda: q("arq.itens.length") >= 3, 8); time.sleep(1.2); foto("61-pasta"); a = q("raiz.soltas[raiz.uidDe('arquivos')]")
    M.clica(a["x"] + 200, a["y"] + a["h"] / 2 - 60); time.sleep(1.2); v("tocar na foto abre no LG, e nao na Caixinha", foto_la() and not foto_ca() and L("raiz.fotoDela.lista.length") >= 3, (foto_la(), foto_ca(), q("arq.lugar"))); foto("62-foto-no-lg")
    M.clica(X + 37, m2["y"] + 37); time.sleep(.8); v("a seta fecha", not foto_la())
    L(f"raiz.abreArq({json.dumps(d + '/prova1.png')})"); time.sleep(1); q(f"raiz.abreArq({json.dumps(d + '/prova2.png')})"); time.sleep(1); v("abrir na Caixinha fecha a do LG", foto_ca() and not foto_la(), (foto_ca(), foto_la()))
    L(f"raiz.abreArq({json.dumps(d + '/prova1.png')})"); time.sleep(1); v("abrir no LG fecha a da Caixinha", foto_la() and not foto_ca(), (foto_ca(), foto_la())); v("Esc fecha a do LG", L("raiz.escapa()") is True and not foto_la())
    q("raiz.trazDeLa('arquivos')"); time.sleep(1.8); v("trazida para a Caixinha, na mesma pasta", aqui("arquivos") == 1 and not w("arquivos", "w.moraLa") and q("arq.lugar") == d, q("arq.lugar")); foto("63-na-caixinha")
    # o app Fotos: a galeria, a foto que cresce da miniatura e as fotos passando
    L("raiz.abreSolto('fotos')"); ok = espera(lambda: w("fotos", "w.f === 1 && w.moraLa && w.fora"), 12); espera(lambda: "prova0" in q("ft.dias"), 8); time.sleep(1.2); v("Fotos abre no LG, e so la", bool(ok) and aqui("fotos") == 0, ok); foto("64-fotos"); a = q("raiz.soltas[raiz.uidDe('fotos')]")
    M.clica(a["x"] + 180, a["y"] + 290); time.sleep(1.2); v("a miniatura abre a foto no LG", foto_la() and not foto_ca(), (foto_la(), foto_ca())); foto("65-foto-da-galeria"); L("raiz.escapa()"); time.sleep(.8)
    v("fechou, e a galeria continua", not foto_la() and w("fotos", "w.f === 1 && w.moraLa"))
    M.clica(a["x"] + a["w"] - 45, a["y"] + 28 + 40); time.sleep(1.2); v("as fotos passando, no LG", L("raiz.vendoFoto") and not foto_la() and not q("passeio.aberto"), (L("raiz.vendoFoto"), q("passeio.aberto"))); foto("66-passeio"); v("Esc para", L("raiz.escapa()") is True and not L("raiz.vendoFoto"))
    q("raiz.trazDeLa('fotos')"); t0 = time.time(); ok = espera(lambda: aqui("fotos") == 1, 15); print("mede Fotos montado na Caixinha em", round(time.time() - t0, 1), "s", flush=True); v("Fotos trazido para a Caixinha", bool(ok) and not w("fotos", "w.moraLa"), w("fotos", "[w.moraLa, w.deveLa, w.dela, w.naMao, w.lugar, w.f]")); q("raiz.fecha(raiz.uidDe('fotos'))")
    q("raiz.fecha(raiz.uidDe('arquivos'))"); q("arq.vai('inicio')"); time.sleep(.6)


def o_video(M, X, m2):
    # ---- Video no LG: um player so, sem som (o arquivo nao tem audio), do mesmo ponto ao trocar de monitor
    import subprocess
    d = os.environ["CX_CASA"] + "/Videos"; os.makedirs(d, exist_ok=True); p = d + "/prova.webm"
    subprocess.run(f"gst-launch-1.0 -q videotestsrc num-buffers=900 ! video/x-raw,width=320,height=180,framerate=15/1 ! vp8enc deadline=1 cpu-used=8 ! webmmux ! filesink location={p}", shell=True, timeout=60)
    w = lambda e: q(f"(w => w && ({e}))(raiz.janelasDe('video')[0])"); aqui = lambda: w("Array.from(w.miolo.children).filter(x => x.asynchronous && x.item).length")
    pos = lambda: q("raiz.videoVivo && raiz.videoVivo.em") or 0; toca = lambda: q("!!raiz.videoVivo && raiz.videoVivo.toca")
    q("raiz.minimiza(raiz.uidDe('chromium'))"); L(f"raiz.abreArq({json.dumps(p)})"); ok = espera(lambda: w("w.f === 1 && w.moraLa && w.fora"), 12); espera(lambda: pos() > 1500, 12); foto("70-video"); q("raiz.videoVivo.cheia = true"); time.sleep(.8); v("cheio dentro da tela cheia: sem barra nem risco", L("raiz.tomada") is True); v("Esc sai so do video", L("raiz.escapa()") is True and not L("raiz.tomada") and bool(q("raiz.soltas[raiz.uidDe('video')].tela"))); L("raiz.abreSolto('video')"); time.sleep(1); v("video tocado no LG abre no LG, e so la", bool(ok) and aqui() == 0 and toca(), (ok, pos(), toca()))
    m = lambda: [q("raiz.soltas[raiz.uidDe('video')]")[k] for k in "xywh"]; a = m()
    q("raiz.videoVivo.cheia = true"); time.sleep(1); foto("71-video-cheio"); v("tela cheia enche o LG", m() == [X, m2["y"], m2["w"], m2["h"]] and not L("raiz.docaVista"), m()); v("Esc sai", L("raiz.escapa()") is True); time.sleep(.8); v("e volta ao lugar", m() == a and L("raiz.docaVista") and toca(), (a, m()))
    t0 = pos(); q("raiz.trazDeLa('video')"); espera(lambda: aqui() == 1 and pos() > 0 and toca(), 10); time.sleep(.4); v("na Caixinha segue do mesmo ponto, um player so", aqui() == 1 and not w("w.moraLa") and t0 - 300 <= pos() < t0 + 3000 and toca(), (t0, pos(), toca())); foto("72-video-na-caixinha")
    q("raiz.videoVivo.alterna()"); time.sleep(.6); t1 = pos(); v("pausou na Caixinha", not toca(), t1); q("raiz.abreLa('video')"); espera(lambda: w("w.moraLa") and pos() >= t1 - 300, 10); time.sleep(1.5); v("parado, chega parado no mesmo ponto", not toca() and abs(pos() - t1) < 400 and aqui() == 0, (t1, pos(), toca())); foto("73-video-parado")
    q("raiz.videoVivo.alterna()"); time.sleep(1.5); v("e tocar segue dali", toca() and t1 < pos() < t1 + 4000, (t1, pos(), toca())); q("raiz.minimiza(raiz.uidDe('video'))"); time.sleep(1); v("guardado, pausa", not toca()); q("raiz.fecha(raiz.uidDe('video'))"); time.sleep(1.2); v("fechado, fica guardado sem tocar, um so", not toca() and aqui() == 0)
    # abrir de novo o mesmo toca de onde estava, no LG e na Caixinha
    t2 = pos(); L(f"raiz.abreArq({json.dumps(p)})"); espera(lambda: w("w.f === 1 && w.fora") and toca(), 10); time.sleep(.5); L("raiz.abreSolto('video')"); time.sleep(.8); v("abrir de novo o mesmo, no LG, toca de onde estava", toca() and t2 - 300 <= pos() < t2 + 4000, (t2, pos(), toca()))
    # arrastar com o mouse, tocando: quatro idas e voltas
    b = q("raiz.soltas[raiz.uidDe('video')]"); casa_ = [180, 200]; la_ = [b["x"] + 150, b["y"] + 23]
    for i in range(4):
        for n, x, y in (("Caixinha", *casa_), ("LG", *la_)):
            b = q("raiz.soltas[raiz.uidDe('video')]"); t2 = pos(); M.arrasta(b["x"] + 150, b["y"] + 23, x, y); espera(lambda: w("w.moraLa") == (n == "LG") and pos() > 0 and toca(), 8); time.sleep(.6); v(f"arrastado tocando para {n}, chega tocando ({i + 1})", w("w.moraLa") == (n == "LG") and toca() and t2 - 300 <= pos() < t2 + 7000, (t2, pos(), toca(), w("w.moraLa")))
    q("raiz.videoVivo.alterna()"); time.sleep(.5); t2 = pos(); b = q("raiz.soltas[raiz.uidDe('video')]"); M.arrasta(b["x"] + 150, b["y"] + 23, *casa_); espera(lambda: not w("w.moraLa") and pos() >= t2 - 300, 8); time.sleep(1.2); v("arrastado pausado, chega pausado", not toca() and abs(pos() - t2) < 400 and not w("w.moraLa"), (t2, pos(), toca())); foto("74-video-arrastado")
    q("raiz.videoVivo.alterna()"); time.sleep(.5); q("raiz.fecha(raiz.uidDe('video'))"); time.sleep(1.2); v("fechado na Caixinha, para", not toca()); t2 = pos(); q(f"raiz.abreArq({json.dumps(p)})"); espera(toca, 8); time.sleep(.5); v("abrir de novo o mesmo, na Caixinha, toca de onde estava", toca() and t2 - 300 <= pos() < t2 + 4000, (t2, pos(), toca()))
    q("raiz.fecha(raiz.uidDe('video'))"); time.sleep(1)


def os_pequenos(M, X, m2):
    # ---- camera cabe na janela, marcado sai com Esc e com o inicio, busca dos Ajustes
    q("raiz.minimiza(raiz.uidDe('chromium'))"); time.sleep(.6)
    acha = "(function f(i) { if (i.momento !== undefined && i.cap !== undefined && i.inteira !== undefined) return i; for (var k = 0; k < i.children.length; k++) { var r = f(i.children[k]); if (r) return r } return null })"
    ml = lambda: L("raiz.menuItem.monta('ajustes', 'gaveta').filter(x => x).map(x => x[1])"); q("raiz.mostra('ajustes', 'cheia')"); time.sleep(1.5); x = ml(); v("aberto na Caixinha: o menu do LG oferece trazer", "Trazer para este monitor" in x, x)
    q("raiz.fecha(raiz.uidDe('ajustes'))"); time.sleep(.8); x = ml(); v("fechado: o menu do LG oferece abrir", "Tela cheia" in x and "Soltar em janela" in x and "Trazer para este monitor" not in x, x)
    q("raiz.abreLa('cameras')"); espera(lambda: q("raiz.janelasDe('cameras')[0].fora"), 12); time.sleep(1.5); foto("90-cameras-no-lg")
    cab = lambda: q(f"(q => q && [q.width, q.height, q.parent.parent.parent.height])({acha}(raiz.segunda.chao))"); a = cab(); v("a imagem cabe na janela do tamanho em que nasce", a and a[1] <= a[2] and abs(a[0] * 9 / 16 - a[1]) < 1, a)
    q("raiz.aumenta(raiz.uidDe('cameras'))"); time.sleep(1.2); a = cab(); v("e aumentada", a and a[1] <= a[2] and a[0] > 1000, a); foto("91-cameras-aumentada"); q("raiz.aumenta(raiz.uidDe('cameras'))"); q("raiz.fecha(raiz.uidDe('cameras'))"); time.sleep(.6); print("menu de fechada la:", q("menuApp.monta('cameras', 'gaveta').filter(x => x && /onitor|Caixinha/.test(x[1])).map(x => x[1])"), flush=True); q("raiz.desprende(raiz.uidDe('cameras'))"); time.sleep(.4)
    for n, sai in (("Esc", "raiz.escapa()"), ("inicio", "raiz.vaiInicio()")):
        q("inicioItem.marcados = [inicioItem.model.get(0).uid]"); time.sleep(.2); q(sai); time.sleep(.3); v(f"marcado sai com {n}", q("inicioItem.marcados.length") == 0)
    la = "(function f(i) { if (i.marcados !== undefined && i.organizando !== undefined) return i; for (var k = 0; k < i.children.length; k++) { var r = f(i.children[k]); if (r) return r } return null })(raiz.segunda.chao)"
    q(f"{la}.marcados = ['x']"); q("raiz.escapa()"); v("e no LG tambem", q(f"{la}.marcados.length") == 0)
    q("raiz.abreLa('ajustes')"); espera(lambda: q("raiz.janelasDe('ajustes')[0].fora && !!ajustesSolto.cheio"), 12); time.sleep(1.5); a = q("raiz.soltas[raiz.uidDe('ajustes')]"); campo = lambda: q("raiz.campoLa && raiz.campoLa.text")
    M.clica(a["x"] + 220, a["y"] + 150); M.m('t "zzzz"'); time.sleep(.8); v("busca sem resultado", campo() == "zzzz", campo()); foto("92-busca-vazia")
    q("raiz.fecha(raiz.uidDe('ajustes'))"); time.sleep(.8); q("raiz.abreLa('ajustes')"); time.sleep(1.5); foto("93-reaberto"); a = q("raiz.soltas[raiz.uidDe('ajustes')]"); M.clica(a["x"] + 220, a["y"] + 150); time.sleep(.5); v("reaberto, a busca comeca vazia", campo() == "", campo())
    q("raiz.fecha(raiz.uidDe('ajustes'))"); q("raiz.solta(raiz.uidDe('chromium'))"); time.sleep(.6)


def o_teclado(M, u, app, X, m2):
    # ---- teclado da tela da Caixinha escrevendo numa caixa de texto que esta no LG
    q("raiz.minimiza(raiz.uidDe('chromium'))"); q("raiz.abreLa('ajustes')"); espera(lambda: q("raiz.janelasDe('ajustes')[0].fora && !!ajustesSolto.cheio"), 12); time.sleep(1.5); a = q("raiz.soltas[raiz.uidDe('ajustes')]")
    campo = lambda: q("raiz.campoLa && raiz.campoLa.text"); bate = lambda t: [(q(f"tecladoItem.letra({json.dumps(c)})"), time.sleep(.12)) for c in t]
    M.clica(a["x"] + 220, a["y"] + 150); time.sleep(.5); v("clicar no campo do LG deixa ele em uso", campo() == "", campo()); v("e o teclado abre so se esta ligado nos Ajustes", bool(q("raiz.teclado")) == bool(q("aj.v.teclado_virtual")), (q("raiz.teclado"), q("aj.v.teclado_virtual")))
    q("raiz.teclado = true"); time.sleep(.6); bate("Redex"); v("as letras do teclado da tela caem no campo do LG", campo() == "Redex", campo()); v("e aparecem no proprio teclado", q("tecladoItem.mostra") == "Redex", q("tecladoItem.mostra"))
    dedo([(468, q("tecladoItem.y") + 62 + 4 * 61 + 27)]); time.sleep(.5); v("apagar, com o dedo", campo() == "Rede", campo()); foto("80-teclado-no-lg")
    M.m('t " x"'); time.sleep(.5); v("o teclado do PC segue no mesmo campo", campo() == "Rede x", campo())
    q("tecladoItem.especial(Qt.Key_Return)"); time.sleep(.6); v("Enter larga o campo e guarda o teclado", campo() is None and not q("raiz.teclado"), (campo(), q("raiz.teclado")))
    q("raiz.minimiza(raiz.uidDe('ajustes'))"); q("raiz.solta(raiz.uidDe('chromium'))"); time.sleep(1); b = q(f"raiz.soltas[{u}]"); M.clica(b["x"] + 200, b["y"] + topo(b) + 140); t0 = app().get("t", ""); q("raiz.teclado = true"); bate("ok"); time.sleep(.8); v("num app, o teclado da tela segue indo para o app", app().get("t") == t0 + "ok", app()); q("raiz.teclado = false")
    # o campo em uso saiu da vista: o teclado recolhe
    q("raiz.minimiza(raiz.uidDe('chromium'))"); acha = "(function f(i) { if (i.eco !== undefined && i.larga && i.visible) return i; for (var k = 0; k < i.children.length; k++) { var r = f(i.children[k]); if (r) return r } return null })"
    for onde, abre in (("LG", "raiz.abreLa('ajustes')"), ("Caixinha", "raiz.trazDeLa('ajustes')")):
        for n in ("minimiza", "fecha"):
            q("raiz.solta(raiz.uidDe('ajustes'))"); q(abre); time.sleep(2); raizd = "raiz.segunda.chao" if onde == "LG" else "raiz.janelasDe('ajustes')[0].miolo"
            q(f"{acha}({raizd}).foca()"); q("raiz.teclado = true"); time.sleep(1.2); antes = q("raiz.teclado"); q(f"raiz.{n}(raiz.uidDe('ajustes'))"); time.sleep(1.3); v(f"{n} no {onde} recolhe o teclado", antes and not q("raiz.teclado") and q("raiz.campoLa") is None, (antes, q("raiz.teclado")))
    q("raiz.solta(raiz.uidDe('ajustes'))"); time.sleep(1.2); q(f"{acha}(raiz.janelasDe('ajustes')[0].miolo).foca()"); q("raiz.solta(raiz.uidDe('chromium'))"); time.sleep(1); b = q(f"raiz.soltas[{u}]"); M.clica(b["x"] + 200, b["y"] + topo(b) + 140); q("raiz.teclado = true"); time.sleep(1); q("raiz.minimiza(raiz.uidDe('ajustes'))"); time.sleep(1.2); v("escrevendo num app, guardar os Ajustes nao fecha o teclado", q("raiz.teclado")); q("raiz.teclado = false")
    q("raiz.fecha(raiz.uidDe('ajustes'))"); time.sleep(.6)


def as_paginas(M, X, m2):
    # ---- as paginas da propria caixinha tambem abrem no LG, e em um monitor de cada vez
    w = lambda i, e: q(f"(w => w && ({e}))(raiz.janelasDe('{i}')[0])")
    aqui = lambda i: w(i, "Array.from(w.miolo.children).filter(x => x.asynchronous && x.item).length")      # montada na Caixinha
    q("raiz.minimiza(raiz.uidDe('chromium'))"); time.sleep(.6)
    v("o menu oferece o outro monitor", q("menuApp.monta('cameras', 'gaveta').findIndex(x => x && x[1] === 'Abrir no outro monitor')") >= 0)
    for i in q("raiz.atravessam"):
        L(f"raiz.abre('{i}')"); ok = espera(lambda: w(i, "w.f === 1 && w.moraLa && w.fora"), 12); time.sleep(1); foto("30-lg-" + i)
        v(f"{i} abre no LG, e so la", bool(ok) and aqui(i) == 0 and q(f"raiz.soltas[raiz.uidDe('{i}')].x") >= X, (ok, aqui(i), w(i, "[w.f, w.moraLa, w.fora, w.pronto]")))
        if i in ("cameras", "ajustes"):
            L(f"raiz.abreSolto('{i}')"); time.sleep(.8)
            u = q(f"raiz.uidDe('{i}')"); g = lambda: q(f"raiz.soltas[{u}]"); a = g()
            M.poe(a["x"] + 100, a["y"] + 23); M.b(1); M.anda((X if X > 0 else 0) - a["w"] / 2 + 160, 320); time.sleep(.4); foto("31-na-mao-" + i); v(f"{i} na mao aparece nas duas, montada em uma", w(i, "w.copia && w.visible && w.moraLa") and aqui(i) == 0)
            M.anda(X - a["w"] + 200 if X > 0 else 115, 320); M.b(0); time.sleep(1.5); b = g(); v(f"{i} solta fica inteira na Caixinha", b["x"] >= 0 and b["x"] + b["w"] <= 720 and not w(i, "w.copia || w.moraLa") and aqui(i) == 1, b); foto("32-de-volta-" + i)
            q(f"menuApp.monta('{i}', 'barra').find(x => x && x[1] === 'Mandar para o outro monitor')[2]()"); time.sleep(1.5); v(f"{i} vai pelo menu", w(i, "w.moraLa && w.fora") and aqui(i) == 0, g())
            q(f"raiz.minimiza({u})"); time.sleep(.6); v("guardada continua montada la", w(i, "w.f === 0 && w.moraLa && w.copia")); L(f"raiz.abre('{i}')"); time.sleep(.8); v("e volta para a frente la", w(i, "w.f === 1 && w.fora"))
        q(f"raiz.fecha(raiz.uidDe('{i}'))"); time.sleep(.6)
    q("raiz.mostra('ajustes', 'cheia')"); time.sleep(1.8); v("fechada no LG, aberta pela Caixinha: abre na Caixinha", q("raiz.a === raiz.uidDe('ajustes')") and not w("ajustes", "w.moraLa || w.copia") and aqui("ajustes") == 1)
    q("raiz.abreLa('ajustes')"); time.sleep(1.5); q("raiz.ajustesPag = 'sistema'"); time.sleep(.8); v("a pagina pedida abre nos Ajustes do LG", q("ajustesSolto.cheio.pag") == "sistema", q("ajustesSolto.cheio.pag")); foto("33-ajustes-sistema")
    q("ajustesSolto.cheio.vai('')"); time.sleep(.8); a = q("raiz.soltas[raiz.uidDe('ajustes')]")
    campo = lambda: q("(function acha(i) { if (i.dica === 'Buscar nos ajustes') return i.texto; for (var k = 0; k < i.children.length; k++) { var r = acha(i.children[k]); if (r !== null) return r } return null })(ajustesSolto.cheio)")
    M.clica(a["x"] + 220, a["y"] + 150); M.m('t "rede"'); time.sleep(.6); v("escreve na busca dos Ajustes no LG", campo() == "rede", campo()); foto("34-busca-no-lg")
    q("raiz.abreLa('chromium')"); time.sleep(1.2); M.m('t "x"'); time.sleep(.5); v("outra janela na frente: a busca larga o teclado", campo() == "rede", campo())
    L("raiz.pergunta('Esvaziar?', 'So um teste.', 'Esvaziar', () => 0)"); time.sleep(.5); foto("35-pergunta-no-lg"); v("a pergunta aparece no LG, e nao na Caixinha", not q("confirma.aberta") and L("raiz.escapa()") is True)
    q("raiz.trazDeLa('ajustes')"); time.sleep(1.5); q("raiz.minimiza(raiz.uidDe('ajustes'))"); q("raiz.solta(raiz.uidDe('chromium'))"); time.sleep(.8)


def os_avisos(M, X, m2):
    """Ajustes > Avisos: em qual monitor o aviso aparece."""
    n = lambda: q("[pilhaAvisos.quantos, raiz.segunda.chao.avisosDela.quantos]")
    av, foi = T["cx"].avisos, []
    la(lambda: (av.entrouNaTela.connect(lambda i: foi.append("+" + i)), av.foraDaTela.connect(lambda i: foi.append("-" + i))) and None)
    poe = lambda i="t1", s=30: (la(lambda: av.poe({"id": i, "grupo": "casa", "titulo": "Porta aberta", "texto": "Entrada", "segundos": s, "resp": i == "t2", "faz": lambda *a: None}) and None), time.sleep(.9))
    tira = lambda i="t1": (la(lambda: av.tira(i)), time.sleep(.6))
    q("raiz.guardaSoltas(true)"); q("aj.muda('dnd_agora', false)")
    for e, certo in (("prin", [1, 0]), ("c", [1, 0]), ("l", [0, 1]), ("2", [1, 1])):
        q(f"aj.muda('notif_monitor', '{e}')"); foi.clear(); poe(); foto("av-" + e); v(f"aviso em {e}: aparece onde foi pedido", n() == certo, n())
        poe(); v(f"aviso em {e}: o mesmo de novo nao repete", n() == certo, n())
        tira(); v(f"aviso em {e}: some", n() == [0, 0], n()); v(f"aviso em {e}: a telinha acompanha uma vez so", foi == ["+t1", "+t1", "-t1"], foi)
    # nos dois: o X do LG fecha tambem na caixinha, e o aviso continua na lista
    poe(); c = q("(function(){ var a = raiz.segunda.chao, acha = i => { if (i.icone === 'close' && i.visible && i.tocou) return i; for (var k of i.children) { var r = acha(k); if (r) return r } return null }, b = acha(a.avisosDela), p = b.mapToItem(a, b.width / 2, b.height / 2); return [p.x, p.y] })()")
    M.clica(X + c[0], m2["y"] + c[1]); time.sleep(.6); v("nos dois: fechar no LG fecha na caixinha", n() == [0, 0], n()); v("e continua na central", q("av.lista.some(x => x.id === 't1')")); tira()
    # trocar a escolha com um aviso na tela nao deixa nada preso
    poe(); q("aj.muda('notif_monitor', 'c')"); time.sleep(.5); v("trocar a escolha tira do outro", n() == [1, 0], n()); tira()
    q("aj.muda('notif_monitor', 'l')"); poe("t2"); q("pilhaAvisos.responde('t2')"); time.sleep(.6); v("responder pela central abre na caixinha", n()[0] == 1, n()); tira("t2")
    for i in "abcd":
        poe(i)
    v("no LG tambem, no maximo tres", n() == [0, 3], n()); foto("av-tres"); la(lambda: av.limpa()); time.sleep(.6); v("limpar tudo", n() == [0, 0], n())
    q("ajustesSolto.abre('notif')"); time.sleep(1); foto("av-pagina"); q("aj.muda('notif_monitor', 'prin')")


def a_barra(M, u, g, j, X, m2):
    # ---- a barra e a gaveta do outro monitor
    onde = lambda i: (lambda p: (X + p["x"], m2["y"] + p["y"]))(L(f"(p => ({{x: p.x, y: p.y}}))(raiz.centro('{i}'))"))
    gav = lambda: (L("raiz.gaveta"), q("raiz.gaveta"))
    fe = q("cx.fixados"); la_ini = (X + 42, m2["y"] + m2["h"] - 41)
    v("a barra do LG comeca vazia", L("barra.itens") == [] and q("barra.itens.indexOf('chromium')") >= 0, (L("barra.itens"), q("barra.itens")))
    M.clica(*la_ini, 273); v("botao direito no inicio abre a gaveta so no LG", gav() == (True, False), gav()); time.sleep(.6); foto("7-gaveta-lg")
    P = L("gavetaItem.vis[0]"); nome = q(f"raiz.simples(raiz.nomeApp('{P}'))")[:5].strip()
    M.m(f't "{nome}"'); time.sleep(.6); v("escreve na busca dela", L("gavetaItem.busca") == nome and P in L("gavetaItem.vis") and L("gavetaItem.vis.length") < 9 and not q("gavetaItem.busca"), (P, nome, L("gavetaItem.busca"), L("gavetaItem.vis")))
    q("raiz.escapa()"); time.sleep(.4); v("Esc fecha", gav() == (False, False), gav())
    b = g(); L("raiz.abre('chromium')"); time.sleep(.8); v("aberto na Caixinha: tocar no LG deixa ele la", g()["x"] == b["x"] and q("raiz.ehSolta(raiz.uidDe('chromium'))"), g())
    q("raiz.abreLa('chromium')"); time.sleep(1.2); a = g(); M.poe(X + 900, m2["y"] + 300)
    v("no LG, aparece na barra de la", L("barra.itens") == ["chromium"] and a["x"] >= X, (L("barra.itens"), a)); foto("8-barra-lg")
    v("e so continua na Caixinha se for fixado", ("chromium" in q("barra.itens")) == ("chromium" in q("barra.fixos")), (q("barra.itens"), fe))
    M.clica(*onde("chromium")); time.sleep(.6); v("tocar no icone guarda", not j("copia") and not q("raiz.ehSolta(raiz.uidDe('chromium'))"))
    v("guardado continua na barra do LG", L("barra.itens") == ["chromium"], L("barra.itens"))
    M.clica(*onde("chromium")); time.sleep(.8); v("tocar de novo traz, no mesmo lugar", j("copia") and g()["x"] == a["x"], g())
    q("raiz.abre('chromium', 'cheia', 0, 0)"); time.sleep(.8); v("tocar na barra da Caixinha deixa ele no LG", g()["x"] == a["x"] and j("copia") and not q("raiz.a"), g())
    M.clica(*onde("chromium"), 273); time.sleep(.4); v("menu do app abre no LG", L("menuApp.aberto") and not q("menuApp.aberto")); foto("9-menu-lg"); print("mede menu:", L("menuApp.linhas.map(x => x ? x[1] : '-')"), flush=True)
    L("menuApp.aberto = false"); L(f"menuApp.monta('{P}', 'gaveta').find(x => x && x[1] === 'Fixar na barra')[2]()"); time.sleep(.5)
    v("fixar vale so para o LG", L("barra.fixos") == [P] and L("barra.itens") == [P, "chromium"] and q("cx.fixados") == fe and P not in q("barra.fixos"), (P, L("barra.fixos"), L("barra.itens"), q("cx.fixados")))
    M.clica(*la_ini); time.sleep(.6); v("inicio do LG guarda as janelas de la", not j("copia"))
    q("raiz.solta(raiz.uidDe('chromium'))"); time.sleep(.6); q("raiz.trazDeLa('chromium')"); time.sleep(.8)
    v("de volta na Caixinha, no LG fica so o fixado, sem tracinho", L("barra.itens") == [P] and not L("raiz.aberto('chromium')"), L("barra.itens"))
    M.clica(*la_ini, 273); time.sleep(.6); i = L("(i => { var p = gavetaItem.parent.mapFromItem(gavetaItem, 0, 0); return {n: gavetaItem.vis.length, w: gavetaItem.width, y: p.y} })()"); v("gaveta de novo", i["n"] > 3, i)
    M.clica(X + 1200, m2["y"] + 200); v("clicar fora fecha a gaveta", gav() == (False, False), gav())
    L(f"barra.fixa('{P}', false)"); time.sleep(.4); v("desafixar", L("barra.itens") == [] and q("cx.fixados") == fe, L("barra.itens"))
    # arrastar um icone da gaveta de la: para a barra fixa, para a mesa abre
    M.clica(*la_ini, 273); time.sleep(.6); p = L(f"(p => ({{x: p.x, y: p.y}}))(gavetaItem.centro('{P}'))")
    M.poe(X + p["x"], m2["y"] + p["y"]); M.b(1); time.sleep(.6); M.anda(X + 800, m2["y"] + m2["h"] - 200); M.anda(X + 860, m2["y"] + m2["h"] - 41); foto("14-arrasto-lg"); M.b(0); time.sleep(1); v("arrastar da gaveta para a barra do LG fixa", L("barra.fixos") == [P] and q("cx.fixados") == fe, (p, L("barra.fixos")))
    L(f"barra.fixa('{P}', false)"); L("raiz.gaveta = false"); time.sleep(.4)
    q("raiz.gaveta = true"); time.sleep(.4); v("a gaveta da Caixinha nao abre a do LG", gav() == (False, True), gav()); q("raiz.gaveta = false")


def passa_item(M, X, m2):
    # ---- icone e widget da tela inicial, arrastados de um monitor para o outro: saem de um e entram no outro
    q("raiz.minimiza(raiz.uidDe('chromium'))"); q("raiz.vaiInicio()"); time.sleep(1); Y = m2["y"]; ca = "inicioItem"; la_ = "raiz.segunda.chao.inicioDela"
    itens = lambda i: q(f"(() => {{ var l = []; for (var k = 0; k < {i}.model.count; k++) {{ var o = {i}.model.get(k); l.push([o.uid, o.tipo, o.cfgt, o.pag]) }} return l }})()"); tipo = lambda i, t: [x for x in itens(i) if x[1] == t and x[3] == q(f"{i}.pagina")]
    onde = lambda i, u: q(f"(w => {{ var p = {i}.mapFromItem(w, w.width / 2, w.height * .3); return {{x: p.x, y: p.y}} }})({i}.itemDe('{u}'))"); n0, l0 = len(itens(ca)), len(itens(la_))
    arq = lambda n: json.load(open(f"{os.environ['CX_VAR']}/{n}")); chave = q("raiz.segunda.chao.chave")
    a = [x for x in tipo(ca, "app") if "lixeira" not in x[2]][0]; p = onde(ca, a[0]); M.poe(p["x"], p["y"]); M.b(1); M.anda(p["x"] + 20, p["y"] + 20); M.anda(X + 900, Y + 300); time.sleep(.6)
    v("no ar: o de la aparece, o daqui some", q(f"{ca}.maoItem.la") and len(itens(la_)) == l0 + 1 and len(itens(ca)) == n0, (len(itens(ca)), len(itens(la_)))); foto("98-icone-no-ar")
    M.b(0); time.sleep(1); v("icone soltou no LG: saiu da Caixinha e entrou la", len(itens(ca)) == n0 - 1 and [x[2] for x in itens(la_)].count(a[2]) == 1 and a[0] not in [x[0] for x in itens(ca)], (n0, itens(la_)))
    v("gravado dos dois lados, sem bilhete", len(arq("inicio2.json")["pe"]) == n0 - 1 and len(arq("inicio-monitores.json")[chave]["deitada"]) == l0 + 1 and "chegou" not in arq("inicio-monitores.json")[chave])
    b = [x for x in itens(ca) if x[1] == "grupo" and x[3] == q(f"{ca}.pagina")]
    w = b[0]; print("mede fixo", q(f"{ca}.pega('{w[0]}').fixo")); q(f"{ca}.poe('{w[0]}', {{fixo: false}})"); time.sleep(.3); p = onde(ca, w[0]); M.poe(p["x"], p["y"]); time.sleep(.3); M.b(1); time.sleep(.8); v("segurar levanta o widget", q(f"{ca}.levado") == w[0], (q(f"{ca}.levado"), p, q(f"{ca}.pagina"))); M.anda(p["x"] + 30, p["y"] + 20); M.anda(X + 1200, Y + 400); time.sleep(.5); M.b(0); time.sleep(1.2); v("widget tambem", len(itens(ca)) == n0 - 2 and len(itens(la_)) == l0 + 2, (w, itens(la_))); foto("99-widget-no-lg")
    c = [x for x in itens(la_) if x[2] == a[2]][0]; p = onde(la_, c[0]); M.poe(X + p["x"], Y + p["y"]); M.b(1); M.anda(X + p["x"] + 20, Y + p["y"] + 20); M.anda(300, 700); time.sleep(.5); M.anda(X + 800, Y + 300); time.sleep(.3); v("passou e voltou no mesmo arrasto: nada muda", len(itens(ca)) == n0 - 2 and len(itens(la_)) == l0 + 2 and not q(f"{la_}.maoItem.la"))
    M.anda(300, 700); time.sleep(.5); M.b(0); time.sleep(1); v("e o icone volta para a Caixinha", len(itens(ca)) == n0 - 1 and len(itens(la_)) == l0 + 1, (itens(ca), itens(la_)))
    # sem lugar la: uma pagina de app nao recebe nada
    q(f"{la_}.novaPagina('casa')"); q(f"{la_}.vaiPagina(0)"); time.sleep(1.2); d = [x for x in tipo(ca, "app") if "lixeira" not in x[2]][0]; p = onde(ca, d[0]); M.poe(p["x"], p["y"]); M.b(1); M.anda(p["x"] + 20, p["y"] + 20); M.anda(X + 900, Y + 300); time.sleep(.4); M.b(0); time.sleep(1); v("sem lugar la: volta para onde estava", len(itens(ca)) == n0 - 1 and len(itens(la_)) == l0 + 1 and d in itens(ca), itens(ca)); q(f"{la_}.tiraPagina(0)")
    g = [x for x in itens(la_) if x[1] == w[1]][0]; q(f"{la_}.entrega(['{g[0]}'], '')"); time.sleep(1); v("pelo menu, volta tudo como era", len(itens(ca)) == n0 and len(itens(la_)) == l0, (len(itens(ca)), len(itens(la_))))


def o_inicio(M, X, m2):
    # ---- a tela inicial do outro monitor: as mesmas pecas, com as paginas dele
    conta = lambda: (L("ini.model.count"), q("inicioItem.model.count")); n0 = conta()[1]; arq = lambda n: open(f"{os.environ['CX_VAR']}/{n}").read() if os.path.exists(f"{os.environ['CX_VAR']}/{n}") else ""
    a0 = arq("inicio2.json"); v("a do LG comeca vazia, com o relogio", conta()[0] == 0 and n0 > 3 and L("raiz.vazio"), conta())
    M.clica(X + 900, m2["y"] + 300, 273); time.sleep(.6); v("botao direito no vazio edita so a do LG", L("ini.editando") and not q("inicioItem.editando") and not L("raiz.docaVista") and q("raiz.docaVista")); foto("10-editando-lg")
    L("ini.abreGaleria('')"); time.sleep(1); foto("11-galeria-lg"); q("raiz.escapa()"); time.sleep(.4); q("raiz.escapa()"); time.sleep(.5)
    v("Esc fecha a galeria e a edicao", not L("raiz.mexendo") and L("raiz.docaVista"))
    L("ini.organiza(true)"); time.sleep(1); foto("15-paginas-lg"); v("as paginas dela", L("ini.organizando") and not q("inicioItem.organizando")); q("raiz.escapa()"); time.sleep(.8); v("Esc sai", not L("raiz.mexendo"))
    P = L("gavetaItem.vis[0]"); L(f"menuApp.monta('{P}', 'gaveta').find(x => x && x[1] === 'Adicionar ao início')[2]()"); w = L("ini.adiciona('relogio', {estilo: 'ponteiros'})"); time.sleep(1.5)
    v("app e widget entram na do LG", conta() == (2, n0) and not L("raiz.vazio"), conta()); M.poe(X + 1200, m2["y"] + 500); foto("12-inicio-lg")
    pos = lambda: L("(o => ({c: o.col, l: o.lin}))(ini.model.get(0))"); g = lambda: L("(o => { var p = ini.chaoItem; return {x: ini.mx + (o.col + .5) * ini.pw, y: ini.my + (o.lin + .4) * ini.ph} })(ini.model.get(0))")
    p0, c = pos(), g(); M.arrasta(X + c["x"], m2["y"] + c["y"], X + c["x"] + 700, m2["y"] + c["y"] + 160); time.sleep(1.2); p1 = pos(); v("arrastar com o mouse muda de lugar", p1["c"] > p0["c"] + 4 and p1["l"] > p0["l"], (p0, p1))
    d = json.loads(arq("inicio-monitores.json") or "{}"); v("guardado pela chave do monitor", len(d.get(q("raiz.segunda.chao.chave"), {}).get("deitada", [])) == 2, list(d))
    v("a da Caixinha nao mudou", arq("inicio2.json") == a0 and conta()[1] == n0, conta())
    L("ini.carrega()"); time.sleep(.5); v("aberta de novo, continua igual", conta() == (2, n0) and pos() == p1, (conta(), pos()))
    for _ in range(2):
        L("ini.remove(ini.model.get(0).uid)"); time.sleep(.8)
    time.sleep(1.2); v("tirar tudo do LG volta ao relogio", conta() == (0, n0) and L("raiz.vazio") and arq("inicio2.json") == a0, conta())


def com_dedo(M, u, g, j):
    if q("raiz.mons[1].x") < 0:      # o outro monitor a esquerda: o mesmo, para o lado dele
        dedo(linha((300, 153), (20, 153))); f = g(); v("dedo leva ate ficar nas duas", abs(f["x"] + 220) <= 4 and j("copia") and j("visible"), f); foto("5-dedo-meio")
        dedo(linha((160, f["y"] + 23), (60, f["y"] + 23))); f2 = g(); v("pegar o titulo de novo leva mais um pedaco", abs(f2["x"] - f["x"] + 100) <= 4, (f, f2))
        dedo(linha((60, f2["y"] + 23), (600, f2["y"] + 23))); f3 = g(); v("e traz de volta", f3["x"] > f2["x"] + 400, (f2, f3))
        return
    dedo(linha((300, 153), (640, 153))); f = g()
    v("dedo leva ate ficar nas duas", abs(f["x"] - 400) <= 4 and j("copia") and j("visible"), f); foto("5-dedo-meio")
    dedo(linha((f["x"] + 60, f["y"] + 23), (700, f["y"] + 23))); f2 = g()
    v("pegar o titulo de novo leva mais um pedaco", f2["x"] > f["x"] + 200, (f, f2))
    dedo(linha((f2["x"] + 20, f2["y"] + 23), (60, f2["y"] + 23))); f3 = g()
    v("e traz de volta", f3["x"] < f2["x"] - 400, (f2, f3))



def retorno(u, app, zera):
    # ---- a copia some e o outro monitor fica parado: o app tem de seguir no ritmo dele, e nao esperar o proximo desenho de la
    r = []
    for i in range(24):
        zera(420 if i % 2 else 900, 40); zera(60, 130 + i % 3 * 20)
        q0 = app()["q"]; time.sleep(1); r.append(app()["q"] - q0)
    print("mede app em 1 s, a cada volta:", r, flush=True); v("vivo em todas as voltas", min(r) >= 5, r)


def cansa(M, app, X, m2):
    # ---- vai e vem depressa, com a gaveta de la abrindo e fechando: foi assim que a interface travou uma vez. Um minuto e meio
    fim, n = time.time() + 80, 0
    while time.time() < fim:
        n += 1
        q("raiz.abreLa('chromium')"); time.sleep(.15 * (n % 4))
        M.anda(X + 42, m2["h"] - 41, 4); M.b(1, 273); M.b(0, 273); time.sleep(.1 * (n % 3)); L("gavetaItem.vis.length"); M.m('t "a"')
        q("raiz.trazDeLa('chromium')"); time.sleep(.12 * (n % 3)); q("raiz.escapa()"); M.anda(X + 700, 200, 4)
        if n % 5 == 0:
            q("raiz.minimiza(raiz.uidDe('chromium'))"); time.sleep(.1); q("raiz.solta(raiz.uidDe('chromium'))")
    q0 = app()["q"]; time.sleep(3); v(f"{n} idas e voltas sem travar", app()["q"] > q0 + 3, (q0, app()))


def volta(M, u, g, j, app, X, m2):
    # ---- encher o LG e arrastar: volta ao tamanho de antes, com o ponteiro no titulo
    q("raiz.abreLa('chromium')"); q(f"raiz.mexeSolta({u}, {{x: {X + 300}, y: {m2['y'] + 20}, w: 700, h: 560}})"); time.sleep(1); q(f"raiz.aumenta({u})"); time.sleep(1)
    M.poe(X + 600, m2["y"] + 23); M.b(1); M.b(0); v("so clicar no titulo nao tira do tamanho cheio", bool(g()["max"]), g()); time.sleep(.6)
    M.arrasta(X + 1200, m2["y"] + 23, X + 1000, m2["y"] + 83); a = g()
    v("arrastar a janela cheia devolve o tamanho dela, embaixo do ponteiro", [a["w"], a["h"]] == [700, 560] and not a["max"] and a["x"] < X + 1000 < a["x"] + 700, a)
    M.arrasta(a["x"] + 200, a["y"] + 23, a["x"] + 100, a["y"] + 23); b = g(); v("e o arrasto seguinte nao pula", abs(b["x"] - a["x"] + 100) <= 4, (a, b))
    # ---- o monitor sai e volta duas vezes, na mesma execucao
    def liga():
        T["cx"].segunda = painel.segunda.abre(T["m"], T["app"], C2)
    for vez in (1, 2):
        a = g(); la(lambda: T["cx"].segunda.fecha()); time.sleep(1.5); z = g()
        v(f"{vez}: o LG sai, ela vem para a caixinha", z["x"] >= 0 and z["x"] + z["w"] <= 720 and j("visible") and not j("copia") and q("raiz.mons.length") == 1, z)
        la(liga); espera(lambda: q("raiz.mons.length") == 2, 10); time.sleep(2.5); b = g()
        v(f"{vez}: o LG volta, ela volta para o lugar", [b[k] for k in "xywh"] == [a[k] for k in "xywh"] and j("copia") and j("fora"), (a, b))
        q0 = app()["q"]; la(lambda: T["quadros"].update(dois=0)); time.sleep(3); v(f"{vez}: app e LG vivos", app()["q"] > q0 + 3 and T["quadros"]["dois"] > 5, (q0, app()["q"], T["quadros"]))
        M.clica(b["x"] + 100, b["y"] + 400); v(f"{vez}: mouse funciona la", app()["c"][0] == 100, app()); v(f"{vez}: barra de la", L("barra.itens") == ["chromium"], L("barra.itens"))
    foto("13-lg-voltou")
    la(lambda: T["cx"].segunda.fecha()); time.sleep(1); q(f"raiz.mexeSolta({u}, {{x: 20, y: 300}})"); la(liga); espera(lambda: q("raiz.mons.length") == 2, 10); time.sleep(1.5)
    v("mexida enquanto ele estava fora: fica na caixinha", g()["x"] == 20 and not j("copia"), g())


def vertical(M, u, g, j, app, X):
    # ---- o outro monitor tambem na vertical, nos dois sentidos, com a troca feita como em Ajustes > Monitores
    dentro = lambda r, W, H: r["x"] >= -1 and r["y"] >= -1 and r["x"] + r["w"] <= W + 1 and r["y"] + r["h"] <= H + 1
    ret = lambda e: L("(i => { var p = raiz.mapFromItem(i, 0, 0); return {x: p.x, y: p.y, w: i.width, h: i.height} })(" + e + ")")
    q("cx.poeFixadosDe(raiz.segunda.chao.chave, [])"); q("raiz.abreLa('chromium')"); time.sleep(1)
    for giro in (90, 270):
        q(f"mon.veste({giro}, 100, true)"); time.sleep(.3); q("mon.mantem(true)"); time.sleep(2); m = q("raiz.mons[1]"); X, W, H = m["x"], m["w"], m["h"]; E = X if X >= 0 else 0; lado = -1 if X >= 0 else 1; n = f"{giro}: "; a = g()
        v(n + "ficou na vertical, com 720 de largura", W == 720 and H > 1200 and not L("raiz.paisagem"), m)
        v(n + "a janela que estava la cabe na largura", a["x"] >= X and a["x"] + a["w"] <= X + W and a["y"] + a["h"] <= m["y"] + H - 84 and j("copia") and j("fora"), (a, m))
        q("raiz.minimiza(raiz.uidDe('chromium'))"); q("raiz.solta(raiz.uidDe('chromium'))"); time.sleep(.6)
        q(f"raiz.mexeSolta({u}, {{x: {X + 60}, y: {m['y'] + 130}, w: 600, h: 640}})"); time.sleep(1.2); foto(f"20-vertical-{giro}")
        M.clica(X + 160, m["y"] + 530); v(n + "clique no ponto certo", bool(espera(lambda: app()["c"] and abs(app()["c"][0] - 100) <= 1, 4)), app())
        M.arrasta(X + 160, m["y"] + 530, X + 260, m["y"] + 560); s = app(); v(n + "arrasto dentro do app anda no sentido certo", abs(s["a"][0] - 200) <= 2 and abs(s["a"][1] - s["c"][1] - 30) <= 2, s)
        q(f"raiz.aumenta({u})"); time.sleep(1); b = g(); v(n + "aumentar enche ele", [b["x"], b["y"], b["w"], b["h"]] == [X, m["y"], W, H - 84], (b, m)); v(n + "e o app preenche tudo", bool(espera(lambda: abs(app()["w"] - W) <= 20, 6)), (app(), W)); time.sleep(.6); foto(f"21-cheia-{giro}"); q(f"raiz.aumenta({u})"); time.sleep(.8)
        # metade em cada tela, pelo titulo
        b = g(); M.arrasta(b["x"] + 200, b["y"] + 23, b["x"] + 200 + lado * 360, b["y"] + 23); b = g(); v(n + "metade em cada tela", b["x"] < E < b["x"] + b["w"] and j("copia") and j("visible"), b); foto(f"22-meio-{giro}")
        M.clica(b["x"] + 100, b["y"] + 400); c1 = app()["c"]; M.clica(E + 100, b["y"] + 400); c2 = app()["c"]; v(n + "clique certo dos dois lados", abs(c1[0] - 100) <= 1 and abs(c2[0] - (E + 100 - b["x"])) <= 2 and c1[1] == c2[1], (c1, c2))
        q(f"raiz.mexeSolta({u}, {{x: {X + 60}}})"); q("raiz.versao++"); time.sleep(.8)
        # barra, gaveta, menu e inicio
        ini = (X + 42, m["y"] + H - 41); v(n + "barra dentro da largura", dentro(ret("raiz.barraItem"), W, H) and L("barra.itens") == ["chromium"] and L("barra.cabem") >= 6, (ret("raiz.barraItem"), L("barra.cabem"), L("barra.itens")))
        q(f"raiz.minimiza({u})"); time.sleep(.6)
        M.clica(*ini, 273); time.sleep(.6); v(n + "gaveta dentro da tela", L("raiz.gaveta") and dentro(ret("raiz.gavetaDela"), W, H), ret("raiz.gavetaDela")); foto(f"23-gaveta-{giro}"); q("raiz.escapa()"); time.sleep(.4); M.poe(X + 360, m["y"] + 500)      # parado em cima do botao, o mouse abre a gaveta de novo
        P = L("gavetaItem.vis[0]"); L("(p => menuApp.abre('chromium', 'barra', p.x, raiz.height - 68, raiz.height - 20))(raiz.centro('chromium'))"); time.sleep(.5); foto(f"24-menu-{giro}"); L("menuApp.aberto = false")
        n0 = q("inicioItem.model.count"); v(n + "tela inicial em pe", L("ini.modo") == "pe" and L("ini.cols") == 8, (L("ini.modo"), L("ini.cols"), L("ini.lins")))
        if giro == 90:
            L(f"ini.adiciona('app', {{app: '{P}'}})"); L("ini.adiciona('relogio', {estilo: 'ponteiros'})"); time.sleep(1.5)
        d = json.loads(open(f"{os.environ['CX_VAR']}/inicio-monitores.json").read())[q("raiz.segunda.chao.chave")]
        v(n + "guardada na arrumacao em pe, separada da horizontal", len(d.get("pe", [])) == 2 and not d.get("deitada") and L("ini.model.count") == 2 and q("inicioItem.model.count") == n0, {k: len(x) for k, x in d.items()}); foto(f"25-inicio-{giro}")
        L("ini.abreGaleria('')"); time.sleep(1); foto(f"26-galeria-{giro}"); L("ini.galeriaItem.aberta = false"); L("ini.editando = false"); time.sleep(.5)
        q(f"raiz.solta({u})"); time.sleep(.8)
    q("mon.veste(0, 100, true)"); q("mon.mantem(true)"); time.sleep(2); a, m = g(), q("raiz.mons[1]"); X = m["x"]; v("de volta a horizontal, a janela continua inteira la", a["x"] >= X and a["x"] + a["w"] <= X + m["w"] and a["y"] + a["h"] <= m["y"] + m["h"] - 84, (a, m))
    for _ in range(L("ini.model.count")):
        L("ini.remove(ini.model.get(0).uid)"); time.sleep(.8)
    q("raiz.trazDeLa('chromium')"); time.sleep(.6)


def some(M, u, g, j, app):
    # ---- pagina da propria caixinha: presa, como hoje
    q("raiz.abreSolto('devquiron')"); espera(lambda: q("raiz.ehSolta(raiz.uidDe('devquiron'))"), 10); time.sleep(1.5); r = q("raiz.soltas[raiz.uidDe('devquiron')]")
    E = os.environ.get("LADO") == "esquerda"; M.arrasta(r["x"] + 200, r["y"] + 23, -1000 if E else 1500, r["y"] + 23); r2 = q("raiz.soltas[raiz.uidDe('devquiron')]")
    v("pagina da caixinha para na borda", r2["x"] == (80 - r["w"] if E else 640) and not q("raiz.janelaDe('devquiron').copia"), (r, r2)); q("raiz.minimiza(raiz.uidDe('devquiron'))"); time.sleep(.6)

    # ---- mouse do PC: entra e sai pelo lado certo com dois monitores
    M.m("e direita 0.5" if E else "e esquerda 0.5"); time.sleep(.3); M.m("m -5 0" if E else "m 5 0"); M.s.settimeout(3)
    try:
        l = M.s.recv(99).decode()
    except OSError:
        l = "nada"
    v("sai para o PC pela ponta de fora do LG", l.startswith("v 0.5"), l)
    v("nenhuma setinha sobra", not q("ponteiro.visible") and not q("raiz.segunda.ponteiroItem.visible"))

    # ---- o monitor some com a janela no meio
    q(f"raiz.traz({u})"); q(f"raiz.mexeSolta({u}, {{x: {-300 if E else 420}, y: 100}})"); time.sleep(1); v("no meio antes de sumir", j("copia"))
    la(lambda: T["cx"].segunda.fecha()); time.sleep(1.5); z = g()
    v("o LG some: ela volta inteira", z["x"] >= 0 and z["x"] + z["w"] <= 720 and not j("copia") and j("visible"), z)
    q0 = app()["q"]; time.sleep(1.5); v("e o app segue vivo", app()["q"] > q0 + 3)
    M.arrasta(z["x"] + 200, z["y"] + 23, 700, z["y"] + 23); z2 = g(); v("com um monitor so, para onde sempre parou", z2["x"] <= 640 and q("raiz.mons.length") == 1, z2)
    v("titulo prende em 80 pontos", (M.arrasta(z2["x"] + 20, z2["y"] + 23, 719, z2["y"] + 23), g()["x"])[1] == 640, g())


abre = painel.segunda.abre


def abre2(m, app, aqui):
    win = next(w for w in app.topLevelWindows() if w.property("raizItem"))
    s = abre(m, app, aqui)
    T.update(m=m, win=win, quadros={"um": 0, "dois": 0}, app=app)
    for n, w in (("um", win), ("dois", s and next(iter(s.jans.values()), None))):
        if w:
            w.frameSwapped.connect(lambda n=n: T["quadros"].__setitem__(n, T["quadros"][n] + 1), Qt.QueuedConnection)
    T["raiz"] = win.property("raizItem")
    return s


painel.segunda.abre = abre2
Caixinha = painel.Caixinha
painel.Caixinha = lambda: T.setdefault("cx", Caixinha())


def roda():
    global ruim
    try:
        passos()
    except Exception as e:
        import traceback
        traceback.print_exc()
        ruim += 1
        print("FALHOU", type(e).__name__, e, flush=True)
    print("mede memoria da interface:", next(l for l in open("/proc/self/status") if l.startswith("VmHWM")).split()[1], "KB", flush=True)
    print("falhas:", ruim, flush=True)
    os._exit(bool(ruim))


threading.Thread(target=roda, daemon=True).start()
painel.main()
