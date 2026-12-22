"""O que a telinha mostra embaixo do relogio: tempo la fora, proximo despertador e a ultima deteccao das cameras."""
import json
import time
from datetime import datetime, timedelta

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


def clima(ha):
    """ha(caminho, corpo) conversa com o Home Assistant. So le."""
    w = next((x for x in ha("/api/states") if x["entity_id"].startswith("weather.") and x["state"] in CEU), None)
    if not w:
        return {}
    a, (ic, nome) = w["attributes"], CEU[w["state"]]
    out = {"t": _n(a.get("temperature")), "u": _n(a.get("humidity")), "i": ic, "ceu": nome}
    try:
        r = ha("/api/services/weather/get_forecasts?return_response", {"entity_id": w["entity_id"], "type": "daily"})
        dias, hoje = [], datetime.now().date()
        for f in r["service_response"][w["entity_id"]]["forecast"]:
            d = datetime.fromisoformat(f["datetime"].replace("Z", "+00:00")).astimezone().date()
            x, n = _n(f.get("temperature")), _n(f.get("templow"))
            if d == hoje:
                out.update(x=x, n=n)
            elif d > hoje and len(dias) < 3 and x is not None:
                dias.append({"d": DIAS[d.weekday()], "i": CEU.get(f.get("condition"), ("nuvem",))[0], "x": x, "n": n})
        out["dias"] = dias
    except Exception as e:      # sem previsao: fica so a temperatura
        print("[telinha] previsao:", e, flush=True)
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
    """t = a Telinha. Clima a cada 10 min; despertador e camera a cada 5 s, sem falar com mais ninguem."""
    c, em = {}, 0
    while True:
        if time.time() - em > (600 if c else 60):
            em = time.time()
            try:
                c = clima(t._ha) or c
            except Exception as e:
                print("[telinha] clima:", e, flush=True)
        t.pub("agora", {**c, **alarme(), **camera(t.aviso_txt)})
        time.sleep(5)
