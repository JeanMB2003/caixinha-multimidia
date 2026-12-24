"""Quantos anos a pessoa tem hoje: a conta sai da data de nascimento achada na pesquisa, nao da IA.
"Aos 39 anos, Ellen deu a luz" virava "Ellen Pompeo tem 39 anos"."""
import re
from collections import Counter

from texto import plano

MESES = "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro".split()
INGLES = "january february march april may june july august september october november december".split()
PEDE = re.compile(r"\b(idade|quantos anos|que idade)\b")
_PT = rf"(?P<d>\d{{1,2}})[oº]? de (?P<m>{'|'.join(MESES)}) de (?P<a>\d{{4}})"
_EN = rf"(?P<m>{'|'.join(INGLES)}) (?P<d>\d{{1,2}}),? (?P<a>\d{{4}})"
NASCEU = [re.compile(rf"\b(?:nasceu|nascid[ao]|nascimento|born)\b[^.;0-9]{{0,30}}?{d}") for d in (_PT, _EN, rf"(?P<d>\d{{1,2}}) (?P<m>{'|'.join(INGLES)}) (?P<a>\d{{4}})", r"(?P<d>\d{1,2})/(?P<m>\d{1,2})/(?P<a>\d{4})")]
NASCEU.append(re.compile(rf"\((?:[^()]{{0,40}}, )?{_PT}\)"))      # "Fulana (Everett, 10 de novembro de 1969) e uma atriz"
MORREU = re.compile(r"\b(morreu|faleceu|morte|falecid[ao]|died|obito)\b|\d{4}\)? ?[-–—] ?[^()]{0,40}\d{4}\)")
AVISO = "Cuidado: \"aos 39 anos, fez tal coisa\" é a idade daquela época, não a de hoje; e página antiga diz idade antiga, então vale a mais recente. Sem data de nascimento nem idade atual nos resultados, diga que não achou a idade certa."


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
        for f in re.split(r"(?<=[a-z)])\. ", corpo):
            for rx in NASCEU:
                for m in rx.finditer(f):
                    antes = f[:m.start()]
                    # "sua filha Stella, que nasceu em...": e de outra pessoa
                    outra = re.search(r"(\w+), que $", antes)
                    if outra and outra[1] not in nomes or re.search(r"\b(filh[ao]s?|irma|irmao|marido|esposa|daughter|son)\b", antes) or not any(w in (antes.strip() and antes + " " + (titulo if len(antes) < 25 else "") or titulo) for w in nomes):
                        continue
                    mes = m["m"]
                    mes = int(mes) if mes.isdigit() else (MESES if mes in MESES else INGLES).index(mes) + 1
                    datas[int(m["a"]), mes, int(m["d"])] += 1
    if not datas:
        return AVISO
    (a, mes, d), n = datas.most_common(1)[0]
    anos = hoje.tm_year - a - ((hoje.tm_mon, hoje.tm_mday) < (mes, d))
    if not (1 <= mes <= 12 and 1 <= d <= 31 and 0 <= anos <= 115) or len(datas) > 1 and datas.most_common(2)[1][1] == n:      # duas datas empatadas: nao da para saber
        return AVISO
    nome = ("janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro").split()[mes - 1]
    return f"Conta já feita, use esta idade: nasceu em {d} de {nome} de {a}, então hoje tem {anos} anos."
