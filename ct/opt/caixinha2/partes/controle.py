"""Soquete local /run/som/caixinha2.sock: comandos de teste e do app do PC."""
from PySide6.QtCore import QObject
from PySide6.QtNetwork import QLocalServer

from partes.arquivos import RUN


class Controle(QObject):
    """Soquete local (so o usuario som): foto da tela, fluidez e abrir apps. Serve para testar e para o app do PC.
    Quem responde e o QML: Python nunca entra na linha que desenha (travava tudo)."""
    def __init__(self, cx):
        super().__init__()
        self.cx, self.espera = cx, []
        cx.resposta.connect(self._responde)
        self.srv = QLocalServer(self)
        self.srv.setSocketOptions(QLocalServer.UserAccessOption)
        QLocalServer.removeServer(f"{RUN}/caixinha2.sock")
        self.srv.newConnection.connect(self._novo)
        self.srv.listen(f"{RUN}/caixinha2.sock")

    def _novo(self):
        s = self.srv.nextPendingConnection()
        s.readyRead.connect(lambda: self._pede(s))

    def _pede(self, s):
        c, _, a = bytes(s.readAll()).decode().strip().partition(" ")
        if c == "acoes":
            self._manda(s, " ".join(self.cx.acoes.nomes()))
        elif c == "faz":       # a mesma lista dos botoes, teclas e do Quíron
            n, _, v = a.partition(" ")
            self._manda(s, self.cx.acoes.faz(n, v))
        elif c in ("foto", "fps"):
            self.espera.append(s)
            self.cx.comando.emit(c, a)
        else:
            self.cx.comando.emit(c, a)
            self._manda(s, "ok")

    def _responde(self, r):
        if self.espera:
            self._manda(self.espera.pop(0), r)

    @staticmethod
    def _manda(s, r):
        s.write(((r if isinstance(r, str) else "") + "\n").encode()); s.flush(); s.disconnectFromServer()
