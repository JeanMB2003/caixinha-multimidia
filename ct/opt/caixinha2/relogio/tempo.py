"""Junta alarmes, temporizadores, cronometro e mundo para a tela ("tp" no QML) e para as acoes de fora. Aqui fica a hora de tocar."""
import time
from datetime import datetime, timedelta

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from relogio import falado
from relogio.alarmes import Alarmes
from relogio.cronometro import Cronometro
from relogio.mundo import CIDADES, Mundo
from relogio.temporizador import Temporizadores
from relogio.toque import Toque

VOLUME_MIN = 35       # alarme nao pode tocar mudo
DURA = 600            # sem ninguem parar, cala em 10 minutos


class Tempo(QObject):
    mudou = Signal()
    minuto = Signal()

    def __init__(self, cx, wd, descanso):
        super().__init__(cx)
        self.cx, self.wd, self.ds = cx, wd, descanso
        self.al, self.te, self.cr, self.mu, self.som = Alarmes(), Temporizadores(), Cronometro(), Mundo(), Toque()
        self._toca, self._fila, self._vol, self._soneca, self._ate = {}, [], None, None, 0
        self._pausei = False
        self._visto, self._min = datetime.now(), -1
        self._t = QTimer(self)
        self._t.timeout.connect(self._passa)
        self._t.start(250)
        cx.acoes.junta({"alarme": self._a_alarme, "temporizador": self._a_tempo, "cronometro": self._a_crono, "apaga_alarme": self._a_apaga, "apaga_temporizador": self._a_cancela, "parar_alarme": lambda v: self.para(), "adiar_alarme": lambda v: self.adia(10)})

    # -- a hora
    def _passa(self):
        a = datetime.now()
        for x in self.al.vencidos(self._visto, a):
            self._fila.append({"tipo": "alarme", "nome": x["nome"] or "Alarme", "hora": f"{x['h']:02}:{x['m']:02}", "luz": x["luz"]})
        if self._soneca and self._soneca[0] <= a:
            self._fila.append(self._soneca[1])
            self._soneca = None
        for x in self.te.vencidos():
            self._fila.append({"tipo": "tempo", "nome": x["nome"] or "Temporizador", "hora": "00:00", "total": x["total"]})
        self._visto = a
        if self._fila and not self._toca:
            self._comeca(self._fila.pop(0))
        elif self._toca and time.monotonic() > self._ate:
            self.para()
        if a.minute != self._min:
            self._min = a.minute
            self.minuto.emit()
            self.mudou.emit()

    def _comeca(self, x):
        self._toca, self._ate = x, time.monotonic() + DURA
        self.ds.acende()
        if x.get("luz"):
            self.wd.casa.liga(x["luz"], True)
        if any(p.get("estado") == "Playing" for p in self.cx.mpris.players.values()):      # a musica espera o alarme
            self._pausei = True
            self.cx.musica("Pause")
        if self.cx._vol < VOLUME_MIN:
            self._vol = self.cx._vol
            self.cx.mudaVolume(VOLUME_MIN)
        self.som.comeca()
        self.mudou.emit()

    @Slot()
    def para(self):
        if not self._toca:
            return "nada tocando"
        self.som.para()
        if self._vol is not None:
            self.cx.mudaVolume(self._vol)
            self._vol = None
        self._toca = {}
        if self._pausei:
            self._pausei = False
            QTimer.singleShot(400, lambda: self._toca or self.cx.musica("Play"))
        self.mudou.emit()

    @Slot(int)
    def adia(self, minutos):
        """Alarme: toca de novo depois. Temporizador: mais um tempo com o mesmo nome."""
        x = self._toca
        if not x:
            return "nada tocando"
        self.para()
        if x["tipo"] == "tempo":
            self.te.novo(minutos * 60, x["nome"])
        else:
            self._soneca = (datetime.now() + timedelta(minutes=minutos), x)
        self.mudou.emit()

    # -- da tela
    @Slot("QVariantMap")
    def poeAlarme(self, a):
        self.al.poe(a)
        self.mudou.emit()
        self._diz()

    def _diz(self):
        if p := self.al.proximo():
            self.cx.aviso.emit("Próximo alarme em " + self._falta(p[0]))

    @Slot(str, bool)
    def ligaAlarme(self, i, on):
        a = next((x for x in self.al.l if x["id"] == i), None)
        if a:
            self.poeAlarme({**a, "on": on})

    @Slot(str)
    def tiraAlarme(self, i):
        self.al.tira(i)
        self.mudou.emit()

    @Slot(int)
    @Slot(int, str)
    def novoTempo(self, seg, nome=""):
        self.te.novo(seg, nome)
        self.mudou.emit()

    @Slot(str, str)
    def tempo(self, i, q):
        """q: pausa, soma, tira."""
        {"pausa": self.te.pausa, "soma": lambda i: self.te.soma(i, 60), "tira": self.te.tira}[q](i)
        self.mudou.emit()

    @Slot(str)
    def crono(self, q):
        {"anda": self.cr.anda, "volta": self.cr.volta, "zera": self.cr.zera}[q]()
        self.mudou.emit()

    @Slot(str)
    def cidade(self, c):
        self.mu.troca(c)
        self.mudou.emit()

    # -- de fora
    def _a_alarme(self, v):
        if not str(v).strip():
            return self.cx.acoes.faz("abrir", "relogio")
        h = falado.hora(v)
        if not h:
            return "hora invalida"
        self.poeAlarme({"h": h[0], "m": h[1], "nome": h[2]})

    def _a_tempo(self, v):
        d = falado.duracao(v)
        if not d:
            return "tempo invalido"
        self.novoTempo(d[0], d[1])
        self.cx.aviso.emit("Temporizador ligado")

    def _a_apaga(self, v):
        """Pela hora ou pelo nome."""
        h, n = falado.hora(v), str(v).strip().lower()
        l = [a["id"] for a in self.al.l if n and (a["nome"].lower() == n or (h and (a["h"], a["m"]) == h[:2]))]
        if not l:
            return "nao achei esse alarme"
        for i in l:
            self.tiraAlarme(i)

    def _a_cancela(self, v):
        """Pelo nome; vazio = o que acaba primeiro."""
        n = str(v).strip().lower()
        t = next((t for t in sorted(self.te.l, key=lambda t: t["fim"] or 9e12) if not n or t["nome"].lower() == n), None)
        if not t:
            return "nao achei esse temporizador"
        self.tempo(t["id"], "tira")

    def _a_crono(self, v):
        v = str(v).strip().lower()
        if v in ("volta", "zera"):
            return self.crono(v)
        self.cr.anda({"inicia": True, "pausa": False}.get(v))
        self.mudou.emit()

    @staticmethod
    def _falta(t):
        m = max(1, int((t - datetime.now()).total_seconds() // 60) + 1)
        d, h, m = m // 1440, m % 1440 // 60, m % 60
        return " ".join(x for x in (f"{d} d" if d else "", f"{h} h" if h else "", f"{m} min" if m and not d else "") if x) or "1 min"

    def _proximo(self):
        p = self.al.proximo()
        if self._soneca and (not p or self._soneca[0] < p[0]):
            p = (self._soneca[0], "")
        if not p:
            return {}
        d = (p[0].date() - datetime.now().date()).days
        return {"falta": self._falta(p[0]), "hora": p[0].strftime("%H:%M"), "dia": "hoje" if not d else "amanhã" if d == 1 else ("seg.", "ter.", "qua.", "qui.", "sex.", "sáb.", "dom.")[p[0].weekday()]}

    alarmes = Property("QVariantList", lambda s: s.al.l, notify=mudou)
    proximo = Property("QVariantMap", _proximo, notify=mudou)
    tempos = Property("QVariantList", lambda s: sorted(s.te.l, key=lambda t: t["fim"] or 9e12), notify=mudou)
    cron = Property("QVariantMap", lambda s: {"desde": s.cr.desde, "soma": s.cr.soma, "voltas": s.cr.voltas}, notify=mudou)
    mundo = Property("QVariantList", lambda s: s.mu.horas(), notify=mudou)
    cidades = Property("QVariantList", lambda s: list(CIDADES), constant=True)
    tocando = Property("QVariantMap", lambda s: s._toca, notify=mudou)
