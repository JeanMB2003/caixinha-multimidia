"""Base das paginas dos Ajustes: fazer fora da linha da tela e avisar quando ficou pronto."""
import threading

from PySide6.QtCore import QObject, Qt, Signal


class Fundo(QObject):
    # cada pagina declara o seu "mudou": se ele existir aqui tambem, o PySide derruba a interface
    _na_tela = Signal(object)

    def __init__(self, cx):
        super().__init__(cx)
        self.cx = cx
        self._na_tela.connect(lambda f: (f(), self.mudou.emit()), Qt.QueuedConnection)

    def fora(self, f, pronto=None, erro=""):
        """f() roda fora; pronto(resultado) roda na tela. erro: o que dizer se falhar."""
        def corre():
            try:
                r = f()
            except Exception as e:
                print(type(self).__name__, type(e).__name__, flush=True)
                if erro or type(e).__name__ == "Falha":
                    self.cx.aviso.emit(str(e) if type(e).__name__ == "Falha" else erro)
                self._na_tela.emit(lambda: None)
                return
            self._na_tela.emit(lambda: pronto(r) if pronto else None)
        threading.Thread(target=corre, daemon=True).start()
