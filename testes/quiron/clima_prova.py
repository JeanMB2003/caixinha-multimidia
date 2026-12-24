"""Previsao do tempo e frases nao entendidas. python testes/quiron/clima_prova.py        tudo de mentira
                                         python testes/quiron/clima_prova.py real   uma cidade no Open-Meteo de verdade"""
import json
import os
import sys
import tempfile
import time
import urllib.parse
from datetime import date, timedelta

REAL = "real" in sys.argv[1:]; sys.argv[1:] = []
D = os.environ["STATE_DIRECTORY"] = tempfile.mkdtemp(prefix="quiron-clima-")
os.environ.update(QUIRON_CIDADE=D + "/cidade.json", QUIRON_BUSCA="127.0.0.1:9")
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "../../ct/opt/quiron")]
sys.dont_write_bytecode = True
import web  # noqa: E402
import clima  # noqa: E402
import modelo  # noqa: E402
import tropecos  # noqa: E402

certo = web.certo
if REAL:
    for q in ("vai chover amanhã em Curitiba?", "como está o tempo em Curitiba?", "previsão para o fim de semana em Curitiba"):
        t = time.time(); print(q, "->", clima.responde(q), f"{time.time() - t:.1f} s", flush=True)
    os._exit(0)
HOJE = date(2026, 12, 23)      # quarta
CIDADES = {"curitiba": [("Curitiba", "BR", "Paraná", 1948626), ("Curitiba", "MX", "Puebla", 75)], "londrina": [("Londrina", "BR", "Paraná", 500000)], "palmeira": [("Palmeira", "PT", "Braga", 5700), ("Palmeira", "BR", "Paraná", 34109), ("Palmeira", "BR", "Santa Catarina", 2561)],
           "paris": [("Paris", "FR", "Ilha de França", 2138551), ("Paris", "BR", "Goiás", None)], "rio de janeiro": [("Rio de Janeiro", "BR", "Rio de Janeiro", 6747815)], "são josé dos pinhais": [("São José dos Pinhais", "BR", "Paraná", 300000)], "londres": [("Londres", "GB", "Inglaterra", 8961989)]}
pedidos, cai = [], [False]


def _busca(url):
    pedidos.append(url)
    if cai[0]:
        raise TimeoutError
    if "geocoding" in url:
        n = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["name"][0].lower()
        return {"results": [{"name": a, "country_code": b, "country": "Brasil" if b == "BR" else b, "admin1": c, "population": d, "feature_code": "PPL", "latitude": -25.4 if d != 2561 else -27.5, "longitude": -49.3} for a, b, c, d in CIDADES.get(n, [])]}
    return {"current": {"time": HOJE.isoformat() + "T20:15", "temperature_2m": 23.4, "weather_code": 3, "precipitation": 0}, "daily": {"time": [(HOJE + timedelta(i)).isoformat() for i in range(8)], "weather_code": [95, 53, 0, 61, 2, 0, 0, 3],
            "temperature_2m_max": [31.8, 32.3, 30, 25, 26, 27, 28, 29], "temperature_2m_min": [21.1, 21.5, 20, 17, 16, 15, 14, 13], "precipitation_probability_max": [90, 60, 5, 80, 10, 0, 0, 20]}}


clima._busca = _busca
AMANHA = "Em Curitiba, amanhã: garoa, de 22 a 32 graus, com 60 por cento de chance de chuva."
for q, quer in (("vai chover amanhã em Curitiba?", AMANHA), ("Vai chover em Curitiba amanhã?", AMANHA), ("qual a previsão do tempo para amanhã em Curitiba", AMANHA), ("previsão do tempo de Curitiba para amanhã", AMANHA), ("em Curitiba vai chover amanhã?", AMANHA), ("como vai estar o tempo amanhã em Curitiba?", AMANHA),
                ("como está o tempo em Curitiba?", "Em Curitiba, agora: céu nublado, 23 graus. Hoje: chuva com trovoadas, de 21 a 32 graus, com 90 por cento de chance de chuva."), ("qual a temperatura agora em Curitiba", "Em Curitiba, agora: céu nublado, 23 graus."), ("vai chover hoje no Rio?", "Em Rio de Janeiro, agora"), ("vai fazer frio sábado em Curitiba?", "Em Curitiba, no sábado: chuva, de 17 a 25"),
                ("vai chover depois de amanhã em São José dos Pinhais?", "Em São José dos Pinhais, depois de amanhã: céu limpo, de 20 a 30 graus, com 5 por cento"), ("vai chover na quinta em Londrina?", "Em Londrina, na quinta: garoa"), ("previsão para o fim de semana em Curitiba", "sábado: chuva, de 17 a 25 graus, com 80 por cento de chance de chuva. Domingo: sol entre nuvens"),
                ("vai chover essa semana em Curitiba?", "de 14 a 32 graus. Chuva mais provável: quarta, quinta, sábado."), ("como está o clima em Paris?", "Em Paris, agora"), ("vai chover no Paraná amanhã?", "nome da cidade"), ("vai chover amanhã em Xiririca?", "Não achei a cidade Xiririca")):
    r = clima.responde(q); certo(q, quer in r, r)
certo("Palmeira: a do Brasil com mais gente", clima.onde("Palmeira")[1] == "-25.4"); certo("Palmeira, Santa Catarina", clima.onde("Palmeira, Santa Catarina")[1] == "-27.5", clima.onde("Palmeira, Santa Catarina"))
for q in ("por que chove?", "o que é o clima tropical?", "qual a temperatura do sol?", "vai chover dinheiro?", "que tempo bom", "quanto tempo falta para o natal?", "previsão do dólar para amanhã", "qual a temperatura média da lua", "choveu ontem em Curitiba?", "toca Chuva de Arroz", "quem canta Medo da Chuva?", "acende a luz da cozinha", "clima do ano passado em Curitiba"):
    r = clima.responde(q); certo("nao e previsao: " + q, r == "" or "Xiririca" in r, r)
n = len(pedidos); certo("sempre igual, sem pedir de novo", len({clima.responde("vai chover amanhã em Curitiba?") for _ in range(5)}) == 1 and len(pedidos) == n, pedidos[n:])
certo("so a cidade sai", all(set(urllib.parse.parse_qs(urllib.parse.urlsplit(u).query)) <= {"count", "language", "name", "latitude", "longitude", "current", "daily", "forecast_days", "timezone"} for u in pedidos))

# pela conversa inteira
fala = web.fala_ia if hasattr(web, "fala_ia") else {}
modelo._pede = lambda m, c, corpo=None, prazo=20: {"models": [{"name": "falso"}]} if c == "/api/ps" else {"message": {"content": resposta["t"], "tool_calls": []}}
resposta = {"t": "Certo."}


def diz(c, q, origem="alexa", ensaio=False, **k):
    p = {"texto": q, "ensaio": ensaio, "voz": "nao", "origem": origem, **k}; c.atende(p); return p


for o in ("alexa", "microfone"):
    c = web.nova(); x = diz(c, "vai chover amanhã em Curitiba?", o); certo("conversa " + o, x["resposta"] == AMANHA and not x["feito"], x)
    x = diz(c, "e em Londrina?", o); certo("e em Londrina", "Em Londrina, amanhã" in x["resposta"], x); x = diz(c, "e no sábado?", o); certo("e no sabado", "no sábado" in x["resposta"], x)
    x = diz(c, "e o Palmeiras?", o); certo("outro assunto", "graus" not in x["resposta"], x)
c = web.nova(); x = diz(c, "vai chover amanhã?"); certo("sem cidade: pergunta", x["pergunta"] and "cidade" in x["resposta"], x); x = diz(c, "Curitiba"); certo("responde a cidade", x["resposta"] == AMANHA, x)
json.dump({"nome": "Londrina", "lat": -23.31234, "lon": -51.16789}, open(D + "/cidade.json", "w")); x = diz(web.nova(), "vai chover amanhã?"); certo("cidade da caixinha: nao pergunta, e so vai a regiao", "Em Londrina, amanhã" in x["resposta"] and "latitude=-23.3&" in pedidos[-1], (x, pedidos[-1])); os.remove(D + "/cidade.json")
cai[0] = True; clima._lembra.clear(); x = diz(web.nova(), "vai chover amanhã em Curitiba?"); certo("fora do ar: diz, nao inventa", x["resposta"] == "Não consegui ver a previsão do tempo agora.", x); cai[0] = False

# frases nao entendidas
ARQ = D + "/tropecos.json"
c = web.nova(); c.tropecos = tropecos.Tropecos(ARQ)
resposta["t"] = ""; diz(c, "blim blom da silva", "microfone"); resposta["t"] = "Não tenho ferramenta para isso."; diz(c, "lava a louça do jantar", "microfone"); resposta["t"] = "Não tenho uma lâmpada chamada piscina na lista."; diz(c, "acende a piscina"); resposta["t"] = "Não sei quem é."; diz(c, "quem abriu a primeira padaria?"); resposta["t"] = "Oi, tudo bem!"
diz(c, "oi, tudo bem?"); diz(c, "acende a cozinha", "microfone"); diz(c, "abre o portão", "microfone"); diz(c, "vai chover amanhã em Curitiba?"); resposta["t"] = ""; diz(c, "zum zum zum", ensaio=True); diz(c, "blá blá", conversa="trava"); diz(c, "minha senha é girassol tá"); diz(c, "blim 12345678")
fs = [x["frase"] for x in c.tropecos.lista]; certo("so guarda o que deu errado", fs == ["blim blom da silva", "lava a louça do jantar", "acende a piscina"], c.tropecos.lista)
certo("origem e motivo", [(x["origem"], x["motivo"]) for x in c.tropecos.lista] == [("Voz", "Não entendi"), ("Voz", "Ainda não sei fazer"), ("Alexa", "Não consegui fazer")], c.tropecos.lista)
certo("segredo nao vai para o disco", "girassol" not in open(ARQ, encoding="utf8").read() and "12345678" not in open(ARQ, encoding="utf8").read())
certo("so o dono le", os.name == "nt" or os.stat(ARQ).st_mode & 0o777 == 0o600); certo("volta depois de reiniciar", len(tropecos.Tropecos(ARQ).lista) == 3)
x = json.load(open(ARQ, encoding="utf8")); x[0]["hora"] -= 7 * 86400 + 5; json.dump(x, open(ARQ, "w", encoding="utf8")); t = tropecos.Tropecos(ARQ); certo("some depois de 7 dias, do disco tambem", len(t.lista) == 2 and "blim" not in open(ARQ, encoding="utf8").read(), t.lista)
for i in range(130):
    t.anota("Voz", f"frase {i}", "Não entendi", "x")
certo("no maximo 100", len(t.lista) == 100 and t.lista[-1]["frase"] == "frase 129"); t.apaga(); certo("apagar tudo", not t.lista and json.load(open(ARQ)) == [])
open(ARQ, "w").write("[{"); certo("arquivo estragado", tropecos.Tropecos(ARQ).lista == [])
import servico  # noqa: E402
s = servico.Servico(tela=lambda *a: "ok", musica=object(), som=None, aparelhos=web.SomFalso().aparelhos()); s.conversa.tropecos.anota("App", "teste", "Não entendi", "Não entendi"); certo("aparece no estado", s.estado()["tropecos"][0]["frase"] == "teste"); s.recebe({"faz": "apaga_tropecos"}); certo("botao do app apaga", s.estado()["tropecos"] == [])
print(web.certas, "certas,", web.erros, "erradas"); sys.stdout.flush(); os._exit(bool(web.erros))
