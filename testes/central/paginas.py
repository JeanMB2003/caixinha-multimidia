"""Pagina nova entra a esquerda da tela inicial, sem mudar a pagina que esta na tela nem os widgets de lugar. Tela virtual, dados de mentira."""
from todos import manda


def passos(r):
    manda("faz inicio"); yield 1.2
    raiz = r.win.contentItem()
    ini = next(x for x in r.todos(raiz) if hasattr(x, "novaPagina") and x.property("casaIndice") is not None)
    pags = lambda: [(lambda m: m.data(m.index(i, 0), next(k for k, v in m.roleNames().items() if bytes(v) == b"pid")))(ini.property("pags")) for i in range(ini.property("pags").rowCount())]
    pid = lambda: pags()[ini.property("pagina")]
    def onde():      # em que pagina (pelo nome dela) esta cada widget
        m = ini.property("model"); n = {bytes(v): k for k, v in m.roleNames().items()}; ps = pags()
        return {m.data(m.index(i, 0), n[b"uid"]): ps[int(m.data(m.index(i, 0), n[b"pag"]))] for i in range(m.rowCount())}
    antes, eu, w, casa = pags(), pid(), onde(), pags()[ini.property("casaIndice")]
    ini.novaPagina("relogio"); yield 1
    p1 = pags(); r.v("a nova entra a esquerda de todas", p1[1:] == antes and len(p1) == len(antes) + 1, (antes, p1))
    r.v("a tela inicial e a mesma, agora com pagina dos dois lados ou a esquerda", p1[ini.property("casaIndice")] == casa and ini.property("casaIndice") >= 1)
    r.v("a pagina na tela nao muda", pid() == eu, (eu, pid())); r.v("os widgets ficam na pagina deles", w and onde() == w, (w, onde())); r.foto("pag-1-inicio")
    ini.novaPagina(""); yield 1
    r.v("a segunda entra mais a esquerda", pags()[1:] == p1); r.v("pagina repetida nao entra de novo", ini.novaPagina("relogio") == 1 and len(pags()) == len(p1) + 1)
    r.v("em branco pedida fica", len(pags()) == len(antes) + 2); yield .5
    ini.usaComoPagina("arquivos"); yield 1.2
    r.v("usar app como pagina leva ate ela", ini.property("pagina") == 0); r.foto("pag-2-app")
    ini.vaiCasa(True); yield 1; r.v("o botao de inicio volta para a casinha", pid() == casa, pid())
    pg = ini.property("listaPg"); r.v("tela inteira nao recorta", not pg.property("clip"))
    r.win.setProperty("gaveta", True) if r.win.property("gaveta") is not None else next(x for x in r.todos(raiz) if x.property("gaveta") is not None).setProperty("gaveta", True); yield 1.2
    r.v("com a gaveta aberta a pagina vizinha nao aparece na borda", ini.property("scale") < 1 and pg.property("clip") is True, ini.property("scale")); r.foto("pag-2b-gaveta")
    manda("faz inicio"); yield 1.2; r.v("fechou a gaveta, volta inteira", ini.property("scale") == 1 and not pg.property("clip"))
    ini.organiza(True); yield 1.5; r.foto("pag-3-organiza")
    ini.vaiCasa(False); yield 1
    ini.salvaJa(); cheia = pags(); ini.carrega(); yield 1
    r.v("guarda e abre na mesma ordem", pags() == cheia and onde() == w, (cheia, pags()))
    ini.tiraPagina(0); yield 1; r.v("tirar a da esquerda nao mexe na tela", pid() == casa and onde() == w and len(pags()) == len(cheia) - 1, pags())
