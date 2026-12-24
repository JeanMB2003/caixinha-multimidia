"""Resolucao do monitor: escolher, testar por 15 segundos e so entao guardar. O sobe.sh pede a configuracao antes de abrir a interface.

tela-modo.json: {"modo": "1920x1080", "antes": "", "tenta": 0}. tenta 1 = acabou de escolher; 2 = na tela, esperando a pessoa confirmar."""
import glob
import json
import os
import re
import sys

ARQ = os.path.join(os.environ.get("CX_VAR", "/var/lib/multimidia"), "tela-modo.json")
RUN = os.environ.get("XDG_RUNTIME_DIR", "/run/som")
DRM = os.environ.get("CX_DRM", "/sys/class/drm")      # os testes usam outra pasta


def le():
    try:
        with open(ARQ) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def grava(d):
    with open(ARQ + ".tmp", "w") as f:
        json.dump(d, f)
    os.replace(ARQ + ".tmp", ARQ)


def ligadas(placa):
    """Saidas com monitor nesta placa. HDMI primeiro: um cabo DisplayPort a mais nao pode tomar o lugar da tela da caixinha."""
    r = []
    for d in glob.glob(f"{DRM}/{placa}-*"):
        try:
            with open(f"{d}/status") as f:
                if f.read().strip() == "connected":
                    r.append(os.path.basename(d)[len(placa) + 1:])
        except OSError:
            pass
    return sorted(r, key=lambda n: (not n.startswith("HDMI"), n))


def nome_qt(nome):
    """HDMI-A-3 -> HDMI3, DVI-D-1 -> DVI1: como o Qt chama a saida."""
    q = re.fullmatch(r"([A-Za-z]+)(?:-[A-Z])?-(\d+)", nome)
    return q[1] + q[2] if q else ""


def saida():
    """("card1", "HDMI-A-2") da tela em uso."""
    try:
        with open(f"{RUN}/tela-modo") as f:
            m = re.match(r"hdmi (\S+) (card\d+)", f.read())
        return (m[2], m[1]) if m else ("", "")
    except OSError:
        return "", ""


def modos():
    """Resolucoes 16:9 do monitor, da maior para a menor; a primeira da lista do monitor e a dele."""
    placa, nome = saida()
    try:
        with open(f"{DRM}/{placa}-{nome}/modes") as f:
            l = [x.strip() for x in f if re.fullmatch(r"\d+x\d+", x.strip())]
    except OSError:
        return {"lista": [], "dele": ""}
    s = {m for m in l if (lambda w, h: w * 9 == h * 16 and w >= 1280)(*map(int, m.split("x")))}
    return {"lista": sorted(s, key=lambda m: -int(m.split("x")[0])), "dele": l[0] if l else ""}


def escolhe(m):
    d = le()
    if m and m not in modos()["lista"]:
        return False
    grava({"modo": m, "antes": d.get("modo", ""), "tenta": 1})
    return True


def confirma():
    grava({"modo": le().get("modo", ""), "antes": "", "tenta": 0})


def volta():
    grava({"modo": le().get("antes", ""), "antes": "", "tenta": 0})


def config(placa, nome):
    """Texto do eglfs.json. Quem ja estava em teste e reiniciou sem confirmar perde a vez."""
    d = le()
    if d.get("tenta") == 1:
        grava({**d, "tenta": 2})
    elif d.get("tenta"):
        volta()
        d = le()
    c = {"device": placa, "hwcursor": False, "pbuffers": True}
    eu = nome_qt(nome)
    s = [{"name": eu, "mode": d["modo"]}] if d.get("modo") and eu and glob.glob(f"{DRM}/*-{nome}") else []
    # sem isto o Qt acende todos os monitores e escolhe sozinho em qual a interface aparece
    todas = ligadas(os.path.basename(placa))
    if nome in todas:
        s += [{"name": nome_qt(o), "mode": "off"} for o in todas if o != nome and nome_qt(o)]
    if s:
        c["outputs"] = s
    return json.dumps(c)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        print(config(sys.argv[1], sys.argv[2]))
    else:      # so a placa: diz em qual saida a interface vai
        print("".join(ligadas(os.path.basename(sys.argv[1]))[:1]))
