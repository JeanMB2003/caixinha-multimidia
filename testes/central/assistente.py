"""App Assistente de voz: cada caminho que antes caia em "Quíron e voz" nos Ajustes agora abre o app na parte certa. Tela virtual, voz e servico de mentira.
uso: PROXMOX=... testes/central/leva.sh pasta-das-fotos assistente.py|assistente_abas.py [1280x720]      (duas partes: cada tela virtual vive 90 s)"""
import gc, json, os, socket, sys, threading

APP = "devquiron"
MARCA = lambda x: x.property("deCentral") is not None and x.property("sub") is not None
S = os.environ.get("QUIRON_SOQUETE", "")
ESTADO = {"pecas": dict.fromkeys(("ouvir", "entender", "pensar", "tela", "falar", "luzes"), True), "quem": {"nome": "", "jeito": "", "faz": "", "regras": ""}, "tropecos": [],
          "pedidos": [{"id": 1, "fase": "pronto", "texto": "quanto tempo cozinha um ovo?", "resposta": "Uns sete minutos.", "feito": [], "origem": "app"}]}


def manda(t):      # noutra linha: quem responde e a propria tela
    def f():
        s = socket.socket(socket.AF_UNIX); s.settimeout(5); s.connect(os.environ["XDG_RUNTIME_DIR"] + "/caixinha2.sock"); s.sendall(t.encode()); s.recv(200)
    threading.Thread(target=f, daemon=True).start()


class Servico:
    """O assistente de mentira: manda o estado a quem liga. para() derruba, como se ele tivesse caido."""
    def __init__(s):
        s.l = []; s.s = socket.socket(socket.AF_UNIX)
        if os.path.exists(S): os.remove(S)
        s.s.bind(S); s.s.listen(4); threading.Thread(target=s.aceita, daemon=True).start()

    def aceita(s):
        while True:
            try: c, _ = s.s.accept()
            except OSError: return
            s.l.append(c); c.sendall((json.dumps({"estado": ESTADO}) + "\n").encode())

    def para(s):
        os.remove(S); s.s.close()
        for c in s.l:
            try: c.shutdown(socket.SHUT_RDWR)
            except OSError: pass


def voz(**k):
    """O programa de voz de mentira: poe a palavra em uso como se ele tivesse respondido."""
    from som import saidas
    from ajustes.voz import E, Voz
    v = next(x for x in gc.get_objects() if type(x) is Voz); e = voz.e
    if type(v.ha) is not voz.tipo:      # sem o programa de verdade, a tela apaga o que sabe a cada tentativa: aqui o que vale e o de mentira
        voz.tipo = type("VozFalsa", (type(v.ha),), {"estados": property(lambda _: e, lambda _, x: None), "servico": lambda *a, **k: None}); v.ha.__class__ = voz.tipo
    ops = ["no_wake_word", "Custom - OWW - Hey Quíron", "Built-in - MWW - Okay Nabu", "Built-in - MWW - Hey Jarvis"]
    e[saidas.MUDO] = {"state": "off", "attributes": {}}
    e[E["palavra1"]] = {"state": k.get("p1", ops[1]), "attributes": {"options": ops}}; e[E["palavra2"]] = {"state": k.get("p2", ops[0]), "attributes": {"options": ops}}
    e[E["sens1"]] = {"state": ".7", "attributes": {}}; e[E["fim"]] = {"state": "default", "attributes": {"options": ["aggressive", "default", "relaxed"]}}; e[E["pensa"]] = {"state": "on", "attributes": {}}
    next(x for x in gc.get_objects() if type(x).__module__ == "widgets.central" and hasattr(x, "vozMudou")).vozMudou.emit()


voz.e, voz.tipo = {}, None


def partes(r):
    """O que as duas partes usam: o app, a raiz da tela, os Ajustes soltos, a central e as conferencias."""
    app = r.dv; raiz = r.win.contentItem()
    acha = lambda *ps: next((x for x in r.todos(raiz) if all(x.property(p) is not None for p in ps)), None)
    s, c = acha("troca", "aberto", "vista", "subindo"), acha("pag", "deFora", "energia")
    onde = lambda: (app.isVisible(), app.property("pagina"), app.property("sub"), s.property("aberto"), c.property("posta"))
    certo = lambda n, sub: r.v(n, onde() == (True, "ajustes", sub, False, False), onde())
    volta = lambda: r.clica(next(x for x in r.vistos() if x.property("text") == "arrow_back"))
    return app, raiz, s, c, onde, certo, volta


def caminhos(r):
    from PySide6.QtCore import QEvent, Qt
    app, raiz, s, c, onde, certo, volta = partes(r); voz(); yield 1
    # 1. de fora e por voz: o endereco antigo continua valendo, com o servico parado
    for v, sub in (("voz", ""), ("palavra", "palavra"), ("pessoas", "pessoas"), ("cadastro", "pessoas")):
        manda("faz inicio"); yield 1
        manda("faz ajustes " + v); yield 2
        certo("de fora: ajustes " + v, sub)
        if v == "voz": r.tem("O assistente está fora do ar"); r.tem("Assistente ouvindo"); r.tem("Diga “Hey Quíron”"); r.foto("fora-ajustes")
        else: r.foto("parte-" + v); volta(); yield .7; certo("  e voltar cai em Ajustes do app", "")
    r.toca("Conversa"); yield .8; r.tem("O assistente está fora do ar"); r.foto("fora-conversa")
    manda("faz inicio"); yield 1
    manda("faz ajustes mic"); yield 2
    r.v("ajustes mic continua nos Ajustes", s.property("aberto") and s.property("conteudo").property("pag") == "mic", onde())
    # 2. busca dos Ajustes
    for q, t, sub in (("palavra", "Palavra e voz", "palavra"), ("cadastrar", "Pessoas", "pessoas"), ("escuta", "Assistente de voz", "")):
        manda("faz inicio"); yield 1
        manda("faz ajustes"); yield 1.8
        r.dv = s
        r.v("na lista, so a linha do assistente", not {"Quíron e voz", "Palavra e voz"} & set(r.textos()) and {"Microfone", "Assistente de voz"} <= set(r.textos()), r.textos())
        campo = next(x for x in r.vistos() if x.property("dica") == "Buscar nos ajustes"); campo.setProperty("texto", q); yield 1
        if sub == "palavra": r.foto("busca")
        r.toca(t); yield 2; r.dv = app
        r.v("busca: " + q, s.property("aberto") and s.property("conteudo").property("pag") == (sub or "voz"), s.property("conteudo").property("pag"))
    # 3. segurar a bola, e a volta para a central
    manda("faz inicio"); yield 1
    manda("faz central editar"); yield 1.8
    ed = next(x for x in r.todos(c) if hasattr(x, "troca") and x.property("cf") is not None); cf = ed.property("cf"); cf = cf.toVariant() if hasattr(cf, "toVariant") else cf
    if "kronos" not in cf["redondos"]: ed.troca("redondos", cf["redondos"][-1]); ed.troca("redondos", "kronos")
    manda("faz inicio"); yield 1
    manda("faz central"); yield 1.8
    r.dv = raiz; r.foto("central"); p = r.clica(r.item("Assistente"), segura=True); yield .8
    r.dedo(QEvent.MouseButtonRelease, p, Qt.NoButton); yield 1.8
    r.dv = app; certo("segurar a bola", ""); r.foto("da-central")
    r.toca("Palavra e voz"); yield 1; certo("  entra na parte", "palavra"); volta(); yield .8; certo("  volta para Ajustes", "")
    volta(); yield 1.5; r.v("  e dali volta para a central", c.property("posta"), onde())
    # 4. abrir pelo nome
    for n in ("quiron", "Quíron", "assistente de voz", "Assistente", "devquiron"):
        manda("faz inicio"); yield 1
        manda("faz abrir " + n); yield 1.6
        r.v("abrir " + n, app.isVisible() and not c.property("posta"), onde())


def abas(r):
    app, raiz, s, c, onde, certo, volta = partes(r); voz(); yield 1
    # 5. com o servico de pe: as quatro abas
    sv = Servico(); yield 4.5
    for t, f in (("Conversa", "conversa"), ("Quem é", "quem"), ("Como está", "estado"), ("Ajustes", "ajustes")):
        r.toca(t); yield 1; r.v("aba " + t, app.property("pagina") == f, onde()); r.v("  titulo", "Assistente de voz" in r.textos() and any(x.startswith("Quíron · ") for x in r.textos()), r.textos()); r.foto("aba-" + f)
    r.v("ele de pe: sem aviso de fora do ar", "O assistente está fora do ar" not in r.textos())
    r.toca("Microfone"); yield 1; certo("Microfone, a mesma pagina", "mic"); r.foto("parte-mic"); volta(); yield .6
    r.toca("Pessoas"); yield 1; r.toca("Cadastrar pessoa"); yield 1; r.foto("pessoa-nova"); volta(); yield .6
    # 6. outra palavra: os textos acompanham
    voz(p1="Built-in - MWW - Okay Nabu", p2="Built-in - MWW - Hey Jarvis"); yield .8
    r.v("palavra em uso", any(x.startswith("Okay Nabu e Hey Jarvis") for x in r.textos()) and "Diga “Okay Nabu”" in r.textos(), r.textos())
    r.toca("Palavra e voz"); yield 1; r.toca("Palavra"); yield 1; r.foto("escolhe-palavra"); r.clica(next(x for x in r.vistos() if x.property("text") == "close")); yield .6; volta(); yield .6
    voz(p1="no_wake_word"); yield .6; r.tem("Não acorda pelo nome"); voz(); yield .4
    # 7. ele cai com os Ajustes abertos: continuam ali
    sv.para(); yield 1.5
    certo("caiu: Ajustes continua aberto", ""); r.tem("O assistente está fora do ar")


passos = abas if "_abas" in sys.argv[1] else caminhos
