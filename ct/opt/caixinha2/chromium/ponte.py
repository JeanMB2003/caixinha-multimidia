"""Liga o Chromium a tela: a extensao "Caixinha" (em /usr/share/chromium/extensions) conversa por um soquete local.
Cada mensagem e um JSON por linha. Quem quiser ouvir um assunto usa ouve("baixa", funcao)."""
import json
import os
import socket
import threading

from PySide6.QtCore import QObject, Qt, Signal

from partes.arquivos import RUN


class Navegador(QObject):
    mudou = Signal()             # abriu ou fechou
    _na_tela = Signal(object)

    def __init__(self, cx):
        super().__init__(cx)
        self._c, self._ouvem = None, {}
        self._na_tela.connect(lambda f: f(), Qt.QueuedConnection)
        self._p = os.path.join(RUN, "navegador.sock")
        threading.Thread(target=self._serve, daemon=True).start()

    def ouve(self, assunto, f):
        self._ouvem.setdefault(assunto, []).append(f)

    @property
    def ligado(self):
        return self._c is not None

    def manda(self, f, **k):
        """True se o navegador esta aberto e recebeu."""
        c = self._c
        if not c:
            return False
        try:
            c.sendall((json.dumps({"f": f, **k}) + "\n").encode())
            return True
        except OSError:
            return False

    def _serve(self):
        try:
            os.unlink(self._p)
        except OSError:
            pass
        s = socket.socket(socket.AF_UNIX)
        try:
            s.bind(self._p)
        except OSError as e:
            return print("navegador:", e, flush=True)
        os.chmod(self._p, 0o600)
        s.listen(4)
        while True:
            c, _ = s.accept()
            threading.Thread(target=self._le, args=(c,), daemon=True).start()

    def _le(self, c):
        self._na_tela.emit(lambda: self._troca(c))
        try:
            for l in c.makefile("rb"):
                try:
                    m = json.loads(l)
                except ValueError:
                    continue
                self._na_tela.emit(lambda m=m: [f(m) for f in self._ouvem.get(m.get("t"), [])])
        except OSError:
            pass
        self._na_tela.emit(lambda: self._troca(None) if self._c is c else None)
        c.close()

    def _troca(self, c):
        self._c = c
        self.mudou.emit()
