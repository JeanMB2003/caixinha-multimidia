"""App Tuya Local. So repassa: quem fala com os aparelhos e guarda as chaves e o motor (/opt/dispositivos/motor.py)."""
import json
import os
import socket
import threading
import time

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
            self._liga, self._v = False, {"caiu": True}
        else:
            t = e.pop("qr", "")
            if t != self._qr[0]:
                self._qr = (t, desenho(t))
            self._liga, self._v = True, e
        self.mudou.emit()

    @Slot()
    def abre(self):
        self._acorda.set()

    @Slot(str, "QVariantMap")
    def faz(self, o, m):
        s = self._s
        try:
            s.sendall((json.dumps({**m, "faz": o}, ensure_ascii=False) + "\n").encode())
        except (OSError, AttributeError):
            pass

    v = Property("QVariantMap", lambda s: s._v, notify=mudou)
    qr = Property("QVariantList", lambda s: s._qr[1], notify=mudou)
    ligado = Property(bool, lambda s: s._liga, notify=mudou)
