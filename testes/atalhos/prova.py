"""Os atalhos do app Tuya Local passam a abrir a Casa, sem repetir e sem sumir com mais nada. Roda no PC: python prova.py [pasta do caixinha2]"""
import copy, json, os, sys, tempfile
T = tempfile.mkdtemp(); os.environ["CX_VAR"] = T
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../ct/opt/caixinha2"))
from partes import arquivos, mudou  # noqa: E402
arquivos.VAR = T; ruim = 0
def poe(n, d): json.dump(d, open(f"{T}/{n}", "w"))
def le(n): return json.load(open(f"{T}/{n}"))
def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x)
app = lambda u, a, **k: {"uid": u, "tipo": "app", "pid": "p1", "cfg": {"app": a}, **k}
pasta = lambda u, *a: {"uid": u, "tipo": "pasta", "pid": "p1", "cfg": {"nome": "Casa", "apps": list(a)}}
rel = {"uid": "w1", "tipo": "relogio", "pid": "p1", "cfg": {"estilo": "fino"}}
# 1. a Casa nao estava em lugar nenhum: o atalho troca de endereco e fica onde estava
poe("barra.json", {"fixados": ["ytmusic", "devtuya", "radio"], "x": 1}); poe("drawer.json", {"itens": ["fotos", "pasta:a"], "pastas": {"a": {"nome": "Uso", "apps": ["devtuya", "links"]}}})
poe("inicio2.json", {"casa": "p1", "paginas": [{"pid": "p1"}], "pe": [rel, app("w2", "devtuya", col=3)], "deitada": [pasta("w3", "fotos", "devtuya")]}); poe("bandeja.json", {"apps": ["links", "devtuya"], "modos": {"devtuya": "flut"}, "teclado_dentro": False})
poe("ajustes.json", {"tema": "x", "deck": [{"id": "ha:light.a", "t": "ha", "k": "light.a"}, {"id": "app:devtuya", "t": "app", "k": "devtuya", "w": 2, "h": 1}]})
mudou.leva()
v("barra", le("barra.json") == {"fixados": ["ytmusic", "casa", "radio"], "x": 1}, le("barra.json")); v("pasta da gaveta", le("drawer.json")["pastas"]["a"] == {"nome": "Uso", "apps": ["casa", "links"]}, le("drawer.json"))
i = le("inicio2.json"); v("inicio em pe: mesmo lugar", i["pe"] == [rel, app("w2", "casa", col=3)], i); v("inicio deitado: pasta", i["deitada"] == [pasta("w3", "fotos", "casa")] and i["paginas"] == [{"pid": "p1"}], i)
v("bandeja, com o jeito de abrir", le("bandeja.json") == {"apps": ["links", "casa"], "modos": {"casa": "flut"}, "teclado_dentro": False}, le("bandeja.json")); v("deck", le("ajustes.json")["deck"][1] == {"id": "app:casa", "t": "app", "k": "casa", "w": 2, "h": 1} and le("ajustes.json")["tema"] == "x", le("ajustes.json"))
# 2. a Casa ja estava: sai so o repetido
poe("barra.json", {"fixados": ["casa", "devtuya", "radio"]}); poe("drawer.json", {"itens": ["devtuya", "pasta:a", "fotos"], "pastas": {"a": {"nome": "Uso", "apps": ["casa", "links"]}}})
poe("inicio2.json", {"pe": [app("w1", "devtuya"), rel, app("w2", "casa")], "deitada": [app("w3", "devtuya"), pasta("w4", "casa", "links")]}); poe("bandeja.json", {"apps": ["devtuya", "casa"], "modos": {"casa": "cheia", "devtuya": "flut"}})
poe("ajustes.json", {"deck": [{"id": "app:casa", "k": "casa"}, {"id": "app:devtuya", "k": "devtuya"}]}); mudou.leva()
v("barra sem repetir", le("barra.json")["fixados"] == ["casa", "radio"]); v("gaveta sem repetir", le("drawer.json") == {"itens": ["pasta:a", "fotos"], "pastas": {"a": {"nome": "Uso", "apps": ["casa", "links"]}}}, le("drawer.json"))
i = le("inicio2.json"); v("inicio sem repetir, relogio fica", [x["uid"] for x in i["pe"]] == ["w1", "w2"] and i["pe"][0] == rel and [x["uid"] for x in i["deitada"]] == ["w4"], i)
v("bandeja: vale o jeito da Casa", le("bandeja.json") == {"apps": ["casa"], "modos": {"casa": "cheia"}}, le("bandeja.json")); v("deck sem repetir", le("ajustes.json")["deck"] == [{"id": "app:casa", "k": "casa"}])
# 3. de novo nao muda nada; sem o atalho antigo nao regrava; arquivo torto fica como estava
a = {n: (open(f"{T}/{n}").read(), os.stat(f"{T}/{n}").st_mtime_ns) for n in os.listdir(T)}; mudou.leva(); v("segunda vez nao grava", a == {n: (open(f"{T}/{n}").read(), os.stat(f"{T}/{n}").st_mtime_ns) for n in os.listdir(T)})
poe("inicio2.json", {"pe": ["devtuya", 3]}); poe("barra.json", {"fixados": ["devtuya"]}); mudou.leva(); v("arquivo torto fica, os outros seguem", le("inicio2.json") == {"pe": ["devtuya", 3]} and le("barra.json")["fixados"] == ["casa"])
print("erradas:", ruim); sys.exit(bool(ruim))
