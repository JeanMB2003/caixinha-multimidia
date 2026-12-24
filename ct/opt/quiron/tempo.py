"""Temporizador, alarme e a data, por regra. Quem conta e toca e o Relogio da caixinha; aqui so se entende o que foi dito."""
import re
import time

from texto import numeros, plano

DIAS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")
MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
CONTA, TOCA = r"\b(temporizador|timer|taimer)\b", r"\b(alarme|despertador)\b"
AVISA = r"^(?:me |pode me )?(?:avis[ae]r?|lembr[ae]r?|cham[ae]r?|acord[ae]r?|despert[ae]r?)\b"
TIRA = r"^(?:pode |quero )?(cancel\w*|tir[ae]r?|apag\w+|remov\w+|desativ\w+|desmarc\w+|deslig\w+|par[ae]r?|encerr\w+)\b"
UN = {"h": 3600, "m": 60, "s": 1}


def _limpa(p):
    """Texto plano com os numeros em algarismo: "uma hora e meia" -> "1 hora e 30 minutos"."""
    p = re.sub(r"\bmeia hora\b", "30 minutos", p.replace("-", " "))
    p = re.sub(r"\b(horas?) e meia\b", r"\1 e 30 minutos", p)
    p = re.sub(r"\b(minutos?) e meio\b", r"\1 e 30 segundos", p)
    p = re.sub(r"\be meia\b", "e 30", p).replace("meio dia", "12").replace("meia noite", "0")
    return re.sub(r"\b(?:um|uma) (?=(?:hora|minuto|segundo)s?\b)", "1 ", numeros(p))


def duracao(p):
    """Segundos ditos na frase, ou 0."""
    n = re.sub(r"\b(\d+) ?h ?(\d{2})\b", r"\1 h \2 min", _limpa(p))
    return sum(int(q) * UN[u[0]] for q, u in re.findall(r"\b(\d{1,4}) ?(horas?|h|minutos?|min|segundos?|seg|s)\b", n))


def dita(seg):
    """90 -> "1 minuto e 30 segundos"."""
    ps = [(seg // 3600, "hora"), (seg % 3600 // 60, "minuto"), (seg % 60, "segundo")]
    ps = [f"{q} {n}{'s' if q > 1 else ''}" for q, n in ps if q]
    return " e ".join([", ".join(ps[:-1]), ps[-1]] if len(ps) > 1 else ps)


def hora(p):
    """(h, m) dita depois de "as", "para as", "das"... ou None."""
    m = re.search(r"\b(?:as|a|pras?|para|das?|de|ao|pro)(?: as| o| a)? (\d{1,2})(?: ?h(?:oras?\b|(?![a-z])))?(?: e)?(?: ?(\d{1,2})\b)?(?: minutos)?(.*)$", _limpa(p))
    if not m:
        return None
    h, mi = int(m[1]), int(m[2] or 0)
    if re.search(r"\b(da|de) (tarde|noite)\b", m[3]) and 1 <= h < 12:
        h += 12
    return (h, mi) if h < 24 and mi < 60 else None


def _nome(o, p):
    """Para que e: "para o macarrao", "lembra de tirar o bolo daqui a...". Sai com acento."""
    m = re.search(r"\blembr\w+ (?:de |do |da |que )?(.+?)(?: em| daqui| depois de)\b", p) or re.search(r"\b(?:minutos?|horas?|segundos?|meia|meio)\s+(?:para|pra|pro|do|da|de)\s+(?:o |a |os |as )?(.+)$", p) or re.search(r"\b(?:para|pra|pro|do|da)\s+(?:o |a |os |as )?([a-z ]+?) (?:de|em|por|com)\b", p)
    n = o[m.start(1):m.end(1)].strip() if m else ""
    return n[:40] if not duracao(plano(n)) else ""


def entende(o, p, agora=None):
    """-> passos, ou None se a frase nao e sobre isso. o = com acento, p = plano, do mesmo tamanho."""
    agora = agora or time.localtime()
    if re.fullmatch(r"(?:me diz |me fala |sabe )?(?:que|qual) (?:dia|data)(?: (?:e|que e|da semana))*(?: hoje)?(?: e)?|(?:qual )?(?:e )?a data(?: de)?(?: hoje)?", p):
        return [{"diz": f"Hoje é {DIAS[agora.tm_wday]}, {agora.tm_mday} de {MESES[agora.tm_mon - 1]}."}]
    conta, toca, avisa = re.search(CONTA, p), re.search(TOCA, p), re.search(AVISA, p)
    conta = conta or (re.fullmatch(r"(?:cont|marc|cronometr)(?:a|ar|e)(?: (?:ai|pra mim))? (?:\d+|uma?|meia)(?: e)? (?:minutos?|segundos?|horas?)(?: e meia| e meio)?(?: (?:pra|para) mim| ai)?", numeros(p)) and duracao(p))      # "conta 20 minutos pra mim"
    if not (conta or toca or avisa):
        return None
    if re.search(r"\b(quanto|falta|quais|qual|tem|mostr\w+)\b", p) and (conta or toca):
        return [{"faz": ("abrir_app", {"nome": "relógio"})}]
    if re.search(TIRA, p) and (conta or toca):
        h = hora(p) if toca else None
        return [{"faz": ("apagar_alarme", {"hora": f"{h[0]}:{h[1]:02}"})}] if h else [{"faz": ("parar_alarme", {"qual": "temporizador" if conta else "alarme"})}]
    d = duracao(re.sub(r"\b(as|das|para as|pras) .*$", "", p) if toca else p)
    if conta or (d and (avisa or toca)):
        if not d:
            return [{"pergunta": "De quanto tempo?", "tempo": True}]
        if d > 86400:
            return [{"diz": "O temporizador vai até 24 horas."}]
        return [{"faz": ("temporizador", {"segundos": d, "nome": _nome(o, p)})}]
    if avisa and not toca and not re.search(r"acord|despert", p):
        return None
    if re.search(r"\b(todo|toda|todos|todas|segunda|terca|quarta|quinta|sexta|sabado|domingo|semana|depois de amanha|dia \d+)\b", p):
        return [{"diz": "Só sei marcar para a próxima vez que der a hora. Para outros dias, use o app Relógio."}]
    h = hora(p)
    if not h:
        return [{"pergunta": "Para que horas?", "alarme": True}]
    if "amanha" in p and h > (agora.tm_hour, agora.tm_min):
        return [{"diz": "Esse horário ainda passa hoje, e eu só sei marcar para a próxima vez. Use o app Relógio."}]
    return [{"faz": ("alarme", {"hora": f"{h[0]}:{h[1]:02}"})}]


def completa(p, pendente):
    """Resposta a "De quanto tempo?" e "Para que horas?"."""
    if "tempo" in pendente:
        so = re.fullmatch(r"(?:de |por )?(\d{1,3})", _limpa(p))
        d = int(so[1]) * 60 if so else duracao(p)
        return [{"faz": ("temporizador", {"segundos": d, "nome": ""})}] if 0 < d <= 86400 else None
    h = hora("as " + re.sub(r"^(?:as|para as|pras|a|para|ao) ", "", p))
    return [{"faz": ("alarme", {"hora": f"{h[0]}:{h[1]:02}"})}] if h else None
