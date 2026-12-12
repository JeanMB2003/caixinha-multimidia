"""
App Sistema: o servidor (Proxmox) visto da caixinha.

 - Card "Servidor" no inicio (desliza ao lado do card das cameras): CPU, RAM e GPU.
 - Pagina: aneis de CPU / RAM / GPU, ultimos 10 minutos, placas de video e disco, quem mais usa, reiniciar /
   desligar o servidor.
 - Containers e VMs: cada um com CPU, memoria e botoes reiniciar / desligar / parar (ou ligar). Tudo pede
   confirmacao.

API do Proxmox com um token so para isso (usuario caixinha@pve, papel CaixinhaSistema: Sys.Audit, VM.Audit,
VM.PowerMgmt, Sys.PowerMgmt) em /etc/multimidia/proxmox.env. GPUs: nvidia-smi (GTX 1060) e sysfs (Vega).
"""
import collections
import json
import math
import os
import ssl
import subprocess
import threading
import time
import urllib.parse
import urllib.request

from gi.repository import GLib, Gtk, Pango

import tema

ENV = "/etc/multimidia/proxmox.env"
VEGA = "/sys/class/drm/card1/device"
import local
ESTA_TELA = local.ct_id()  # este container (o instalador grava em /etc/multimidia/caixinha.conf)

CSS = """
.si-raiz { padding: 18px 22px 24px 22px; }
.si-titulo { font-size: 34px; font-weight: 300; }
.si-titulo-ic { font-size: 34px; color: #6CCBFF; }
.si-sub { font-size: 14px; color: alpha(white, 0.72); }
.si-ok { min-width: 9px; min-height: 9px; border-radius: 999px; background: #4ade80; }
.si-off { min-width: 9px; min-height: 9px; border-radius: 999px; background: alpha(white, 0.35); }
.si-cartao { background: alpha(#06143d, 0.55); border-radius: 22px; padding: 18px 20px; border: 1px solid alpha(white, 0.06); }
.si-rot { font-size: 14px; font-weight: 700; letter-spacing: 1.4px; color: alpha(white, 0.6); }
.si-anel-pct { font-size: 30px; font-weight: 500; }
.si-anel-nome { font-size: 13px; color: alpha(white, 0.7); }
.si-det { font-size: 13px; color: alpha(white, 0.75); }
.si-leg { font-size: 13px; color: alpha(white, 0.75); }
.si-bar-nome { font-size: 15px; }
.si-bar-val { font-size: 14px; color: alpha(white, 0.75); }
button.si-linha { background: alpha(#06143d, 0.55); border-radius: 22px; padding: 16px 20px; border: 1px solid alpha(white, 0.06);
                  box-shadow: none; color: white; }
button.si-linha:hover { background: alpha(#0d2a74, 0.75); }
.si-linha-nome { font-size: 18px; font-weight: 500; }
.si-linha-ic { font-size: 28px; color: #6CCBFF; }
button.si-acao { border-radius: 18px; padding: 14px; border: 1px solid alpha(white, 0.10); box-shadow: none;
                 background: alpha(#2f6fe4, 0.35); color: white; font-size: 16px; font-weight: 600; }
button.si-acao:hover { background: alpha(#2f6fe4, 0.5); }
button.si-acao.perigo { background: alpha(#d6453d, 0.22); color: #ff8a80; border-color: alpha(#ff8a80, 0.35); }
button.si-acao.perigo:hover { background: alpha(#d6453d, 0.35); }
.si-acao .icone { font-size: 20px; }
/* containers */
button.si-chip { border-radius: 999px; padding: 6px 16px; border: none; box-shadow: none; background: alpha(white, 0.10);
                 color: white; font-size: 15px; font-weight: 600; }
button.si-chip.ativo { background: white; color: #0d2a74; }
.si-guest { background: alpha(#06143d, 0.55); border-radius: 20px; padding: 12px 14px; border: 1px solid alpha(white, 0.06); }
.si-guest.desligado { opacity: 0.6; }
.si-g-ic { background: alpha(#6CCBFF, 0.14); border-radius: 12px; min-width: 44px; min-height: 44px; }
.si-g-ic .icone { font-size: 24px; color: #6CCBFF; }
.si-g-nome { font-size: 17px; font-weight: 600; }
.si-g-id { font-size: 13px; color: alpha(white, 0.6); }
.si-tag { font-size: 11px; font-weight: 700; padding: 1px 7px; border-radius: 6px; background: alpha(white, 0.14); }
.si-tag.vm { background: alpha(#b388ff, 0.35); }
.si-tag.tela { background: #ffd54f; color: #3a2a00; }
.si-g-det { font-size: 13px; color: alpha(white, 0.75); }
button.si-gb { min-width: 44px; min-height: 44px; border-radius: 999px; padding: 0; border: none; box-shadow: none;
               background: alpha(white, 0.10); color: white; }
button.si-gb:hover { background: alpha(white, 0.2); }
button.si-gb.desl { color: #ff8a80; }
button.si-gb.ligar { background: #2e9d5b; }
.si-gb .icone { font-size: 22px; }
/* confirmacao */
.si-dlg { background: alpha(#0a1d58, 0.98); border-radius: 26px; padding: 26px; border: 1px solid alpha(white, 0.12);
          box-shadow: 0 14px 44px alpha(black, 0.6); }
.si-dlg-ic { font-size: 56px; color: #ff8a80; }
.si-dlg-ic.azul { color: #6CCBFF; }
.si-dlg-ic.verde { color: #4ade80; }
.si-dlg-t { font-size: 24px; font-weight: 600; }
.si-dlg-s { font-size: 15px; color: alpha(white, 0.8); }
button.si-pill { border-radius: 999px; padding: 6px 18px; border: none; box-shadow: none; background: alpha(white, 0.12);
                 color: white; font-size: 15px; font-weight: 600; }
button.si-pill.ativo { background: white; color: #0d2a74; }
button.si-dlg-bt { border-radius: 999px; padding: 14px; border: none; box-shadow: none; background: alpha(white, 0.14);
                   color: white; font-size: 17px; font-weight: 600; }
button.si-dlg-bt.vermelho { background: #e53935; }
button.si-dlg-bt.azul { background: #2f6fe4; }
button.si-dlg-bt.verde { background: #2e9d5b; }
/* card do inicio */
.si-card { padding: 14px 18px 10px 18px; }
.si-card-t { font-size: 22px; font-weight: 500; }
.si-mini { background: alpha(white, 0.06); border-radius: 16px; padding: 10px 12px; }
.si-mini-n { font-size: 15px; font-weight: 600; }
.si-mini-s { font-size: 12px; color: alpha(white, 0.7); }
.si-mini-pct { font-size: 18px; font-weight: 600; }
"""

# rosto de cada guest conhecido: icone e o que para se ele desligar
GUESTS = {
    "homeassistant": ("laptop", "A automação da casa, os comandos de voz e o MQTT param até você ligar de novo."),
    "frigate": ("videocam", "As câmeras param de gravar e somem da caixinha."),
    "caixinha-multimidia": ("speaker", "Esta tela, o Bluetooth e o som da caixinha param."),
    "ia-local": ("smart_toy", "A IA, o Whisper e a busca do assistente de voz param até você ligar de novo."),
    "android-tv": ("tv", "O Android TV desliga."),
    "npm": ("account_tree", "Os endereços externos (proxy) param de funcionar."),
    "docker": ("view_in_ar", "Os containers Docker param."),
    "searxng": ("search", "A busca da IA fica sem internet."),
}

C_CPU, C_RAM, C_GPU, C_VEGA = "#6CCBFF", "#ffb74d", "#69f0ae", "#b388ff"


def icone(nome, classe=None):
    l = Gtk.Label(label=nome)
    l.add_css_class("icone")
    if classe:
        l.add_css_class(classe)
    return l


def rotulo(txt, classe, **k):
    l = Gtk.Label(label=txt, **k)
    l.add_css_class(classe)
    return l


def rgb(h):
    if h.lower() == C_CPU.lower():
        return tema.cor(h)  # o azul acompanha o tema
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def gb(b):
    return f"{b / 1024 ** 3:.1f}".replace(".", ",")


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
        self.url, self.node, self.token = "", "housebueno", ""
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


class Dados:
    """Le tudo numa thread; quem quiser ouve (na thread do GTK)."""

    def __init__(self):
        self.px = Proxmox()
        self.no, self.guests, self.gpu, self.vega, self.tcpu = None, [], None, None, None
        self.hist = collections.deque(maxlen=200)  # (t, cpu, ram, gpu) dos ultimos 10 min
        self.erro = None
        self.ouvintes = []
        self.rapido = False  # pagina aberta: a cada 3 s; senao a cada 10 s
        self._semeou = False
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        while True:
            t0 = time.time()
            try:
                self._le()
                self.erro = None
            except Exception as e:
                self.erro = str(e)
                print("sistema:", e, flush=True)
            GLib.idle_add(self._avisa)
            while time.time() - t0 < (3 if self.rapido else 10):
                time.sleep(0.5)
                if self.rapido and time.time() - t0 >= 3:
                    break

    def _le(self):
        self.gpu, self.vega, self.tcpu = nvidia(), vega(), temp_cpu()
        if not self.px.ok():
            raise RuntimeError("sem token do Proxmox em " + ENV)
        self.no = self.px.req(f"/nodes/{self.px.node}/status")
        g = self.px.req("/cluster/resources?type=vm") or []
        self.guests = sorted(g, key=lambda x: x.get("vmid", 0))
        if not self._semeou:  # historico: comeca com os ultimos minutos do Proxmox
            self._semeou = True
            try:
                rrd = self.px.req(f"/nodes/{self.px.node}/rrddata?timeframe=hour&cf=AVERAGE") or []
                for p in rrd[-10:]:
                    if p.get("cpu") is not None and p.get("memtotal"):
                        self.hist.append((p["time"], p["cpu"] * 100, 100 * p["memused"] / p["memtotal"], None))
            except Exception:
                pass
        self.hist.append((time.time(), self.cpu(), self.ram(), self.gpu["uso"] if self.gpu else None))

    def _avisa(self):
        for f in list(self.ouvintes):
            try:
                f()
            except Exception as e:
                import traceback
                traceback.print_exc()
        return False

    def cpu(self):
        return 100 * (self.no or {}).get("cpu", 0)

    def ram(self):
        m = (self.no or {}).get("memory") or {}
        return 100 * m.get("used", 0) / m["total"] if m.get("total") else 0

    def ligados(self):
        return [g for g in self.guests if g.get("status") == "running"]


# ===================================================================== desenho
class Anel(Gtk.DrawingArea):
    def __init__(self, cor, tam=124, esp=12):
        super().__init__(width_request=tam, height_request=tam, halign=Gtk.Align.CENTER)
        self.cor, self.esp, self.v = cor, esp, 0
        self.set_draw_func(self._d)

    def poe(self, v):
        self.v = max(0, min(100, v or 0))
        self.queue_draw()

    def _d(self, _a, cr, w, h):
        r = min(w, h) / 2 - self.esp / 2 - 1
        cx, cy = w / 2, h / 2
        cr.set_line_width(self.esp)
        cr.set_source_rgba(1, 1, 1, 0.14)
        cr.arc(cx, cy, r, 0, 2 * math.pi)
        cr.stroke()
        if self.v > 0:
            cr.set_line_cap(1)  # redondo
            cr.set_source_rgb(*rgb(self.cor))
            ini = -math.pi / 2
            cr.arc(cx, cy, r, ini, ini + 2 * math.pi * self.v / 100)
            cr.stroke()


class Barra(Gtk.DrawingArea):
    def __init__(self, cor, alt=8):
        super().__init__(height_request=alt, hexpand=True, valign=Gtk.Align.CENTER)
        self.cor, self.v = cor, 0
        self.set_draw_func(self._d)

    def poe(self, v):
        self.v = max(0, min(100, v or 0))
        self.queue_draw()

    def _d(self, _a, cr, w, h):
        def pilula(x, largura):
            r = h / 2
            cr.new_sub_path()
            cr.arc(x + largura - r, r, r, -math.pi / 2, math.pi / 2)
            cr.arc(x + r, r, r, math.pi / 2, 3 * math.pi / 2)
            cr.close_path()
        cr.set_source_rgba(1, 1, 1, 0.14)
        pilula(0, w)
        cr.fill()
        if self.v > 0:
            cr.set_source_rgb(*rgb(self.cor))
            pilula(0, max(h, w * self.v / 100))
            cr.fill()


class Grafico(Gtk.DrawingArea):
    def __init__(self, dados):
        super().__init__(height_request=120, hexpand=True)
        self.d = dados
        self.set_draw_func(self._d)

    def _d(self, _a, cr, w, h):
        cr.set_source_rgba(1, 1, 1, 0.08)
        cr.set_line_width(1)
        for k in (1, 2):
            cr.move_to(0, h * k / 3)
            cr.line_to(w, h * k / 3)
        cr.stroke()
        pts = [p for p in self.d.hist if time.time() - p[0] <= 600]
        if len(pts) < 2:
            return
        t0, t1 = time.time() - 600, time.time()
        cr.set_line_width(2.5)
        cr.set_line_join(1)
        for idx, cor in ((2, C_RAM), (3, C_GPU), (1, C_CPU)):
            serie = [(p[0], p[idx]) for p in pts if p[idx] is not None]
            if len(serie) < 2:
                continue
            cr.set_source_rgb(*rgb(cor))
            for k, (t, v) in enumerate(serie):
                x = (t - t0) / (t1 - t0) * w
                y = h - 4 - (h - 8) * v / 100
                (cr.move_to if k == 0 else cr.line_to)(x, y)
            cr.stroke()


def bt_icone(nome, cb, *classes):
    b = Gtk.Button(valign=Gtk.Align.CENTER)
    b.set_child(icone(nome))
    for c in classes:
        b.add_css_class(c)
    b.connect("clicked", lambda *_: cb())
    return b


# ===================================================================== pagina
PREFS = "/var/lib/multimidia/sistema.json"


def no_inicio():
    """Card "Servidor" no inicio (e no carrossel do relogio da tela dividida)? Liga / desliga pelo app Sistema."""
    try:
        return bool(json.load(open(PREFS)).get("inicio", True))
    except (OSError, ValueError):
        return True


def poe_no_inicio(sim):
    try:
        tmp = PREFS + ".tmp"
        with open(tmp, "w") as f:
            json.dump({"inicio": bool(sim)}, f)
        os.replace(tmp, PREFS)
    except OSError as e:
        print("sistema: prefs:", e, flush=True)


class PaginaSistema:
    def __init__(self, central):
        self.c = central
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        self.d = Dados()
        self.d.ouvintes.append(self.atualiza)
        tema.ouvir(lambda: self.atualiza())
        self.filtro = "todos"
        self.raiz = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=200,
                              vexpand=True, hexpand=True)
        self.raiz.add_named(self._geral(), "geral")
        self.raiz.add_named(self._lista_guests(), "guests")
        self.raiz.connect("map", lambda *_: setattr(self.d, "rapido", True))
        self.raiz.connect("unmap", lambda *_: setattr(self.d, "rapido", False))

    modo = "cheia"

    # -- dentro dos Ajustes / painel flutuante (o cabecalho deles faz o voltar)
    def nav_embutido(self, sim):
        for w in (self._topo_ic, self._topo_t, self._topo_fechar) + self._g_topo:
            w.set_visible(not sim)
        for a, *_r in self.aneis.values():  # dentro do painel flutuante (520 px) os aneis encolhem
            a.set_size_request(*((100, 100) if sim else (124, 124)))
        if not sim:
            self.raiz.set_visible_child_name("geral")

    def nav_voltar(self):
        if self.raiz.get_visible_child_name() == "guests":
            self.raiz.set_visible_child_name("geral")
            return True
        return False

    def nav_titulo(self):
        return "Containers e VMs" if self.raiz.get_visible_child_name() == "guests" else "Monitor do servidor"

    def set_modo(self, modo):
        """ "cheia" (pagina da central) | "dividida" (numa metade da tela dividida)."""
        self.modo = modo

    def _fechar(self):
        if self.modo == "dividida" and getattr(self.c, "_livre", None):
            self.c._fecha_pagina_metade()  # numa metade: o app da outra metade estica
        else:
            self.c.volta_de_sub()

    def _marca_inicio(self):
        no = no_inicio()
        self.bt_inicio.set_label("★ No início" if no else "☆ No início")
        (self.bt_inicio.add_css_class if no else self.bt_inicio.remove_css_class)("ativo")

    def _alterna_inicio(self):
        poe_no_inicio(not no_inicio())
        self._marca_inicio()
        if hasattr(self.c, "servidor_mudou"):
            self.c.servidor_mudou()

    def resumo(self):
        if not self.d.no:
            return "Servidor: …"
        return f"Servidor: CPU {self.d.cpu():.0f}% · RAM {self.d.ram():.0f}%"

    # -- geral
    def _geral(self):
        rol = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        cx.add_css_class("si-raiz")
        rol.set_child(cx)
        topo = Gtk.Box(spacing=12)
        self._topo_ic = icone("monitor_heart", "si-titulo-ic")
        topo.append(self._topo_ic)
        self._topo_t = rotulo("Sistema", "si-titulo")
        topo.append(self._topo_t)
        self.ponto = Gtk.Box(valign=Gtk.Align.CENTER, margin_start=8)
        self.ponto.add_css_class("si-ok")
        topo.append(self.ponto)
        self.lbl_sub = rotulo("conectando…", "si-sub", xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
        topo.append(self.lbl_sub)
        fechar = Gtk.Button(valign=Gtk.Align.CENTER)
        fechar.set_child(icone("close"))
        fechar.add_css_class("redondo")
        fechar.add_css_class("pequeno")
        fechar.connect("clicked", lambda *_: self._fechar())
        # card no inicio liga / desliga (igual o "No inicio" das Cameras)
        self.bt_inicio = Gtk.Button(valign=Gtk.Align.CENTER)
        self.bt_inicio.add_css_class("cam-pil")
        self.bt_inicio.connect("clicked", lambda *_: self._alterna_inicio())
        self._marca_inicio()
        topo.append(self.bt_inicio)
        topo.append(fechar)
        self._topo_fechar = fechar
        cx.append(topo)
        # aneis
        an = Gtk.Box(homogeneous=True, spacing=10)
        an.add_css_class("si-cartao")
        self.aneis = {}
        for k, nome, cor in (("cpu", "CPU", C_CPU), ("ram", "RAM", C_RAM), ("gpu", "GPU", C_GPU)):
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            ov = Gtk.Overlay(halign=Gtk.Align.CENTER)
            a = Anel(cor)
            ov.set_child(a)
            t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
            p = rotulo("–", "si-anel-pct")
            t.append(p)
            t.append(rotulo(nome, "si-anel-nome"))
            ov.add_overlay(t)
            v.append(ov)
            d1 = rotulo("", "si-det", justify=Gtk.Justification.CENTER, wrap=True, max_width_chars=14)
            d2 = rotulo("", "si-det", justify=Gtk.Justification.CENTER, wrap=True, max_width_chars=14)
            v.append(d1)
            v.append(d2)
            an.append(v)
            self.aneis[k] = (a, p, d1, d2)
        cx.append(an)
        # grafico
        g = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        g.add_css_class("si-cartao")
        g.append(rotulo("ÚLTIMOS 10 MINUTOS", "si-rot", xalign=0))
        self.graf = Grafico(self.d)
        g.append(self.graf)
        leg = Gtk.Box(spacing=18)
        for nome, cor in (("CPU", C_CPU), ("RAM", C_RAM), ("GPU", C_GPU)):
            b = Gtk.Box(spacing=6)
            pt = Gtk.DrawingArea(width_request=8, height_request=8, valign=Gtk.Align.CENTER)
            pt.set_draw_func(lambda _a, cr, w, h, c=cor: (cr.set_source_rgb(*rgb(c)),
                                                          cr.arc(w / 2, h / 2, 4, 0, 7), cr.fill()))
            b.append(pt)
            b.append(rotulo(nome, "si-leg"))
            leg.append(b)
        g.append(leg)
        cx.append(g)
        # placas e disco
        pl = Gtk.Grid(column_spacing=16, row_spacing=12)
        cxp = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        cxp.add_css_class("si-cartao")
        cxp.append(rotulo("PLACAS DE VÍDEO E DISCO", "si-rot", xalign=0))
        cxp.append(pl)
        self.barras = {}
        for k, (nome, cor) in enumerate((("GTX 1060 · VRAM", C_GPU), ("Vega (integrada)", C_VEGA),
                                         ("Disco (sistema)", C_CPU))):
            n = rotulo(nome, "si-bar-nome", xalign=0, width_chars=16)
            b = Barra(cor)
            v = rotulo("", "si-bar-val", xalign=1, width_chars=14)
            pl.attach(n, 0, k, 1, 1)
            pl.attach(b, 1, k, 1, 1)
            pl.attach(v, 2, k, 1, 1)
            self.barras[k] = (b, v)
        cx.append(cxp)
        # containers
        bl = Gtk.Button()
        bl.add_css_class("si-linha")
        lc = Gtk.Box(spacing=14)
        lc.append(icone("view_in_ar", "si-linha-ic"))
        lc.append(rotulo("Containers e VMs", "si-linha-nome", xalign=0, hexpand=True))
        self.lbl_cont = rotulo("", "si-sub")
        lc.append(self.lbl_cont)
        lc.append(icone("chevron_right"))
        bl.set_child(lc)
        bl.connect("clicked", lambda *_: self.mostra_guests())
        cx.append(bl)
        # quem mais usa
        qm = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        qm.add_css_class("si-cartao")
        qm.append(rotulo("QUEM MAIS USA AGORA", "si-rot", xalign=0))
        self.top = Gtk.Grid(column_spacing=16, row_spacing=12)
        qm.append(self.top)
        self.top_w = []
        for k in range(3):
            n = rotulo("", "si-bar-nome", xalign=0, width_chars=16, ellipsize=Pango.EllipsizeMode.END)
            b = Barra(C_RAM)
            v = rotulo("", "si-bar-val", xalign=1, width_chars=14)
            self.top.attach(n, 0, k, 1, 1)
            self.top.attach(b, 1, k, 1, 1)
            self.top.attach(v, 2, k, 1, 1)
            self.top_w.append((n, b, v))
        cx.append(qm)
        # energia
        en = Gtk.Box(spacing=14, homogeneous=True)
        for ic, nome, acao, perigo in (("restart_alt", "Reiniciar servidor", "reboot", False),
                                       ("power_settings_new", "Desligar servidor", "shutdown", True)):
            b = Gtk.Button()
            b.add_css_class("si-acao")
            if perigo:
                b.add_css_class("perigo")
            h = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
            h.append(icone(ic))
            h.append(Gtk.Label(label=nome))
            b.set_child(h)
            b.connect("clicked", lambda _b, a=acao: self.confirma_servidor(a))
            en.append(b)
        cx.append(en)
        return rol

    # -- containers e VMs
    def _lista_guests(self):
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        cx.add_css_class("si-raiz")
        topo = Gtk.Box(spacing=14)
        v = Gtk.Button(valign=Gtk.Align.CENTER)
        v.set_child(icone("arrow_back"))
        v.add_css_class("redondo")
        v.add_css_class("pequeno")
        v.connect("clicked", lambda *_: self.raiz.set_visible_child_name("geral"))
        topo.append(v)
        self._g_topo = (v, rotulo("Containers e VMs", "si-titulo", xalign=0, hexpand=True))
        topo.append(self._g_topo[1])
        self.lbl_ram_total = rotulo("", "si-sub")
        topo.append(self.lbl_ram_total)
        cx.append(topo)
        self.chips = Gtk.Box(spacing=10)
        self.bt_chips = {}
        for k in ("todos", "ligados", "desligados"):
            b = Gtk.Button()
            b.add_css_class("si-chip")
            b.connect("clicked", lambda _b, k=k: (setattr(self, "filtro", k), self._monta_guests(True)))
            self.chips.append(b)
            self.bt_chips[k] = b
        cx.append(self.chips)
        rol = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        self.lista = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        rol.set_child(self.lista)
        cx.append(rol)
        self._chave_lista = None
        return cx

    def mostra_guests(self):
        self._monta_guests(True)
        self.raiz.set_visible_child_name("guests")

    def _monta_guests(self, forca=False):
        gs = self.d.guests
        lig = [g for g in gs if g.get("status") == "running"]
        des = [g for g in gs if g.get("status") != "running"]
        for k, n, lst in (("todos", "Todos", gs), ("ligados", "Ligados", lig), ("desligados", "Desligados", des)):
            self.bt_chips[k].set_label(f"{n} ({len(lst)})")
            (self.bt_chips[k].add_css_class if k == self.filtro else self.bt_chips[k].remove_css_class)("ativo")
        lst = {"todos": lig + des, "ligados": lig, "desligados": des}[self.filtro]
        chave = tuple((g["vmid"], g.get("status")) for g in lst)
        if chave != self._chave_lista or forca:
            self._chave_lista = chave
            ch = self.lista.get_first_child()
            while ch:
                n = ch.get_next_sibling()
                self.lista.remove(ch)
                ch = n
            self._linhas = {}
            for g in lst:
                self.lista.append(self._linha_guest(g))
        for g in lst:  # so os numeros mudam
            w = self._linhas.get(g["vmid"])
            if not w:
                continue
            cpu_l, bar, mem_l = w
            if g.get("status") == "running":
                cpu_l.set_text(f"CPU {100 * g.get('cpu', 0):.0f}%")
                bar.poe(100 * g.get("mem", 0) / g["maxmem"] if g.get("maxmem") else 0)
                mem_l.set_text(f"{gb(g.get('mem', 0))} / {gb(g.get('maxmem', 0))} GB")
            else:
                cpu_l.set_text("—")
                mem_l.set_text(f"{gb(g.get('maxmem', 0))} GB reservado")

    def _linha_guest(self, g):
        vmid, nome, tipo = g["vmid"], g.get("name") or str(g["vmid"]), g.get("type", "lxc")
        ligado = g.get("status") == "running"
        ic, _desc = GUESTS.get(nome, ("dns", ""))
        lin = Gtk.Box(spacing=14)
        lin.add_css_class("si-guest")
        if not ligado:
            lin.add_css_class("desligado")
        b = Gtk.Box(valign=Gtk.Align.CENTER)
        b.add_css_class("si-g-ic")
        i = icone(ic)
        i.set_hexpand(True)
        b.append(i)
        lin.append(b)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True, valign=Gtk.Align.CENTER)
        t = Gtk.Box(spacing=8)
        t.append(rotulo(nome, "si-g-nome", ellipsize=Pango.EllipsizeMode.END))
        t.append(rotulo(str(vmid), "si-g-id"))
        tg = rotulo("VM" if tipo == "qemu" else "CT", "si-tag", valign=Gtk.Align.CENTER)
        if tipo == "qemu":
            tg.add_css_class("vm")
        t.append(tg)
        if vmid == ESTA_TELA:
            tt = rotulo("ESTA TELA", "si-tag", valign=Gtk.Align.CENTER)
            tt.add_css_class("tela")
            t.append(tt)
        pt = Gtk.Box(valign=Gtk.Align.CENTER)
        pt.add_css_class("si-ok" if ligado else "si-off")
        t.append(pt)
        if not ligado:
            t.append(rotulo("desligado", "si-g-id"))
        v.append(t)
        d = Gtk.Box(spacing=10)
        cpu_l = rotulo("", "si-g-det", width_chars=8, xalign=0)
        d.append(cpu_l)
        bar = Barra(C_RAM, 6)
        bar.set_size_request(110, 6)
        bar.set_hexpand(False)
        if ligado:
            d.append(bar)
        mem_l = rotulo("", "si-g-det", xalign=0)
        d.append(mem_l)
        v.append(d)
        lin.append(v)
        if ligado:
            lin.append(bt_icone("restart_alt", lambda: self.confirma(g, "reboot"), "si-gb"))
            lin.append(bt_icone("power_settings_new", lambda: self.confirma(g, "shutdown"), "si-gb", "desl"))
            lin.append(bt_icone("stop", lambda: self.confirma(g, "stop"), "si-gb"))
        else:
            lin.append(bt_icone("play_arrow", lambda: self.confirma(g, "start"), "si-gb", "ligar"))
        self._linhas[vmid] = (cpu_l, bar, mem_l)
        return lin

    # -- atualizacao
    def atualiza(self):
        d = self.d
        for n in ("card_servidor", "card_servidor_rel"):
            if hasattr(self.c, n):
                getattr(self.c, n).atualiza()
        if not self.raiz.get_mapped():
            return
        self.ponto.remove_css_class("si-ok")
        self.ponto.remove_css_class("si-off")
        self.ponto.add_css_class("si-off" if d.erro or not d.no else "si-ok")
        if d.erro and not d.no:
            self.lbl_sub.set_text(f"sem conexão com o Proxmox ({d.erro[:60]})")
            return
        no = d.no or {}
        ver = (no.get("pveversion") or "").split("/")[1] if "/" in (no.get("pveversion") or "") else ""
        self.lbl_sub.set_text(f"{d.px.node} · Proxmox VE {ver.split('.')[0] if ver else ''} · ligado há "
                              f"{dur(no.get('uptime', 0))}")
        ci = no.get("cpuinfo") or {}
        mem = no.get("memory") or {}
        la = (no.get("loadavg") or ["–"])[0]
        a, p, d1, d2 = self.aneis["cpu"]
        a.poe(d.cpu())
        p.set_text(f"{d.cpu():.0f}%")
        modelo = (ci.get("model") or "").replace("AMD ", "").replace(" with Radeon Graphics", "")
        d1.set_text(f"{modelo} · {ci.get('cpus', '?')} threads")
        d2.set_text((f"{d.tcpu:.0f} °C · " if d.tcpu else "") + f"carga {str(la).replace('.', ',')}")
        a, p, d1, d2 = self.aneis["ram"]
        a.poe(d.ram())
        p.set_text(f"{d.ram():.0f}%")
        d1.set_text(f"{gb(mem.get('used', 0))} de {gb(mem.get('total', 0))} GB")
        d2.set_text(f"{gb(mem.get('total', 0) - mem.get('used', 0))} GB livres")
        a, p, d1, d2 = self.aneis["gpu"]
        g = d.gpu
        a.poe(g["uso"] if g else 0)
        p.set_text(f"{g['uso']:.0f}%" if g else "–")
        d1.set_text(g["nome"] if g else "GPU não encontrada")
        d2.set_text(f"{g['temp']:.0f} °C · {g['watts']:.0f} W" if g else "")
        self.graf.queue_draw()
        b, v = self.barras[0]
        b.poe(100 * g["vram"] / g["vram_total"] if g else 0)
        v.set_text(f"{g['vram'] / 1024:.1f} / {g['vram_total'] / 1024:.1f} GB".replace(".", ",") if g else "–")
        b, v = self.barras[1]
        vg = d.vega
        b.poe(vg["uso"] if vg else 0)
        v.set_text(f"{vg['uso']}% · {vg['vram'] // 1024 ** 2} MB" if vg else "–")
        b, v = self.barras[2]
        rf = no.get("rootfs") or {}
        b.poe(100 * rf.get("used", 0) / rf["total"] if rf.get("total") else 0)
        v.set_text(f"{rf.get('used', 0) / 1024 ** 3:.0f} / {rf.get('total', 0) / 1024 ** 3:.0f} GB")
        lig = d.ligados()
        n_off = len(d.guests) - len(lig)
        self.lbl_cont.set_text(f"{len(lig)} ligado{'s' if len(lig) != 1 else ''} · {n_off} desligado"
                               f"{'s' if n_off != 1 else ''}")
        top = sorted(lig, key=lambda x: x.get("mem", 0), reverse=True)[:3]
        for k, (n, b, v) in enumerate(self.top_w):
            if k < len(top):
                t = top[k]
                n.set_text(f"{t['vmid']} {t.get('name', '')}")
                b.poe(100 * t.get("mem", 0) / mem["total"] * 3 if mem.get("total") else 0)
                v.set_text(f"{gb(t.get('mem', 0))} GB · {100 * t.get('cpu', 0):.0f}%")
            else:
                n.set_text("")
                v.set_text("")
                b.poe(0)
        self.lbl_ram_total.set_text(f"RAM total {gb(mem.get('used', 0))} / {mem.get('total', 0) / 1024 ** 3:.0f} GB")
        if self.raiz.get_visible_child_name() == "guests":
            self._monta_guests()

    # -- confirmacao
    def _dialogo(self):
        if hasattr(self, "dlg_win"):
            return
        w = self.c._janela_overlay("sistema-confirma", "casa-janela")
        self.dlg_win = w
        sobre = Gtk.Overlay()
        fundo = Gtk.Box(hexpand=True, vexpand=True)
        fundo.add_css_class("fundo-pin")
        g = Gtk.GestureClick()
        g.connect("released", lambda *_: self._fecha())
        fundo.add_controller(g)
        sobre.set_child(fundo)
        d = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER,
                    width_request=600)
        d.add_css_class("si-dlg")
        d.add_controller(Gtk.GestureClick())
        self.dlg_ic = icone("power_settings_new", "si-dlg-ic")
        d.append(self.dlg_ic)
        self.dlg_t = rotulo("", "si-dlg-t", wrap=True, justify=Gtk.Justification.CENTER)
        self.dlg_s = rotulo("", "si-dlg-s", wrap=True, justify=Gtk.Justification.CENTER)
        d.append(self.dlg_t)
        d.append(self.dlg_s)
        self.dlg_pills = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
        self.pill_calma = Gtk.Button(label="Desligar com calma")
        self.pill_hora = Gtk.Button(label="Parar na hora")
        for b, m in ((self.pill_calma, "shutdown"), (self.pill_hora, "stop")):
            b.add_css_class("si-pill")
            b.connect("clicked", lambda _b, m=m: self._modo(m))
            self.dlg_pills.append(b)
        d.append(self.dlg_pills)
        bts = Gtk.Box(spacing=14, homogeneous=True, margin_top=6)
        c = Gtk.Button(label="Cancelar")
        c.add_css_class("si-dlg-bt")
        c.connect("clicked", lambda *_: self._fecha())
        bts.append(c)
        self.dlg_ok = Gtk.Button()
        self.dlg_ok.add_css_class("si-dlg-bt")
        self.dlg_ok.connect("clicked", lambda *_: self._executa())
        bts.append(self.dlg_ok)
        d.append(bts)
        sobre.add_overlay(d)
        w.set_child(sobre)

    def _modo(self, m):
        self._acao = m
        (self.pill_calma.add_css_class if m == "shutdown" else self.pill_calma.remove_css_class)("ativo")
        (self.pill_hora.add_css_class if m == "stop" else self.pill_hora.remove_css_class)("ativo")
        self.dlg_ok.set_label("Desligar" if m == "shutdown" else "Parar agora")

    def _mostra(self, ic, cor_ic, titulo, sub, ok, cor_ok, pills):
        self._dialogo()
        self.dlg_ic.set_text(ic)
        for c in ("azul", "verde"):
            self.dlg_ic.remove_css_class(c)
        if cor_ic:
            self.dlg_ic.add_css_class(cor_ic)
        self.dlg_t.set_text(titulo)
        self.dlg_s.set_text(sub)
        self.dlg_ok.set_label(ok)
        for c in ("vermelho", "azul", "verde"):
            self.dlg_ok.remove_css_class(c)
        self.dlg_ok.add_css_class(cor_ok)
        self.dlg_pills.set_visible(pills)
        self.c._mostra_suave(self.dlg_win)

    def confirma(self, g, acao):
        self._alvo, self._acao = g, acao
        nome, vmid = g.get("name") or str(g["vmid"]), g["vmid"]
        desc = GUESTS.get(nome, ("", ""))[1] or "Os serviços dele param até você ligar de novo."
        if vmid == ESTA_TELA and acao != "start":
            desc = "Esta tela some (é ela que está rodando aí). " + ("Ela volta sozinha em alguns segundos."
                                                                     if acao == "reboot" else
                                                                     "Para ligar de novo, use o Proxmox.")
        if acao == "start":
            self._mostra("play_circle", "verde", f"Ligar “{nome}” ({vmid})?", "Ele volta a funcionar em alguns segundos.",
                         "Ligar", "verde", False)
        elif acao == "reboot":
            self._mostra("restart_alt", "azul", f"Reiniciar “{nome}” ({vmid})?",
                         "Ele desliga com calma e liga de novo. " + (desc if vmid == ESTA_TELA else ""),
                         "Reiniciar", "azul", False)
        else:
            self._mostra("power_settings_new", None, f"Desligar “{nome}” ({vmid})?", desc, "Desligar", "vermelho", True)
            self._modo(acao)

    def confirma_servidor(self, acao):
        self._alvo, self._acao = "servidor", acao
        if acao == "reboot":
            self._mostra("restart_alt", "azul", "Reiniciar o servidor?",
                         "Tudo (casa, câmeras, IA e esta tela) desliga e volta em alguns minutos.", "Reiniciar",
                         "azul", False)
        else:
            self._mostra("power_settings_new", None, "Desligar o servidor?",
                         "Tudo desliga: casa, câmeras, IA e esta tela. Para ligar de novo, só no botão do PC.",
                         "Desligar", "vermelho", False)

    def _fecha(self):
        self.c._esconde_suave(self.dlg_win)

    def _executa(self):
        alvo, acao = self._alvo, self._acao
        self._fecha()
        nomes = {"start": "Ligando", "shutdown": "Desligando", "stop": "Parando", "reboot": "Reiniciando"}

        def faz():
            try:
                if alvo == "servidor":
                    self.d.px.servidor(acao)
                    txt = f"{nomes[acao]} o servidor…"
                else:
                    self.d.px.acao(alvo.get("type", "lxc"), alvo["vmid"], acao)
                    txt = f"{nomes[acao]} {alvo.get('name') or alvo['vmid']}…"
                GLib.idle_add(self.c._aviso, txt, 3, "power_settings_new")
            except Exception as e:
                GLib.idle_add(self.c._aviso, f"O Proxmox recusou: {e}"[:80], 4, "error_outline")
        threading.Thread(target=faz, daemon=True).start()


# ===================================================================== card do inicio
class CardServidor:
    def __init__(self, central, pagina, carrossel=False):
        """carrossel=True: dentro do carrossel do relogio (quem desliza / tem os pontinhos e o carrossel)."""
        self.c, self.p = central, pagina
        self.raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.raiz.add_css_class("tocando-cartao")
        self.raiz.add_css_class("si-card")
        topo = Gtk.Box(spacing=10)
        topo.append(icone("dns", "si-titulo-ic"))
        topo.append(rotulo("Servidor", "si-card-t"))
        self.ponto = Gtk.Box(valign=Gtk.Align.CENTER, margin_start=4)
        self.ponto.add_css_class("si-ok")
        topo.append(self.ponto)
        self.sub = rotulo("", "si-sub", xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
        topo.append(self.sub)
        ex = Gtk.Button(valign=Gtk.Align.CENTER)
        ex.set_child(icone("open_in_full"))
        ex.add_css_class("redondo")
        ex.add_css_class("pequeno")
        ex.connect("clicked", lambda *_: self.c.abrir_aqui("sistema"))
        topo.append(ex)
        self.raiz.append(topo)
        # no carrossel do relogio (coluna estreita): os tres aneis um embaixo do outro
        h = Gtk.Box(spacing=10, homogeneous=True,
                    orientation=Gtk.Orientation.VERTICAL if carrossel else Gtk.Orientation.HORIZONTAL)
        self.minis = {}
        for k, nome, cor in (("cpu", "CPU", C_CPU), ("ram", "RAM", C_RAM), ("gpu", "GPU", C_GPU)):
            m = Gtk.Box(spacing=10)
            m.add_css_class("si-mini")
            ov = Gtk.Overlay()
            a = Anel(cor, 62 if carrossel else 74, 8)
            ov.set_child(a)
            pct = rotulo("–", "si-mini-pct", halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
            ov.add_overlay(pct)
            m.append(ov)
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
            v.append(rotulo(nome, "si-mini-n", xalign=0))
            s1 = rotulo("", "si-mini-s", xalign=0)
            s2 = rotulo("", "si-mini-s", xalign=0)
            v.append(s1)
            v.append(s2)
            m.append(v)
            h.append(m)
            self.minis[k] = (a, pct, s1, s2)
        self.raiz.append(h)
        self.dots = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER, margin_top=2)
        self.raiz.append(self.dots)
        if carrossel:
            self.dots.set_visible(False)
            return
        import frigate_cam
        frigate_cam.gesto_cartao(h, lambda: self.c.abrir("sistema"), self.passa)

    def passa(self, d):
        self.c.card_volta_cameras(d)

    def pontos(self, n, ativo):
        ch = self.dots.get_first_child()
        while ch:
            x = ch.get_next_sibling()
            self.dots.remove(ch)
            ch = x
        self.dots.set_visible(n > 1)
        for k in range(n):
            b = Gtk.Box()
            b.add_css_class("cam-dot")
            if k == ativo:
                b.add_css_class("ativo")
            self.dots.append(b)

    def atualiza(self):
        d = self.p.d
        self.ponto.remove_css_class("si-ok")
        self.ponto.remove_css_class("si-off")
        self.ponto.add_css_class("si-off" if d.erro or not d.no else "si-ok")
        if not d.no:
            self.sub.set_text("conectando ao Proxmox…" if not d.erro else "sem conexão com o Proxmox")
            return
        self.sub.set_text(f"{d.px.node} · ligado há {dur(d.no.get('uptime', 0))}")
        mem = d.no.get("memory") or {}
        la = (d.no.get("loadavg") or ["–"])[0]
        a, p, s1, s2 = self.minis["cpu"]
        a.poe(d.cpu())
        p.set_text(f"{d.cpu():.0f}%")
        s1.set_text(f"{d.tcpu:.0f} °C" if d.tcpu else "")
        s2.set_text(f"carga {str(la).replace('.', ',')[:3]}")
        a, p, s1, s2 = self.minis["ram"]
        a.poe(d.ram())
        p.set_text(f"{d.ram():.0f}%")
        s1.set_text(f"{mem.get('used', 0) / 1024 ** 3:.1f}/{mem.get('total', 0) / 1024 ** 3:.0f} GB".replace(".", ","))
        s2.set_text("")
        a, p, s1, s2 = self.minis["gpu"]
        g = d.gpu
        a.poe(g["uso"] if g else 0)
        p.set_text(f"{g['uso']:.0f}%" if g else "–")
        s1.set_text(g["nome"].replace(" 6GB", "") if g else "")
        s2.set_text(f"{g['temp']:.0f} °C" if g else "")
