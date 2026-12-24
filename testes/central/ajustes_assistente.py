"""O Assistente de voz na lista dos Ajustes: tocar abre a aba Ajustes do app, e a seta de voltar cai nos Ajustes de novo, soltos ou em tela cheia. Tela virtual, dados de mentira."""
from todos import manda


def passos(r):
    raiz = r.win.contentItem()
    vis = lambda x: x.isVisible() and x.property("opacity") > 0
    linhas = lambda: [x for x in r.todos(raiz) if x.property("nome") and x.property("linhasSub") is not None and vis(x)]
    linha = lambda: next((x for x in linhas() if x.property("nome") == "Assistente de voz"), None)
    app = lambda: next((x for x in r.todos(raiz) if x.property("deCentral") is not None and x.property("deAjustes") is not None and vis(x)), None)
    seta = lambda: next(x for x in r.todos(app()) if x.property("icone") == "arrow_back" and vis(x))
    s = next(x for x in r.todos(raiz) if hasattr(x, "paraCentral") and x.property("troca") is not None)
    manda("faz inicio"); yield 1.2
    for modo in ("solto", "cheia"):
        if modo == "cheia": s.setProperty("aberto", False); manda("faz inicio"); yield 1.2
        manda("faz ajustes"); yield 2.5
        if modo == "cheia": s.cresce(); yield 2.5      # o botao de aumentar
        ns = [x.property("nome") for x in linhas()]
        r.v(modo + ": a linha vem logo depois do Microfone, uma vez so", ns.count("Assistente de voz") == 1 and ns.index("Assistente de voz") == ns.index("Microfone") + 1, ns)
        r.foto("aa-%s-1-lista" % modo); r.clica(linha()); yield 2.2
        a = app(); r.v(modo + ": abre o app na aba Ajustes", a and a.property("pagina") == "ajustes" and not a.property("sub"), a and a.property("pagina"))
        r.v(modo + ": a janela dos Ajustes sai da frente", not s.property("aberto")); r.foto("aa-%s-2-app" % modo)
        a.abreParte("palavra"); yield 1.2; r.clica(seta()); yield .8
        r.v(modo + ": voltar de uma parte cai na aba", app() and app().property("pagina") == "ajustes" and not app().property("sub"))
        r.clica(seta()); yield 2
        r.v(modo + ": voltar cai nos Ajustes", bool(linha()) and bool(s.property("aberto")) == (modo == "solto"), (bool(linha()), s.property("aberto"))); r.foto("aa-%s-3-volta" % modo)
