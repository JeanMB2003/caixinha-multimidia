"""De quem ou do que se esta falando: "pesquise a idade dela", depois de "quem e Ellen Pompeo?", vira "pesquise a idade da Ellen Pompeo".
So regras, sem a IA. Sem assunto claro, quem chama pergunta. Assunto da familia ("minha filha") nunca vira pesquisa."""
import re

import busca
from texto import arruma, plano

GENTE = r"(?:pessoa|atriz|ator|cantora?|autora?|diretora?|jogadora?|personagem|homem|mulher|moca|rapaz|cara)"
COISA = r"(?:serie|filme|livro|musica|novela|jogo|time|banda|cidade|pais|empresa|lugar|carro|celular|programa)"
PRONOME = re.compile(rf"\b(?:(?P<d>d)(?:(?P<g>el[ae])s?|ess[ae]s?(?: (?P<n>{GENTE}|{COISA}))?|isso)|(?P<em>n)(?:(?P<g2>el[ae])s?|ess[ae]s?(?: (?P<n2>{GENTE}|{COISA}))?|isso)|(?:el[ae]s?|ess[ae]s? (?P<n3>{GENTE}|{COISA})|isso))\b")
DADO = r"(?:idade|altura|peso|signo|nome|nome completo|nome verdadeiro|biografia|historia|vida|carreira|filmografia|discografia|marido|esposa|mulher|namorad[ao]|filh[ao]s?|pais|mae|pai|irma|irmao|irmaos|nacionalidade|patrimonio|fortuna|aniversario|data de nascimento|profissao|instagram|foto|fotos|filmes|series|livros|musicas|elenco|preco|populacao|capital|significado|autora?|diretora?)"
PESSOAL = re.compile(r"\b(?:idade|signo|marido|esposa|namorad[ao]|filh[ao]s?|mae|irmaos?|irma|biografia|nacionalidade|aniversario|nascimento|quantos anos|nasceu|casad[ao]|instagram)\b")      # so gente tem
FAMILIA = re.compile(r"\b(?:meu|minha|meus|minhas|nosso|nossa|seu|sua)\b")
MANDA = re.compile(rf"(?:{busca.CHAMA[1:]})?(?:(?:eu )?quero que (?:voce )?|(?:da|tem como) (?:pra |para )?(?:voce )?)?{busca._MANDA}\b")
CORTE = re.compile(r"(?:,| (?:e )?(?:quant[oa]s?|quando|onde|qual|quais|que idade|que ano|em que|por ?que|como|o que|ela|ele)\b| e (?:(?:a|o|as|os) )?" + DADO + r"\b| (?:hoje em dia|atualmente|mesmo|por favor|na internet|no google|no youtube)\b).*$")
_ART = r"(?P<art>(?:a|o|as|os|uma?) )?"
JEITOS = (      # (como a pessoa diz, e gente?). A primeira que servir
    (re.compile(rf"(?:quem (?:e|foi|era|sao|seria|eh)) (?:mesmo )?{_ART}(?P<x>.+)"), True),
    (re.compile(r"(?P<art>)(?P<x>quem (?!e\b|foi\b|era\b|sao\b).+)"), True),      # "quem pintou a mona lisa": e essa pessoa
    (re.compile(rf"(?:quantos anos|que idade|qual a idade) (?:(?:tem|tinha|fez|faz) )(?:hoje )?{_ART}(?P<x>.+)"), True),
    (re.compile(rf"(?:quando|onde|em que (?:ano|dia|cidade|pais)) (?:foi que )?(?:nasceu|morreu|mora|vive) {_ART}(?P<x>.+)"), True),
    (re.compile(rf"(?:quantos anos|que idade) (?:d?[ao] )?(?P<art>)(?P<x>.+?) (?:tem|tinha|fez)"), True),
    (re.compile(rf"(?:qual (?:e |foi |era )?|quais (?:sao )?)?(?:(?:a|o|as|os) )?{DADO}(?: e (?:(?:a|o|as|os) )?{DADO})? d(?P<art>[aeo]s? )(?P<x>.+)"), None),
    (re.compile(rf"(?:o que (?:e|foi|sao|significa)|que (?:e|sao)) {_ART}(?P<x>.+)"), False),
    (re.compile(r"qual (?:e |foi |era )?(?P<art>(?:a|o) )(?P<x>.+)"), False))


def _limpo(x):
    return re.sub(r"[\s,]+$", "", x)


def achar(frase):
    """-> (artigo, nome, e gente?) do que a frase fala, "" se e da familia de quem fala, None se nao diz."""
    for f in re.split(r"[?!;]+|\.(?:\s|$)|\.{2,}", str(frase or "")):
        o = arruma(f); o = o[len(o) - len(re.sub(busca.CHAMA, "", plano(o))):]
        o = busca.pedida(o) or busca.no_fim(o) or o
        p = plano(o)
        if FAMILIA.search(p):
            return ""
        if not p or busca.DAQUI.search(p) or busca.TEMPO.search(p) or re.search(r"\bque horas\b|\bque dia\b", p):
            continue
        mandou = MANDA.match(plano(arruma(f)))
        for rx, gente in JEITOS:
            if m := rx.fullmatch(p):
                break
        else:
            m, gente = re.fullmatch(_ART + r"(?P<x>.+)", p) if mandou else None, None      # "pesquise sobre ellen pompeo"
        if not m:
            if not mandou and not busca.PERGUNTA.search(p) and (n := busca.NOME.search(o, o.find(" ") + 1)):      # "vi um filme com a Julia Roberts"
                return "", n[0], True
            continue
        x = _limpo(o[m.start("x"):m.end("x")][:len(CORTE.sub("", p[m.start("x"):m.end("x")]))])
        if x and len(x.split()) <= 10 and not PRONOME.search(plano(x)):
            art = (m["art"] or "").strip()
            return art if art in ("a", "o", "as", "os") else "", x, gente
    return None


def falta(frase):
    """Pedido de pesquisa com "dela", "disso", sem dizer de quem na propria frase?"""
    o = arruma(frase); p = plano(o)
    m = MANDA.match(p)
    fim = busca.no_fim(o)
    if not m and not fim or busca.SO_ISSO.fullmatch(p):
        return False
    ini = m.end() if m else 0
    q = PRONOME.search(re.sub(busca.JA, lambda j: "#" * len(j[0]), p), ini)
    if not q or re.search(r"\b(?:musicas?|cancao)\b", p) and "youtube" not in p and not q["g"]:      # "procura essa musica" e a que toca
        return False
    antes = re.sub(r"^\s*(?:(?:por|sobre|mais|pra mim|para mim|no google|na internet|no youtube)\s+)*", "", p[ini:q.start()]).strip()
    # "ellen pompeo e a idade dela", "a idade da ellen e o marido dela", "quem e fulana e quantos anos ela tem"
    if fim and not m:
        return busca.solta(p)
    a = achar(re.sub(r" e$", "", antes)) if antes else None
    if a and not re.fullmatch(DADO, plano(a[1])) and (re.search(r"\b(?:quem|quantos|quando|onde|qual) ", antes) or re.search(rf"\b{DADO} d[aeo]s? ", antes)):
        return False
    inicio = re.split(r" e (?=(?:(?:a|o|as|os) )?" + DADO + r"\b)| (?=quantos |quando |onde |qual )", antes)
    return not (len(inicio) > 1 and inicio[0] and not re.match(rf"(?:(?:a|o|as|os) )?{DADO}\b|quantos |quando |onde |qual |se ", inicio[0]))


def completa(frase, a):
    """Poe o nome no lugar do pronome."""
    art, nome, _ = a
    o = arruma(frase)
    m0 = MANDA.match(plano(o)); ini = m0.end() if m0 else 0

    def troca(m):
        n = m["n"] or m["n2"] or m["n3"]
        g = art or ("" if nome.lower().startswith("quem ") else "a" if (m["g"] or m["g2"]) == "ela" else "o" if m["g"] or m["g2"] else "")
        if n:      # "dessa atriz" -> "da atriz Ellen Pompeo"
            fem = re.search(r"ess(a)", m[0])
            return ("d" if m["d"] else "n" if m["em"] else "") + ("a " if fem else "o ") + n + " " + nome
        return ("d" + (g or "e") + " " if m["d"] else ("n" + g if g else "em") + " " if m["em"] else (art + " " if art else "")) + nome
    p, fora = plano(o), []
    i = ini
    for k, m in enumerate(PRONOME.finditer(re.sub(busca.JA, lambda j: "#" * len(j[0]), p), ini)):
        if k:      # "a idade dela e o marido dela": o nome uma vez basta
            break
        fora.append(o[i:m.start()] + troca(m)); i = m.end()
    return o[:ini] + "".join(fora) + o[i:]


def pessoal(frase):
    return bool(PESSOAL.search(plano(frase)))


def recente(frases, frase):
    """O assunto da ultima fala que tem um. "a idade dela" so aceita gente. -> None se nao ha um claro."""
    for f in reversed(frases):
        a = achar(f)
        if a == "":
            return None
        if a:
            return None if a[2] is False and pessoal(frase) else a
    return None


def resposta(texto):
    """A pessoa disse de quem e: "da Ellen Pompeo" -> ("a", "Ellen Pompeo", None)."""
    o = arruma(texto)
    m = re.match(r"(?:(?:e|eh|foi|sobre|quero) )?(?:d?(?P<a>a|o|as|os|e) )?", plano(o))
    x = o[m.end():]
    return (m["a"] if m["a"] in ("a", "o", "as", "os") else "", x, None) if x else None


def pergunta(frase):
    return "De quem?" if pessoal(frase) else "De quem ou do que você está falando?"


PAPEL = r"(?:autora?|diretora?|criadora?|inventora?|dono|dona|fundadora?|presidente|prefeit[ao]|governadora?|marido|esposa|mulher|namorad[ao]|pai|mae|irmao|irma|filh[ao]|tecnic[ao]|cantora?|vocalista|ator|atriz|protagonista|apresentadora?|escritora?|compositora?|pintora?|chefe|rei|rainha|papa|campea|campeao|vencedora?)"
PEDE_GENTE = re.compile(rf"\bquem (?!(?:e|foi|era|eh) )\w+|\bquem (?:e|foi|era|eh) (?:mesmo )?(?:(?:a|o) )?(?:\w+ )?{PAPEL} (?:d[aeo]s?|atual)\b")      # a resposta e uma pessoa, que a frase nao diz
ELE = re.compile(r"\b(?:d?el[ae]|nel[ae])\b")


def da_resposta(q, resposta):
    """"quem dirigiu o filme X?" -> "Foi o Walter Salles." -> ("", "Walter Salles", True): e dele que se fala em seguida. None se a resposta nao traz um nome novo."""
    if not PEDE_GENTE.search(plano(arruma(q))) or busca.DAQUI.search(re.sub(busca.CHAMA, "", plano(arruma(q)))) or FAMILIA.search(plano(q)):
        return None
    ditas = set(plano(arruma(q)).split())
    nomes = busca.NOME.findall(re.sub(r"(?:^|(?<=[.!?] ))(?:Foi|É|Era|O|A|Quem|Segundo|Acho|Olha|Poxa|Olá|Oi|Beleza),? ", "", resposta))      # "Foi Walter Salles"
    return next((("", n, True) for n in nomes if not ditas & {w for w in plano(n).split() if len(w) > 3}), None)
