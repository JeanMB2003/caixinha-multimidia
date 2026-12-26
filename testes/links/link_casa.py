"""Prova do link da Casa: servidor de verdade (pc.py), numa porta e numa pasta de mentira. Nenhuma rota mexe em nada.

  python3 -B testes/links/link_casa.py
"""
import json
import os
import ssl
import sys
import tempfile
import types
import urllib.error
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
os.environ["CAIXINHA_PC_PASTA"] = T = tempfile.mkdtemp(prefix="linkcasa-")
sys.path.insert(0, AQUI + "/../../ct/opt/caixinha-bt")
mais = types.ModuleType("pc_mais")


class Mais:
    def __init__(self, cx):
        pass

    def get(self, h, *_a):
        return h._resp(200, {"mais": True})

    def post(self, h, *_a):
        return h._resp(200, {"mais": True})


mais.Mais = Mais
sys.modules["pc_mais"] = mais
import pc  # noqa: E402

ruins, tela, relogio = 0, [None], [0]
real = pc.time.time
pc.time = types.SimpleNamespace(time=lambda: real() + relogio[0])


class Cx:
    def info(self):
        return {"id": "t", "nome": "Teste", "versao": "0"}

    def estado(self):
        return {"agora": 1}

    def tem_pin(self):
        return tela[0] is not None

    def pin(self, p):
        if p or (tela[0] or {}).get("tipo") == "pc":
            tela[0] = p


def v(nome, ok, x=""):
    global ruins
    ruins += not ok
    print("ok    " if ok else "FALHOU", nome, "" if ok else x, flush=True)


srv = pc.inicia(Cx(), 37098)
con, ctx = srv.con, ssl._create_unverified_context()


def pede(rota, d=None, chave=""):
    r = urllib.request.Request("https://127.0.0.1:37098" + rota, json.dumps(d).encode() if d is not None else None, {"Authorization": "Bearer " + chave})
    try:
        with urllib.request.urlopen(r, timeout=5, context=ctx) as f:
            return f.status, json.load(f)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


par = lambda cod, **k: pede("/pc/parear", {"codigo": cod, "nome": "PC", **k})      # noqa: E731
u = con.cria_link("192.0.2.7")
cod = u.rsplit("/", 1)[1]
v("o link: endereco, casa e seis numeros", u == f"192.0.2.7:8098/casa/{cod}" and len(cod) == 6 and cod.isdigit() and tela[0]["link"] == u and tela[0]["modo"] == "casa", u)
v("sem dizer que e so a Casa: recusa, e o link continua", par(cod)[0] == 403 and tela[0])
s, r = par(cod, modo="casa")
v("com ele: chave so da Casa, e a tela fecha", s == 200 and r["modo"] == "casa" and r["chave"] not in u and tela[0] is None, (s, r))
v("a chave nao abre o resto", pede("/pc/estado", chave=r["chave"])[0] == 200 and [pede(x, {}, r["chave"])[0] for x in ("/pc/links", "/pc/comando", "/pc/nome", "/pc/aparelhos")] == [403] * 4 and [pede(x, chave=r["chave"])[0] for x in ("/pc/links", "/pc/tela", "/pc/arquivos", "/pc/aparelhos", "/pc/tem")] == [403] * 5)
v("serve uma vez so", par(cod, modo="casa")[0] == 403)
c1 = con.cria_link("192.0.2.7")[-6:]
c2 = con.cria_link("192.0.2.7")[-6:]
v("link novo mata o de antes", (c1 == c2 or par(c1, modo="casa")[0] == 403) and par(c2, modo="casa")[0] == 200)
c = con.cria_link("192.0.2.7")[-6:]
relogio[0] += pc.LINK_VALE + 1
v("vencido nao vale", par(c, modo="casa")[0] == 403)
c = con.cria_link("192.0.2.7")[-6:]
con.tira_link()
v("fechou a janela: nao vale mais", tela[0] is None and par(c, modo="casa")[0] == 403)
c = con.cria_link("192.0.2.7")[-6:]
errado = "000000" if c != "000000" else "111111"
v("cinco chutes: morre", [par(errado, modo="casa")[0] for _ in range(5)] == [403] * 5 and tela[0] is None and par(c, modo="casa")[0] == 403)
# ---- junto do codigo de sempre
c = con.cria_link("192.0.2.7")[-6:]
s, _ = pede("/pc/codigo", {"nome": "Outro", "modo": "casa"})
v("codigo com link na tela: espera a vez", s == 429 and tela[0].get("link"), (s, tela))
con.tira_link()
relogio[0] += 10
s, _ = pede("/pc/codigo", {"nome": "Outro"})
v("codigo de sempre: acesso inteiro, como antes", s == 200 and "link" not in tela[0] and "modo" not in tela[0] and "modo" not in par(tela[0]["codigo"])[1], (s, tela))
tela[0] = {"tipo": "bluetooth", "codigo": "1"}
v("pareamento do Bluetooth na tela: nao passa por cima", con.cria_link("192.0.2.7") == "" and tela[0]["tipo"] == "bluetooth")
tela[0] = None
v("sem rede: sem link", con.cria_link("") == "" and tela[0] is None)
print("ruins", ruins, flush=True)
os._exit(bool(ruins))
