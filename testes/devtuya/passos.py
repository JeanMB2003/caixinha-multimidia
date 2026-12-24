import os
from PySide6.QtCore import QEvent, Qt
def passos(r):
    yield 4
    r.foto("01-lista"); r.tela("lista"); r.tem("Interruptores"); r.tem("Lâmpadas e tomadas"); r.tem("Câmeras")
    r.toca("Lavanderia"); yield 1
    r.v("tecla liga da lista", r.ap("id-interruptor-1")[1]["2"] is True); r.foto("02-lista-ligada")
    r.toca("Interruptor de trás"); yield 1.2
    r.tela("ap"); r.foto("03-interruptor"); r.tem("Luz de fundo das teclas")
    r.toca("Lavanderia"); yield .8
    r.v("quadro grande apaga", r.ap("id-interruptor-1")[1]["2"] is False)
    r.toca("settings"); yield .8
    r.tela("ajustes"); r.foto("04-ajustes")
    r.ap("id-interruptor-1", "mexe", m={"3": True}); yield .8
    r.tem("você apertou"); r.foto("05-apertou")
    r.toca("Churrasqueira"); yield .8
    r.foto("06-folha-tecla"); r.toca("Guardar"); yield .8
    r.toca("Nome do aparelho"); yield .8
    r.foto("07-folha-nome"); r.escreve(0, "Interruptor do fundo"); r.toca("Guardar"); yield .8
    r.tem("Interruptor do fundo")
    r.toca("Está com o tipo errado"); yield .8
    r.tela("tipo"); r.foto("08-tipo"); r.toca("Trocar"); yield .8
    r.foto("09-folha-tipo"); r.toca("Interruptor"); yield .6
    r.toca("arrow_back"); yield .5
    r.tela("ajustes"); r.toca("arrow_back"); yield .5
    r.tela("ap"); r.toca("arrow_back"); yield .5
    r.toca("Lâmpada do quarto"); yield 1
    r.tela("ap"); r.foto("10-lampada"); r.toca("Acender"); yield .8
    r.v("lampada acende", r.ap("id-lampada-001")[1]["20"] is True); r.foto("11-lampada-acesa")
    r.toca("arrow_back"); yield .5
    r.toca("Abajur não está respondendo"); yield .8
    r.tela("ap"); r.tem("O que fazer"); r.foto("12-fora"); r.toca("arrow_back"); yield .5
    r.toca("Câmera da rua"); yield 5
    r.tela("cam"); r.foto("13-camera"); r.tem("Respondendo · Rua")
    r.toca("Sirene"); yield .5
    r.v("sirene pede o segundo toque", r.ap("id-camera-0001")[1]["159"] is False); r.tem("Toque de novo"); r.foto("14-sirene")
    r.toca("Holofote"); yield .8
    r.v("holofote no primeiro toque", r.ap("id-camera-0001")[1]["138"] is True)
    x = r.item("keyboard_arrow_left")
    if x:
        p = r.clica(x, segura=True); yield .6
        n = [d for d in r.ap("id-camera-0001")[0] if "119" in d]; r.v("gira", bool(n) and n[-1]["119"] == "7", n)
        r.dedo(QEvent.MouseButtonRelease, p, Qt.NoButton); yield .8
        r.v("para ao soltar", r.ap("id-camera-0001")[0][-1] == {"116": True}, r.ap("id-camera-0001")[0][-2:])
    r.toca("Portão"); yield 1
    r.v("vai para a posicao", any("178" in d and '"mpId":"1"' in d["178"] for d in r.ap("id-camera-0001")[0]))
    for i, t in enumerate(("Imagem", "Alertas", "Volume da sirene")):
        r.toca(t); yield .8
        r.foto(f"15-folha-{i}"); r.toca("close"); yield .5
    r.toca("Editar"); yield .4
    r.foto("16-editar"); r.toca("Carro"); yield .8
    r.tela("posicao"); r.tem("É o lugar certo?"); r.foto("17-posicao"); r.toca("arrow_back"); yield .6
    r.toca("Nova"); yield .8
    r.tela("posicao"); r.foto("18-nova"); r.toca("Usar uma que já está na câmera"); yield .8
    r.foto("19-numeros"); r.toca("close"); yield .5
    r.toca("arrow_back"); yield .5
    r.toca("arrow_back"); yield .5
    r.tela("lista")
