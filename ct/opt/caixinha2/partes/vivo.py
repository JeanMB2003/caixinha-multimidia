"""Monitor ligado ou tirado com a interface aberta (monitor_vivo.cpp). Sem a libmonitor.so, ou fora da tela de verdade, nao faz nada.

O servidor toca /mnt/estacao/monitor quando um cabo muda; a biblioteca espera assentar, pergunta a placa e conta aqui uma versao nova."""
import ctypes
import os

from PySide6.QtCore import QObject, QTimer

from ajustes import modo_tela
from partes import apagado

AVISO = os.environ.get("CX_AVISO_MONITOR", "/mnt/estacao/monitor")
ESPERA = int(os.environ.get("CX_VIVO_ESPERA", 20000))      # ms: a partida acaba antes de isto entrar em cena
CALMA = int(os.environ.get("CX_VIVO_CALMA", 8000))         # ms sem cair depois de uma troca


def carrega(caminho):
    b = ctypes.CDLL(caminho)
    b.cx_mon_inicia.argtypes = b.cx_mon_liga.argtypes = b.cx_mon_desliga.argtypes = [ctypes.c_char_p]
    b.cx_mon_lista.argtypes = [ctypes.c_char_p, ctypes.c_int]
    b.cx_mon_taxa.argtypes = [ctypes.c_char_p, ctypes.c_int]
    return b


class Vivo(QObject):
    """abre() poe no ar a janela de cada monitor que apareceu; fecha(nome) tira a dele. Os dois sao do painel.py."""

    def __init__(self, app, lib, abre, fecha, carrega=carrega, olho=apagado.Olho):
        super().__init__(app)
        self.app, self.lib, self.abre, self.fecha, self.carrega = app, lib, abre, fecha, carrega
        self.b, self.v, self.olho, self._olho = None, 0, None, olho
        # quem deixou este arquivo caiu no meio de uma troca. Vale so para esta compilacao: uma nova ganha outra chance
        self.trava = os.path.join(os.path.dirname(modo_tela.ARQ), "monitor-vivo-caiu")
        self.relogio = QTimer(self, interval=700)
        self.relogio.timeout.connect(self.confere)
        self.calma = QTimer(self, interval=CALMA, singleShot=True)
        self.calma.timeout.connect(self._solta)
        QTimer.singleShot(ESPERA, self, self.comeca)

    def _selo(self):
        return str(os.stat(self.lib).st_mtime_ns)

    def comeca(self):
        if self.b:      # a troca de taxa pode ter pedido antes da hora
            return
        try:
            if not os.path.exists(self.lib):
                return
            if os.path.exists(self.trava):
                with open(self.trava) as f:
                    if f.read() == self._selo():
                        print("monitor ao vivo: desligado, a interface caiu numa troca (apague", self.trava, "para tentar de novo)", flush=True)
                        return
                os.remove(self.trava)
            b = self.carrega(self.lib)
            if b.cx_mon_inicia(AVISO.encode()):
                self.olho = self._olho()
                self.b, self.v = b, (b.cx_mon_versao(), self.olho.v)
                self.olho.comeca()
                self.relogio.start()
            print("monitor ao vivo:", "pronto" if self.b else "nao serve nesta tela", flush=True)
        except Exception as e:
            print("monitor ao vivo:", type(e).__name__, e, flush=True)

    def procura(self):
        """Pergunta a placa agora (botao Procurar). False: aqui nao da."""
        if self.b:
            self.b.cx_mon_procura()
        return bool(self.b)

    def taxa(self, porta, hz):
        """Troca so o ritmo do monitor, com tudo aberto. hz 0 = o dele. Devolve o que ficou; 0 = aqui nao da."""
        self.comeca()
        if not self.b:
            return 0
        self._arma()
        r = self.b.cx_mon_taxa(porta.encode(), hz)
        print("monitor ao vivo:", porta, f"agora em {r} Hz" if r else f"nao foi para {hz} Hz", flush=True)
        return r

    def lista(self):
        t = ctypes.create_string_buffer(2048)
        if not self.b.cx_mon_lista(t, len(t)):
            return {}
        return {p[0]: p[1] == "1" for p in (x.split() for x in t.value.decode().splitlines()) if len(p) == 4}

    def confere(self):
        v = (self.b.cx_mon_versao(), self.olho.v)
        if v == self.v:
            return
        self.v = v
        try:
            self._arma()      # ja aqui: a primeira queda na placa foi ao ler a lista de telas, antes de por ou tirar
            ha = self.lista()
            if not ha:      # nada mudou no cabo desde a partida: a lista ainda esta vazia. Pergunta a placa, e a resposta volta aqui
                self.procura()
                return
            dela = self.app.primaryScreen().name()
            achou = {n: x and (n == dela or n not in modo_tela.APAGADOS) for n, x in ha.items()}      # desligado no botao = sem cabo
            extras = [s.name() for s in self.app.screens() if s.name() != dela]
            for n in [n for n in extras if achou.get(n) is False]:
                self.tira(n)
                extras.remove(n)
            if modo_tela.segunda().get("ligada") is True:
                for n in sorted(achou):      # quantos cabos houver, cada um vira uma tela da lista
                    if achou[n] and n != dela and n not in extras and not modo_tela.fora(n):
                        self.poe(n)
        except Exception as e:
            print("monitor ao vivo:", type(e).__name__, e, flush=True)

    def _arma(self):
        with open(self.trava, "w") as f:
            f.write(self._selo())
        self.calma.start()

    def _solta(self):
        try:
            os.remove(self.trava)
        except OSError:
            pass

    def poe(self, n):
        ok = self.b.cx_mon_liga(n.encode())
        print("monitor ao vivo:", n, "ligado" if ok else "nao abriu", flush=True)
        if ok:
            self.abre()

    def tira(self, n):
        self._arma()      # a pagina tambem chama
        self.fecha(n)
        print("monitor ao vivo:", n, "tirado" if self.b.cx_mon_desliga(n.encode()) else "nao saiu", flush=True)

    def fim(self):
        self.relogio.stop()
        if self.b:
            self.olho.fim()
            self.b.cx_mon_fim()
        self._solta() if self.calma.isActive() else None
