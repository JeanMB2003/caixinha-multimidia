"""Trocar por fora (voz, Home Assistant) o efeito de abrir app: "efeito_inicio onda", "efeito_barra pulo", "efeito_gaveta cortina", "efeito_fundo tema".
E o jeito de escolher o segundo app: "segundo_app cartoes|gaveta|fileira"."""
from acoes.lista import limpa

NOMES = {"ini": ("cresce", "mergulho", "cartao", "onda"), "bar": ("vira", "cresce", "pulo", "folha"), "gav": ("vira", "cresce", "cortina", "abre"), "fundo": ("app", "tema")}


def mapa(prefs):
    def troca(de):
        def f(v):
            v = limpa(v)
            if v not in NOMES[de]:
                return "opcoes: " + ", ".join(NOMES[de])
            prefs.poe(**{"ef_" + de: v})
        return f
    def segundo(v):
        if limpa(v) not in ("cartoes", "gaveta", "fileira"):
            return "opcoes: cartoes, gaveta, fileira"
        prefs.poe(seg_app=limpa(v))
    return {"segundo_app": segundo, "efeito_inicio": troca("ini"), "efeito_barra": troca("bar"), "efeito_gaveta": troca("gav"), "efeito_fundo": troca("fundo")}
