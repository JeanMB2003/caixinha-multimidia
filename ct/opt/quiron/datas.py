"""Pagina velha diz "sera lancado em 19 de novembro de 2026", e hoje ja e dezembro. Marca nos resultados o que ja passou, para a IA nao falar como se ainda fosse acontecer."""
import re

from texto import plano

MESES = "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro".split()
PEDE = re.compile(r"\b(ja|quando|lanc\w+|estrei\w+|sai|saiu|data|dia|chega|chegou|proxim[ao]s?|atual|temporada)\b")
DATA = re.compile(r"\b(\d{1,2})[oº]? de (janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro) de (\d{4})\b", re.I)
SEM_ANO = re.compile(DATA.pattern.replace(r" de (\d{4})\b", r"\b(?! de \d{4})"), re.I)
AVISO = "Onde está marcado (já passou), o fato já aconteceu: fale no passado, mesmo que a página diga que ainda vai acontecer."

VERBOS = [(re.compile(rf"\b{a}" + ("" if "(?=" in a else r"\b(?! *\w*r\b)"), re.I), b) for a, b in ((r"ser[áa] (?=\w+d[oa]s?\b)", "foi "), (r"ser[ãa]o (?=\w+d[oa]s\b)", "foram "), ("chega", "chegou"), ("chegar[áa]", "chegou"), ("sai", "saiu"), ("sair[áa]", "saiu"), ("estreia", "estreou"), ("estrear[áa]", "estreou"), ("est[áa] (?=previst|marcad|programad)", "estava "), ("tem (?=lançamento|estreia)", "teve "))]


PAGINA = re.compile(r": (\d{1,2}) de (jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)\. de (\d{4}) · ")      # "titulo: 18 de nov. de 2026 · texto"
HOJE = re.compile(r"\b(chegou|saiu|estreou) (?:hoje|amanhã|nesta \w+(?:-feira)?)\b", re.I)


def _passado(f):
    for rx, b in VERBOS:
        f = rx.sub(b, f)
    return HOJE.sub(r"\1", f)


def _de_antes(x, d):
    """A pagina foi escrita ate o dia do acontecimento? Entao o "chega amanha" dela ja passou."""
    k = PAGINA.search(x)
    return bool(k) and (int(k[3]), [m[:3] for m in MESES].index(k[2].lower()) + 1, int(k[1])) <= d


def na_resposta(t, aviso):
    """"O GTA 6 chega no dia 19 de novembro", com a data ja passada -> "chegou"."""
    k = re.search(r"depois de (\d+)/(\d+)/\d+\.$", aviso)
    if not k:
        return t
    nela = _no_dia(int(k[1]), int(k[2]))
    return " ".join(f[:1] + _passado(f)[1:] if nela.search(f) else f for f in re.split(r"(?<=[.!?]) ", t))


def _no_dia(d, m):
    return re.compile(rf"\b{d}[oº]? de {MESES[m - 1].replace('marco', 'mar[cç]o')}\b", re.I)


def marca(pergunta, achados, hoje):
    """-> (os resultados com as datas marcadas, o aviso ou "")"""
    if not PEDE.search(plano(pergunta)):
        return achados, ""
    agora, achou = (hoje.tm_year, hoje.tm_mon, hoje.tm_mday), []

    def troca(m):
        d = int(m[3]), MESES.index(plano(m[2])) + 1, int(m[1])
        if d >= agora:
            return m[0] + (" (é hoje)" if d == agora else " (ainda não chegou)")
        achou.append(d)
        return m[0] + " (já passou)"
    # "19 de nov. de 2026 · texto" no comeco e a data da pagina, com o mes curto: nao casa aqui
    r = [DATA.sub(troca, x) for x in achados]
    if not achou:
        return r, ""
    # "chega no dia 19 de novembro", sem ano: e a mesma data que outra pagina traz com o ano
    r = [SEM_ANO.sub(lambda m: m[0] + (" (já passou)" if (MESES.index(plano(m[2])) + 1, int(m[1])) in {d[1:] for d in achou} else ""), x) for x in r]
    a, m, d = max(achou)      # adiado: vale a ultima data, e so nela o verbo vai para o passado
    nela = _no_dia(d, m)
    r = [_passado(x) if _de_antes(x, (a, m, d)) and ("(já passou)" not in x or nela.search(x)) else x for x in r]
    r = [" ".join(_passado(f) if nela.search(f) else f for f in re.split(r"(?<=[.!?]) ", x)) for x in r]
    return r, f"{AVISO} Hoje é {agora[2]}/{agora[1]}/{agora[0]}, depois de {d}/{m}/{a}."
