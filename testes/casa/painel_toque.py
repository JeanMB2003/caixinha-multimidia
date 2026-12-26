"""So para a prova: a interface de verdade, mais um ouvido que da toques a janela ("x y" no arquivo toque), porque a tela virtual nao tem mouse."""
import os, runpy, sys
from PySide6.QtCore import QEvent, QPointF, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QMouseEvent
P, A = sys.argv[1], sys.argv[2]
def olha():
    if not os.path.exists(A): return
    with open(A) as f: x, y = map(float, f.read().split())
    os.remove(A); p = QPointF(x, y)
    w = next((w for w in QGuiApplication.topLevelWindows() if w.isVisible() and w.height() > 1000 and w.title() != "" or w.isActive()), None) or max(QGuiApplication.topLevelWindows(), key=lambda w: w.isVisible() * w.height())
    def vai(t, b): QGuiApplication.sendEvent(w, QMouseEvent(t, p, p, Qt.LeftButton, b, Qt.NoModifier))
    vai(QEvent.MouseButtonPress, Qt.LeftButton); QTimer.singleShot(150, lambda: vai(QEvent.MouseButtonRelease, Qt.NoButton))      # solta depois, como um dedo: dentro de lista que rola, junto nao vale
    print("toque", x, y, w.title(), w.width(), w.height(), [(j.title(), j.isVisible(), j.width(), j.height()) for j in QGuiApplication.topLevelWindows()], flush=True)
def relogio():
    if QGuiApplication.instance(): relogio.t = QTimer(); relogio.t.timeout.connect(olha); relogio.t.start(100)
def com(f):
    def roda(*a, **k): relogio(); return f(*a, **k)
    return roda
import types
class Monitor:      # de mentira: a prova nunca muda o brilho do monitor de verdade
    v = 70
    def consulta(s, f): f(s.v)
    def define(s, v): s.v = v
sys.modules["brilho"] = types.ModuleType("brilho"); sys.modules["brilho"].Brilho = Monitor
from PySide6 import QtWidgets
for c in (QGuiApplication, QtWidgets.QApplication): c.exec = staticmethod(com(c.exec))
sys.argv = [P]; sys.path.insert(0, os.path.dirname(P)); runpy.run_path(P, run_name="__main__")
