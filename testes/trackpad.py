# Os passos do trackpad.sh. Entra dentro do duas_telas.py (que traz q, v, la, espera, foto e Mouse) e troca os passos dele
def dedos(l):
    """[(numero, estado, x, y)], em pontos da caixinha."""
    raiz, win = T["raiz"], T["win"]
    lib = ctypes.CDLL(C2 + "/dedo.so")

    def f():
        d = []
        for i, e, x, y in l:
            p = raiz.mapToScene(QPointF(x, y)); d += [i, e, p.x(), p.y()]
        lib.cx_dedos(ctypes.c_void_p(Shiboken.getCppPointer(win)[0]), len(l), (ctypes.c_double * len(d))(*d))
    la(f)


ITEM = """(n => { var a = null; function v(i) { if (i.objectName === n && i.visible) a = i; for (var k = 0; !a && k < i.children.length; k++) v(i.children[k]) } v(raiz.janelaDe('trackpad'));
 if (!a) return null; var p = a.mapToItem(raiz, 0, 0); return { x: p.x, y: p.y, w: a.width, h: a.height } })"""


SO_TK = (os.environ.get("PARTES") or "anda,app,teclado,aqui,pc,sai").split(",")      # uma parte por vez leva menos de um minuto


def passos():
    espera(lambda: T.get("raiz") and os.path.exists(f"{RUN}/entrada2.sock"), 60)
    time.sleep(4)
    X = q("raiz.width")
    m2 = espera(lambda: q("raiz.mons.length === 2 && raiz.mons[1]"))
    onde = lambda: q("({ x: ponteiro.x, y: ponteiro.y, la: raiz.segunda ? raiz.segunda.ponteiroItem.visible : false, ca: ponteiro.visible })")
    item = lambda n: q(f"{ITEM}('{n}')")

    # ---- abre pela gaveta, solto
    v("esta na gaveta", "trackpad" in q("cx.gaveta"), q("cx.gaveta"))
    q("raiz.gaveta = true"); time.sleep(.8); q("gavetaItem.abrir('trackpad')")
    v("abre pela gaveta, numa janela solta", bool(espera(lambda: q("raiz.ehSolta(raiz.uidDe('trackpad')) && !raiz.gaveta && raiz.janelaDe('trackpad') && raiz.janelaDe('trackpad').f === 1"), 10)), q("raiz.soltas"))
    p = espera(lambda: item("trackpad"), 10); time.sleep(1); foto("tk1-aberto")
    v("mostra a setinha", onde()["ca"], onde())
    cx, cy = p["x"] + p["w"] / 2, p["y"] + p["h"] / 2

    def risco(dx, dy, n=12, i=1, larga=True, x0=None, y0=None, pausa=.012):
        x0, y0 = x0 or cx - dx / 2, y0 or cy - dy / 2
        dedos([(i, 1, x0, y0)])
        for k in range(1, n + 1):
            time.sleep(pausa); dedos([(i, 2, x0 + dx * k / n, y0 + dy * k / n)])
        if larga:
            dedos([(i, 8, x0 + dx, y0 + dy)])
        time.sleep(.15)

    def toque(n=1, solto=.2):
        l = [(k + 1, cx + 70 * k, cy) for k in range(n)]
        dedos([(i, 1, x, y) for i, x, y in l]); time.sleep(.05); dedos([(i, 8, x, y) for i, x, y in l]); time.sleep(solto)

    def arrasta(dx, dy):
        """Toque, e logo o segundo toque que segura e anda. Devolve onde comecou e o tempo entre os toques: passou de 0,3 s, nao e toque duplo."""
        a = onde(); toque(solto=0); t = time.time(); dedos([(1, 1, cx, cy)]); t = time.time() - t
        for k in range(1, 13):
            time.sleep(.014); dedos([(1, 2, cx + dx * k / 12, cy + dy * k / 12)])
        ap = la(lambda: len(T["cx"].tkp.apertados)); dedos([(1, 8, cx + dx, cy + dy)]); time.sleep(.9)
        print("mede toque duplo:", round(t, 3), "s; botao preso:", ap, "; setinha:", a, onde(), flush=True)
        return a

    def leva(x, y):
        """Com o dedo, ate chegar no ponto, corrigindo pelo lugar da setinha como a pessoa faz."""
        for _ in range(60):
            o = onde(); dx, dy = x - o["x"], y - o["y"]
            if abs(dx) < 3 and abs(dy) < 3:
                break
            f = lambda d: max(-240, min(240, d / 2.2)) if abs(d) > 40 else d / 1.25
            ex, ey = f(dx), max(-p["h"] * .4, min(p["h"] * .4, f(dy))); r = max(abs(ex), abs(ey))
            t = 1 if r >= 1 else 1 / max(r, .01)
            # sai 6 pontos de lado antes de valer: anda isso e volta, para o toque curtinho tambem contar
            i = 3; s = 7 if ex >= 0 else -7
            dedos([(i, 1, cx - ex / 2, cy - ey / 2)]); time.sleep(.012); dedos([(i, 2, cx - ex / 2 + s, cy - ey / 2)]); time.sleep(.05); dedos([(i, 2, cx - ex / 2, cy - ey / 2)])
            for k in range(1, 13):
                time.sleep(.014); dedos([(i, 2, cx - ex / 2 + ex * k / 12, cy - ey / 2 + ey * k / 12)])
            dedos([(i, 8, cx + ex / 2, cy + ey / 2)]); time.sleep(.05)
        time.sleep(.35)
        return onde()

    # ---- anda e atravessa
    if "anda" in SO_TK:
        a = onde(); risco(120, 0, 24); b = onde()
        v("o dedo anda a setinha so de lado", b["x"] - a["x"] > 60 and abs(b["y"] - a["y"]) < 1, (a, b))
        a = onde(); risco(-120, 0, 5, pausa=.008); b = onde(); r1 = a["x"] - b["x"]
        a = onde(); risco(-120, 0, 60, pausa=.02); b = onde(); r2 = a["x"] - b["x"]
        v("rapido anda mais do que devagar", r1 > r2 * 1.2 > 0, (r1, r2))
        o = leva(X + 500, 300); v("atravessa para o LG", o["la"] and not o["ca"] and abs(o["x"] - X - 500) < 4, o); foto("tk2-no-lg")
        for _ in range(9):
            risco(260, 0, 6)
        o = onde(); v("para na borda do LG", o["x"] <= X + m2["w"] and o["x"] > X + m2["w"] - 4 and o["la"], (o, m2))

    # ---- num app de la
    if "app" in SO_TK or "teclado" in SO_TK:
        q("raiz.abreLa('chromium')")
        u = espera(lambda: q("raiz.ehSolta(raiz.uidDe('chromium')) && raiz.janelaDe('chromium') && raiz.uidDe('chromium')"), 50); time.sleep(3)

        def app():
            t = q(f"raiz.tops[{u}].toplevel.title") or ""
            return json.loads(t[:t.rindex("}") + 1]) if "}" in t else {}
        espera(lambda: app().get("w"), 20); g = q(f"raiz.soltas[{u}]"); v("o app esta no LG", g["x"] >= X, g)
    if "app" in SO_TK:
        o = leva(g["x"] + 300, g["y"] + 450); toque(); time.sleep(.7); c = app()
        v("toque curto clica no app do LG", c.get("c") and abs(c["c"][0] - (o["x"] - g["x"])) <= 2 and c["b"] == 0, (c, o, g))
        toque(2); time.sleep(1); v("toque com dois dedos: botao direito", app()["b"] == 2 and q("listaPops.count") > 0, app()); foto("tk3-direito")
        toque(); espera(lambda: not q("listaPops.count"), 4); v("e um toque fora fecha o menu", q("listaPops.count") == 0)
        time.sleep(.5); r0 = app()

        def dois(dy, n=14):
            l = lambda e, k: [(1, e, cx - 40, cy - dy / 2 + dy * k / n), (2, e, cx + 40, cy - dy / 2 + dy * k / n)]
            dedos(l(1, 0))
            for k in range(1, n + 1):
                time.sleep(.016); dedos(l(2, k))
            dedos(l(8, n)); t, r = time.time(), None
            while time.time() < t + 12:      # o app desenha por software: le so depois que a pagina parou
                time.sleep(1.2); d = app()
                if r == (d["r"], d["y"]):
                    break
                r = (d["r"], d["y"])
            print("mede rolar:", dy, "-> rodas e altura", r, "em", round(time.time() - t, 1), "s", flush=True)
        dois(-140); r1 = app(); v("dois dedos para cima descem a pagina", r1["r"] > r0["r"] and r1["y"] > 60, (r0, r1)); foto("tk4-rolou")
        dois(140); r2 = app(); v("e para baixo sobem", r2["y"] < r1["y"], (r1, r2)); v("rolar nao anda nem clica", r2["c"] == r0["c"] and abs(onde()["x"] - o["x"]) < 6, (r0, r2))
        a = arrasta(96, 0); b, s = onde(), app()
        v("toque duplo e segura arrasta no app", abs(s["c"][0] - (a["x"] - g["x"])) <= 2 and abs(s["a"][0] - (b["x"] - g["x"])) <= 2 and s["a"][0] - s["c"][0] > 50, (a, b, s))
        e = item("trackpadEsquerdo"); d = item("trackpadDireito"); ex, ey = e["x"] + 60, e["y"] + 30
        dedos([(1, 1, ex, ey)]); time.sleep(.1); a = onde(); dedos([(1, 4, ex, ey), (2, 1, cx, cy)])
        for k in range(1, 13):
            time.sleep(.014); dedos([(1, 4, ex, ey), (2, 2, cx - 8 * k, cy)])
        dedos([(1, 4, ex, ey), (2, 8, cx - 96, cy)]); time.sleep(.1); dedos([(1, 8, ex, ey)]); time.sleep(.8); b, s = onde(), app()
        v("botao esquerdo preso e o outro dedo anda: arrasta", s["c"][0] - s["a"][0] > 50 and abs(s["a"][0] - (b["x"] - g["x"])) <= 2, (a, b, s))
        dedos([(1, 1, d["x"] + 60, d["y"] + 30)]); time.sleep(.1); dedos([(1, 8, d["x"] + 60, d["y"] + 30)]); time.sleep(1); v("botao direito de baixo", app()["b"] == 2 and q("listaPops.count") > 0, app()); toque(); time.sleep(1)

    # ---- a janela de la, pelo titulo
    if "app" in SO_TK:
        leva(g["x"] + 250, g["y"] + 23); arrasta(96, 0); g2 = q(f"raiz.soltas[{u}]"); v("arrasta a janela de la", g2["x"] > g["x"] + 50, (g, g2)); g = g2

    # ---- teclado da Caixinha escrevendo la
    if "teclado" in SO_TK:
        leva(g["x"] + 200, g["y"] + topo(g) + 140); toque(); time.sleep(.4); s0 = q("raiz.soltas[raiz.uidDe('trackpad')]")
        q("raiz.teclado = true"); time.sleep(1); s1 = q("raiz.soltas[raiz.uidDe('trackpad')]"); foto("tk5-teclado")
        v("o teclado sobe e o trackpad sai de baixo", s1["y"] + s1["h"] <= q("tecladoItem.y") and s1["y"] >= 0, (s0, s1, q("tecladoItem.y")))
        q("raiz.tecla('o')"); q("raiz.tecla('i')"); time.sleep(.8); v("e digita no app do LG", app().get("t") == "oi", app())
        q("raiz.teclado = false"); time.sleep(1); v("depois volta ao lugar", q("raiz.soltas[raiz.uidDe('trackpad')]")["y"] == s0["y"], s0)

    # ---- na horizontal o teclado toma metade da tela (GIRO=0)
    if "deitada" in SO_TK:
        v("Caixinha na horizontal", X > q("raiz.height")); leva(300, 150)
        q("raiz.teclado = true"); time.sleep(1); s1 = q("raiz.soltas[raiz.uidDe('trackpad')]"); foto("tk8-deitada-teclado"); p2 = item("trackpad")
        v("o quadro ainda cabe, e nao fica por baixo", s1["y"] >= 0 and p2["h"] > 90 and p2["y"] + p2["h"] <= q("tecladoItem.y"), (s1, p2))
        cy = p2["y"] + p2["h"] / 2; a = onde(); risco(120, 0); v("e a setinha anda", onde()["x"] > a["x"] + 60, (a, onde())); q("raiz.teclado = false"); time.sleep(.8)

    # ---- na propria Caixinha
    if "aqui" in SO_TK:
        q("raiz.abreSolto('relogio')"); espera(lambda: q("raiz.ehSolta(raiz.uidDe('relogio'))"), 10); time.sleep(1.2)
        q("raiz.mexeSolta(raiz.uidDe('relogio'), { x: 60, y: 60, w: 600, h: 1000 })"); time.sleep(.8)
        antes = q("raiz.a"); toque(); time.sleep(.4)
        v("o trackpad fica por cima, e o toque nele nao cai no que esta atras", q("raiz.janelaDe('trackpad').z > raiz.janelaDe('relogio').z") and q("raiz.ehSolta(raiz.uidDe('relogio'))") and q("raiz.a") == antes); foto("tk6-por-cima")
        leva(200, 83); arrasta(0, 60); r = q("raiz.soltas[raiz.uidDe('relogio')]"); v("arrasta uma janela daqui tambem", r["y"] > 90, r)
        dedo_ = lambda x, y: (dedos([(5, 1, x, y)]), time.sleep(.06), dedos([(5, 8, x, y)]), time.sleep(.9))
        dedo_(r["x"] + r["w"] / 2, r["y"] + 14); c = q("(c => [c.cx + 344.5, c.cy + 110])(raiz.menuJan.children[1])"); foto("tk7-pilula-com-o-dedo"); dedo_(*c); v("fora dele, o dedo continua dedo: fecha a outra janela", not q("raiz.visivel('relogio')"))

    # ---- junto com o mouse do PC
    if "pc" in SO_TK:
        M = Mouse(); M.m("e direita 0.5"); time.sleep(.2); risco(-260, 0, 6); risco(-260, 0, 6); M.m("p"); M.s.settimeout(.5)
        r = M.s.recv(200); v("o dedo na borda nao devolve o mouse para o PC", r == b"p\n", r)
        M.m("m 50 0"); time.sleep(.2); a = onde(); risco(80, 0); v("mouse do PC e dedo andam a mesma setinha", onde()["x"] > a["x"] > 20, (a, onde())); M.m("s"); time.sleep(.2)

    # ---- tela cheia, e o monitor que sai
    if "sai" in SO_TK:
        q("raiz.poe(raiz.uidDe('trackpad'), 'cheia')"); time.sleep(1.2); p2 = item("trackpad"); v("em tela cheia o quadro cresce", p2["h"] > p["h"] * 1.6, (p, p2)); foto("tk7-cheia")
        q("raiz.solta(raiz.uidDe('trackpad'))"); time.sleep(1.2); p = item("trackpad"); cx, cy = p["x"] + p["w"] / 2, p["y"] + p["h"] / 2
        leva(X + 300, 200); v("no LG antes de ele sair", onde()["la"])
        la(lambda: T["cx"].segunda.fecha()); time.sleep(1.2); o = onde(); v("o LG saiu: a setinha volta para a Caixinha", o["ca"] and o["x"] < X, o)
        a = onde(); risco(-120, 0); b = onde(); v("e continua andando aqui", b["x"] < a["x"] - 60 and b["ca"], (a, b))
        dedos([(1, 1, cx, cy)]); time.sleep(.02); dedos([(1, 8, cx, cy)]); time.sleep(.05); dedos([(1, 1, cx, cy)]); time.sleep(.25)
        q("raiz.minimiza(raiz.uidDe('trackpad'))"); time.sleep(.9); v("guardar no meio do arrasto solta o botao", not la(lambda: len(T["cx"].tkp.apertados))); dedos([(1, 8, cx, cy)])
        q("raiz.abre('trackpad', 'cheia', 0, 0)"); time.sleep(1); v("reabrir volta solto", q("raiz.ehSolta(raiz.uidDe('trackpad'))"))
