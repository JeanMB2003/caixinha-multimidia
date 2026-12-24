"""O app Casa igual ao do PC: camera em Tudo (comodo, filtro, busca, pino) e dobrar comodo. Camera de mentira, so abre os controles."""
APP = "casa"
MARCA = lambda x: x.property("solta") is True and x.property("mg") is not None
V = lambda x: x.toVariant() if hasattr(x, "toVariant") else x
C = "Câmera da rua"


def passos(r):
    yield 6
    pn = next(x for x in r.vistos() if x.property("arruma") is not None and x.property("acesas") is not None)
    ids = lambda: [x["id"] for x in V(pn.property("itens"))]
    r.v("camera no comodo dela", C in r.textos() and "Rua" in r.textos(), r.textos()); r.foto("d01-tudo")
    r.toca("Câmeras"); yield .7
    t = r.textos(); r.v("filtro Cameras so tem camera", C in t and "Cafeteira" not in t and "Refletor do quintal" not in t, t); r.foto("d02-filtro")
    r.toca(C); yield 2.5
    r.v("tocar abre os controles", pn.property("dentro") is True, pn.property("titulo")); r.tem("Holofote"); r.toca("arrow_back"); yield .8
    r.toca("Luzes"); yield .6; r.v("Luzes nao tem camera", C not in r.textos())
    r.toca("Cortinas"); yield .6; r.v("Cortinas nao tem camera", C not in r.textos())
    r.toca("Ligados"); yield .6; r.v("Ligados nao tem camera", C not in r.textos()); r.toca("Tudo", 1); yield .6
    c = next(x for x in r.vistos() if x.property("dica") == "Buscar por nome ou cômodo")
    c.setProperty("texto", "camera ru"); c.escreveu.emit("camera ru"); yield .7
    t = r.textos(); r.v("busca acha a camera, sem acento", C in t and "Cafeteira" not in t, t)
    r.toca("edit"); yield .6
    ant = ids(); r.toca("push_pin"); yield .7; dep = ids(); k = [i for i in set(ant) ^ set(dep)]
    r.v("pino muda a camera no deck", len(k) == 1 and k[0].startswith("cam:"), (ant, dep))
    r.toca("push_pin"); yield .7; r.v("e desfaz", sorted(ids()) == sorted(ant), ids())
    r.toca("check"); yield .4; r.toca("close"); yield .7
    r.toca("Garagem"); yield 1
    t = r.textos(); r.v("tocar no nome dobra o comodo", any("aparelho" in x and "·" in x for x in t), t); r.foto("d03-dobrado")
    r.toca(next((x for x in t if "aparelho" in x and "·" in x), "Garagem")); yield 1
    t = r.textos(); r.v("tocar no quadro abre de novo", not any("aparelho" in x and "·" in x for x in t), t)
