"""Trocar por fora: "letra auto|branca|preta", "avisos_tamanho pequeno|medio|grande", "avisos_lugar embaixo direita"."""
from acoes.lista import limpa

TAM = {"pequeno": "p", "medio": "m", "grande": "g"}


def mapa(prefs, estilo):
    def letra(v):
        v = {"automatica": "auto", "branco": "branca", "preto": "preta"}.get(limpa(v), limpa(v))
        if v not in ("auto", "branca", "preta"):
            return "opcoes: auto, branca, preta"
        estilo.poe("letra", v)

    def papel(v):
        q = next((p["id"] for p in estilo.papeis if limpa(p["nome"]) == limpa(v) or p["id"] == v), None)
        if not q:
            return "opcoes: " + ", ".join(p["nome"] for p in estilo.papeis)
        estilo.poePapel(q)

    def vivo(v):
        v = limpa(v)
        vel = next((i for i, n in enumerate(("calm", "normal", "viv")) if v.startswith(n)), None)
        if vel is None and v not in ("ligar", "liga", "on", "1", "desligar", "desliga", "off", "0"):
            return "opcoes: ligar, desligar, calmo, normal, vivo"
        estilo.poe("vivo", vel is not None or v in ("ligar", "liga", "on", "1"))
        if vel is not None:
            estilo.poe("vivo_vel", vel)

    def tamanho(v):
        if limpa(v) not in TAM:
            return "opcoes: " + ", ".join(TAM)
        prefs.poe(notif_tam=TAM[limpa(v)])

    def lugar(v):
        v = limpa(v)
        a = "c" if "cima" in v else "b" if "baixo" in v else prefs.p["notif_lugar"][0]
        lado = next((x for n, x in (("esquerda", "e"), ("direita", "d"), ("centro", "c"), ("meio", "c")) if n in v), "")
        if not lado and "cima" not in v and "baixo" not in v:
            return "opcoes: em cima ou embaixo; esquerda, centro ou direita"
        prefs.poe(notif_lugar=a + (lado or prefs.p["notif_lugar"][1]))

    def lado(v):
        v = limpa(v).replace(" ", "-")
        n = ("deitada" if "deit" in v or "paisagem" in v or "horizontal" in v else "pe" if "pe" in v.split("-") or "retrato" in v or "vertical" in v else "")
        if not n:
            return "opcoes: horizontal ou vertical, e virado"
        prefs.poe(tela_lado=n + ("_inv" if "inv" in v or "virad" in v else ""))

    def escala(v):
        n = limpa(v).replace("%", "").strip()
        if not n.isdigit() or not 70 <= int(n) <= 110:
            return "um numero de 70 a 110"
        e = dict(prefs.p["tela_escala"])
        e["deitada" if prefs.p["tela_lado"].startswith("deitada") else "pe"] = int(n)
        prefs.poe(tela_escala=e)
    return {"tela_escala": escala, "tela_lado": lado, "letra": letra, "papel_animado": vivo, "papel_parede": papel, "avisos_tamanho": tamanho, "avisos_lugar": lugar}
