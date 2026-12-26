#!/usr/bin/env python3
"""Monitor ligado e tirado com a interface aberta: as decisoes de partes/vivo.py, com placa e monitores de mentira. Precisa de PySide6.

    sh ct/opt/caixinha2/compila-monitor.sh ../../../testes/monitor_vivo_prova.cpp /tmp/prova.so
    QT_QPA_PLATFORM=offscreen python3 testes/monitor_vivo.py [/tmp/prova.so]
Com a biblioteca, telas de mentira entram e saem pelo mesmo caminho, e ela se recusa a agir fora do eglfs. A troca na placa so se prova na tela."""
import os
import sys
import tempfile
import unittest

T = tempfile.mkdtemp()
os.environ.update(CX_VAR=T, CX_VIVO_ESPERA="0", CX_VIVO_CALMA="150", CX_AVISO_MONITOR=T + "/aviso", XDG_RUNTIME_DIR=T, PYTHONDONTWRITEBYTECODE="1")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ct/opt/caixinha2"))
from PySide6.QtCore import QEventLoop, QObject, QTimer  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402

from ajustes import modo_tela  # noqa: E402
from partes import apagado, vivo  # noqa: E402

LIB, REAL = T + "/lib.so", sys.argv.pop(1) if len(sys.argv) > 1 else ""


def espera(ms):
    e = QEventLoop()
    QTimer.singleShot(ms, e.quit)
    e.exec()


class Tela:
    def __init__(self, n):
        self.n = n

    def name(self):
        return self.n


class App(QObject):
    def __init__(self, *n):
        super().__init__()
        self.t = [Tela(x) for x in n]

    def screens(self):
        return self.t

    def primaryScreen(self):
        return self.t[0]


class Placa:
    def __init__(self, app, passos, serve=1, abre=1):
        self.app, self.passos, self.serve, self.abre, self.v, self.txt = app, passos, serve, abre, 0, ""

    def cx_mon_inicia(self, a):
        self.aviso = a
        return self.serve

    def cx_mon_versao(self):
        return self.v

    def cx_mon_procura(self):
        self.passos.append("procura")

    def cx_mon_fim(self):
        self.passos.append("fim")

    def cx_mon_lista(self, para, tam):
        para.value = self.txt.encode()
        return 1

    def cx_mon_liga(self, n):
        self.passos.append("liga " + n.decode())
        if self.abre:
            self.app.t.append(Tela(n.decode()))
        return self.abre

    def cx_mon_desliga(self, n):
        self.passos.append("desliga " + n.decode())
        self.app.t = [t for t in self.app.t if t.n != n.decode()]
        return 1


class MonitorVivo(unittest.TestCase):
    def monta(self, *telas, ligada=True, **k):
        open(LIB, "w").close()
        if os.path.exists(T + "/monitor-vivo-caiu") and not k.pop("deixa", False):
            os.remove(T + "/monitor-vivo-caiu")
        modo_tela._segunda_grava({"ligada": ligada, "tenta": 0})
        self.p, self.app = [], App("HDMI3", *telas)
        self.b = Placa(self.app, self.p, **k)
        self.d6, self.cabos, self.buscas = 1, {"DP4": b"a" * 128}, 0
        self.x = vivo.Vivo(self.app, LIB, lambda: self.p.append("abre"), lambda *n: self.p.append("fecha"), lambda c: self.b,
                           lambda: apagado.Olho(lambda: dict(self.cabos), self.acha, lambda p: self.d6, 999))
        self.x.relogio.setInterval(5)
        espera(20)

    def muda(self, txt):
        self.b.txt, self.b.v = txt, self.b.v + 1
        espera(30)

    def acha(self, e):
        self.buscas += 1
        return "i2c"

    def botao(self, *valores):
        for self.d6 in valores:
            self.x.olho.passo()
        espera(30)

    def test_botao_desliga_e_volta(self):
        self.monta("DP4")
        self.b.txt = "DP2 0 0 0\nDP4 1 2560 1080\n"
        self.botao(1, 5)
        self.assertEqual(self.p, [])      # uma leitura so nao vale
        self.botao(5)
        self.assertEqual(self.p, ["fecha", "desliga DP4"])
        self.botao(5, None, None)      # continua fora, mesmo sem responder
        self.assertEqual(len(self.p), 2)
        self.muda(self.b.txt)      # aviso da placa com ele desligado: nao volta
        self.assertEqual(len(self.p), 2)
        self.botao(1)
        self.assertEqual(self.p[2:], ["liga DP4", "abre"])
        self.assertEqual(self.buscas, 1)

    def test_economia_e_mudo_ficam(self):
        self.monta("DP4")
        self.b.txt = "DP4 1 2560 1080\n"
        self.botao(2, 3, 4, 4, None, None, 5, 4, 5, 1)
        self.assertEqual(self.p, [])

    def test_desligado_tira_o_cabo_e_volta(self):
        self.monta("DP4")
        self.b.txt = "DP4 1 2560 1080\n"
        self.botao(5, 5)
        self.cabos = {}
        self.muda("DP4 0 0 0\n"); self.botao(None)
        self.assertEqual(modo_tela.APAGADOS, frozenset())
        self.cabos = {"DP4": b"a" * 128}
        self.muda("DP4 1 2560 1080\n")
        self.assertEqual(self.p, ["fecha", "desliga DP4", "liga DP4", "abre"])

    def test_lista_do_som(self):
        import json
        from ajustes import conjunto
        self.monta("DP4")
        self.botao(5, 5)
        with open(apagado.NOMES) as f:
            self.assertEqual(json.load(f), [conjunto.edid(b"a" * 128)[0]])
        self.x.fim()
        with open(apagado.NOMES) as f:
            self.assertEqual(json.load(f), [])

    def test_liga(self):
        self.monta()
        self.muda("DP2 0 0 0\nDP4 1 2560 1080\n")
        self.assertEqual(self.p, ["liga DP4", "abre"])
        self.muda("DP2 0 0 0\nDP4 1 2560 1080\n")      # aviso repetido: nada
        self.assertEqual(len(self.p), 2)

    def test_tira_fecha_antes(self):
        self.monta("DP4")
        self.muda("DP4 0 0 0\n")
        self.assertEqual(self.p, ["fecha", "desliga DP4"])

    def test_tira_e_volta(self):
        self.monta("DP4")
        for i in range(3):
            self.muda("DP4 0 0 0\n"); self.muda("DP4 1 2560 1080\n")
        self.assertEqual(self.p, ["fecha", "desliga DP4", "liga DP4", "abre"] * 3)

    def test_troca_de_porta(self):
        self.monta("DP4")
        self.muda("DP2 1 1920 1080\nDP4 0 0 0\n")
        self.assertEqual(self.p, ["fecha", "desliga DP4", "liga DP2", "abre"])

    def test_quantos_houver(self):
        self.monta("DP4")
        self.muda("DP1 1 1080 1920\nDP2 1 1920 1080\nDP4 1 2560 1080\n")
        self.assertEqual(self.p, ["liga DP1", "abre", "liga DP2", "abre"])

    def test_segundo_desligado_nos_ajustes(self):
        self.monta(ligada=False)
        self.muda("DP4 1 2560 1080\n")
        self.assertEqual(self.p, [])

    def test_nao_abriu(self):
        self.monta(abre=0)
        self.muda("DP4 1 2560 1080\n")
        self.assertEqual(self.p, ["liga DP4"])

    def test_trava_antes_de_ler_as_telas(self):
        self.monta("DP4")
        visto = []
        self.app.screens = lambda: visto.append(os.path.exists(self.x.trava)) or self.app.t
        self.muda("DP4 1 2560 1080\n")
        self.assertEqual(visto[:1], [True])

    @unittest.skipUnless(REAL, "sem a biblioteca")
    def test_tela_sai_da_lista_e_volta(self):
        from PySide6.QtGui import QWindow
        b, eu, idas = vivo.ctypes.CDLL(os.path.abspath(REAL)), QGuiApplication.instance(), []
        eu.screenRemoved.connect(lambda s: idas.append((s.name(), len(eu.screens()))))
        dela = eu.primaryScreen().name()
        for i in range(30):
            b.prova_poe()
            self.assertEqual([s.name() for s in eu.screens()], [dela, "FALSA"])
            w = QWindow()
            w.setScreen(eu.screens()[1])
            w.show()
            escondida = QWindow()
            escondida.setScreen(eu.screens()[1])
            espera(2)
            b.prova_tira(0)
            espera(2)
            self.assertEqual([s.name() for s in eu.screens()], [dela])
            self.assertFalse(w.isVisible())
            self.assertEqual((w.screen().name(), escondida.screen().name()), (dela, dela))
        self.assertEqual(idas, [("FALSA", 1)] * 30)

    def test_resposta_vazia_nao_tira(self):
        self.monta("DP4")
        self.muda("")
        self.assertEqual(self.p, ["procura"])      # so pergunta de novo

    def test_fora_do_eglfs(self):
        self.monta(serve=0)
        self.assertFalse(self.x.procura())
        self.assertFalse(self.x.relogio.isActive())

    def test_caiu_na_troca(self):
        self.monta()
        self.muda("DP4 1 2560 1080\n")
        self.assertTrue(os.path.exists(self.x.trava))      # caisse agora, ficava
        y = vivo.Vivo(self.app, LIB, None, None, lambda c: self.b)
        espera(20)
        self.assertIsNone(y.b)
        espera(200)
        self.assertFalse(os.path.exists(self.x.trava))      # ficou firme
        with open(self.x.trava, "w") as f:
            f.write("outra compilacao")
        z = vivo.Vivo(self.app, LIB, None, None, lambda c: self.b)
        espera(20)
        self.assertIsNotNone(z.b)

    def test_sem_biblioteca(self):
        self.monta()
        w = vivo.Vivo(self.app, T + "/nao-existe.so", None, None, lambda c: self.fail())
        espera(20)
        self.assertFalse(w.procura())
        w.fim()

    @unittest.skipUnless(REAL, "sem a biblioteca")
    def test_biblioteca_de_verdade(self):
        b = vivo.carrega(os.path.abspath(REAL))
        self.assertEqual(b.cx_mon_inicia(b""), 0)
        self.assertEqual(b.cx_mon_liga(b"DP4"), 0)
        self.assertEqual(b.cx_mon_desliga(b"HDMI3"), 0)
        b.cx_mon_fim()


if __name__ == "__main__":
    app = QGuiApplication([])
    unittest.main()
