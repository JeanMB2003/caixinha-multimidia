"""Quando a conversa segue aberta sem a pessoa chamar de novo: ele perguntou, convidou a falar ("me diga o que voce quer"), ou a pessoa so cumprimentou."""
import re

from saudacao import CUMPRIMENTA
from texto import palavras, plano

CONVITE = re.compile(r"\bme (?:diga|diz|fala|fale|conta|conte|peca)\b|\bpode (?:me )?(?:falar|pedir|perguntar|dizer|contar|mandar)\b|\b(?:e|basta) so (?:me )?(?:falar|pedir|perguntar|dizer)\b"
                     r"|\bestou (?:aqui )?(?:pront[oa] )?(?:para|pra) (?:te )?(?:ajudar|ouvir)\b|\ba (?:sua )?disposicao\b|\b(?:diga|fale) (?:o que|como)\b")
TCHAU = re.compile(r"\b(?:boa noite|ate (?:mais|logo|amanha)|tchau|bom descanso|durma bem)\b")

_FIM = r"(?:[\s,]+(?:ta|ta bom|viu|ok|certo|por favor|quiron))*(?=\s*(?:[,.;!?]|$|e\s))"
FICA = re.compile(r"[\s,;.]*\b(?:(?:mas|e|so que|ai)\s+)?(?:(?:pode\s+)?(?:continu\w+|fi(?:ca|car|que)|segu\w+|siga)\s+(?:me\s+)?(?:falando|conversando|ouvindo|escutando|abert[oa]|na conversa|a conversa)(?:\s+(?:comigo|com a gente|a conversa|aqui))*"
                  r"|nao\s+(?:se\s+)?(?:fech[ae]r?|encerr[ae]r?|desligu?[ae]r?|sai[ar]?|vai embora)(?:\s+(?:a conversa|o microfone|ainda|nao|agora|depois))*)" + _FIM + r"[\s,;.!?]*")


def fica(texto):
    """-> (o pedido sem essa parte, pediu para nao fechar?). "Desliga a cozinha, mas continue falando comigo, nao fecha, ta?" -> ("Desliga a cozinha", True)"""
    p, r, i = plano(texto), "", 0      # plano nao muda o tamanho: o corte vale no texto com acento
    for m in FICA.finditer(p):
        r += texto[i:m.start()] + ". "; i = m.end()
    return (texto, False) if not i else (re.sub(r"^[\s.,]+(?:(?:e|mas)\s+)?|[\s.,]+$", "", re.sub(r"(?:\.\s*)+", ". ", r + texto[i:])), True)


def segue(p):
    """p: o pedido ja respondido. Quem mandou fazer algo e foi atendido nao precisa de mais conversa."""
    r = p["resposta"].rstrip(" \"')")
    if r.endswith("?"):
        return True
    dito = plano(p.get("texto") or "")
    if p.get("feito") or TCHAU.search(dito) or TCHAU.search(plano(r)):
        return False
    fim = " ".join(re.split(r"(?<=[.!?])\s+", r)[-2:])
    return "?" in fim or bool(CONVITE.search(plano(fim))) or len(palavras(dito)) <= 6 and bool(CUMPRIMENTA.search(dito))
