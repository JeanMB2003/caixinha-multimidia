"""Portao na Casa: abrir e fechar so no segundo toque, parar vai direto; o mesmo no Testar. Aparelho de mentira."""
import json, os, socket
from passos_unida import MARCA, V, chama, comeco  # noqa: F401
APP = "casa"; P = "id-cortina-001"


def passos(r):
    yield 6
    pn, dev, tela, deck = comeco(r)
    ref = next(a["ref"] for a in V(dev.property("meus")) if a["nome"] == "Cortina da sala")
    s = socket.socket(socket.AF_UNIX); s.connect(os.environ["DISP_SOQUETE"]); s.makefile().readline(); s.sendall((json.dumps({"faz": "configura", "ref": ref, "nome": "Portão da rua"}) + "\n").encode()); yield 1.2
    est = lambda: r.ap(P)[1]["1"]; n = lambda: len(r.ap(P)[0])
    r.toca("Portão da rua"); yield 1.2
    tela("ap"); a = n(); r.toca("Abrir"); yield .6
    r.v("um toque nao abre", n() == a and est() == "stop", r.ap(P)); r.tem("Toque de novo"); r.foto("p1-pergunta"); r.toca("Fechar"); yield .5
    r.v("trocar de botao tambem nao manda", n() == a and "Abrir" in r.textos(), r.ap(P)); yield 5.3
    r.v("esquece o primeiro toque", "Toque de novo" not in r.textos() and n() == a); r.toca("Abrir"); yield .4
    r.toca("Toque de novo"); yield .8
    r.v("o segundo toque abre", est() == "open", r.ap(P)); r.toca("Parar"); yield .7
    r.v("parar vai direto", est() == "stop", r.ap(P))
    chama(dev, "vai", ref, "", "tipo"); yield .9
    tela("tipo"); a = n(); r.toca("keyboard_arrow_down"); yield .5
    r.v("testar: um toque nao fecha", n() == a, r.ap(P)); r.tem("Toque de novo para fechar"); r.foto("p2-testar"); r.toca("keyboard_arrow_down"); yield .8
    r.v("testar: o segundo fecha", est() == "close", r.ap(P))
