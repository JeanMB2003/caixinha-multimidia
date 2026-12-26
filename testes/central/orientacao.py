"""Os nomes da orientacao na tela: Horizontal, Vertical e (virado). Nunca paisagem, retrato, deitada ou em pe. Tela virtual, dados de mentira."""
import os, re, socket, threading

VELHOS = re.compile(r"paisagem|retrato|deitad|em pé", re.I)


def manda(t):
    def f():
        s = socket.socket(socket.AF_UNIX); s.settimeout(5); s.connect(os.environ["XDG_RUNTIME_DIR"] + "/caixinha2.sock"); s.sendall(t.encode()); s.recv(200)
    threading.Thread(target=f, daemon=True).start()


def passos(r):
    r.dv = r.win.contentItem()
    acha = lambda *ps: next((x for x in r.todos(r.dv) if all(x.property(p) is not None for p in ps)), None)
    s = acha("troca", "aberto", "vista", "subindo")
    limpo = lambda onde: r.v("sem nome antigo em " + onde, not [t for t in r.textos() if VELHOS.search(t)], [t for t in r.textos() if VELHOS.search(t)])
    manda("faz inicio"); yield 1.5
    manda("faz ajustes tela"); yield 3
    r.v("abriu Tela", s.property("conteudo").property("pag") == "tela"); r.foto("1-tela"); limpo("Tela")
    r.toca("Orientação"); yield 2
    tx = r.textos(); r.foto("2-orientacao")
    for q in ("Horizontal", "Vertical", "Horizontal (virado)", "Vertical (virado)"): r.v("tem " + q, q in tx)
    limpo("Orientação")
    manda("faz inicio"); yield 1.5
    manda("faz ajustes sistema"); yield 3
    r.v("Sistema diz vertical", any("720 × 1280, vertical" in t for t in r.textos()), [t for t in r.textos() if "1280" in t]); r.foto("3-sistema"); limpo("Sistema")
