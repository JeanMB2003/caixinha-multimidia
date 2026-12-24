"""Prova da lista unica de links: links_arq.py, /pc/links (pc_mais.links) e o objeto "lk" da tela, numa pasta de mentira.

  python3 -B testes/links/prova.py        (Linux; sem caixinha, sem tela e sem PySide6: o Qt aqui e de mentira)
"""
import ast
import json
import multiprocessing
import os
import sys
import tempfile
import types

AQUI = os.path.dirname(os.path.abspath(__file__))
OPT = os.path.join(AQUI, "../../ct/opt")
VAR = os.environ["CX_VAR"] = tempfile.mkdtemp(prefix="links-")
ARQ = VAR + "/links.json"
sys.path[:0] = [OPT + "/multimidia", OPT + "/caixinha2"]
import links_arq  # noqa: E402

qt = types.ModuleType("PySide6.QtCore")


class Sinal:
    def __init__(self, *_a):
        self.n = 0

    def emit(self, *_a):
        self.n += 1

    connect = emit


class Obj:
    def __init__(self, *_a):
        self.timeout = Sinal()

    def start(self, *_a):
        pass


qt.QObject, qt.QTimer, qt.Signal = Obj, Obj, Sinal
qt.Slot = lambda *_a, **_k: lambda f: f
qt.Property = lambda _t, f, **_k: property(f)
sys.modules.update({"PySide6": types.ModuleType("PySide6"), "PySide6.QtCore": qt})
from links.central import Links  # noqa: E402


class Falha(Exception):
    pass


# so a funcao links() do pc_mais: o resto dele precisa da caixinha
fonte = open(OPT + "/caixinha-bt/pc_mais.py", encoding="utf8").read()
no = next(n for n in ast.parse(fonte).body if isinstance(n, ast.FunctionDef) and n.name == "links")
ns = {"VAR": VAR, "links_arq": links_arq, "Falha": Falha}
exec(ast.get_source_segment(fonte, no), ns)  # noqa: S102
avisos = []
pc = lambda **d: ns["links"](d or None, lambda *a: avisos.append(a))      # noqa: E731
ruins = 0


def v(nome, ok, x=""):
    global ruins
    ruins += not ok
    print("ok    " if ok else "FALHOU", nome, "" if ok else x, flush=True)


def recusa(**d):
    try:
        pc(**d)
    except Falha as e:
        return str(e)
    return ""


def poe(l, **mais):
    with open(ARQ, "w", encoding="utf8") as f:
        json.dump({"paginas": [l + [None] * 3], **mais}, f)


nomes = lambda r: [x["nome"] for x in (r["links"] if isinstance(r, dict) else r)]      # noqa: E731
cru = lambda: [s for p in json.load(open(ARQ, encoding="utf8"))["paginas"] for s in p if s]      # noqa: E731

# ---- o contrato
v("sem arquivo", pc() == {"links": [], "v": 2})
poe([{"id": "a", "nome": "Um", "url": "https://um.com", "glifo": "forum", "w": 2, "h": 1, "outro": 7}, None, {"nome": "Sem id", "url": "http://nas:8080"}, {"id": "a", "nome": "Dois", "url": "https://dois.com/", "cor": "#E62117", "grupo": "Casa"}], trava=True)
r = pc()["links"]
v("le na ordem, com todos os campos", nomes(r) == ["Um", "Sem id", "Dois"] and all(set(x) == {"id", "nome", "url", "glifo", "cor", "grupo"} for x in r) and r[2]["cor"] == "#E62117", r)
v("sem id ou repetido ganha um, sempre o mesmo", len({x["id"] for x in r}) == 3 and pc()["links"] == r)
r = pc(op="salvar", id="a", nome="Um novo")["links"]
v("o que nao veio fica", r[0]["nome"] == "Um novo" and r[0]["glifo"] == "forum" and {k: cru()[0][k] for k in ("w", "h", "outro")} == {"w": 2, "h": 1, "outro": 7} and json.load(open(ARQ))["trava"] is True, cru())
r = pc(op="salvar", nome="Dois de novo", url="https://DOIS.com")["links"]
v("endereco que ja existe: atualiza, sem repetir", nomes(r) == ["Um novo", "Sem id", "Dois de novo"] and r[2]["grupo"] == "Casa" and r[2]["url"] == "https://dois.com/", r)
r = pc(op="salvar", url="tres.com/x?a=1", cor="#112233")["links"]
v("novo, sem nome", r[3]["nome"] == "Tres" and r[3]["url"] == "https://tres.com/x?a=1" and r[3]["glifo"] == "public", r[3])
r = pc(op="ordem", ids=[r[3]["id"], "nada", r[2]["id"]])["links"]
v("ordem: quem faltou vai para o fim", nomes(r) == ["Tres", "Dois de novo", "Um novo", "Sem id"], nomes(r))
r = pc(op="juntar", links=[{"nome": "Outro nome", "url": "https://um.com/"}, {"nome": "Quatro", "url": "https://quatro.com", "grupo": "Lazer"}, {"nome": "Mau", "url": "javascript:alert(1)"}, 5, {"url": "https://quatro.com/"}])["links"]
v("juntar so acrescenta", nomes(r) == ["Tres", "Dois de novo", "Um novo", "Sem id", "Quatro"] and r[4]["grupo"] == "Lazer", nomes(r))
r = pc(op="tirar", id=r[4]["id"])["links"]
v("tirar, e tirar de novo nao da erro", len(r) == 4 and len(pc(op="tirar", id="nada")["links"]) == 4)
v("pedido ruim", all(recusa(**d) for d in ({"op": "x"}, {"op": "salvar", "url": "ftp://x.com"}, {"op": "salvar", "url": "a b.com"}, {"op": "salvar", "id": "sumiu", "nome": "x"}, {"op": "salvar", "id": "a", "cor": "red"}, {"op": "ordem"}, {"op": "salvar", "url": "https://x.com:abc"})) and len(pc()["links"]) == 4)
v("a tela e avisada", avisos and set(avisos) == {("pc", "links=1")})
r = pc(op="salvar", nome="Velho", url="https://velho.com")["links"]
v("app antigo: id, nome e url bastam", pc(op="salvar", id=r[-1]["id"], nome="Velho 2", url="https://velho.com/b")["links"][-1]["nome"] == "Velho 2" and nomes(pc(op="tirar", id=r[-1]["id"])) == nomes(r)[:-1])
# ---- a tela e os outros juntos
lk = Links(None)
v("tela le tudo", nomes(lk.itens) == nomes(pc()) and lk.itens[2]["w"] == 2, lk.itens)
pc(op="salvar", nome="De fora", url="https://fora.com")
lk.poe({"nome": "Da tela", "url": "datela.com", "grupo": ""})
v("tela com a lista velha nao apaga o que chegou", {"De fora", "Da tela"} <= set(nomes(pc())) and nomes(lk.itens) == nomes(pc()), nomes(pc()))
i = next(x["id"] for x in pc()["links"] if x["nome"] == "De fora")
pc(op="tirar", id=i); lk.poe({"nome": "Mais um", "url": "maisum.com"})
v("nem traz de volta o que apagaram", "De fora" not in nomes(pc()) and "Mais um" in nomes(pc()))
pc(op="salvar", id="a", nome="Nome de fora"); l = [dict(x) for x in lk.itens]; l.insert(0, l.pop()); next(x for x in l if x["id"] == "a")["w"] = 4; lk.guarda(l)
v("tela muda ordem e tamanho, o nome de fora fica", pc()["links"][0]["nome"] == "Mais um" and next(x for x in cru() if x["id"] == "a")["nome"] == "Nome de fora" and next(x for x in cru() if x["id"] == "a")["w"] == 4 and next(x for x in cru() if x["id"] == "a")["outro"] == 7, cru())
ordem = [x["id"] for x in pc()["links"]][::-1]; pc(op="ordem", ids=ordem); lk.tira(next(x["id"] for x in lk.itens if x["nome"] == "Da tela"))
v("tela apaga um, a ordem de fora fica", [x["id"] for x in pc()["links"]] == [x for x in ordem if x in {y["id"] for y in pc()["links"]}] and "Da tela" not in nomes(pc()))
s = next(x for x in lk.itens if x["nome"] == "Dois de novo"); lk.poe({**s, "grupo": ""}); v("tela tira o grupo", "grupo" not in next(x for x in cru() if x["id"] == s["id"]))
with open(ARQ, "w") as f:
    f.write('{"paginas": [[')
lk._ve(); lk.poe({"nome": "x", "url": "x.com"})
v("arquivo estragado: ninguem grava por cima", recusa(op="salvar", url="https://y.com") and open(ARQ).read() == '{"paginas": [[' and len(lk.itens) > 3)


def pela_tela(n):
    t = Links(None)
    for k in range(n):
        t.poe({"nome": f"t{k}", "url": f"https://t{k}.com"})
        if k % 3 == 0:
            t.tira(next(x["id"] for x in t.itens if x["nome"] == f"t{k}"))


def pelo_pc(q, n):
    for k in range(n):
        r = pc(op="salvar", nome=f"{q}{k}", url=f"https://{q}{k}.com")
        if k % 3 == 0:
            pc(op="tirar", id=next(x["id"] for x in r["links"] if x["nome"] == f"{q}{k}"))


poe([])
n = 60
ps = [multiprocessing.get_context("fork").Process(target=f, args=a) for f, a in ((pela_tela, (n,)), (pelo_pc, ("p", n)), (pelo_pc, ("w", n)))]
[p.start() for p in ps]; [p.join(50) for p in ps]
certo = {f"{q}{k}" for q in "tpw" for k in range(n) if k % 3}
v("tres gravando juntos: nenhum some, nenhum volta", all(p.exitcode == 0 for p in ps) and sorted(nomes(pc())) == sorted(certo), (len(certo), len(nomes(pc())), [p.exitcode for p in ps]))
print("ruins", ruins)
sys.exit(bool(ruins))
