"""A chave da Caixinha Web (Ajustes > Recursos especiais): liga e desliga o servico de verdade, e vale depois de reiniciar.

Precisa de permissao no sistema, so para estes dois comandos exatos (/etc/sudoers.d/caixinha-web). Sem ela a pagina mostra o estado e nao mostra a chave."""
import os
import socket
import subprocess
import time

from PySide6.QtCore import Property, Signal, Slot

from ajustes.fundo import Fundo
from arquivos.ftp import meu_ip

SERVICO = "caixinha-web.service"
PORTA = int(os.environ.get("CXWEB_PORTA", "8090"))
ESPERA = 12      # s para a pagina responder depois de ligar


def comando(sim):
    return ["/bin/systemctl", "enable" if sim else "disable", "--now", SERVICO]


def roda(*c, t=30):
    return subprocess.run(c, capture_output=True, text=True, timeout=t)


def pode():
    """O sudo -l com o comando nao serve: ele diz sim tambem para o que pede senha."""
    r = [x.strip() for x in roda("sudo", "-n", "-l", t=5).stdout.splitlines()]
    return all(any("NOPASSWD:" in x and " ".join(comando(s)) in x for x in r) for s in (True, False))


def estado():
    d = dict(x.split("=", 1) for x in roda("/bin/systemctl", "show", SERVICO, "-p", "LoadState,ActiveState", t=5).stdout.splitlines() if "=" in x)
    return {"tem": d.get("LoadState") == "loaded", "ligada": d.get("ActiveState") == "active"}


def responde():
    try:
        with socket.create_connection(("127.0.0.1", PORTA), 1):
            return True
    except OSError:
        return False


def vai(sim):
    """Liga ou desliga e confere. Devolve se ficou como pedido; o que nao ligou fica desligado, e nao tentando para sempre."""
    ok = not roda("sudo", "-n", *comando(sim)).returncode
    if not sim:
        return ok
    fim = time.monotonic() + ESPERA
    while ok and not responde():
        if time.monotonic() > fim:
            ok = False
        time.sleep(.3)
    if not ok:
        roda("sudo", "-n", *comando(False))
    return ok


class Web(Fundo):
    mudou = Signal()

    def __init__(self, cx):
        super().__init__(cx)
        self._e, self._pode, self._lendo = {"tem": False, "ligada": False, "indo": False, "quer": False, "pode": False, "ip": "", "porta": str(PORTA)}, None, False

    def _novo(self, d):
        self._lendo = False
        if d:
            self._e = {**self._e, **d}

    @Slot()
    def le(self):
        if self._e["indo"] or self._lendo:
            return
        self._lendo = True

        def f():
            try:
                if self._pode is None:
                    self._pode = pode()
                return {**estado(), "pode": self._pode, "ip": meu_ip()}
            except (OSError, subprocess.SubprocessError):
                return {}
        self.fora(f, lambda d: self._novo({} if self._e["indo"] else d))

    @Slot(bool)
    def liga(self, sim):
        if self._e["indo"] or not self._e["pode"]:
            return
        self._e = {**self._e, "indo": True, "quer": sim}
        self.mudou.emit()

        def f():
            try:
                return vai(sim), estado()
            except (OSError, subprocess.SubprocessError):
                return False, {}

        def pronto(r):
            self._novo({"indo": False, **r[1]})
            if not r[0]:
                self.cx.aviso.emit("A Caixinha Web não ligou" if sim else "A Caixinha Web não desligou")
        self.fora(f, pronto)

    e = Property("QVariantMap", lambda s: s._e, notify=mudou)
