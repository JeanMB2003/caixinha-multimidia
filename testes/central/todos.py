"""Todos os botoes que cabem na central, tambem os que a pessoa adiciona no lapis: segurar cai na parte certa dos Ajustes, e voltar cai na central. Tela virtual, dados de mentira."""
import os, socket, threading


def manda(t):      # noutra linha: quem responde e a propria tela
    def f():
        s = socket.socket(socket.AF_UNIX); s.settimeout(5); s.connect(os.environ["XDG_RUNTIME_DIR"] + "/caixinha2.sock"); s.sendall(t.encode()); s.recv(200)
    threading.Thread(target=f, daemon=True).start()


L = {"wifi": ("Internet", "rede"), "bt": ("Bluetooth", "bluetooth"), "som": ("Som", "som"), "casa": ("Casa", "conexoes"), "cams": ("Câmeras", ""), "links": ("Links", "")}
R = {"dnd": ("Não perturbe", "dnd"), "noite": ("Modo noturno", "noturno"), "descanso": ("Descanso", "descanso"), "kronos": ("Assistente", None), "papel": ("Papel de parede", "papel"), "teclado": ("Teclado", "teclado"),
     "relogio": ("Relógio", None), "servidor": ("Monitor", None), "foto": ("Foto da tela", None)}      # None: nao tem parte nos Ajustes, segurar nao faz nada


def passos(r):
    from PySide6.QtCore import QEvent, Qt
    r.dv = r.win.contentItem()
    acha = lambda *ps: next((x for x in r.todos(r.dv) if all(x.property(p) is not None for p in ps)), None)
    s, c = acha("troca", "aberto", "vista", "subindo"), acha("pag", "deFora", "energia")
    botoes = lambda: {x.property("tipo"): x for x in r.todos(c) if x.property("tipo") and x.property("vivo") is True and x.isVisible()}
    def poe(chave, quais):      # pela mesma funcao do toque no lapis
        ed = next(x for x in r.todos(c) if hasattr(x, "troca") and x.property("cf") is not None)
        cf = ed.property("cf"); cf = cf.toVariant() if hasattr(cf, "toVariant") else cf
        for i in [i for i in cf[chave] if i not in quais]: ed.troca(chave, i)
        for i in [i for i in quais if i not in cf[chave]]: ed.troca(chave, i)
    feitos = set()
    for reds in (["dnd", "noite", "descanso", "kronos", "papel", "teclado", "relogio", "servidor"], ["foto", "teclado"]):
        manda("faz inicio"); yield 1.2
        manda("faz central editar"); yield 1.8
        poe("largos", list(L)); yield .4
        poe("redondos", reds); yield .8
        manda("faz inicio"); yield 1
        manda("faz central"); yield 1.8
        r.v("a central mostra o que foi adicionado", set(botoes()) == set(L) | set(reds), sorted(botoes())); r.foto("todos-%d" % len(reds))
        for i in [i for i in list(L) + reds if i not in feitos]:
            feitos.add(i); nome, espera = {**L, **R}[i]
            if not c.property("posta"): manda("faz central"); yield 1.5
            p = r.clica(botoes()[i], segura=True); yield .7
            r.dedo(QEvent.MouseButtonRelease, p, Qt.NoButton); yield 1.3
            q = s.property("conteudo").property("pag") if s.property("aberto") else None
            r.v("segurar " + nome, q == espera, q)
            if q is None: continue
            r.clica(next(x for x in r.todos(s) if x.property("text") == "arrow_back" and x.isVisible())); yield 1.3
            r.v("  e voltar cai na central", c.property("posta") and not c.property("pag") and not s.property("aberto"), s.property("conteudo").property("pag"))
    r.v("nenhum botao ficou de fora", feitos == set(L) | set(R), sorted(feitos))
