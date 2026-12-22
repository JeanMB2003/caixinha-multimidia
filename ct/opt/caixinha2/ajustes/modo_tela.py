"""Resolucao do monitor: escolher, testar por 15 segundos e so entao guardar. O sobe.sh pede a configuracao antes de abrir a interface.

tela-modo.json: {"modo": "1920x1080", "antes": "", "tenta": 0}. tenta 1 = acabou de escolher; 2 = na tela, esperando a pessoa confirmar."""
import glob
import json
import os
import re
import sys

ARQ = os.path.join(os.environ.get("CX_VAR", "/var/lib/multimidia"), "tela-modo.json")
RUN = os.environ.get("XDG_RUNTIME_DIR", "/run/som")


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
        with open(f"/sys/class/drm/{placa}-{nome}/modes") as f:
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
    q = re.fullmatch(r"([A-Za-z]+)(?:-[A-Z])?-(\d+)", nome)
    if d.get("modo") and q and glob.glob(f"/sys/class/drm/*-{nome}"):
        c["outputs"] = [{"name": q[1] + q[2], "mode": d["modo"]}]
    return json.dumps(c)


if __name__ == "__main__":
    print(config(sys.argv[1], sys.argv[2]))
