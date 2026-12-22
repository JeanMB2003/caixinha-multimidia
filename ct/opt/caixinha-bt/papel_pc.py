# -*- coding: utf-8 -*-
"""Papel de parede e estilo da caixinha pelo app do PC. A central (tema.py) e quem muda e guarda; aqui so se le o que
ela gravou e se pede a mudanca pela acao "tema". A foto chega em JPEG e vai para a mesma pasta das fotos da tela."""
import json
import os
import re
import secrets
import time

from sistema_pc import Falha

VAR = "/var/lib/multimidia"
PAPEIS = "/opt/multimidia/papeis"
FOTO_MAX = 8 * 1024 * 1024
# os mesmos do tema.py (SISTEMA); la importa o GTK, que o conector nao usa
SISTEMA = [("Berry", 344), ("Bubbly", 21), ("Dreamy", 175), ("Fizzy", 210), ("Hazy", 229), ("Misty", 196),
           ("Mystery", 261), ("Peachy", 18), ("Shimmery", 162), ("Spacey", 217), ("Stormy", 227), ("Swirly", 356)]


def _json(p):
    try:
        with open(p, encoding="utf8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _fotos():
    d = VAR + "/papeis"
    try:
        l = [os.path.join(d, n) for n in os.listdir(d) if not n.startswith(".")]
    except OSError:
        return []
    return sorted((p for p in l if os.path.isfile(p)), key=os.path.getmtime, reverse=True)


def _papeis():
    r = [{"id": "azul", "nome": "Azul", "matiz": 222}]
    r += [{"id": n, "nome": n, "matiz": h} for n, h in SISTEMA if os.path.exists(f"{PAPEIS}/{n}.jpg")]
    cores = _json(VAR + "/papeis-cache/matizes.json")
    for i, p in enumerate(_fotos()):
        n = os.path.basename(p)
        r.append({"id": "meu:" + n, "nome": "Sua foto" + (f" {i + 1}" if i else ""),
                  "matiz": cores.get(f"{n}:{int(os.path.getmtime(p))}", 222)})
    return r


def _misturas(c):
    """As combinacoes que a tela tirou deste papel (papel/estilo.py) e qual delas vale."""
    m = _json(VAR + "/misturas.json")
    l = m.get("itens") if m.get("papel") == c.get("papel", "azul") else None
    if not l:
        return {"misturas": [], "escolhida": -1, "mix": None}
    if c.get("auto", True) or c.get("matiz") is None:
        i = next((n for n, x in enumerate(l) if x.get("auto")), 0)
    else:
        i = next((n for n, x in enumerate(l) if x["n"] == (c.get("mix") or {}).get("n")), -1)
    return {"misturas": l, "escolhida": i, "mix": c.get("mix") if not c.get("auto", True) else None}


def le(espera=None):
    """espera: (chave, valor) que acabou de ser pedido - a central grava um instante depois."""
    ate = time.time() + 2.5
    while True:
        c = _json(VAR + "/tema.json")
        if not espera or c.get(espera[0]) == espera[1] or time.time() > ate:
            break
        time.sleep(0.1)
    return {"papel": c.get("papel", "azul"), "auto": bool(c.get("auto", True)), "matiz": c.get("matiz"),
            "fonte_auto": bool(c.get("fonte_auto", True)), "letra": "auto" if c.get("fonte_auto", True) else c.get("fonte_cor", "branca"),
            "papeis": _papeis(), "vivo": c.get("vivo", True) if os.path.isdir("/opt/caixinha2/qml/vivo") else None, "vivo_vel": c.get("vivo_vel", 1), **_misturas(c)}


def resumo():
    """Para o app acompanhar: qual papel e qual cor valem agora."""
    c = le()
    m = next((p["matiz"] for p in c["papeis"] if p["id"] == c["papel"]), 222)
    return {"id": c["papel"], "vivo": bool(c["vivo"]), "vel": c["vivo_vel"], "matiz": m if c["auto"] or c["matiz"] is None else c["matiz"], "mix": c["mix"]}


def muda(d, acao):
    ids = {p["id"] for p in _papeis()}
    if "papel" in d and d["papel"] in ids:
        pede, espera = "papel=" + d["papel"], ("papel", d["papel"])
    elif type(d.get("mix")) is int and 0 <= d["mix"] < 20:
        pede, espera = f"mix={d['mix']}", None
    elif d.get("letra") in ("auto", "branca", "preta"):
        pede, espera = "letra=" + d["letra"], ("fonte_auto", d["letra"] == "auto")
    elif type(d.get("vivo")) is bool:
        pede, espera = f"vivo={int(d['vivo'])}", ("vivo", d["vivo"])
    elif d.get("vivo_vel") in (0, 1, 2):
        pede, espera = f"vivo_vel={d['vivo_vel']}", ("vivo_vel", d["vivo_vel"])
    elif d.get("auto") is True:
        pede, espera = "auto=1", ("auto", True)
    elif "matiz" in d and (d["matiz"] == "cinza" or type(d["matiz"]) is int and 0 <= d["matiz"] < 360):
        pede, espera = f"matiz={d['matiz']}", ("matiz", d["matiz"])
    elif type(d.get("fonte_auto")) is bool:
        pede, espera = f"fonte={int(d['fonte_auto'])}", ("fonte_auto", d["fonte_auto"])
    elif str(d.get("apaga", "")).startswith("meu:") and d["apaga"] in ids:
        pede, espera = "apaga=" + d["apaga"], None
    else:
        raise Falha("Esse papel não existe mais")
    if not acao("tema", pede):
        raise Falha("A tela da caixinha não respondeu")
    if "mix" in d:
        time.sleep(.5)
        return le()
    if not espera:
        for _ in range(25):  # some da pasta quando a central apaga
            if d["apaga"] not in {p["id"] for p in _papeis()}:
                break
            time.sleep(0.1)
    return le(espera)


def imagem(pid):
    if pid == "azul":
        with open("/opt/caixinha2/papel/azul.jpg", "rb") as f:
            return f.read()
    if pid not in {p["id"] for p in _papeis()}:
        raise Falha("Esse papel não existe mais")
    base = pid.replace("meu:", "meu-").replace("/", "_")
    for p in (f"{VAR}/papeis-cache/{base}-720x1280.jpg", f"{VAR}/papeis-cache/{base}-1280x720.jpg",
              f"{VAR}/papeis-cache/{base}-320x230.jpg", f"{VAR}/papeis/{pid[4:]}" if pid.startswith("meu:") else ""):
        if p and os.path.isfile(p) and os.path.getsize(p) <= FOTO_MAX:
            with open(p, "rb") as f:
                return f.read()
    raise Falha("A imagem não abriu")


def foto(dados, acao):
    if dados[:3] != b"\xff\xd8\xff":
        raise Falha("Mande a foto em JPEG")
    d = VAR + "/papeis"
    os.makedirs(d, exist_ok=True)
    nome = time.strftime("foto-%Y%m%d-%H%M%S-") + secrets.token_hex(2) + ".jpg"
    tmp = f"{d}/.{nome}"
    with open(tmp, "wb") as f:
        f.write(dados)
    os.replace(tmp, f"{d}/{nome}")
    try:
        return muda({"papel": "meu:" + nome}, acao)
    except Falha:
        os.remove(f"{d}/{nome}")
        raise
