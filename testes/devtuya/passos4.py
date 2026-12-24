"""Sair no meio: com a seta da camera apertada, com um painel aberto, e fechando o app com ele aberto."""
from PySide6.QtCore import QEvent, QPointF, Qt
def passos(r):
    yield 2
    r.toca("Câmera da rua"); yield 4
    x = r.item("keyboard_arrow_left"); p = r.clica(x, segura=True); yield .8
    n = r.ap("id-camera-0001")[0]; r.v("esta girando", any("119" in d for d in n) and n[-1] != {"116": True}, n[-2:])
    r.dv.setProperty("pagina", "lista"); yield 1
    r.tela("lista"); n = r.ap("id-camera-0001")[0]; r.v("sair segurando a seta manda parar", n[-1] == {"116": True}, n[-2:])
    r.dedo(QEvent.MouseButtonRelease, p, Qt.NoButton); yield .4
    r.toca("Interruptor de trás"); yield .8
    r.toca("settings"); yield .6
    r.toca("Lavanderia"); yield .8
    r.tem("O que esta tecla liga"); r.dv.setProperty("pagina", "lista"); yield .8
    r.tela("lista"); t = r.textos(); r.v("o painel some junto com a tela", "O que esta tecla liga" not in t, t)
    r.toca("Garagem"); yield .8
    r.tela("ap"); r.toca("settings"); yield .6
    r.toca("Nome, cômodo e jeitos de falar"); yield .8
    r.tem("Outros jeitos de falar"); r.foto("60-painel"); dona = r.dv.parentItem()      # o Loader da janela do app
    fonte = dona.property("source"); r.v("a janela e um Loader", fonte is not None, dona)
    if fonte is not None:
        dona.setProperty("active", False); yield 1.5
        r.v("fechou com o painel aberto", dona.property("item") is None, dona.property("item"))
