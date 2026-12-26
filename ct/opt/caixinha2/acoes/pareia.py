"""Codigos que aparecem na tela: Home Assistant, app do Windows e Bluetooth pedindo para conectar.
Tambem percebe quando o servico caixinha-bt reiniciou, para mandar a faixa de novo."""
import json
import threading
import time
import urllib.request

from PySide6.QtCore import Property, QObject, Qt, Signal, Slot

from acoes.midia import API, manda


class Pareia(QObject):
    mudou = Signal()
    _na_tela = Signal(object)

    def __init__(self, cx, midia):
        super().__init__(cx)
        self._p, self.midia = {}, midia
        self._na_tela.connect(self._chega, Qt.QueuedConnection)
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        while True:
            try:
                with urllib.request.urlopen(API + "/estado", timeout=4) as r:
                    d = json.load(r)
                self._na_tela.emit((d.get("pin") or {}, d.get("tem_tocando") is False))
            except (OSError, ValueError):
                pass
            time.sleep(2)

    def _chega(self, x):
        pin, perdeu = x
        if perdeu:
            self.midia.de_novo()
        if pin != self._p:
            self._p = pin
            self.mudou.emit()

    @Slot(bool)
    def responde(self, sim):
        manda("pin", "aceitar" if sim else "recusar")
        self._p = {}
        self.mudou.emit()

    @Slot()
    def linkCasa(self):
        """Mostra um link novo, para o app do Windows que so quer a Casa e as cameras."""
        manda("casa_link")

    @Slot()
    def fechaLink(self):
        """Fechou: o link deixa de valer."""
        manda("casa_link", "fim")
        self._p = {}
        self.mudou.emit()

    pedido = Property("QVariantMap", lambda s: s._p, notify=mudou)
