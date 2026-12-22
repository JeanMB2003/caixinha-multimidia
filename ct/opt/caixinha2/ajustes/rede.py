"""Cabo de rede: ligado, velocidade e endereco."""
import glob
import os
import subprocess
import threading

from PySide6.QtCore import Property, QObject, Qt, Signal, Slot


def _le(p):
    try:
        return open(p).read().strip()
    except (OSError, UnicodeDecodeError):
        return ""


def cabo():
    for d in sorted(glob.glob("/sys/class/net/*")):
        n = os.path.basename(d)
        if n == "lo" or os.path.exists(d + "/phy80211") or os.path.exists(d + "/wireless") or n.startswith(("docker", "veth", "br-", "tun", "wg", "tailscale")):
            continue
        if _le(d + "/operstate") != "up":
            continue
        r = subprocess.run(["ip", "-4", "-o", "addr", "show", "dev", n], capture_output=True, text=True).stdout.split()
        ip = next((x.split("/")[0] for x in r if "/" in x), "")
        v = _le("/mnt/link-servidor")      # dentro do container a placa e virtual: a velocidade boa e a do servidor
        v = (f" · {int(v) // 1000} Gb/s" if int(v) >= 1000 else f" · {v} Mb/s") if v.isdigit() else ""
        return {"on": bool(ip), "texto": ("Conectado" + v) if ip else "Sem endereço", "ip": ip}
    return {"on": False, "texto": "Desconectado", "ip": ""}


class Rede(QObject):
    mudou = Signal()
    _na_tela = Signal(object)

    def __init__(self, cx):
        super().__init__(cx)
        self._c = {}
        self._na_tela.connect(lambda d: d != self._c and (setattr(self, "_c", d), self.mudou.emit()), Qt.QueuedConnection)

    @Slot()
    def le(self):
        threading.Thread(target=lambda: self._na_tela.emit(cabo()), daemon=True).start()

    cabo = Property("QVariantMap", lambda s: s._c, notify=mudou)
