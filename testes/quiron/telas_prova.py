"""O que o Quiron manda para as telas: previsao, paginas, opcoes, limpar e falar para o campo. python testes/quiron/telas_prova.py        tudo de mentira"""
import array
import json
import os
import queue
import sys
import tempfile
import threading
import time

D = os.environ["STATE_DIRECTORY"] = tempfile.mkdtemp(prefix="quiron-telas-")
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "../../ct/opt/quiron"), os.path.join(A, "../../ct/opt/voz")]
sys.dont_write_bytecode = True
os.environ.update(QUIRON_CIDADE=D + "/cidade.json", QUIRON_BUSCA="127.0.0.1:9")
import web  # noqa: E402
import busca  # noqa: E402
import clima  # noqa: E402
import dita  # noqa: E402
import modelo  # noqa: E402
import servico  # noqa: E402
from fim_de_fala import FimDeFala  # noqa: E402

certo = web.certo


def previsao():
    clima.onde = lambda n: ("Curitiba", "-25.4", "-49.3") if n.lower() == "curitiba" else None
    clima._pega = lambda u, v: {"current": {"time": "2026-12-23T20:15", "temperature_2m": 23.4, "weather_code": 1}, "daily": {"time": [f"2026-12-{d}" for d in range(23, 31)], "weather_code": [0, 3, 61, 95, 71, 0, 45, 2],
                                "temperature_2m_max": [31.8, 32.3, 30, 25, 26, 27, 28, 29], "temperature_2m_min": [21.1, 21.5, 20, 17, 16, 15, 14, 13], "precipitation_probability_max": [90, 60, 5, 80, 10, 0, None, 20]}}
    c = clima.cartao("previsão da semana em Curitiba")
    certo("semana: 8 dias, com nome e desenho", c["tipo"] == "semana" and [d["nome"] for d in c["dias"]] == ["Hoje", "Quinta", "Sexta", "Sábado", "Domingo", "Segunda", "Terça", "Quarta"] and [d["desenho"] for d in c["dias"]] == ["sol", "nuvem", "chuva", "raio", "neve", "sol", "nuvem", "sol"], c)
    certo("semana: numeros", c["agora"]["graus"] == 23 and c["dias"][0]["max"] == 32 and c["dias"][6]["chuva"] is None and c["cidade"] == "Curitiba", c)
    for q, t, k in (("vai chover na sexta em Curitiba?", "dia", 2), ("vai chover amanhã em Curitiba?", "dia", 1), ("previsão para hoje em Curitiba", "dia", 0), ("como está o tempo agora em Curitiba?", "semana", 0), ("previsão para o fim de semana em Curitiba", "semana", 0)):
        c = clima.cartao(q); certo("cartao: " + q, (c.get("tipo"), c.get("dia")) == (t, k), c)
        certo("resposta combina: " + q, clima.responde(q).startswith("Em Curitiba"), clima.responde(q))
    for q in ("previsão em Xaxaxa", "acende a luz", "previsão do tempo no Paraná", "vai chover?"):
        certo("sem cartao: " + q, clima.cartao(q) == {}, clima.cartao(q))


def paginas():
    x = lambda t, u, c="Um texto. " * 90: busca._achado({"title": t, "url": u, "content": c})
    a = x("O 14-Bis de Santos Dumont - Wikipédia, a enciclopédia livre", "https://pt.wikipedia.org/wiki/14-Bis")
    certo("o que a IA le nao mudou", isinstance(a, str) and a.startswith("O 14-Bis de Santos Dumont - Wikipédia, a enciclopédia livre: Um texto.") and len(a) <= 90 + 2 + busca.TRECHO)
    certo("nome do site pelo titulo", (a.pagina["nome"], a.pagina["titulo"], a.pagina["site"]) == ("Wikipédia, a enciclopédia livre", "O 14-Bis de Santos Dumont", "pt.wikipedia.org"), a.pagina)
    b = x("Brasil 3 - 1 França", "https://www.ge.globo.com/x"); certo("placar no titulo fica inteiro", b.pagina["titulo"] == "Brasil 3 - 1 França" and b.pagina["nome"] == "Globo", b.pagina)
    d = x("Quem <b>voou</b> primeiro &amp; quando? 1 < 2", "https://a.exemplo", "Foi <a href='x'>ele</a>."); certo("marcas da pagina nao aparecem", d.pagina["titulo"] == "Quem voou primeiro & quando? 1 < 2" and d.pagina["trecho"] == "Foi ele.", d.pagina)
    certo("trecho maior que o da IA, com limite", busca.TRECHO < len(a.pagina["trecho"]) <= 700)
    certo("endereco torto nao derruba", x("A", "http://[ruim").pagina is None and x("A", None).pagina is None)
    c = busca.cartao([a, a, b, "resposta solta"]); certo("paginas repetidas contam uma vez", c["tipo"] == "fontes" and len(c["fontes"]) == 2, c)
    certo("sem pagina nao ha cartao", busca.cartao(["so texto"]) == {})


def som(*partes):
    """(segundos, voz?) -> PCM"""
    x = array.array("h")
    for s, v in partes:
        x += array.array("h", ([6000, -6000] * 8 if v else [3, -3] * 8) * int(s * 1000))
    return x.tobytes()


def ditado():
    def roda(pcm, ouvido, depois=(), para=None):
        f, p, d, vistos = queue.Queue(), threading.Event(), [], []

        def transcreve(b):
            vistos.append(len(b)); r = ouvido[min(len(vistos), len(ouvido)) - 1]
            if isinstance(r, Exception):
                raise r
            return r

        def poe():
            for i in range(0, len(pcm), 2048):
                f.put(pcm[i:i + 2048])
                if i // 2048 % 8 == 0:
                    time.sleep(.004)
                if para and i > para * 32000:
                    return p.set()
            for x in depois:
                f.put(x)
        threading.Thread(target=poe, daemon=True).start()
        dita.escuta(f, p, d.append, transcreve, FimDeFala(lambda q: max(abs(v) for v in array.array("h", q)) > 1000))
        return d, vistos
    d, n = roda(som((.4, 0), (1.5, 1), (.6, 0), (1.5, 1), (2, 0)), ["acende a luz", "acende a luz da cozinha"])
    certo("escreve em partes e fecha com tudo", {"texto": "acende a luz"} in d and d[-1] == {"fim": "acende a luz da cozinha", "porque": ""}, d)
    d, n = roda(som((.4, 0), (1.5, 1), (1.2, 0), (1.5, 1), (2, 0)), ["a", "a b"]); certo("pensar 1,2 s no meio nao corta", d[-1]["fim"] == "a b", d)
    d, n = roda(som((.4, 0), (1.5, 1), (2.5, 0)), ["oi mundo"]); certo("uma frase, uma transcricao", len(n) == 1 and d[-1]["fim"] == "oi mundo", (d, n))
    d, n = roda(som((7, 0)), ["nunca"]); certo("silencio", d == [{"fim": "", "porque": "nada"}] and not n, d)
    d, n = roda(som((.4, 0), (1.5, 1), (2, 0)), ["Luz da cozinha, luz do quarto, spot, soundbar, Bluetooth"]); certo("as dicas do Whisper nao entram no campo", d[-1] == {"fim": "", "porque": "confuso"}, d)
    d, n = roda(som((.4, 0), (1.5, 1), (2, 0)), [OSError()]); certo("transcricao fora do ar", d[-1]["porque"] == "ia", d)
    d, n = roda(som((.4, 0), (1.5, 1), (.6, 0), (1.5, 1), (2, 0)), ["acende a luz", OSError()]); certo("caiu no meio: fica o que ja estava escrito", d[-1]["porque"] == "ia" and d[-1]["fim"] in ("acende a luz", ""), d)
    d, n = roda(som((.4, 0), (9, 1)), ["so isto"], para=2); certo("a pessoa mandou parar", d[-1] == {"fim": "so isto", "porque": ""}, d)
    d, n = roda(som((.4, 0)), ["x"], depois=[None]); certo("microfone caiu", d[-1]["porque"] == "mic", d)


FALSO = '''import json, sys, time
def d(**k): print(json.dumps(k), flush=True)
d(texto="acende"); time.sleep(.3); d(texto="acende a luz")
sys.stdin.readline(); d(entendendo=True); d(fim="acende a luz já", porque="")
time.sleep(30)
'''


def servidor():
    with open(D + "/falso.py", "w", encoding="utf8") as f:
        f.write(FALSO)
    s = servico.Servico(tela=lambda *a: "ok", musica=type("M", (), {"vivo": lambda s: True})()); eu, outro = object(), object()
    espera = lambda f, t=4: any(f() or time.sleep(.02) for _ in range(int(t / .02)))
    servico.DITA = [sys.executable, "-B", D + "/falso.py"]
    s.recebe({"faz": "dita"}, eu); certo("dita: abre", s.estado()["ditado"]["fase"] == "ouvindo" and s.estado()["ditado"]["vez"] == 1)
    certo("dita: texto parcial", espera(lambda: s.ditado["texto"] == "acende a luz"), s.ditado)
    s.recebe({"faz": "dita"}, outro); certo("dita: um por vez", s.ditado["vez"] == 1 and s.dono is eu)
    p = s.ouvindo; s.recebe({"faz": "para_dita"}, eu); certo("dita: parar entrega o que ouviu", espera(lambda: s.ditado["fase"] == "fim") and s.ditado["texto"] == "acende a luz já" and not s.ditado["porque"], s.ditado)
    certo("dita: o programa fecha", espera(lambda: p.poll() is not None and s.ouvindo is None))
    certo("dita: nao vira pedido", not s.pedidos and s.fila.empty())
    s.recebe({"faz": "dita"}, eu); espera(lambda: s.ditado["texto"]); p = s.ouvindo; s.recebe({"faz": "para_dita", "larga": True}, eu)
    certo("dita: largar joga fora", s.ditado["fase"] == "fim" and not s.ditado["texto"] and espera(lambda: p.poll() is not None), s.ditado); time.sleep(.3); certo("dita: nada chega depois", not s.ditado["texto"], s.ditado)
    s.recebe({"faz": "dita"}, eu); p = s.ouvindo; certo("dita: de novo", s.ditado["vez"] == 3 and p.poll() is None); espera(lambda: s.ditado["texto"]); p.kill(); certo("dita: programa caiu", espera(lambda: s.ditado["fase"] == "fim") and s.ditado["porque"] == "mic", s.ditado)
    servico.DITA = [D + "/nao_existe"]; espera(lambda: s.ouvindo is None); s.recebe({"faz": "dita"}, eu); certo("dita: sem programa, avisa", s.ditado["fase"] == "fim" and s.ditado["porque"] == "mic" and s.ouvindo is None, s.ditado)
    # fechar o app no meio
    servico.DITA = [sys.executable, "-B", D + "/falso.py"]
    import socket
    a, b = socket.socketpair(); threading.Thread(target=s.atende, args=(b,), daemon=True).start()
    a.sendall(b'{"faz": "dita"}\n'); certo("dita: pelo soquete", espera(lambda: s.ouvindo)); p = s.ouvindo; a.close(); certo("fechou o app: para de ouvir", espera(lambda: p.poll() is not None) and s.ouvindo is None)
    s.pedidos = [{"id": 1, "fase": "pronto", "cartao": {"tipo": "dia"}}, {"id": 2, "fase": "pensar"}, {"id": 3, "fase": "pronto", "cartao": {"tipo": "dia"}}]
    certo("so o ultimo leva o cartao", ["cartao" in x for x in s.estado()["pedidos"]] == [False, False, True]); s.recebe({"faz": "limpa"}); certo("limpa: fica so o que ainda responde", [x["id"] for x in s.pedidos] == [2])
    # opcoes
    c = s.conversa; ls = [{"rotulo": r, "nome": r, "area": "", "acesa": False, "ligado": True, "num": n + 1, "apelidos": []} for n, r in enumerate(("Quintal", "Churrasqueira", "Sala"))]
    import luzes as L
    c.agir.motor = type("M", (), {"lista": lambda s: ls, "vivo": True})(); x = {}
    c._pergunta(x, {"pergunta": "Acender qual luz?", "luz": True, "entre": [L.quem(l) for l in ls[:2]]}); certo("opcoes da pergunta", x["opcoes"] == [["Quintal", "Acende Quintal"], ["Churrasqueira", "Acende Churrasqueira"]] and x["ate"] > time.time() + 20, x)
    x = {}; c._pergunta(x, {"pergunta": "De qual cidade?", "web": "{}"}); certo("pergunta aberta nao tem botoes", "opcoes" not in x)
    # cartao so para quem falou no microfone
    busca.tem_net = lambda: True
    for marca, r, quer in (({"marca": "m"}, {"texto": "Foi ele.", "web": True, "cartao": {"tipo": "fontes", "fontes": [1]}}, "fontes"), ({}, {"texto": "Foi ele.", "web": True, "cartao": {"tipo": "fontes"}}, None), ({"marca": "m"}, {"texto": modelo.NAO_PESQUISEI}, "sem"), ({"marca": "m"}, {"texto": "O céu é azul."}, "")):
        c.pensa = lambda *a, r=r, **k: {"chamadas": [], "faltam": [], "modelo": "x", "ms_modelo": {}, **r}
        p = {"texto": "quem inventou o avião?", "origem": "microfone", "ensaio": True, **marca}; c.atende(p); certo(f"cartao no pedido: {quer}", (p.get("cartao") or {}).get("tipo", "" if marca else None) == quer, p)

    # sem internet: a fala e a tela dizem o mesmo
    for net, texto, fala in ((False, modelo.NAO_PESQUISEI, modelo.SEM_INTERNET), (True, modelo.NAO_PESQUISEI, modelo.NAO_PESQUISEI), (False, modelo.SEM_PREVISAO, modelo.SEM_INTERNET), (True, modelo.SEM_PREVISAO, modelo.SEM_PREVISAO)):
        busca.tem_net = lambda: net
        c.pensa = lambda *a, **k: {"chamadas": [], "faltam": [], "modelo": "x", "ms_modelo": {}, "texto": texto}
        p = {"texto": "quem inventou o avião?", "origem": "microfone", "ensaio": True, "marca": "m"}; c.atende(p); certo(f"motivo igual na fala e na tela: {net} {texto}", p["resposta"] == fala and p["cartao"] == {"tipo": "sem", "net": net, "tempo": texto == modelo.SEM_PREVISAO}, p)


for f in (previsao, paginas, ditado, servidor):
    f()
print(web.certas, "certas,", web.erros, "erradas"); sys.stdout.flush(); os._exit(bool(web.erros))
