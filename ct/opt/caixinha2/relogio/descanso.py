"""Modo descanso: quando abre, quando escurece e o que o toque faz. O desenho fica em qml/relogio/Descanso.qml.
Abre sozinho depois de N minutos sem toque, sem musica e sem o Quíron falando; mais alguns minutos e escurece.
Preferencias em descanso.json, as mesmas da interface antiga. O brilho a noite fica em ajustes/noturno.py."""
import os
import time

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from partes.arquivos import le

MINUTO = float(os.environ.get("CX_MINUTO", "60"))   # os testes usam um minuto mais curto
PADRAO = {"ativo": True, "minutos": 5, "escurecer": True, "escuro_min": 5, "antiburn": True, "dois_toques": True, "musica_sai": True}


def prefs():
    p = {**PADRAO, **le("descanso.json", {})}
    for k in ("minutos", "escuro_min"):
        try:
            p[k] = max(1, int(p[k]))
        except (TypeError, ValueError):
            p[k] = PADRAO[k]
    return p


class Descanso(QObject):
    mudou = Signal()
    impedidoMudou = Signal()
    pedePin = Signal()

    def __init__(self, cx, parado):
        """parado(): segundos desde o ultimo toque, mouse ou tecla."""
        super().__init__(cx)
        self.cx, self._parado = cx, parado
        self._aberto = self._escuro = self._impedido = False
        self._antiburn = True
        self._ocupado = self._entrou = time.monotonic()
        self._tocava = self._tocando()
        cx.musicaMudou.connect(self._musica)
        self._t = QTimer(self)
        self._t.timeout.connect(self._vigia)
        self._t.start(int(min(5, MINUTO) * 1000))

    def _tocando(self):
        return any(p.get("estado") == "Playing" for p in self.cx.mpris.players.values())

    def _conversando(self):
        return self.cx._voz.get("estado", "parado") != "parado"

    def _poe(self, aberto, escuro):
        if (aberto, escuro) != (self._aberto, self._escuro):
            self._aberto, self._escuro = aberto, escuro
            self.mudou.emit()

    def _vigia(self):
        agora = time.monotonic()
        if self._tocando() or self._conversando() or self._aberto:
            self._ocupado = agora
        p = prefs()
        if self._aberto:
            if self._conversando():
                self._entrou = agora        # nao escurece no meio da conversa
            if not self._escuro and p["escurecer"] and agora - self._entrou >= p["escuro_min"] * MINUTO:
                self._poe(True, True)
        elif p["ativo"] and not self._impedido and min(agora - self._ocupado, self._parado()) >= p["minutos"] * MINUTO:
            self.abre()

    def _musica(self):
        """Musica que comeca a tocar tira do descanso."""
        toca = self._tocando()
        if toca and not self._tocava and self._aberto and prefs()["musica_sai"] and not self._tranca():
            self.fecha()
        self._tocava = toca

    @Slot()
    def abre(self):
        self._antiburn = bool(prefs()["antiburn"])
        self._entrou = time.monotonic()
        self._poe(True, False)

    def _tranca(self):
        p = self.cx.prefs.p
        return self._aberto and bool(p["pin"]) and bool(p["pin_descanso"])

    @Slot()
    def acende(self):
        """Alarme tocando: sai do escuro, mas nao destranca."""
        if self._aberto:
            self._entrou = time.monotonic()
            self._poe(True, False)

    @Slot()
    def fecha(self):
        if self._tranca():
            self.acende()
            self.pedePin.emit()
        else:
            self.libera()

    @Slot()
    def libera(self):
        self._ocupado = time.monotonic()
        self._poe(False, False)

    @Slot()
    def escurece(self):
        self._poe(True, True)

    @Slot()
    def toca(self):
        """Escuro: o primeiro toque so acorda (se ligado nas preferencias); o seguinte sai."""
        if self._escuro and prefs()["dois_toques"]:
            self._entrou = time.monotonic()
            self._poe(True, False)
        else:
            self.fecha()

    def _poe_impedido(self, v):
        if v != self._impedido:
            self._impedido = v
            self.impedidoMudou.emit()

    aberto = Property(bool, lambda s: s._aberto, notify=mudou)
    escuro = Property(bool, lambda s: s._escuro, notify=mudou)
    antiburn = Property(bool, lambda s: s._antiburn, notify=mudou)
    impedido = Property(bool, lambda s: s._impedido, _poe_impedido, notify=impedidoMudou)   # a tela diz: camera aberta, editando...
