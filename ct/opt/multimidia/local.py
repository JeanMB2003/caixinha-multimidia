"""Dados desta caixinha: o ID do container no Proxmox (gravado pelo instalador em /etc/multimidia/caixinha.conf)
e o IP atual na rede."""
import socket

CONF = "/etc/multimidia/caixinha.conf"


def _le():
    d = {}
    try:
        for linha in open(CONF):
            linha = linha.strip()
            if "=" in linha and not linha.startswith("#"):
                k, v = linha.split("=", 1)
                d[k.strip()] = v.strip().strip('"')
    except OSError:
        pass
    return d


def ct_id():
    """ID deste container no Proxmox (None se o instalador nao gravou)."""
    try:
        return int(_le().get("CAIXINHA_CT", ""))
    except ValueError:
        return None


def ip():
    """IP da caixinha na rede (sem mandar nada: so pergunta a rota)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        r = s.getsockname()[0]
        s.close()
        return r
    except OSError:
        return "?"
