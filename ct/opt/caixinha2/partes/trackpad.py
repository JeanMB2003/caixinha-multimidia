"""App Trackpad: o dedo na tela vira o mouse que ja existe, o que vem do PC (entrada2.sock, classe Entrada do nativo.cpp).

Uma setinha so. Fala as mesmas linhas do app do Windows, mas anda com o "a" (lugar) e nao com o "m" (quanto andou): o "m" na borda
devolveria o mouse para o PC, se ele estivesse aqui ao mesmo tempo."""
from PySide6.QtCore import QObject, Slot
from PySide6.QtNetwork import QLocalSocket

from partes.arquivos import RUN

RODA = 2.2      # um ponto do dedo na roda; 120 = um dente
PASSO = 12      # menos que isto o QtWayland arredonda para zero


class Trackpad(QObject):
    def __init__(self, cx, app):
        super().__init__(cx)
        self.app = app
        self.win = None
        self.fila = []
        self.espera = False      # uma linha por vez: a proxima parte de onde a setinha ficou de verdade
        self.sobra = [0.0, 0.0]
        self.apertados = set()
        self.s = QLocalSocket(self)
        self.s.connected.connect(self._vai)
        self.s.readyRead.connect(self._leu)
        self.s.disconnected.connect(self._caiu)

    def _caiu(self):
        self.fila, self.espera = [], False
        self.apertados.clear()

    def _leu(self):
        for r in bytes(self.s.readAll()).split(b"\n"):
            if r == b"p":
                self.espera = False
        self._vai()

    def _onde(self, dx, dy):
        if self.win is None:
            self.win = next((w for w in self.app.topLevelWindows() if w.property("raizItem")), None)
            if self.win is None:
                return None
        r, p = self.win.property("raizItem"), self.win.property("ponteiroItem")
        return f"a {(p.x() + dx) / r.width():.8f} {(p.y() + dy) / r.height():.8f}"

    def _poe(self, op):
        self.fila.append(op)
        if self.s.state() == QLocalSocket.LocalSocketState.UnconnectedState:
            self.s.connectToServer(f"{RUN}/entrada2.sock")
        self._vai()

    def _vai(self):
        if self.espera or not self.fila or self.s.state() != QLocalSocket.LocalSocketState.ConnectedState:
            return
        op = self.fila.pop(0)
        linha = self._onde(op[1], op[2]) if op[0] == "m" else " ".join(str(x) for x in op)
        if linha:
            self.espera = True
            self.s.write(f"{linha}\np\n".encode())
            self.s.flush()

    @Slot()
    def abre(self):
        self._poe(["m", 0.0, 0.0] if self._ja() else ["a", .5, .5])

    def _ja(self):
        """A setinha ja andou alguma vez? O desenho dela nasce em 0,0, e o lugar de verdade so aparece depois."""
        self._onde(0, 0)
        p = self.win and self.win.property("ponteiroItem")
        return bool(p and (p.x() or p.y()))

    @Slot(float, float)
    def anda(self, dx, dy):
        if self.fila and self.fila[-1][0] == "m":
            self.fila[-1][1] += dx
            self.fila[-1][2] += dy
        else:
            self._poe(["m", dx, dy])

    @Slot(int, bool)
    def botao(self, b, on):
        (self.apertados.add if on else self.apertados.discard)(b)
        self._poe(["b", b, int(on)])

    @Slot(float, float)
    def rola(self, dx, dy):
        """O conteudo acompanha o dedo, como no Windows."""
        v = []
        for i, d in enumerate((dy, dx)):
            self.sobra[i] -= d * RODA
            n = int(self.sobra[i] / PASSO) * PASSO
            self.sobra[i] -= n
            v.append(n)
        if any(v):
            self._poe(["r", *v])

    @Slot()
    def larga(self):
        """Fechou no meio de um gesto: nada fica apertado."""
        self.sobra = [0.0, 0.0]
        for b in list(self.apertados):
            self.botao(b, False)
