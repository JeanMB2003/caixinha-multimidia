"""Conferir o toque: uma tela por vez, "toque aqui" e depois os quatro cantos. So confere e mostra; nao muda nada no toque.
Sem Qt: quem conta os segundos e desenha e o monitores.py e o qml/monitores/Toque.qml."""
TEMPO, PERTO = 10, 90      # segundos para cada toque; a quantos pontos do alvo ainda vale
MARGEM = 70


def alvos(w, h):
    m = MARGEM
    return [(m, m), (w - m, m), (w - m, h - m), (m, h - m)]


class Conferencia:
    """fase: "" (parada), "aqui", "cantos" ou "fim". r: por tela, "ok", "torto" (tocou, mas o ponto cai em outro lugar) ou "sem"."""
    def __init__(self):
        self.fase, self.r = "", []

    def comeca(self, n):
        self.n, self.r, self.vez = n, [], 0
        self._tela()

    def _tela(self):
        self.fase, self.canto, self.falta, self.ponto, self.outra = "aqui", 0, TEMPO, None, False

    def _acaba(self, como):
        self.r.append(como)
        self.vez += 1
        if self.vez < self.n:
            self._tela()
        else:
            self.fase = "fim"

    def toca(self, tela, x, y, w, h):
        if self.fase not in ("aqui", "cantos"):
            return
        self.outra = tela != self.vez
        if self.outra:      # o dedo saiu na tela errada: diz, e continua contando
            return
        self.ponto = [x, y]
        if self.fase == "aqui":
            self.fase, self.falta = "cantos", TEMPO
            return
        ax, ay = alvos(w, h)[self.canto]
        if (ax - x) ** 2 + (ay - y) ** 2 <= PERTO ** 2:
            self.canto, self.falta, self.ponto = self.canto + 1, TEMPO, None
            if self.canto == 4:
                self._acaba("ok")

    def segundo(self):
        if self.fase in ("aqui", "cantos"):
            self.falta -= 1
            if self.falta <= 0:
                self._acaba("sem" if self.fase == "aqui" else "torto")

    def sai(self):
        self.fase, self.r = "", []

    def estado(self):
        if not self.fase:
            return {"fase": ""}
        return {"fase": self.fase, "vez": self.vez, "canto": self.canto, "falta": self.falta, "ponto": self.ponto or [], "outra": self.outra, "r": list(self.r), "margem": MARGEM}
