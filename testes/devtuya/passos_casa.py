"""O app Casa: Tudo por comodo, busca, filtros, luz, arrumar, deck."""
APP = "casa"
MARCA = lambda x: x.property("solta") is True and x.property("mg") is not None
def passos(r):
    L = "id-interruptor-1"
    yield 5
    r.foto("c00-abriu")
    pn = next(x for x in r.vistos() if x.property("arruma") is not None and x.property("acesas") is not None)
    tx = r.textos(); r.foto("c01-tudo")
    for t in ("Casa", "Tudo", "Quintal", "Lavanderia", "Quarto", "Cafeteira", "Fora do ar"): r.tem(t)
    r.v("filtros na ordem do PC", [t for t in tx if t in ("Tudo", "Luzes", "Tomadas", "Câmeras", "Cortinas", "Ligados")][-6:] == ["Tudo", "Luzes", "Tomadas", "Câmeras", "Cortinas", "Ligados"], tx); r.v("palavras de tomada", any(t.startswith(("Ligada", "Desligada")) for t in tx), tx); r.v("nada de Indisponivel", "Indisponível" not in tx, tx)
    y = lambda t: r.item(t).mapToScene(__import__("PySide6.QtCore", fromlist=["QPointF"]).QPointF(0, 0))
    r.v("comodos lado a lado", len({round(y(t).y()) for t in ("Cozinha", "Garagem", "Lavanderia") if t in tx}) < 3 or r.dv.width() > r.dv.height())
    antes = r.ap(L)[1]["2"]; r.toca("Lavanderia", 1); yield 1.2
    r.v("tocar liga", r.ap(L)[1]["2"] is not antes, r.ap(L)); r.foto("c02-ligou")
    r.toca("Luzes"); yield .6
    r.v("filtro tira a tomada", "Cafeteira" not in r.textos(), r.textos()); r.toca("Tomadas"); yield .6
    r.v("filtro tomadas", "Cafeteira" in r.textos() and "Churrasqueira" not in r.textos(), r.textos()); r.foto("c03-tomadas"); r.toca("Ligados"); yield .6
    r.v("ligados sem apagadas", "Apagada" not in r.textos(), r.textos()); r.toca("Tudo", 1); yield .6
    c = next(x for x in r.vistos() if x.property("dica") == "Buscar por nome ou cômodo"); c.setProperty("texto", "quin"); r.dv.metaObject(); yield .3
    c.escreveu.emit("quin") if hasattr(c, "escreveu") else None; yield .6
    r.v("busca", "Refletor do quintal" in r.textos() and "Cafeteira" not in r.textos(), r.textos()); r.foto("c04-busca"); r.toca("close"); yield .6
    r.tem("Cafeteira")
    r.toca("palette"); yield 1
    r.tem("Lâmpada do quarto"); r.tem("Temperatura"); r.foto("c05-luz"); r.toca("Acender") if "Acender" in r.textos() else r.toca("Apagar"); yield 1; r.foto("c06-luz-2")
    r.toca("arrow_back"); yield .8
    r.toca("edit"); yield .6
    r.foto("c07-arrumar"); r.tem("O pino põe no deck"); n = len(pn.property("itens").toVariant() if hasattr(pn.property("itens"), "toVariant") else pn.property("itens"))
    r.toca("push_pin"); yield .6
    m = len(pn.property("itens").toVariant() if hasattr(pn.property("itens"), "toVariant") else pn.property("itens")); r.v("pino muda o deck", m != n, (n, m))
    r.toca("Cafeteira"); yield .8
    r.tem("Ajustes"); r.tem("Substituir por outro"); r.foto("c08-ajustes"); r.toca("arrow_back"); yield .8
    r.toca("check"); yield .5
    r.v("saiu do arrumar", pn.property("editando") is False)
    r.toca("Meu deck"); yield 1.2
    r.foto("c09-deck"); r.toca("edit"); yield .7
    r.tem("Puxe o canto"); r.foto("c10-deck-arrumar"); r.toca("check"); yield .5
    r.toca("picture_in_picture_alt"); yield 1.5
    r.foto("c11-flutuante")
