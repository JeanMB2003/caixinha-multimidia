"""Item da tela inicial indo para o outro monitor: a interface cai em cada gravacao, e ele nunca some nem fica repetido.   python testes/inicio_passa.py"""
import json
import os
import sys
import tempfile

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ct", "opt", "caixinha2")
os.environ["CX_VAR"] = tempfile.mkdtemp()
sys.path.insert(0, A)
sys.dont_write_bytecode = True
from partes import arquivos  # noqa: E402
arquivos.VAR = os.environ["CX_VAR"]
from widgets import paginas  # noqa: E402

I = lambda u, app: {"uid": u, "tipo": "app", "pag": 0, "col": 0, "lin": 0, "lw": 84, "lh": 82, "cfg": {"app": app}}
T = lambda *l: {"paginas": [{"pid": "p1", "app": "", "fica": False}], "casa": "p1", "itens": list(l)}
de, para = I("w1", "links"), I("w7", "casa")
grava = paginas.grava
apps = lambda mesa, modo: [i["cfg"]["app"] for i in paginas._le(mesa).get(modo) or []]


class Caiu(Exception):
    pass


def roda(cai, cheio=False):
    paginas.grava = grava
    grava("inicio2.json", {}); grava("inicio-monitores.json", {})
    paginas.guarda("pe", T(de, I("w2", "fotos"))); paginas.guarda("deitada", T(para), "lg")
    n = [0]

    def g(nome, d):
        n[0] += 1
        if n[0] > cai:
            if cheio:
                return
            raise Caiu
        grava(nome, d)
    paginas.grava = g
    try:
        r = paginas.passa(("", "pe", T(I("w2", "fotos"))), ("lg", "deitada", T(para, I("w8", "links"))), ["w1"])
    except Caiu:
        r = None
    paginas.grava = grava
    paginas.termina()      # a interface voltou
    a, b = apps("", "pe"), apps("lg", "deitada")
    assert (a + b).count("links") == 1 and "fotos" in a and "casa" in b, (cai, a, b)
    assert "chegou" not in paginas._le("lg"), cai
    return r, a, b


for cai in range(5):
    print("ok   cai depois de", cai, "gravacoes:", *roda(cai)[1:])
r, a, b = roda(0, True)
assert r is False and "links" in a
print("ok   disco cheio: fica onde estava")
print("falhas: 0", json.dumps(sorted(os.listdir(os.environ["CX_VAR"]))))
