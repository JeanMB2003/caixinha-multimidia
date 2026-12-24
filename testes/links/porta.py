"""Prova da porta local (8095): /links igual ao /pc/links, e nada para quem vem de um navegador. Servico de mentira, numa porta propria.

  python3 -B testes/links/porta.py
"""
import ast
import http.client
import json
import os
import re
import select
import socket
import sys
import tempfile
import threading
import types
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../ct/opt")
VAR = tempfile.mkdtemp(prefix="porta-")
sys.path.insert(0, OPT + "/multimidia")
import links_arq  # noqa: E402


def pega(arq, nome, ns):
    f = open(f"{OPT}/{arq}", encoding="utf8").read()
    exec(ast.get_source_segment(f, next(n for n in ast.parse(f).body if getattr(n, "name", "") == nome)), ns)  # noqa: S102
    return ns[nome]


class Falha(Exception):
    pass


fez = []
pm, casa = types.ModuleType("pc_mais"), types.ModuleType("casa_pc")
pm.Falha = casa.Falha = Falha
pm.links = pega("caixinha-bt/pc_mais.py", "links", {"VAR": VAR, "links_arq": links_arq, "Falha": Falha})
casa.le, casa.faz = lambda *a: fez.append("casa le") or {"itens": {}}, lambda d: fez.append("casa faz") or {"ok": True}
sys.modules.update(pc_mais=pm, casa_pc=casa)
Api = pega("caixinha-bt/caixinha_bt.py", "Api", {
    "BaseHTTPRequestHandler": BaseHTTPRequestHandler, "json": json, "re": re, "select": select, "socket": socket, "urllib": urllib,
    "estado_json": lambda: fez.append("estado") or {"volume": 1}, "midia_espera": lambda *a: fez.append("midia") or ["Next"], "midia_devolve": lambda i: None,
    "comando": lambda *a: fez.append("comando"), "central_acao": lambda *a: fez.append(a)})
srv = ThreadingHTTPServer(("127.0.0.1", 0), Api)
P = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
ruins = 0


def v(nome, ok, x=""):
    global ruins
    ruins += not ok
    print("ok    " if ok else "FALHOU", nome, "" if ok else x, flush=True)


def cru(m, rota, cab=(), corpo=b""):
    """Manda exatamente estes cabecalhos."""
    c = http.client.HTTPConnection("127.0.0.1", P, timeout=5)
    c.putrequest(m, rota, skip_host=True, skip_accept_encoding=True)
    for k, x in cab:
        c.putheader(k, x)
    c.endheaders(corpo)
    r = c.getresponse()
    return r.status, json.loads(r.read() or b"null")


CASA, J = ("Host", f"127.0.0.1:{P}"), ("Content-Type", "application/json")


def manda(d, cab=(CASA, J)):
    b = d if isinstance(d, bytes) else json.dumps(d).encode()
    return cru("POST", "/links", [*cab, ("Content-Length", str(len(b)))], b)


v("vazia", cru("GET", "/links", [CASA]) == (200, {"links": [], "v": 2}))
s, r = manda({"op": "salvar", "nome": "Rádio", "url": "radio.com", "grupo": "Som"})
v("salvar responde a lista nova", s == 200 and r["v"] == 2 and r["links"][0]["nome"] == "Rádio" and r["links"][0]["grupo"] == "Som", r)
v("a tela e avisada", fez == [("pc", "links=1")], fez)
v("igual ao /pc/links", cru("GET", "/links", [CASA])[1] == pm.links())
i = r["links"][0]["id"]
v("juntar, ordem e tirar", manda({"op": "juntar", "links": [{"nome": "B", "url": "https://b.com"}, {"url": "https://radio.com/"}]})[1]["links"][1]["nome"] == "B" and manda({"op": "ordem", "ids": ["x"]})[0] == 200 and [x["nome"] for x in manda({"op": "tirar", "id": i})[1]["links"]] == ["B"])
s, r = manda({"op": "salvar", "url": "ftp://x"})
v("falha: 409 com o motivo", s == 409 and r == {"erro": "Endereço inválido"}, (s, r))
v("pedido ruim: 400", [manda(x)[0] for x in (b"", b"{", b"[]", b"{}", b"\xff", b"[" * 60000)] == [400] * 6 and [cru("POST", "/links", [CASA, J, *x])[0] for x in ((), [("Content-Length", "-1")], [("Content-Length", "a")])] == [400] * 3)
v("grande: 413 sem esperar o corpo", cru("POST", "/links", [CASA, J, ("Content-Length", "65537")])[0] == 413 and manda(b'{"op":"ordem","ids":["' + b"a" * 65000 + b'"]}')[0] == 200)
v("sem tipo json: 415", [manda({"op": "tirar", "id": "x"}, c)[0] for c in ([CASA], [CASA, ("Content-Type", "text/plain")], [CASA, ("Content-Type", "application/x-www-form-urlencoded")])] == [415] * 3 and manda({"op": "tirar", "id": "x"}, [CASA, ("Content-Type", "application/json; charset=utf-8")])[0] == 200)
v("links nao tem outro caminho", cru("GET", "/linksx", [CASA])[0] == 404)
fez.clear()
antes = open(VAR + "/links.json").read()
ROTAS = [("GET", "/estado"), ("GET", "/midia?espera=0"), ("GET", "/casa"), ("GET", "/links"), ("GET", "/nada"), ("POST", "/casa"), ("POST", "/comando"), ("POST", "/links")]
corpo = json.dumps({"op": "salvar", "url": "https://mau.com", "comando": "x"}).encode()
for nome, cab in {"Origin": [CASA, ("Origin", "https://site.com")], "Origin null": [CASA, ("Origin", "null")], "Origin da propria porta": [CASA, ("Origin", f"http://127.0.0.1:{P}")], "Sec-Fetch-Site": [CASA, ("Sec-Fetch-Site", "cross-site")],
                  "Sec-Fetch-Site none": [CASA, ("sec-fetch-site", "none")], "sem Host": [], "Host de site": [("Host", "site.com")], "Host parecido": [("Host", "127.0.0.1.site.com:8095")], "Host da rede": [("Host", "192.0.2.5:8095")], "dois Hosts": [CASA, ("Host", "site.com")]}.items():
    s = [cru(m, r, [*cab, J, *([("Content-Length", str(len(corpo)))] if m == "POST" else [])])[0] for m, r in ROTAS]      # o corpo nem chega a ir: a recusa vem antes
    v(f"{nome}: 403 em tudo, sem fazer nada", s == [403] * len(ROTAS) and not fez and open(VAR + "/links.json").read() == antes, (s, fez))
v("OPTIONS de navegador", cru("OPTIONS", "/links", [CASA, ("Origin", "https://site.com")])[0] == 403)
v("localhost, com e sem porta", [cru("GET", "/links", [("Host", h)])[0] for h in ("localhost", "LOCALHOST:8095", "127.0.0.1")] == [200] * 3)
# ---- os programas da caixinha, com o codigo deles
fez.clear()
API = f"http://127.0.0.1:{P}"
ns = {"json": json, "urllib": urllib, "API": API, "threading": threading}
web = pega("caixinha-web/dados.py", "pede", {**ns, "ssl": __import__("ssl")})
v("Web", "volume" in web(API + "/estado", prazo=5) and web(API + "/comando", {"comando": "x", "valor": ""}) is not None and web(API + "/links")["v"] == 2 and web(API + "/links", {"op": "salvar", "url": "https://daweb.com"})["links"][-1]["nome"] == "Daweb", fez)
q = urllib.request.Request(API + "/comando", data=b'{"comando":"x","valor":""}', headers={"Content-Type": "application/json"}, method="POST")      # como tela, multimidia e Quiron pedem
v("tela, multimidia e Quiron", json.load(urllib.request.urlopen(q, timeout=3)) == {"ok": True} and json.load(urllib.request.urlopen(API + "/midia?espera=0", timeout=3)) == {"comandos": ["Next"]} and json.load(urllib.request.urlopen(API + "/casa", timeout=3)) == {"itens": {}} and fez.count("comando") == 2, fez)
print("ruins", ruins)
sys.exit(bool(ruins))
