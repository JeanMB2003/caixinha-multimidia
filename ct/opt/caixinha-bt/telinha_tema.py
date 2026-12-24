"""Cores e imagens do tema da caixinha no formato da telinha (ESP32). Roda so quando algo muda e sai: o modulo de
tema carrega o GTK, que nao precisa ficar na memoria do servico.

Uso: telinha_tema.py <pasta> <json da escolha>   -> grava papel.bin e minis.bin na pasta e escreve um JSON (tema)
Imagem: paleta de 256 cores RGB565 (512 bytes) + um byte por ponto.  papel 320x240, minis 64x48 uma embaixo da outra.
"""
import json
import os
import sys
import zlib

sys.path.insert(0, "/opt/multimidia")
from PIL import Image, ImageOps, ImageStat  # noqa: E402

import tema  # noqa: E402

AZUL = "/opt/caixinha2/papel/azul.jpg"
W, H, MW, MH, MAX_MINIS = 320, 240, 64, 48, 16


def mistura(a, b, f):
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def hexa(c):
    return "%02x%02x%02x" % tuple(max(0, min(255, round(x * 255))) for x in c)


def abre(p, w, h):
    im = Image.open(p)
    im.draft("RGB", (w * 2, h * 2))     # JPEG grande: ja le reduzido
    return ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), (w, h), Image.LANCZOS)


def escurece(im):
    """Papel claro: escurece para o relogio branco continuar legivel."""
    lum = ImageStat.Stat(im.convert("L")).mean[0]
    return im.point(lambda v: int(v * 105 / lum)) if lum > 125 else im


def indexada(im):
    q = im.quantize(256, dither=Image.Dither.FLOYDSTEINBERG)
    pal = (q.getpalette() or [])[:768]
    pal += [0] * (768 - len(pal))
    out = bytearray()
    for i in range(0, 768, 3):
        v = (pal[i] >> 3) << 11 | (pal[i + 1] >> 2) << 5 | pal[i + 2] >> 3
        out += v.to_bytes(2, "little")
    return bytes(out) + q.tobytes()


def grava(arq, dados):
    with open(arq + ".tmp", "wb") as f:
        f.write(dados)
    os.replace(arq + ".tmp", arq)
    return {"id": zlib.crc32(dados) or 1, "n": len(dados)}


def minis(pasta, lista):
    """So refaz quando a lista de papeis muda."""
    chave = [[i, int(os.path.getmtime(p)) if p else 0] for i, _n, p in lista]
    arq, info = os.path.join(pasta, "minis.bin"), os.path.join(pasta, "minis.json")
    try:
        d = json.load(open(info))
        if d["chave"] == chave and os.path.getsize(arq) == d["img"]["n"]:
            return d["img"]
    except (OSError, ValueError, KeyError):
        pass
    tira = Image.new("RGB", (MW, MH * len(lista)), (0x12, 0x40, 0xA8))
    for k, (_i, _n, p) in enumerate(lista):
        if p:
            try:
                tira.paste(abre(p, MW, MH), (0, k * MH))
            except OSError as e:
                print("mini:", p, e, file=sys.stderr)
    img = grava(arq, indexada(tira))
    with open(info, "w") as f:
        json.dump({"chave": chave, "img": img}, f)
    return img


def main():
    pasta, esc = sys.argv[1], json.loads(sys.argv[2])
    tema._le()
    if not esc.get("igual", True):
        ids = [i for i, _n, _p in tema.papeis()]
        if esc.get("papel") in ids:
            tema._conf["papel"] = esc["papel"]
        m = esc.get("matiz")
        tema._conf.update(auto=m is None, matiz=m)
    c = tema.cor
    fundo, branco, preto = c("#042C53"), (1, 1, 1), (0, 0, 0)
    out = {"f": hexa(fundo), "c": hexa(mistura(fundo, branco, .12)), "d": hexa(mistura(fundo, branco, .27)),
           "a": hexa(c("#6CCBFF")), "t": hexa(c("#B5D4F4")), "s": hexa(c("#2F6FE4")),
           "b": hexa(mistura(fundo, preto, .42)), "papel": None}
    lista = tema.papeis()
    atual = tema.conf()["papel"]
    cur = next(((i, p) for i, _n, p in lista if i == atual), (None, None))
    if cur[0] == "azul" and not cur[1] and os.path.exists(AZUL):
        cur = ("azul", AZUL)            # o padrao da 2.0 tambem e uma imagem
    # o atual entra sempre na tira, mesmo se houver mais papeis do que cabem
    curta = lista[:MAX_MINIS]
    if cur[0] and cur[0] not in [i for i, _n, _p in curta]:
        curta[-1] = next(x for x in lista if x[0] == cur[0])
    if cur[1] and not tema.noturno() and not esc.get("so_cor"):
        out["papel"] = grava(os.path.join(pasta, "papel.bin"), indexada(escurece(abre(cur[1], W, H))))
    out["minis"] = minis(pasta, curta)
    out["papeis"] = [i for i, _n, _p in curta]
    out["atual"] = out["papeis"].index(cur[0]) if cur[0] in out["papeis"] else -1
    print(json.dumps(out, ensure_ascii=False))


main()
