#!/usr/bin/env python3
"""Quem e cada monitor e o que fica guardado (ajustes/conjunto.py, modo_tela.py e as contas do QML). Roda no PC, sem PySide6; precisa do node.

    python3 testes/monitores_guardados.py"""
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

C2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/ct/opt/caixinha2"
sys.path.insert(0, C2)
from ajustes import conjunto, modo_tela, toque  # noqa: E402

NODE = r"""
const fs = require("fs"), vm = require("vm"), C = {}; vm.createContext(C)
for (const a of ["monitores/monitores.js", "ajustes/Encaixe.js"]) vm.runInContext(fs.readFileSync(process.argv[1] + "/qml/" + a, "utf8"), C)
C.solta = (m, id, x, y) => C.gruda(m, id, x, y, C.mesaValida)
require("readline").createInterface({ input: process.stdin }).on("line", l => { const [f, a] = eval(l); console.log(JSON.stringify(C[f](...a))) })"""


def edid(nome=b"", serie=b"", n=0):
    b = bytearray(b"\x00" + b"\xff" * 6 + b"\x00" + bytes(248))
    b[12:16] = n.to_bytes(4, "little")
    b[54] = 1      # o primeiro bloco e a resolucao, nao texto
    for o, t, x in ((72, 0xfc, nome), (90, 0xff, serie)):
        b[o:o + 5] = bytes((0, 0, 0, t if x else 0x10, 0))
        b[o + 5:o + 18] = (x + b"\n").ljust(13)[:13]
    return bytes(b)


class Guardados(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.no = subprocess.Popen(["node", "-e", NODE, C2], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.no.stdin.close()
        cls.no.wait()
        cls.no.stdout.close()

    def conta(self, f, *a):
        self.no.stdin.write(json.dumps([f, a]) + "\n")
        self.no.stdin.flush()
        return json.loads(self.no.stdout.readline())

    def mesa(self, casa=(720, 1280, 270), porta="DP4", lg="LG-1"):
        return conjunto.monta([("HDMI3", 1920, 1080, "MINI-HDMI", "MINI-1"), (porta, 1600, 900, "LG HDR WFHD", lg)], casa)

    def poe(self, mesa, x, y, principal="HDMI3"):
        d = conjunto.guarda({}, conjunto.troca(mesa, [{"id": "HDMI3", "x": 0, "y": 0}, {"id": mesa["mons"][1]["id"], "x": x, "y": y}], principal), self.conta)
        return json.loads(json.dumps(d))

    def lugar(self, mesa, todas):
        m = conjunto.arruma(mesa, todas, self.conta)
        return m["principal"], m["mons"][1]["x"], m["mons"][1]["y"]

    def test_um_monitor_igual_a_antes(self):
        m = conjunto.monta([("HDMI3", 1920, 1080, "X", "X-1")], (720, 1280, 270))
        antes = {"id": "HDMI3", "nome": "X", "px": [1920, 1080], "w": 720, "h": 1280, "x": 0, "y": 0, "giro": 270, "area": [0, 0, 1920, 1080]}
        self.assertEqual(m["principal"], "HDMI3")
        self.assertEqual(antes, {k: v for k, v in m["mons"][0].items() if k in antes})

    def test_edid(self):
        self.assertEqual(conjunto.edid(edid(b"LG HDR WFHD", n=77)), ("LG HDR WFHD", "77"))
        self.assertEqual(conjunto.edid(edid(b"TELA", b"ABC123", 77)), ("TELA", "ABC123"))
        for ruim in (b"", b"lixo", bytes(256), edid(b"A")[:100]):
            self.assertEqual(conjunto.edid(ruim), ("", ""))

    def test_chave_nao_depende_da_porta(self):
        a = conjunto.chaves([("HDMI3", "M", "1"), ("DP4", "LG", "2")])
        self.assertEqual(a, conjunto.chaves([("HDMI3", "M", "1"), ("DP2", "LG", "2")]))
        self.assertNotIn("2", a[1].split("-")[0])
        g = conjunto.chaves([("DP2", "LG", ""), ("DP4", "LG", "")])
        self.assertEqual(len(set(g)), 2)
        self.assertEqual(conjunto.chaves([("DP4", "", "")]), ["porta DP4"])

    def test_guarda_e_volta_mesmo_em_outra_porta(self):
        d = self.poe(self.mesa(), -1280, 200, "DP4")
        self.assertEqual(self.lugar(self.mesa(), d), ("DP4", -1280, 200))
        self.assertEqual(self.lugar(self.mesa(porta="DP2"), d), ("DP2", -1280, 200))
        self.assertEqual(self.lugar(self.mesa(lg="OUTRO-9"), d), ("HDMI3", 720, 0))      # outro monitor: outro conjunto

    def test_cada_conjunto_tem_o_seu(self):
        a, b = self.mesa(), self.mesa(lg="TV-9")
        d = conjunto.guarda(self.poe(a, -1280, 0), conjunto.troca(b, [{"id": "HDMI3", "x": 0, "y": 0}, {"id": "DP4", "x": 0, "y": -720}], "HDMI3"), self.conta)
        self.assertEqual((self.lugar(a, d), self.lugar(b, d)), (("HDMI3", -1280, 0), ("HDMI3", 0, -720)))

    def test_arquivo_velho_ou_quebrado_cai_em_lado_a_lado(self):
        m = self.mesa()
        k = self.conta("chave", [{"id": x["edid"]} for x in m["mons"]])
        bom = {"id": "MINI-1", "x": 0, "y": 0, "w": 720, "h": 1280}
        for v in (3, None, [], {}, {"mons": 3}, {"mons": [None, 1]}, {"mons": [bom]}, {"mons": [bom, {"id": "LG-1", "x": "a", "y": None}]},
                  {"mons": [bom, {"id": "LG-1", "x": 9000, "y": 0, "w": 1280, "h": 720}]}, {"mons": [bom, {"id": "LG-1", "x": 10, "y": 10, "w": 1280, "h": 720}]},
                  {"principal": "sumiu", "mons": [bom, {"id": "LG-1", "x": float("nan"), "y": 0, "w": 1, "h": 1}]}):
            self.assertEqual(self.lugar(m, {k: v}), ("HDMI3", 720, 0), v)
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(conjunto.le(t + "/nao-tem"), {})
            for x in ("", "lixo", "[]", "3", '{"a": '):
                with open(t + "/m.json", "w") as f:
                    f.write(x)
                self.assertEqual(conjunto.le(t + "/m.json"), {})

    def test_pedido_ruim_nao_guarda(self):
        m, h = self.mesa(), {"id": "HDMI3", "x": 0, "y": 0}
        for l, p in ((None, "HDMI3"), ([h], "HDMI3"), ([h, {"id": "DP4", "x": 720, "y": 0}], "DP9"), ([h, {"id": "DP4", "x": "a", "y": 0}], "HDMI3"), ([h, {"id": "DP4", "x": float("inf"), "y": 0}], "HDMI3")):
            self.assertIsNone(conjunto.troca(m, l, p))
        for x, y in ((100, 0), (5000, 0)):
            self.assertIsNone(conjunto.guarda({}, conjunto.troca(m, [h, {"id": "DP4", "x": x, "y": y}], "HDMI3"), self.conta))

    def test_caixinha_virou_continua_do_mesmo_lado(self):
        deitada = self.mesa((1600, 900, 0))
        for x, y, esperado in ((720, 0, (1600, 0)), (720, 560, (1600, 180)), (720, 280, (1600, 90)), (-1280, 0, (-1280, 0)), (0, 1280, (0, 900)), (0, -720, (0, -720)), (-560, -720, (320, -720))):
            self.assertEqual(self.lugar(deitada, self.poe(self.mesa(), x, y))[1:], esperado, (x, y))

    def test_soltar_em_qualquer_lugar_sempre_da_uma_mesa_que_vale(self):
        s = random.Random(5)
        for i in range(400):
            m = self.mesa()["mons"] + ([{"id": "TV", "w": 1280, "h": 720, "x": 2000, "y": 0}] if i % 2 else [])
            q = s.choice(m)["id"]
            r = self.conta("solta", m, q, s.randint(-4000, 4000), s.randint(-4000, 4000))
            self.assertTrue(self.conta("mesaValida", r))
            self.assertEqual([x["id"] for x in r], [x["id"] for x in m])
        m = self.mesa()["mons"]
        for x, y, e in ((760, 40, (720, 0)), (-1400, 300, (-1280, 280)), (30, -900, (0, -720)), (-50, 1500, (0, 1280)), (760, -5000, (560, -720))):
            r = self.conta("solta", m, "DP4", x, y)[1]
            self.assertEqual((r["x"], r["y"]), e, (x, y))
        # ultrawide levado so ate um pouco depois do meio da Caixinha: esquerda, e nao em cima
        m = [m[0], {**m[1], "w": 1706}]
        self.assertEqual([self.conta("solta", m, "DP4", x, 0)[1]["x"] for x in (-1000, 200)], [-1706, 720])

    def test_giro_e_tamanho_do_segundo(self):
        d = self.poe(self.mesa(), -1280, 0)
        m = conjunto.arruma(conjunto.veste(self.mesa(), d, self.conta), d, self.conta)["mons"]
        self.assertEqual([(x["w"], x["h"], x["x"], x["giro"]) for x in m], [(720, 1280, 0, 270), (1280, 720, -1280, 0)])      # nada guardado: como hoje
        d = conjunto.poe_cada(conjunto.poe_cada(d, "TV-9", 90, 70), "LG-1", 270, 100)
        m = conjunto.arruma(conjunto.veste(self.mesa(), d, self.conta), d, self.conta)["mons"]
        self.assertEqual([(x["w"], x["h"], x["x"], x["giro"]) for x in m], [(720, 1280, 0, 270), (720, 1280, -720, 270)])      # em pe, continua a esquerda
        self.assertEqual(conjunto.de_cada(d, "TV-9"), (90, 70, True))
        self.assertEqual(conjunto.nome_do_outro(d, "MINI-1"), "LG HDR WFHD")
        self.assertGreater(conjunto.veste(self.mesa(), conjunto.poe_cada({}, "LG-1", 0, 80), self.conta)["mons"][1]["w"], 1280)
        for x in (None, 3, [], {"LG-1": 3}, {"LG-1": {"giro": 45, "tam": 900}}, {"LG-1": {"giro": True, "tam": "100"}}, {"LG-1": {"giro": [], "tam": None}}):
            self.assertEqual(conjunto.de_cada({"cada": x}, "LG-1"), (0, 100, True), x)
        larga = conjunto.monta([("HDMI3", 1920, 1080, "A", "A"), ("DP4", 2560, 1080, "B", "B")], (720, 1280, 270))
        v = conjunto.veste(larga, {}, self.conta)["mons"]
        self.assertEqual([(x["w"], x["h"], x["x"]) for x in v], [(x["w"], x["h"], x["x"]) for x in larga["mons"]])

    def test_full_hd_no_ultrawide(self):
        larga = conjunto.monta([("HDMI3", 1920, 1080, "A", "A"), ("DP4", 2560, 1080, "B", "B")], (720, 1280, 270))
        m = conjunto.veste(larga, conjunto.poe_cada({}, "B", 0, 100, False), self.conta)["mons"][1]
        self.assertEqual((m["area"], m["w"], m["h"], m["px"]), ([320, 0, 1920, 1080], 1280, 720, [2560, 1080]))
        m = conjunto.veste(larga, conjunto.poe_cada({}, "B", 270, 100, False), self.conta)["mons"][1]
        self.assertEqual((m["area"], m["w"], m["h"]), ([320, 0, 1920, 1080], 720, 1280))
        for px in ((1920, 1080), (1600, 900), (1366, 768), (1280, 1024), (3840, 2160)):      # nao ha o que cortar
            self.assertEqual(conjunto.area(*px, False), [0, 0, *px])
        self.assertEqual(conjunto.area(3440, 1440, False), [440, 0, 2560, 1440])

    def test_nome_do_que_esta_apagado(self):
        self.assertEqual(conjunto.nome_do_outro(self.poe(self.mesa(), 720, 0), "MINI-1"), "LG HDR WFHD")
        for x in ({}, {"a": 1}, {"a": {"mons": [1, {"id": "z"}]}}):
            self.assertEqual(conjunto.nome_do_outro(x, "MINI-1"), "")


class Toque(unittest.TestCase):
    def setUp(self):
        self.t = toque.Conferencia()
        self.t.comeca(2)

    def cantos(self, tela, w, h):
        self.t.toca(tela, w / 2, h / 2, w, h)
        for x, y in toque.alvos(w, h):
            self.t.toca(tela, x + 9, y - 9, w, h)

    def espera(self):
        for _ in range(toque.TEMPO):
            self.t.segundo()

    def test_caixinha_certa_e_a_outra_sem_toque(self):
        self.cantos(0, 720, 1280)
        self.assertEqual((self.t.r, self.t.vez, self.t.fase), (["ok"], 1, "aqui"))
        self.t.toca(0, 5, 5, 720, 1280)
        self.assertTrue(self.t.estado()["outra"])
        self.espera()
        self.assertEqual((self.t.r, self.t.fase), (["ok", "sem"], "fim"))
        self.t.toca(0, 1, 1, 720, 1280)      # depois do fim nada muda
        self.t.segundo()
        self.assertEqual(self.t.r, ["ok", "sem"])

    def test_girado_ou_espelhado(self):
        self.t.toca(0, 360, 640, 720, 1280)
        for _ in range(4):      # a pessoa toca sempre no circulo, e o ponto cai do outro lado
            x, y = toque.alvos(720, 1280)[self.t.canto]
            self.t.toca(0, 720 - x, y, 720, 1280)
        self.assertEqual((self.t.fase, self.t.canto), ("cantos", 0))
        self.espera()
        self.assertEqual(self.t.r, ["torto"])

    def test_ninguem_tocou_e_sair(self):
        self.espera()
        self.espera()
        self.assertEqual((self.t.r, self.t.fase), (["sem", "sem"], "fim"))
        self.t.comeca(1)
        self.t.sai()
        self.assertEqual(self.t.estado(), {"fase": ""})
        self.t.toca(0, 1, 1, 720, 1280)


class Placa(unittest.TestCase):
    """modo_tela.py com uma placa de mentira."""
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = t.name
        for n, v in (("DRM", t.name), ("RUN", t.name), ("SEGUNDA", t.name + "/segunda-tela.json")):
            self.addCleanup(setattr, modo_tela, n, getattr(modo_tela, n))
            setattr(modo_tela, n, v)
        self.grava("tela-modo", b"hdmi HDMI-A-3 card2")
        self.saida("card2-HDMI-A-3", b"connected", edid(b"MINI-HDMI", b"9"))

    def grava(self, a, b):
        os.makedirs(os.path.dirname(f"{self.t}/{a}"), exist_ok=True)
        with open(f"{self.t}/{a}", "wb") as f:
            f.write(b)

    def saida(self, n, st, e=b""):
        self.grava(n + "/status", st)
        self.grava(n + "/edid", e)

    def test_outro(self):
        self.saida("card2-DP-4", b"disconnected")
        self.saida("card1-DP-1", b"connected", edid(b"OUTRA PLACA"))
        self.assertIsNone(modo_tela.outro())
        self.saida("card2-DP-4", b"connected", edid(b"LG HDR WFHD", n=5))
        self.assertEqual(modo_tela.outro(), "LG HDR WFHD")
        self.assertEqual(modo_tela.edid_da("DP4"), ("LG HDR WFHD", "5"))
        self.assertEqual(modo_tela.edid_da("DP1"), ("", ""))
        self.saida("card2-DP-4", b"connected")
        self.assertEqual(modo_tela.outro(), "")
        os.remove(self.t + "/tela-modo")
        self.assertIsNone(modo_tela.outro())

    def test_liga_e_desliga(self):
        for x in (True, False):
            self.assertTrue(modo_tela.segunda_liga(x))
            self.assertEqual(modo_tela.segunda(), {"ligada": x, "tenta": 0})
        modo_tela.SEGUNDA = self.t + "/nao/existe.json"
        self.assertFalse(modo_tela.segunda_liga(True))


class TamanhoBom(unittest.TestCase):
    def bom(self, cw, ch, pw, ph):
        b = bytearray(128)
        b[:8], b[21], b[22] = b"\x00\xff\xff\xff\xff\xff\xff\x00", cw, ch
        return conjunto.tam_bom(bytes(b), pw, ph)

    def test_como_o_windows(self):
        for medida, tam in (((80, 34, 2560, 1080), 67), ((53, 30, 1920, 1080), 67), ((60, 34, 2560, 1440), 50), ((60, 34, 3840, 2160), 58), ((31, 17, 1920, 1080), 100), ((121, 68, 1920, 1080), 100), ((0, 0, 1920, 1080), 100)):
            self.assertEqual(self.bom(*medida), tam, medida)
        self.assertEqual(conjunto.tam_bom(b"", 1920, 1080), 100)

    def test_vale_so_se_ninguem_escolheu(self):
        self.assertEqual(conjunto.de_cada({}, "LG-1", 67), (0, 67, True))
        self.assertEqual(conjunto.de_cada(conjunto.poe_cada({}, "LG-1", 0, 100), "LG-1", 67), (0, 100, True))


if __name__ == "__main__":
    unittest.main()
