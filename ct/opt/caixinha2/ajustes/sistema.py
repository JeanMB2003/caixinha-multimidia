"""Sobre a caixinha: versao, fuso, copias dos ajustes e a telinha."""
import json
import os
import socket
import subprocess
import tarfile
import time

from PySide6.QtCore import Property, Signal, Slot, __version__ as versao_qt

from ajustes import energia, modo_tela
from ajustes.fundo import Fundo
from partes.arquivos import VAR, le

GUARDADOS = ("barra", "drawer", "gaveta", "inicio", "inicio2", "apps", "cameras", "casa", "descanso", "links", "relogio", "alarmes", "tema", "ajustes", "voz", "grade", "sistema")
CONEXOES = ["/etc/multimidia/" + f for f in ("ha.env", "frigate.env", "proxmox.env", "conexoes.env")] + ["/etc/caixinha/mqtt.env"]
PASTA = f"{VAR}/backups"
FUSOS = [("America/Sao_Paulo", "Brasília"), ("America/Manaus", "Manaus"), ("America/Cuiaba", "Cuiabá"), ("America/Recife", "Recife"),
         ("America/Rio_Branco", "Rio Branco"), ("America/Noronha", "Fernando de Noronha")]


def _arquivos():
    return [f"{VAR}/{n}.json" for n in GUARDADOS] + CONEXOES


def _dur(s):
    d, h, m = int(s // 86400), int(s % 86400 // 3600), int(s % 3600 // 60)
    return (f"{d} d " if d else "") + f"{h} h {m} min"


class Sistema(Fundo):
    mudou = Signal()          # aqui, e nao no Fundo (ver la)

    def _info(self):
        try:
            up = float(open("/proc/uptime").read().split()[0])
        except OSError:
            up = 0
        try:
            disco = os.statvfs("/")
            livre = f"{disco.f_bavail * disco.f_frsize / 1024 ** 3:.0f} GB livres de {disco.f_blocks * disco.f_frsize / 1024 ** 3:.0f} GB"
        except OSError:
            livre = ""
        return {"nome": socket.gethostname(), "versao": "Caixinha 2.0", "qt": f"Qt {versao_qt}", "ligada": _dur(up), "disco": livre, "fuso": self._fuso(), "ip": self.cx.red._c.get("ip", "")}

    @staticmethod
    def _fuso():
        try:
            return open("/etc/timezone").read().strip()
        except OSError:
            return ""

    # -- resolucao do monitor (modo_tela.py)
    @Slot(result="QVariantMap")
    def modos(self):
        return {**modo_tela.modos(), "atual": modo_tela.le().get("modo", "")}

    @Slot(str)
    def poeModo(self, m):
        if modo_tela.escolhe(m):
            energia.interface(self.cx)

    @Slot(bool)
    def modoResponde(self, sim):
        self._teste = False
        self.mudou.emit()
        if sim:
            return modo_tela.confirma()
        modo_tela.volta()
        energia.interface(self.cx)

    _teste = modo_tela.le().get("tenta") == 2
    modoTeste = Property(bool, lambda s: s._teste, notify=mudou)

    @Slot(str)
    def poeFuso(self, z):
        if z not in dict(FUSOS):
            return
        r = subprocess.run(["sudo", "-n", "/usr/local/bin/caixinha-fuso", z], capture_output=True)
        if r.returncode:
            return self.cx.aviso.emit("Não consegui trocar o fuso")
        os.environ["TZ"] = z
        time.tzset()
        self.cx.aviso.emit("Fuso trocado. A hora acerta quando a interface reiniciar")
        self.mudou.emit()

    # -- copias
    def _copias(self):
        try:
            l = sorted((f for f in os.listdir(PASTA) if f.startswith("backup-") and f.endswith(".tar.gz")), reverse=True)
        except OSError:
            l = []
        return [{"id": f, "nome": f[7:-7].replace("_", " ").replace("-", "/", 2)[:10] + " às " + f[18:-7].replace("-", ":"), "tam": f"{os.path.getsize(f'{PASTA}/{f}') / 1024:.0f} KB"} for f in l[:20]]

    def _copia(self):
        os.makedirs(PASTA, exist_ok=True)
        p = f"{PASTA}/" + time.strftime("backup-%Y-%m-%d_%H-%M.tar.gz")
        with tarfile.open(p, "w:gz") as t:
            for a in _arquivos():
                if os.path.isfile(a) and os.access(a, os.R_OK):
                    t.add(a)
        os.chmod(p, 0o600)       # leva junto os tokens das conexoes

    @Slot()
    def copia(self):
        self.fora(self._copia, lambda _r: self.cx.aviso.emit("Cópia feita"), "A cópia não deu certo")

    @Slot(str)
    def restaura(self, f):
        if f not in [c["id"] for c in self._copias()]:
            return

        def vai():
            with tarfile.open(f"{PASTA}/{f}") as t:
                novos = {"/" + m.name.lstrip("/"): t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
            self._copia()        # antes, guarda o de agora
            for a in _arquivos():
                if a in novos:
                    with open(a, "wb") as g:
                        g.write(novos[a])
        self.fora(vai, lambda _r: energia.interface(self.cx), "Não consegui restaurar")

    @Slot(str)
    def apaga(self, f):
        if f in [c["id"] for c in self._copias()]:
            os.remove(f"{PASTA}/{f}")
            self.mudou.emit()

    # -- telinha (ESP32): ela mesma acompanha o papel e as cores; aqui so se escolhe se deve acompanhar
    @Slot(bool)
    def poeTelinha(self, igual):
        p = f"{VAR}/telinha/conf.json"
        try:
            with open(p + ".tmp", "w") as g:
                json.dump({**le("telinha/conf.json", {}), "igual": igual}, g)
            os.replace(p + ".tmp", p)
        except OSError:
            self.cx.aviso.emit("Não consegui guardar")
        self.mudou.emit()

    info = Property("QVariantMap", _info, notify=mudou)
    fusos = Property("QVariantList", lambda s: [list(x) for x in FUSOS], constant=True)
    copias = Property("QVariantList", _copias, notify=mudou)
    telinhaIgual = Property(bool, lambda s: bool(le("telinha/conf.json", {}).get("igual", True)), notify=mudou)
