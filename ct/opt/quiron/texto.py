"""Limpeza de frases faladas. Tudo aqui guarda a posicao de cada letra, para o nome da musica sair com acento."""
import difflib
import re
import unicodedata

VAZIAS = {"a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "na", "no", "nas", "nos", "em", "um", "uma", "essa", "esse", "esta", "este", "minha", "meu", "la", "ai"}
_UM = dict(zip("zero um dois tres quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove".split(), range(20)))
_UM.update(uma=1, duas=2, catorze=14, meia=6)
_DEZ = dict(zip("vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split(), range(20, 100, 10)))


def arruma(t):
    """Tira pontuacao e espaco sobrando; fica com acento e maiusculas."""
    t = unicodedata.normalize("NFC", str(t or ""))[:400]
    return " ".join(re.sub(r"[^\w\s'&%+-]|_", " ", t).split())


def plano(t):
    """Minusculas sem acento, letra por letra (o tamanho nao muda)."""
    return "".join((unicodedata.normalize("NFD", c)[0].lower() or c)[0] for c in t)


def palavras(t):
    return [p for p in re.split(r"[^a-z0-9]+", plano(unicodedata.normalize("NFC", str(t)))) if p]


def chave(t):
    """So o que identifica: "Lampada da Cozinha" -> "cozinha"."""
    return " ".join(p for p in palavras(t) if p not in VAZIAS and p not in ("luz", "luzes", "lampada", "lampadas"))


_CURTAS = {"q": "que", "oq": "o que", "qria": "queria", "qro": "quero", "vc": "você", "vcs": "vocês", "pq": "por que", "tbm": "também", "n": "não", "hj": "hoje", "mto": "muito", "kd": "cadê", "qm": "quem", "qnd": "quando", "qnt": "quanto", "qto": "quanto"}


def por_extenso(t):
    """"eu qria saber oq é": o jeito de escrever em conversa, por extenso. So em minuscula: "Q" pode ser nome."""
    return re.sub(r"(?<![\w.'-])(?:" + "|".join(sorted(_CURTAS, key=len, reverse=True)) + r")(?![\w'-])", lambda m: _CURTAS[m[0]], t)


def quarto(t, luzes):
    """O Whisper escreve "o 4" quando se diz "o quarto". So troca em pedido de luz, e se nenhuma lampada tem 4 no nome."""
    p = plano(t)
    if not re.search(r"\b(luz|luzes|lampadas?|escur\w+|clar[ao]|acend\w+|apag\w+)\b", p) or any("4" in " ".join((l["nome"], l["area"], *(l.get("apelidos") or []))) for l in luzes):
        return t
    return re.sub(r"\b([oO]|[dDnN]o) 4\b(?! *%)", r"\1 quarto", t)


def parece(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()


def numeros(t):
    """"trinta e cinco" -> "35" (em texto plano). "um" e "uma" sozinhos ficam: quase sempre sao artigo."""
    def f(m):
        ps = [p for p in m.group(0).split() if p != "e"]
        if len(ps) == 1 and ps[0] in ("um", "uma"):
            return m.group(0)
        return str(sum(_DEZ.get(p, _UM.get(p, 0)) for p in ps))
    dez, um = "|".join(_DEZ), "|".join(sorted(_UM, key=len, reverse=True))
    return re.sub(r"\bcem\b", "100", re.sub(rf"\b(?:(?:{dez})(?: e (?:{um}))?|{um})\b", f, t))
