"""A chave do SSH (Ajustes > Recursos especiais). Quem recusa, tira as chaves e encerra as ligacoes e o ssh_pc.py do caixinha-bt; aqui so se pede, na propria caixinha."""
import sys

from PySide6.QtCore import Property, Signal, Slot

from ajustes.fundo import Fundo


def pc():
    if "/opt/caixinha-bt" not in sys.path:
        sys.path.append("/opt/caixinha-bt")
    import ssh_pc
    return ssh_pc


class Ssh(Fundo):
    mudou = Signal()

    def __init__(self, cx):
        super().__init__(cx)
        self._e, self._lendo = {"tem": False, "bloqueado": False, "outras": False, "uso": [], "indo": False}, False

    def _novo(self, d):
        self._lendo = False
        self._e = {**self._e, **d}

    @Slot()
    def le(self):
        if self._lendo or self._e["indo"]:
            return
        self._lendo = True

        def f():
            try:
                m = pc()
                return m.situacao() if hasattr(m, "situacao") else {"tem": False}      # caixinha-bt antigo
            except (OSError, ImportError):
                return {}
        self.fora(f, lambda d: self._novo({} if self._e["indo"] else d))

    @Slot(bool)
    def bloqueia(self, sim):
        if self._e["indo"] or not self._e["tem"]:
            return
        self._e = {**self._e, "indo": True}
        self.mudou.emit()

        def f():
            try:
                ok = pc().bloqueia(sim)
            except OSError:
                ok = False
            try:
                return ok, pc().situacao()
            except OSError:
                return ok, {}

        def pronto(r):
            self._novo({**r[1], "indo": False})
            self.cx.aviso.emit(("SSH bloqueado" if sim else "SSH liberado") if r[0] else "Não consegui encerrar uma ligação SSH" if r[1].get("bloqueado") else "Não consegui mudar o SSH")
        self.fora(f, pronto)

    e = Property("QVariantMap", lambda s: s._e, notify=mudou)
