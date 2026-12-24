"""Previsao do tempo falada, do Open-Meteo (o mesmo que o mostrador da caixinha usa). Os numeros vem prontos dele: a IA nao interpreta nada, entao a resposta nao muda de uma hora para a outra.
Daqui so sai o nome da cidade que a pessoa falou; nunca o endereco da casa."""
import json
import re
import threading
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta

import lugares
from texto import arruma, parece, plano

CASA = lugares.E("QUIRON_CIDADE", "/var/lib/multimidia/clima.json")      # {"nome", "lat", "lon"}, se a pessoa escolheu a cidade na caixinha
PRAZO, VALE = 4, 600
FALA = re.compile(r"\b(clima|previsao(?! (?:d[aeo]s? )?(?:dolar|bolsa|euro|eleic\w+|inflac\w+|jogo))|chov\w+|chuva|temperatura|(?:faz|fazer|fazendo) (?:muito )?(?:frio|calor|sol)|como (?:esta|ta|vai estar|vai ficar) o tempo|tempo (?:hoje|amanha|agora|em|no|na))\b")
OUTRO = re.compile(r"^(?:toca|toque|tocar|bota|coloca|poe|abre|abra)\b|\b(por ?que|o que e|canta|significa|como se forma\w*|forma|media|recorde|historia|mudancas?|musica|filme|livro|sol tem|do sol|da lua|de marte|corpo|febre|forno|ontem|passad[ao]|ano|meses?|mes|janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b")
SEMANA = ("segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo")
DITO = ("na segunda", "na terça", "na quarta", "na quinta", "na sexta", "no sábado", "no domingo")
QUANDO = re.compile(r"\b(?:(?:para|pra|de|n[ao]|d[ao]|nesta|nessa|neste|nesse|est[ae]|ess[ae]|proxim[ao]|a|o|pro) )*(depois de amanha|amanha|hoje|agora|neste momento|fim de semana|final de semana|semana|proximos dias|(?:segunda|terca|quarta|quinta|sexta)(?: feira)?|sabado|domingo)(?: (?:de|a|d[ao]) (?:manha|tarde|noite))?\b")
ESTADOS = set("acre alagoas amapa amazonas bahia ceara goias maranhao para paraiba parana pernambuco piaui rondonia roraima sergipe tocantins".split()) | {"espirito santo", "mato grosso", "mato grosso do sul", "minas gerais", "minas", "rio grande do norte", "rio grande do sul", "santa catarina", "brasil", "litoral", "interior", "nordeste", "sul"}
APELIDO = {"rio": "Rio de Janeiro", "bh": "Belo Horizonte", "floripa": "Florianópolis", "sampa": "São Paulo", "sp": "São Paulo", "foz": "Foz do Iguaçu", "poa": "Porto Alegre"}
CEU = ((1, "céu limpo"), (2, "sol entre nuvens"), (3, "céu nublado"), (48, "neblina"), (57, "garoa"), (63, "chuva"), (65, "chuva forte"), (67, "chuva com gelo"), (77, "neve"), (81, "pancadas de chuva"), (82, "pancadas fortes de chuva"), (86, "neve"), (99, "chuva com trovoadas"))
_lembra, _trava = {}, threading.Lock()


def _busca(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=PRAZO) as r:
        return json.load(r)


def _pega(url, vale):
    with _trava:
        if url in _lembra and time.monotonic() - _lembra[url][0] < vale:
            return _lembra[url][1]
    r = _busca(url)
    with _trava:
        if len(_lembra) > 40:
            _lembra.clear()
        _lembra[url] = time.monotonic(), r
    return r


def da_casa():
    """A cidade que a pessoa escolheu na caixinha, ou None."""
    try:
        with open(CASA, encoding="utf8") as f:
            c = json.load(f)
        return str(c["nome"]), f"{float(c['lat']):.1f}", f"{float(c['lon']):.1f}"      # uma casa decimal, uns 10 km: a regiao, nao a rua
    except (OSError, ValueError, KeyError, TypeError):
        return None


def le(frase):
    """-> (cidade ou "", quando ou ""), ou None se a frase nao e pergunta sobre o tempo."""
    o = arruma(frase); p = plano(o)
    if not FALA.search(p) or OUTRO.search(p) or len(p) != len(o):
        return None
    q = QUANDO.search(p)
    if q:
        o, p = o[:q.start()] + " " * (q.end() - q.start()) + o[q.end():], p[:q.start()] + " " * (q.end() - q.start()) + p[q.end():]
    f = re.search(r"\b(?:do tempo|o tempo|de chuva|de chover)\b", p)
    ini = max(FALA.search(p).end() if FALA.search(p) else 0, f.end() if f else 0)
    m = re.search(r"\b(?:em|no|na|nos|nas|de|do|da|para|pra)\s+(\w.*)$", p[ini:]) or re.search(r"\bem\s+(\w.*?)\s+(?:vai|esta|ta|faz)\b", p)
    if not m:
        return "", q[1] if q else ""
    ini = ini if m.string != p else 0
    c = " ".join(o[ini + m.start(1):ini + m.end(1)].split())
    c = re.sub(r"\s+(?:por favor|ai|e se vai chover|ou nao|ne|agora)$", "", c, flags=re.I).strip(" ?.!,")
    return re.sub(r"^(?:cidade de|a cidade de)\s+", "", c, flags=re.I)[:60], q[1] if q else ""


def onde(nome):
    """-> (nome, lat, lon), ou None se nao ha cidade com esse nome."""
    nome = APELIDO.get(plano(nome), nome)
    partes = [x.strip() for x in re.split(r",| - ", nome) if x.strip()] or [nome]
    r = _pega("https://geocoding-api.open-meteo.com/v1/search?count=10&language=pt&name=" + urllib.parse.quote(partes[0]), 86400).get("results") or []
    igual = [x for x in r if str(x.get("feature_code", "")).startswith("PPL") and parece(plano(x["name"]), plano(partes[0])) >= .85]
    if len(partes) > 1:
        igual = [x for x in igual if plano(partes[1]) in (plano(x.get("admin1") or ""), plano(x.get("country") or ""))] or igual
    if not igual:
        return None
    x = max(igual, key=lambda x: ((x.get("population") or 0) + 1) * (20 if x.get("country_code") == "BR" else 1))
    return x["name"], str(x["latitude"]), str(x["longitude"])


def _ceu(c):
    return next((n for ate, n in CEU if int(c) <= ate), "tempo instável")


def _dia(d, i, como):
    x, n, c, prob = round(d["temperature_2m_max"][i]), round(d["temperature_2m_min"][i]), d["weather_code"][i], d["precipitation_probability_max"][i]
    chuva = "" if prob is None else f"{prob} por cento de chance de chuva"
    return f"{como}: {_ceu(c)}, de {n} a {x} graus" + (f", com {chuva}" if chuva else "")


def _numero(q, hoje):
    """Quantos dias daqui: "amanha" 1, "sabado" o proximo sabado (hoje, se for sabado)."""
    if q in ("depois de amanha", "amanha", "hoje"):
        return ("hoje", "amanha", "depois de amanha").index(q)
    return (SEMANA.index(q.split()[0]) - hoje.weekday()) % 7


def _previsao(c):
    return _pega(f"https://api.open-meteo.com/v1/forecast?latitude={c[1]}&longitude={c[2]}&current=temperature_2m,weather_code,precipitation"
                 "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&forecast_days=8&timezone=auto", VALE)


def _desenho(c):
    c = int(c)
    return "sol" if c <= 2 else "nuvem" if c <= 48 else "raio" if c >= 95 else "neve" if 71 <= c <= 77 or c in (85, 86) else "chuva"


def cartao(frase):
    """Os mesmos numeros da resposta, para a tela mostrar enquanto ele fala. {} se nao ha o que mostrar. Quem pergunta de um dia so ve so aquele dia."""
    x = le(frase)
    try:
        c = x and plano(x[0]) not in ESTADOS and (onde(x[0]) if x[0] else da_casa())
        if not c:
            return {}
        r = _previsao(c); d, a = r["daily"], r["current"]
        hoje = date.fromisoformat(a["time"][:10]); i0 = d["time"].index(hoje.isoformat())
        dias = [{"nome": "Hoje" if i == i0 else ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")[(hoje.weekday() + i - i0) % 7], "desenho": _desenho(d["weather_code"][i]), "ceu": _ceu(d["weather_code"][i]).capitalize(),
                 "min": round(d["temperature_2m_min"][i]), "max": round(d["temperature_2m_max"][i]), "chuva": d["precipitation_probability_max"][i]} for i in range(i0, len(d["time"]))]
        so = x[1] and x[1] not in ("agora", "neste momento", "semana", "proximos dias", "fim de semana", "final de semana")
        k = _numero(x[1], hoje) if so else 0
        return {"tipo": "dia" if so else "semana", "cidade": c[0], "dias": dias, "dia": k, "agora": {"graus": round(a["temperature_2m"]), "ceu": _ceu(a["weather_code"]).capitalize(), "desenho": _desenho(a["weather_code"])}} if k < len(dias) else {}
    except (OSError, KeyError, IndexError, ValueError, TypeError) as e:
        print("cartao", type(e).__name__, flush=True)
        return {}


def responde(frase):
    """A resposta pronta; "" se nao e assunto daqui (a busca comum cuida). Levanta OSError se o servico nao respondeu."""
    x = le(frase)
    if x is None:
        return ""
    cidade, q = x
    if plano(cidade) in ESTADOS:
        return "Me diga o nome da cidade, que eu vejo a previsão."
    try:
        c = onde(cidade) if cidade else da_casa()
        if not c:
            return f"Não achei a cidade {cidade} na previsão do tempo." if cidade and not re.search(r"\btemperatura\b", plano(frase)) else ""
        r = _previsao(c)
        d, a = r["daily"], r["current"]
        hoje = date.fromisoformat(a["time"][:10]); i0 = d["time"].index(hoje.isoformat())      # o dia de la, que pode nao ser o daqui
        em = "Em " + c[0]
        if q in ("fim de semana", "final de semana"):
            s = _numero("sabado", hoje)
            dias = [(0, "hoje")] if hoje.weekday() == 6 else [(s, "sábado"), (s + 1, "domingo")]
            return em + ", " + ". ".join(_dia(d, i0 + i, n) for i, n in dias if i0 + i < len(d["time"])).replace(". domingo", ". Domingo") + "."
        if q in ("semana", "proximos dias"):
            n = range(i0, min(i0 + 7, len(d["time"])))
            chove = [DITO[(hoje + timedelta(i - i0)).weekday()].split()[1] for i in n if (d["precipitation_probability_max"][i] or 0) >= 50]
            return f"{em}, nos próximos sete dias: de {round(min(d['temperature_2m_min'][i] for i in n))} a {round(max(d['temperature_2m_max'][i] for i in n))} graus. " + ("Chance de chuva todos os dias." if len(chove) == len(n) else "Chuva mais provável: " + ", ".join(chove) + "." if chove else "Pouca chance de chuva.")
        agora = f"{em}, agora: {_ceu(a['weather_code'])}, {round(a['temperature_2m'])} graus"
        if q in ("agora", "neste momento"):
            return agora + "."
        if not q or q == "hoje":
            return agora + ". " + _dia(d, i0, "Hoje") + "."
        k = _numero(q, hoje)
        como = {"amanha": "amanhã", "depois de amanha": "depois de amanhã"}.get(q) or (DITO[SEMANA.index(q.split()[0])] if k else "hoje")
        return f"{em}, {_dia(d, i0 + k, como)}."
    except (KeyError, IndexError, ValueError, TypeError) as e:
        raise OSError("clima: " + type(e).__name__) from e


def continua(frase, antes):
    """"e amanha?", "e em Londrina?" logo depois de uma pergunta sobre o tempo -> a pergunta inteira, ou ""."""
    x = le(antes) if antes else None
    p = plano(arruma(frase))
    if x is None or not re.match(r"e\b", p):
        return ""
    q = QUANDO.search(p)
    resto = " ".join((p[:q.start()] + p[q.end():] if q else p).split())
    m = re.fullmatch(r"e(?: (?:em|no|na) (?P<c>\w[\w ]{1,40}))?", resto)
    if not m or not (q or m["c"]):
        return ""
    c = arruma(frase)[-len(m["c"]):] if m["c"] and not q else m["c"] or x[0]
    return f"previsão do tempo {q[1] if q else x[1]}" + (f" em {c}" if c else "")
