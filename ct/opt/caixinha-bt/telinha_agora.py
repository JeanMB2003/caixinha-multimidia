"""O que a telinha mostra embaixo do relogio: tempo la fora, proximo despertador e a ultima deteccao das cameras."""
import json
import time
import urllib.request
from datetime import datetime, timedelta

CIDADE = "/var/lib/multimidia/clima.json"
ALARMES, ALERTAS = "/var/lib/multimidia/alarmes.json", "/run/som/w-alertas.json"
CEU = {"sunny": ("sol", "Sol"), "clear-night": ("lua", "Céu limpo"), "partlycloudy": ("parcial", "Parcialmente nublado"),
       "cloudy": ("nuvem", "Nublado"), "fog": ("nuvem", "Neblina"), "windy": ("nuvem", "Vento"), "windy-variant": ("nuvem", "Vento"),
       "rainy": ("chuva", "Chuva"), "pouring": ("chuva", "Chuva forte"), "hail": ("chuva", "Granizo"), "snowy": ("chuva", "Neve"),
       "snowy-rainy": ("chuva", "Chuva com neve"), "lightning": ("raio", "Trovoadas"), "lightning-rainy": ("raio", "Chuva com raios"),
       "exceptional": ("nuvem", "Atenção ao tempo")}
DIAS = ("seg", "ter", "qua", "qui", "sex", "sáb", "dom")


def _json(arq):
    try:
        with open(arq) as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _n(v):
    try:
        return round(float(v))
    except (TypeError, ValueError):
        return None


def _ceu(codigo, dia=True):
    """Codigo do tempo (WMO, o do Open-Meteo) -> (icone, nome)."""
    c = -1 if codigo is None else int(codigo)
    for ate, quem in ((-1, "exceptional"), (1, "sunny" if dia else "clear-night"), (2, "partlycloudy"), (3, "cloudy"), (48, "fog"), (63, "rainy"),
                      (65, "pouring"), (67, "snowy-rainy"), (77, "snowy"), (81, "rainy"), (82, "pouring"), (86, "snowy"), (94, "exceptional"), (99, "lightning-rainy")):
        if c <= ate:
            return CEU[quem] if quem != "exceptional" else ("nuvem", "Nublado")
    return "nuvem", "Nublado"


def _busca(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=8) as r:
        return json.load(r)


def clima(busca=_busca):
    """Tempo da cidade escolhida em CIDADE: {"nome", "lat", "lon"}. Sem cidade nao pergunta nada a ninguem.
    So a regiao sai daqui (uma casa decimal, uns 10 km), nunca o endereco."""
    c = _json(CIDADE)
    try:
        onde = f"latitude={float(c['lat']):.1f}&longitude={float(c['lon']):.1f}"
    except (TypeError, KeyError, ValueError):
        return {}
    r = busca(f"https://api.open-meteo.com/v1/forecast?{onde}&current=temperature_2m,relative_humidity_2m,weather_code,is_day"
              "&daily=weather_code,temperature_2m_max,temperature_2m_min&forecast_days=4&timezone=auto")
    a, d = r["current"], r["daily"]
    ic, nome = _ceu(a.get("weather_code"), a.get("is_day", 1))
    out, hoje = {"t": _n(a.get("temperature_2m")), "u": _n(a.get("relative_humidity_2m")), "i": ic, "ceu": nome, "dias": []}, datetime.now().date()
    for dia, w, x, n in zip(d["time"], d["weather_code"], d["temperature_2m_max"], d["temperature_2m_min"]):
        dia, x, n = datetime.fromisoformat(dia).date(), _n(x), _n(n)
        if dia == hoje:
            out.update(x=x, n=n)
        elif dia > hoje and len(out["dias"]) < 3 and x is not None:
            out["dias"].append({"d": DIAS[dia.weekday()], "i": _ceu(w)[0], "x": x, "n": n})
    return {k: v for k, v in out.items() if v is not None}


def alarme(agora=None):
    agora, prox = agora or datetime.now(), []
    for a in _json(ALARMES):
        for d in range(8) if a.get("on") else ():
            t = (agora + timedelta(days=d)).replace(hour=a["h"], minute=a["m"], second=0, microsecond=0)
            if t > agora and (not a.get("dias") or t.weekday() in a["dias"]):
                prox.append(t)
                break
    if not prox:
        return {}
    t = min(prox)
    n = (t.date() - agora.date()).days
    return {"al": t.strftime("%H:%M"), "ald": "Hoje" if n == 0 else "Amanhã" if n == 1 else DIAS[t.weekday()].capitalize()}


def camera(aviso):
    """O aviso mais novo que passou pelos filtros (texto, hora); sem nenhum desde que ligou, o ultimo da lista da caixinha."""
    if aviso and datetime.fromtimestamp(aviso[1]).date() == datetime.now().date():
        return {"cam": aviso[0], "ch": time.strftime("%H:%M", time.localtime(aviso[1]))}
    u = next((x for x in _json(ALERTAS) if x.get("hoje")), None)
    return {"cam": f"{u['nome']} · {u['local']}"[:60], "ch": u["hora"]} if u else {}


def laco(t):
    """t = a Telinha. Clima a cada 15 min (a cada 2 se falhou); trocou a cidade, na hora. Despertador e camera a cada 5 s."""
    c, em, cid, espera = {}, 0, None, 0
    while True:
        v = _json(CIDADE)
        if v != cid or time.time() - em > espera:
            if v != cid:
                c = {}
            em, cid = time.time(), v
            try:
                c, espera = clima(), 900
            except Exception as e:
                espera = 120
                if em - c.get("em", em) > 3 * 3600:     # velho demais: melhor nada do que o tempo errado
                    c = {}
                print("[telinha] clima:", type(e).__name__, flush=True)
            else:
                c = {**c, "em": em} if c else {}
        t.pub("agora", {**{k: x for k, x in c.items() if k != "em"}, **alarme(), **camera(t.aviso_txt)})
        time.sleep(5)
