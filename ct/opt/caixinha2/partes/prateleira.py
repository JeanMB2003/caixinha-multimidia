"""Barra (apps fixados) e gaveta (ordem e pastas): barra.json e drawer.json."""
from partes.arquivos import grava, le


def fixados():
    f = le("barra.json", {}).get("fixados", [])
    return [i for i in f if isinstance(i, str)]


def poe_fixados(lista, validos):
    """Os fixados que nao aparecem agora (app desinstalado) continuam guardados no fim."""
    d = le("barra.json", {})
    d["fixados"] = lista + [i for i in fixados() if i not in validos and i not in lista]
    grava("barra.json", d)


def gaveta(validos):
    """Ordem salva x apps de agora: novos entram no fim, removidos saem, pasta com 1 app se desfaz."""
    d = le("drawer.json", {})
    conj, vistos, itens, pastas = set(validos), set(), [], {}
    for i in d.get("itens", []):
        if i.startswith("pasta:"):
            p = (d.get("pastas") or {}).get(i[6:]) or {}
            apps = [a for a in p.get("apps", []) if a in conj and a not in vistos]
            vistos.update(apps)
            if len(apps) > 1:
                itens.append(i)
                pastas[i[6:]] = {"nome": p.get("nome") or "", "apps": apps}
            else:
                itens += apps
        elif i in conj and i not in vistos:
            itens.append(i)
            vistos.add(i)
    return {"itens": itens + [a for a in validos if a not in vistos], "pastas": pastas}


def poe_gaveta(d):
    grava("drawer.json", {"itens": d["itens"], "pastas": d["pastas"]})
