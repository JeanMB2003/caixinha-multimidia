"""A lista de luzes do motor tem de ser a mesma que o Quiron monta sozinho das funcoes: nome, comodo, apelidos, numero e valor. Roda em qualquer lugar."""
import itertools
import json
import os
import sys

A = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(A, "../../ct/opt/quiron"), os.path.join(A, "../../ct/opt/dispositivos")]
sys.dont_write_bytecode = True
sys.modules.setdefault("tinytuya", type(sys)("tinytuya"))
import funcoes  # noqa: E402
import luzes as quiron  # noqa: E402
import troca  # noqa: E402

LAM = {"20": True, "21": "white", "22": 500, "23": 500}
C = [None, {}, {"nome": "Spot"}, {"nome": "Spot", "area": "Sala", "apelidos": ["balcão"]}, {"nome": "Tecla 1", "area": "Sala"}, {"uso": "tomada", "nome": "Bomba"}, {"uso": "tomada"}, {"uso": "luz"}, {"uso": "nao", "nome": "Livre"}]
casos = ruins = 0


def compara(a, vals):
    global casos, ruins
    a = json.loads(json.dumps(a)); troca.migra({"r": a}); troca.numera(a, vals)
    l = troca.luzes(a, vals, True)
    q = quiron.das({"meus": [{"ref": "r", "nome": a["nome"], "area": a.get("area", ""), "ligado": True, "funcoes": funcoes.lista(a, vals)}]})
    nosso = [(x["dp"], x["nome"], x["area"], x["apelidos"], x["v"]) for x in l if x["uso"] == "luz"]
    dele = [(x["dp"], x["nome"], x["area"], x["apelidos"], x["acesa"]) for x in q]
    tomadas = {x["dp"] for x in l if x["uso"] == "tomada"} == {f["dp"] for f in funcoes.lista(a, vals) if f["k"] == "liga" and f.get("uso") == "tomada"}
    nums = {f["dp"]: f["num"] for f in funcoes.lista(a, vals) if f.get("num")}
    casos += 1
    if nosso != dele or not tomadas or any(nums.get(x["dp"]) != x["num"] for x in l) or len({x["num"] for x in l}) != len(l):
        ruins += 1; print("DIFERENTE", a, "\n  motor ", nosso, "\n  quiron", dele)


for tipo, area in itertools.product(("int", "tom", "out"), ("", "Quarto")):
    for n in (1, 2, 3):
        for cs in itertools.product(C, repeat=n):
            compara({"tipo": tipo, "nome": "Interruptor", "area": area, "categoria": "kg", "teclas": {str(i + 1): c for i, c in enumerate(cs) if c is not None}}, {str(i + 1): i % 2 == 0 for i in range(n)})
for c, area in itertools.product(C, ("", "Quarto")):
    compara({"tipo": "lam", "nome": "Lâmpada", "area": area, "teclas": {"20": c} if c is not None else {}}, LAM)

# fora do ar: a luz continua na lista, com o ultimo valor e sem dizer que esta ligada
a = {"tipo": "int", "nome": "Interruptor", "area": "", "teclas": {"1": {"num": "a", "nome": "Spot"}, "2": {"num": "b", "uso": "tomada"}}}
x = troca.luzes(a, {}, False)
certo = [(i["nome"], i["uso"], i["ligado"], i["v"]) for i in x] == [("Spot", "luz", False, None), ("Interruptor tecla 2", "tomada", False, None)]
# a troca nao muda o uso: tomada continua tomada num interruptor, e luz continua luz numa tomada
novo = {"id": "n", "chave": "k", "nome": "N", "tipo": "int", "categoria": "kg"}
t = troca.aplica({"id": "v", "tipo": "tom", "nome": "Cafeteira", "area": "Cozinha", "teclas": {"1": {"num": "c"}}}, novo, {"1": True}, {"c": "1"})
certo &= [(i["num"], i["nome"], i["area"], i["uso"]) for i in troca.luzes(t)] == [("c", "Cafeteira", "Cozinha", "tomada")]
t = troca.aplica({"id": "v", "tipo": "lam", "nome": "Abajur", "area": "", "teclas": {"20": {"num": "d"}}}, {**novo, "tipo": "tom"}, {"1": True}, {"d": "1"})
certo &= [(i["num"], i["nome"], i["uso"]) for i in troca.luzes(t)] == [("d", "Abajur", "luz")]
# uma tecla de interruptor numa lampada: fica o nome da luz, no motor e no Quiron
i = {"id": "v", "tipo": "int", "nome": "Interruptor", "area": "", "teclas": {"1": {"num": "e", "nome": "Spot", "area": "Sala"}, "2": {"uso": "nao", "num": "f"}}}
t = troca.aplica(i, {**novo, "tipo": "lam", "categoria": "dj"}, LAM, {"e": "20"}); compara(t, LAM)
certo &= [(i["num"], i["nome"], i["area"]) for i in troca.luzes(t)] == [("e", "Spot", "Sala")]
print(f"{casos} casos comparados, {ruins} diferentes; fora do ar e troca: {'certo' if certo else 'ERRADO'}")
sys.exit(bool(ruins) or not certo)
