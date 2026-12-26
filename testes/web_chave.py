#!/usr/bin/env python3
"""A chave da Caixinha Web (ajustes/web.py), com comandos de mentira: nunca toca no servico de verdade. Precisa de PySide6.

    QT_QPA_PLATFORM=offscreen python3 testes/web_chave.py"""
import os
import sys
import time
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ct/opt/caixinha2"))
from PySide6.QtCore import QCoreApplication, QObject, Signal  # noqa: E402

from ajustes import web  # noqa: E402

app = QCoreApplication.instance() or QCoreApplication([])
L, D = "/bin/systemctl enable --now caixinha-web.service", "/bin/systemctl disable --now caixinha-web.service"


class Cx(QObject):
    aviso = Signal(str)


class Chave(unittest.TestCase):
    def setUp(self):
        self.ligada, self.atende, self.falha, self.feitos, self.sudo, self.ditos = True, True, False, [], f"    (root) NOPASSWD: {L}\n    (root) NOPASSWD: {D}\n", []
        self.guarda = web.roda, web.responde, web.ESPERA
        web.roda, web.responde, web.ESPERA = self.roda, lambda: self.ligada and self.atende, .5
        self.cx = Cx()
        self.cx.aviso.connect(self.ditos.append)
        self.w = web.Web(self.cx)

    def tearDown(self):
        web.roda, web.responde, web.ESPERA = self.guarda

    def roda(self, *c, t=30):
        r = types.SimpleNamespace(stdout="", returncode=0)
        if c[:3] == ("sudo", "-n", "-l"):
            r.stdout = self.sudo
        elif c[1] == "show":
            r.stdout = f"LoadState=loaded\nActiveState={'active' if self.ligada else 'inactive'}\n"
        else:
            self.feitos.append(" ".join(c[2:]))
            if self.falha:
                r.returncode = 1
            else:
                self.ligada = "enable" in c
        return r

    def ate(self, f):
        fim = time.monotonic() + 5
        while not f() and time.monotonic() < fim:
            app.processEvents()
            time.sleep(.01)
        self.assertTrue(f())

    def abre(self):
        self.w.le()
        self.ate(lambda: self.w._e["ip"] or self.w._e["tem"])

    def test_desliga_e_liga(self):
        self.abre()
        self.assertTrue(self.w._e["pode"] and self.w._e["ligada"])
        for sim, c in ((False, D), (True, L)):
            self.w.liga(sim)
            self.assertTrue(self.w._e["indo"])
            self.w.liga(not sim)      # tocar de novo no meio nao vale
            self.ate(lambda: not self.w._e["indo"])
            self.assertEqual((self.w._e["ligada"], self.feitos[-1]), (sim, c))
        self.assertEqual((self.feitos, self.ditos), ([D, L], []))

    def test_sem_permissao_nao_faz_nada(self):
        for s in ("", "    (ALL : ALL) ALL\n", f"    (root) NOPASSWD: {L}\n"):
            self.sudo = s
            self.w = web.Web(self.cx)
            self.abre()
            self.assertFalse(self.w._e["pode"])
            self.w.liga(False)
            self.assertEqual((self.feitos, self.w._e["indo"]), ([], False))

    def test_as_duas_na_mesma_linha(self):
        self.sudo = f"    (root) NOPASSWD: {L}, {D}\n"
        self.assertTrue(web.pode())

    def test_ligou_mas_nao_responde(self):
        self.ligada = self.atende = False
        self.abre()
        self.w.liga(True)
        self.ate(lambda: not self.w._e["indo"])
        self.assertEqual((self.feitos, self.w._e["ligada"], self.ditos), ([L, D], False, ["A Caixinha Web não ligou"]))

    def test_nao_desligou(self):
        self.falha = True
        self.abre()
        self.w.liga(False)
        self.ate(lambda: not self.w._e["indo"])
        self.assertEqual((self.w._e["ligada"], self.ditos), (True, ["A Caixinha Web não desligou"]))


if __name__ == "__main__":
    unittest.main()
