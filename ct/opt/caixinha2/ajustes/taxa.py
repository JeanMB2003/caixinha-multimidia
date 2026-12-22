"""Download e upload de agora, do cabo ou do Wi-Fi: o que esta em uso."""
import glob
import os
import time

from PySide6.QtCore import Property, QObject, Signal, Slot

from ajustes.rede import _le

PONTOS = 40
NET = "/sys/class/net"
FORA = ("lo", "docker", "veth", "br-", "tun", "tap", "wg", "tailscale")


def placas():
    """{"cabo": "eth0", "wifi": "wl..."}, so as que estao ligadas."""
    r = {}
    for d in sorted(glob.glob(NET + "/*")):
        n = os.path.basename(d)
        if n.startswith(FORA) or _le(d + "/operstate") != "up":
            continue
        r.setdefault("wifi" if os.path.exists(d + "/phy80211") or os.path.exists(d + "/wireless") else "cabo", n)
    return r


def em_uso():
    """A placa por onde a internet passa: rota padrao de menor custo."""
    r = [x.split() for x in _le("/proc/net/route").splitlines()[1:]]
    r = [(int(x[6]), x[0]) for x in r if len(x) > 7 and x[1] == "00000000" and x[7] == "00000000"]
    return min(r)[1] if r else ""


def texto(b):
    m = b / 1e6
    return f"{m:.0f} Mb/s" if m >= 100 else f"{m:.1f} Mb/s".replace(".", ",") if m >= .1 else f"{b / 1e3:.0f} kb/s"


class Taxa(QObject):
    mudou = Signal()

    def __init__(self, cx):
        super().__init__(cx)
        self._antes, self._pts, self._e = None, {}, {}

    @Slot()
    def le(self):
        """Uma leitura por segundo, so com a pagina aberta. Sao arquivos do sistema: nao demora."""
        p, h = placas(), time.monotonic()
        uso = em_uso()
        qual = next((k for k, n in p.items() if n == uso), next(iter(p), ""))
        n = {k: [int(_le(f"{NET}/{i}/statistics/{b}_bytes") or 0) for b in ("rx", "tx")] for k, i in p.items()}
        if self._antes and h - self._antes[0] > 4:      # a pagina ficou fechada: comeca de novo
            self._antes, self._pts = None, {}
        if self._antes and h - self._antes[0] < .5:
            pass
        else:
            if self._antes:
                for k, v in n.items():
                    if a := self._antes[1].get(k):
                        self._pts[k] = (self._pts.get(k, []) + [[max(0, v[i] - a[i]) * 8 / (h - self._antes[0]) for i in (0, 1)]])[-PONTOS:]
            self._antes = (h, n)
        pts = self._pts.get(qual, [])
        u = pts[-1] if pts else [0, 0]
        topo = max([1e6] + [x for y in pts for x in y])
        self._e = {"uso": qual, "baixa": texto(u[0]), "sobe": texto(u[1]),
                   "pontos": [[a / topo * 100, b / topo * 100] for a, b in pts]}
        self.mudou.emit()

    e = Property("QVariantMap", lambda s: s._e, notify=mudou)
