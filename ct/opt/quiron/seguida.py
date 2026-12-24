"""Pergunta que continua a conversa: depois de "GTA 6 ja foi lancado?", "quanto custa?" vira "quanto custa o GTA 6?".
A IA so reescreve, sem ferramenta nenhuma, e o que ela escreve so serve de pesquisa. Fala pessoal nao entra, e palavra inventada derruba a reescrita."""
import re

import assunto
import busca
import modelo
import pesquisa_ia
from texto import arruma, plano

PAPEL = ("Você reescreve perguntas. Reescreva a última pergunta para fazer sentido sozinha: troque ele, ela, isso, e o que estiver faltando, pelo nome de quem ou do que se falava. "
         "Mantenha o que a última pergunta quer saber; não repita o que já foi perguntado antes e não responda. Se a última pergunta já diz de quem ou do que fala, repita igual. Use o nome que a pessoa usou.")
EXEMPLOS = [("Pergunta: quantos anos tem o Roberto Carlos?\nResposta: Ele tem 85 anos.\nÚltima pergunta: ele é casado?", "O Roberto Carlos é casado?"),
            ("Pergunta: quem dirigiu Central do Brasil?\nResposta: Foi Walter Salles.\nÚltima pergunta: e quem é a atriz principal?", "Quem é a atriz principal de Central do Brasil?"),
            ("Pergunta: quantos habitantes tem Recife?\nResposta: Recife tem 1,5 milhão de habitantes.\nÚltima pergunta: e Natal?", "Quantos habitantes tem Natal?"),
            ("Pergunta: quem canta Evidências?\nResposta: Chitãozinho e Xororó.\nÚltima pergunta: e o próximo show?", "Quando é o próximo show de Chitãozinho e Xororó?"),
            ("Pergunta: quanto custa o iPhone 17?\nResposta: Custa R$ 7.999.\nÚltima pergunta: quem foi Tiradentes?", "Quem foi Tiradentes?")]
VERBOS = {"apar", "toca", "fica", "acon", "exis", "pass", "ouvi", "pode", "vend", "acha"}      # "em qual rádio?" -> "em qual rádio a Anitta aparece?": verbo comum nao e invencao
MANDOU = re.compile(r"^\s*(?:pesquis[ae]|procur[ae]|busque)\s+(?=(?:em |de |por )?(?:qua|que|onde))|[ ,]+(?:pesquis[ae]|procure|busque)(?=\s*[?.!]*\s*$)", re.I)
RODEIO = re.compile(r"^\s*(?:(?:tem |voc[eê] tem )?certeza(?: disso)?\s*[?!,.]+\s*(?=\S))?(?:(?:(?:mas|e|ent[aã]o)[ ,]+)?me (?:diz|diga|fala|fale|conta|explica) (?=como|onde|quando|qua|quem|que |o que|em |se )|eu (?=quer|precis|gostaria))?", re.I)
QUER = re.compile(r"^(?:quer(?:o|ia)|preciso|gostaria de) (?:saber|achar|encontrar|descobrir)\b")
SOBRAM = {"quer", "sabe", "acha", "acho", "enco", "desc", "prec", "gost"}      # "eu queria achar a rádio": o que se pergunta e a radio
LA = re.compile(r"\b(?:de|por|em|pra|para) la$|\bla$")
COMECA = re.compile(r"^(?:e|mas|entao) ")
PERGUNTOU = re.compile(r"^(?:(?:em|de|por|pra|para|com|a) )?(?:quem|que|qual|quais|quando|onde|como|quant[oa]s?)\b")
VAGO = re.compile(rf"^(?:{assunto.PAPEL}|proxim[ao]|ultim[ao]|nome|primeir[ao]|melhor|pior|preco|valor|resultado|elenco|final|temporada|episodio|capitulo|jogo|filme|serie|livro|musica|cidade|pais|time)\w*(?: (?:principal|atual|{assunto.COISA}))?$")


def enxuga(dito):
    """"certeza? eu queria achar a rádio" -> "queria achar a rádio"; "mas me diz como acho ela" -> "como acho ela"."""
    dito = RODEIO.sub("", dito) or dito
    return MANDOU.sub("", dito) or dito


def junta(dito, antes):
    """A IA nao completou direito: a pergunta vai com a anterior inteira. Pior que nao saber de quem se fala e responder sem procurar, inventando."""
    d, a = arruma(enxuga(dito)), arruma(antes)
    return "" if len(d.split()) > 10 or pesquisa_ia._pessoal(plano(d)) or pesquisa_ia._pessoal(plano(a)) else f"{d}, sobre {a}?"[:140]


def depende(dito, perguntou):
    """A frase e uma pergunta que nao diz de quem ou do que fala? perguntou: tinha "?"."""
    dito = enxuga(dito)
    p = re.sub(busca.CHAMA, "", plano(arruma(dito)))
    q = COMECA.sub("", p)
    if not (perguntou or QUER.search(q) or COMECA.match(p) or PERGUNTOU.search(q) or busca.PERGUNTA.search(q)) or len(p.split()) < 2 or len(p.split()) > 14 or modelo.PEDIU.search(p) or modelo.DA_CASA.search(p) or pesquisa_ia._pessoal(p):
        return False
    if COMECA.match(p) or assunto.PRONOME.search(re.sub(busca.JA, "", p)) or busca.solta(p) or LA.search(p):
        return True
    a, o = assunto.achar(dito), arruma(dito)
    if a and not a[1].lower().startswith("quem "):      # "quem faz o papel principal?" nao diz de que serie
        return bool(VAGO.match(plano(a[1])))
    return not re.search(r"(?<=\s)[A-ZÀ-Ý]", o)      # um nome proprio no meio ja diz do que fala


TROCA = re.compile(r"^(?:[Ee]|[Mm]as|então|entao)\s+(?:(?:a|o|as|os|em|para|pra)\s+)?(?:(?:d|n)[aeo]s?\s+)?([A-ZÀ-Ý][\wÀ-ÿ]*(?:\s+(?:(?:d[aeo]s?|e)\s+)?[A-ZÀ-Ý0-9][\wÀ-ÿ]*)*)$")
NOME = re.compile(r"(?<=\s)[A-ZÀ-Ý][\wÀ-ÿ]+(?:\s+(?:(?:d[aeo]s?)\s+)?[A-ZÀ-Ý0-9][\wÀ-ÿ]*)*")


def troca(dito, antes):
    """"quantos habitantes tem a França?" "e a da Itália?": o mesmo pedido com o outro nome, sem precisar da IA. "" se nao for assim."""
    o = arruma(dito)
    k, nomes = TROCA.match(o), list(NOME.finditer(arruma(antes)))
    if not k or not k[1][0].isupper() or len(nomes) != 1:
        return ""
    a, n = arruma(antes), nomes[0]
    return f"{a[:n.start()]}{k[1]}{a[n.end():]}?"


def completa(dito, falas):
    """falas: [(quando, pergunta, mensagens)], a mais nova por fim. -> a pergunta inteira, ou "" se nao deu."""
    dito = enxuga(dito)      # "em qual rádio pesquise?": o "pesquise" nao e parte da pergunta, e a IA o tira
    antes = [(q, " ".join(m.get("content") or "" for m in ms if m.get("role") == "assistant").removeprefix(modelo.DE_CABECA)[:220]) for _, q, ms in falas[-3:]]
    if not antes or any(pesquisa_ia._pessoal(plano(arruma(q))) for q, _ in antes[-1:]):
        return ""
    antes = [(q, r) for q, r in antes if not pesquisa_ia._pessoal(plano(arruma(q)))]
    if antes and (r := troca(dito, antes[-1][0])):
        return r
    conversa = "".join(f"Pergunta: {q}\nResposta: {r}\n" for q, r in antes)
    ms = [{"role": "system", "content": PAPEL}]
    for a, b in EXEMPLOS:
        ms += [{"role": "user", "content": a}, {"role": "assistant", "content": b}]
    try:
        r = modelo._chama(modelo.na_placa() or modelo.lugares.MODELO, [*ms, {"role": "user", "content": f"{conversa}Última pergunta: {dito}"}])["texto"]
    except (OSError, ValueError, KeyError, IndexError):
        return ""
    r = re.sub(r'^["“]|["”]$', "", r.strip().split("\n")[0]).strip()
    r = re.sub(r"^E (\w)", lambda k: k[1].upper(), r)      # "E a população da Itália?"
    novas, pedidas = pesquisa_ia.raizes(r), pesquisa_ia.raizes(dito)
    sabidas = pesquisa_ia.raizes(" ".join(q + " " + " ".join(m.get("content") or "" for m in ms) for _, q, ms in falas[-3:] if not pesquisa_ia._pessoal(plano(arruma(q))))) | pedidas | VERBOS
    fora = [w for w in re.findall(r"\w+", r)[1:] if len(w) > 2 and plano(w)[:4] in novas - sabidas]
    perdidas = {x for x in pedidas - SOBRAM if not any(n[:3] == x[:3] for n in novas)}      # "acho" e "achar" sao a mesma
    if "?" not in r or len(r) > 140 or LA.search(plano(arruma(r))) or pesquisa_ia._pessoal(plano(arruma(r))) or len(fora) > 1 or any(not w.islower() for w in fora) or len(perdidas) > (1 if len(pedidas) == 2 and " ou " in dito else len(pedidas) // 3) or assunto.PRONOME.search(plano(r)) or novas == pedidas and COMECA.match(plano(arruma(dito))):
        return ""
    return r
