"""O objeto "ft" da tela: a galeria separada por dia, com filtros, e a ficha da foto aberta."""
import json
import os

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from arquivos import disco
from arquivos.guardados import captura
from fotos import ficha


class Fotos(QObject):
    mudou = Signal()
    contou = Signal(str, str)        # caminho, ficha em JSON
    pedeInfo = Signal()
    pedePasseio = Signal()

    def __init__(self, cx, arq, gd):
        super().__init__(cx)
        self.arq, self._filtro, self._tudo, self._dias, self._filtros, self._lendo, self._quer = arq, "todas", [], "[]", [], False, False
        self._lida = False
        self._junta = QTimer(self, singleShot=True, interval=300)
        self._junta.timeout.connect(self._le)
        gd.widgetsMudaram.connect(lambda: self._lida and self._junta.start())
        arq.mudou.connect(lambda: self._lida and self._monta())

    @Slot()
    def le(self):
        self._junta.start()

    def _le(self):
        if self._lendo:
            self._quer = True
            return
        self._lendo = True

        def f():
            mus, r = disco.pasta("musicas") + "/", []
            for p, st in disco.anda():
                if disco.tipo(p) == "img" and not p.startswith(mus):
                    x = disco.ficha(p, st)
                    if x:
                        r.append({**x, "f": ficha.tirada(p, st.st_mtime), "cap": captura(p)})
            return sorted(r, key=lambda x: -x["f"])

        def depois(r):
            self._lendo, self._lida = False, True
            if not isinstance(r, Exception):
                self._tudo = r
                self._monta()
            if self._quer:
                self._quer = False
                self._junta.start()
        self.arq._fora(f, depois)

    def _vale(self, x):
        q = self._filtro
        return q == "todas" or (q == "fixos" and x["p"] in self.arq._pref["fixos"]) or (q == "capturas" and x["cap"]) or (q.startswith("/") and os.path.dirname(x["p"]) == q)

    def _monta(self):
        fixos, pastas = self.arq._pref["fixos"], {}
        for x in self._tudo:
            d = os.path.dirname(x["p"])
            if d not in (disco.CASA, disco.pasta("imagens")) and not x["cap"]:
                pastas[d] = pastas.get(d, 0) + 1
        fl = [["todas", "Todas"]] + ([["fixos", "Favoritas"]] if any(x["p"] in fixos for x in self._tudo) else []) + ([["capturas", "Capturas"]] if any(x["cap"] for x in self._tudo) else [])
        fl += [[d, os.path.basename(d)] for d in sorted(pastas, key=lambda d: -pastas[d])[:12]]
        if self._filtro not in [f[0] for f in fl]:
            self._filtro = "todas"
        dias = []
        for x in filter(self._vale, self._tudo):
            n = ficha.dia(x["f"])
            if not dias or dias[-1]["n"] != n:
                dias.append({"n": n, "l": []})
            dias[-1]["l"].append({k: x[k] for k in ("p", "n", "t", "g", "q")})
        j = json.dumps(dias)
        if j != self._dias or fl != self._filtros:
            self._dias, self._filtros = j, fl
            self.mudou.emit()

    @Slot(str)
    def filtra(self, f):
        self._filtro = f
        self._monta()
        self.mudou.emit()

    @Slot(str)
    def conta(self, p):
        self.arq._fora(lambda: ficha.conta(p), lambda r: isinstance(r, Exception) or self.contou.emit(p, json.dumps(r)))

    @Slot(str, result=bool)
    def fixa(self, p):
        return p in self.arq._pref["fixos"]

    dias = Property(str, lambda s: s._dias, notify=mudou)
    filtros = Property("QVariantList", lambda s: s._filtros, notify=mudou)
    filtro = Property(str, lambda s: s._filtro, notify=mudou)
    lida = Property(bool, lambda s: s._lida, notify=mudou)
