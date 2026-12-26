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
APAGADAS = [{"name": "DP2", "mode": "off"}, {"name": "DP3", "mode": "off"}, {"name": "DVI1", "mode": "off"}]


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

    def liga(self, *nomes, placa="card2", driver="nvidia", todas=("DP-2", "DP-3", "DVI-D-1", "HDMI-A-3")):
        self.grava(f"drm/{placa}/device/uevent", f"DRIVER={driver}\nPCI_CLASS=30000\n")
        for n in todas:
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
            s, resto = f.read().split("acha()")
        # o trecho que escolhe os nomes da placa tambem roda; o que abre a interface, nao
        s += re.search(r"BUF=.*?\nexport QSG", resto, re.S)[0].replace("export QSG", "") + 'export QT_WAYLAND_CLIENT_BUFFER_INTEGRATION=${CX_BUF:-$BUF}\n' + f'env | grep -E "^(GBM_BACKEND|__GLX|QT_WAYLAND_CLIENT)" | sort > "{self.t}/run/amb"\n'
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

    def so_hdmi(self):
        modo, cfg = self.sobe()
        self.assertEqual((modo, json.loads(cfg)), ("hdmi HDMI-A-3 card2", {**json.loads(HOJE), "outputs": APAGADAS}))

    def test_um_monitor_apaga_as_outras_saidas(self):
        """A NVIDIA pode dizer "disconnected" com um monitor ligado ali: por isso apaga todas."""
        self.liga("HDMI-A-3")
        self.so_hdmi()

    def segunda(self, txt):
        self.grava("var/segunda-tela.json", txt)
        return json.loads(self.sobe()[1])["outputs"]

    def test_segunda_ligada(self):
        self.liga("HDMI-A-3")
        dois = [{"name": "HDMI3", "primary": True, "virtualIndex": 0}, {"name": "DVI1", "mode": "off"}]
        self.assertEqual(self.segunda('{"ligada": true, "tenta": 0}'), dois)
        self.assertEqual(json.loads(self.sobe()[1])["outputs"], dois)
        self.so_hdmi()      # caiu duas vezes antes de firmar: desliga sozinho
        self.so_hdmi()
        self.grava("var/tela-modo.json", '{"modo": "1280x720", "antes": "", "tenta": 0}')
        self.assertEqual(self.segunda('{"ligada": true}')[0], {"name": "HDMI3", "mode": "1280x720", "primary": True, "virtualIndex": 0})

    def test_segunda_desligada_ou_arquivo_ruim(self):
        self.liga("HDMI-A-3")
        for x in ("", "[]", "lixo", '{"ligada": false}', '{"ligada": "sim"}'):
            self.grava("var/segunda-tela.json", x)
            self.so_hdmi()

    def test_um_monitor_com_resolucao_escolhida(self):
        self.liga("HDMI-A-3")
        self.grava("var/tela-modo.json", '{"modo": "1280x720", "antes": "", "tenta": 0}')
        self.assertEqual(json.loads(self.sobe()[1])["outputs"], [{"name": "HDMI3", "mode": "1280x720"}, *APAGADAS])

    def test_monitor_a_mais_fica_apagado(self):
        self.liga("DP-2", "DVI-D-1", "HDMI-A-3")
        modo, cfg = self.sobe()
        self.assertEqual(modo, "hdmi HDMI-A-3 card2")
        self.assertEqual(json.loads(cfg)["outputs"], APAGADAS)
        self.grava("var/tela-modo.json", '{"modo": "1280x720", "antes": "", "tenta": 0}')
        self.assertEqual(json.loads(self.sobe()[1])["outputs"][0], {"name": "HDMI3", "mode": "1280x720"})

    def test_monitor_da_outra_placa_nao_conta(self):
        self.liga("HDMI-A-3")
        self.liga("DP-2", "HDMI-A-3", placa="card1")
        self.so_hdmi()

    def test_so_o_displayport(self):
        self.liga("DP-2")
        self.assertEqual(json.loads(self.sobe()[1])["outputs"], [{"name": o, "mode": "off"} for o in ("DP3", "DVI1", "HDMI3")])

    def test_nenhum_monitor_igual_a_hoje(self):
        self.liga()
        self.assertEqual(self.sobe(), ("hdmi HDMI card2", HOJE))

    def test_se_o_python_falhar_sobe_do_mesmo_jeito(self):
        self.liga("HDMI-A-3")
        modo, cfg = self.sobe(quebra=True)
        self.assertEqual((modo, json.loads(cfg)), ("hdmi HDMI-A-3 card2", json.loads(HOJE)))

    def amb_sobe(self):
        with open(f"{self.t}/run/amb") as f:
            return f.read().split()

    def test_nvidia_igual_a_antes(self):
        self.liga("HDMI-A-3")
        self.sobe()
        self.assertEqual(sorted(self.amb_sobe()), sorted(["GBM_BACKEND=nvidia-drm", "QT_WAYLAND_CLIENT_BUFFER_INTEGRATION=linux-dmabuf-unstable-v1;wayland-eglstream-controller;wayland-egl", "__GLX_VENDOR_LIBRARY_NAME=nvidia"]))

    def test_intel_e_amd(self):
        for driver, eu, outra, todas in (("i915", "HDMI-A-1", "DP-1", ("DP-1", "DP-2", "HDMI-A-1", "HDMI-A-2")), ("amdgpu", "HDMI-A-1", "HDMI-A-2", ("DP-1", "HDMI-A-1", "HDMI-A-2")),
                                         ("i915", "DP-2", "eDP-1", ("DP-1", "DP-2", "eDP-1"))):
            shutil.rmtree(f"{self.t}/drm")
            self.liga(eu, outra, driver=driver, todas=todas)
            q = lambda n: n.replace("-A", "").replace("-", "")
            self.grava("var/segunda-tela.json", '{"ligada": true}')
            modo, cfg = self.sobe()
            self.assertEqual(modo, f"hdmi {eu} card2")
            self.assertNotIn("nvidia", " ".join(self.amb_sobe()))
            self.assertNotIn("eglstream", " ".join(self.amb_sobe()))
            s = {o["name"]: o for o in json.loads(cfg)["outputs"]}
            self.assertEqual(s[q(eu)], {"name": q(eu), "primary": True, "virtualIndex": 0})
            self.assertNotIn(q(outra), s)      # fica aberta
            self.assertEqual({n for n in s if s[n].get("mode") == "off"}, {q(n) for n in todas} - {q(eu), q(outra)})
            self.grava("var/segunda-tela.json", '{"ligada": false}')
            self.assertEqual({o["name"] for o in json.loads(self.sobe()[1])["outputs"]}, {q(n) for n in todas} - {q(eu)})

    def test_principal_escolhida(self):
        self.liga("HDMI-A-1", "DP-1", driver="amdgpu", todas=("DP-1", "HDMI-A-1"))
        self.grava("var/tela-saida.txt", "DP-1\n")
        self.assertEqual(self.sobe()[0], "hdmi DP-1 card2")
        self.grava("var/tela-saida.txt", "DP-9\n")      # nao existe mais: a de sempre
        self.assertEqual(self.sobe()[0], "hdmi HDMI-A-1 card2")

    def test_duas_placas_a_que_tem_monitor(self):
        self.grava("dri/card1")
        self.liga(placa="card1", driver="i915")
        self.liga("HDMI-A-3")
        self.assertEqual(self.sobe()[0], "hdmi HDMI-A-3 card2")
        self.liga(driver="nvidia")
        self.assertEqual(self.sobe()[0], "hdmi HDMI card1")      # nenhuma: a primeira, como antes

    def hotplug(self, sessao):
        """A regra do host de verdade, com um pct de mentira. Devolve True se ela mandou refazer a sessao."""
        with open(f"{AQUI}/host/usr/local/bin/multimidia-tela-hotplug") as f:
            s = f.read()
        for a, b in (("/sys/class/drm", f"{self.t}/drm"), ("/run/estacoes/$GRUPO", f"{self.t}/grupo"), ("/var/log/", f"{self.t}/run/"), ("sleep 3", ":"), ('echo detect > "$c/status"', f'{{ basename "$c" >> {self.t}/run/sondou; echo pergunta >> {self.t}/run/passos; }}'), ("avisa() {", f"avisa() {{ echo avisa >> {self.t}/run/passos;")):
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
        with open(f"{self.t}/run/sondou") as f:      # pergunta pelas outras, nunca pela tela em uso
            self.assertEqual(sorted(f.read().split()), ["card2-DP-2", "card2-DP-3", "card2-DVI-D-1"])
        with open(f"{self.t}/run/passos") as f:      # avisa a interface na hora e de novo depois de perguntar
            self.assertEqual(f.read().split(), ["avisa", "pergunta", "pergunta", "pergunta", "avisa"])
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
