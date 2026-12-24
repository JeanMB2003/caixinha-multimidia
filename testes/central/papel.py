"""O botao "Papel de parede" da central abre a pagina dele na propria central, e nao os Ajustes. Roda com testes/devtuya/tela.sh (tela virtual, dados de mentira)."""
import json, os, socket, threading


def manda(t):      # noutra linha: quem responde e a propria tela
    def f():
        s = socket.socket(socket.AF_UNIX); s.settimeout(5); s.connect(os.environ["XDG_RUNTIME_DIR"] + "/caixinha2.sock"); s.sendall(t.encode()); s.recv(200)
    threading.Thread(target=f, daemon=True).start()


def passos(r):
    r.dv = r.win.contentItem()
    acha = lambda *ps: next((x for x in r.todos(r.dv) if all(x.property(p) is not None for p in ps)), None)
    c, s = acha("pag", "deFora", "energia"), acha("troca", "aberto", "vista", "subindo")
    r.v("achei a central e os Ajustes", c is not None and s is not None)
    papel = lambda: json.load(open(os.environ["CX_VAR"] + "/tema.json")).get("papel")
    estado = lambda: (c.property("pag"), s.property("aberto"))
    manda("faz inicio"); yield 1.5
    manda("faz central"); yield 2.5
    r.foto("1-central"); r.toca("Papel de parede"); yield 2.5
    r.v("o botao abre a pagina na central", estado() == ("papel", False), estado()); r.foto("2-papel")
    antes = papel(); n = next(x for x in ("Misty", "Peachy") if x != antes); x = r.item(n)
    if x: r.clica(x, .5, -2)      # a miniatura fica em cima do nome
    yield 3
    r.v("um toque troca o papel", papel() == n, (antes, papel())); r.v("e a pagina continua aberta", estado() == ("papel", False), estado()); r.foto("3-trocou")
    r.toca("arrow_back"); yield 1.5
    r.v("voltar cai na central", estado() == ("", False), estado())
    r.toca("Papel de parede"); yield 2; r.toca("Mais ajustes"); yield 3
    r.v("Mais ajustes abre os Ajustes no papel", s.property("aberto") and any("Cores tiradas do papel" in t for t in r.textos()), (estado(), r.textos()[-12:])); r.foto("4-mais-ajustes")
    manda("faz inicio"); yield 1.5
    manda("faz central tela"); yield 2.5
    r.toca("Ver todos"); yield 2
    r.v("Ver todos, na Tela, abre a mesma pagina", estado() == ("papel", False), estado())
    # todo "Mais ajustes" da central cai na parte certa, e nao na lista
    for pag, espera in (("som", "som"), ("wifi", "rede"), ("bt", "bluetooth"), ("tela", "tela"), ("dnd", "dnd")):
        manda("faz inicio"); yield 1.2
        manda("faz central " + pag); yield 1.8
        r.toca("Mais ajustes"); yield 2
        q = s.property("conteudo").property("pag"); r.v("Mais ajustes em " + pag, s.property("aberto") and q == espera, q)
