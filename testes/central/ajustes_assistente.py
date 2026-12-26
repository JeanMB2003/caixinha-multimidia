"""O Assistente de voz na lista dos Ajustes: abre no mesmo quadro, como as outras paginas, e voltar cai na lista, soltos ou em tela cheia. Tela virtual, dados de mentira."""
from todos import manda


def passos(r):
    raiz = r.win.contentItem()
    vis = lambda x: x.isVisible() and x.property("opacity") > 0
    linhas = lambda: [x for x in r.todos(raiz) if x.property("nome") and x.property("linhasSub") is not None and vis(x)]
    linha = lambda: next((x for x in linhas() if x.property("nome") == "Assistente de voz"), None)
    app = lambda: next((x for x in r.todos(raiz) if x.property("deCentral") is not None and x.property("deAjustes") is not None and vis(x)), None)
    s = next(x for x in r.todos(raiz) if hasattr(x, "paraCentral") and x.property("troca") is not None)
    manda("faz inicio"); yield 1.2
    for modo in ("solto", "cheia"):
        if modo == "cheia": s.setProperty("aberto", False); manda("faz inicio"); yield 1.2
        manda("faz ajustes"); yield 2.5
        if modo == "cheia": s.cresce(); yield 2.5      # o botao de aumentar
        ns = [x.property("nome") for x in linhas()]
        r.v(modo + ": a linha vem logo depois do Microfone, uma vez so", ns.count("Assistente de voz") == 1 and ns.index("Assistente de voz") == ns.index("Microfone") + 1, ns)
        r.foto("aa-%s-1-lista" % modo); r.clica(linha()); yield 2.2
        aj = lambda: s.property("conteudo") if modo == "solto" else s.property("cheio")
        r.v(modo + ": abre no mesmo quadro, sem o app", aj().property("pag") == "voz" and not app() and bool(s.property("aberto")) == (modo == "solto"), aj().property("pag")); r.foto("aa-%s-2-voz" % modo)
        r.clica(next(x for x in linhas() if x.property("nome") == "Palavra e voz")); yield 1.5
        r.v(modo + ": palavra e voz", aj().property("pag") == "palavra", aj().property("pag"))
        aj().volta(); yield .9; r.v(modo + ": voltar cai no assistente", aj().property("pag") == "voz")
        aj().volta(); yield 1.2
        r.v(modo + ": voltar cai na lista", bool(linha()) and not aj().property("pag")); r.foto("aa-%s-3-volta" % modo)
