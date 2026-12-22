"""Informacoes de um app: de onde veio, quanto ocupa, quanto usa agora, e desinstalar.
Os da caixinha (telas nossas, YT Music, Radio, navegador, Loja...) sao trancados: nunca saem, nem por engano."""
import glob
import os
import re
import subprocess
import time

from gi.repository import Gio
from PySide6.QtCore import Property, Signal, Slot

from ajustes.fundo import Fundo
from partes import apps

AJUDANTE = "/usr/local/sbin/multimidia-desinstala"
DESKTOP = {"ytmusic": "com.github.th-ch.youtube-music", "radio": "de.haeckerfelix.Shortwave", "chromium": "chromium"}
TRANCADOS = {*DESKTOP, *DESKTOP.values(), "org.gnome.Software", "org.kde.konsole", "nvidia-settings", "vim"}
_FP = os.path.expanduser("~/.local/share/flatpak/app/")
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def trancado(ident):
    """True para tudo que faz parte da caixinha."""
    return ident in TRANCADOS or not apps.comando(ident)


def _roda(*c, t=10):
    return subprocess.run(c, capture_output=True, text=True, timeout=t, env={**os.environ, "LC_ALL": "C.UTF-8", "LANGUAGE": "C"}).stdout


def _data(p):
    try:
        d = time.localtime(os.path.getmtime(p))
        return f"{d.tm_mday} {MESES[d.tm_mon - 1]} {d.tm_year}"
    except OSError:
        return ""


def pacote(ident):
    if not apps.comando(ident):
        return {"origem": "Parte da caixinha"}
    nome = DESKTOP.get(ident, ident)
    if os.path.isdir(_FP + nome):
        campo = {k.strip(): v.strip() for k, _, v in (x.partition(":") for x in _roda("flatpak", "info", "--user", nome).splitlines())}
        return {"origem": "Loja", "pacote": nome, "versao": campo.get("Version", ""), "tamanho": campo.get("Installed", "").replace("\u00a0", " ").replace(".", ","), "data": _data(_FP + nome)}
    try:
        arq = Gio.DesktopAppInfo.new(nome + ".desktop").get_filename()
    except (TypeError, AttributeError):
        return {"origem": ""}
    p = _roda("dpkg", "-S", arq).split(":")[0].strip()
    if not p:
        return {"origem": "Sistema"}
    v, _, kb = _roda("dpkg-query", "-W", "-f", "${Version}\t${Installed-Size}", p).partition("\t")
    return {"origem": "Sistema", "pacote": p, "versao": v, "tamanho": f"{int(kb) / 1024:.0f} MB" if kb.isdigit() else "", "data": _data(f"/var/lib/dpkg/info/{p}.list")}


def familia(pid):
    """O processo e todos os filhos (navegadores abrem varios)."""
    filhos = {}
    for st in glob.glob("/proc/[0-9]*/stat"):
        try:
            with open(st) as f:
                pai = int(f.read().rsplit(")", 1)[1].split()[1])
            filhos.setdefault(pai, []).append(int(st.split("/")[2]))
        except (OSError, ValueError, IndexError):
            pass
    tudo, fila = set(), [pid]
    while fila:
        p = fila.pop()
        if p not in tudo:
            tudo.add(p)
            fila += filhos.get(p, [])
    return tudo


def gasto(pid):
    """(memoria em bytes, tempo de processador em segundos)."""
    m = c = 0
    for p in familia(pid):
        try:
            with open(f"/proc/{p}/smaps_rollup") as f:
                x = re.search(r"^Pss:\s+(\d+)", f.read(), re.M)
            m += int(x.group(1)) * 1024 if x else 0
        except OSError:
            pass
        try:
            with open(f"/proc/{p}/stat") as f:
                t = f.read().rsplit(")", 1)[1].split()
            c += (int(t[11]) + int(t[12])) / os.sysconf("SC_CLK_TCK")
        except (OSError, ValueError, IndexError):
            pass
    return m, c


class Programa(Fundo):
    mudou = Signal()          # aqui, e nao no Fundo (ver la)

    def __init__(self, cx):
        super().__init__(cx)
        self._e, self._uso, self._antes, self._tirando = {}, {}, None, ""

    @Slot(str)
    def le(self, ident):
        if self._e.get("id") != ident:
            self._e, self._uso, self._antes = {"id": ident, "trancado": trancado(ident)}, {}, None
            self.mudou.emit()
        self.fora(lambda: pacote(ident), lambda r: self._e.get("id") == ident and setattr(self, "_e", {**r, "id": ident, "trancado": trancado(ident)}))

    @Slot(int)
    def mede(self, pid):
        if pid <= 1:
            self._antes = None
            if self._uso:
                self._uso = {}
                self.mudou.emit()
            return

        def pronto(r):
            m, c, h = r[0], r[1], time.monotonic()
            a, self._antes = self._antes, (pid, c, h)
            cpu = max(0, (c - a[1]) / (h - a[2]) / (os.cpu_count() or 1) * 100) if a and a[0] == pid and h > a[2] else None
            self._uso = {"mem": f"{m / 1024 ** 3:.1f} GB".replace(".", ",") if m >= 1024 ** 3 else f"{m / 1024 ** 2:.0f} MB",
                         "cpu": "…" if cpu is None else f"{cpu:.0f}%" if cpu >= 1 else "menos de 1%"}
        self.fora(lambda: gasto(pid), pronto)

    @Slot(str)
    def desinstala(self, ident):
        """Confere de novo aqui: nao basta a tela esconder o botao."""
        if trancado(ident):
            return self.cx.aviso.emit("Este app faz parte da caixinha e não sai")
        if self._tirando:
            return self.cx.aviso.emit("Ainda estou desinstalando outro app")
        self._tirando = ident
        self.mudou.emit()

        def f():
            try:
                if os.path.isdir(_FP + ident):
                    subprocess.run(["flatpak", "kill", ident], capture_output=True, timeout=8)
                    subprocess.run(["flatpak", "uninstall", "--user", "-y", "--noninteractive", ident], check=True, capture_output=True, timeout=180)
                else:
                    subprocess.run(["sudo", "-n", AJUDANTE, ident], check=True, capture_output=True, timeout=180)
            finally:
                self._tirando = ""
        self.fora(f, lambda _r: self.cx.aviso.emit("App desinstalado"), "Não consegui desinstalar")

    @Slot(str, result=bool)
    def preso(self, ident):
        return trancado(ident)

    e = Property("QVariantMap", lambda s: s._e, notify=mudou)
    uso = Property("QVariantMap", lambda s: s._uso, notify=mudou)
    tirando = Property(str, lambda s: s._tirando, notify=mudou)
