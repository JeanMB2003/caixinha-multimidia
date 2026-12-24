"""Telinha sem o Home Assistant: clima, voz e ajustes, com tudo de mentira. python testes/telinha/prova.py [--internet]"""
import json, os, sys, tempfile, time, types
from datetime import datetime, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../ct/opt/caixinha-bt"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../ct/opt/multimidia"))
import telinha as tl, telinha_agora as ta
ok = ruim = 0
def ve(nome, c):
    global ok, ruim
    ok, ruim = ok + bool(c), ruim + (not c)
    if not c: print("  FALHOU", nome)
d = tempfile.mkdtemp(); arq = lambda n: os.path.join(d, n)
def poe(n, v):
    with open(arq(n), "w", encoding="utf8") as f: json.dump(v, f)
ta.CIDADE = arq("clima.json"); pedidos = []
hoje = datetime.now().date()
def falso(cod=3, dia=1):
    def b(url):
        pedidos.append(url)
        return {"current": {"temperature_2m": 21.6, "relative_humidity_2m": 70, "weather_code": cod, "is_day": dia},
                "daily": {"time": [str(hoje + timedelta(days=i)) for i in range(4)], "weather_code": [3, 61, 95, 0],
                          "temperature_2m_max": [25.2, 24, 23, 28], "temperature_2m_min": [15, 14.4, 13, 12]}}
    return b
ve("sem cidade nao pergunta", ta.clima(falso()) == {} and not pedidos)
poe("clima.json", {"nome": "X", "lat": "x", "lon": 1}); ve("cidade estragada", ta.clima(falso()) == {} and not pedidos)
poe("clima.json", {"nome": "Segredo", "lat": -15.79412, "lon": -47.88249}); c = ta.clima(falso())
ve("agora", (c["t"], c["u"], c["i"], c["ceu"], c["x"], c["n"]) == (22, 70, "nuvem", "Nublado", 25, 15))
ve("tres dias", [x["i"] for x in c["dias"]] == ["chuva", "raio", "sol"] and c["dias"][0]["d"] == ta.DIAS[(hoje + timedelta(days=1)).weekday()])
ve("so a regiao sai", "latitude=-15.8&longitude=-47.9" in pedidos[0] and "Segredo" not in pedidos[0] and "794" not in pedidos[0])
ve("noite limpa", ta.clima(falso(0, 0))["i"] == "lua")
ve("todo codigo tem icone", all(ta._ceu(k)[0] in ("sol", "lua", "parcial", "nuvem", "chuva", "raio") for k in [None, *range(100)]))
# a ponte
import voz_local as vl
tl.VOZCONF, tl.AJUSTES = arq("voz.json"), arq("aj.json")
class Cli:
    def __init__(s): s.saiu = []
    def is_connected(s): return True
    def publish(s, t, v, retain=False): s.saiu.append((t.split("telinha/")[1], json.loads(v)))
class Voz:      # programa de voz de mentira
    def __init__(s, p1, p2, vol): s.pediu = []; s.estados = {vl.DEMAIS[k]: {"state": x} for k, x in (("palavra1", p1), ("palavra2", p2), ("volume", vol)) if x is not None}
    def servico(s, svc, d): s.pediu.append(d); e = d["entity_id"]; s.estados[e] = {"state": str(d.get("option", d.get("value")))}
class Fim(BaseException): pass
def nova(*v):
    t = tl.Telinha.__new__(tl.Telinha); t.cli, t.base, t.ult, t.faz, t.voz = Cli(), "caixinha/x/telinha", {}, lambda *a: None, Voz(*v)
    t._voz = lambda: t.voz; return t
def rodada(t, n=1):
    k = [0]
    def dorme(s):
        k[0] += 1
        if k[0] >= n: raise Fim
    tl.time = types.SimpleNamespace(sleep=dorme, time=time.time)
    try: t._laco_ajustes()
    except Fim: pass
    tl.time = types.SimpleNamespace(sleep=lambda s: None, time=time.time)
Q, N = "Hey Quíron (OWW)", "no_wake_word"
poe("voz.json", {"palavra": Q}); t = nova(Q, N, "100.0"); rodada(t, 5); a = t.cli.saiu[-1][1]
ve("voz direto do programa", a["voz_ok"] and a["chamar"] and a["mic"] == 100 and a["palavra"] == "Hey Quíron" and len(t.cli.saiu) == 1)
t._aplica({"mic": 140}); rodada(t); ve("microfone pela telinha", t.voz.pediu[-1]["value"] == 100 and len(t.cli.saiu) == 2)
t._aplica({"mic": 40}); rodada(t); ve("e mostra o que ficou", t.cli.saiu[-1][1]["mic"] == 40)
t._aplica({"chamar": False}); rodada(t); ve("desliga o nome e guarda", t.cli.saiu[-1][1]["chamar"] is False and t.cli.saiu[-1][1]["voz_ok"] and json.load(open(arq("voz.json"), encoding="utf8"))["palavra"] == Q)
t._aplica({"chamar": True}); rodada(t); ve("liga de volta a mesma palavra", t.cli.saiu[-1][1]["palavra"] == "Hey Quíron" and t.cli.saiu[-1][1]["chamar"])
t = nova(None, None, None); rodada(t); t._aplica({"chamar": False}); ve("sem programa de voz", t.cli.saiu[-1][1]["voz_ok"] is False and t.cli.saiu[-1][1]["mic"] == -1 and not t.voz.pediu)
# o laco do tempo: falha, cidade nova
poe("clima.json", {"lat": 1, "lon": 2}); saiu, voltas, relogio = [], [0], [1e9]
class T: aviso_txt = None; pub = staticmethod(lambda s, v: saiu.append(v))
resp = [lambda: {"t": 20}, lambda: 1 / 0, lambda: {"t": 25}]; real, treal = ta.clima, ta.time
ta.clima = lambda: resp[min(voltas[0], 2)]()
def dorme(s):
    voltas[0] += 1; relogio[0] += 901 if voltas[0] == 1 else 5
    if voltas[0] == 2: poe("clima.json", {"lat": 3, "lon": 4})
    if voltas[0] == 4: raise Fim
ta.time = types.SimpleNamespace(time=lambda: relogio[0], sleep=dorme, strftime=time.strftime, localtime=time.localtime); ta.ALARMES = ta.ALERTAS = arq("nada")
try: ta.laco(T)
except Fim: pass
ve("falhou: guarda o ultimo; cidade nova: troca na hora", [x.get("t") for x in saiu] == [20, 20, 25, 25] and "em" not in saiu[0])
ta.clima, ta.time = real, treal
if "--internet" in sys.argv:
    poe("clima.json", {"lat": -15.8, "lon": -47.9}); r = ta.clima(); print("  Brasilia:", r); ve("resposta de verdade", r.get("t") is not None and len(r["dias"]) == 3 and "x" in r)
print("ok", ok, "falhas", ruim); sys.exit(bool(ruim))
