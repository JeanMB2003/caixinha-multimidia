"""Opcoes de camera Tuya: numero -> nome e controle. So entra o que foi conferido na camera de verdade; o resto nem aparece.
Girar e as posicoes tem pedido proprio (giro, ponto), porque precisam de uma ordem de parar ou de um texto montado.
As posicoes moram na camera, por numero; o nome e os apelidos moram aqui, porque ela nao conta a lista dela."""
import json
import unicodedata

import funcoes

MAPA = {      # numero: (nome, controle, opcoes, aviso ao ligar)
    "138": ("Holofote", "liga", None, ""),
    "159": ("Sirene", "liga", None, "Vai fazer barulho alto"),
    "160": ("Volume", "nivel", None, ""),
    "105": ("Modo privado", "liga", None, "A imagem some, no Frigate também"),
    "124": ("Visão noturna", "escolhe", (("auto", "Automática"), ("ir_mode", "Infravermelho"), ("color_mode", "Em cores")), ""),
    "161": ("Seguir movimento", "liga", None, "A câmera passa a girar sozinha"),
    "103": ("Virar a imagem", "liga", None, ""),
    "104": ("Data na imagem", "liga", None, ""),
    "188": ("Anticintilação", "escolhe", (("0", "Desligada"), ("1", "50 Hz"), ("2", "60 Hz")), ""),
    "134": ("Detectar movimento", "liga", None, ""),
    "106": ("Sensibilidade do movimento", "escolhe", (("0", "Baixa"), ("1", "Média"), ("2", "Alta")), ""),
    "139": ("Detectar som", "liga", None, ""),
}
LADOS = ("1", "3", "5", "7")      # cima, direita, baixo, esquerda


def lido(v):
    """A ultima resposta da camera sobre posicoes: (pedido, erro, numero), ou None. Pedido 1 salva, 2 apaga, 3 vai."""
    try:
        x = json.loads(v); d = x["data"]; n = str(d.get("mpId") or d.get("seq") or "")
        return x["type"], d.get("error", 0) if "seq" in d else d["error"], n if numero(n) else ""
    except (TypeError, ValueError, AttributeError, KeyError):
        return None


def numero(n):
    return isinstance(n, str) and n.isascii() and n.isdigit() and 0 < int(n) < 100


def giro(vals, lado):
    return {"119": lado} if lado in LADOS and isinstance(vals.get("119"), str) and "116" in vals else None


def ponto(vals, tipo, v):
    """Pedido 1: salvar o lugar de agora com o nome v. Pedido 2: apagar a de numero v. Pedido 3: ir para a posicao de numero v. O nome vai com hifens: a biblioteca apaga os espacos."""
    if not isinstance(vals.get("178"), str):
        return None
    # devId e o numero do registro na nuvem da Tuya, que aqui nao se conhece: vai "0", porque sem o campo a camera pode se perder
    d = {1: lambda: {"name": v[:20].strip().replace(" ", "-")}, 2: lambda: {"num": 1, "sets": [{"devId": "0", "mpId": v}]}, 3: lambda: {"mpId": v}}[tipo]()
    return {"178": json.dumps({"type": tipo, "data": d}, ensure_ascii=False, separators=(",", ":"))}


def _limpo(s):
    return " ".join("".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c)).split())


def posicao(ps, i, nome, apelidos):
    """(nome, apelidos) prontos para guardar, ou o motivo de nao dar. i: a propria posicao, que pode ficar com o nome que ja tem."""
    nome = " ".join(str(nome).split())[:40]
    if not nome:
        return "Dê um nome para a posição"
    aps = [x for x in funcoes.apelidos(apelidos) if _limpo(x) != _limpo(nome)]
    meus = {_limpo(x) for x in [nome, *aps]}
    d = next((p["nome"] for p in ps if p["id"] != i and meus & {_limpo(x) for x in [p["nome"], *p["apelidos"]]}), None)
    return f"Esse nome já é da posição {d}" if d else (nome, aps)


def _serve(dp, v):
    """O valor de agora combina com o controle? Se nao, o numero quer dizer outra coisa nesta camera e nao aparece."""
    k, ops = MAPA[dp][1:3]
    if k == "liga":
        return isinstance(v, bool)
    if k == "escolhe":
        return v in [o[0] for o in ops]
    return k == "nivel" and isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 100


def lista(vals):
    return [{"dp": d, "nome": n, "k": k, "v": vals[d], "opcoes": [list(o) for o in ops or ()], "aviso": av} for d, (n, k, ops, av) in MAPA.items() if d in vals and _serve(d, vals[d])]


def comando(vals, dp, v):
    if isinstance(v, float) and v.is_integer():      # a tela manda 56.0
        v = int(v)
    if dp not in MAPA or dp not in vals or not _serve(dp, vals[dp]) or type(v) is not type(vals[dp]) or not _serve(dp, v):
        return None
    return {dp: max(1, v) if MAPA[dp][1] == "nivel" else v}
