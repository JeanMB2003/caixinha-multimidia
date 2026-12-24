"""A lista de avisos e a regra de quem pode aparecer na tela. Quem traz os avisos: cameras.py (Frigate e Home Assistant) e apps.py.
O que ja foi guardado muda no lugar: um aviso por camera, um por conversa."""
import time

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

GRUPOS = {"cam": ("Câmeras", "videocam", "#5A4BC0"), "casa": ("Casa", "home", "#C2571A"), "caixinha": ("Caixinha", "smart_display", "#5F6B8A")}


class Avisos(QObject):
    mudou = Signal()
    chega = Signal(str, bool)     # id, e se ja estava na tela (so atualiza)
    some = Signal(str)
    entrouNaTela = Signal(str)    # o cartao apareceu mesmo, e depois sumiu: a telinha acompanha (acoes/telinha.py)
    foraDaTela = Signal(str)
    recolhe = Signal(str)         # dispensado na telinha: o cartao sai daqui; o aviso continua na lista
    atualizou = Signal(str)       # o mesmo aviso, com algo novo (o evento da camera terminou)

    def __init__(self, cx, prefs):
        super().__init__(cx)
        self.cx, self.prefs, self._l, self._mudos = cx, prefs, [], {}
        self._t = QTimer(self, interval=30000)
        self._t.timeout.connect(self.mudou)     # "ha 5 min" anda sozinho
        self._t.start()

    def poe(self, a, mostra=True, urgente=False):
        """a: id, grupo, titulo, texto e, se tiver, icone, cor, app, img, cam, evento, acoes [[id, texto]], resp, faz(qual, texto), segundos."""
        g = GRUPOS.get(a["grupo"], (a.get("nome") or a["grupo"], "notifications", "#5F6B8A"))
        velho = self.acha(a["id"])
        n = {"texto": "", "app": "", "img": "", "cam": "", "evento": "", "inicio": 0, "fim": 0, "acoes": [], "resp": False, "faz": None, "segundos": 8,
             "gnome": g[0], "icone": g[1], "cor": g[2], **a, "em": time.time()}
        self._l = [n] + [x for x in self._l if x["id"] != a["id"]][:59]
        self.mudou.emit()
        calado = self.prefs.calado and not (urgente and self.prefs.p["dnd_cam_urgente"])
        if mostra and not calado:
            self.chega.emit(a["id"], bool(velho))
        return n

    def atualiza(self, i, **k):
        """Muda um aviso sem chamar atencao de novo."""
        a = self.acha(i)
        if a:
            a.update(k)
            self.mudou.emit()
            self.atualizou.emit(i)

    @Slot(str)
    def dentro(self, i):
        self.entrouNaTela.emit(i)

    @Slot(str)
    def fora(self, i):
        self.foraDaTela.emit(i)

    def diz(self):
        """Resumo para falar: de quem e o titulo. O texto das mensagens fica so na tela."""
        n = len(self._l)
        return "Nenhum aviso." if not n else f"{n} avisos. " * (n > 1) + " ".join(f"{a['gnome']}: {str(a['titulo'])[:60]}." for a in self._l[:3]) + (f" E mais {n - 3}." if n > 3 else "")

    def acha(self, i):
        return next((x for x in self._l if x["id"] == i), None)

    # -- cameras em silencio
    def muda(self, cam):
        return self._mudos.get(cam, 0) > time.time()

    @Slot(str, int)
    def silencia(self, cam, minutos):
        self._mudos[cam] = time.time() + minutos * 60
        self.cx.aviso.emit(f"Câmera em silêncio por {minutos // 60} hora" if minutos == 60 else f"Câmera em silêncio por {minutos} min")

    # -- botoes
    @Slot(str)
    def tira(self, i):
        a = self.acha(i)
        if a:
            self._l.remove(a)
            if a["faz"]:
                a["faz"]("", "")          # avisa o app que o aviso foi dispensado
            self.some.emit(i)
            self.mudou.emit()

    def saiu(self, i):
        """O proprio app tirou o aviso dele."""
        a = self.acha(i)
        if a:
            self._l.remove(a)
            self.some.emit(i)
            self.mudou.emit()

    @Slot()
    @Slot(str)
    def limpa(self, grupo=""):
        for a in [x for x in self._l if not grupo or x["grupo"] == grupo]:
            self.tira(a["id"])

    @Slot(str, str)
    @Slot(str, str, str)
    def usa(self, i, qual, texto=""):
        """Botao de um aviso (ou "responder", com o texto)."""
        a = self.acha(i)
        if not a:
            return
        if a["faz"] and qual:
            a["faz"](qual, texto)
        self.saiu(i)

    @staticmethod
    def _quando(t):
        s = time.time() - t
        return "agora" if s < 60 else f"há {int(s // 60)} min" if s < 3600 else time.strftime("%H:%M" if time.localtime(t).tm_yday == time.localtime().tm_yday else "%d/%m %H:%M", time.localtime(t))

    lista = Property("QVariantList", lambda s: [{**{k: v for k, v in a.items() if k != "faz"}, "quando": s._quando(a["em"])} for a in s._l], notify=mudou)
