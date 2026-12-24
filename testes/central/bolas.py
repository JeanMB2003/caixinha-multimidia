"""Segurar uma bola (ou um botao comprido) da central abre os Ajustes ja na parte dela, e nao na lista. Tela virtual, dados de mentira."""
import os, socket, threading


def manda(t):      # noutra linha: quem responde e a propria tela
    def f():
        s = socket.socket(socket.AF_UNIX); s.settimeout(5); s.connect(os.environ["XDG_RUNTIME_DIR"] + "/caixinha2.sock"); s.sendall(t.encode()); s.recv(200)
    threading.Thread(target=f, daemon=True).start()


def passos(r):
    from PySide6.QtCore import QEvent, Qt
    r.dv = r.win.contentItem()
    acha = lambda *ps: next(x for x in r.todos(r.dv) if all(x.property(p) is not None for p in ps))
    s = acha("troca", "aberto", "vista", "subindo")
    for nome, espera in (("Papel de parede", "papel"), ("Não perturbe", "dnd"), ("Modo noturno", "tela"), ("Descanso", "descanso"), ("Bluetooth", "bluetooth")):
        manda("faz inicio"); yield 1.2
        manda("faz central"); yield 1.8
        x = r.item(nome)
        if not x: continue
        p = r.clica(x, segura=True); yield .8
        r.dedo(QEvent.MouseButtonRelease, p, Qt.NoButton); yield 1.8
        q = s.property("conteudo").property("pag"); r.v("segurar " + nome, s.property("aberto") and q == espera, (s.property("aberto"), q))
    r.foto("bolas")
