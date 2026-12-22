"""O objeto "gd" da tela: o painel da barra (fixados, capturas de tela, downloads) e o que os widgets de fotos, videos e arquivos mostram."""
import heapq
import os

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from arquivos import disco

BAIXANDO = (".crdownload", ".part", ".download", ".opdownload", ".partial")


def captura(p):
    return os.path.basename(p).startswith(("tela-", "Screenshot", "Captura de tela"))


class Guardados(QObject):
    mudou = Signal()
    widgetsMudaram = Signal()

    def __init__(self, cx, arq):
        super().__init__(cx)
        self.arq = arq
        self._d = {"fixos": [], "capturas": [], "baixados": [], "baixando": []}
        self._w = {"fotos": [], "capturas": [], "fixos": [], "videos": [], "recentes": [], "discos": []}
        self._lendo, self._quer, self._tam = False, False, {}
        self._junta = QTimer(self, singleShot=True, interval=500)
        self._junta.timeout.connect(self._le)
        self._olho = QTimer(self, interval=1500)         # so com algo baixando
        self._olho.timeout.connect(self._le)
        QTimer.singleShot(5000, self._vigia)
        arq.mudou.connect(self._junta.start)

    def _vigia(self):
        self._mon = [self.arq._olha(disco.pasta(k), self._junta.start) for k in ("baixados", "imagens", "videos")]
        self._le()

    def _ler(self):
        novos = lambda p, n, vale: [f for f in (disco.ficha(x) for _m, x in heapq.nlargest(n, ((st.st_mtime, q) for q, st in disco.anda(p) if vale(q)))) if f]
        baixados, vindo = disco.pasta("baixados"), []
        for f in disco.lista(baixados):
            if f["n"].endswith(BAIXANDO):
                n = os.path.splitext(f["n"])[0]
                vindo.append({"p": f["p"], "n": "Arquivo novo" if n.startswith(("Unconfirmed", "Não confirmado")) else n, "g": f["g"], "b": f["b"]})
        fixos = [f for f in map(disco.ficha, self.arq._pref["fixos"]) if f]
        d = {"fixos": fixos[:6], "capturas": novos(disco.pasta("imagens"), 3, lambda p: disco.tipo(p) == "img" and captura(p)),
             "baixados": novos(baixados, 5 if not vindo else 3, lambda p: not p.endswith(BAIXANDO)), "baixando": vindo[:2]}
        fotos, videos, rec, musicas = [], [], [], disco.pasta("musicas") + "/"
        for p, st in disco.anda():
            t = disco.tipo(p)
            if t != "arq":
                rec.append((st.st_mtime, p))
            if t == "vid" or (t == "img" and not p.startswith(musicas)):      # capa de disco nao e foto
                (fotos if t == "img" else videos).append((st.st_mtime, p))
        ord_ = lambda l, n: [p for _m, p in heapq.nlargest(n, l)]
        fp = ord_(fotos, 500)
        from arquivos import espaco
        w = {"fotos": [p for p in fp if not captura(p)], "capturas": [p for p in fp if captura(p)], "fixos": [f["p"] for f in fixos if f["t"] == "img"],
             "videos": [f for f in map(disco.ficha, ord_(videos, 12)) if f], "recentes": [f for f in map(disco.ficha, ord_(rec, 12)) if f], "discos": espaco.discos()[:1]}
        return d, w

    @Slot()
    def _le(self):
        if self._lendo:
            self._quer = True
            return
        self._lendo = True

        def depois(r):
            self._lendo = False
            if not isinstance(r, Exception):
                d, w = r
                if d != self._d:
                    self._d = d
                    self.mudou.emit()
                if w != self._w:
                    self._w = w
                    self.widgetsMudaram.emit()
                (self._olho.start if d["baixando"] else self._olho.stop)()
            if self._quer:
                self._quer = False
                self._junta.start()
        self.arq._fora(self._ler, depois)

    @Slot()
    def atualiza(self):
        self._junta.start()

    v = Property("QVariantMap", lambda s: s._d, notify=mudou)
    w = Property("QVariantMap", lambda s: s._w, notify=widgetsMudaram)
