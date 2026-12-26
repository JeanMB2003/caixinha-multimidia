"""Os outros monitores: uma janela (Segunda.qml) para cada tela que o sistema mostra, alem da principal. Quem os acende e o sobe.sh (ajustes/modo_tela.py) ou o vivo.py."""
import os

from PySide6.QtCore import QObject, QTimer
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtQuick import QQuickWindow  # noqa: F401  (sem isto a janela chega como QObject, sem setScreen)

from ajustes import modo_tela

FIRME = 90000      # ms no ar sem cair: so ai a tentativa conta como boa


class Outras(QObject):
    """A lista de janelas, uma por monitor. confere() acerta: abre a que falta e fecha a que sobra."""

    def __init__(self, motor, app, principal, qml):
        super().__init__(app)
        self.motor, self.app, self.principal, self.qml = motor, app, principal, qml
        self.jans = {}      # nome da tela -> janela
        app.screenRemoved.connect(lambda s: self.fecha(s.name()))
        # o teclado continua na tela da caixinha, mesmo que o sistema de o foco a janela que acabou de abrir
        app.focusWindowChanged.connect(lambda w: principal.requestActivate() if w is not None and any(w is j for j in self.jans.values()) else None)
        QTimer.singleShot(FIRME, self, modo_tela.segunda_firme)

    def confere(self):
        if not modo_tela.segunda().get("ligada"):
            return self.fecha()
        dela = self.principal.screen().name()      # nunca duas janelas no mesmo monitor: o eglfs derruba a interface
        aqui = [s for s in self.app.screens() if s.name() != dela]
        if not aqui:
            print("segunda tela: nenhum outro monitor respondeu", flush=True)
        for n in set(self.jans) - {s.name() for s in aqui}:
            self.fecha(n)
        for s in aqui:
            if s.name() not in self.jans:
                self.abre(s)
        self.principal.requestActivate()

    def abre(self, s):
        c = QQmlComponent(self.motor, self.qml, self)
        j = c.create(QQmlEngine.contextForObject(self.principal.property("raizItem")))      # enxerga o mesmo "raiz" do Main.qml
        if j is None:
            print("segunda tela:", c.errorString()[:400], flush=True)
            return
        self.jans[s.name()] = j
        j.setScreen(s)
        j.setGeometry(s.geometry())
        j.showFullScreen()
        print("segunda tela:", s.name(), s.size().width(), "x", s.size().height(), flush=True)

    def fecha(self, nome=None):
        for n in [nome] if nome else list(self.jans):
            j = self.jans.pop(n, None)
            if j:
                j.close()
                j.deleteLater()      # so fechada ela ainda segura as ultimas imagens dos apps, e eles param esperando


def abre(motor, app, aqui):
    """Um erro aqui nao pode levar a tela principal junto."""
    try:
        principal = next(w for w in app.topLevelWindows() if w.property("raizItem"))
        o = Outras(motor, app, principal, os.path.join(aqui, "qml", "monitores", "Segunda.qml"))
        o.confere()
        return o
    except Exception as e:
        print("segunda tela:", type(e).__name__, e, flush=True)
        return None
