"""Modo noturno: baixa o brilho do monitor enquanto dura e devolve o de antes; deixa a tela mais quente (cor_tela.cpp)."""
QUENTE = {1: (1, .90, .76), 2: (1, .82, .60), 3: (1, .72, .42)}


class Noturno:
    def __init__(self, cx, prefs, wd, descanso, tom):
        self._tom, self._cor = tom, (1, 1, 1)
        self.cx, self.prefs, self.wd, self.descanso = cx, prefs, wd, descanso
        self.antes, self.guardado, self.visto = None, None, None
        for s in (cx.mudou, prefs.mudou, descanso.mudou, wd.brilhoMudou):
            s.connect(self.aplica)

    def quer(self):
        """O brilho pedido agora pelo modo noturno ou pelo descanso escuro. None: o de sempre."""
        p, noite = self.prefs.p, bool(self.cx._cores.get("noturno"))
        if self.descanso._escuro and self.prefs.d["brilho_noite"] and (noite or self.cx._cores.get("horaNoturna")):
            return 1
        return int(p["not_brilho_pct"]) if noite and p["not_brilho"] else None

    def _quente(self):
        p, b = self.prefs.p, max(-3, min(3, int(self.prefs.p["cor_balanco"] or 0)))
        r, g, a = QUENTE.get(int(p["not_quente_nivel"]), QUENTE[2]) if self.cx._cores.get("noturno") and p["not_quente"] else (1, 1, 1)
        if b > 0:          # balanco da tela, sempre: + quente, - frio
            g, a = g * (1 - .025 * b), a * (1 - .07 * b)
        elif b < 0:
            r, g = r * (1 + .06 * b), g * (1 + .02 * b)
        if (r, g, a) != self._cor:
            self._cor = (r, g, a)
            self._tom(r, g, a)

    def aplica(self):
        self._quente()
        if self.wd._brilho < 0:
            return
        q = self.quer()
        if self.visto is None:      # interface acabou de abrir: a tela ja esta como estava
            self.visto = (q,)
            return
        if (q,) == self.visto:
            return
        self.visto = (q,)
        if q is not None:
            if self.guardado is None:
                self.guardado = self.wd._brilho
            self.wd.poeBrilho(min(q, self.guardado))
        elif self.guardado is not None:
            v, self.guardado = self.guardado, None
            self.wd.poeBrilho(v)
