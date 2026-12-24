"""Apps que mudaram de lugar: o Tuya Local (devtuya) agora mora na Casa. Na partida, os atalhos guardados passam a abrir a Casa.
Onde a Casa ja estava, o atalho antigo sai para nao ficar repetido. Quem nao tem o atalho antigo nao e regravado."""
import os

from partes.arquivos import grava, le

DE, PARA = "devtuya", "casa"


def _lista(l, tem=False):
    """tem: a Casa ja esta em outro lugar do mesmo grupo."""
    out = []
    for i in l:
        if i == DE:
            i = None if tem or PARA in l or PARA in out else PARA
        if i is not None:
            out.append(i)
    return out


def _barra(d):
    d["fixados"] = _lista(d.get("fixados") or [])


def _gaveta(d):
    ps = d.get("pastas") or {}
    if PARA in (d.get("itens") or []) or any(PARA in (p.get("apps") or []) for p in ps.values()):
        tem = True
    else:
        tem = False
    d["itens"] = _lista(d.get("itens") or [], tem)
    for p in ps.values():
        p["apps"] = _lista(p.get("apps") or [], tem)


def _inicio(d):
    """Cada posicao da tela (em pe, deitada) tem os seus icones. Pasta fica no lugar."""
    for modo in ("pe", "deitada"):
        l = d.get(modo)
        if not isinstance(l, list):
            continue
        cfg = lambda i: i.get("cfg") or {}      # noqa: E731
        tem, out = any(cfg(i).get("app") == PARA or PARA in (cfg(i).get("apps") or []) for i in l), []
        for i in l:
            c = cfg(i)
            if isinstance(c.get("apps"), list):
                c["apps"] = _lista(c["apps"], tem)
            if c.get("app") == DE:
                if tem:
                    continue
                c["app"], tem = PARA, True
            out.append(i)
        d[modo] = out


def _bandeja(d):
    d["apps"] = _lista(d.get("apps") or [])
    m = d.get("modos") or {}
    if DE in m:
        v = m.pop(DE)
        m.setdefault(PARA, v)


def _deck(d):
    l = d.get("deck")
    if isinstance(l, list):
        tem = any(i.get("id") == "app:" + PARA for i in l)
        d["deck"] = [i if i.get("id") != "app:" + DE else {**i, "id": "app:" + PARA, "k": PARA} for i in l if not (tem and i.get("id") == "app:" + DE)]


def leva():
    for arq, f in (("barra.json", _barra), ("drawer.json", _gaveta), (os.environ.get("CX_ARRUMACAO", "inicio2.json"), _inicio), (os.environ.get("CX_BANDEJA", "bandeja.json"), _bandeja), ("ajustes.json", _deck)):
        d = le(arq, None)
        if not isinstance(d, dict) or DE not in str(d):
            continue
        antes = str(d)
        try:
            f(d)
        except (AttributeError, TypeError) as e:      # arquivo torto: fica como estava
            print("atalhos:", arq, e, flush=True)
            continue
        if str(d) != antes:
            grava(arq, d)
