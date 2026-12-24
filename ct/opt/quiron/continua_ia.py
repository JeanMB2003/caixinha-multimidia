"""A IA diz se a pessoa ainda vai falar, para o microfone seguir aberto depois da resposta. As listas de convite.py ficam de reserva, para quando ela nao responde.
Medido em 24/12/2026 com 51 frases novas (testes/quiron/continua_medida.py): listas 34 certas, IA 46, 0,14 s a mais."""
import re

import modelo
import regras
from convite import TCHAU, segue
from texto import palavras, plano

PRAZO = 1.5
PERGUNTA = """Você decide se o microfone de um assistente de voz fica aberto depois da resposta dele. Responda só SIM ou NAO.
SIM: a pessoa pediu para ele continuar ouvindo, avisou que vai falar mais, está puxando conversa, ou o assistente fez uma pergunta ou convidou a pessoa a falar.
NAO: era só um comando já cumprido, uma informação já respondida, ou a pessoa se despediu.

Exemplos:
Pessoa: liga o ventilador
Assistente: Liguei.
NAO
Pessoa: liga o ventilador e aguarda aí
Assistente: Liguei.
SIM
Pessoa: qual a altura do Everest
Assistente: 8.849 metros.
NAO
Pessoa: opa, beleza
Assistente: Beleza! O que manda?
SIM
Pessoa: obrigado, pode ir
Assistente: Até mais.
NAO"""


def pergunta(dito, resposta):
    """-> True, False, ou None se ela nao respondeu sim nem nao."""
    qual = modelo.na_placa(.5)
    if not qual:      # nunca carrega um modelo so para isto
        return None
    r = modelo._pede("POST", "/api/chat", {"model": qual, "stream": False, "think": False, "keep_alive": -1, "options": {"temperature": 0, "num_predict": 4},
                                           "messages": [{"role": "system", "content": PERGUNTA}, {"role": "user", "content": f"Pessoa: {dito[:300]}\nAssistente: {resposta[:300]}"}]}, prazo=PRAZO)
    x = re.sub(r"[^a-z]", "", plano((r.get("message") or {}).get("content") or ""))
    return x.startswith("sim") if x.startswith(("sim", "nao")) else None


def decide(p):
    """p: o pedido ja respondido."""
    dito, resposta = p.get("texto") or "", p.get("resposta") or ""
    if resposta.rstrip(" \"')").endswith("?"):
        return True
    if TCHAU.search(plano(dito)):
        return False
    if p.get("feito") and len(palavras(dito)) <= 4 and regras.entende(dito, []) is not None:      # "pausar", "continua a musica": nada alem do comando
        return False
    try:
        r = pergunta(dito, resposta)
    except (OSError, ValueError, AttributeError) as e:
        print("continua", type(e).__name__, flush=True)
        r = None
    return segue(p) if r is None else r
