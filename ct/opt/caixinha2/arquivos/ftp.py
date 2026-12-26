"""O objeto "fp" da tela: liga, desliga e configura o acesso por FTP. Quem faz e o servico caixinha-bt (pc_mais.Ftp), por um soquete local."""
import json
import os
import socket
import threading

from PySide6.QtCore import Property, QObject, Qt, QTimer, Signal, Slot

from acoes.lista import liga
from arquivos import disco

SOQ = os.environ.get("CX_FTP", "/run/som/ftp.sock")
PASTAS = {"Músicas": "musicas", "Vídeos": "videos", "Documentos": "documentos", "Imagens": "imagens", "Downloads": "baixados"}


def fala(d):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(12)
        s.connect(SOQ)
        s.sendall(json.dumps(d).encode() + b"\n")
        r = s.makefile("rb").readline()
    return json.loads(r)


def meu_ip():
    """O endereco desta caixinha na rede da casa (nada e enviado: so pergunta ao sistema qual saida ele usaria)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 9))
            return s.getsockname()[0]
    except OSError:
        return ""


class Ftp(QObject):
    mudou = Signal()
    _na_tela = Signal(object)

    def __init__(self, cx, arq):
        super().__init__(cx)
        self.arq, self._e, self._senha, self._vendo = arq, {}, "", {}
        self._na_tela.connect(lambda f: f(), Qt.QueuedConnection)
        t = QTimer(self); t.timeout.connect(lambda: self._vendo and self._pede({})); t.start(3000)
        cx.acoes.junta({"ftp": lambda v: self.muda(json.dumps({"ligado": liga(v, bool(self._e.get("ligado")))}))})
        QTimer.singleShot(6000, lambda: self._pede({}))

    def _pede(self, d):
        def f():
            try:
                r = {**fala(d), "ip": meu_ip()}
            except (OSError, ValueError):
                r = {"erro_pedido": "O serviço do FTP não respondeu"}
            self._na_tela.emit(lambda: self._chegou(r, bool(d)))
        threading.Thread(target=f, daemon=True).start()

    def _chegou(self, r, pediu):
        e = r.pop("erro_pedido", "")
        if e:
            if pediu:
                self.arq.aviso.emit(e)
            elif not self._e:
                self.mudou.emit()
            return
        self._senha = r.pop("senha", "") or self._senha      # a senha nova so existe aqui, ate sair da pagina
        self._e = r
        self.mudou.emit()

    @Slot(str)
    def muda(self, j):
        self._pede(json.loads(j))

    @Slot(str, bool, bool)
    def vendo(self, quem, sim, inteira):
        """Quem esta olhando (o app Arquivos e os Ajustes podem estar abertos juntos). inteira: a pagina que mostra a senha nova."""
        antes = quem in self._vendo
        self._vendo.pop(quem, None)
        if sim:
            self._vendo[quem] = inteira
            if not antes:
                self._pede({})
        if self._senha and not any(self._vendo.values()):
            self._senha = ""
            self.mudou.emit()

    @Slot(str, result=str)
    def onde(self, nome):
        return disco.pasta(PASTAS[nome]) if nome in PASTAS else ""

    e = Property("QVariantMap", lambda s: s._e, notify=mudou)
    senha = Property(str, lambda s: s._senha, notify=mudou)
    pastas = Property("QVariantList", lambda s: list(PASTAS), constant=True)
