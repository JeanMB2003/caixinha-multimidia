"""Leitura do servidor (Proxmox) e das placas de video. Sem interface: serve a GTK e a 2.0."""
import json
import ssl
import subprocess
import urllib.parse
import urllib.request

ENV = "/etc/multimidia/proxmox.env"
VEGA = "/sys/class/drm/card1/device"


def dur(s):
    s = int(s)
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m = s // 60
    if d:
        return f"{d} d {h} h"
    return f"{h} h {m} min" if h else f"{m} min"


# ===================================================================== dados
class Proxmox:
    def __init__(self):
        self.url, self.node, self.token = "", "", ""
        try:
            for l in open(ENV):
                k, _, v = l.strip().partition("=")
                if k == "PVE_URL":
                    self.url = v.rstrip("/")
                elif k == "PVE_NODE":
                    self.node = v
                elif k == "PVE_TOKEN":
                    self.token = v
        except OSError as e:
            print("sistema:", e, flush=True)
        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False  # certificado proprio do Proxmox, so na rede de casa
        self.ctx.verify_mode = ssl.CERT_NONE

    def ok(self):
        return bool(self.url and self.token)

    def req(self, caminho, metodo="GET", dados=None):
        corpo = urllib.parse.urlencode(dados).encode() if dados else None
        r = urllib.request.Request(self.url + "/api2/json" + caminho, data=corpo, method=metodo,
                                   headers={"Authorization": "PVEAPIToken=" + self.token})
        with urllib.request.urlopen(r, timeout=8, context=self.ctx) as resp:
            return json.loads(resp.read()).get("data")

    def acao(self, tipo, vmid, acao):
        """tipo lxc|qemu, acao start|shutdown|stop|reboot."""
        return self.req(f"/nodes/{self.node}/{tipo}/{vmid}/status/{acao}", "POST")

    def servidor(self, acao):
        return self.req(f"/nodes/{self.node}/status", "POST", {"command": acao})


def nvidia():
    try:
        o = subprocess.run(["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu,"
                            "power.draw", "--format=csv,noheader,nounits"], capture_output=True, text=True,
                           timeout=4).stdout.strip().split(", ")
        return {"nome": o[0].replace("NVIDIA GeForce ", ""), "uso": float(o[1]), "vram": float(o[2]),
                "vram_total": float(o[3]), "temp": float(o[4]), "watts": float(o[5])}
    except Exception:
        return None


def vega():
    try:
        uso = int(open(VEGA + "/gpu_busy_percent").read())
        vram = int(open(VEGA + "/mem_info_vram_used").read())
        return {"uso": uso, "vram": vram}
    except (OSError, ValueError):
        return None


def temp_cpu():
    import glob
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        try:
            if open(h + "/name").read().strip() == "k10temp":
                return int(open(h + "/temp1_input").read()) / 1000
        except (OSError, ValueError):
            pass
    return None
