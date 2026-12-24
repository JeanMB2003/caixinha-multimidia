"""Busca no YouTube Music pelo app YT Music da caixinha. A API dele so responde com o app aberto: fechado, qualquer pedido abre."""
import threading

from PySide6.QtCore import Property, QObject, Qt, Signal, Slot

from nucleo import ytm_abre, ytmusic


class Musica(QObject):
    mudou = Signal()
    _na_tela = Signal(object)

    def __init__(self, cx):
        super().__init__(cx)
        self.cx, self._r, self._estado, self._n, self._q = cx, [], "", 0, ""
        self._na_tela.connect(lambda f: (f(), self.mudou.emit()), Qt.QueuedConnection)

    def _acorda(self, abrindo=None, calado=False):
        """App fechado: abre na barra, sem tapar a tela, e espera (fora da linha da tela)."""
        def abre():
            self._na_tela.emit(lambda: (self.cx.acoes.faz("abrir_minimizado", "ytmusic"), abrindo and abrindo()))
        ytm_abre.acorda(abre, calado)

    @Slot(str)
    def busca(self, q):
        q = q.strip()
        self._n += 1
        n, self._q = self._n, q
        self._estado = ("abrindo" if ytm_abre.acordando() else "buscando") if q else ""
        if not q:
            self._r = []
        self.mudou.emit()

        def f():
            try:
                self._acorda(lambda: setattr(self, "_estado", "abrindo") if self._estado == "buscando" else None, True)
                if n != self._n:        # ja pediram outra enquanto abria
                    return
                r = [{"id": i["id"], "t": i["t"], "a": i["a"], "capa": f"https://i.ytimg.com/vi/{i['id']}/mqdefault.jpg"}
                     for i in ytmusic.ytm_itens(ytmusic.ytm("POST", "/api/v1/search", {"query": q}), 12)]
                e = "" if r else "nada"
            except Exception as x:
                r, e = [], "fechado" if isinstance(x, ytm_abre.NaoAbriu) or ytm_abre.fechado(x) else "erro"
            self._na_tela.emit(lambda: (setattr(self, "_r", r), setattr(self, "_estado", e)) if n == self._n else None)
        if q:
            threading.Thread(target=f, daemon=True).start()

    @Slot(str, bool)
    def toca(self, i, ja):
        it = next((x for x in self._r if x["id"] == i), {"t": ""})

        def f():
            try:
                self._acorda()
                ytmusic.ytm_tocar(i, ja)
                self.cx.aviso.emit(("Tocando: " if ja else "Na fila: ") + it["t"])
            except Exception as e:
                self._falhou(e)
        threading.Thread(target=f, daemon=True).start()

    def _falhou(self, e):
        print("musica:", type(e).__name__, flush=True)
        self.cx.aviso.emit("O YT Music não abriu" if isinstance(e, ytm_abre.NaoAbriu) else "O YT Music não respondeu")

    def pede(self, q):
        """Quíron ou Home Assistant: busca e toca a primeira."""
        def f():
            try:
                self._acorda(lambda: self.cx.aviso.emit("Abrindo o YT Music…"))
                it = ytmusic.ytm_itens(ytmusic.ytm("POST", "/api/v1/search", {"query": q}))
                if it:
                    ytmusic.ytm_tocar(it[0]["id"], True)
                self.cx.aviso.emit("Tocando: " + it[0]["t"] if it else "Não achei " + q)
            except Exception as e:
                self._falhou(e)
        threading.Thread(target=f, daemon=True).start()

    resultados = Property("QVariantList", lambda s: s._r, notify=mudou)
    estado = Property(str, lambda s: s._estado, notify=mudou)
