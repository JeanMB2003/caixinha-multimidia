"""O objeto "ms" da tela: as musicas guardadas na caixinha e o player delas (o som sai de musica/tocador.py)."""
import json
import os
import subprocess
import sys
import threading

from PySide6.QtCore import Property, QObject, Qt, QTimer, QUrl, Signal, Slot

from arquivos import disco
from arquivos.central import simples

AQUI = os.path.dirname(os.path.abspath(__file__))


class Acervo(QObject):
    mudou = Signal()        # a lista
    tocando = Signal()      # faixa, tocar/pausar, ordem
    andou = Signal()        # so o tempo
    aviso = Signal(str)
    _na_tela = Signal(object)

    def __init__(self, cx, arq):
        super().__init__(cx)
        self.cx, self.arq, self._l, self._por, self._lendo, self._leu = cx, arq, [], {}, False, False
        self._e = {"agora": "", "toca": False, "pos": 0, "dur": 0, "ale": False, "rep": 0, "i": -1, "n": 0, "falta": 0}
        self.p = None
        self._na_tela.connect(lambda f: f(), Qt.QueuedConnection)
        arq.capaPronta.connect(self._soube)
        self._junta = QTimer(self, singleShot=True, interval=700)
        self._junta.timeout.connect(self.mudou)
        self._quer = ""         # pedido por nome feito antes de os titulos chegarem
        self._desiste = QTimer(self, singleShot=True, interval=12000)
        self._desiste.timeout.connect(self._naoAchou)

    # -- a lista
    def _ficha(self, p, r=None):
        n = os.path.splitext(os.path.basename(p))[0]
        r = r or {}
        return {"p": p, "t": r.get("t") or n, "a": r.get("a") or "", "al": r.get("al") or "", "d": r.get("d") or 0, "n": r.get("n") or 0,
                "capa": QUrl.fromLocalFile(r["img"]).toString() if r.get("img") else "", "pasta": os.path.dirname(p), "np": os.path.basename(os.path.dirname(p)) if os.path.dirname(p) != disco.CASA else "Memória da caixinha"}

    @Slot()
    def procura(self):
        """Todas as musicas da memoria e dos pendrives. Titulo, artista e capa chegam aos poucos."""
        if self._lendo:
            return
        self._lendo = True

        def f():
            r = [p for raiz in disco.raizes() for p, _st in disco.anda(raiz) if disco.tipo(p) == "mus"]
            self._na_tela.emit(lambda: self._chegou(r))
        threading.Thread(target=f, daemon=True).start()

    def _chegou(self, ps):
        self._lendo, self._leu = False, True
        self._por = {p: self._ficha(p, self.arq.capas.pede(p, False)) for p in ps}
        self._arruma()

    def _arruma(self):
        self._l = sorted(self._por.values(), key=lambda f: simples(f["t"]))
        self._junta.start()

    def _soube(self, p, _d):
        if p in self._por:
            self._por[p] = self._ficha(p, self.arq.capas.tem.get(p))
            self._l = sorted(self._por.values(), key=lambda f: simples(f["t"]))
            if not self._junta.isActive():
                self._junta.start()
            if p == self._e["agora"]:
                self.tocando.emit()
            if self._quer and self._acha(self._quer):
                q, self._quer = self._quer, ""
                self.tocaNome(q)

    # -- o player
    def _pede(self, **d):
        if not self.p or self.p.poll() is not None:
            if "fila" not in d:
                return
            self.p = subprocess.Popen([sys.executable, f"{AQUI}/tocador.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                      env={k: v for k, v in os.environ.items() if not k.startswith("QT_")})
            threading.Thread(target=self._ouve, args=(self.p,), daemon=True).start()
            d = {"rep": self._e["rep"], "ale": self._e["ale"], **d}
        try:
            self.p.stdin.write(json.dumps(d) + "\n")
            self.p.stdin.flush()
        except OSError:
            self.aviso.emit("O player de música parou. Toque de novo")

    def _ouve(self, p):
        for l in p.stdout:
            d = json.loads(l)
            self._na_tela.emit(lambda d=d: self._recebe(d))
        self._na_tela.emit(lambda: self._recebe({"agora": "", "toca": False}) if self.p is p else None)

    def _recebe(self, d):
        if "erro" in d:
            return self.aviso.emit("Não consegui tocar " + d["erro"])
        if "agora" not in d:
            self._e.update(d)
            return self.andou.emit()
        self._e.update(d)
        self.tocando.emit()
        self.andou.emit()

    @Slot("QVariantList", int)
    def tocaLista(self, ps, i):
        f = [self._por.get(p) or self._ficha(p, self.arq.capas.tem.get(p)) for p in ps]
        if f:
            self._pede(fila=[{k: x[k] for k in ("p", "t", "a", "al", "d", "capa")} for x in f], i=max(0, min(i, len(f) - 1)))

    @Slot(str)
    def tocaArquivo(self, p):
        """Vindo do Arquivos: toca ela e as outras da mesma pasta."""
        if not self._leu:
            self.procura()
        try:
            l = [f["p"] for f in sorted(disco.lista(os.path.dirname(p)), key=disco.ORDENS["nome"]) if f["t"] == "mus"]
        except OSError:
            l = [p]
        self.tocaLista(l, l.index(p) if p in l else 0)

    @Slot(str, result=str)
    def tocaNome(self, q):
        """De fora: "toca_arquivo nome" acha pelo titulo, artista, album ou pasta. Vazio: todas."""
        if not self._leu:
            for p, _s in disco.anda():
                if disco.tipo(p) == "mus" and p not in self._por:
                    self._por[p] = self._ficha(p, self.arq.capas.pede(p, False))
            self._arruma()
            self._leu = True
        l = self._acha(q)
        if not l and any(p not in self.arq.capas.tem for p in self._por):
            self._quer = q
            self._desiste.start()
            return ""
        if not l:
            return "nao achei essa musica na caixinha"
        self.tocaLista(l, 0)
        return ""

    def _acha(self, q):
        w = simples(q).split()
        return [f["p"] for f in self._l if all(x in simples(" ".join((f["t"], f["a"], f["al"], f["np"]))) for x in w)]

    def _naoAchou(self):
        if self._quer:
            self._quer = ""
            self.aviso.emit("Não achei essa música na caixinha")

    @Slot(str)
    def faz(self, q):
        self._pede(faz=q)

    @Slot(float)
    def vaiPara(self, s):
        self._e["pos"] = s
        self.andou.emit()
        self._pede(vai=s)

    @Slot()
    def aleatorio(self):
        self._e["ale"] = not self._e["ale"]
        self._pede(ale=self._e["ale"])
        self.tocando.emit()

    @Slot()
    def repete(self):
        self._e["rep"] = (self._e["rep"] + 1) % 3
        self._pede(rep=self._e["rep"])
        self.tocando.emit()

    @Slot(int)
    def dorme(self, m):
        self._pede(dorme=m)

    def _faixa(self):
        p = self._e["agora"]
        return (self._por.get(p) or self._ficha(p, self.arq.capas.tem.get(p))) if p else {}

    lista = Property("QVariantList", lambda s: s._l, notify=mudou)
    lendo = Property(bool, lambda s: s._lendo or not s._leu, notify=mudou)
    faixa = Property("QVariantMap", _faixa, notify=tocando)
    toca = Property(bool, lambda s: s._e["toca"], notify=tocando)
    ale = Property(bool, lambda s: s._e["ale"], notify=tocando)
    rep = Property(int, lambda s: s._e["rep"], notify=tocando)
    pos = Property(float, lambda s: s._e["pos"], notify=andou)
    dur = Property(float, lambda s: s._e["dur"], notify=andou)
    falta = Property(int, lambda s: s._e["falta"], notify=andou)
