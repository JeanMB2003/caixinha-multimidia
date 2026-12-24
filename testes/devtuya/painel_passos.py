"""So para a prova: a interface de verdade, mais um roteiro que abre telas, toca pelo texto e fotografa. As cameras da casa nao sao carregadas."""
import json, os, runpy, socket, sys, threading, time, traceback
O, V, M = os.environ["CXO"], os.environ["CXV"], os.environ["CXM"]; P = O + "/caixinha2/painel.py"; sys.path[:0] = [O + "/caixinha2", O + "/multimidia"]
from PySide6 import QtQuick, QtWidgets  # QtQuick: sem ele as janelas vem sem contentItem
from PySide6.QtCore import QEvent, QPointF, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QMouseEvent
from nucleo import frigate
frigate.Cameras.carrega = staticmethod(lambda *a, **k: None)
saida = open(V + "/passos.txt", "w", buffering=1)


class Roda:
    dv = win = None
    marca = staticmethod(lambda x: x.property("telas") is not None and x.property("pagina") is not None and x.property("dentro") is not True)      # como achar a pagina do app

    def todos(s, x):
        yield x
        for y in x.childItems(): yield from s.todos(y)

    def acha(s):
        for w in QGuiApplication.topLevelWindows():
            if hasattr(w, "contentItem"):
                for x in s.todos(w.contentItem()):
                    if s.marca(x): s.dv, s.win = x, w; return True
        return False

    def vistos(s): return [x for x in s.todos(s.dv) if x.isVisible() and x.width() > 0]

    def textos(s): return [str(x.property("text")) for x in s.vistos() if x.property("text")]

    def dedo(s, t, p, b): QGuiApplication.sendEvent(s.win, QMouseEvent(t, p, p, Qt.LeftButton, b, Qt.NoModifier))

    def mostra(s, x):
        """Rola ate o item aparecer, como a pessoa faria."""
        f = x.parentItem()
        while f and f.property("contentHeight") is None: f = f.parentItem()
        if not f: return
        y = x.mapToItem(f, QPointF(0, 0)).y(); fim = f.height() - x.height() - 20
        if y < 0 or y > fim: f.setProperty("contentY", max(0, min(f.property("contentHeight") - f.height(), f.property("contentY") + (y - 20 if y < 0 else y - fim))))

    def clica(s, x, fx=.5, fy=.5, segura=False):
        s.mostra(x)
        p = x.mapToScene(QPointF(x.width() * fx, x.height() * fy)); s.dedo(QEvent.MouseButtonPress, p, Qt.LeftButton)
        if not segura: s.dedo(QEvent.MouseButtonRelease, p, Qt.NoButton)
        return p

    def item(s, t, n=0):
        a = [x for x in s.vistos() if str(x.property("text") or "") == t]
        if len(a) <= n: s.v("achar '%s'" % t, False, " | ".join(s.textos())); return None
        return a[n]

    def toca(s, t, n=0):
        x = s.item(t, n)
        if x: s.clica(x)

    def escuta(s):
        """A lista do que a tela pede ao motor daqui em diante."""
        from PySide6.QtCore import QObject
        dt = next(x for x in frigate.Cameras._ouvintes[0].__self__.findChildren(QObject) if type(x).__name__ == "DevTuya"); de, l = dt._s, []
        dt._s = type("Escuta", (), {"sendall": lambda _, b: (l.append(b.decode()), de.sendall(b))})(); return l

    def teclado(s):
        """Abre o teclado da tela, que na copia de teste vem desligado nos Ajustes."""
        x = s.dv
        while x and x.property("teclado") is None: x = x.parentItem()
        s.v("abre o teclado", x is not None); x and x.setProperty("teclado", True)

    def v(s, n, ok, x=""): saida.write(("ok     " if ok else "FALHOU ") + n + ("" if ok else "  <<< " + str(x)[:300]) + "\n")

    def foto(s, n): s.win.grabWindow().save(f"{V}/fotos/{n}.png")

    def tela(s, t): s.v("tela " + t, s.dv.property("tela") == t, s.dv.property("tela"))

    def tem(s, t): a = " | ".join(s.textos()); s.v("mostra '%s'" % t, t in a, a)

    def ap(s, a, o="x", **k):
        c = socket.create_connection(("127.0.0.1", 47700), 3); c.sendall(json.dumps(dict(ap=a, o=o, **k)).encode()); r = json.loads(c.recv(1 << 16)); c.close(); return r

    def escreve(s, i, t):
        c = [x for x in s.vistos() if x.property("maximo") is not None and x.property("dica") is not None]
        if len(c) <= i: return s.v("campo %d" % i, False, len(c))
        c[i].setProperty("texto", t)


r = Roda()
def abre():
    for _ in range(80):
        try:
            s = socket.socket(socket.AF_UNIX); s.connect(os.environ["XDG_RUNTIME_DIR"] + "/caixinha2.sock"); time.sleep(3); s.sendall(b"faz abrir " + g.get("APP", "devtuya").encode()); s.settimeout(5); saida.write("abrir: %s\n" % s.recv(200)); return
        except OSError: time.sleep(.3)
g = {}; exec(compile(open(sys.argv[1]).read(), sys.argv[1], "exec"), g)
if "MARCA" in g: r.marca = g["MARCA"]
def anda():
    try:
        if anda.p is None:
            if not r.acha():
                anda.n += 1
                if anda.n > 90: saida.write("nao achei a pagina: %s\n" % [(type(w).__name__, w.title(), w.isVisible(), w.width(), w.height()) for w in QGuiApplication.topLevelWindows()]); return open(V + "/fim", "w").close()
                return anda.t.start(300)
            anda.p = g["passos"](r)
        anda.t.start(int(1000 * (next(anda.p) or .5)))
    except StopIteration: open(V + "/fim", "w").close()
    except Exception: saida.write(traceback.format_exc()); open(V + "/fim", "w").close()
anda.p = None; anda.n = 0
def com(f):
    def roda(*a, **k):
        threading.Thread(target=abre, daemon=True).start(); anda.t = QTimer(); anda.t.setSingleShot(True); anda.t.timeout.connect(anda); anda.t.start(1000); return f(*a, **k)
    return roda
for c in (QGuiApplication, QtWidgets.QApplication): c.exec = staticmethod(com(c.exec))
sys.argv = [P]; runpy.run_path(P, run_name="__main__")
