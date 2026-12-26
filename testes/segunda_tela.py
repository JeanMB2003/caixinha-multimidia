#!/usr/bin/env python3
"""A segunda tela de verdade (partes/segunda.py) em dois monitores virtuais, sem a interface nem os aparelhos. Rodar no Linux com sway e PySide6:

    python3 testes/segunda_tela.py pasta-das-fotos [pasta-do-codigo]"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
C2 = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else AQUI + "/../ct/opt/caixinha2")
FOTOS = os.path.abspath(sys.argv[1])

if not os.environ.get("CX_DENTRO"):
    with tempfile.TemporaryDirectory(prefix="cxseg-") as t:
        with open(t + "/segunda-tela.json", "w") as f:
            json.dump({"ligada": True, "tenta": 1}, f)
        with open(t + "/sway", "w") as f:
            f.write("output HEADLESS-1 mode 1920x1080 position 0 0\noutput HEADLESS-2 mode 2560x1080 position 1920 0\ndefault_border none\nfocus_on_window_activation focus\n"
                    f"exec {sys.executable} -B {os.path.abspath(__file__)} {FOTOS} {C2} > {t}/log 2>&1; swaymsg exit\n".replace("exec ", "exec sh -c '", 1).replace("exit\n", "exit'\n"))
        amb = {k: v for k, v in os.environ.items() if k not in ("WAYLAND_DISPLAY", "DISPLAY", "SWAYSOCK")}
        amb.update(XDG_RUNTIME_DIR=t, WLR_BACKENDS="headless", WLR_HEADLESS_OUTPUTS="2", WLR_LIBINPUT_NO_DEVICES="1", WLR_RENDERER="pixman", LIBSEAT_BACKEND="noop", CX_DENTRO="1", CX_VAR=t,
                   LIBGL_ALWAYS_SOFTWARE="1", __EGL_VENDOR_LIBRARY_FILENAMES="/usr/share/glvnd/egl_vendor.d/50_mesa.json", QT_QPA_PLATFORM="wayland", QT_WAYLAND_DISABLE_WINDOWDECORATION="1")
        try:
            r = subprocess.run(["dbus-run-session", "sway", "-c", t + "/sway"], env=amb, timeout=40, capture_output=True, text=True)
        except subprocess.TimeoutExpired:
            r = None
        # de novo sem o sway, com dois monitores de mentira do proprio Qt: aqui, como na tela de verdade, quem decide o foco e a interface
        with open(t + "/telas.json", "w") as f:
            json.dump({"screens": [{"name": "HDMI3", "x": 0, "y": 0, "width": 1920, "height": 1080, "logicalDpi": 96, "logicalBaseDpi": 96, "dpr": 1},
                                   {"name": "DP2", "x": 1920, "y": 0, "width": 2560, "height": 1080, "logicalDpi": 96, "logicalBaseDpi": 96, "dpr": 1}]}, f)
        o = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), FOTOS, C2], env={**amb, "QT_QPA_PLATFORM": f"offscreen:configfile={t}/telas.json", "QT_QUICK_BACKEND": "software"},
                           timeout=25, capture_output=True, text=True)
        print(o.stdout + o.stderr[-900:])
        s = open(t + "/log").read() if os.path.exists(t + "/log") else "nao abriu " + (r.stderr[-600:] if r else "demorou")
        print(s)
        with open(t + "/segunda-tela.json") as f:
            ok = json.load(f) == {"ligada": True, "tenta": 0} and "falhas: 0" in s and "falhas: 0" in o.stdout
        sys.exit(not ok)

sys.path.insert(0, C2)
from PySide6.QtCore import Property, QEvent, QEventLoop, QObject, QTimer, Signal, Slot  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from ajustes import conjunto  # noqa: E402
from partes import segunda  # noqa: E402


def monta(telas, casa):
    return conjunto.monta([(*t, "", t[0]) for t in telas], casa)


class Mentira(QObject):
    mudou = Signal()

    def __init__(self, **d):
        super().__init__()
        self.d = d
    cores = Property("QVariantMap", lambda s: s.d.get("cores", {}), notify=mudou)
    c = Property("QVariantMap", lambda s: s.d.get("c", {}), notify=mudou)
    mesa = Property("QVariantMap", lambda s: s.d.get("mesa", {}), notify=mudou)
    # o que o PorCima.qml le: nada para mostrar por cima
    novo = Property("QVariantMap", lambda s: {}, notify=mudou)
    toque = Property("QVariantMap", lambda s: {"fase": ""}, notify=mudou)
    falta = Property(int, lambda s: 0, notify=mudou)
    identificando = Property(bool, lambda s: False, notify=mudou)

    @Slot(str)
    def poeCima(self, porta):
        pass
    aberto = Property(bool, lambda s: s.d.get("aberto", False), notify=mudou)


def espera(ms):
    e = QEventLoop()
    QTimer.singleShot(ms, e.quit)
    e.exec()


ruim = 0


def v(n, ok, x=""):
    global ruim
    ruim += not ok
    print("ok    " if ok else "FALHOU", n, x, flush=True)


app = QGuiApplication(sys.argv[:1])
segunda.FIRME = 6000
m = QQmlApplicationEngine()
avisos = []
m.warnings.connect(lambda l: avisos.extend(x.toString() for x in l))
mon = Mentira(mesa={"principal": "", "mons": []})
cx, est, ds = Mentira(cores={"papel": ""}), Mentira(c={"papel": os.environ.get("CX_PAPEL", "azul")}), Mentira()
for n, o in (("cx", cx), ("est", est), ("descansa", ds)):
    m.rootContext().setContextProperty(n, o)
m.loadData(b'''import QtQuick
import QtQuick.Window
import QtWayland.Compositor
WaylandCompositor { id: comp; socketName: "cxseg"
    WaylandOutput { sizeFollowsWindow: true; window: Window { property Item raizItem: raiz; visible: true; visibility: Window.FullScreen; color: "darkred"
        Item { id: raiz; property int densidade: 2; property QtObject segunda: null; property var mons: [] }
        Rectangle { width: 200; height: 200; NumberAnimation on x { from: 0; to: 900; duration: 1000; loops: -1 } } } } }''')
principal = next(w for w in app.topLevelWindows() if w.property("raizItem"))
telas = sorted(app.screens(), key=lambda t: t.name() != principal.screen().name())
m.rootContext().setContextProperty("mon", mon)
mon.d["mesa"] = monta([(t.name(), t.size().width(), t.size().height()) for t in telas], (720, 1280, 270))
mon.mudou.emit()


# aqui so se confere a janela do monitor: sem a barra e o inicio dela, que precisam da interface inteira (duas_telas.sh)
Q = tempfile.mkdtemp()
shutil.copytree(C2 + "/qml", Q + "/qml")
shutil.copytree(C2 + "/papel", Q + "/papel")
with open(Q + "/qml/monitores/Area.qml", "w") as f:
    f.write("import QtQuick\nItem { property var casa; property var eu; readonly property bool vazio: true; readonly property Item ponteiroItem: null }")


def comeca():
    global s
    s = segunda.abre(m, app, Q)
    QTimer.singleShot(4000, confere)


def foto(n):
    if app.platformName() == "offscreen":
        return
    subprocess.run(["grim", f"{FOTOS}/{n}.png"], check=False)


def confere():
    j = s and next(iter(s.jans.values()), None)
    v("abriu", bool(j))
    if j:
        v("cada janela no seu monitor", j.screen().name() != principal.screen().name(), (principal.screen().name(), j.screen().name()))
        v("tamanho do ultrawide", (j.width(), j.height()) == (2560, 1080), (j.width(), j.height()))
        v("a principal sabe dela", principal.property("raizItem").property("segunda") is not None)
        v("a principal continua sendo a primeira da lista", app.topLevelWindows()[0] is principal)
        if app.platformName() == "offscreen":      # no sway quem escolhe o foco e ele, e nao a interface
            v("o teclado fica na principal", app.focusWindow() is principal, app.focusWindow())
    foto("normal")
    ds.d["aberto"] = True
    ds.mudou.emit()
    QTimer.singleShot(1500, lambda: (foto("descanso"), QTimer.singleShot(1500, fim)))


def fim():
    if s and s.jans:
        s.fecha()
        s.fecha()
        v("e esquece quando fecha", principal.property("raizItem").property("segunda") is None)
        v("fechar so a segunda nao fecha a principal", principal.isVisible())
        antes, vezes = len(app.allWindows()), []
        for _ in range(6):      # o monitor sai e volta: abre de novo no mesmo processo, e nada fica para tras
            x = segunda.abre(m, app, Q)
            espera(250); vezes.append(bool(x.jans and next(iter(x.jans.values())).isVisible())); x.fecha(); x.deleteLater(); del x; app.sendPostedEvents(None, QEvent.DeferredDelete); espera(150)      # dentro deste laco o Qt nao apaga sozinho
        v("abre de novo quantas vezes for", all(vezes), vezes)
        v("nenhuma janela antiga sobra", len(app.allWindows()) <= antes, (antes, len(app.allWindows())))
    v("sem avisos do QML", not avisos, avisos[:4])
    print("falhas:", ruim, flush=True)
    app.quit()


QTimer.singleShot(1500, comeca)
app.exec()
shutil.rmtree(Q)
