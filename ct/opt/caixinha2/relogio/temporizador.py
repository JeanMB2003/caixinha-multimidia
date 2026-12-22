"""Temporizadores: varios ao mesmo tempo. Correndo tem "fim" (hora marcada); parado tem "resta". Sobrevivem a um reinicio."""
import time

from partes.arquivos import grava, le


class Temporizadores:
    def __init__(self):
        self.l = le("temporizadores.json", [])

    def guarda(self):
        grava("temporizadores.json", self.l)

    def _acha(self, i):
        return next((t for t in self.l if t["id"] == i), None)

    def novo(self, seg, nome=""):
        seg = max(1, min(86400, int(seg)))
        t = {"id": f"t{time.time_ns() // 1000000}", "nome": str(nome)[:40], "total": seg, "fim": time.time() + seg, "resta": 0}
        self.l.append(t)
        self.guarda()
        return t

    def pausa(self, i):
        t = self._acha(i)
        if not t:
            return
        if t["fim"]:
            t["resta"], t["fim"] = max(1, t["fim"] - time.time()), 0
        else:
            t["fim"], t["resta"] = time.time() + t["resta"], 0
        self.guarda()

    def soma(self, i, seg):
        t = self._acha(i)
        if t:
            k = "fim" if t["fim"] else "resta"
            t[k] += seg
            t["total"] += seg
            self.guarda()

    def tira(self, i):
        self.l = [t for t in self.l if t["id"] != i]
        self.guarda()

    def vencidos(self):
        a = time.time()
        r = [t for t in self.l if t["fim"] and t["fim"] <= a]
        if r:
            self.l = [t for t in self.l if t not in r]
            self.guarda()
        return [t for t in r if a - t["fim"] < 600]      # acabou com a caixinha desligada ha muito: nao toca
