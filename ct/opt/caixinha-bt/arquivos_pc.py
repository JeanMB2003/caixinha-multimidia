# -*- coding: utf-8 -*-
"""O que a pagina Arquivos do PC mostra alem das pastas: recentes, cada tipo, busca, lixeira e miniaturas.
Usa os mesmos modulos do app Arquivos da caixinha 2.0; na 1.0 eles nao existem e o PC fica so com as pastas."""
import heapq
import io
import os
import subprocess
import sys
import threading
import unicodedata

from sistema_pc import Falha

DOIS = "/opt/caixinha2"
if DOIS not in sys.path:
    sys.path.append(DOIS)
try:
    from arquivos import capas, disco, lixeira
except ImportError:
    capas = disco = lixeira = None
_uma = threading.Semaphore(2)      # miniaturas ao mesmo tempo


def tem():
    return disco is not None


def _tudo(pastas):
    """(caminho no PC, caminho de verdade, stat) de cada arquivo compartilhado; os papeis de parede ficam de fora."""
    for nome, alvo in pastas.items():
        if nome != "Papéis de parede" and os.path.isdir(alvo):
            for p, st in disco.anda(os.path.realpath(alvo)):
                yield nome + p[len(os.path.realpath(alvo)):], p, st


def _ficha(rel, p, st):
    return {"nome": os.path.basename(p), "p": rel, "pasta": False, "tam": st.st_size, "quando": int(st.st_mtime), "t": disco.tipo(p)}


def _lixo():
    return [{"nome": f["n"], "id": os.path.basename(f["p"]), "pasta": f["t"] == "pasta", "t": f["t"], "tam": f["b"], "quando": int(f["quando"]), "dias": f["dias"],
             "de": os.path.basename(os.path.dirname(f["de"]))} for f in lixeira.itens() if f["p"].startswith(disco.CASA + "/")]


def _simples(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))


def lista(qual, pastas):
    if not tem():
        raise Falha("Atualize a caixinha para ver isso daqui")
    if qual == ":inicio":
        tudo, soma = [], {}
        for x in _tudo(pastas):
            tudo.append(x)
            t = disco.tipo(x[1])
            soma[t] = soma.get(t, 0) + 1
        novos = heapq.nlargest(12, tudo, key=lambda x: x[2].st_mtime)
        return {"recentes": [_ficha(*x) for x in novos], "tipos": soma, "lixo": lixeira.conta()}
    if qual == ":lixeira":
        return {"itens": _lixo()[:3000]}
    if qual.startswith(":tipo:"):
        r = [_ficha(*x) for x in _tudo(pastas) if disco.tipo(x[1]) == qual[6:]]
        return {"itens": sorted(r, key=lambda f: -f["quando"])[:3000]}
    if qual.startswith(":busca:"):
        q = _simples(qual[7:]).split()
        r = [_ficha(*x) for x in _tudo(pastas) if q and all(w in _simples(os.path.basename(x[1])) for w in q)]
        return {"itens": sorted(r, key=lambda f: f["nome"].lower())[:500]}
    raise Falha("Pedido inválido")


def _na_lixeira(i):
    if not tem() or "/" in str(i):
        raise Falha("Pedido inválido")
    p = next((f["p"] for f in lixeira.itens() if os.path.basename(f["p"]) == i and f["p"].startswith(disco.CASA + "/")), None)
    if not p:
        raise Falha("Não está mais na lixeira")
    return p


def joga(p):
    """Para a lixeira. False = aqui nao da (papel de parede, caixinha antiga): quem chamou apaga de vez."""
    if not tem() or not disco.pode_mexer(p):
        return False
    lixeira.joga(p)
    return True


def mexe(d):
    if d["op"] == "voltar":
        for i in d.get("ids") or []:
            lixeira.recupera(_na_lixeira(i))
    elif d["op"] == "esvaziar":
        if not tem():
            raise Falha("Pedido inválido")
        lixeira.esvazia({_na_lixeira(i) for i in d["ids"]} if d.get("ids") else {f["p"] for f in lixeira.itens() if f["p"].startswith(disco.CASA + "/")})
    return {"ok": True}


def mini(p):
    """JPEG pequeno da foto ou do video, guardado junto das capas da tela."""
    if not tem() or not os.path.isfile(p) or disco.tipo(p) not in ("img", "vid"):
        raise Falha("Sem miniatura")
    from PIL import Image, ImageOps
    c = capas.Capas.__new__(capas.Capas)
    os.makedirs(capas.CACHE, mode=0o700, exist_ok=True)
    guarda = os.path.join(capas.CACHE, c._chave(p))
    with _uma:
        try:
            if os.path.exists(guarda + ".pc.jpg"):
                with open(guarda + ".pc.jpg", "rb") as f:
                    return f.read()
            de = p
            if disco.tipo(p) == "vid":
                de = guarda + ".jpg"
                if not os.path.exists(de):
                    import json
                    subprocess.run([sys.executable, DOIS + "/arquivos/espia.py"], input=json.dumps({"p": p, "img": de}) + "\n", text=True, timeout=20,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            with Image.open(de) as im:
                im.draft("RGB", (640, 640))
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail((400, 400))
                b = io.BytesIO()
                im.save(b, "JPEG", quality=82)
        except (OSError, ValueError, subprocess.SubprocessError, Image.DecompressionBombError):
            raise Falha("Sem miniatura") from None
        with open(guarda + ".pc.tmp", "wb") as f:
            f.write(b.getvalue())
        os.replace(guarda + ".pc.tmp", guarda + ".pc.jpg")
        return b.getvalue()
