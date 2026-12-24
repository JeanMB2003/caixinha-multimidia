"""A central e os Ajustes: "Papel de parede" abre a pagina inteira dele, e voltar cai na central. Vale tambem para "Ver todos" e "Mais ajustes". Tela virtual, dados de mentira."""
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
    pag = lambda: s.property("conteudo").property("pag") if s.property("aberto") else None
    central = lambda: (c.property("posta"), c.property("pag"), s.property("aberto")) == (True, "", False)
    volta = lambda: r.clica(next(x for x in r.todos(s) if x.property("text") == "arrow_back" and x.isVisible()))
    manda("faz inicio"); yield 1.5
    manda("faz central"); yield 2.5
    r.toca("Papel de parede"); yield 2.5
    r.v("o botao abre o papel de parede", pag() == "papel", pag()); r.foto("1-papel")
    tx = r.textos()
    for q in ("Cores tiradas do papel", "Letra da tela inicial", "Sua foto", "Papel animado"): r.v("tem " + q, any(q in t for t in tx))
    volta(); yield 1.8
    r.v("voltar cai na central", central(), (c.property("pag"), pag())); r.foto("2-voltou")
    r.toca("settings"); yield 2
    r.v("a engrenagem abre a lista", pag() == "", pag()); s.property("conteudo").vai("descanso"); yield 1.2
    volta(); yield 1; r.v("pela lista, voltar sobe uma pagina", pag() == "tela", pag())
    volta(); yield 1; r.v("e depois a lista", pag() == "", pag())
    volta(); yield 1.8; r.v("e da lista para a central", central(), (c.property("pag"), pag()))
    manda("faz inicio"); yield 1.2
    manda("faz ajustes papel"); yield 1.8
    volta(); yield 1; r.v("aberto de fora da central, voltar vai para a lista", pag() == "", pag())
    for p, espera, bot in (("tela", "papel", "Ver todos"), ("som", "som", 0), ("wifi", "rede", 0), ("bt", "bluetooth", 0), ("tela", "tela", 0), ("dnd", "dnd", 0)):
        manda("faz inicio"); yield 1.2
        manda("faz central " + p); yield 1.8
        r.toca(bot or "Mais ajustes"); yield 2
        r.v((bot or "Mais ajustes") + " em " + p, pag() == espera, pag())
        volta(); yield 1.6; r.v("  e volta para a central", central(), (c.property("pag"), pag()))
