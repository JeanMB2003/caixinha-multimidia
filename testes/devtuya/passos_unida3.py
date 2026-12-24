"""O que era do app antigo, agora dentro da Casa: interruptor, lampada, fora do ar, camera por inteiro, sair no meio, teclado, trocar com varias teclas e aparelho parecido."""
import os
from PySide6.QtCore import QEvent, QPointF, Qt
from nucleo import frigate
from passos_unida import MARCA, V, chama, comeco  # noqa: F401
APP = "casa"; M = os.environ["CXM"]; CAM = "id-camera-0001"


def passos(r):
    yield 6
    pn, dev, tela, deck = comeco(r)
    def segura(t, n=0):
        x = r.item(t, n); r.clica(x, segura=True); return x
    def solta(x): r.dedo(QEvent.MouseButtonRelease, x.mapToScene(QPointF(2, 2)), Qt.NoButton)
    x = segura("Refletor do quintal"); yield .9
    solta(x); yield .6
    tela("ap"); r.toca("settings"); yield .8
    r.ap("id-interruptor-1", "mexe", m={"3": True}); yield .8
    r.tem("você apertou"); r.foto("w01-apertou"); r.toca("Nome do interruptor"); yield .8
    r.escreve(0, "Interruptor do fundo"); r.toca("Guardar"); yield .8
    r.tem("Interruptor do fundo"); r.toca("Está com o tipo errado"); yield .8
    tela("tipo"); r.toca("Trocar"); yield .8
    r.foto("w02-tipo"); r.toca("close"); yield .5
    r.toca("arrow_back"); yield .5
    tela("ajustes"); r.toca("arrow_back"); yield .5
    r.toca("arrow_back"); yield .6
    tela(""); r.toca("palette"); yield 1
    tela("ap"); antes = r.ap("id-lampada-001")[1]["20"]; r.toca("Acender" if not antes else "Apagar"); yield .9
    r.v("lampada muda", r.ap("id-lampada-001")[1]["20"] is not antes); r.foto("w03-lampada"); r.toca("arrow_back"); yield .6
    r.toca("Abajur"); yield .8
    tela("ap"); r.tem("O que fazer"); r.foto("w04-fora"); r.toca("arrow_back"); yield .6
    cx = frigate.Cameras._ouvintes[0].__self__      # imagem de mentira: um nome que nao existe em lugar nenhum
    cx._cams = [{"id": "prova_sem_imagem", "nome": "Rua", "move": False}]; cx.camerasMudou.emit()
    r.toca("Câmera da rua"); yield 4
    tela("cam"); r.foto("w05-camera"); r.toca("Sirene"); yield .5
    r.v("sirene pede o segundo toque", r.ap(CAM)[1]["159"] is False); r.tem("Toque de novo"); r.toca("Holofote"); yield .8
    r.v("holofote no primeiro toque", r.ap(CAM)[1]["138"] is True)
    x = segura("keyboard_arrow_left"); yield .6
    n = [d for d in r.ap(CAM)[0] if "119" in d]; r.v("gira", bool(n) and n[-1]["119"] == "7", n); solta(x); yield .8
    r.v("para ao soltar", r.ap(CAM)[0][-1] == {"116": True}, r.ap(CAM)[0][-2:]); r.toca("Portão"); yield 1
    r.v("vai para a posicao", any('"mpId":"1"' in d.get("178", "") for d in r.ap(CAM)[0]))
    for t in ("Imagem", "Alertas", "Volume da sirene"):
        r.toca(t); yield .7
        r.v("abre " + t, "close" in r.textos()); r.toca("close"); yield .5
    r.toca("Editar"); yield .4
    r.toca("Carro"); yield .8
    tela("posicao"); r.tem("É o lugar certo?"); r.toca("arrow_back"); yield .6
    r.toca("Nova"); yield .8
    c = [x for x in r.vistos() if x.property("maximo") is not None and x.property("dica") is not None]
    if c:
        r.clica(c[0]); r.teclado(); yield 1.2
        y = c[0].mapToItem(r.dv, QPointF(0, 0)).y(); r.v("campo aparece com o teclado", 60 < y and y + c[0].height() <= dev.property("limite") + dev.mapToItem(r.dv, QPointF(0, 0)).y(), (y, dev.property("limite")))
    r.foto("w06-teclado"); r.toca("Usar uma que já está na câmera"); yield .6
    r.toca("7"); yield .4
    r.toca("Usar esta"); yield .5
    a = len(r.ap(CAM)[0]); r.toca("Apagar a número 7 da câmera"); yield .5
    r.v("apagar pede o segundo toque", len(r.ap(CAM)[0]) == a); r.toca("Apagar a número 7 da câmera"); yield 2.5
    n = [d["178"] for d in r.ap(CAM)[0][a:] if "178" in d]; r.v("apaga a que nao tem nome", len(n) == 1 and "7" in n[0], n); tela("cam")
    # sair com a seta apertada: manda parar
    x = segura("keyboard_arrow_left"); yield .8
    n = r.ap(CAM)[0]; r.v("esta girando", n[-1] != {"116": True}, n[-2:]); chama(pn, "volta"); yield 1
    tela(""); n = r.ap(CAM)[0]; r.v("sair segurando a seta manda parar", n[-1] == {"116": True}, n[-2:]); r.dedo(QEvent.MouseButtonRelease, QPointF(5, 5), Qt.NoButton); yield .4
