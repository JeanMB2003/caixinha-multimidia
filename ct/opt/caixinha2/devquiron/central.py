"""App Quíron. So repassa: quem ouve, pensa e age e o servico /opt/quiron/servico.py. Se ele cair, a tela segue."""
import json
import os
import socket
import threading
import time

from PySide6.QtCore import Property, QObject, Qt, Signal, Slot

SOQUETE = os.environ.get("QUIRON_SOQUETE", "/run/quiron/quiron.sock")


class DevQuiron(QObject):
    mudou = Signal()
    _na_tela = Signal(object)

    def __init__(self, cx):
        super().__init__(cx)
        self._v, self._liga, self._s, self._aberto, self._olham = {}, False, None, threading.Event(), 0
        self._na_tela.connect(self._chega, Qt.QueuedConnection)
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        while True:
            self._aberto.wait()      # com o app fechado nao fica ligado: o servico so olha as pecas quando alguem quer ver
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
            time.sleep(1 if not self._aberto.is_set() else 3)

    def _chega(self, e):
        self._liga, self._v = e is not None, e or {"caiu": True}
        self.mudou.emit()

    @Slot(bool)
    def abre(self, sim):
        self._olham = max(0, self._olham + (1 if sim else -1))      # o app dele e os Ajustes podem estar abertos juntos
        if self._olham:
            return self._aberto.set()
        self._aberto.clear()
        try:
            self._s.shutdown(socket.SHUT_RDWR)
        except (OSError, AttributeError):
            pass

    @Slot(str, bool, bool, result=bool)
    def pede(self, texto, ensaio, fala):
        return self._manda({"faz": "pede", "texto": texto, "ensaio": ensaio, "voz": "toca" if fala else "gera"})

    @Slot(str, str, result=bool)
    def escreve(self, campo, texto):
        """Quem a IA e: guarda um dos campos (nome, jeito, faz, regras)."""
        return self._manda({"faz": "quem", "quem": {campo: texto}})

    @Slot(result=bool)
    def apagaTropecos(self):
        return self._manda({"faz": "apaga_tropecos"})

    @Slot(result=bool)
    def limpa(self):
        return self._manda({"faz": "limpa"})

    @Slot(result=bool)
    def dita(self):
        """Ouve o microfone e escreve em v.ditado; nao abre a faixa da voz."""
        return self._manda({"faz": "dita"})

    @Slot(bool, result=bool)
    def paraDita(self, larga):
        return self._manda({"faz": "para_dita", "larga": larga})

    def _manda(self, m):
        try:
            self._s.sendall((json.dumps(m, ensure_ascii=False) + "\n").encode())
            return True
        except (OSError, AttributeError):
            return False

    v = Property("QVariantMap", lambda s: s._v, notify=mudou)
    ligado = Property(bool, lambda s: s._liga, notify=mudou)
