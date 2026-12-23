"""As paginas da tela inicial (inicio2.json): a ordem e a casa sao uma so para a tela em pe e a deitada.
pagina = {pid, app, fica}: app = um app inteiro naquela pagina; fica = em branco, mas a pessoa pediu.
Cada widget guarda o pid da pagina dele; o "pag" (numero) so vale enquanto a tela esta aberta."""
from partes.arquivos import grava, le
from widgets import arrumacao

APPS = ("casa", "cameras", "links", "relogio", "musicas", "arquivos", "fotos", "monitor")
MODOS = ("pe", "deitada")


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


def tela(modo, instalados, cols=0, lins=0):
    d = abre(le(arrumacao.ARQ, {}))
    pags, outro = d["paginas"], d.get(MODOS[modo == "pe"])
    itens, novo = arrumacao.abre(d, modo, instalados, cols, lins)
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


def guarda(modo, d1):
    """d1 = {paginas, casa, itens, fora}. fora = paginas que a pessoa tirou: saem tambem da outra posicao da tela."""
    d = abre(le(arrumacao.ARQ, {}))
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
    grava(arrumacao.ARQ, d)
