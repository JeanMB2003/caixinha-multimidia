# -*- coding: utf-8 -*-
"""Ajustes > Redes: o cabo (IP, velocidade do link, download e upload de agora) e o Wi-Fi, no mesmo jeito da pagina
Bluetooth. Quem fala com o Wi-Fi e o sistema_pc.py do conector (o app do PC usa o mesmo). Sem placa, tudo aparece
desligado com o aviso; se a placa surgir, a pagina muda sozinha."""
import fcntl
import glob
import os
import socket
import struct
import sys
import threading
import time

from gi.repository import GLib, Gtk, Pango

import rapida_ui
import tema

NET = "/sys/class/net"
LINK = "/mnt/link-servidor"  # velocidade da placa de verdade (o Proxmox entrega; a do conteiner e virtual)

CSS = """
.rd-taxa { padding: 12px 18px 14px 18px; }
.rd-taxa + .rd-taxa { border-left: 1px solid alpha(white, 0.07); }
.rd-rot { font-size: 13px; color: alpha(white, 0.65); }
.rd-rot-ic { font-size: 18px; color: #6CCBFF; }
.rd-val { font-size: 26px; font-weight: 600; color: white; }
.rd-un { font-size: 14px; color: alpha(white, 0.65); }
.rd-uso { font-size: 12px; font-weight: 600; border-radius: 999px; padding: 3px 11px; background: alpha(#6CCBFF, 0.22);
          color: white; }
.rd-dlg { background: alpha(#0a1d58, 0.98); border-radius: 26px; padding: 24px; border: 1px solid alpha(white, 0.12);
          color: white; }
.rd-dlg-t { font-size: 19px; font-weight: 600; }
.aj-flut .rd-taxa { padding: 10px 16px 12px 16px; }
.aj-flut .rd-val { font-size: 24px; }
"""


def _wifi():
    if "/opt/caixinha-bt" not in sys.path:
        sys.path.append("/opt/caixinha-bt")
    import sistema_pc
    return sistema_pc


def _ler(p):
    try:
        with open(p) as f:
            return f.read().strip()
    except OSError:
        return ""


def cabo():
    """(nome, ip, ligado) da rede por cabo."""
    for p in sorted(glob.glob(NET + "/*")):
        n = os.path.basename(p)
        if n == "lo" or not os.path.isdir(p) or os.path.exists(p + "/phy80211") or os.path.exists(p + "/wireless") \
                or n.startswith(("docker", "veth", "br-", "tun", "tap")):
            continue
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            ip = socket.inet_ntoa(fcntl.ioctl(s.fileno(), 0x8915, struct.pack("256s", n[:15].encode()))[20:24])
        except OSError:
            ip = ""
        finally:
            s.close()
        return n, ip, _ler(p + "/operstate") in ("up", "unknown")
    return "", "", False


def link():
    v = _ler(LINK)
    n = int(v) if v.lstrip("-").isdigit() else 0
    if n <= 0:
        return ""
    return f"{n / 1000:g} Gb/s".replace(".", ",") if n >= 1000 else f"{n} Mb/s"


def resumo():
    _n, ip, on = cabo()
    return " · ".join(x for x in ("Cabo", link()) if x) if on and ip else "Sem conexão"


def curto():
    _n, ip, on = cabo()
    return "Cabo" if on and ip else "Wi-Fi" if any(_ler(p + "/operstate") == "up" for p in glob.glob(NET + "/wl*")) else "Sem rede"


def taxa(bps):
    m = bps / 1e6
    if m >= 100:
        return f"{m:.0f}", "Mb/s"
    if m >= 0.1:
        return f"{m:.1f}".replace(".", ","), "Mb/s"
    return f"{bps / 1e3:.0f}", "kb/s"


def sinal(n):
    return "sinal forte" if n >= 70 else "sinal bom" if n >= 45 else "sinal fraco"


class Redes:
    PONTOS = 40

    def __init__(self, aj):
        import ajustes_ui as A
        self.A, self.aj, self.c = A, aj, aj.c
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 4)
        self.w, self.chave, self.ocupado, self.relogio, self.antes = {"tem": False}, None, False, None, None
        self.hist = {"rx": [], "tx": []}
        p = self.p = aj._pagina("redes", "Redes")
        p.append(A.rotulo("Conexão cabeada", "aj-lbl", xalign=0))
        g = A.grupo(p)
        self.uso = A.rotulo("Em uso", "rd-uso")
        _w, self.r_ip = A.linha(g, "Cabo de rede", "", "lan", "#1d9e75", extra=[self.uso])
        self.l_link, self.r_link = A.linha(g, "Velocidade do link", "", "speed", "#3a4670")
        t = Gtk.Box(homogeneous=True)
        self.vals, self.graf = {}, {}
        for k, nome, ic in (("rx", "Download agora", "arrow_downward"), ("tx", "Upload agora", "arrow_upward")):
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
            v.add_css_class("rd-taxa")
            h = Gtk.Box(spacing=6)
            i = rapida_ui.icone(ic)
            i.add_css_class("rd-rot-ic")
            h.append(i)
            h.append(A.rotulo(nome, "rd-rot", xalign=0))
            v.append(h)
            h = Gtk.Box(spacing=6)
            n, u = A.rotulo("0", "rd-val", xalign=0), A.rotulo("kb/s", "rd-un", valign=Gtk.Align.END, margin_bottom=4)
            h.append(n)
            h.append(u)
            v.append(h)
            d = Gtk.DrawingArea(height_request=36, hexpand=True)
            d.set_draw_func(self._desenha, k)
            v.append(d)
            t.append(v)
            self.vals[k], self.graf[k] = (n, u), d
        g.append(t)
        p.append(A.rotulo("Wi-Fi", "aj-lbl", xalign=0))
        g = A.grupo(p)
        self.sw = A.chave(False, self._liga)
        _w, self.r_wifi = A.linha(g, "Wi-Fi", "Verificando…", "wifi", "#2f6fe4", extra=[self.sw])
        p.append(A.rotulo("Redes salvas", "aj-lbl", xalign=0))
        self.g_salvas = A.grupo(p)
        p.append(A.rotulo("Disponíveis", "aj-lbl", xalign=0))
        self.g_perto = A.grupo(p)
        self._pinta()

    # ---- cabo
    def visivel(self):
        return self.p.get_mapped() and self.aj.pilha.get_visible_child_name() == "redes"

    def mostra(self):
        self.antes = None
        self._mede()
        self._le()
        if not self.relogio:
            self.n = 0
            self.relogio = GLib.timeout_add_seconds(1, self._tique)

    def _tique(self):
        if not self.visivel():
            self.n += 1
            if self.n > 2:  # (abrindo o painel: a pagina so aparece um instante depois)
                self.relogio = None
                return False
            return True
        self.n = 0
        self._mede()
        if int(time.monotonic()) % 10 == 0:
            self._le()
        return True

    def _mede(self):
        n, ip, on = cabo()
        self.uso.set_visible(bool(on and ip))
        self.A.resumo(self.r_ip, ip if on and ip else "Desconectado")
        v = link()
        self.l_link.set_visible(bool(v))
        self.A.resumo(self.r_link, v)
        if not n:
            return
        agora = time.monotonic(), {k: int(_ler(f"{NET}/{n}/statistics/{k}_bytes") or 0) for k in ("rx", "tx")}
        if self.antes and agora[0] > self.antes[0]:
            for k in ("rx", "tx"):
                b = max(0, agora[1][k] - self.antes[1][k]) * 8 / (agora[0] - self.antes[0])
                self.hist[k] = (self.hist[k] + [b])[-self.PONTOS:]
                a, u = taxa(b)
                self.vals[k][0].set_text(a)
                self.vals[k][1].set_text(u)
                self.graf[k].queue_draw()
        self.antes = agora

    def _desenha(self, _a, cr, w, h, k):
        """Os ultimos 40 s; as duas linhas usam a mesma escala, para dar para comparar."""
        v = self.hist[k]
        if len(v) < 2:
            return
        topo = max(1e6, *self.hist["rx"], *self.hist["tx"])
        px = [(w - (len(v) - 1 - i) * w / (self.PONTOS - 1), h - 2 - x / topo * (h - 5)) for i, x in enumerate(v)]
        r, g, b = tema.cor("#6CCBFF")[:3]
        cr.move_to(px[0][0], h)
        for x, y in px:
            cr.line_to(x, y)
        cr.line_to(px[-1][0], h)
        cr.close_path()
        cr.set_source_rgba(r, g, b, 0.18)
        cr.fill()
        cr.move_to(*px[0])
        for x, y in px[1:]:
            cr.line_to(x, y)
        cr.set_source_rgb(r, g, b)
        cr.set_line_width(2)
        cr.stroke()

    # ---- Wi-Fi (nmcli demora: sempre fora da tela)
    def _faz(self, f, fim=None):
        if self.ocupado:
            return
        self.ocupado = True

        def corre():
            try:
                r, erro = f(_wifi()), ""
            except Exception as e:
                r, erro = None, str(e) if type(e).__name__ == "Falha" else "O Wi-Fi da caixinha não respondeu"
                print("redes:", repr(e), flush=True)

            def chega():
                self.ocupado = False
                if r is not None:
                    self.w = r
                elif not fim:
                    self.w = {**self.w, "falta": erro} if self.w.get("tem") else self.w
                if fim:
                    fim(erro)
                self._pinta()
                return False
            GLib.idle_add(chega)
        threading.Thread(target=corre, daemon=True).start()

    def _le(self, procura=False):
        self._faz(lambda s: s.wifi(procura))

    def _muda(self, dados, fim=None):
        def acabou(erro):
            if fim:
                fim(erro)
            elif erro:
                self.c._aviso(erro, 4, "wifi_off")
            self.chave = None
        if self.ocupado:
            GLib.timeout_add(300, lambda: (self._muda(dados, fim), False)[1])
            return
        self._faz(lambda s: s.muda_wifi(dados), acabou)

    def _liga(self, v):
        if not getattr(self, "_sinc", False):
            self._muda({"op": "ligar", "valor": bool(v)})

    def _pinta(self):
        w = self.w
        pronto = bool(w.get("tem") and w.get("pronto"))
        self._sinc = True
        self.sw.set_active(bool(pronto and w.get("ligado")))
        self._sinc = False
        self.sw.set_sensitive(pronto)
        self.A.resumo(self.r_wifi, "Adaptador Wi-Fi não disponível" if not w.get("tem") else w.get("falta") or
                      ("Desligado" if not w.get("ligado") else f"Conectado a {w['rede']}" if w.get("rede") else "Ligado"))
        on = bool(pronto and w.get("ligado"))
        k = repr([on, w.get("redes"), w.get("salvas"), self.ocupado])
        if k == self.chave:
            return
        self.chave = k
        A, M = self.A, rapida_ui.M
        M.limpa(self.g_salvas)
        M.limpa(self.g_perto)
        redes = w.get("redes") or [] if on else []
        perto = {r["nome"] for r in redes}
        salvas = [r for r in redes if r.get("salva") or r.get("em_uso")]
        salvas += [{"nome": n, "longe": True} for n in w.get("salvas") or [] if on and n not in perto]
        for r in salvas:
            mais = rapida_ui.bt_redondo("more_vert", lambda: None, "pequeno")
            mais.connect("clicked", lambda b, r=r: self._menu(b, r))
            A.linha(self.g_salvas, r["nome"], "Fora de alcance" if r.get("longe") else
                    ("Conectada · " if r.get("em_uso") else "Salva · ") + sinal(r["sinal"]), "wifi",
                    "#2f6fe4" if r.get("em_uso") else "#3a4670", extra=[mais])
        if not salvas:
            A.linha(self.g_salvas, "Nenhuma rede salva", "", desligada=not on)
        for r in redes:
            if r not in salvas:
                A.linha(self.g_perto, r["nome"], ("Com senha · " if r["senha"] else "Aberta · ") + sinal(r["sinal"]),
                        "wifi_lock" if r["senha"] else "wifi", "#3a4670", lambda r=r: self._conecta(r), seta=False)
        if on:
            A.linha(self.g_perto, "Outra rede", "Digitar o nome da rede", "add", "#3a4670", lambda: self._dialogo(None))
        A.linha(self.g_perto, "Procurar redes", "", "search", "#3a4670",
                (lambda: (self.c._aviso("Procurando redes…", 2, "wifi"), self._le(True))) if on else None,
                desligada=not on)

    def _conecta(self, r):
        if r.get("senha") and not r.get("salva"):
            return self._dialogo(r["nome"])
        self.c._aviso(f"Conectando a {r['nome']}…", 3, "wifi")
        self._muda({"op": "conectar", "nome": r["nome"]})

    def _menu(self, b, r):
        pt = b.compute_point(b.get_root(), self.A._ponto(0, 0))
        y = pt[1].y if pt and pt[0] else 600
        itens = []
        if r.get("em_uso"):
            itens = [("wifi_off", "Desconectar", lambda: self._muda({"op": "desconectar"}), False), None]
        elif not r.get("longe"):
            itens = [("wifi", "Conectar", lambda: self._conecta({**r, "salva": True}), False), None]
        itens.append(("delete", "Esquecer", lambda: self._muda({"op": "esquecer", "nome": r["nome"]}), True))
        rapida_ui.M.appinfo_ui.menu_simples(self.c, itens, 360, y_abaixo=y + 44, y_acima=y - 4)

    # ---- senha (e o nome, em "Outra rede")
    def _dialogo(self, nome):
        if not hasattr(self, "dlg"):
            self._monta_dialogo()
        self.nome = nome
        self.d_tit.set_text(f"Conectar a “{nome}”" if nome else "Outra rede")
        self.d_nome.set_visible(not nome)
        self.d_nome.set_text("")
        self.d_senha.set_text("")
        self.d_erro.set_text("")
        self.d_ok.set_sensitive(True)
        self.d_ok.set_label("Conectar")
        self.c._mostra_suave(self.dlg)
        GLib.timeout_add(250, lambda: ((self.d_senha if nome else self.d_nome).grab_focus(), False)[1])

    def _monta_dialogo(self):
        A, c = self.A, self.c
        w = self.dlg = c._janela_overlay("rede-senha", "casa-janela")
        sobre, fundo = Gtk.Overlay(), Gtk.Box(hexpand=True, vexpand=True)
        fundo.add_css_class("fundo-pin")
        c.liga_fora(fundo, self._fecha)
        sobre.set_child(fundo)
        d = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, halign=Gtk.Align.CENTER, valign=Gtk.Align.START,
                    margin_top=150, width_request=480)  # em cima: o teclado da tela cobre a metade de baixo
        d.add_css_class("rd-dlg")
        d.add_controller(Gtk.GestureClick())
        self.d_tit = A.rotulo("", "rd-dlg-t", xalign=0, ellipsize=Pango.EllipsizeMode.END)
        d.append(self.d_tit)
        self.d_nome = Gtk.Entry(placeholder_text="Nome da rede", max_length=32)
        self.d_senha = Gtk.Entry(placeholder_text="Senha", visibility=False, max_length=63,
                                 input_purpose=Gtk.InputPurpose.PASSWORD)
        self.d_senha.set_icon_from_icon_name(Gtk.EntryIconPosition.SECONDARY, "view-reveal-symbolic")
        self.d_senha.connect("icon-press", lambda e, *_: e.set_visibility(not e.get_visibility()))
        for e in (self.d_nome, self.d_senha):
            e.add_css_class("cx-campo")
            e.connect("activate", lambda *_: self._confirma())
            d.append(e)
        self.d_erro = A.rotulo("", "aj-erro", xalign=0)
        d.append(self.d_erro)
        h = Gtk.Box(spacing=10, homogeneous=True)
        nao = Gtk.Button(label="Cancelar")
        nao.connect("clicked", lambda *_: self._fecha())
        self.d_ok = Gtk.Button(label="Conectar")
        self.d_ok.add_css_class("forte")
        self.d_ok.connect("clicked", lambda *_: self._confirma())
        for b in (nao, self.d_ok):
            b.add_css_class("cx-bt")
            h.append(b)
        d.append(h)
        sobre.add_overlay(d)
        w.set_child(sobre)

    def _fecha(self):
        self.d_senha.set_text("")
        self.c._esconde_suave(self.dlg)

    def _confirma(self):
        nome, senha = self.nome or self.d_nome.get_text().strip(), self.d_senha.get_text()
        if not nome:
            return self.d_erro.set_text("Digite o nome da rede")
        if (self.nome or senha) and len(senha) < 8:
            return self.d_erro.set_text("A senha tem pelo menos 8 caracteres")
        self.d_erro.set_text("")
        self.d_ok.set_sensitive(False)
        self.d_ok.set_label("Conectando…")

        def fim(erro):
            self.d_ok.set_sensitive(True)
            self.d_ok.set_label("Conectar")
            if erro:
                self.d_erro.set_text(erro)
            else:
                self._fecha()
                self.c._aviso(f"Conectada a {nome}", 3, "wifi")
        self._muda({"op": "conectar", "nome": nome, "senha": senha, "oculta": not self.nome}, fim)
