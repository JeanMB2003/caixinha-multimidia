"""Segurar uma bola (ou um botao comprido) da central abre os Ajustes ja na parte dela, e voltar cai na central. Tela virtual, dados de mentira."""
import os, socket, threading


def manda(t):      # noutra linha: quem responde e a propria tela
    def f():
        s = socket.socket(socket.AF_UNIX); s.settimeout(5); s.connect(os.environ["XDG_RUNTIME_DIR"] + "/caixinha2.sock"); s.sendall(t.encode()); s.recv(200)
    threading.Thread(target=f, daemon=True).start()


def passos(r):
    from PySide6.QtCore import QEvent, Qt
    r.dv = r.win.contentItem()
    acha = lambda *ps: next(x for x in r.todos(r.dv) if all(x.property(p) is not None for p in ps))
    s, c = acha("troca", "aberto", "vista", "subindo"), acha("pag", "deFora", "energia")
    for nome, espera in (("Papel de parede", "papel"), ("Não perturbe", "dnd"), ("Modo noturno", "noturno"), ("Descanso", "descanso"), ("Bluetooth", "bluetooth")):
        manda("faz inicio"); yield 1.2
        manda("faz central"); yield 1.8
        x = r.item(nome)
        if not x: continue
        p = r.clica(x, segura=True); yield .8
        r.dedo(QEvent.MouseButtonRelease, p, Qt.NoButton); yield 1.8
        q = s.property("conteudo").property("pag"); r.v("segurar " + nome, s.property("aberto") and q == espera, (s.property("aberto"), q))
        r.clica(next(x for x in r.todos(s) if x.property("text") == "arrow_back" and x.isVisible())); yield 1.6
        r.v("  e voltar cai na central", c.property("posta") and not c.property("pag") and not s.property("aberto"), s.property("conteudo").property("pag"))
    r.foto("bolas")
