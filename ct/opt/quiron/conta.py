"""Contas faladas: "quanto e 144 dividido por 12". A IA pequena erra numero; aqui a conta e feita de verdade."""
import re
from fractions import Fraction

from texto import numeros, plano

N = r"\d+(?:,\d+)?"
SINAL = {"mais": "+", "+": "+", "menos": "-", "-": "-", "vezes": "*", "multiplicado por": "*", "x": "*", "*": "*", "dividido por": "/", "dividido para": "/", "sobre": "/", "/": "/"}
OP = "|".join(re.escape(k) for k in sorted(SINAL, key=len, reverse=True))


def _diz(v):
    """1/3 -> "cerca de 0,33"."""
    if v.denominator == 1:
        return str(v.numerator)
    r = round(v, 2)
    return ("" if r == v else "cerca de ") + f"{float(r):.2f}".rstrip("0").rstrip(".").replace(".", ",")


def entende(frase):
    """-> a resposta, ou None se a frase nao for so uma conta."""
    p = plano(str(frase)).replace("\u00d7", "x").replace("\u00f7", "/")
    p = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", p)
    p = re.sub(r"(?<=\d)\.(?=\d)", ",", p)
    p = numeros(re.sub(r"[?!;:]|[.,](?!\d)", " ", p))
    p = " ".join(re.sub(r"(?<=\d)\s*([x*/+-])\s*(?=\d)", r" \1 ", p).split())
    m = re.fullmatch(r"(?:(?:hey |ei )?quiron )?(?:me (?:diz|diga|fala) |voce sabe |sabe )?(?:(?:quanto|quantos|qual) (?:que )?(?:e|da|sao|fica|vale|e o resultado de)|calcul[ae]|faz a conta(?: de)?)? ?(.+?)(?: por favor| pra mim)?", p)
    if not m:
        return None
    x = re.sub(r"\b(?:um|uma)\b", "1", m[1])
    pc = re.fullmatch(rf"({N}) ?(?:%|por cento) de ({N})", x)
    if pc:
        a, b = (Fraction(n.replace(",", ".")) for n in pc.groups())
        return f"{pc[1]} por cento de {pc[2]} é {_diz(a * b / 100)}."
    metade = re.fullmatch(rf"(?:a )?metade de ({N})", x)
    if metade:
        return f"A metade de {metade[1]} é {_diz(Fraction(metade[1].replace(',', '.')) / 2)}."
    if not re.fullmatch(rf"{N}(?: (?:{OP}) {N}){{1,6}}", x) or max(map(len, re.findall(r"\d+", x))) > 12:
        return None
    ps = re.findall(rf"{N}|(?<= )(?:{OP})(?= )", x)
    conta, soma = [Fraction(ps[0].replace(",", "."))], 0
    for op, n in zip(ps[1::2], ps[2::2]):      # vezes e dividido primeiro; o que sobra e so somar
        n, op = Fraction(n.replace(",", ".")), SINAL[op]
        if op == "/" and not n:
            return "Não dá para dividir por zero."
        if op in "*/":
            conta[-1] = conta[-1] * n if op == "*" else conta[-1] / n
        else:
            conta.append(n if op == "+" else -n)
    soma = sum(conta)
    fala = " ".join({"+": "mais", "-": "menos", "*": "vezes", "/": "dividido por"}[SINAL[w]] if w in SINAL else w for w in ps)
    return f"{fala} é {_diz(soma)}."
