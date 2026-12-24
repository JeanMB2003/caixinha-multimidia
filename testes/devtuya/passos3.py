"""O resto: tomada que mede, cortina, outro, camera com imagem, teclado aberto, troca com varias teclas, sugestao de troca e motor caido."""
import os
from PySide6.QtCore import QPointF
from nucleo import frigate
M = os.environ["CXM"]
def passos(r):
    yield 2
    r.foto("40-lista"); r.tem("Falta dar nome"); r.tem("Outros")
    r.toca("Cafeteira"); yield 1
    r.tela("ap"); r.tem("Toque para desligar"); r.tem("842 W"); r.foto("41-tomada"); r.toca("Ligada"); yield .8
    r.v("tomada desliga", r.ap("id-tomada-0001")[1]["1"] is False); r.tem("Toque para ligar"); r.toca("arrow_back"); yield .5
    r.toca("Cortina da sala"); yield .8
    r.tela("tipo"); r.tem("Inverter o sentido"); r.foto("42-cortina-nova"); r.toca("Guardar"); yield .8
    r.toca("arrow_back") if r.dv.property("tela") != "lista" else None; yield .4
    r.toca("Cortina da sala"); yield .8
    r.tela("ap"); r.foto("43-cortina"); r.toca("Abrir"); yield .6
    r.v("cortina abre", r.ap("id-cortina-001")[1]["1"] == "open", r.ap("id-cortina-001")[1]); r.toca("arrow_back"); yield .5
    r.toca("Sensor da caixa"); yield 1
    r.tela("tipo"); r.foto("44-sensor-novo"); r.toca("Guardar"); yield .8
    r.tela("ap"); r.tem("Desligado"); r.tem("25"); r.tem("Quintal"); r.foto("44-sensor"); r.toca("arrow_back"); yield .5
    r.toca("Irrigador"); yield .8
    r.tela("ap"); r.foto("44-outro"); r.toca("arrow_back"); yield .5
    cx = frigate.Cameras._ouvintes[0].__self__      # imagem de mentira: um nome que nao existe em lugar nenhum
    cx._cams = [{"id": "prova_sem_imagem", "nome": "Rua", "move": False}]; cx.camerasMudou.emit()
    r.toca("Câmera da rua"); yield 2.5
    r.tela("cam"); r.foto("45-camera-imagem"); r.toca("Nova"); yield .8
    r.foto("46-posicao-imagem"); c = [x for x in r.vistos() if x.property("maximo") is not None and x.property("dica") is not None]
    if c: r.clica(c[0]); r.teclado(); yield 1.2
    r.foto("47-teclado-posicao")
    if c: y = c[0].mapToItem(r.dv, QPointF(0, 0)).y(); r.v("campo aparece com o teclado", 60 < y and y + c[0].height() <= r.dv.property("limite") - 60, (y, r.dv.property("limite")))
    r.toca("arrow_back"); yield .6
    r.toca("arrow_back"); yield .5
    cx._cams = []; cx.camerasMudou.emit()
    r.toca("Câmera da rua"); yield 1.5
    r.toca("Nova"); yield .7
    r.toca("Usar uma que já está na câmera"); yield .6
    r.toca("7"); yield .4
    r.toca("Usar esta"); yield .5
    r.foto("49-apagar-sem-nome"); antes = len(r.ap("id-camera-0001")[0]); r.toca("Apagar a número 7 da câmera"); yield .5
    r.v("apagar pede o segundo toque", len(r.ap("id-camera-0001")[0]) == antes); r.toca("Apagar a número 7 da câmera"); yield 2.5
    n = [d["178"] for d in r.ap("id-camera-0001")[0][antes:] if "178" in d]; r.v("apaga a que nao tem nome", len(n) == 1 and '7' in n[0], n); r.tela("cam")
    r.toca("arrow_back"); yield .5
    r.toca("Interruptor de trás"); yield .8
    r.toca("settings"); yield .6
    r.toca("Lavanderia"); yield .6
    c = [x for x in r.vistos() if x.property("maximo") is not None and x.property("dica") is not None]
    if c: r.clica(c[0]); r.teclado(); yield 1.2
    r.foto("48-teclado-folha"); r.toca("close"); yield .5
    for n in ("novos", "escaneou"): open(f"{M}/{n}", "w").close()
    r.ap("id-inter-tres1", "aparece"); r.toca("Substituir por outro"); yield .7
    r.escreve(0, "certo123"); r.toca("Mostrar o QR"); yield 3.5
    r.tela("escolhe"); r.toca("Continuar"); yield 2
    r.tela("confere"); r.tem("Qual tecla nova acende cada luz?"); r.foto("50-confere-teclas"); r.toca("Tecla 1", 1); yield .5
    r.tem("Duas luzes na mesma tecla"); r.foto("51-confere-repete"); r.toca("Tecla 2", 1); yield .4
    r.toca("Trocar"); yield 1.5
    r.tela("trocado"); r.foto("52-trocado-teclas"); r.toca("Concluir"); yield .8
    r.tela("lista"); r.ap("id-lampada-001", "some"); r.ap("id-lampada-002", "aparece", produto="keytg5kq8gvkv9dh"); yield 5
    r.tem("apareceu um parecido"); r.foto("53-sugestao")
    open(M + "/morre", "w").close(); yield 2
    r.tela("parou"); r.foto("54-parou")
