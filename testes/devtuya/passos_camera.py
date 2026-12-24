"""A camera no Meu deck: so controle, sem imagem. Camera de mentira: nenhuma sirene nem holofote de verdade."""
import json
APP = "casa"
MARCA = lambda x: x.property("solta") is True and x.property("mg") is not None
C = "id-camera-0001"
def faz(t):
    import os, socket, threading
    def vai(): s = socket.socket(socket.AF_UNIX); s.connect(os.environ["XDG_RUNTIME_DIR"] + "/caixinha2.sock"); s.sendall(("faz " + t).encode()); s.settimeout(5); s.recv(200)
    threading.Thread(target=vai, daemon=True).start()
def passos(r):
    from PySide6.QtCore import QMetaObject, Qt, Q_ARG
    from nucleo import frigate
    V = lambda x: x.toVariant() if hasattr(x, "toVariant") else x
    yield 4
    pn = next(x for x in r.vistos() if x.property("camGrupo") is not None and x.property("acesas") is not None)
    ref = V(pn.property("cams"))[0]["ref"]
    QMetaObject.invokeMethod(pn, "guarda", Qt.DirectConnection, Q_ARG("QVariant", None))      # deck de fabrica
    r.toca("Meu deck"); yield 1.2
    r.tem("Câmera da rua"); r.tem("Pronta"); r.v("deck sem imagem", "Ao vivo" not in r.textos(), r.textos()); r.foto("k01-deck")
    # deck guardado do tempo da imagem: vira o quadro de controle, uma vez so
    cx = frigate.Cameras._ouvintes[0].__self__; cx._cams = [{"id": "rua", "nome": "Rua"}, {"id": "imp", "nome": "Impressora"}]; cx.camerasMudou.emit()
    velho = [{"id": "player:", "t": "player", "w": 4, "h": 1}, {"id": "cam:rua", "t": "cam", "k": "rua", "w": 4, "h": 2}, {"id": "cam:" + ref, "t": "cam", "k": ref, "w": 2, "h": 1}, {"id": "cam:imp", "t": "cam", "k": "imp", "w": 2, "h": 2}, {"id": "ha:x", "t": "ha", "k": "x", "w": 2, "h": 1}]
    QMetaObject.invokeMethod(pn, "guarda", Qt.DirectConnection, Q_ARG("QVariant", velho)); yield .8
    i = V(pn.property("itens")); r.v("camera antiga vira controle, sem repetir", [(x["id"], int(x["w"]), int(x["h"])) for x in i] == [("player:", 4, 1), ("cam:" + ref, 2, 1), ("cam:imp", 2, 1), ("ha:x", 2, 1)], i)
    r.tem("Sem controle"); r.foto("k02-antiga")
    r.toca("Impressora"); yield .5
    r.v("sem controle nao abre", not pn.property("camera"), pn.property("camera"))
    QMetaObject.invokeMethod(pn, "guarda", Qt.DirectConnection, Q_ARG("QVariant", i[:2])); yield .6
    r.toca("Câmera da rua"); yield 3
    r.v("abre as opcoes", pn.property("camera") == ref)
    for t in ("Holofote", "Sirene", "Modo privado", "Ir para", "Portão", "Imagem", "Alertas", "Volume da sirene"): r.tem(t)
    r.v("sem lugar vazio na lista", "Sem lugar. Toque para salvar" not in r.textos()); r.foto("k03-opcoes")
    v = lambda d: r.ap(C)[1][d]
    r.toca("Sirene"); yield .5
    r.v("sirene pede o segundo toque", v("159") is False); r.tem("Toque de novo"); r.foto("k04-pergunta"); r.toca("Sirene"); yield 1.2
    r.v("sirene no segundo toque", v("159") is True); r.tem("Sirene ligada"); r.toca("Sirene"); yield 1.2
    r.v("desliga com um toque", v("159") is False)
    r.toca("Holofote"); yield 1.2
    r.v("holofote no primeiro toque", v("138") is True)
    g = next(x for x in r.vistos() if x.property("girando") is not None and x.property("lado") is not None)
    r.clica(g, .16, .5, segura=True); yield .5
    n = [d for d in r.ap(C)[0] if "119" in d]; r.v("gira", bool(n) and n[-1]["119"] == "7", n)
    from PySide6.QtCore import QEvent, QPointF
    r.dedo(QEvent.MouseButtonRelease, g.mapToScene(QPointF(g.width() * .16, g.height() * .5)), Qt.NoButton); yield .8
    r.v("para ao soltar", r.ap(C)[0][-1] == {"116": True}, r.ap(C)[0][-2:])
    r.toca("Portão"); yield 1.2
    r.v("vai para o lugar", any("178" in d and '"mpId":"1"' in d["178"] for d in r.ap(C)[0]), r.ap(C)[0][-3:])
    r.toca("Imagem"); yield .8
    r.tem("De noite"); r.foto("k05-imagem"); r.toca("Em cores"); yield 1.2
    r.v("muda a noite", v("124") == "color_mode", v("124")); r.toca("arrow_back"); yield .7
    r.tem("Ir para"); r.toca("Volume da sirene"); yield .8
    r.foto("k06-volume"); r.toca("arrow_back"); yield .6
    r.toca("arrow_back"); yield .8
    r.tem("Holofote ligado"); r.foto("k07-aceso")
    r.toca("edit"); yield .6
    r.toca("add"); yield .8
    r.toca("Câmera e música"); yield .6
    r.tem("Girar, holofote e sirene"); r.foto("k08-escolher")
    r.v("nada de imagem para escolher", "Ao vivo" not in r.textos(), r.textos())
    # as janelas estreitas: a Casa solta e a da central
    outro = lambda: [x for x in r.todos(r.win.contentItem()) if x.property("camGrupo") is not None and x.isVisible() and x is not pn]
    r.toca("check"); yield .4
    r.toca("picture_in_picture_alt"); yield 1.5
    a = outro(); r.v("casa solta aberta", len(a) == 1, len(a)); a and a[0].setProperty("camera", ref); yield 1
    r.foto("k09-solta"); faz("flutuante sair"); yield .6
    faz("central casa"); yield 1.5
    a = outro(); r.v("casa da central aberta", len(a) >= 1, len(a)); a and a[0].setProperty("camera", ref); yield 1
    r.foto("k10-central")
