"""Cidades do relogio mundial."""
from datetime import datetime
from zoneinfo import ZoneInfo

from partes.arquivos import grava, le

CIDADES = {"Lisboa": "Europe/Lisbon", "Londres": "Europe/London", "Madri": "Europe/Madrid", "Paris": "Europe/Paris", "Berlim": "Europe/Berlin", "Roma": "Europe/Rome",
           "Moscou": "Europe/Moscow", "Dubai": "Asia/Dubai", "Nova Délhi": "Asia/Kolkata", "Pequim": "Asia/Shanghai", "Seul": "Asia/Seoul", "Tóquio": "Asia/Tokyo",
           "Sydney": "Australia/Sydney", "Auckland": "Pacific/Auckland", "Joanesburgo": "Africa/Johannesburg", "Cairo": "Africa/Cairo", "Luanda": "Africa/Luanda",
           "Nova York": "America/New_York", "Chicago": "America/Chicago", "Los Angeles": "America/Los_Angeles", "Toronto": "America/Toronto", "Cidade do México": "America/Mexico_City",
           "Bogotá": "America/Bogota", "Santiago": "America/Santiago", "Buenos Aires": "America/Argentina/Buenos_Aires", "Manaus": "America/Manaus", "Rio Branco": "America/Rio_Branco", "Fernando de Noronha": "America/Noronha"}


class Mundo:
    def __init__(self):
        self.l = [c for c in le("mundo.json", ["Lisboa", "Nova York", "Tóquio"]) if c in CIDADES]

    def troca(self, c):
        if c in CIDADES:
            self.l = [x for x in self.l if x != c] if c in self.l else self.l + [c]
            grava("mundo.json", self.l)

    def horas(self):
        aqui, out = datetime.now().astimezone(), []
        for c in self.l:
            t = aqui.astimezone(ZoneInfo(CIDADES[c]))
            m = int((t.utcoffset() - aqui.utcoffset()).total_seconds() // 60)
            d = (t.date() - aqui.date()).days
            h = f"{abs(m) // 60} h" + (f" {abs(m) % 60} min" if m % 60 else "")
            out.append({"nome": c, "hora": t.strftime("%H:%M"), "dia": 6 <= t.hour < 18,
                        "dif": ("mesma hora" if not m else h + (" a mais" if m > 0 else " a menos")) + (" · amanhã" if d > 0 else " · ontem" if d < 0 else " · hoje")})
        return out
