"""Os Ajustes da caixinha para o app do Windows: so o que esta em REGRAS sai e entra. O PIN nunca sai daqui, so se existe."""
import json

import sistema_pc

VAR = "/var/lib/multimidia"
LIGA = "liga"
# chave -> LIGA, lista do que pode, ou (menor, maior) para numero inteiro. "d." e do modo descanso (descanso.json)
REGRAS = {
    "not_brilho": LIGA, "not_brilho_pct": (1, 100), "not_quente": LIGA, "not_quente_nivel": (1, 3), "cor_balanco": (-2, 2), "escala": [.9, 1, 1.08, 1.15],
    "dnd_agora": LIGA, "dnd_prog": LIGA, "dnd_ini": (0, 23), "dnd_fim": (0, 23), "dnd_cam_urgente": LIGA, "dnd_limitar": LIGA, "dnd_limite": (5, 100), "vol_max": (10, 100),
    "notif_pessoa": LIGA, "notif_carro": LIGA, "notif_moto": LIGA, "notif_outros": LIGA, "notif_ha": LIGA, "notif_segundos": (4, 60), "notif_tam": ["p", "m", "g"],
    "notif_descanso": ["tudo", "urgentes", "nada"], "notif_privado": LIGA, "pip_tam": ["p", "m", "g"], "teclado_virtual": LIGA, "mini_barra": LIGA, "min_par": ["juntos", "separados"], "seg_app": ["cartoes", "gaveta", "fileira"],
    "ef_fundo": ["app", "tema"], "ef_ini": ["cresce", "mergulho", "cartao", "onda"], "ef_bar": ["vira", "cresce", "pulo", "folha"], "ef_gav": ["vira", "cresce", "cortina", "abre"],
    "d.ativo": LIGA, "d.minutos": (1, 120), "d.escurecer": LIGA, "d.escuro_min": (1, 120), "d.antiburn": LIGA, "d.dois_toques": LIGA, "d.musica_sai": LIGA, "d.brilho_noite": LIGA,
}


def _json(nome):
    try:
        with open(f"{VAR}/{nome}.json", encoding="utf8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def le(padrao, descanso):
    p, d = {**padrao, **_json("ajustes")}, {**descanso, **_json("descanso")}
    return {"v": {k: d.get(k[2:]) if k.startswith("d.") else p.get(k) for k in REGRAS}, "tem_pin": bool(p.get("pin"))}


def confere(k, v):
    r = REGRAS.get(k)
    if r is None:
        raise sistema_pc.Falha("Esse ajuste só muda na tela da caixinha")
    if r == LIGA:
        ok = isinstance(v, bool)
    elif isinstance(r, tuple):
        ok = isinstance(v, int) and not isinstance(v, bool) and r[0] <= v <= r[1]
    else:
        ok = not isinstance(v, bool) and v in r
    if not ok:
        raise sistema_pc.Falha("Valor inválido")
    return v


def padroes():
    """As mesmas da interface, lidas do arquivo dela sem carregar o Qt."""
    import ast
    achou = {}
    with open("/opt/caixinha2/ajustes/prefs.py", encoding="utf8") as f:
        for n in ast.parse(f.read()).body:
            if isinstance(n, ast.Assign) and n.targets[0].id in ("PADRAO", "DESCANSO"):
                achou[n.targets[0].id] = ast.literal_eval(n.value)
    return achou["PADRAO"], achou["DESCANSO"]


def rota(d, acao):
    if d:
        k, v = str(d.get("chave")), d.get("valor")
        confere(k, v)
        if not acao("pc", "pref=" + json.dumps([k, v])):
            raise sistema_pc.Falha("A tela da caixinha não respondeu")
        return {"ok": True}
    try:
        return le(*padroes())
    except (OSError, KeyError, ValueError):
        raise sistema_pc.Falha("Esta versão da caixinha não mostra os ajustes aqui") from None
