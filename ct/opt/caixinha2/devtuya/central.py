"""Os aparelhos da Casa. So repassa: quem fala com eles e guarda as chaves e o motor (/opt/dispositivos/motor.py).
meu: o cadastro em andamento comecou nesta tela. O motor nao sabe quem pediu, e comecar outro cancela o primeiro: a tela confere antes."""
import json
import os
import socket
import threading
import time

import casa_local as cl
from PySide6.QtCore import Property, QObject, Qt, Signal, Slot

SOQUETE = os.environ.get("DISP_SOQUETE", "/run/dispositivos/motor.sock")


def desenho(texto):
    """O QR em linhas de 0 e 1, para a tela pintar."""
    if not texto:
        return []
    import qrcode
    q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(texto); q.make(fit=True)
    return ["".join("1" if c else "0" for c in ln) for ln in q.get_matrix()]


class DevTuya(QObject):
    mudou = Signal()
    _na_tela = Signal(object)

    def __init__(self, cx):
        super().__init__(cx)
        self._v, self._liga, self._s, self._qr = {}, False, None, ("", [])
        self._meu, self._andou, self._alheio = False, False, ""      # _andou: o cadastro daqui ja apareceu no motor; _alheio: erro do cadastro de outro lugar
        self._na_tela.connect(self._chega, Qt.QueuedConnection)
        self._acorda = threading.Event()
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        self._acorda.wait()      # nada acontece antes de o app ser aberto pela primeira vez
        while True:
            try:
                with socket.socket(socket.AF_UNIX) as s:
                    s.settimeout(5); s.connect(SOQUETE); s.settimeout(None)
                    self._s = s
                    with s.makefile(encoding="utf8") as f:
                        for ln in f:
                            self._na_tela.emit(json.loads(ln).get("estado"))
            except (OSError, ValueError):
                pass
            self._s = None
            self._na_tela.emit(None)
            time.sleep(3)

    def _chega(self, e):
        if e is None:
            if not self._liga and self._v.get("caiu"):
                return
            # o que se sabia fica, mas nada responde: nao mostrar como se estivesse vivo
            self._liga, self._meu, self._v = False, False, {"caiu": True, "meus": [{**a, "ligado": False, "texto": "Não respondeu"} for a in self._v.get("meus") or []]}
        else:
            t = e.pop("qr", "")
            self._de_quem(e)
            for a in e.get("meus") or []:
                a["pergunta"] = cl.pergunta(a)      # portao: a tela pede o segundo toque
            if t != self._qr[0]:
                self._qr = (t, desenho(t))
            self._liga, self._v = True, e
        self.mudou.emit()

    def _de_quem(self, e):
        if e.get("fase"):
            self._andou = self._meu
        else:
            if self._v.get("fase") and not self._meu:
                self._alheio = e.get("erro") or ""
            if self._andou or e.get("erro"):
                self._meu = self._andou = False
        if e.get("erro") and e["erro"] == self._alheio:      # o codigo que recusaram foi o de outra pessoa
            e["erro"] = ""
        elif not e.get("erro"):
            self._alheio = ""

    @Slot()
    def abre(self):
        self._acorda.set()

    @Slot(str, "QVariantMap")
    def faz(self, o, m):
        s = self._s
        if o == "qr":
            self._meu, self._andou, self._alheio = True, False, ""
            self.mudou.emit()
        try:
            s.sendall((json.dumps({**m, "faz": o}, ensure_ascii=False) + "\n").encode())
        except (OSError, AttributeError):
            pass

    v = Property("QVariantMap", lambda s: s._v, notify=mudou)
    qr = Property("QVariantList", lambda s: s._qr[1], notify=mudou)
    meu = Property(bool, lambda s: s._meu, notify=mudou)
    ligado = Property(bool, lambda s: s._liga, notify=mudou)
