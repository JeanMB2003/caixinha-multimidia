"""Quantos anos a pessoa tem hoje: a conta sai da data de nascimento achada na pesquisa, nao da IA.
"Aos 39 anos, Ellen deu a luz" virava "Ellen Pompeo tem 39 anos"."""
import datetime
import re
from collections import Counter

from texto import plano

MESES = "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro".split()
INGLES = "january february march april may june july august september october november december".split()
PEDE = re.compile(r"\b(idade|quantos anos|que idade)\b")
_PT = rf"(?P<d>\d{{1,2}})[oº]? de (?P<m>{'|'.join(MESES)}) de (?P<a>\d{{4}})"
_EN = rf"(?P<m>{'|'.join(INGLES)}) (?P<d>\d{{1,2}}),? (?P<a>\d{{4}})"
NASCEU = [re.compile(rf"\b(?:nasceu|nascid[ao]|nascimento|born)\b[^.;0-9]{{0,30}}?{d}") for d in (_PT, _EN, rf"(?P<d>\d{{1,2}}) (?P<m>{'|'.join(INGLES)}) (?P<a>\d{{4}})", r"(?P<d>\d{1,2})/(?P<m>\d{1,2})/(?P<a>\d{4})")]
NASCEU.append(re.compile(rf"\baniversario (?P<m>{'|'.join(MESES)}) (?P<d>\d{{1,2}}),? (?P<a>\d{{4}})"))      # Famous Birthdays
NASCEU.append(re.compile(rf"\((?:[^()]{{0,40}}, )?{_PT}\)"))      # "Fulana (Everett, 10 de novembro de 1969) e uma atriz"
MORREU = re.compile(r"\b(morreu|faleceu|morte|falecid[ao]|died|obito)\b|\d{4}\)? ?[-–—] ?[^()]{0,40}\d{4}\)")
AVISO = "Cuidado: \"aos 39 anos, fez tal coisa\" é a idade daquela época, não a de hoje; e página antiga diz idade antiga, então vale a mais recente. Sem data de nascimento nem idade atual nos resultados, diga que não achou a idade certa."



_DIA = re.compile(rf"\b(\d{{1,2}}) de ({'|'.join(m[:3] for m in MESES)})[a-z]*\.? de (\d{{4}})")
FEZ = re.compile(r"\b(?:complet\w+|faz|fez|aniversario de) (\d{1,3}) anos(?! d[eo] (?!vida|idade))")
AOS = re.compile(r"\baos (\d{1,3}) anos\b")


def noticia(nomes, achados, hoje):
    """Sem data de nascimento: "27 de mar. de 2026 - Fulana completa 63 anos". So pagina com data, do ultimo ano, com o nome logo antes; "aos 63 anos, Fulana" serve se for a mais nova."""
    h, l = datetime.date(*hoje[:3]), []
    for x in achados:
        t = plano(x)
        d = _DIA.search(t)
        try:
            d = d and datetime.date(int(d[3]), [m[:3] for m in MESES].index(d[2]) + 1, int(d[1]))
        except ValueError:
            d = None
        if not d or not 0 <= (h - d).days < 360:
            continue
        l += [(d, int(m[1]), True) for m in FEZ.finditer(t) if nomes & set(re.findall(r"\w+", t[max(0, m.start() - 45):m.start()]))]
        l += [(d, int(m[1]), False) for m in AOS.finditer(t) if nomes & set(re.findall(r"\w+", t[m.end():m.end() + 25]))]
    if not l or len({n for *_, n, _ in l}) > 2:
        return ""
    d, n, fez = max(l, key=lambda i: (i[1], i[2], i[0]))
    return f"Idade já conferida, use esta: {n} anos ({'fez aniversário' if fez else 'notícia'} em {d.day}/{d.month}/{d.year})."


def garante(conta, resposta):
    """A conta estava feita e a IA respondeu que nao achou, ou disse outra idade: vale a conta."""
    m = re.match(r"Conta já feita, use esta idade: nasceu em (.+?), então hoje tem (\d+) anos|Idade já conferida, use esta: (\d+) anos", conta)
    if not m or re.search(rf"\b{m[2] or m[3]}\b", resposta) or not re.search(r"\bnao (?:\w+ ){0,2}(?:achei|encontrei|sei|consegui|consta|diz\w*)\b|\b\d{1,3} anos\b", plano(resposta)):
        return resposta
    return f"Tem {m[2]} anos. Nasceu em {m[1]}." if m[2] else f"Tem {m[3]} anos."


def ajuda(pergunta, achados, hoje):
    """-> a linha que vai junto dos resultados, ou "" se ninguem perguntou a idade. hoje: time.struct_time"""
    p = plano(pergunta)
    if not PEDE.search(p):
        return ""
    nomes = {w for w in re.findall(r"\w{4,}", re.sub(r"\b(idade|quantos|anos|quem|atriz|ator|cantora?|pesquis\w+|qual|dela|dele|hoje|serie|filme|tinha)\b", " ", p))}
    datas = Counter()
    for x in achados:
        titulo, _, corpo = plano(x).partition(": ")
        # o pai, "Walther Moreira Salles", morreu; quem se perguntou e Walter Salles: o nome inteiro tem de estar no titulo ou na mesma frase
        if nomes and any(MORREU.search(f) and (nomes <= set(re.findall(r"\w+", titulo)) or nomes <= set(re.findall(r"\w+", f))) for f in re.split(r"(?<=[a-z)])\. ", corpo)):
            return AVISO
        frases = re.split(r"(?<=[a-z)])\. ", corpo); primeira = frases[0]      # titulo com dois pontos sobra no comeco dela
        for f in frases:
            for rx in NASCEU:
                for m in rx.finditer(f):
                    antes = f[:m.start()]
                    # "sua filha Stella, que nasceu em...": e de outra pessoa
                    outra = re.search(r"(\w+), que $", antes)
                    if outra and outra[1] not in nomes or re.search(r"\b(filh[ao]s?|irma|irmao|marido|esposa|daughter|son)\b", antes) or not any(w in (antes.strip() and antes + " " + (titulo if len(antes) < 25 or f is primeira and len(antes) < 60 else "") or titulo) for w in nomes):
                        continue
                    mes = m["m"]
                    mes = int(mes) if mes.isdigit() else (MESES if mes in MESES else INGLES).index(mes) + 1
                    if int(m["a"]) > hoje.tm_year - 3:      # "nasceu em 21 de dezembro de 2026" e a data da pagina, ou um neto
                        continue
                    datas[int(m["a"]), mes, int(m["d"])] += 1
    if not datas:
        return noticia(nomes, achados, hoje) or AVISO
    (a, mes, d), n = datas.most_common(1)[0]
    anos = hoje.tm_year - a - ((hoje.tm_mon, hoje.tm_mday) < (mes, d))
    if not (1 <= mes <= 12 and 1 <= d <= 31 and 0 <= anos <= 115) or len(datas) > 1 and datas.most_common(2)[1][1] == n:      # duas datas empatadas: nao da para saber
        return AVISO
    nome = ("janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro").split()[mes - 1]
    return f"Conta já feita, use esta idade: nasceu em {d} de {nome} de {a}, então hoje tem {anos} anos."
