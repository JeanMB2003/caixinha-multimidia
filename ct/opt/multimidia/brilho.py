"""
brilho - brilho do monitor por DDC/CI (o I2C que passa no proprio cabo HDMI), para a barra de brilho
do painel flutuante. So existe quando a caixinha esta no HDMI (nao na tela virtual) e o monitor responde.

 - O host expoe os barramentos I2C da placa do grupo em /run/estacoes/<grupo>/i2c (estacoes-sync), que o
   CT ve em /mnt/estacao/i2c. Qual deles e o do monitor: o que devolve, no endereco 0x50, o mesmo EDID
   de /sys/class/drm/<cardN>-<conector>/edid (a saida em uso, de $XDG_RUNTIME_DIR/tela-modo).
 - DDC/CI (endereco 0x37): VCP 0x10 = brilho. Monitores sao lentos: um comando por vez, ~50 ms entre eles;
   arrastar a barra manda so o ultimo valor.
"""
import fcntl
import os
import threading
import time

from gi.repository import GLib

I2C_SLAVE, I2C_SLAVE_FORCE = 0x0703, 0x0706
DIR = "/mnt/estacao/i2c"
RUN = os.environ.get("XDG_RUNTIME_DIR", "/run/som")
VCP_BRILHO = 0x10


def _endereco(fd, end):
    try:
        fcntl.ioctl(fd, I2C_SLAVE, end)
    except OSError:
        fcntl.ioctl(fd, I2C_SLAVE_FORCE, end)


def _saida():
    """(cardN, conector) da saida HDMI em uso, ou None na tela virtual."""
    try:
        p = open(os.path.join(RUN, "tela-modo")).read().split()
    except OSError:
        return None
    return (p[2], p[1]) if len(p) >= 3 and p[0] == "hdmi" else None


def _ddc_manda(fd, dados):
    msg = bytes([0x51, 0x80 | len(dados)]) + bytes(dados)
    chk = 0x6E
    for b in msg:
        chk ^= b
    os.write(fd, msg + bytes([chk]))


def _ddc_le(fd, vcp):
    """(atual, maximo) do VCP, ou None."""
    for _ in range(3):
        try:
            _ddc_manda(fd, [0x01, vcp])
            time.sleep(0.05)
            r = os.read(fd, 11)
            if len(r) >= 10 and r[2] == 0x02 and r[3] == 0x00 and r[4] == vcp:
                return (r[8] << 8) | r[9], (r[6] << 8) | r[7]
        except OSError:
            pass
        time.sleep(0.05)
    return None


def _acha_barramento():
    """Abre o I2C do monitor em uso e devolve (fd, atual, maximo) do brilho, ou None."""
    s = _saida()
    if not s:
        return None
    try:
        edid = open(f"/sys/class/drm/{s[0]}-{s[1]}/edid", "rb").read()[:128]
    except OSError:
        return None
    if len(edid) < 128:
        return None
    try:
        nos = sorted(os.listdir(DIR))
    except OSError:
        return None
    for n in nos:
        try:
            fd = os.open(os.path.join(DIR, n), os.O_RDWR)
        except OSError:
            continue
        try:
            _endereco(fd, 0x50)
            os.write(fd, b"\x00")
            if os.read(fd, 128) != edid:
                os.close(fd)
                continue
            _endereco(fd, 0x37)
            v = _ddc_le(fd, VCP_BRILHO)
            if v and v[1] > 0:
                return fd, v[0], v[1]
        except OSError:
            pass
        os.close(fd)
    return None


# Teto da barra: a tela touch ja fica no brilho maximo antes da metade da escala DDC. A barra cheia (100%)
# vai so ate TETO% do maximo do monitor - assim a barra toda e util. Ajuste: /var/lib/multimidia/brilho-teto
def _teto():
    try:
        return max(5, min(100, int(open("/var/lib/multimidia/brilho-teto").read().strip())))
    except (OSError, ValueError):
        return 40


class Brilho:
    """Um por app. consulta(cb) -> cb(valor 0-100 ou None) na thread da tela; define(0-100) aplica."""

    def __init__(self):
        self.fd, self.max, self._saida = None, 100, None
        self._quer = None
        self.ultimo = None  # ultimo brilho conhecido (0-100): os paineis mostram a barra na hora, sem esperar o DDC
        self._ev = threading.Event()
        self._trava = threading.Lock()
        threading.Thread(target=self._laco, daemon=True).start()

    def consulta(self, cb):
        def f():
            with self._trava:
                s = _saida()
                if s != self._saida or self.fd is None:  # trocou de saida/monitor: procura de novo
                    if self.fd is not None:
                        os.close(self.fd)
                    self.fd, self._saida = None, s
                    achou = _acha_barramento()
                    if not achou:
                        res = None
                    else:
                        self.fd, atual, self.max = achou
                        res = self._pct(atual)
                else:
                    v = _ddc_le(self.fd, VCP_BRILHO)
                    res = self._pct(v[0]) if v else None
                    if v is None:
                        os.close(self.fd)
                        self.fd = None
            self.ultimo = res
            self._anota()
            GLib.idle_add(lambda: (cb(res), False)[1])
        threading.Thread(target=f, daemon=True).start()

    def _bruto_max(self):
        return max(1, round(self.max * _teto() / 100))

    def _pct(self, bruto):
        return min(100, round(bruto * 100 / self._bruto_max()))

    def define(self, pct):
        self._quer = max(0, min(100, int(pct)))
        self.ultimo = self._quer
        self._anota()
        self._ev.set()

    def _anota(self):  # o app do PC le daqui
        try:
            with open(os.path.join(RUN, "brilho"), "w") as f:
                f.write("" if self.ultimo is None else str(self.ultimo))
        except OSError:
            pass

    def _laco(self):
        while True:
            self._ev.wait()
            self._ev.clear()
            v = self._quer
            with self._trava:
                if self.fd is None or v is None:
                    continue
                try:
                    x = round(v * self._bruto_max() / 100)
                    _ddc_manda(self.fd, [0x03, VCP_BRILHO, (x >> 8) & 0xFF, x & 0xFF])
                except OSError as e:
                    print("brilho:", e, flush=True)
            time.sleep(0.1)  # o monitor precisa de folga entre comandos
