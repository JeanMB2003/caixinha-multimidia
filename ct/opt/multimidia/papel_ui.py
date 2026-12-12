"""
Ajustes > Papel de parede e estilo (como o do ChromeOS): previa, cores de destaque (do papel ou escolhidas),
Colorido / Noturno / Auto, papeis do sistema e "Sua foto" (enviada do celular/PC por QR code ou de um pendrive).
"""
import colorsys
import glob
import math
import os
import secrets
import time

from gi.repository import Gdk, GLib, Gtk, Pango

import tema

PORTA = 8097  # servidor da central (o mesmo da extensao "Tocar na Caixinha")

CSS = """
.pp-raiz { padding: 18px 18px 24px 18px; }
.pp-titulo { font-size: 28px; font-weight: 300; }
.pp-cartao { background: alpha(#06143d, 0.62); border-radius: 24px; padding: 18px; border: 1px solid alpha(white, 0.08); }
.pp-rot { font-size: 14px; font-weight: 700; letter-spacing: 1.4px; color: alpha(white, 0.62); }
.pp-sub { font-size: 15px; color: alpha(white, 0.75); }
.pp-previa { border-radius: 18px; border: 2px solid alpha(white, 0.25); }
.pp-previa-hora { font-size: 52px; font-weight: 200; color: white; }
.pp-previa-card { background: alpha(#06143d, 0.62); border-radius: 10px; }
.pp-previa-bola { background: alpha(white, 0.85); border-radius: 999px; min-width: 34px; min-height: 34px; }
.pp-previa-barra { background: alpha(#040d2b, 0.94); }
.pp-previa-pilula { background: #6CCBFF; border-radius: 999px; min-width: 56px; min-height: 14px; }
.pp-previa-linha { background: #6CCBFF; border-radius: 999px; min-height: 3px; }
button.pp-amostra { background: alpha(white, 0.08); border-radius: 16px; border: 2px solid transparent; box-shadow: none;
                    min-height: 70px; padding: 0; }
button.pp-amostra:hover { background: alpha(white, 0.14); }
button.pp-amostra.ativo { border-color: #6CCBFF; background: alpha(#6CCBFF, 0.14); }
button.pp-modo { background: alpha(white, 0.08); border-radius: 16px; border: none; box-shadow: none; color: white;
                 min-height: 70px; padding: 6px; }
button.pp-modo:hover { background: alpha(white, 0.14); }
button.pp-modo.ativo { background: #6CCBFF; color: #0A2A4D; }
.pp-modo .icone { font-size: 24px; }
button.pp-passo { background: alpha(white, 0.08); border-radius: 999px; border: none; box-shadow: none; color: white;
                  min-width: 34px; min-height: 34px; padding: 0; }
button.pp-passo:hover { background: alpha(white, 0.16); }
.pp-passo .icone { font-size: 22px; }
.pp-hora { font-size: 17px; font-weight: 600; min-width: 40px; }
.pp-modo-nome { font-size: 15px; font-weight: 600; }
button.pp-papel { padding: 0; border-radius: 14px; border: 2px solid transparent; box-shadow: none; background: alpha(white, 0.06); }
button.pp-papel.ativo { border-color: #6CCBFF; }
.pp-mini { border-radius: 12px; }
.pp-papel-nome { font-size: 13px; font-weight: 600; color: white; padding: 18px 8px 6px 8px;
                 background-image: linear-gradient(to bottom, transparent, alpha(black, 0.55)); }
.pp-check { background: #6CCBFF; color: #0A2A4D; border-radius: 999px; min-width: 26px; min-height: 26px; font-size: 18px;
            margin: 7px; }
button.pp-foto { border: 2px dashed alpha(white, 0.35); border-radius: 14px; background: alpha(white, 0.04); box-shadow: none;
                 color: white; }
button.pp-foto:hover { background: alpha(white, 0.10); }
.pp-foto .icone { font-size: 30px; }
.pp-dialogo { background: alpha(#0a1d58, 0.98); border-radius: 26px; padding: 24px; border: 1px solid alpha(white, 0.12);
              box-shadow: 0 14px 44px alpha(black, 0.6); }
.pp-dlg-titulo { font-size: 24px; font-weight: 600; }
.pp-qr { background: white; border-radius: 16px; padding: 12px; }
button.pp-opcao { background: alpha(white, 0.08); border-radius: 16px; border: none; box-shadow: none; color: white;
                  padding: 12px 16px; }
button.pp-opcao:hover { background: alpha(white, 0.14); }
.pp-opcao .icone { font-size: 26px; color: #6CCBFF; }
.pp-opcao-nome { font-size: 16px; font-weight: 600; }
.pp-opcao-sub { font-size: 13px; color: alpha(white, 0.68); }
.pp-url { font-size: 14px; color: alpha(white, 0.75); }
"""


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


def _quadrantes(h):
    """4 cores da amostra (como as bolinhas do ChromeOS)."""
    if h == "cinza":
        return [(0.80, 0.80, 0.82), (0.20, 0.20, 0.22), (0.45, 0.45, 0.48), (0.66, 0.66, 0.68)]
    f = h / 360
    return [colorsys.hls_to_rgb(f, 0.48, 0.62), colorsys.hls_to_rgb(f, 0.22, 0.50),
            colorsys.hls_to_rgb(f, 0.40, 0.55), colorsys.hls_to_rgb(f, 0.74, 0.70)]


def lista_imagens():
    """Fotos de pendrives (/media, /mnt) e das pastas de imagens do usuario."""
    casa = os.path.expanduser("~")
    pastas = ["/media", "/mnt", "/run/media", os.path.join(casa, "Imagens"), os.path.join(casa, "Pictures"),
              os.path.join(casa, "Downloads")]
    achou = []
    for p in pastas:
        for ext in ("jpg", "jpeg", "png", "webp", "JPG", "JPEG", "PNG"):
            achou += glob.glob(os.path.join(p, "**", "*." + ext), recursive=True)
            if len(achou) > 200:
                break
    achou = sorted(set(achou), key=lambda f: os.path.getmtime(f) if os.path.exists(f) else 0, reverse=True)
    return achou[:60]


class PaginaPapel:
    def __init__(self, central):
        self.c = central
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        self.token, self.token_ate = None, 0
        rol = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, hexpand=True)
        self.raiz = rol
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        cx.add_css_class("pp-raiz")
        rol.set_child(cx)
        topo = Gtk.Box(spacing=14)
        self.topo = topo
        b = Gtk.Button()
        b.set_child(icone("arrow_back"))
        b.add_css_class("redondo")
        b.add_css_class("pequeno")
        b.connect("clicked", lambda *_: central.volta_de_sub())
        topo.append(b)
        topo.append(rotulo("Papel de parede e estilo", "pp-titulo", xalign=0))
        cx.append(topo)

        # ---- previa + cores
        c1 = Gtk.Box(spacing=18)
        c1.add_css_class("pp-cartao")
        cx.append(c1)
        prev = Gtk.Overlay(width_request=212, height_request=376, valign=Gtk.Align.START)
        prev.set_overflow(Gtk.Overflow.HIDDEN)
        prev.add_css_class("pp-previa")
        self.prev_fundo = Gtk.DrawingArea(width_request=212, height_request=376)
        self.prev_fundo.set_draw_func(self._desenha_previa)
        prev.set_child(self.prev_fundo)
        pv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_start=12, margin_end=12, margin_top=40)
        self.prev_hora = rotulo(time.strftime("%H:%M"), "pp-previa-hora")
        pv.append(self.prev_hora)
        card1 = Gtk.Box(height_request=42, margin_top=4)
        card1.add_css_class("pp-previa-card")
        linha = Gtk.Box(width_request=70, height_request=3, valign=Gtk.Align.CENTER, margin_start=10)
        linha.add_css_class("pp-previa-linha")
        card1.append(linha)
        pv.append(card1)
        card2 = Gtk.Box(height_request=74)
        card2.add_css_class("pp-previa-card")
        pv.append(card2)
        bolas = Gtk.Box(spacing=18, halign=Gtk.Align.CENTER, margin_top=18)
        for _ in range(3):
            o = Gtk.Box()
            o.add_css_class("pp-previa-bola")
            bolas.append(o)
        pv.append(bolas)
        prev.add_overlay(pv)
        barra = Gtk.Box(height_request=26, valign=Gtk.Align.END)
        barra.add_css_class("pp-previa-barra")
        pil = Gtk.Box(halign=Gtk.Align.END, valign=Gtk.Align.CENTER, hexpand=True, margin_end=10)
        pil.add_css_class("pp-previa-pilula")
        barra.append(pil)
        prev.add_overlay(barra)
        c1.append(prev)

        dir_ = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, hexpand=True)
        dir_.append(rotulo("CORES DE DESTAQUE", "pp-rot", xalign=0))
        l = Gtk.Box(spacing=8)
        l.append(rotulo("Usar as cores do papel de parede", "pp-sub", xalign=0, hexpand=True, wrap=True))
        self.sw_auto = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.sw_auto.connect("state-set", self._sw_auto)
        l.append(self.sw_auto)
        dir_.append(l)
        l = Gtk.Box(spacing=8)
        l.append(rotulo("Fonte escura automática em papel claro", "pp-sub", xalign=0, hexpand=True, wrap=True))
        self.sw_fonte = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.sw_fonte.connect("state-set", lambda _s, v: (not getattr(self, "_sinc", False) and
                                                           tema.muda(fonte_auto=bool(v)), False)[1])
        l.append(self.sw_fonte)
        dir_.append(l)
        g = Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True)
        self.amostras = []
        for i, h in enumerate(tema.AMOSTRAS):
            b = Gtk.Button(hexpand=True)
            b.add_css_class("pp-amostra")
            ov = Gtk.Overlay()
            da = Gtk.DrawingArea(width_request=46, height_request=46, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
            da.set_draw_func(self._desenha_amostra, i)
            ov.set_child(da)
            ck = icone("check", "pp-check")
            ck.set_halign(Gtk.Align.END)
            ck.set_valign(Gtk.Align.END)
            ov.add_overlay(ck)
            b.set_child(ov)
            b.connect("clicked", lambda _b, i=i: self._amostra(i))
            g.attach(b, i % 3, i // 3, 1, 1)
            self.amostras.append((b, da, ck))
        dir_.append(g)
        modos = Gtk.Box(spacing=10, homogeneous=True, margin_top=4)
        self.bt_modos = {}
        for m, nome, ic in (("colorido", "Colorido", "palette"), ("noturno", "Noturno", "dark_mode"),
                            ("auto", "Auto", "brightness_auto")):
            b = Gtk.Button()
            b.add_css_class("pp-modo")
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER)
            v.append(icone(ic))
            v.append(rotulo(nome, "pp-modo-nome"))
            b.set_child(v)
            b.connect("clicked", lambda _b, m=m: tema.muda(modo=m))
            modos.append(b)
            self.bt_modos[m] = b
        dir_.append(modos)
        modos.set_visible(False)  # o modo noturno mudou para Ajustes > Tela > Modo noturno
        # Auto: horario do noturno (horas cheias)
        self.dica_auto = Gtk.Box(spacing=6, margin_top=2)
        self.dica_auto.append(rotulo("Noturno das", "pp-sub", xalign=0, hexpand=True))
        self.lb_noite = {}
        for chave, sep in (("noite_ini", "às"), ("noite_fim", None)):
            for d, ic in ((-1, "chevron_left"), (0, None), (1, "chevron_right")):
                if d == 0:
                    lb = rotulo("", "pp-hora")
                    self.dica_auto.append(lb)
                    self.lb_noite[chave] = lb
                    continue
                b = Gtk.Button(valign=Gtk.Align.CENTER)
                b.add_css_class("pp-passo")
                b.set_child(icone(ic))
                b.connect("clicked", lambda _b, k=chave, d=d: tema.muda(**{k: (int(tema.conf().get(k, 18)) + d) % 24}))
                self.dica_auto.append(b)
            if sep:
                self.dica_auto.append(rotulo(sep, "pp-sub"))
        dir_.append(self.dica_auto)
        c1.append(dir_)

        # ---- papeis
        c2 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        c2.add_css_class("pp-cartao")
        c2.append(rotulo("PAPÉIS DE PAREDE", "pp-rot", xalign=0))
        self.grade = Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True)
        c2.append(self.grade)
        cx.append(c2)
        self._monta_grade()
        tema.ouvir(self.atualiza)
        self.atualiza()
        self.raiz.connect("map", lambda *_: (self.prev_hora.set_text(time.strftime("%H:%M")), self._monta_grade()))

    # -- dentro dos Ajustes (o cabecalho deles faz o voltar)
    def nav_embutido(self, sim):
        self.topo.set_visible(not sim)

    # ------------------------------------------------ desenho
    def _desenha_previa(self, _a, cr, w, h, *_):
        pid = tema.conf()["papel"]
        if tema.noturno():
            g = __import__("cairo").LinearGradient(0, 0, w * 0.3, h)
            g.add_color_stop_rgb(0, 0.15, 0.16, 0.17)
            g.add_color_stop_rgb(1, 0.09, 0.10, 0.11)
            cr.set_source(g)
            cr.paint()
            return
        arq = tema.corte(pid, 212, 376) if pid != "azul" else None
        if arq:
            try:
                pb = getattr(self, "_prev_pb", None)
                if not pb or self._prev_arq != arq:
                    from gi.repository import GdkPixbuf
                    self._prev_pb, self._prev_arq = GdkPixbuf.Pixbuf.new_from_file(arq), arq
                Gdk.cairo_set_source_pixbuf(cr, self._prev_pb, 0, 0)
                cr.paint()
                return
            except Exception:
                pass
        import cairo
        g = cairo.LinearGradient(0, 0, w * 0.4, h)
        g.add_color_stop_rgb(0, 0.03, 0.10, 0.32)
        g.add_color_stop_rgb(0.5, 0.06, 0.21, 0.59)
        g.add_color_stop_rgb(1, 0.04, 0.14, 0.41)
        cr.set_source(g)
        cr.paint()

    def _desenha_amostra(self, _a, cr, w, h, i):
        v = tema.AMOSTRAS[i]
        if v is None:
            v = tema.matiz_papel()
        cores = _quadrantes(v)
        r = min(w, h) / 2
        cx, cy = w / 2, h / 2
        for k, (a0, cor) in enumerate(zip((math.pi, 1.5 * math.pi, 0.5 * math.pi, 0), cores)):
            cr.move_to(cx, cy)
            cr.arc(cx, cy, r, a0, a0 + math.pi / 2)
            cr.close_path()
            cr.set_source_rgb(*cor)
            cr.fill()

    # ------------------------------------------------ acoes
    def _sw_auto(self, _s, v):
        if getattr(self, "_sinc", False):
            return False
        if v:
            tema.muda(auto=True)
        else:
            tema.muda(auto=False, matiz=tema.matiz_papel())
        return False

    def _amostra(self, i):
        if i == 0:
            tema.muda(auto=True)
        else:
            tema.muda(auto=False, matiz=tema.AMOSTRAS[i])

    def _escolhe(self, pid):
        tema.muda(papel=pid)

    def atualiza(self):
        c = tema.conf()
        self._sinc = True
        self.sw_auto.set_active(c["auto"])
        self.sw_fonte.set_active(c.get("fonte_auto", True))
        self._sinc = False
        if c["auto"]:
            sel = 0
        else:
            sel = next((i for i, h in enumerate(tema.AMOSTRAS) if i and h == c["matiz"]), 0 if
                       c["matiz"] == tema.matiz_papel() else -1)
        for i, (b, da, ck) in enumerate(self.amostras):
            (b.add_css_class if i == sel else b.remove_css_class)("ativo")
            ck.set_visible(i == sel)
            da.queue_draw()
        for m, b in self.bt_modos.items():
            (b.add_css_class if m == c["modo"] else b.remove_css_class)("ativo")
        self.dica_auto.set_visible(False)
        for k, lb in self.lb_noite.items():
            lb.set_text(f"{int(c.get(k, 18 if k == 'noite_ini' else 6))}h")
        self.prev_fundo.queue_draw()
        for pid, (b, ck) in getattr(self, "_bts_papel", {}).items():
            (b.add_css_class if pid == c["papel"] else b.remove_css_class)("ativo")
            ck.set_visible(pid == c["papel"])

    def _monta_grade(self):
        ch = self.grade.get_first_child()
        while ch:
            n = ch.get_next_sibling()
            self.grade.remove(ch)
            ch = n
        self._bts_papel = {}
        itens = tema.papeis()
        for k, (pid, nome, _p) in enumerate(itens):
            b = Gtk.Button(hexpand=True)
            b.add_css_class("pp-papel")
            ov = Gtk.Overlay(height_request=112)
            ov.set_overflow(Gtk.Overflow.HIDDEN)
            ov.add_css_class("pp-mini")
            if pid == "azul":
                fundo = Gtk.DrawingArea(hexpand=True, vexpand=True)
                fundo.set_draw_func(self._desenha_azul)
            else:
                arq = tema.miniatura(pid)
                fundo = Gtk.Picture(hexpand=True, vexpand=True, can_shrink=True)
                fundo.set_content_fit(Gtk.ContentFit.COVER)
                if arq:
                    fundo.set_filename(arq)
            ov.set_child(fundo)
            n = rotulo(nome, "pp-papel-nome", xalign=0, ellipsize=Pango.EllipsizeMode.END)
            n.set_valign(Gtk.Align.END)
            ov.add_overlay(n)
            ck = icone("check", "pp-check")
            ck.set_halign(Gtk.Align.END)
            ck.set_valign(Gtk.Align.START)
            ov.add_overlay(ck)
            b.set_child(ov)
            b.connect("clicked", lambda _b, p=pid: self._escolhe(p))
            if pid.startswith("meu:"):  # segurar: apagar a foto
                lp = Gtk.GestureLongPress()
                lp.connect("pressed", lambda *_a, p=pid, w=b: self._menu_apagar(w, p))
                b.add_controller(lp)
            self.grade.attach(b, k % 4, k // 4, 1, 1)
            self._bts_papel[pid] = (b, ck)
        k = len(itens)
        b = Gtk.Button(hexpand=True, height_request=112)
        b.add_css_class("pp-foto")
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.CENTER)
        v.append(icone("add_photo_alternate"))
        v.append(rotulo("Sua foto", "pp-modo-nome"))
        b.set_child(v)
        b.connect("clicked", lambda *_: self.abre_foto())
        self.grade.attach(b, k % 4, k // 4, 1, 1)
        self.atualiza()

    def _desenha_azul(self, _a, cr, w, h, *_):
        import cairo
        g = cairo.LinearGradient(0, 0, w * 0.4, h)
        g.add_color_stop_rgb(0, 0.04, 0.12, 0.43)
        g.add_color_stop_rgb(0.5, 0.06, 0.17, 0.54)
        g.add_color_stop_rgb(1, 0.04, 0.11, 0.40)
        cr.set_source(g)
        cr.paint()
        rg = cairo.RadialGradient(w * 0.6, h * 0.25, 0, w * 0.6, h * 0.25, w * 0.6)
        rg.add_color_stop_rgba(0, 0.18, 0.34, 0.72, 0.9)
        rg.add_color_stop_rgba(1, 0.18, 0.34, 0.72, 0)
        cr.set_source(rg)
        cr.paint()

    def _menu_apagar(self, w, pid):
        pop = Gtk.Popover()
        pop.add_css_class("menu-div")
        b = Gtk.Button()
        b.add_css_class("item-div")
        b.add_css_class("perigo")
        cx = Gtk.Box(spacing=10)
        bola = Gtk.Box()
        bola.add_css_class("bola")
        i = icone("delete")
        i.set_hexpand(True)
        bola.append(i)
        cx.append(bola)
        cx.append(Gtk.Label(label="Apagar esta foto"))
        b.set_child(cx)

        def apaga(*_):
            pop.popdown()
            tema.apaga_papel(pid)
            self._monta_grade()
        b.connect("clicked", apaga)
        pop.set_child(b)
        pop.set_parent(w)
        pop.connect("closed", lambda *_: GLib.idle_add(lambda: (pop.unparent(), False)[1]))
        pop.popup()

    # ------------------------------------------------ Sua foto
    def url(self):
        ip = "caixinha"
        try:
            import socket
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("192.168.3.1", 9))
            ip = s.getsockname()[0]
            s.close()
        except OSError:
            pass
        return f"http://{ip}:{PORTA}/papel?t={self.token}"

    def token_ok(self, t):
        return bool(self.token) and t == self.token and time.time() < self.token_ate

    def abre_foto(self):
        # codigo curto, so letras a-f e numeros: da para digitar no PC (vale 20 min, so na rede de casa)
        self.token, self.token_ate = secrets.token_hex(3), time.time() + 20 * 60
        if not hasattr(self, "dlg_win"):
            self._monta_dialogo()
        self.qr.queue_draw()
        u = self.url()
        # o endereco COMPLETO (com o codigo): sem o "?t=" o servidor recusa ("Link vencido") - antes a tela
        # mostrava so o comeco e quem digitava no PC nunca conseguia
        self.lbl_url.set_markup(f"ou abra <b>{GLib.markup_escape_text(u.split('//', 1)[-1])}</b> no navegador "
                                "do celular ou do PC")
        self.dlg_pilha.set_visible_child_name("qr")
        self.c._mostra_suave(self.dlg_win)

    def fecha_foto(self):
        self.token = None
        if hasattr(self, "dlg_win"):
            self.c._esconde_suave(self.dlg_win)

    def recebeu(self, dados, tipo):
        """Foto chegou pelo navegador (thread do servidor): guarda, aplica e fecha a janela."""
        ext = {"image/png": "png", "image/webp": "webp"}.get(tipo, "jpg")
        pid = tema.novo_papel(dados, ext)

        def aplica():
            tema.corte(pid, *tema._tela)
            tema.muda(papel=pid)
            self._monta_grade()
            self.fecha_foto()
            self.c._aviso("Papel de parede trocado", 2.5, "wallpaper")
            return False
        GLib.idle_add(aplica)
        return pid

    def _monta_dialogo(self):
        w = self.c._janela_overlay("papel-foto", "casa-janela")
        self.dlg_win = w
        sobre = Gtk.Overlay()
        fundo = Gtk.Box(hexpand=True, vexpand=True)
        fundo.add_css_class("fundo-pin")
        fc = Gtk.GestureClick()
        fc.connect("released", lambda *_: self.fecha_foto())
        fundo.add_controller(fc)
        sobre.set_child(fundo)
        d = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, halign=Gtk.Align.CENTER,
                    valign=Gtk.Align.CENTER, width_request=600)
        d.add_css_class("pp-dialogo")
        d.add_controller(Gtk.GestureClick())  # toque dentro nao fecha
        sobre.add_overlay(d)
        w.set_child(sobre)
        d.append(rotulo("Usar sua foto", "pp-dlg-titulo"))
        self.dlg_pilha = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, vhomogeneous=False)
        d.append(self.dlg_pilha)
        # QR
        q = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        q.append(rotulo("Aponte a câmera do celular para o código", "pp-sub"))
        qc = Gtk.Box(halign=Gtk.Align.CENTER)
        qc.add_css_class("pp-qr")
        self.qr = Gtk.DrawingArea(width_request=212, height_request=212)
        self.qr.set_draw_func(self._desenha_qr)
        qc.append(self.qr)
        q.append(qc)
        self.lbl_url = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
        self.lbl_url.add_css_class("pp-url")
        q.append(self.lbl_url)

        def opcao(ic, nome, sub, cb):
            b = Gtk.Button()
            b.add_css_class("pp-opcao")
            cx = Gtk.Box(spacing=14)
            cx.append(icone(ic))
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            v.append(rotulo(nome, "pp-opcao-nome", xalign=0))
            v.append(rotulo(sub, "pp-opcao-sub", xalign=0))
            cx.append(v)
            b.set_child(cx)
            b.connect("clicked", lambda *_: cb())
            return b
        q.append(opcao("smartphone", "Enviar do celular / PC",
                       "Abra o endereço acima, escolha a foto e ela aparece aqui na hora", lambda: None))
        q.append(opcao("usb", "Pendrive ou pasta Imagens", "Lista as fotos do pendrive conectado à caixinha",
                       self._mostra_pendrive))
        self.dlg_pilha.add_named(q, "qr")
        # pendrive
        p = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.pend_info = rotulo("", "pp-sub", wrap=True)
        p.append(self.pend_info)
        rol = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, height_request=520)
        self.pend_grade = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=3, column_spacing=8,
                                      row_spacing=8, selection_mode=Gtk.SelectionMode.NONE, homogeneous=True)
        rol.set_child(self.pend_grade)
        p.append(rol)
        self.dlg_pilha.add_named(p, "pendrive")
        rod = Gtk.Box(halign=Gtk.Align.END, spacing=10)
        self.bt_voltar_qr = Gtk.Button(label="Voltar")
        self.bt_voltar_qr.add_css_class("botao")
        self.bt_voltar_qr.connect("clicked", lambda *_: self.dlg_pilha.set_visible_child_name("qr"))
        rod.append(self.bt_voltar_qr)
        f = Gtk.Button(label="Fechar")
        f.add_css_class("botao")
        f.connect("clicked", lambda *_: self.fecha_foto())
        rod.append(f)
        d.append(rod)
        self.dlg_pilha.connect("notify::visible-child-name", lambda *_: self.bt_voltar_qr.set_visible(
            self.dlg_pilha.get_visible_child_name() == "pendrive"))
        self.bt_voltar_qr.set_visible(False)

    def _desenha_qr(self, _a, cr, w, h, *_):
        try:
            import qrcode
            q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
            q.add_data(self.url())
            q.make(fit=True)
            m = q.get_matrix()
        except Exception as e:
            print("qr:", e, flush=True)
            return
        n = len(m)
        t = min(w, h) / n
        cr.set_source_rgb(0, 0, 0)
        for y, linha in enumerate(m):
            for x, v in enumerate(linha):
                if v:
                    cr.rectangle(x * t, y * t, t + 0.3, t + 0.3)
        cr.fill()

    def _mostra_pendrive(self):
        ch = self.pend_grade.get_first_child()
        while ch:
            n = ch.get_next_sibling()
            self.pend_grade.remove(ch)
            ch = n
        fotos = lista_imagens()
        self.pend_info.set_text(f"{len(fotos)} foto(s) encontradas no pendrive e nas pastas Imagens / Downloads. "
                                "Toque numa para usar." if fotos else
                                "Nenhuma foto encontrada. Conecte um pendrive com fotos (JPG ou PNG) e toque de novo.")
        for f in fotos:
            b = Gtk.Button()
            b.add_css_class("pp-papel")
            pic = Gtk.Picture(height_request=120, can_shrink=True)
            pic.set_content_fit(Gtk.ContentFit.COVER)
            try:
                from gi.repository import GdkPixbuf
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(f, 240, 240, True)
                pic.set_paintable(Gdk.Texture.new_for_pixbuf(pb))
            except Exception:
                continue
            b.set_child(pic)
            b.set_tooltip_text(os.path.basename(f))
            b.connect("clicked", lambda _b, f=f: self._usa_arquivo(f))
            self.pend_grade.append(b)
        self.dlg_pilha.set_visible_child_name("pendrive")

    def _usa_arquivo(self, f):
        try:
            ext = f.rsplit(".", 1)[-1].lower()
            self.recebeu(open(f, "rb").read(), {"png": "image/png", "webp": "image/webp"}.get(ext, "image/jpeg"))
        except Exception as e:
            self.c._aviso(f"Não deu para usar a foto: {e}", 3, "error")


PAGINA_ENVIO = """<!doctype html><html lang="pt-br"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Papel de parede da Caixinha</title>
<style>
body{margin:0;font-family:system-ui,sans-serif;background:#0b1d5c;color:#fff;display:flex;justify-content:center}
main{max-width:520px;width:100%;padding:28px 20px}
h1{font-weight:500;font-size:24px;margin:0 0 6px}
p{opacity:.75;margin:0 0 20px}
label.btn,button{display:block;width:100%;box-sizing:border-box;text-align:center;border:0;border-radius:999px;
padding:15px;font-size:17px;font-weight:600;margin:12px 0;cursor:pointer}
label.btn{background:rgba(255,255,255,.14);color:#fff}
button{background:#6ccbff;color:#0a2a4d}
button:disabled{opacity:.4}
#prev{width:100%;aspect-ratio:9/16;max-height:60vh;object-fit:cover;border-radius:18px;background:rgba(255,255,255,.06);
display:block;margin-top:10px}
#msg{text-align:center;min-height:24px;margin-top:8px}
input{display:none}
</style></head><body><main>
<h1>Papel de parede da Caixinha</h1>
<p>Escolha uma foto: ela é ajustada para a tela e aparece na caixinha na hora.</p>
<label class="btn" for="f">Escolher foto</label>
<input id="f" type="file" accept="image/*">
<img id="prev" alt="">
<button id="env" disabled>Usar na caixinha</button>
<div id="msg"></div>
</main><script>
const f=document.getElementById('f'),prev=document.getElementById('prev'),env=document.getElementById('env'),
msg=document.getElementById('msg');let blob=null;
f.onchange=()=>{const a=f.files[0];if(!a)return;const img=new Image();img.onload=()=>{
const m=2560,k=Math.min(1,m/Math.max(img.width,img.height));const c=document.createElement('canvas');
c.width=Math.round(img.width*k);c.height=Math.round(img.height*k);c.getContext('2d').drawImage(img,0,0,c.width,c.height);
c.toBlob(b=>{blob=b;prev.src=URL.createObjectURL(b);env.disabled=false;msg.textContent='';},'image/jpeg',0.9);};
img.onerror=()=>{msg.textContent='Não consegui abrir essa imagem.';};img.src=URL.createObjectURL(a);};
env.onclick=async()=>{if(!blob)return;env.disabled=true;msg.textContent='Enviando…';
try{const r=await fetch(location.href,{method:'POST',headers:{'Content-Type':'image/jpeg'},body:blob});
const j=await r.json();msg.textContent=j.ok?'Pronto! Já está na caixinha.':(j.erro||'Não deu certo');}
catch(e){msg.textContent='Erro ao enviar: '+e;}env.disabled=false;};
</script></body></html>"""
