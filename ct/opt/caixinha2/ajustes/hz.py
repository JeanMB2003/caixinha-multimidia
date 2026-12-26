"""Taxa de atualizacao (Hz) de cada monitor: o que ele aceita, a escolhida e o teste de 15 segundos. A troca e na hora (partes/vivo.py); na partida quem poe e o sobe.sh (modo_tela.py).

tela-taxa.json: {"taxas": {"DP3 1a2b3c4d": 75}, "antes": {}, "tenta": 0}. A chave e o selo do monitor naquela saida. tenta como em tela-modo.json."""
import ctypes
import fcntl
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # o sobe.sh roda o modo_tela.py sozinho
from ajustes import modo_tela  # noqa: E402

ARQ = os.path.join(os.path.dirname(modo_tela.ARQ), "tela-taxa.json")
_PEDE = 0xC05064A7      # DRM_IOCTL_MODE_GETCONNECTOR
_MODO = struct.Struct("=I10HIII32s")
_CON = struct.Struct("=4Q12I")


def modos(porta, placa=""):
    """[(largura, altura, hz, e a preferida)] que a placa aceita nesta saida (nome do Qt). So le: com lugar para 256 modos ela responde o que ja sabe, sem perguntar de novo ao monitor."""
    placa = placa or modo_tela.saida()[0]
    try:
        d = next(d for d in os.listdir(modo_tela.DRM) if d.startswith(placa + "-") and modo_tela.nome_qt(d[len(placa) + 1:]) == porta)
        with open(f"{modo_tela.DRM}/{d}/connector_id") as f:
            con = int(f.read())
        m, e, p, v = (ctypes.create_string_buffer(n) for n in (256 * _MODO.size, 64 * 4, 256 * 4, 256 * 8))
        b = bytearray(_CON.pack(*map(ctypes.addressof, (e, m, p, v)), 256, 256, 64, 0, con, 0, 0, 0, 0, 0, 0, 0))
        fd = os.open(f"/dev/dri/{placa}", os.O_RDWR | os.O_CLOEXEC)
        try:
            fcntl.ioctl(fd, _PEDE, b, True)
        finally:
            os.close(fd)
        r = []
        for i in range(min(256, _CON.unpack(b)[4])):
            x = _MODO.unpack_from(m, i * _MODO.size)
            if not x[12] & 0x10:      # entrelacado fica de fora
                r.append((x[1], x[6], x[11], bool(x[13] & 8)))
        return r
    except (OSError, ValueError, StopIteration, struct.error):
        return []


def le():
    try:
        with open(ARQ) as f:
            d = json.load(f)
        return d if isinstance(d, dict) and isinstance(d.get("taxas", {}), dict) else {}
    except (OSError, ValueError):
        return {}


def grava(d):
    with open(ARQ + ".tmp", "w") as f:
        json.dump(d, f)
    os.replace(ARQ + ".tmp", ARQ)


def aceitas(porta, w, h, placa=""):
    return sorted({hz for a, b, hz, _ in modos(porta, placa) if (a, b) == (w, h) and hz >= 24}, reverse=True)


def escolhida(porta, placa=""):
    v = le().get("taxas", {}).get(modo_tela.selo(porta, placa))
    return v if isinstance(v, int) else 0


def escolhe(porta, hz, w, h):
    """hz 0 = a do monitor."""
    d = le()
    if hz and hz not in aceitas(porta, w, h):
        return False
    t = dict(d.get("taxas", {}))
    t.pop(modo_tela.selo(porta), None)
    if hz:
        t[modo_tela.selo(porta)] = hz
    grava({"taxas": t, "antes": d.get("taxas", {}), "tenta": 2})      # troca na hora: se a interface cair antes do "Manter", a partida ja volta
    return True


def confirma():
    if le().get("tenta"):
        grava({"taxas": le().get("taxas", {}), "antes": {}, "tenta": 0})


def volta():
    if le().get("tenta"):
        grava({"taxas": le().get("antes", {}), "antes": {}, "tenta": 0})


def partida():
    """Uma vez por inicio da interface: quem estava em teste e reiniciou sem confirmar perde a vez."""
    d = le()
    if d.get("tenta") == 1:
        grava({**d, "tenta": 2})
    elif d.get("tenta"):
        volta()


def modo(porta, res, placa):
    """O "mode" desta saida para o eglfs.json, ou "" se nada foi escolhido (ou se nao vale mais para esta resolucao)."""
    hz = escolhida(porta, placa)
    if not hz:
        return res
    if not res:
        p = next((m for m in modos(porta, placa) if m[3]), None)
        if not p:
            return res
        w, h = p[:2]
    else:
        w, h = map(int, res.split("x"))
    return f"{w}x{h}@{hz}" if hz in aceitas(porta, w, h, placa) else res
