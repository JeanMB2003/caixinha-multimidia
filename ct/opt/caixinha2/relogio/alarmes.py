"""Os alarmes: guardados em alarmes.json. dias: 0 = segunda ... 6 = domingo; vazio = toca uma vez so."""
import time
from datetime import datetime, timedelta

from partes.arquivos import grava, le


class Alarmes:
    def __init__(self):
        self.l = le("alarmes.json", [])

    def guarda(self):
        self.l.sort(key=lambda a: (a["h"], a["m"]))
        grava("alarmes.json", self.l)

    def poe(self, a):
        i = str(a.get("id") or f"a{time.time_ns() // 1000000}")
        n = {"id": i, "h": int(a["h"]) % 24, "m": int(a["m"]) % 60, "nome": str(a.get("nome") or "")[:40],
             "dias": sorted({int(d) for d in a.get("dias") or [] if 0 <= int(d) < 7}), "on": bool(a.get("on", True)), "luz": str(a.get("luz") or "")}
        self.l = [x for x in self.l if x["id"] != i] + [n]
        self.guarda()
        return n

    def tira(self, i):
        self.l = [x for x in self.l if x["id"] != i]
        self.guarda()

    @staticmethod
    def quando(a, agora):
        """A proxima vez que ele toca."""
        for d in range(8):
            t = (agora + timedelta(days=d)).replace(hour=a["h"], minute=a["m"], second=0, microsecond=0)
            if t > agora and (not a["dias"] or t.weekday() in a["dias"]):
                return t
        return None

    def proximo(self, agora=None):
        agora = agora or datetime.now()
        q = [(t, a["id"]) for a in self.l if a["on"] and (t := self.quando(a, agora))]
        return min(q) if q else None

    def vencidos(self, antes, agora):
        """Os que tocam entre as duas horas. Um salto grande (caixinha estava desligada) nao conta."""
        if not timedelta(0) < agora - antes < timedelta(minutes=2):
            return []
        r = [a for a in self.l if a["on"] and (t := self.quando(a, antes)) and t <= agora]
        for a in r:
            if not a["dias"]:
                a["on"] = False
        if r:
            self.guarda()
        return r
