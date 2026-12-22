"""Fechar de verdade um app que nao obedeceu ao pedido de fechar (os que "vao para a bandeja" ficavam presos na tela)."""
import os
import signal
import subprocess
import threading
import time


def _pais(pid):
    while pid > 1:
        yield pid
        try:
            with open(f"/proc/{pid}/stat") as f:
                pid = int(f.read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            return


def _flatpak(pid):
    """Nome do app na loja (flatpak) que tem esse processo, ou ""."""
    pais = set(_pais(pid))
    try:
        r = subprocess.run(["flatpak", "ps", "--columns=pid,child-pid,application"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""
    for c in (x.split() for x in r.splitlines()):
        if len(c) >= 3 and any(n.isdigit() and int(n) in pais for n in c[:2]):
            return c[2]
    return ""


def _vivo(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return False


def encerra(pid, app=""):
    """app: quando ja se sabe de quem e (icone da bandeja: o processo que fala por ele e um ajudante, nao o app)."""
    if pid <= 1 or pid == os.getpid():
        return

    def f():
        try:
            nome = app if app and os.path.isdir(os.path.expanduser(f"~/.local/share/flatpak/app/{app}")) else _flatpak(pid)
            if nome:
                subprocess.run(["flatpak", "kill", nome], timeout=8, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                os.kill(pid, signal.SIGTERM)
            for _ in range(20):
                if not _vivo(pid):
                    return
                time.sleep(.1)
            os.kill(pid, signal.SIGKILL)
        except (OSError, subprocess.TimeoutExpired):
            pass
    threading.Thread(target=f, daemon=True).start()
