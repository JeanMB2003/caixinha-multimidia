"""Pesquisa na internet pelo SearXNG da casa. Sai so a pergunta: nada de aparelhos, endereco ou conversa.
O que volta e texto de desconhecidos: serve para a IA ler e responder, numa passada sem ferramenta nenhuma (modelo.py)."""
import difflib
import html
import json
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

import lugares
from texto import arruma, plano

PRAZO, QUANTOS, TRECHO = 3, 6, 260
LEMBRA, PAUSA = 600, 300      # segundos
RESERVA = lugares.E("QUIRON_RESERVA", "")      # buscadores a mais, ex.: "bing,yahoo". Vazio = nenhum: a pessoa decide para quem as perguntas podem ir
JA = r"\b[nd]?es[st][ea] (?:ano|mes|semana|temporada)\b"      # "esse ano" diz quando; nao e um "esse" que depende da fala anterior
MUDA = re.compile(JA + r"|\b(cinemas?|em cartaz|hoje|ontem|amanha|agora|semana|ultim[ao]s?|proxim[ao]s?|atual\w*|recente\w*|noticias?|manchetes?|clima|previsao|chov\w+|chuva|temperatura|cotacao|dolar|euro|bitcoin|preco|custa|ganhou|venceu|placar|jogo|joga|resultado|campe\w+|tabela|estrei\w+|lanc\w+|presidente|prefeit\w+|governador\w*|eleic\w+|20[2-9]\d)\b")      # o que a IA nao tem como saber de cabeca
TEMPO = re.compile(r"\b(clima|previsao|chov\w+|chuva|temperatura|(faz|fazer|fazendo) (frio|calor)|como (esta|ta) o tempo)\b")
FATO = re.compile(r"^(?:e verdade que|em que|de que|(?:me )?(?:diz|diga|fala|conta) (?:quem|qual|quando|onde|o que)|voce sabe (?:quem|qual|quando|onde|o que)|quem|qual|quais|quando|onde|quant[oa]s?|que dia|que ano)\b")
PERGUNTA = re.compile(FATO.pattern + r"|\bde que$|^(?:vai|que filmes?|tem|teve|como|o que|por ?que|(?:me )?(?:fala|conta|diz|da|le) (?:as |os |a |o )?(?:noticias?|manchetes?|previsao|resultado|placar|cotacao)|noticias?|previsao|placar|cotacao|resultado)\b")
DAQUI = re.compile(r"\b(voce|voces|quiron|eu|me chamo|meu|minha|meus|minhas|nossa|nosso|seu|sua|teu|tua|aqui em casa|la em casa|senha|luz|luzes|lampadas?|volume|caixinha)\b")      # assunto da casa ou da pessoa nao vai para fora
SOLTA = re.compile(r"^(?:e|mas|entao)\b|\b(ele|ela|eles|elas|dele|dela|deles|delas|disso|isso|nisso|nele|nela|esse|essa|desse|dessa|nesse|nessa)\b|\b(?:a|o|as|os|da|do|na|no) (?:papel|serie|filme|livro|personagem|atriz|ator|cantora?|banda|autora?|diretora?|marido|esposa|mulher|filh[ao]|historia|cidade|pais|time)(?: (?:se|foi|e|era|tem|teve|fez|passa|acab\w+|termin\w+|comec\w+|nasceu|morreu|ganhou|saiu|lancou|mora|fica)\b.*)?$")      # so faz sentido com a fala anterior, que nao sai daqui
CHAMA = r"^(?:(?:(?:ei|hey|oi|ola|ok|quiron|por favor|por gentileza|voce pode|voce poderia|pode|consegue|agora|entao|ai)\s+)+(?=\S)|(?:(?:voce )?(?:sabe|saberia)(?: me)?(?: dizer| falar)?|(?:eu )?(?:quero|queria|gostaria de) saber|(?:voce )?(?:pode |poderia )?me (?:diz|dizer|fala|falar))\s+(?=(?:quem|qual|quais|quando|onde|quant[oa]s?|o que|em que|que)\b))+"
_MANDA = r"(?:pesquis(?:a|e|ar)|procur(?:a|e|ar)|busc(?:a|ar)|busque|(?:da|de) uma (?:pesquisada|procurada)|(?:faz|faca|fazer) uma (?:pesquisa|busca))"
_CAUDA = r"(?: (?:isso|ai|entao|sim|pra mim|para mim|por favor|agora|(?:no|na) (?:google|internet|web|rede)))*"
SO_ISSO = re.compile(rf"(?:(?:nao|sim|mas|entao|ta|vai|ok|ei|quiron|por favor|agora|voce|pode|poderia|consegue|quero que|e)\s+)*{_MANDA}{_CAUDA}")      # "pesquise", "pode pesquisar", "procura ai": vale a pergunta de antes
NO_FIM = re.compile(rf"[ ,.?!]+(?:(?:voce )?(?:pode|poderia|consegue) {_MANDA}{_CAUDA}|(?:pesquis[ae]|busque|procure){_CAUDA}|{_MANDA}(?= ){_CAUDA})$")      # "quem e fulano pode pesquisar"
TEM_NET = re.compile(r"(?:(?:ei|quiron|mas|e|entao)\s+)*(?:voce )?(?:tem|esta com|ta com|consegue|pode|sabe|usa)(?: (?:acesso|usar|acessar|entrar|pesquisar|buscar|procurar|navegar|conexao))?(?: (?:a|na|no|pela|com|com a|coisas na|algo na))? (?:internet|web|google)(?: sim| mesmo)?")
SEM_NET = re.compile(r"\bnao (?:\w+ ){0,3}?(?:tenho|possuo|consigo|posso|sei)\b[^.;!?]{0,50}\b(?:internet|online|web|tempo real|pesquis\w+|naveg\w+|fazer buscas?|buscar)\b|\bsem (?:acesso a )?internet\b")      # mentira: ele pesquisa


def pedida(o):
    """"pesquisa X", "procura X na internet", "busca no google X" -> X, ou "". o = frase arrumada, com acento."""
    p = plano(o)
    a = re.match(CHAMA, p)
    ini = a.end() if a else 0
    m = re.match(r"(?:faz(?:er)? uma (?:pesquisa|busca)|pesquis[ae]r?|procur[ae]r?|procure|busc[ae]r?|busque|da uma (?:pesquisada|procurada))\b(?: (?:ai|pra mim|para mim))*(?: (?:no|na) (?:google|internet|web|rede))?(?: (?:por|sobre|e me (?:diz|fala|conta)))*\s+", p[ini:])
    if not m or re.search(r"\b(musicas?|youtube|cancao)\b", p):
        return ""
    x = o[ini + m.end():]
    z = re.search(r"(?:\s+(?:(?:no|na) (?:google|internet|web|rede)|pra mim|para mim|por favor|ai|e me (?:diz|fala|conta)))+$", plano(x))
    x = (x[:z.start()] if z else x).strip()
    return "" if plano(x) in ("", "no google", "na internet", "na web") else x[:120]


def no_fim(o):
    """"quem e fulano pode pesquisar" -> "quem e fulano", ou "". o = frase arrumada."""
    m = NO_FIM.search(plano(o))
    x = o[:m.start()].strip(" ,") if m else ""
    return x[:120] if x and PERGUNTA.search(re.sub(CHAMA, "", plano(x))) and not DAQUI.search(re.sub(CHAMA, "", plano(x))) else ""


def solta(p):
    """So faz sentido com a fala anterior? "quem e fulana atriz de tal serie quantos anos ela tem" ja diz quem e ela."""
    p = re.sub(JA, "", p)
    if not SOLTA.search(p):
        return False
    m = re.match(r"((?:quem|qual|quais|o que|onde|quando)\b.+?) (?:e )?(?:quant[oa]s?|quando|onde|qual|quais|em que|que|o que|de onde)\b", p)
    return not (m and len(m[1].split()) > 2 and FATO.search(m[1]) and not SOLTA.search(m[1]))


def da_conversa(frases):
    """As falas da pessoa, a ultima por fim -> o que pesquisar: a ultima pergunta, com a de antes se ela depender dela. So perguntas sobre o mundo saem daqui."""
    limpas = [re.sub(r"[ ?!.]+$", "", arruma(f)) for f in frases]
    limpas = [no_fim(f) or f for f in limpas if not SO_ISSO.fullmatch(plano(f))]
    if not limpas:
        return ""
    x = pode(limpas[-1])
    if x:
        return x
    u = re.sub(CHAMA, "", plano(limpas[-1]))
    if PERGUNTA.search(re.sub(r"^(?:e|mas|entao) ", "", u)) and not DAQUI.search(u) and len(limpas) > 1:
        antes = next((a for f in reversed(limpas[:-1]) if (a := pode(f))), "")
        return f"{antes} {limpas[-1]}"[:160] if antes else ""
    return ""


def serve(o):
    """-> (o que pesquisar, se a resposta muda com o tempo). ("", False) se a frase nao e pergunta sobre o mundo."""
    o = arruma(o)
    p = re.sub(CHAMA, "", plano(o))
    if DAQUI.search(p) or solta(p) or not PERGUNTA.search(p):
        return "", False
    m = muda(o)
    return (o[len(o) - len(p):][:120], m) if m or FATO.search(p) else ("", False)


def muda(o):
    """A resposta muda com o tempo? Entao a IA nao pode responder de cabeca."""
    p = plano(o)
    return bool(MUDA.search(p) or TEMPO.search(p))


def pode(o):
    """A IA nao soube: da para tentar na internet?"""
    o = arruma(o)
    p = re.sub(CHAMA, "", plano(o))
    return o[len(o) - len(p):][:120] if PERGUNTA.search(p) and not DAQUI.search(p) and not solta(p) else ""


def falta(o):
    """O que falta dizer para a busca servir -> (pergunta, como a resposta entra na frase), ou None."""
    if sem_cidade(o):
        return "De qual cidade?", " em {}"
    if re.search(r"\b(jogo|placar|partida)\b", plano(o)) and not re.sub(r"\b(quem|qual|quanto|como|foi|e|ganhou|venceu|ficou|terminou|jogou|o|a|do|da|de|os|as|jogo|placar|partida|resultado|ultim[ao]|ontem|hoje|agora|deu|me|diz|fala)\b|\W", "", plano(o)):
        return "De qual time?", " do {}"
    return None


def sem_cidade(o):
    """"vai chover hoje?": falta dizer onde."""
    p = plano(o)
    resto = re.sub(r"\b(?:no|na|em|de|do) (?:fim de semana|final de semana|proxim\w+ \w+|momento|dia|manha|tarde|noite|semana|tempo|clima|chuva|segunda|terca|quarta|quinta|sexta|sabado|domingo)\b", " ", p)
    return bool(TEMPO.search(p)) and not re.search(r"\b(?:em|no|na|de|do|da|para|pra) \w{3,}", re.sub(r"\b(?:para|pra|de) (?:hoje|amanha|agora|noite|tarde)\b", " ", resto))


def _limpo(t, n):
    t = re.sub(r"https?://\S+|www\.\S+", " ", str(t or ""))
    return " ".join("".join(c if c.isprintable() else " " for c in t).split())[:n]


def filtro(q):
    """Noticia vem da busca de noticias; jogo recente, so de paginas deste mes: sem isso a busca traz placar de meses atras."""
    p = plano(q)
    if re.search(r"\b(noticias?|manchetes?)\b", p):
        return {"categories": "news", "time_range": "day"}
    return {"time_range": "month"} if re.search(r"\b(jogo|joga|jogou|placar|resultado|partida)\b", p) and re.search(r"\b(hoje|ontem|ultim\w+|semana)\b", p) else {}


_lembra, _descanso = {}, {"ate": 0.0, "vazias": 0, "seguidas": 0}      # perguntas de agora ha pouco; e a pausa quando os buscadores bloqueiam


def procura(q):
    """-> ["titulo: trecho", ...], nunca vazio. Levanta OSError se nao deu para pesquisar ou nada veio.
    Bloqueados, os buscadores devolvem uma lista vazia: ai a casa fica uns minutos sem perguntar nada, para o bloqueio nao aumentar."""
    agora, k = time.monotonic(), plano(q)
    if k in _lembra and agora - _lembra[k][0] < LEMBRA:
        return _lembra[k][1]
    f, r, ruins = filtro(q), [], 0
    if agora < _descanso["ate"]:
        if not RESERVA:
            raise OSError("busca: em pausa")
    else:
        try:
            r, ruins = _pede(q, f, PRAZO / 2 if RESERVA else PRAZO)
        except OSError:
            if not RESERVA:
                raise
            ruins = 2      # calados tambem estao fora: nos proximos minutos vai direto para a reserva
    if not RESERVA and not r and not ruins and "categories" in f and (resta := PRAZO - (time.monotonic() - agora)) > .3:      # as vezes nao ha noticia do assunto no dia
        r, ruins = _pede(q, {}, resta)
    _descanso["vazias"] = 0 if r or not ruins else _descanso["vazias"] + 1
    if r:
        _descanso["seguidas"] = 0
    if not r:
        if ruins > 1 or _descanso["vazias"] > 1:      # um so fora pode ser azar de uma pergunta sem resposta
            _descanso.update(ate=time.monotonic() + PAUSA * (min(12, 2 ** _descanso["seguidas"]) if RESERVA else 1), vazias=0, seguidas=_descanso["seguidas"] + 1)      # com a reserva, enquanto seguem mudos espera o dobro, ate 1 hora: cada tentativa atrasa a resposta em 1,5 s
        if RESERVA:
            r = _pede(q, {**({} if "categories" in f else f), "engines": RESERVA}, PRAZO * .8)[0]
        if not r:
            raise OSError("busca: nada veio")
    if len(_lembra) >= 40:
        del _lembra[min(_lembra, key=lambda x: _lembra[x][0])]
    _lembra[k] = time.monotonic(), r
    return r


NOME = re.compile(r"\b[A-ZÀ-Ý][\w'’-]+(?: (?:d[aeo]s? )?[A-ZÀ-Ý][\w'’-]+){1,2}")


def parecido(q, achados):
    """O Whisper escreve nomes de ouvido ("nem pompeu"). Se a pergunta nao traz o nome certo e os resultados trazem um quase igual -> "Ellen Pompeo". Senao, ""."""
    ditas = [w for w in plano(q).split() if len(w) > 4]
    tudo = set(plano(" ".join(achados)).split())
    votos = {}
    for n in NOME.findall(" . ".join(achados)):
        ult = plano(n).split()[-1]
        if len(ult) > 4 and ult not in ditas and any(w not in tudo and w[0] == ult[0] and difflib.SequenceMatcher(None, w, ult).ratio() >= .8 for w in ditas):
            votos[n] = votos.get(n, 0) + 1
    return max(votos, key=votos.get) if votos else ""


def nomes_nos_resultados(q, achados):
    """As palavras da pergunta que os resultados escrevem com maiuscula no meio da frase: "xuxa" -> {"xuxa"}. "quantos" nao, porque tambem aparece minuscula."""
    grandes, todas = {}, {}
    for x in achados:
        for m in re.finditer(r"(?<=[a-zà-ÿ,] )([A-Za-zÀ-ÿ]\w{2,})", str(x)):
            k = plano(m[1]); todas[k] = todas.get(k, 0) + 1; grandes[k] = grandes.get(k, 0) + m[1][0].isupper()
    return {w for w in re.findall(r"\w{3,}", plano(arruma(q))) if w not in ("quantos", "quantas", "quanto", "qual", "quais", "quem", "quando", "onde", "como", "que", "idade", "anos") and grandes.get(w, 0) >= 2 and grandes[w] >= .8 * todas[w]}


def do_assunto(q, achados):
    """"a população da Itália" trouxe junto a pagina do IBGE, e a resposta saiu com o numero do Brasil: fica so o que cita o nome perguntado, se sobrar o bastante."""
    nomes = {plano(n) for n in re.findall(r"(?<=\s)[A-ZÀ-Ý][\wÀ-ÿ]{2,}", arruma(q))}
    nomes = nomes or nomes_nos_resultados(q, achados)      # a Alexa manda tudo minusculo
    r = [x for x in achados if nomes & set(re.findall(r"\w+", plano(x)))]
    return r if len(r) >= 3 else achados


def com_ano(q, ano):
    """"a ultima copa": sem o ano, a busca traz a pagina mais famosa, que costuma ser a de uma edicao passada."""
    p = plano(q)
    return f"{q} {ano}" if re.search(JA + r"|\b(ultim[ao]|atual|mais recente)\b", p) and not re.search(r"\b(19|20)\d\d\b", p) and not filtro(q) else q


class Achado(str):
    """O trecho que a IA le, com a pagina de onde veio, para a tela mostrar."""
    pagina = None


COMUNS = set("www m pt br com org net gov edu info blog co amp web noticias".split())


def _sem_marcas(t):
    """"Quem <b>voou</b> &amp; quando" -> "Quem voou & quando". "a < b" fica como esta."""
    return html.unescape(re.sub(r"</?[a-zA-Z][^<>]{0,200}>", "", str(t or "")))


def _achado(x):
    a = Achado(_limpo(x.get("title"), 90) + ": " + _limpo(x.get("content"), TRECHO))
    try:
        host = (urllib.parse.urlsplit(str(x.get("url") or "")).hostname or "").removeprefix("www.")
    except ValueError:
        host = ""
    if host:
        titulo, nome = _limpo(_sem_marcas(x.get("title")), 140), ""
        m = re.match(r"(.{4,}?)\s+[-|–—]\s+([^-|–—]{2,40})$", titulo)
        if m and any(len(w) > 1 and w in host.replace("-", "") for w in re.findall(r"\w+", plano(m[2]))):      # "O 14-Bis - Wikipédia": o nome do site vem no titulo
            titulo, nome = m[1], m[2].strip()
        nome = nome or max([p for p in host.split(".") if p not in COMUNS] or [host], key=len).capitalize()
        a.pagina = {"nome": nome, "site": host[:60], "titulo": titulo, "trecho": _limpo(_sem_marcas(x.get("content")), 700)}
    return a


def cartao(achados):
    """As paginas de onde a resposta veio. O texto e de desconhecidos: a tela so escreve, nunca interpreta."""
    l = {a.pagina["site"] + a.pagina["titulo"]: a.pagina for a in achados if getattr(a, "pagina", None)}
    return {"tipo": "fontes", "fontes": list(l.values())} if l else {}


def tem_net():
    """A casa esta com internet? Serve para nao culpar a internet quando so os buscadores nao responderam."""
    try:
        socket.create_connection(("api.open-meteo.com", 443), 1).close()
        return True
    except OSError:
        return False


def _pede(q, f, prazo):
    """-> (trechos, quantos buscadores nao responderam)"""
    h, porta = lugares.busca()
    u = f"http://{h}:{porta}/search?" + urllib.parse.urlencode({"q": q, "format": "json", "language": "pt-BR", **f})
    try:
        with urllib.request.urlopen(u, timeout=prazo) as r:
            d = json.loads(r.read(2_000_000))
        r = [_limpo(a, TRECHO) for a in d.get("answers") or [] if isinstance(a, str)] + [_limpo(i.get("content"), TRECHO) for i in d.get("infoboxes") or []]
        r += [_achado(x) for x in d.get("results") or [] if x.get("content")]
        ruins = len(d.get("unresponsive_engines") or [])
        certo = [_limpo(x, 90) for x in d.get("corrections") or [] if isinstance(x, str)]
        r = r and [f"O buscador corrigiu a pergunta para: {x}" for x in certo[:1]] + r
    except (ValueError, AttributeError, TypeError, urllib.error.HTTPError) as e:
        raise OSError("busca: " + type(e).__name__) from e
    return [x for x in dict.fromkeys(r) if x][:QUANTOS], ruins
