"""O que ocupa espaco: por tipo, os grandes e os repetidos."""
import hashlib
import os
import shutil
import subprocess

from arquivos import disco, lixeira

NOMES = {"vid": "Vídeos", "img": "Imagens", "mus": "Áudio", "doc": "Documentos", "zip": "Compactados", "app": "Instaladores"}
GRANDE = 100 << 20


def discos():
    r = []
    for p in disco.raizes():
        try:
            u = shutil.disk_usage(p)
        except OSError:
            continue
        r.append({"p": p, "n": "Memória da caixinha" if p == disco.CASA else os.path.basename(p) or "Pendrive", "casa": p == disco.CASA,
                  "parte": u.used / u.total if u.total else 0, "txt": f"{disco.bytes_txt(u.used)} de {disco.bytes_txt(u.total)} usados"})
    return r


def _du(*ps):
    ps = [p for p in ps if os.path.isdir(p)]
    try:
        r = subprocess.run(["du", "-scxB1", *ps], capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
        return int(r[-1].split()[0]) if r else 0
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return 0


def mapa():
    soma = dict.fromkeys(NOMES, 0)
    for p, st in disco.anda():
        t = disco.tipo(p)
        if t in soma:
            soma[t] += st.st_size
    u = shutil.disk_usage(disco.CASA)
    l = [{"t": t, "n": NOMES[t], "b": b, "lugar": "tipo:" + t} for t, b in soma.items()]
    casa = os.path.expanduser("~")
    l.append({"t": "sis", "n": "Apps e sistema", "b": _du("/usr", "/opt", casa + "/.local/share/flatpak", casa + "/.var"), "lugar": ""})
    l.append({"t": "lixo", "n": "Lixeira", "b": sum(_du(f["p"]) if f["t"] == "pasta" else f["b"] for f in lixeira.itens()), "lugar": "lixeira"})
    l.append({"t": "outro", "n": "Outros", "b": max(0, u.used - sum(x["b"] for x in l)), "lugar": ""})
    for x in l:
        x["g"], x["parte"] = disco.bytes_txt(x["b"]), x["b"] / u.total
    return {"usado": u.used / u.total, "txt": f"{disco.bytes_txt(u.used)} de {disco.bytes_txt(u.total)}", "tipos": sorted(l, key=lambda x: -x["b"])}


def grandes():
    return [disco.ficha(p, st) for p, st in sorted(((p, st) for p, st in disco.anda() if st.st_size >= GRANDE), key=lambda x: -x[1].st_size)[:200]]


def _marca(p, tudo):
    h = hashlib.sha1(usedforsecurity=False)
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
            if not tudo:
                break
    return h.digest()


def repetidos():
    """As copias (sem o primeiro de cada grupo, que fica): confere o arquivo inteiro, nao so o nome."""
    por = {}
    for p, st in disco.anda():
        if st.st_size > 50000 and not os.path.islink(p):
            por.setdefault(st.st_size, []).append((st.st_mtime, p))
    r = []
    for g in (g for g in por.values() if len(g) > 1):
        for tudo in (False, True):
            sub = {}
            for x in g:
                try:
                    sub.setdefault(_marca(x[1], tudo), []).append(x)
                except OSError:
                    pass
            g = [x for l in sub.values() if len(l) > 1 for x in l]
        for l in (sorted(l, key=lambda x: (x[0], len(x[1]), x[1])) for l in sub.values() if len(l) > 1):
            for _m, p in l[1:]:
                f = disco.ficha(p)
                if f:
                    r.append({**f, "q": "igual a " + os.path.basename(l[0][1])})
    return r
