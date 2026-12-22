"""Cronometro com voltas. A tela so desenha: a conta e desde + soma."""
import time


class Cronometro:
    def __init__(self):
        self.desde, self.soma, self.voltas = 0, 0.0, []

    def agora(self):
        return self.soma + (time.time() - self.desde if self.desde else 0)

    def anda(self, liga=None):
        if liga is None:
            liga = not self.desde
        if liga and not self.desde:
            self.desde = time.time()
        elif not liga and self.desde:
            self.soma, self.desde = self.agora(), 0

    def volta(self):
        if self.agora() and len(self.voltas) < 99:
            self.voltas.insert(0, self.agora())

    def zera(self):
        self.__init__()
