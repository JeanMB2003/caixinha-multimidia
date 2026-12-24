"""A caixinha e a telinha juntas: descanso, Modo Musica (e a cena) e avisos entram e saem nas duas ao mesmo tempo.
Daqui para la: caixinha_bt.py ("central") publica em telinha/central e telinha/aviso. De la para ca: a acao "telinha", pelo D-Bus."""
import json
import queue
import socket
import threading
import urllib.request

from PySide6.QtCore import QTimer

from acoes.midia import API
from musica.modo import PORTA


def onde():
    """Meu endereco na rede da casa, para a telinha pedir o ritmo da musica."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))     # UDP: nada e enviado, so escolhe a placa de rede
            return f"{s.getsockname()[0]}:{PORTA}"
    except OSError:
        return ""


class Juntas:
    def __init__(self, cx, ds, mm):
        self.cx, self.ds, self.mm, self.ult = cx, ds, mm, None
        self.fila = queue.Queue()       # uma mensagem por vez, na ordem: "abriu" nunca chega depois de "fechou"
        threading.Thread(target=self._manda, daemon=True).start()
        ds.mudou.connect(self._estado)
        mm.mudou.connect(self._estado)
        cx.avisos.entrouNaTela.connect(self._aviso)
        cx.avisos.foraDaTela.connect(lambda i: self.fila.put({"fecha": i}))
        cx.acoes.junta({"telinha": self._pedido})
        QTimer.singleShot(3000, self._estado)

    def _manda(self):
        while True:
            d = self.fila.get()
            try:
                q = urllib.request.Request(API + "/comando", data=json.dumps({"comando": "central", "valor": d}).encode(), headers={"Content-Type": "application/json"}, method="POST")
                urllib.request.urlopen(q, timeout=4).read()
            except Exception as e:
                print("telinha:", type(e).__name__, flush=True)

    def _estado(self):
        e = {"descanso": 2 if self.ds._escuro else 1 if self.ds._aberto else 0, "musica": self.mm._aberto, "cena": self.mm._cena, "som": onde()}
        if e != self.ult:
            self.ult = e
            self.fila.put({"estado": e})

    def _aviso(self, i):
        a = self.cx.avisos.acha(i)
        if a:
            self.fila.put({"aviso": {"id": i, "titulo": a["titulo"], "texto": a["texto"], "cor": a["cor"].lstrip("#"), "cam": a["cam"], "s": int(a["segundos"] or 8)}})

    def _pedido(self, v):
        """O que a pessoa fez na telinha: {"musica": bool}, {"cena": n}, {"descanso": false} ou {"aviso_fecha": id}."""
        try:
            d = json.loads(v)
        except ValueError:
            return "pedido invalido"
        if "musica" in d:
            self.cx.acoes.tela.emit("modo_musica", "abrir" if d["musica"] else "sair")
        if "cena" in d:
            self.cx.acoes.tela.emit("modo_musica", str(int(d["cena"])))
        if d.get("descanso") is False:
            self.ds.acende() if self.ds._tranca() else self.ds.fecha()       # com PIN, so acende: a senha e na tela grande
        if d.get("aviso_fecha"):
            self.cx.avisos.recolhe.emit(str(d["aviso_fecha"]))
        self.ult = None
        QTimer.singleShot(1200, self._estado)        # confirma como ficou, mesmo que nada tenha mudado
