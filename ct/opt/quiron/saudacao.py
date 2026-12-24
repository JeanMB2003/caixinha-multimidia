"""No meio da conversa ninguem cumprimenta de novo: "E aí, beleza? Quíron aqui, seu assistente de voz. A Xuxa tem 63 anos." -> "A Xuxa tem 63 anos."
Se a pessoa cumprimentou ou perguntou quem ele e, fica como esta."""
import re

from texto import plano

CUMPRIMENTA = re.compile(r"\b(oi|ola|opa|e ai|eai|bom dia|boa tarde|boa noite|tudo (?:bem|bom|certo|joia)|beleza|como (?:voce )?(?:vai|esta|ta)|quem (?:e|eh) voce|seu nome|se apresent\w+|salve|fala ai)\b")
_OI = r"(?:e a[ií]|ol[áa]|oi|opa|salve|beleza|tudo (?:bem|bom|certo|tranquilo)(?: (?:por a[ií]|com voc[êe]))?|bom dia|boa tarde|boa noite)"
_EU = r"(?:aqui (?:é|quem fala é) (?:o |a )?[\wÀ-ÿ]+|[\wÀ-ÿ]+ aqui|(?:eu )?sou (?:o |a )?[\wÀ-ÿ]+)(?:, (?:o |a )?(?:seu|sua) assistente[^.!?]*)?[.!?]"
INICIO = re.compile(rf"^\s*(?:{_OI}\s*[,.!?]+\s*(?:[\wÀ-ÿ]+[!?]\s*)?)+(?:{_EU}\s+)?|^\s*{_EU}\s+(?=\S)", re.I)


def tira(dito, resposta):
    if CUMPRIMENTA.search(plano(dito)):
        return resposta
    r = re.sub(r"^(?:Tranquilo|Claro|Beleza)?[,.!]?\s*pode perguntar[^.!?]*[.!?]\s+(?:Sobre [^,.]+, )?(?=\S)", "", INICIO.sub("", resposta, count=1).strip(), flags=re.I)
    return r[0].upper() + r[1:] if len(r) > 3 else resposta
