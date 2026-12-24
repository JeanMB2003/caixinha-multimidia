"""A luz da casa e uma coisa, o aparelho Tuya e outra. A luz tem numero proprio, nome e comodo, e fica; o ID e a chave podem trocar.
Aqui so ha contas sobre os dados: quem grava e liga e o motor."""
import secrets

import funcoes

COM_TECLA = ("int", "tom", "lam")      # um pode entrar no lugar do outro: todos ligam e desligam
TUYA = ("id", "chave", "produto", "modelo", "categoria", "local", "central", "tipo")      # o que troca
SABE = {"brilho": "Brilho", "tom": "Tom", "cor": "Cor", "consumo": "Consumo"}


def numero(usados=()):
    while True:
        n = secrets.token_hex(6)
        if n not in usados:
            return n


def teclas(a, vals):
    """Os numeros Tuya que ligam e desligam alguma coisa."""
    return [f["dp"] for f in funcoes.lista(a, vals) if f.get("tecla")] if a["tipo"] in COM_TECLA else []


def sabe(a, vals):
    ks = {"consumo" if f["k"] == "le" else f["k"] for f in funcoes.lista(a, vals)} if a["tipo"] in COM_TECLA else set()
    return [k for k in SABE if k in ks]


def numera(a, vals):
    """Da numero a cada tecla que ainda nao tem e lembra o que o aparelho faz (serve quando ele ja sumiu). -> mudou?"""
    mudou = False
    for d in teclas(a, vals) or [d for d, c in (a.get("teclas") or {}).items() if a["tipo"] == "out" and _uso(a, c) != "nao"]:
        c = a.setdefault("teclas", {}).setdefault(d, {})
        if not c.get("num"):
            c["num"] = numero(); mudou = True
    s = sabe(a, vals)
    if vals and a["tipo"] in COM_TECLA and a.get("sabe") != s:
        a["sabe"] = s; mudou = True
    return mudou


def migra(meus):
    """Arquivo de antes dos numeros: as teclas que a pessoa ja configurou ganham o seu, mesmo com o aparelho fora do ar. -> mudou?"""
    cs = [c for a in meus.values() if a["tipo"] in COM_TECLA + ("out",) for c in (a.get("teclas") or {}).values() if not c.get("num") and (a["tipo"] != "out" or _uso(a, c) != "nao")]
    for c in cs:
        c["num"] = numero()
    return bool(cs)


def _uso(a, c):
    """O mesmo que funcoes.lista diz: interruptor e luz ate dizerem que nao, tomada e tomada, e no "outro" so vale o que a pessoa marcou."""
    return "luz" if a["tipo"] == "lam" else c.get("uso") or {"int": "luz", "tom": "tomada"}.get(a["tipo"], "nao")


def luzes(a, vals=None, ligado=False):
    """O que esta casa liga e desliga, com o nome e o comodo que a pessoa conhece. E a lista de quem fala com as luzes (Quiron, Alexa).
    uso: luz ou tomada. dp vazio: ficou esperando tecla. v: o ultimo valor visto, ou None; so vale como atual se ligado."""
    if a["tipo"] not in COM_TECLA + ("out",):
        return []
    com = [(d, c, _uso(a, c)) for d, c in sorted((a.get("teclas") or {}).items(), key=lambda x: int(x[0])) if c.get("num") and _uso(a, c) != "nao"]
    quantas, r = [u for *_, u in com].count("luz"), []
    for d, c, u in com:
        n, area, v = funcoes.proprio(c), c.get("area") or a.get("area") or "", (vals or {}).get(d)
        if not n:      # sem nome proprio: o do aparelho, e a tecla se houver mais de uma
            n = f"Função {d}" if a["tipo"] == "out" else a["nome"] if (quantas if u == "luz" else len(com)) == 1 else f"{a['nome']} tecla {d}"
        r.append({"num": c["num"], "nome": n, "area": area, "apelidos": c.get("apelidos") or [], "uso": u, "dp": d, "ligado": bool(ligado), "v": v if isinstance(v, bool) else None})
    return r + [{"num": c["num"], "nome": c.get("nome") or a["nome"], "area": c.get("area") or a.get("area") or "", "apelidos": c.get("apelidos") or [], "uso": c.get("uso") or "luz", "dp": "", "ligado": False, "v": None} for c in a.get("espera") or []]


def serve(a, n):
    return a["tipo"] == n["tipo"] or a["tipo"] in COM_TECLA and n["tipo"] in COM_TECLA


def mapa(a, dps):
    """Sugestao: a mesma tecla de antes; quem ficou sem, a primeira livre."""
    ls = luzes(a) if a["tipo"] in COM_TECLA else []      # no "outro" as funcoes ficam nos mesmos numeros
    m = {l["num"]: l["dp"] for l in ls if l["dp"] in dps}
    for l in ls:
        if l["num"] not in m:
            m[l["num"]] = next((d for d in dps if d not in m.values()), "")
    return m


def falta(a, n, vals):
    return [k for k in a.get("sabe") or [] if k not in sabe(n, vals)]


def certo(a, dps, m):
    """O mapa cobre todas as luzes, so usa tecla que existe e nao repete tecla?"""
    us = [d for d in m.values() if d]
    return set(m) == {l["num"] for l in luzes(a) if a["tipo"] in COM_TECLA} and set(us) <= set(dps) and len(us) == len(set(us))


def aplica(a, n, vals, m):
    """O aparelho n entra no lugar do que esta em a. Nome, comodo e numeros ficam; o vinculo antigo vai junto, para desfazer."""
    r = {**a, **{k: n.get(k) for k in TUYA}, "antes": {k: a.get(k) for k in (*TUYA, "teclas", "espera", "sabe", "pontos", "livres")}}
    r.pop("pontos", None); r.pop("livres", None)      # as posicoes moram na camera antiga
    if n.get("produto") and n["produto"] == a.get("produto"):
        r["tipo"] = a["tipo"]      # mesmo modelo: vale o tipo que a pessoa escolheu
    if r["tipo"] in COM_TECLA:
        dps, tk, espera = teclas(r, vals), {}, []
        velho = {c["num"]: c for c in [*(a.get("teclas") or {}).values(), *(a.get("espera") or [])] if c.get("num")}
        for l in luzes(a):
            c = {**velho[l["num"]], "uso": l["uso"]}      # a tomada nao vira luz porque o aparelho novo e um interruptor, nem o contrario
            if len(dps) > 1 or not m[l["num"]]:      # vai aparecer sozinha: precisa do nome que a pessoa conhece
                c.update(nome=l["nome"], area=l["area"])
            if m[l["num"]]:
                tk[m[l["num"]]] = c
            else:
                espera.append(c)
        r.update(teclas=tk, espera=espera); numera(r, vals)
    return r


def desfaz(a):
    """Volta ao aparelho de antes. Nome e comodo mudados depois da troca ficam como estao agora."""
    r = {**a, **a["antes"]}; r.pop("antes")
    agora = {c["num"]: c for c in [*(a.get("teclas") or {}).values(), *(a.get("espera") or [])] if c.get("num")}
    muda = lambda c: {**c, **{k: agora[c["num"]][k] for k in ("nome", "area", "uso", "apelidos") if k in agora[c["num"]]}} if c.get("num") in agora else c      # noqa: E731
    r["teclas"] = {d: muda(c) for d, c in (r.get("teclas") or {}).items()}
    r["espera"] = [muda(c) for c in r.get("espera") or []]
    return {k: v for k, v in r.items() if v is not None}
