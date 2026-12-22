# -*- coding: utf-8 -*-
"""Terminal da caixinha no PC (SSH). Vem desligado. Entra so a chave de um PC pareado, sem senha, com hora para acabar:
quem corta e o proprio sshd (expiry-time), mesmo que este conector esteja parado. Entra como o usuario comum, nunca como root.
O sshd ja vem preparado pelo sistema (/etc/ssh/sshd_config.d/caixinha.conf)."""
import datetime
import json
import os
import re
import threading
import time

from sistema_pc import Falha

ARQ = os.path.expanduser("~/.ssh/authorized_keys")
PCS = "/var/lib/multimidia/pc/aparelhos.json"
HOST = "/etc/ssh/ssh_host_ed25519_key.pub"
PRONTO = "/etc/ssh/sshd_config.d/caixinha.conf"
CHAVE = re.compile(r"ssh-ed25519 [A-Za-z0-9+/]{68}")
MARCA = re.compile(r" caixinha-pc:([0-9a-f]{16})$")
_trava = threading.Lock()


def _linhas():
    try:
        with open(ARQ, encoding="utf8") as f:
            return [x for x in f.read().split("\n") if x.strip()]
    except FileNotFoundError:
        return []


def _grava(l):
    os.makedirs(os.path.dirname(ARQ), mode=0o700, exist_ok=True)
    fd = os.open(ARQ + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf8") as f:
        f.write("".join(x + "\n" for x in l))
    os.replace(ARQ + ".tmp", ARQ)


def _ate(linha):
    m = re.search(r'expiry-time="(\d{14})Z"', linha)
    return int(datetime.datetime.strptime(m[1], "%Y%m%d%H%M%S").replace(tzinfo=datetime.timezone.utc).timestamp()) if m else 0


def _pcs():
    with open(PCS, encoding="utf8") as f:
        return {h[:16]: x.get("nome", "Computador") for h, x in json.load(f).items()}


def limpa():
    """Tira quem venceu e quem deixou de ser pareado. Linhas que nao sao nossas ficam como estao."""
    with _trava:
        antes = _linhas()
        if not any(MARCA.search(x) for x in antes):
            return
        try:
            pcs = _pcs()
        except FileNotFoundError:
            pcs = {}
        except (OSError, ValueError):
            return
        fica = [x for x in antes if not (m := MARCA.search(x)) or (m[1] in pcs and not 0 < _ate(x) < time.time())]
        if fica != antes:
            _grava(fica)


def le(eu):
    limpa()
    pcs, quem = _pcs(), []
    for x in _linhas():
        m = MARCA.search(x)
        if m:
            quem.append({"id": m[1], "nome": pcs.get(m[1], "Computador"), "ate": _ate(x), "eu": m[1] == eu[:16]})
    try:
        with open(HOST, encoding="utf8") as f:
            host = " ".join(f.read().split()[:2])
    except OSError:
        host = ""
    return {"pode": bool(host) and os.path.exists(PRONTO), "usuario": os.environ.get("USER") or os.path.basename(os.path.expanduser("~")), "host": host, "quem": quem}


def muda(d, eu):
    eu = eu[:16]
    if d.get("tira"):
        with _trava:
            _grava([x for x in _linhas() if not ((m := MARCA.search(x)) and m[1] == str(d["tira"]))])
    elif d.get("chave"):
        k, h = str(d["chave"]).strip(), d.get("horas")
        if not CHAVE.fullmatch(k) or h not in (0, 1, 8):
            raise Falha("Pedido inválido")
        if not le(eu)["pode"]:
            raise Falha("A caixinha ainda não está preparada para o terminal")
        op = "restrict,pty"
        if h:
            op += time.strftime(',expiry-time="%Y%m%d%H%M%SZ"', time.gmtime(time.time() + h * 3600))
        with _trava:
            _grava([x for x in _linhas() if not ((m := MARCA.search(x)) and m[1] == eu)] + [f"{op} {k} caixinha-pc:{eu}"])
    else:
        raise Falha("Pedido inválido")
    return le(eu)


def vigia():
    def f():
        while True:
            time.sleep(60)
            try:
                limpa()
            except OSError:
                pass
    threading.Thread(target=f, daemon=True).start()
