"""O objeto "gr" que as telas da camera usam. Tudo que demora roda fora da linha da tela e volta por sinal."""
import json
import threading
import time

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from gravacoes import dados, salvar
from gravacoes.som import SomDaCamera
from nucleo import frigate

MEXE = {"cima": "MOVE_UP", "baixo": "MOVE_DOWN", "esquerda": "MOVE_LEFT", "direita": "MOVE_RIGHT", "perto": "ZOOM_IN", "longe": "ZOOM_OUT", "para": "STOP"}


class Gravacoes(QObject):
    diaChegou = Signal(str, float, str)      # camera, comeco do dia, {eventos, horas}
    listaChegou = Signal(float, str)         # explorar: antes de quando, eventos
    pedacosChegaram = Signal(int, str)       # numero do pedido, pedacos
    novidade = Signal(str)                   # o Frigate viu algo nessa camera
    pede = Signal(str, str)                  # acoes de fora para a tela
    capMudou = Signal()
    gravandoMudou = Signal()
    somMudou = Signal()

    def __init__(self, cx):
        super().__init__(cx)
        self.cx, self._cap, self._gravando, self.som, self._t = cx, {}, {}, SomDaCamera(), {}
        frigate.Cameras.ouvir(lambda: self._fora(dados.capacidades, self._poe_cap))
        self._olho = QTimer(self); self._olho.timeout.connect(self._ve_som)

    def _fora(self, f, pronto):
        def t():
            try:
                r = f()
            except Exception as e:
                print("gravacoes:", type(e).__name__, e, flush=True)
                r = None
            self.cx._na_tela.emit(lambda: pronto(r))
        threading.Thread(target=t, daemon=True).start()

    def _poe_cap(self, r):
        if r:
            self._cap = r
            self.capMudou.emit()

    # -- ler
    @Slot(str, float)
    def dia(self, cam, de):
        def f():
            ev = dados.eventos(cam, de, de + 86400)
            return None if ev is None else json.dumps({"ev": ev, "horas": dados.horas(cam, de)})
        self._fora(f, lambda r: self.diaChegou.emit(cam, de, r or ""))

    @Slot(float)
    def lista(self, antes):
        self._fora(lambda: dados.eventos(ate=antes, limite=90), lambda r: self.listaChegou.emit(antes, "" if r is None else json.dumps(r)))

    @Slot(int, str, float, float)
    def pedacos(self, vez, cam, de, ate):
        self._fora(lambda: dados.pedacos(cam, de, ate), lambda r: self.pedacosChegaram.emit(vez, "" if r is None else json.dumps(r)))

    @Slot(str, result=str)
    def url(self, caminho):
        return frigate.url(caminho)

    # -- guardar
    @Slot(str, float)
    def foto(self, cam, t=0):
        self._fora(lambda: salvar.foto(cam, t), lambda ok: self.cx.aviso.emit("Foto guardada em Imagens" if ok else "Não deu para tirar a foto"))

    @Slot(str, float, float)
    def trecho(self, cam, de, ate):
        self.cx.aviso.emit("Guardando o vídeo…")
        self._fora(lambda: salvar.trecho(cam, de, ate), lambda ok: self.cx.aviso.emit("Vídeo guardado em Vídeos" if ok else "Não há gravação nesse horário"))

    @Slot(str)
    def grava(self, cam):
        """Liga e desliga. O Frigate ja grava sem parar: aqui so se marca o comeco e, no fim, guarda o pedaco."""
        ini, g = self._gravando.get(cam), dict(self._gravando)
        if ini:
            g.pop(cam)
            fim = time.time()
            self.cx.aviso.emit("Gravação encerrada. Guardando…")
            QTimer.singleShot(14000, lambda: self._fora(lambda: salvar.trecho(cam, ini, max(fim, ini + 2)), lambda ok: self.cx.aviso.emit("Vídeo guardado em Vídeos" if ok else "Não deu para guardar o vídeo")))
        else:
            g[cam] = time.time()
        self._gravando = g
        self.gravandoMudou.emit()

    # -- som e setas
    @Slot(str)
    def ouve(self, cam):
        if cam == self.som.cam:
            return
        self.som.poe(cam)
        (self._olho.start if self.som.cam else self._olho.stop)(*([2000] if self.som.cam else []))
        self.somMudou.emit()

    def _ve_som(self):
        if self.som.cam and not self.som.vivo():
            self.ouve("")
            self.cx.aviso.emit("Essa câmera está sem som")

    @Slot(str, str)
    def mexe(self, cam, para):
        if para in MEXE and (self._cap.get(cam) or {}).get("ptz"):
            frigate.PTZ.manda(cam, MEXE[para])

    def mexe_um_pouco(self, cam, para):
        self.mexe(cam, para)
        QTimer.singleShot(600, lambda: self.mexe(cam, "para"))

    cap = Property("QVariantMap", lambda s: s._cap, notify=capMudou)
    gravando = Property("QVariantMap", lambda s: s._gravando, notify=gravandoMudou)
    ouvindo = Property(str, lambda s: s.som.cam, notify=somMudou)
