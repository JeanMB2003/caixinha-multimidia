"""Onde fica cada coisa na tela inicial (inicio2.json): uma arrumacao para a tela em pe e outra para a deitada.
item = {uid, tipo, pag, col, lin, lw, lh, fixo, cfg}"""
import os

from partes.arquivos import le

ARQ = os.environ.get("CX_ARRUMACAO", "inicio2.json")   # os testes usam outro arquivo


def _i(tipo, pag, col, lin, lw, lh, fixo=False, **cfg):
    return {"tipo": tipo, "pag": pag, "col": col, "lin": lin, "lw": lw, "lh": lh, "fixo": fixo, "cfg": cfg}


def _de_antes(instalados):
    """Primeira vez: aproveita os apps, aparelhos e links que ja estavam na tela inicial antiga."""
    velho = [i for i in le("inicio.json", []) if isinstance(i, str)]
    luzes = [i[3:] for i in velho if i.startswith("ha:")]
    apps = [i for i in velho if i in instalados]
    links = [s for p in le("links.json", {}).get("paginas", []) for s in p if s]
    deck = [s["entity_id"] for p in le("casa.json", {}).get("deck", []) for s in p or [] if s and not str(s.get("entity_id", "")).startswith("frigate.")]
    casa = list(dict.fromkeys(luzes + deck))
    return luzes, apps, links, casa


def padrao(deitada, instalados):
    luzes, apps, links, casa = _de_antes(instalados)
    ap = lambda n: apps[n] if n < len(apps) else None  # noqa: E731
    out, ic = [], (130, 124)
    if deitada:
        out += [_i("relogio", 0, 0, 0, 560, 200, True, estilo="fino"), _i("musica", 0, 0, 3, 510, 96, estilo="pilula"), _i("camera", 0, 6, 0, 424, 270, estilo="uma")]
        out += [_i("luz", 0, 11, 2 * n, 236, 128, estilo="botao", aparelho=e) for n, e in enumerate(luzes[:2])]
        out += [_i("app", 0, c, 5, *ic, app=ap(n)) for n, c in enumerate((0, 2, 4, 12)) if ap(n)] + [_i("alertas", 0, 6, 4, 330, 274)]
        out += [_i("casa", 1, 0, 0, 510, 286, aparelhos=casa[:6]), _i("eventos", 1, 6, 0, 330, 436), _i("relogio", 1, 10, 0, 264, 264, estilo="ponteiros"), _i("servidor", 1, 10, 4, 336, 132, estilo="barras")]
        return _numera(out)
    out += [_i("relogio", 0, 0, 0, 656, 214, True, estilo="fino"), _i("musica", 0, 0, 3, 600, 100, estilo="pilula"), _i("camera", 0, 0, 5, 404, 228, estilo="uma")]
    out += [_i("luz", 0, 5, 5, 232, 230, estilo="dupla", aparelhos=luzes[:2])] if luzes else []
    out += [_i("alertas", 0, 0, 8, 320, 300)]
    out += [_i("app", 0, c, l, *ic, app=ap(n)) for n, (c, l) in enumerate(((4, 8), (6, 8), (4, 10), (6, 10), (0, 12), (2, 12), (4, 12), (6, 12))) if ap(n)]
    out += [_i("casa", 1, 0, 0, 656, 304, aparelhos=casa[:6]), _i("eventos", 1, 0, 4, 320, 474), _i("relogio", 1, 4, 4, 280, 280, estilo="ponteiros")]
    out += [_i("luz", 1, 4, 8, 320, 136, estilo="brilho", aparelho=luzes[0])] if luzes else []
    out += [_i("app", 1, 2 * (n % 4), 10 + 2 * (n // 4), *ic, app=ap(n + 8)) for n in range(8) if ap(n + 8)]
    out += [_i("servidor", 2, 0, 0, 656, 216, estilo="aneis"), _i("maquinas", 2, 0, 3, 656, 470, estilo="completo"), _i("discos", 2, 0, 9, 404, 136), _i("relogio", 2, 5, 9, 232, 136, estilo="cartao")]
    out += [_i("link", 2, 2 * n, 11, *ic, nome=s.get("nome") or s["url"], url=s["url"], glifo=s.get("glifo") or "public") for n, s in enumerate(links[:4])]
    return _numera(out)


ICONES = ("app", "link", "pasta", "camicone")


CASA = ((84, 82), (88, 76))        # largura e altura de uma casa: em pe, deitada


def adapta(itens, deitada, cols=0, lins=0, mesma=False):
    """Os mesmos widgets na outra posicao da tela: o que estava em cima vai para a esquerda e o de baixo para a direita (ou o contrario)."""
    pw, ph = CASA[deitada]
    cols, lins = cols or (14 if deitada else 8), lins or (8 if deitada else 14)
    pag, out, sobra = 0, [], []
    paginas = sorted({i.get("pag", 0) for i in itens})
    while paginas or sobra:
        desta = sobra + sorted((i for i in itens if paginas and i.get("pag", 0) == paginas[0]), key=lambda i: (i["tipo"] in ICONES, i["lin"], i["col"]))
        paginas, sobra, cheio = paginas[1:], [], set()
        for i in desta:
            lw, lh = min(i["lw"], cols * pw - 16), min(i["lh"], lins * ph - 12)
            cw, ch = min(cols, -int(-(lw + 8) // pw)), min(lins, -int(-(lh + 6) // ph))
            c0, l0 = (i["col"], i["lin"]) if mesma else (i["col"] + (8 if i["lin"] >= 7 else 0), i["lin"] % 7) if deitada else (i["col"] % 7, i["lin"] + (7 if i["col"] >= 7 else 0))
            vagas = [((x - c0) ** 2 + (y - l0) ** 2, x, y) for y in range(lins - ch + 1) for x in range(cols - cw + 1)
                     if not any((a, b) in cheio for a in range(x, x + cw) for b in range(y, y + ch))]
            if i["tipo"] in ICONES:      # os icones ficam juntos e alinhados, no espaco que os widgets deixaram
                vagas = [(y % 2, x % 2, y, x, y) if not deitada else (x % 2, y % 2, x // 2, x, y) for _, x, y in vagas]
                vagas = [(v[:3], v[3], v[4]) for v in vagas]
            if not vagas:
                sobra.append(i)
                continue
            _, x, y = min(vagas)
            cheio.update((a, b) for a in range(x, x + cw) for b in range(y, y + ch))
            out.append({**i, "pag": pag, "col": x, "lin": y, "lw": lw, "lh": lh, "livre": False, "dx": 0, "dy": 0})
        pag += 1
    return out


def _numera(l):
    return [{"uid": f"w{n}", **i} for n, i in enumerate(l, 1)]


def abre(d, modo, instalados, cols=0, lins=0):
    """d: o arquivo ja lido (paginas.abre). modo: "pe" ou "deitada". Devolve (itens, arrumou): arrumou = os numeros das paginas sao novos."""
    l = d.get(modo)
    if isinstance(l, list) and all(isinstance(i, dict) and "uid" in i and "tipo" in i for i in l):
        cw, ch = CASA[modo == "deitada"]
        if not cols or all(i["col"] * cw + i["lw"] <= cols * cw + 8 and i["lin"] * ch + i["lh"] <= lins * ch + 8 for i in l):
            return l, False
        return adapta(l, modo == "deitada", cols, lins, True), True      # a escala aumentou e nem tudo cabe mais onde estava
    outro = d.get("pe" if modo == "deitada" else "deitada")
    if isinstance(outro, list) and outro:      # nunca arrumada nesta posicao: acompanha a outra, ate a pessoa mexer
        return adapta(outro, modo == "deitada", cols, lins), True
    return padrao(modo == "deitada", instalados), True


def links():
    return [{"nome": s.get("nome") or s["url"], "url": s["url"], "glifo": s.get("glifo") or "public"} for p in le("links.json", {}).get("paginas", []) for s in p if s]
