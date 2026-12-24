"""A Casa com os aparelhos dentro: avisos, cortina, medidor, tomada que mede, pagina da tecla, ajustes, adicionar ate o "Pronto", e tirar com dois toques."""
import json, os
APP = "casa"; M = os.environ["CXM"]
MARCA = lambda x: x.property("solta") is True and x.property("mg") is not None
V = lambda x: x.toVariant() if hasattr(x, "toVariant") else x


def chama(x, f, *a):
    """Uma funcao escrita no QML."""
    from PySide6.QtCore import QMetaObject, Q_ARG
    QMetaObject.invokeMethod(x, f, *[Q_ARG("QVariant", i) for i in a])


def comeco(r):
    pn = next(x for x in r.vistos() if x.property("arruma") is not None and x.property("acesas") is not None)
    dev = next(x for x in r.todos(pn) if x.property("telas") is not None and x.property("pagina") is not None)
    def tela(t): r.v("tela " + (t or "da lista"), dev.property("tela") == t, (dev.property("tela"), r.textos()[:12]))
    return pn, dev, tela, lambda: [x["id"] for x in V(pn.property("itens"))]


def passos(r):
    for n in ("novos", "escaneou"):
        if os.path.exists(f"{M}/{n}"): os.remove(f"{M}/{n}")
    open(M + "/novos", "w").close(); yield 6
    pn, dev, tela, deck = comeco(r)
    r.foto("u01-tudo"); tela("")
    for t in ("Adicionar", "Cortina da sala", "Sensor da caixa", "Câmera da rua", "842 W"): r.tem(t)
    r.v("avisos numa linha so", any("avisos da casa" in t for t in r.textos()), r.textos()); r.toca(next(t for t in r.textos() if "avisos da casa" in t)); yield .8
    tela("avisos"); r.foto("u02-avisos"); r.toca("arrow_back"); yield .7
    tela(""); r.toca("Cortinas"); yield .6
    r.v("filtro Cortinas", "Cortina da sala" in r.textos() and "Cafeteira" not in r.textos(), r.textos()); r.toca("Cortina da sala"); yield 1.2
    tela("ap"); r.toca("Abrir"); yield .8
    r.v("cortina abre", r.ap("id-cortina-001")[1]["1"] == "open", r.ap("id-cortina-001")); r.foto("u03-cortina"); r.toca("settings"); yield .7
    tela("ajustes"); r.tem("Inverter o sentido"); r.foto("u04-ajustes-cortina"); r.toca("arrow_back"); yield .6
    tela("ap"); r.toca("arrow_back"); yield .7
    tela(""); r.toca("Tudo", 1); yield .6
    r.toca("Sensor da caixa"); yield 4
    tela("ap"); r.tem("25"); r.foto("u05-medidor"); r.toca("arrow_back"); yield .7
    # a tecla tocada e as outras do mesmo interruptor
    ligou = r.ap("id-interruptor-1")[1]["3"]; x = r.item("Churrasqueira"); r.clica(x, segura=True); yield .9
    from PySide6.QtCore import QEvent, QPointF, Qt
    r.dedo(QEvent.MouseButtonRelease, x.mapToScene(QPointF(2, 2)), Qt.NoButton); yield .6
    tela("ap"); r.v("segurar nao liga", r.ap("id-interruptor-1")[1]["3"] is ligou); r.v("pagina da tecla", pn.property("titulo") == "Churrasqueira", pn.property("titulo")); r.tem("Mesmo interruptor"); r.foto("u06-tecla")
    antes = deck(); r.toca(next(t for t in r.textos() if t in ("Pôr no Meu deck", "Tirar do Meu deck"))); yield .6
    r.v("botao do deck", len(set(antes) ^ set(deck())) == 1, (antes, deck())); r.toca("settings"); yield .7
    tela("ajustes"); r.tem("Esta tecla"); r.tem("Luz de fundo das teclas"); r.foto("u07-ajustes-tecla"); r.toca("Nome"); yield .8
    r.escreve(0, "Forno"); yield .3
    r.foto("u08-nome"); r.toca("Guardar"); yield 1
    r.v("nome novo na cabeca", pn.property("sub") == "Forno", pn.property("sub")); r.toca("arrow_back"); yield .5
    r.toca("arrow_back"); yield .8
    r.tem("Forno"); r.v("nome velho some", "Churrasqueira" not in r.textos())
    # adicionar
    antes = deck(); r.toca("Adicionar"); yield .9
    tela("entra"); r.foto("u09-codigo"); r.escreve(0, "certo123"); yield .3
    r.toca("Continuar"); yield 1.5
    tela("qr"); r.foto("u10-qr"); [r.ap(i, "aparece") for i in ("id-lampada-002", "id-lampada-bra", "id-inter-tres1")]; open(M + "/escaneou", "w").close(); yield 4
    tela("achados"); r.foto("u11-achados"); n = next((x for x in r.textos() if x.startswith("Adicionar ")), "Adicionar"); r.toca(n); yield 2.5
    tela("tipo"); r.tem("Passo 4 de 4"); r.foto("u12-tipo")
    for _ in range(4):
        b = [t for t in r.textos() if t in ("Guardar e ir ao próximo", "Guardar")]
        if not b or dev.property("tela") != "tipo": break
        r.toca(b[0]); yield 1.3
    tela("pronto"); r.tem("Pôr também no Meu deck"); r.foto("u13-pronto"); r.v("novo nao entra no Meu deck", deck() == antes, (antes, deck())); r.toca("Ver na Casa"); yield 1
    tela(""); r.tem("Lâmpada nova"); r.foto("u14-tudo-depois")
    # tirar: so no segundo toque
    c = next(x for x in r.vistos() if x.property("dica") == "Buscar por nome ou cômodo"); c.setProperty("texto", "cafet"); c.escreveu.emit("cafet"); yield .7
    x = r.item("Cafeteira"); r.clica(x, segura=True); yield .9
    r.dedo(QEvent.MouseButtonRelease, x.mapToScene(QPointF(2, 2)), Qt.NoButton); yield .6
    tela("ap"); r.tem("Consumo agora"); r.toca("settings"); yield .7
    r.toca("Tirar da casa"); yield .5
    r.v("um toque nao tira", any(a["nome"] == "Cafeteira" for a in V(dev.property("meus")))); r.foto("u15-tirar"); r.toca("Toque de novo"); yield 1.2
    r.v("dois toques tiram", not any(a["nome"] == "Cafeteira" for a in V(dev.property("meus")))); tela("")
