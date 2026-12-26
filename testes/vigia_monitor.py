"""Prova do vigia-monitor com um servidor de mentira: nao toca em monitor nem em conteiner. Rodar no Linux."""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile

T = tempfile.mkdtemp()
os.environ.update(VIGIA_SYS=T + "/drm", VIGIA_DBG=T + "/dbg", VIGIA_GUARDA=T + "/g/modo", VIGIA_DONO=T + "/dono", VIGIA_PASSO="0")
arq = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "../host/usr/local/bin/vigia-monitor")
sp = importlib.util.spec_from_loader("vg", importlib.machinery.SourceFileLoader("vg", arq)); vg = importlib.util.module_from_spec(sp); sp.loader.exec_module(vg)
PCI, C = T + "/pci/0000:01:00.0", T + "/drm/card2-HDMI-A-3"
for d in (PCI, C, T + "/drm/card2", T + "/drm/card1", T + "/pci/0000:08:00.0", T + "/dbg/0000:01:00.0", T + "/dbg/0000:08:00.0"):
    os.makedirs(d)
os.symlink(PCI, T + "/drm/card2/device"); os.symlink(T + "/pci/0000:08:00.0", T + "/drm/card1/device")


def poe(p, x, m="w"):
    with open(p, m) as f:
        f.write(x)


def sai(m, pci="0000:01:00.0"):
    a = f'plane[1]: p\n\tcrtc=crtc-0\ncrtc[58]: crtc-0\n\tactive=1\n\tmode: "{m}": 60 1 2\n' if m else 'crtc[58]: crtc-0\n\tactive=0\n\tmode: "": 0 0\n'
    poe(f"{T}/dbg/{pci}/state", a + 'crtc[68]: crtc-1\n\tmode: "": 0\nconnector[93]: DVI-D-1\n\tcrtc=(null)\nconnector[99]: HDMI-A-3\n\tcrtc=' + ("crtc-0" if m else "(null)") + "\n")


e = bytearray(128); e[54:62] = bytes([0x02, 0x3A, 0x80, 0x18, 0x71, 0x38, 0x2D, 0x40]); e[127] = -sum(e) % 256
poe(PCI + "/vendor", "0x10de\n"); poe(T + "/pci/0000:08:00.0/vendor", "0x1002\n"); sai("640x480", "0000:08:00.0")
pedidos, resp = [], {"cat": '{"device":"/dev/dri/card2"}', "is-active": "active"}


def ct(*c):
    pedidos.append(c)
    return resp["cat"] if c[0] == "cat" else resp["is-active"] if c[1] == "is-active" else ""


vg.ct = ct
real = vg.le
estado = {"st": "connected", "md": "1920x1080\n"}      # o arquivo status recebe "detect"; quem responde e a placa
vg.le = lambda p, m="r": estado["st"] if p.endswith("HDMI-A-3/status") else estado["md"] if p.endswith("/modes") else real(p, m)
ruim = 0


def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, x)


def anda(n):
    return [w.passo() for _ in range(n)]


def re_():
    return sum("restart" in p for p in pedidos)


poe(C + "/edid", bytes(e), "wb"); sai("1920x1080"); w = vg.Vigia()
v("tudo certo: nao faz nada", set(anda(50)) == {"certa"} and not pedidos)
estado.update(st="disconnected", md=""); poe(C + "/edid", b"", "wb")
v("monitor desligado com a resolucao certa: nao mexe", set(anda(50)) == {"certa"} and not pedidos)
sai("1024x768"); r = anda(60)
v("tela preta, monitor mudo: so rele", r[-1] == "relendo" and re_() == 0 and real(C + "/status") == "detect", r[:4])
estado.update(st="connected", md="1024x768\n800x600\n"); anda(20)
v("monitor pela metade: ainda nao reinicia", re_() == 0)
estado["md"] = "1920x1080\n1280x720\n"; a = anda(2)
v("monitor voltou: reinicia uma vez", a[-1] == "reiniciei" and re_() == 1, a)
sai("1920x1080"); anda(40); v("depois fica quieto", re_() == 1)
sai("1024x768"); anda(400); v("nao resolve: tenta duas vezes e desiste", re_() == 3, re_() - 1)
sai("1920x1080"); anda(1); sai("1024x768"); anda(10); v("voltou ao normal uma vez: pode tentar de novo", re_() == 4)
w = vg.Vigia(); n = re_(); sai("1280x720"); resp["cat"] = '{"outputs":[{"name":"HDMI3","mode":"1280x720"}]}'
v("resolucao escolhida em Ajustes: respeita", anda(60)[-1] == "certa" and re_() == n)
sai("1024x768"); anda(6); v("escolhida, mas saiu outra: conserta", re_() == n + 1)
w = vg.Vigia(); n = re_(); resp["is-active"] = "inactive"; anda(20); v("sessao parada: nao liga sozinho", re_() == n); resp["is-active"] = "active"
w = vg.Vigia(); poe(T + "/dono", "104"); anda(20); v("tela emprestada a outro conteiner: nao mexe", re_() == n); os.unlink(T + "/dono")
sai(""); v("nada saindo: nao mexe", set(anda(20)) == {"nada saindo"} and re_() == n)
sai("1024x768"); anda(1); sai("1920x1080"); anda(1); sai("1024x768"); anda(2); v("piscada curta: nao reinicia", re_() == n)
os.makedirs(T + "/drm/card2-DP-2"); sai("1920x1080"); p = f"{T}/dbg/0000:01:00.0/state"
poe(p, real(p).replace("connector[93]: DVI-D-1\n\tcrtc=(null)", "connector[95]: DP-2\n\tcrtc=crtc-1").replace('mode: "": 0', 'mode: "2560x1080": 60 1'))
v("com um segundo monitor, olha o do HDMI", vg.saida()[0].endswith("HDMI-A-3") and vg.saida()[1] == "1920x1080", vg.saida())
print("falhas:", ruim); sys.exit(bool(ruim))
