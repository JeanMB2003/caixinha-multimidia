#!/usr/bin/env python3
"""Um monitor a mais na placa nao pode mudar a tela da caixinha. Roda no PC ou no Linux, com placas de mentira; precisa do bash.

    python3 testes/duas_saidas.py"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C2 = f"{AQUI}/ct/opt/caixinha2"
BASH = os.environ.get("CX_BASH") or shutil.which("bash")
HOJE = '{"device": "/dev/dri/card2", "hwcursor": false, "pbuffers": true}'


class DuasSaidas(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = t.name.replace("\\", "/")
        for d in ("drm", "dri", "run", "var", "bin", "grupo/dri"):
            os.makedirs(f"{self.t}/{d}")
        self.grava("dri/card2"); self.grava("grupo/dri/card2")
        self.amb = {**os.environ, "CX_DRM": f"{self.t}/drm", "CX_VAR": f"{self.t}/var", "XDG_RUNTIME_DIR": f"{self.t}/run", "PYTHONDONTWRITEBYTECODE": "1"}

    def grava(self, arq, txt=""):
        os.makedirs(os.path.dirname(f"{self.t}/{arq}"), exist_ok=True)
        with open(f"{self.t}/{arq}", "w", newline="\n") as f:
            f.write(txt)

    def liga(self, *nomes, placa="card2"):
        for n in ("DP-2", "DP-3", "DVI-D-1", "HDMI-A-3"):
            self.grava(f"drm/{placa}-{n}/status", "connected\n" if n in nomes else "disconnected\n")
            self.grava(f"drm/{placa}-{n}/modes", "1920x1080\n1280x720\n" if n in nomes else "")

    def bash(self, txt, *args):
        self.grava("x.sh", txt)
        r = subprocess.run([BASH, f"{self.t}/x.sh", *args], env=self.amb, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stderr, "")
        return r

    def sobe(self, quebra=False):
        """O comeco do sobe.sh de verdade, ate a configuracao ficar pronta. Devolve (tela-modo, eglfs.json)."""
        with open(f"{C2}/sobe.sh") as f:
            s = f.read().split("acha()")[0]
        for a, b in (("/dev/dri/card*", f"{self.t}/dri/card*"), ("/mnt/estacao", f"{self.t}/estacao"), ("/sys/class/drm", f"{self.t}/drm"),
                     ("python3 /opt/caixinha2", "false " if quebra else f"'{sys.executable}' {C2}".replace("\\", "/"))):
            self.assertIn(a, s)
            s = s.replace(a, b)
        self.bash(s)
        r = []
        for a in ("tela-modo", "eglfs.json"):
            with open(f"{self.t}/run/{a}") as f:
                r.append(f.read().strip().replace(f"{self.t}/dri", "/dev/dri"))
        return tuple(r)

    def test_um_monitor_igual_a_hoje(self):
        self.liga("HDMI-A-3")
        self.assertEqual(self.sobe(), ("hdmi HDMI-A-3 card2", HOJE))

    def test_um_monitor_com_resolucao_escolhida(self):
        self.liga("HDMI-A-3")
        self.grava("var/tela-modo.json", '{"modo": "1280x720", "antes": "", "tenta": 0}')
        self.assertEqual(json.loads(self.sobe()[1])["outputs"], [{"name": "HDMI3", "mode": "1280x720"}])

    def test_monitor_a_mais_fica_apagado(self):
        self.liga("DP-2", "DVI-D-1", "HDMI-A-3")
        modo, cfg = self.sobe()
        self.assertEqual(modo, "hdmi HDMI-A-3 card2")
        self.assertEqual(json.loads(cfg)["outputs"], [{"name": "DP2", "mode": "off"}, {"name": "DVI1", "mode": "off"}])
        self.grava("var/tela-modo.json", '{"modo": "1280x720", "antes": "", "tenta": 0}')
        self.assertEqual(json.loads(self.sobe()[1])["outputs"][0], {"name": "HDMI3", "mode": "1280x720"})

    def test_monitor_da_outra_placa_nao_conta(self):
        self.liga("HDMI-A-3")
        self.liga("DP-2", "HDMI-A-3", placa="card1")
        self.assertEqual(self.sobe(), ("hdmi HDMI-A-3 card2", HOJE))

    def test_so_o_displayport(self):
        self.liga("DP-2")
        self.assertEqual(self.sobe(), ("hdmi DP-2 card2", HOJE))

    def test_nenhum_monitor_igual_a_hoje(self):
        self.liga()
        self.assertEqual(self.sobe(), ("hdmi HDMI card2", HOJE))

    def test_se_o_python_falhar_sobe_do_mesmo_jeito(self):
        self.liga("HDMI-A-3")
        modo, cfg = self.sobe(quebra=True)
        self.assertEqual((modo, json.loads(cfg)), ("hdmi HDMI-A-3 card2", json.loads(HOJE)))

    def hotplug(self, sessao):
        """A regra do host de verdade, com um pct de mentira. Devolve True se ela mandou refazer a sessao."""
        with open(f"{AQUI}/host/usr/local/bin/multimidia-tela-hotplug") as f:
            s = f.read()
        for a, b in (("/sys/class/drm", f"{self.t}/drm"), ("/run/estacoes/$GRUPO", f"{self.t}/grupo"), ("/var/log/", f"{self.t}/run/"), ("sleep 3", ":")):
            self.assertIn(a, s)
            s = s.replace(a, b)
        s = re.sub(r"exec 9>.*\n", "\n", re.sub(r"\[ -r /etc/caixinha.*\n", "\n", s))
        pct = f'pct() {{ case "$*" in status*) echo running;; *tela-modo) echo "{sessao}";; *tela-evento*) echo x > {self.t}/run/refez;; esac; }}\n'
        if os.path.exists(f"{self.t}/run/refez"):
            os.remove(f"{self.t}/run/refez")
        self.bash(pct + s, "laco", "card2")
        return os.path.exists(f"{self.t}/run/refez")

    def test_host_nao_refaz_por_causa_do_segundo(self):
        self.liga("DP-2", "HDMI-A-3")
        self.assertFalse(self.hotplug("hdmi HDMI-A-3 card2"))
        self.liga("DP-2")
        self.assertTrue(self.hotplug("hdmi HDMI-A-3 card2"))      # a tela dela saiu
        self.liga("HDMI-A-3")
        self.assertFalse(self.hotplug("hdmi HDMI-A-3 card2"))
        self.assertTrue(self.hotplug("virtual"))
        self.liga()
        self.assertFalse(self.hotplug("virtual"))
        self.assertTrue(self.hotplug("hdmi HDMI-A-3 card2"))


if __name__ == "__main__":
    unittest.main()
