"""Contas dos monitores sem Qt: quem e cada um (pelo EDID, nunca pela porta) e o que ficou guardado para cada conjunto.

monitores.json: {"chaveA+chaveB": {"principal": chave, "mons": [{"id": chave, "x", "y", "w", "h", "nome"}]}}. O ultimo guardado fica no fim.
"cada", no mesmo arquivo: {chave: {"giro": 0, 90 ou 270, "tam": 30 a 130, "larga": false = 16:9 com barras pretas}}, o que e de um monitor so, em qualquer conjunto.
As contas de posicao sao as do QML (monitores.js e Encaixe.js); aqui elas chegam como "conta(funcao, *argumentos)"."""
import hashlib
import json
import os

MENOR, MAIOR = 30, 130      # 33 = um ponto por pixel em 4K; 50, em 2560x1440


def le(arq):
    try:
        with open(arq) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def grava(arq, d):
    with open(arq + ".tmp", "w") as f:
        json.dump(d, f)
    os.replace(arq + ".tmp", arq)


def edid(b):
    """(modelo, serie) do EDID, como o Qt le. ("", "") se nao for um EDID."""
    if len(b) < 128 or b[:8] != b"\x00\xff\xff\xff\xff\xff\xff\x00":
        return "", ""
    n = int.from_bytes(b[12:16], "little")
    t = {0xff: str(n) if n else ""}
    for o in (54, 72, 90, 108):
        if b[o:o + 3] == b"\0\0\0":
            t[b[o + 3]] = b[o + 5:o + 18].split(b"\n")[0].decode("ascii", "replace").strip()
    return t.get(0xfc) or t.get(0xfe, ""), t[0xff]


def tam_bom(b, pw, ph):
    """O tamanho que o Windows recomendaria, pelos centimetros do EDID: de 25 em 25% sobre 96 pontos por polegada, nunca menos de um ponto por pixel.
    Aqui 100 = 720 pontos no lado curto. TV (mais de 45 polegadas) e monitor que nao diz a medida: 100."""
    cw, ch = (b[21], b[22]) if len(b) >= 128 and b[:8] == b"\x00\xff\xff\xff\xff\xff\xff\x00" else (0, 0)
    if not cw or not ch or (cw * cw + ch * ch) ** .5 / 2.54 > 45:
        return 100
    escala = max(1, round(max(pw, ph) / (max(cw, ch) / 2.54) / 96 * 4 - .1) / 4)
    return max(MENOR, min(MAIOR, round(72000 * escala / min(pw, ph))))


def chaves(quem):
    """quem: [(porta, modelo, serie)] -> uma chave para cada. Dois iguais e sem numero de serie: na ordem das portas."""
    r, ja = {}, {}
    for porta, modelo, serie in sorted(quem):
        k = f"{modelo or 'sem nome'}-{hashlib.sha1(serie.encode()).hexdigest()[:8]}" if modelo or serie else "porta " + porta
        ja[k] = ja.get(k, 0) + 1
        r[porta] = k if ja[k] == 1 else f"{k} #{ja[k]}"
    return [r[q[0]] for q in quem]


def monta(telas, casa):
    """telas: [(porta, largura, altura, modelo, chave)] em pixels, a da Caixinha primeiro; casa: (w, h, giro) dela em pontos."""
    r, x = [], 0
    for i, (porta, pw, ph, modelo, chave) in enumerate(telas):
        w, h, g = casa if not i else (round(pw * 720 / ph / 2) * 2, 720, 0)
        r.append({"id": porta, "nome": modelo or f"Monitor {i + 1}", "num": i + 1, "edid": chave, "px": [pw, ph], "w": w, "h": h, "x": x, "y": 0, "giro": g, "area": [0, 0, pw, ph]})
        x += w
    return {"principal": telas[0][0] if telas else "", "mons": r}


def de_cada(todas, chave, bom=100):
    """(giro, tamanho, tela larga) deste monitor; na horizontal, no tamanho bom para ele e com a imagem toda se nada foi guardado ou se nao serve."""
    d = todas.get("cada")
    d = d.get(chave) if isinstance(d, dict) else None
    d = d if isinstance(d, dict) else {}
    g, t = d.get("giro"), d.get("tam")
    return g if g in (0, 90, 270) and not isinstance(g, bool) else 0, t if type(t) is int and MENOR <= t <= MAIOR else bom, d.get("larga") is not False


def poe_cada(todas, chave, giro, tam, larga=True):
    d = todas.get("cada") if isinstance(todas.get("cada"), dict) else {}
    return {"cada": {**d, chave: {"giro": giro, "tam": tam, "larga": larga}}, **{a: b for a, b in todas.items() if a != "cada"}}


def area(pw, ph, larga):
    """Os pixels usados: todos, ou 16:9 no meio, sem esticar (1920x1080 em 2560x1080). Monitor 16:9 ou mais estreito usa sempre todos."""
    w = round(ph * 16 / 9 / 2) * 2
    return [0, 0, pw, ph] if larga or w > pw * .98 else [(pw - w) // 2, 0, w, ph]


def veste(mesa, todas, conta):
    """O segundo com o giro e o tamanho dele. A Caixinha continua com os de Ajustes > Tela."""
    r = []
    for i, m in enumerate(mesa["mons"]):
        g, t, l = de_cada(todas, m["edid"], m.get("tamBom", 100))
        a = area(*m["px"], l)
        r.append({**m, "giro": g, "tam": t, "larga": l, "area": a, **conta("pontos", *a[2:], g, t)} if i else m)
    for a, b in zip(r, r[1:]):
        b["x"] = a["x"] + a["w"]
    return {**mesa, "mons": r}


def _por_chave(mons):
    return [{**m, "id": m["edid"]} for m in mons]


def arruma(mesa, todas, conta):
    """A mesa com a posicao e o principal guardados para estes monitores. Nada guardado, ou guardado que nao serve: lado a lado."""
    mons = _por_chave(mesa["mons"])
    if not mons:
        return mesa
    v = todas.get(conta("chave", mons))
    if isinstance(v, dict) and isinstance(v.get("mons"), list):      # a Caixinha virou ou mudou de escala: continua do mesmo lado
        todas = {conta("chave", mons): {**v, "mons": conta("refaz", v["mons"], mons) or v["mons"]}}
    e = conta("carrega", todas, mons)
    porta = {m["edid"]: m["id"] for m in mesa["mons"]}
    x0, y0 = e["mons"][0]["x"], e["mons"][0]["y"]      # a Caixinha fica sempre em 0,0
    return {"principal": porta[e["principal"]], "mons": [{**m, "x": round(n["x"] - x0), "y": round(n["y"] - y0)} for m, n in zip(mesa["mons"], e["mons"])]}


def troca(mesa, lugares, principal):
    """O que a pagina mandou: lugares = [{"id", "x", "y"}], um para cada monitor de agora. None se nao servir."""
    try:
        l = {m["id"]: (round(m["x"]), round(m["y"])) for m in lugares}
    except (TypeError, KeyError, ValueError, OverflowError):
        return None
    if set(l) != {m["id"] for m in mesa["mons"]} or principal not in l:
        return None
    return {"principal": principal, "mons": [{**m, "x": l[m["id"]][0], "y": l[m["id"]][1]} for m in mesa["mons"]]}


def guarda(todas, mesa, conta):
    """O arquivo novo, ou None se a arrumacao nao vale (um em cima do outro, ou longe demais)."""
    mons = _por_chave(mesa["mons"])
    if not conta("mesaValida", mons):
        return None
    k = conta("chave", mons)
    novo = conta("guarda", {}, {"principal": next(m["edid"] for m in mesa["mons"] if m["id"] == mesa["principal"]), "mons": mons})[k]
    novo["mons"] = [{**n, "w": m["w"], "h": m["h"], "nome": m["nome"]} for n, m in zip(novo["mons"], mons)]
    return {**{a: b for a, b in todas.items() if a != k}, k: novo}


def nome_do_outro(todas, eu):
    """O segundo monitor esta apagado: como ele se chamava da ultima vez."""
    for v in reversed([v for k, v in todas.items() if k != "cada"]):
        for m in (v.get("mons") if isinstance(v, dict) and isinstance(v.get("mons"), list) else []):
            if isinstance(m, dict) and m.get("id") != eu and isinstance(m.get("nome"), str) and m["nome"] != "Caixinha":
                return m["nome"]
    return ""
