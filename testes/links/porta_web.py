"""Prova da porta 8095 (caixinha_bt.Api): /links para a Web, e navegador recusado em tudo. Porta, pasta e comandos de mentira.

  CX_VAR vira uma pasta temporaria; roda no Linux: python3 -B testes/links/porta_web.py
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
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__)); OPT = os.path.join(AQUI, "../../ct/opt")
VAR = os.environ["CX_VAR"] = tempfile.mkdtemp(prefix="porta-")
sys.path[:0] = [OPT + "/caixinha-bt", OPT + "/multimidia", OPT + "/caixinha-web"]
import pc_mais  # noqa: E402

pc_mais.VAR = VAR
feito, erros = [], 0
casa = types.ModuleType("casa_pc"); casa.Falha = type("Falha", (Exception,), {}); casa.le = lambda *a: {"casa": 1}; casa.faz = lambda d: feito.append(("casa", d)) or {"ok": True}
sys.modules["casa_pc"] = casa
g = dict(json=json, os=os, re=re, select=select, socket=socket, urllib=urllib, BaseHTTPRequestHandler=BaseHTTPRequestHandler, estado_json=lambda: {"estado": 1}, midia_espera=lambda *a: feito.append(("midia",)) or [],
         midia_devolve=lambda i: None, comando=lambda *a: feito.append(("comando", a)), central_acao=lambda *a: feito.append(("acao", a)) or True)
fonte = open(OPT + "/caixinha-bt/caixinha_bt.py", encoding="utf8").read()
exec(compile(ast.Module([n for n in ast.parse(fonte).body if isinstance(n, ast.ClassDef) and n.name == "Api"], []), "Api", "exec"), g)
srv = ThreadingHTTPServer(("127.0.0.1", 0), g["Api"]); P = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()


def v(n, ok, x=""):
    global erros
    erros += not ok; print("ok    " if ok else "ERRADO", n, "" if ok else x)


def pede(m, rota, corpo=None, host=None, **cab):
    c = http.client.HTTPConnection("127.0.0.1", P, timeout=5); c.putrequest(m, rota, skip_host=True)
    if host != "":
        c.putheader("Host", host or f"127.0.0.1:{P}")
    b = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode() if corpo is not None else None
    cab = {k.replace("_", "-"): x for k, x in cab.items()}
    if b is not None:
        cab = {"Content-Type": "application/json", "Content-Length": str(len(b)), **cab}
    for k, x in cab.items():
        if x is not None:
            c.putheader(k, x)
    c.endheaders(b); r = c.getresponse(); t = r.read(); c.close()
    return r.status, json.loads(t or b"{}")


# navegador: recusado em todas as rotas, e nada e feito
ROTAS = [("GET", "/estado"), ("GET", "/midia?espera=0"), ("GET", "/casa"), ("GET", "/links"), ("POST", "/comando"), ("POST", "/casa"), ("POST", "/links")]
MAUS = [("Origin", dict(Origin="http://site.com")), ("Origin nula", dict(Origin="null")), ("Sec-Fetch-Site", dict(Sec_Fetch_Site="cross-site")), ("Host de fora", dict(host="site.com")), ("Host parecido", dict(host="127.0.0.1.site.com:8095")), ("sem Host", dict(host=""))]
for n, k in MAUS:
    s = [pede(m, r, {"op": "salvar", "url": "http://mau.com"} if m == "POST" else None, **k)[0] for m, r in ROTAS]
    v(f"recusa tudo: {n}", s == [403] * len(ROTAS), s)
v("texto simples com Origin tambem", pede("POST", "/casa", b'{"id":"x"}', Origin="http://site.com", Content_Type="text/plain")[0] == 403)
v("nada foi feito", not feito and not os.path.exists(VAR + "/links.json"), feito)

# os programas daqui continuam passando
v("estado, midia e casa", [pede(m, r)[0] for m, r in ROTAS[:3]] == [200] * 3)
v("localhost serve", pede("GET", "/estado", host="localhost")[0] == 200)
feito.clear()
v("comando e casa", pede("POST", "/comando", {"comando": "volume", "valor": 1})[0] == 200 and pede("POST", "/casa", {"id": "a", "on": True})[0] == 200 and feito == [("comando", ("volume", 1)), ("casa", {"id": "a", "on": True})], feito)
v("rota que nao existe", pede("GET", "/nada")[0] == 404 and pede("POST", "/nada", {})[0] == 404)

# os links
feito.clear(); s, r = pede("GET", "/links"); v("lista vazia, v 2", (s, r) == (200, {"links": [], "v": 2}), r)
s, r = pede("POST", "/links", {"op": "salvar", "nome": "Um", "url": "um.com", "cor": "#1E88E5", "grupo": "A"}); i = r["links"][0]["id"]
v("salva, responde a lista e avisa a tela", s == 200 and r["links"][0]["url"] == "https://um.com" and feito == [("acao", ("pc", "links=1"))], (r, feito))
s, r = pede("POST", "/links", {"op": "salvar", "id": i, "nome": "Dois", "url": "https://um.com", "cor": ""}); v("muda, limpa a cor e guarda o grupo", (r["links"][0]["nome"], r["links"][0]["cor"], r["links"][0]["grupo"]) == ("Dois", "", "A"), r)
v("endereco ruim: 409", pede("POST", "/links", {"op": "salvar", "url": "ftp://x"})[0] == 409); v("op ruim: 409", pede("POST", "/links", {"op": "nada"})[0] == 409)
v("corpo ruim: 400", [pede("POST", "/links", b)[0] for b in (b"{", b"[]", b"{}", b"3", b"\xff")] == [400] * 5)
v("sem tamanho: 400", pede("POST", "/links", b"{}", Content_Length=None)[0] == 400); v("tamanho negativo: 400", pede("POST", "/links", b"{}", Content_Length="-1")[0] == 400)
v("grande demais: 413, sem ler", pede("POST", "/links", b"", Content_Length="65537")[0] == 413)
v("outro tipo: 415", pede("POST", "/links", b"{}", Content_Type="text/plain")[0] == 415 and pede("POST", "/links", b"{}", Content_Type=None)[0] == 415)

# a Web de verdade falando com esta porta
import links_web  # noqa: E402
os.environ["CXWEB_CX"] = f"http://127.0.0.1:{P}"
import dados  # noqa: E402
pasta = tempfile.mkdtemp(prefix="web-"); json.dump({"meus": {"z1": {"nome": "Meu", "url": "https://tres.com"}, "z2": {"nome": "Rep", "url": "https://UM.com/"}}}, open(pasta + "/links.json", "w"))
trocou = {}; w = links_web.Links(pasta, lambda: json.load(open(VAR + "/links.json")), dados.links_cx, trocou.update)
e = w.faz({"op": "salvar", "nome": "Quatro", "url": "quatro.com", "glifo": "dns"}); l = w.lista()
v("Web: junta sem repetir e adiciona", e is None and [x["nome"] for x in l] == ["Dois", "Meu", "Quatro"] and set(trocou) == {"z1", "z2"}, (e, l))
q = l[2]["id"]; v("Web: ordena", w.faz({"op": "ordem", "ids": [q, i]}) is None and w.lista()[0]["id"] == q)
v("Web: apagar pede confirmacao", w.faz({"op": "tirar", "id": q})[0] == 409 and len(w.lista()) == 3); v("Web: apaga na caixinha", w.faz({"op": "tirar", "id": q, "sim": True}) is None and q not in [x["id"] for x in pede("GET", "/links")[1]["links"]])
w2 = links_web.Links(pasta, lambda: json.load(open(VAR + "/links.json")), dados.links_cx); v("Web: ao reabrir, nada volta", w2.meus == {} and len(w2.lista()) == 2)
srv.shutdown(); srv.server_close(); v("Web: caixinha fora do ar nao finge", w.faz({"op": "salvar", "nome": "x", "url": "x.com"})[0] == 502)
print(f"\n{erros} erradas"); sys.exit(bool(erros))
