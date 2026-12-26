# -*- coding: utf-8 -*-
"""Terminal da caixinha no PC (SSH). Vem desligado. Entra so a chave de um PC pareado, sem senha, com hora para acabar:
quem corta e o proprio sshd (expiry-time), mesmo que este conector esteja parado. Entra como o usuario comum, nunca como root.
O sshd ja vem preparado pelo sistema (/etc/ssh/sshd_config.d/caixinha.conf).
Bloqueado (so nos Ajustes da caixinha: nenhuma rota daqui muda isso): recusa pedido novo, tira as chaves do app e encerra as ligacoes delas."""
import contextlib
import datetime
import fcntl
import json
import os
import re
import signal
import threading
import time

from sistema_pc import Falha

ARQ = os.path.expanduser("~/.ssh/authorized_keys")
PCS = "/var/lib/multimidia/pc/aparelhos.json"
ESTADO = "/var/lib/multimidia/pc/ssh.json"      # {"bloqueado", "ips": {pc: endereco de onde pediu}}; sem o arquivo, liberado
PROC = "/proc"
HOST = "/etc/ssh/ssh_host_ed25519_key.pub"
PRONTO = "/etc/ssh/sshd_config.d/caixinha.conf"
CHAVE = re.compile(r"ssh-ed25519 [A-Za-z0-9+/]{68}")
MARCA = re.compile(r" caixinha-pc:([0-9a-f]{16})$")
_dentro = threading.Lock()


@contextlib.contextmanager
def _trava():
    """Este conector e a interface (outro processo) mexem nos mesmos arquivos."""
    with _dentro, open(ESTADO + ".trava", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def _estado():
    try:
        with open(ESTADO, encoding="utf8") as f:
            d = json.load(f)
        return {"bloqueado": bool(d["bloqueado"]), "ips": dict(d["ips"])}
    except FileNotFoundError:
        return {"bloqueado": False, "ips": {}}
    except (OSError, ValueError, KeyError, TypeError):
        return {"bloqueado": True, "ips": {}}      # arquivo estragado: na duvida, fechado


def _poe_estado(d):
    with open(ESTADO + ".tmp", "w", encoding="utf8") as f:
        json.dump(d, f)
    os.replace(ESTADO + ".tmp", ESTADO)


def bloqueado():
    return _estado()["bloqueado"]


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
    with _trava():
        antes = _linhas()
        if not any(MARCA.search(x) for x in antes):
            return
        if bloqueado():
            return _grava([x for x in antes if not MARCA.search(x)])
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
    return {"pode": bool(host) and os.path.exists(PRONTO), "usuario": os.environ.get("USER") or os.path.basename(os.path.expanduser("~")), "host": host, "quem": quem, "bloqueado": bloqueado()}


def _recusa():
    e = Falha("SSH bloqueado na Caixinha")
    e.mais = {"codigo": "ssh_bloqueado"}
    return e


def muda(d, eu, ip=""):
    eu = eu[:16]
    if d.get("tira"):
        with _trava():
            _grava([x for x in _linhas() if not ((m := MARCA.search(x)) and m[1] == str(d["tira"]))])
    elif d.get("chave"):
        k, h = str(d["chave"]).strip(), d.get("horas")
        if not CHAVE.fullmatch(k) or h not in (0, 1, 8):
            raise Falha("Pedido inválido")
        if bloqueado():
            raise _recusa()
        if not le(eu)["pode"]:
            raise Falha("A caixinha ainda não está preparada para o terminal")
        op = "restrict,pty"
        if h:
            op += time.strftime(',expiry-time="%Y%m%d%H%M%SZ"', time.gmtime(time.time() + h * 3600))
        with _trava():
            e = _estado()
            if e["bloqueado"]:      # bloquearam enquanto este pedido chegava
                raise _recusa()
            _poe_estado({**e, "ips": {**e["ips"], eu: ip}})
            _grava([x for x in _linhas() if not ((m := MARCA.search(x)) and m[1] == eu)] + [f"{op} {k} caixinha-pc:{eu}"])
    else:
        raise Falha("Pedido inválido")
    return le(eu)


# ---------------------------------------------------------------- quem esta ligado, e bloquear
def outras_chaves():
    """Chaves que nao vieram do app: ficam como estao, e as ligacoes delas tambem."""
    l = _linhas()
    try:
        with open(ARQ + "2", encoding="utf8") as f:
            l += f.read().split("\n")
    except OSError:
        pass
    return any(x.strip() and not x.lstrip().startswith("#") and not MARCA.search(x) for x in l)


def _processos():
    """pid -> (pai, e uma ligacao SSH deste usuario)."""
    r, eu = {}, str(os.getuid())
    for p in filter(str.isdigit, os.listdir(PROC)):
        try:
            with open(f"{PROC}/{p}/status", encoding="utf8", errors="replace") as f:
                d = dict(x.rstrip("\n").split(":\t", 1) for x in f if ":\t" in x)
            r[int(p)] = int(d["PPid"]), d["Name"] in ("sshd-session", "sshd") and d["Uid"].split()[0] == eu
        except (OSError, ValueError, KeyError):
            pass
    return r


def _filhos(ps, pid):
    l = [p for p, (pai, _) in ps.items() if pai == pid]
    return l + [y for x in l for y in _filhos(ps, x)]


def _ip(pids):
    for p in pids:
        try:
            with open(f"{PROC}/{p}/environ", "rb") as f:
                m = re.search(rb"(?:^|\0)SSH_CONNECTION=(\S+)", f.read())
            if m:
                return m[1].decode()
        except OSError:
            pass
    return ""


def ligacoes():
    """As abertas pelas chaves do app: [(pid, filhos, ip)]. Com outra chave instalada, so as que vem de um PC que pediu pelo app."""
    ps, ips, so_app = _processos(), set(_estado()["ips"].values()), not outras_chaves()
    l = [(p, f := _filhos(ps, p), _ip(f)) for p, (_, e) in ps.items() if e]
    return [x for x in l if so_app or x[2] and x[2] in ips]


def _encerra():
    for p, filhos, _ in ligacoes():
        for q, s in [(p, signal.SIGTERM)] + [(f, signal.SIGHUP) for f in filhos]:
            try:
                os.kill(q, s)
            except OSError:
                pass


def bloqueia(sim):
    """So a interface da caixinha chama. Devolve se ficou como pedido, sem ninguem ligado."""
    with _trava():
        _poe_estado({**_estado(), "bloqueado": bool(sim)})
        l = _linhas()
        fica = [x for x in l if not MARCA.search(x)]
        if sim and fica != l:
            _grava(fica)
    if not sim:
        return True
    livre = 0
    for _ in range(20):      # quem ja tinha passado pela porta ainda pode aparecer
        _encerra()
        livre = 0 if ligacoes() else livre + 1
        if livre > 4:
            return True
        time.sleep(.2)
    return False


def situacao():
    """Para os Ajustes da caixinha."""
    e, uso = _estado(), []
    try:
        pcs = _pcs()
    except (OSError, ValueError):
        pcs = {}
    ate = {m[1]: _ate(x) for x in _linhas() if (m := MARCA.search(x))}
    for _, _, ip in ligacoes():
        i = next((k for k, v in e["ips"].items() if ip and v == ip), next(iter(ate)) if len(ate) == 1 else "")
        x = {"nome": pcs.get(i, "Um computador"), "ate": ate.get(i, 0)}
        if x not in uso:
            uso.append(x)
    return {"tem": os.path.exists(PRONTO) and os.path.exists(HOST), "bloqueado": e["bloqueado"], "outras": outras_chaves(), "uso": uso}


def vigia():
    def f():
        while True:
            time.sleep(60)
            try:
                limpa()
                if bloqueado():
                    _encerra()
            except OSError:
                pass
    threading.Thread(target=f, daemon=True).start()
