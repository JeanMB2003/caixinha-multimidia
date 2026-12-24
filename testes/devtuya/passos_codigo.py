"""O codigo do app do Windows na tela: diz quando o PC vai ter so a Casa e as cameras. Sem parear nada."""
import gc, sys
from passos_unida import MARCA  # noqa: F401
APP = "casa"


def passos(r):
    yield 4
    par = next(o for o in gc.get_objects() if type(o).__name__ == "Pareia"); sys.modules[type(par).__module__].API = "http://127.0.0.1:9"      # nada do servico de verdade
    yield 5
    for m, frase in (({"modo": "casa"}, "quer usar só a Casa e as câmeras.\nDigite este código"), ({}, "quer controlar esta caixinha.\nDigite este código")):
        par._p = {"tipo": "pc", "aparelho": "Notebook da sala", "codigo": "123456", **m}; par.mudou.emit(); yield .9
        t = [str(x.property("text")) for x in r.todos(r.win.contentItem()) if x.isVisible() and x.property("text")]
        r.v("tela diz: " + frase.split("\n")[0], any(frase in x for x in t) and "123456" in t, t[-8:]); r.foto("codigo" + ("-casa" if m else ""))
