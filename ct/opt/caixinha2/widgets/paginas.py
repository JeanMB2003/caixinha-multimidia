"""As paginas da tela inicial (inicio2.json): a ordem e a casa sao uma so para a tela em pe e a deitada.
pagina = {pid, app, fica}: app = um app inteiro naquela pagina; fica = em branco, mas a pessoa pediu.
Cada widget guarda o pid da pagina dele; o "pag" (numero) so vale enquanto a tela esta aberta."""
import os

from partes.arquivos import grava, le
from widgets import arrumacao

APPS = ("casa", "cameras", "links", "relogio", "musicas", "arquivos", "fotos", "monitor")
MODOS = ("pe", "deitada")
MESAS = os.environ.get("CX_ARRUMACAO_MESAS", "inicio-monitores.json")      # {chave do monitor: arrumacao}: cada monitor ligado na caixinha tem a sua, separada da dela


def _le(mesa):
    d = le(MESAS, {}).get(mesa) if mesa else le(arrumacao.ARQ, {})
    return d if isinstance(d, dict) else {}


def _nova(pags):
    n = max([int(p["pid"][1:]) for p in pags if p["pid"][1:].isdigit()] or [0]) + 1
    return {"pid": f"p{n}", "app": "", "fica": False}


def _vale(l):
    return isinstance(l, list) and all(isinstance(i, dict) and "uid" in i and "tipo" in i for i in l)


def abre(d):
    """Deixa o arquivo em ordem: arrumacoes de antes das paginas ganham o pid."""
    pags = [{"pid": str(p["pid"]), "app": p.get("app") or "", "fica": bool(p.get("fica"))} for p in d.get("paginas") or []
            if isinstance(p, dict) and p.get("pid") and (not p.get("app") or p["app"] in APPS)]
    for modo in MODOS:
        if not _vale(d.get(modo)):
            continue
        for i in d[modo]:
            if not i.get("pid"):
                while len(brancas := [p for p in pags if not p["app"]]) <= i.get("pag", 0):
                    pags.append(_nova(pags))
                i["pid"] = brancas[i.get("pag", 0)]["pid"]
            elif not any(p["pid"] == i["pid"] for p in pags):
                pags.append({"pid": i["pid"], "app": "", "fica": False})
        onde = {p["pid"]: n for n, p in enumerate(pags)}
        for i in d[modo]:
            i["pag"] = onde[i["pid"]]
    d["paginas"] = pags
    return d


def _poe(mesa, d):
    if mesa:
        grava(MESAS, {**le(MESAS, {}), mesa: d})
    else:
        grava(arrumacao.ARQ, d)


def passa(de, para, uids):
    """Leva itens de uma tela para outra sem nunca perder: grava primeiro onde entraram, com o bilhete "chegou"; so depois tira de onde estavam.
    Se a interface cair no meio, termina() le o bilhete e completa."""
    bilhete = {"mesa": de[0], "modo": de[1], "uids": uids}
    guarda(para[1], para[2], para[0], bilhete)
    if _le(para[0]).get("chegou") != bilhete:      # disco cheio: nada saiu de la
        return False
    guarda(de[1], de[2], de[0])
    termina()
    return True


def termina():
    """Completa a passagem que ficou no meio. Sem bilhete, nao faz nada."""
    for mesa in ["", *le(MESAS, {})]:
        d = _le(mesa)
        b = d.pop("chegou", None)
        if not b:
            continue
        o = _le(b["mesa"])
        if _vale(o.get(b["modo"])) and any(i["uid"] in b["uids"] for i in o[b["modo"]]):
            o[b["modo"]] = [i for i in o[b["modo"]] if i["uid"] not in b["uids"]]
            _poe(b["mesa"], o)
            if any(i["uid"] in b["uids"] for i in _le(b["mesa"]).get(b["modo"], [])):
                continue      # nao gravou: o bilhete fica para a proxima
        _poe(mesa, d)


_viu = False


def tela(modo, instalados, cols=0, lins=0, mesa=""):
    global _viu
    if not _viu:
        _viu = True
        termina()
    d = abre(_le(mesa))
    pags, outro = d["paginas"], d.get(MODOS[modo == "pe"])
    itens, novo = ([], False) if mesa and not _vale(d.get(modo)) and not d.get(MODOS[modo == "pe"]) else arrumacao.abre(d, modo, instalados, cols, lins)      # monitor novo comeca vazio
    if novo:      # foi arrumada agora: a pagina 1 dela continua na primeira que tinha widgets, e assim por diante
        base = d.get(modo) if _vale(d.get(modo)) else outro if _vale(outro) else []
        pids = [p["pid"] for p in pags if any(i["pid"] == p["pid"] for i in base)] or [p["pid"] for p in pags if not p["app"]]
        for i in itens:
            while len(pids) <= i["pag"]:
                p = _nova(pags)
                pags.insert(next((n + 1 for n, x in enumerate(pags) if pids and x["pid"] == pids[-1]), len(pags)), p)
                pids.append(p["pid"])
            i["pid"] = pids[i["pag"]]
    usadas = {i["pid"] for i in itens}
    vistas = [p for p in pags if p["app"] or p["fica"] or p["pid"] in usadas] or [_nova(pags)]
    onde = {p["pid"]: n for n, p in enumerate(vistas)}
    return {"paginas": vistas, "casa": d.get("casa") or "", "itens": [{**i, "pag": onde[i["pid"]]} for i in itens]}


def guarda(modo, d1, mesa="", chegou=None):
    """d1 = {paginas, casa, itens, fora}. fora = paginas que a pessoa tirou: saem tambem da outra posicao da tela."""
    d = abre(_le(mesa))
    vistas, fora, om = d1["paginas"], set(d1.get("fora") or []), MODOS[modo == "pe"]
    if _vale(d.get(om)):
        d[om] = [i for i in d[om] if i["pid"] not in fora]
    usa = {i["pid"] for i in d[om]} if _vale(d.get(om)) else set()
    aqui, pags = {p["pid"] for p in vistas}, list(vistas)
    antes = None
    for p in d["paginas"]:      # paginas que so tem widgets na outra posicao: continuam depois da mesma vizinha
        if p["pid"] not in aqui and p["pid"] in usa:
            pags.insert(next((n + 1 for n, x in enumerate(pags) if x["pid"] == antes), 0), {**p, "app": "", "fica": False})
        if any(x["pid"] == p["pid"] for x in pags):
            antes = p["pid"]
    d[modo] = [{**i, "pid": vistas[i["pag"]]["pid"]} for i in d1["itens"] if 0 <= i["pag"] < len(vistas)]
    d["paginas"], d["casa"] = pags, d1.get("casa") or ""
    if chegou:
        d["chegou"] = chegou
    _poe(mesa, d)
