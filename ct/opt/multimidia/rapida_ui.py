"""
Barra nova (como a "shelf" do ChromeOS) + Central rapida + Calendario + Ajustes flutuante.

 - Barra (uma linha): ○ inicio | apps fixados e abertos (bolinha embaixo = aberto) | pilula da data | pilula de
   status (Bluetooth, volume, hora). Segurar / botao direito num app: menu do app (menu_app).
 - Central rapida (pilula de status): Bluetooth, Casa, Saida, Modo noturno, Tela dividida, Papel de parede,
   volume, brilho, data e resumo do servidor.
 - Calendario (pilula da data): mes com os dias que tem evento (agendas do Home Assistant + feriados) e a lista.
 - Ajustes: painel flutuante (como Bluetooth e Casa), com o brilho no topo; o botao ⤢ abre em tela cheia.
"""
import datetime
import json
import os
import signal
import subprocess
import threading
import time
import urllib.parse
import urllib.request

from gi.repository import Gdk, GLib, Gtk, Pango

import tema

M = None  # o modulo da central (multimidia, rodando como __main__): definido por ela
BARRA_CONF = "/var/lib/multimidia/barra.json"
FIXADOS_PADRAO = ["ytmusic", "cameras"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]
MESES_C = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
DIAS_C = ["seg.", "ter.", "qua.", "qui.", "sex.", "sáb.", "dom."]

CSS = """
/* barra nova */
.nb { min-height: 58px; }
button.nb-lanc { min-width: 50px; min-height: 50px; border-radius: 999px; padding: 0; border: none; box-shadow: none;
                 background: alpha(white, 0.10); color: white; }
button.nb-lanc:hover { background: alpha(white, 0.18); }
.nb-lanc .icone { font-size: 30px; }
button.nb-app { padding: 0; border: none; box-shadow: none; background: none; border-radius: 999px; min-width: 58px; }
button.nb-app:hover, button.nb-app.ativo { background: none; }
/* app na tela: anel em volta do proprio icone (o botao inclui o pontinho embaixo e ficava torto) */
.nb-circ { border-radius: 999px; min-width: 46px; min-height: 46px; }
.nb-circ .icone { font-size: 26px; color: white; }
.nb-circ.claro { background: alpha(white, 0.92); }
.nb-ponto { min-width: 6px; min-height: 4px; border-radius: 999px; background: alpha(white, 0.65); margin-top: 3px; }
.nb-ponto.ativo { min-width: 16px; background: white; }
.nb-ponto.oculto { background: transparent; }
button.nb-pilula { border-radius: 999px; padding: 0 18px; min-height: 50px; border: none; box-shadow: none;
                   background: alpha(white, 0.10); color: white; font-size: 16px; font-weight: 500; }
button.nb-pilula:hover { background: alpha(white, 0.18); }
button.nb-pilula.aberta { background: #6CCBFF; color: #0A2A4D; }
.nb-pilula .icone { font-size: 20px; }
.nb-pilula .barra-relogio { font-size: 17px; font-weight: 500; }

/* grupo da tela dividida na barra: quadrado arredondado com as duas metades */
.nb-grupo { border-radius: 999px; min-width: 46px; min-height: 46px; background: alpha(white, 0.16); }
.nb-grupo .nb-circ { min-width: 18px; min-height: 18px; }

/* botao "+N" (7+ apps na barra) e o painel dele */
button.nb-app { transition: opacity 200ms ease; }
button.nb-app.nb-indo { opacity: 0; }
.nb-mais { border-radius: 999px; background: alpha(white, 0.10); border: 2px dashed alpha(white, 0.45); color: white;
           font-size: 17px; font-weight: 600; }
.nb-mais.aberto { background: #6CCBFF; color: #0A2A4D; border-style: solid; border-color: #6CCBFF; }
button.nb-app:hover .nb-mais { background: alpha(white, 0.18); }
button.nb-app:hover .nb-mais.aberto { background: #8fd8ff; }
.nb-mais-painel { padding: 16px 18px; }
button.nb-mais-item { min-width: 64px; padding: 2px 0; }
button.nb-mais-item, button.nb-mais-item:hover, button.nb-mais-item:focus, button.nb-mais-item:active {
    background: none; border: none; box-shadow: none; outline: none; }
.pv-nome { background: alpha(#050e30, 0.96); color: white; border-radius: 999px; padding: 6px 14px;
           border: 1px solid alpha(white, 0.10); font-size: 14px; font-weight: 500; }
/* paineis (central rapida / calendario / ajustes) */
.rp-painel { background: alpha(#0a1d58, 0.97); border-radius: 26px; padding: 18px; color: white;
             border: 1px solid alpha(white, 0.10); }
/* Ajustes abertos da central: o painel da central fica por baixo como fundo (so o conteudo some) e o dos Ajustes
   vem sem fundo por cima - uma transparencia so, nada pisca */
.rp-painel.so-fundo > * { opacity: 0; }
.rp-painel.sem-fundo { background: none; border-color: transparent; }
.lm-dlg { background: alpha(#0a1d58, 0.98); border-radius: 26px; padding: 24px; border: 1px solid alpha(white, 0.12);
          box-shadow: 0 14px 44px alpha(black, 0.6); color: white; }
.lm-tit { font-size: 20px; font-weight: 600; }
.lm-sub { color: alpha(white, 0.72); }
button.lm-bt { background: alpha(white, 0.10); border-radius: 999px; border: none; box-shadow: none; color: white;
               padding: 10px 20px; }
button.lm-bt.ok { background: #e5484d; }
.rp-avatar { background: #2f6fe4; border-radius: 999px; min-width: 42px; min-height: 42px; }
.rp-avatar .icone { font-size: 24px; color: white; }
.rp-nome { font-size: 17px; font-weight: 600; }
.rp-sub { font-size: 13px; color: alpha(white, 0.72); }
button.rp-tile { border-radius: 999px; padding: 8px 8px 8px 8px; min-height: 56px; border: none; box-shadow: none;
                 background: alpha(white, 0.10); color: white; }
button.rp-tile:hover { background: alpha(white, 0.16); }
button.rp-tile.ligado { background: #6CCBFF; color: #0A2A4D; }
button.rp-tile.ligado:hover { background: #8fd8ff; }
.rp-tile-ic { min-width: 40px; min-height: 40px; border-radius: 999px; background: alpha(white, 0.10); }
.rp-tile.ligado .rp-tile-ic { background: alpha(#0A2A4D, 0.12); }
.rp-tile-ic .icone { font-size: 22px; }
.rp-tile-nome { font-size: 15px; font-weight: 600; }
.rp-tile-sub { font-size: 12px; opacity: 0.78; }
.rp-seta { padding: 0 0 0 8px; border-left: 1px solid alpha(white, 0.10); }
.rp-chev { font-size: 22px; opacity: 0.8; }
.rp-slider .icone { font-size: 24px; color: white; }
.rp-pct { font-size: 14px; color: alpha(white, 0.8); min-width: 44px; }
scale.rp-escala trough { min-height: 10px; border-radius: 999px; background: alpha(white, 0.18); }
scale.rp-escala highlight { min-height: 10px; border-radius: 999px; background: #6CCBFF; }
scale.rp-escala slider { min-width: 24px; min-height: 24px; border-radius: 999px; background: #6CCBFF; border: none;
                         box-shadow: 0 1px 4px alpha(black, 0.4); margin: -8px; }
button.rp-data { border-radius: 999px; padding: 4px 14px; border: none; box-shadow: none; background: alpha(white, 0.10);
                 color: white; font-size: 14px; font-weight: 600; }
button.rp-data:hover { background: alpha(white, 0.18); }
button.rp-serv { background: none; border: none; box-shadow: none; color: alpha(white, 0.72); font-size: 13px; padding: 4px 6px; }
button.rp-serv:hover { color: white; }

/* calendario */
.cal-titulo { font-size: 19px; font-weight: 600; }
.cal-mes { font-size: 22px; font-weight: 400; }
.cal-ano { font-size: 22px; font-weight: 300; color: alpha(white, 0.65); }
.cal-sem { font-size: 13px; font-weight: 600; color: alpha(white, 0.6); }
button.cal-dia { min-width: 50px; min-height: 50px; padding: 0; border-radius: 999px; border: none; box-shadow: none;
                 background: none; color: white; font-size: 17px; }
button.cal-dia:hover { background: alpha(white, 0.10); }
button.cal-dia.fora { color: alpha(white, 0.35); }
button.cal-dia.hoje { background: #6CCBFF; color: #0A2A4D; font-weight: 700; }
button.cal-dia.escolhido { box-shadow: inset 0 0 0 2px #6CCBFF; }
.cal-ponto { min-width: 5px; min-height: 5px; border-radius: 999px; background: #6CCBFF; }
.cal-dia.hoje .cal-ponto { background: #0A2A4D; }
.cal-sep { min-height: 1px; background: alpha(white, 0.12); margin: 6px 0; }
.cal-ev { border-left: 3px solid #6CCBFF; padding: 2px 0 2px 12px; }
.cal-ev-t { font-size: 15px; font-weight: 500; }
.cal-ev-s { font-size: 13px; color: alpha(white, 0.65); }
button.cal-hoje { border-radius: 999px; padding: 4px 16px; border: none; box-shadow: none; background: alpha(white, 0.10);
                  color: white; font-size: 14px; font-weight: 600; }

/* ajustes flutuante */
.aj-brilho { border: 2px solid #6CCBFF; border-radius: 18px; padding: 10px 16px; background: alpha(#6CCBFF, 0.06); }
.aj-brilho .icone { font-size: 26px; }
.rp-painel .cartao { background: none; padding: 0; }
button.aj-linha { background: alpha(white, 0.08); border-radius: 16px; border: none; box-shadow: none; color: white;
                  padding: 10px 14px; }
button.aj-linha:hover { background: alpha(white, 0.14); }
.rp-painel.abrindo button:hover, .rp-painel.abrindo button:focus, .rp-painel.abrindo button:focus-visible,
.rp-painel.abrindo row:hover, .rp-painel.abrindo row:focus { background-color: alpha(white, 0.08); outline: none; }
.aj-linha .icone { font-size: 24px; color: #6CCBFF; }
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


def bt_redondo(nome, cb, *classes):
    b = Gtk.Button()
    b.set_child(icone(nome))
    b.add_css_class("redondo")
    for c in classes:
        b.add_css_class(c)
    b.connect("clicked", lambda *_: cb())
    b.set_valign(Gtk.Align.CENTER)
    return b


def cor_box(w, cor):
    p = Gtk.CssProvider()
    p.load_from_data(f"box {{ background: {cor}; }}".encode())
    w.get_style_context().add_provider(p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)


def circulo_app(app, tam=46, glifo_px=26):
    """Circulo do app (como na grade do inicio), pequeno."""
    c = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
    c.add_css_class("nb-circ")
    c.set_size_request(tam, tam)
    if app is not None and app.glifo:
        cor_box(c, app.cor or "#5b6b8c")
        l = icone(app.glifo)
        at = Pango.AttrList()
        at.insert(Pango.attr_size_new_absolute(glifo_px * Pango.SCALE))
        l.set_attributes(at)
        l.set_hexpand(True)
        c.append(l)
    else:
        c.add_css_class("claro")
        img = (Gtk.Image.new_from_gicon(app.gicon) if app is not None and app.gicon
               else Gtk.Image.new_from_icon_name("application-x-executable"))
        img.set_pixel_size(int(tam * 0.62))
        img.set_hexpand(True)
        c.append(img)
    return c


def janela_painel(c, nome, largura=520, fechar=None, altura=-1, margem=(12, 12)):
    """Janela layer-shell por cima de tudo (menos da barra) com um painel no canto de baixo, a direita.
    Tocar fora fecha. Devolve (janela, painel)."""
    w = c._janela_overlay(nome, "casa-janela")
    w._acima_da_barra = True  # com a doca, abre logo acima dela (ver Central._mostra_suave)
    sobre = Gtk.Overlay()
    fundo = Gtk.Box(hexpand=True, vexpand=True)
    c.liga_fora(fundo, lambda: (fechar or (lambda: c._esconde_suave(w)))())  # tocar / rolar fora fecha
    sobre.set_child(fundo)
    p = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, halign=Gtk.Align.END, valign=Gtk.Align.END,
                margin_end=margem[0], margin_bottom=margem[1], width_request=largura, height_request=altura)
    p.add_css_class("rp-painel")
    p.add_controller(Gtk.GestureClick())  # toque dentro do painel nao fecha
    sobre.add_overlay(p)
    w.set_child(sobre)
    return w, p


# ===================================================================== nome do app (mouse em cima, na barra)
class PreviaApp:
    """Mouse parado em cima de um app da barra: o nome dele numa pilula, centrada logo acima do icone."""
    LARG = 260  # janela (transparente); a pilula fica no meio dela

    def __init__(self, c, barra):
        self.c, self.barra = c, barra
        self.win = None
        self._job = self._some = None
        self._ident = None

    def _janela(self):
        if self.win is not None:
            return self.win
        LS = M.LS
        w = Gtk.Window(application=self.c, title="nome-app")
        w.add_css_class("casa-janela")
        if LS:
            LS.init_for_window(w)
            LS.set_layer(w, LS.Layer.OVERLAY)
            LS.set_anchor(w, LS.Edge.BOTTOM, True)
            LS.set_anchor(w, LS.Edge.LEFT, True)
            LS.set_exclusive_zone(w, 0)
            LS.set_namespace(w, "nome-app")
        caixa = Gtk.Box(width_request=self.LARG)
        self.nome = Gtk.Label(halign=Gtk.Align.CENTER, hexpand=True, can_target=False,
                              ellipsize=Pango.EllipsizeMode.END, max_width_chars=24)
        self.nome.add_css_class("pv-nome")
        caixa.append(self.nome)
        w.set_child(caixa)
        w.connect("realize", lambda *_: self._sem_toque())
        self.win = w
        return w

    def _sem_toque(self):
        import cairo
        s = self.win.get_surface()
        if s is not None:
            s.set_input_region(cairo.Region())  # so mostra o nome: o mouse passa direto

    def entra(self, m, w, ident):
        d = m.get_current_event_device()
        if d is not None and d.get_source() == Gdk.InputSource.TOUCHSCREEN:
            return  # so com mouse (no toque nao existe "passar por cima")
        if self.barra._arr is not None:
            return
        self._cancela_some()
        if self._job:
            GLib.source_remove(self._job)
        self._job = GLib.timeout_add(350 if not self._visivel() else 40, lambda: self._mostra(w, ident))

    def _visivel(self):
        return self.win is not None and self.win.get_visible() and not getattr(self.win, "_saindo", False)

    def sai(self):
        if self._job:
            GLib.source_remove(self._job)
            self._job = None
        self._cancela_some()
        self._some = GLib.timeout_add(150, self.esconde)

    def _cancela_some(self):
        if self._some:
            GLib.source_remove(self._some)
            self._some = None

    def esconde(self):
        self._some = None
        if self._job:
            GLib.source_remove(self._job)
            self._job = None
        if self._visivel():
            self.c._esconde_suave(self.win)
        return False

    def esconde_ja(self):
        """Menu do app abrindo: o nome some na hora (o fade deixava ele por cima do menu)."""
        self._cancela_some()
        if self._job:
            GLib.source_remove(self._job)
            self._job = None
        if self.win is not None and self.win.get_visible():
            self.c._esconde_ja(self.win)

    def _mostra(self, w, ident):
        self._job = None
        m = getattr(self.c, "_menu_app_win", None)
        if m is not None and m.get_visible():  # com o menu do app aberto o nome nao aparece
            return False
        win = self._janela()
        if win.get_visible():
            # trocando de app: some na hora e volta ja no lugar novo (mover a janela visivel mostrava por um
            # instante o quadro velho, com o nome anterior, no lugar novo)
            win._fade = getattr(win, "_fade", 0) + 1
            win.set_visible(False)
        app = self.c.cat.apps.get(ident)
        self.nome.set_text(app.nome if app else ident)
        raiz = w.get_root()
        r = w.translate_coordinates(raiz, w.get_width() / 2, 0) if raiz is not None else None
        xc = r[-2] if r else 360
        if raiz is None or raiz is self.c.barra:
            baixo = (self.c.barra.get_height() or 80) + 4
        else:  # painel do "+N" (janela que comeca no topo da tela): logo acima do app
            mon = Gdk.Display.get_default().get_monitors().get_item(0)
            H = mon.get_geometry().height if mon is not None else tema._tela[1]
            baixo = int(H - (r[-1] if r else 0) + 2)
        LS = M.LS
        if LS:
            LS.set_margin(win, LS.Edge.LEFT, int(xc - self.LARG / 2))
            LS.set_margin(win, LS.Edge.BOTTOM, baixo)
        self.c._mostra_suave(win)
        return False


# ===================================================================== barra
MAX_BARRA = 6
MAX_FIXOS = MAX_BARRA - 1  # fixados ficam sempre na barra: o 6o lugar e de um app aberto ou do "+N"
SLOT = 64  # largura de cada app na barra (58 + 6 de espaco)


class PainelMais:
    """Botao "+N" da barra (7+ apps: 5 na barra, o 6o lugar vira o botao): os que nao couberam, numa grade
    logo acima do botao. Tocar num app abre; segurar / botao direito: menu do app. Tocar fora fecha."""
    COLS = 5

    def __init__(self, c, barra):
        self.c, self.barra = c, barra
        w = c._janela_overlay("barra-mais", "casa-janela")
        w._acima_da_barra = True
        _clique_fecha_menu(c, w)  # tocar no quadro dos apps (ou num app) com o menu de acoes aberto: fecha o menu
        sobre = Gtk.Overlay()
        fundo = Gtk.Box(hexpand=True, vexpand=True)
        c.liga_fora(fundo, self.fecha)
        sobre.set_child(fundo)
        self.p = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.START, valign=Gtk.Align.END,
                         margin_bottom=12)
        self.p.add_css_class("rp-painel")
        self.p.add_css_class("nb-mais-painel")
        self.p.add_controller(Gtk.GestureClick())  # toque dentro do painel nao fecha
        self.grade = Gtk.Grid(column_spacing=8, row_spacing=10, column_homogeneous=True)
        self.p.append(self.grade)
        sobre.add_overlay(self.p)
        w.set_child(sobre)
        w.connect("notify::visible", lambda *_: GLib.idle_add(lambda: (barra._mais_aceso(), False)[1]))
        self.win = w
        self.itens = []
        self.menu_vivo = False  # menu de um app daqui aberto: tocar fora fecha so o menu (ver fecha_tudo)

    def aberto(self):
        return self.win.get_visible() and not getattr(self.win, "_saindo", False)

    def monta(self, itens):
        self.itens = list(itens)
        M.limpa(self.grade)
        abertos, ativos = self.barra._abertos_ult, self.barra._ativos_ult
        for k, ident in enumerate(self.itens):
            app = self.c.cat.apps.get(ident)
            b = Gtk.Button()
            b.add_css_class("nb-app")
            b.add_css_class("nb-mais-item")
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, halign=Gtk.Align.CENTER)
            v.append(circulo_app(app))
            p = Gtk.Box(halign=Gtk.Align.CENTER)
            p.add_css_class("nb-ponto")
            if ident not in abertos:
                p.add_css_class("oculto")
            elif ident in ativos:
                p.add_css_class("ativo")
            v.append(p)
            b.set_child(v)
            b.connect("clicked", lambda _b, i=ident: self._toca(i))
            # mouse em cima: o nome numa pilula logo acima do app (como na barra)
            mv = Gtk.EventControllerMotion()
            mv.connect("enter", lambda m, *_a, w=b, i=ident: self.barra.previa.entra(m, w, i))
            mv.connect("leave", lambda m, *_a: self.barra.previa.sai())
            b.add_controller(mv)
            dr = Gtk.GestureClick(button=3)
            dr.connect("pressed", lambda *_a, i=ident, w=b: self._menu(w, i))
            b.add_controller(dr)
            # segurar: levanta (soltar parado = menu). Arrastar: para a barra (fixa ali) ou para a tela (abre
            # cheia / em cima / embaixo); cancelou, o app volta para este painel - como na gaveta
            arr = Gtk.GestureDrag()
            arr.connect("drag-begin", lambda g, x, y, w=b, i=ident: self._arr_comeca(g, w, i, x, y))
            arr.connect("drag-update", lambda g, dx, dy, w=b: self._arr_mexe(g, w, dx, dy))
            arr.connect("drag-end", lambda g, dx, dy, w=b: self._arr_solta(w))
            b.add_controller(arr)
            b._ident = ident
            self.grade.attach(b, k % self.COLS, k // self.COLS, 1, 1)

    def _toca(self, ident):
        self.barra.previa.esconde()
        if getattr(self.barra, "_menu_aberto_em", 0) > time.time() - 0.6:
            return
        if getattr(self, "_arrastou_em", 0) > time.time() - 0.4:
            return
        self.fecha()
        self.barra._toca(ident)

    # -- arrastar um app do painel
    def _na_tela(self, w, x, y):
        r = w.translate_coordinates(self.win, x, y)  # a janela comeca no topo da tela
        return (r[-2], r[-1]) if r else (x, y)

    def _arr_comeca(self, g, w, ident, x, y):
        self.barra.previa.esconde()
        a = {"w": w, "ident": ident, "g": g, "x0": x, "y0": y, "ativo": False, "segurou": False}

        def segurou():
            a["job"] = None
            if getattr(self, "_arr", None) is a and not a["ativo"]:
                a["segurou"] = True
                g.set_state(Gtk.EventSequenceState.CLAIMED)  # nao vira toque (nao abre o app)
                w.add_css_class("arrastando")
            return False
        a["job"] = GLib.timeout_add(450, segurou)
        self._arr = a

    def _arr_mexe(self, g, w, dx, dy):
        a = getattr(self, "_arr", None)
        if not a or a["w"] is not w:
            return
        if not a["ativo"]:
            if abs(dx) < (8 if a["segurou"] else 16) and abs(dy) < (8 if a["segurou"] else 16):
                return
            a["ativo"] = True
            if a.get("job"):
                GLib.source_remove(a["job"])
                a["job"] = None
            g.set_state(Gtk.EventSequenceState.CLAIMED)
            w.remove_css_class("arrastando")
            self.p.set_opacity(0)  # o painel some (a janela fica: o arrasto e dela) e o app segue o dedo
            self.c.zonas.comeca(a["ident"], aceita_barra=True)
        x, y = self._na_tela(w, a["x0"] + dx, a["y0"] + dy)
        a["xy"] = (x, y)
        if self.c.zonas.mexe(x, y) == "barra":
            self.barra.abre_espaco(x)  # os apps da barra deslizam e o ultimo vai para o "+N"
        else:
            self.barra.fecha_espaco()

    def _arr_solta(self, w):
        a, self._arr = getattr(self, "_arr", None), None
        if a and a.get("job"):
            GLib.source_remove(a["job"])
        if not a:
            return
        w.remove_css_class("arrastando")
        if a["segurou"] and not a["ativo"]:  # segurou e soltou parado: menu do app
            self._menu(w, a["ident"])
            return
        if not a["ativo"]:
            return
        self._arrastou_em = time.time()
        z = self.c.zonas
        ident, zona = z.termina()
        if zona != "barra":
            self.barra.fecha_espaco()
        if zona == "barra" and self.barra.pode_fixar():  # fixa onde soltou (o aberto do fim vai para o "+N")
            self._fecha_ja()
            self.barra.fixa_em(a["ident"], a.get("xy", (0, 0))[0])
            return
        if zona == "barra":  # 5 fixados: nao cabe - volta para o painel
            self.barra._aviso_cheia()
            ident = zona = None
        if ident and zona:
            self._fecha_ja()
            GLib.timeout_add(60, lambda: (self.c.abrir_na_metade(ident, zona) if zona in ("cima", "baixo")
                                          else self.c.abrir(ident), False)[1])
            return
        # cancelou: o app desliza de volta para o lugar dele e o painel reaparece
        def fim():
            self.p.set_opacity(1)
        r = w.translate_coordinates(self.win, 0, 0)
        circ = w.get_child().get_first_child() if w.get_child() is not None else None
        rc = circ.translate_coordinates(self.win, 0, 0) if circ is not None else None
        alvo = (rc[-2] - 9, rc[-1] - 9) if rc else ((r[-2], r[-1]) if r else None)  # circulo de 64 sobre o de 46
        z.volta(alvo, fim)

    def _fecha_ja(self):
        """Fecha sem fade (o painel ja estava invisivel durante o arrasto)."""
        self.win.set_visible(False)
        self.p.set_opacity(1)
        self.barra._mais_aceso()

    def _menu(self, w, ident):
        self.menu_vivo = True
        self.barra.menu(w, ident, no_painel=True)
        self.barra._menu_aberto_em = time.time()
        m = getattr(self.c, "_menu_app_win", None)
        if m is not None and not getattr(m, "_vigia_mais", False):
            m._vigia_mais = True

            def mudou(*_):
                if not m.get_visible():
                    GLib.timeout_add(400, lambda: (setattr(self, "menu_vivo", False), False)[1])
            m.connect("notify::visible", mudou)

    def abre(self, botao):
        _fecha_drawer(self.c)
        self.c.rapida.fecha()
        self.c.calendario.fecha()
        self.monta(self.barra._sobra)
        # a 1a coluna comeca em cima do botao e o painel cresce para a direita (sem passar da borda da tela)
        r = botao.translate_coordinates(self.c.barra, botao.get_width() / 2, 0)
        xc = r[-2] if r else 600
        larg = self.COLS * 64 + (self.COLS - 1) * 8 + 2 * 18
        W = self.c.barra.get_width() or tema._tela[0]
        self.p.set_margin_start(int(max(12, min(W - larg - 12, xc - 32 - 18))))
        self.c._mostra_suave(self.win)
        self.barra._mais_aceso()

    def fecha(self):
        self.barra.previa.esconde()
        if self.win.get_visible():
            self.c._esconde_suave(self.win, self.barra._mais_aceso)
        self.barra._mais_aceso()

    def alterna(self, botao):
        self.fecha() if self.aberto() else self.abre(botao)


class Barra:
    def __init__(self, c, linha):
        self.c = c
        self._chave = None
        self._sobra = []  # apps que nao couberam (ficam no "+N")
        self._espaco = None  # app do "+N" em cima da barra: lugar aberto para ele
        self._abertos_ult, self._ativos_ult = set(), set()
        self.bt_mais = None
        self.mais = None
        self.fixados = self._le()
        lanc = Gtk.Button(valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)  # nao estica: fica redondo
        lanc.add_css_class("nb-lanc")
        lanc.set_child(icone("radio_button_unchecked"))
        lanc.connect("clicked", lambda *_: self._lanc_toque())
        lp = Gtk.GestureLongPress()
        lp.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)  # antes do clique do botao (senao nunca dispara)
        lp.connect("pressed", lambda g, *_: (g.set_state(Gtk.EventSequenceState.CLAIMED), self._lanc_segura()))
        lanc.add_controller(lp)
        linha.append(lanc)
        # apps da barra num Gtk.Fixed: arrastando, o app se solta e os outros deslizam para o lado (animado)
        caixa = Gtk.Box(hexpand=True, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.prateleira = Gtk.Fixed(valign=Gtk.Align.CENTER)
        caixa.append(self.prateleira)
        linha.append(caixa)
        self._arr = None
        self._tick = None
        self.previa = PreviaApp(c, self)
        _clique_fecha_menu(c, c.barra)  # tocar na barra (espaco vazio ou outro app) fecha o menu de acoes do app
        # teclado para os apps de fora (Chromium...): os campos da caixinha abrem o teclado sozinhos
        self.bt_teclado = Gtk.Button(valign=Gtk.Align.CENTER)
        self.bt_teclado.add_css_class("nb-pilula")
        self.bt_teclado.set_child(icone("keyboard"))
        self.bt_teclado.connect("clicked", lambda *_: c.teclado.alterna_externo())
        self.bt_teclado.set_visible(False)  # fora da barra (cortava a doca): o botao fica na central de acoes
        self.bt_data = Gtk.Button(valign=Gtk.Align.CENTER)
        self.bt_data.add_css_class("nb-pilula")
        self.lbl_data = Gtk.Label()
        self.bt_data.set_child(self.lbl_data)
        self.bt_data.connect("clicked", lambda *_: c.calendario.alterna())
        linha.append(self.bt_data)
        self.bt_status = Gtk.Button(valign=Gtk.Align.CENTER)
        self.bt_status.add_css_class("nb-pilula")
        st = Gtk.Box(spacing=12)
        self.ic_bt = icone("bluetooth")
        self.ic_vol = icone("volume_up")
        st.append(self.ic_bt)
        st.append(self.ic_vol)
        c.barra_relogio = Gtk.Label()
        c.barra_relogio.add_css_class("barra-relogio")
        st.append(c.barra_relogio)
        self.bt_status.set_child(st)
        self.bt_status.connect("clicked", lambda *_: c.rapida.alterna())
        linha.append(self.bt_status)
        self.tique()

    # -- fixados
    def _le(self):
        try:
            f = json.load(open(BARRA_CONF)).get("fixados")
            return [i for i in f if isinstance(i, str)] if isinstance(f, list) else list(FIXADOS_PADRAO)
        except (OSError, ValueError, AttributeError):
            return list(FIXADOS_PADRAO)

    def _grava(self):
        try:
            with open(BARRA_CONF + ".tmp", "w") as f:
                json.dump({"fixados": self.fixados}, f)
            os.replace(BARRA_CONF + ".tmp", BARRA_CONF)
        except OSError as e:
            print("barra:", e, flush=True)

    def fixado(self, ident):
        return ident in self.fixados

    def _fixos_validos(self):
        return [i for i in self.fixados if i in self.c.cat.apps]

    def pode_fixar(self):
        return len(self._fixos_validos()) < MAX_FIXOS

    def _aviso_cheia(self):
        self.c._aviso("A barra fixa até %d apps. Desafixe um antes." % MAX_FIXOS, 3, "push_pin")

    def fixa(self, ident, sim=True):
        if sim and ident not in self.fixados and not self.pode_fixar():
            self._aviso_cheia()
            self.atualiza(forca=True)
            return False
        if sim and ident not in self.fixados:
            self.fixados.append(ident)
        elif not sim and ident in self.fixados:
            self.fixados.remove(ident)
        self._grava()
        self.atualiza(forca=True)

    # -- estado
    def abertos(self):
        """Apps abertos agora: janelas no sway (apps de fora) + pagina da central na tela."""
        ids = M.app_ids_abertos()
        out = set()
        for ident, app in self.c.cat.apps.items():
            rx = M.APP_RX.get(ident) or app.rx
            if rx and any(M.rx_casa(rx, a) for a in ids):
                out.add(ident)
        vis = self.c.pilha.get_visible_child_name()
        if vis in ("cameras", "links", "casa", "bluetooth", "ajustes"):
            out.add(vis)
        if getattr(self.c, "_pag_metade", None):
            out.add(self.c._pag_metade)
        if getattr(self.c, "casa_win", None) is not None and self.c.casa_win.get_visible():
            out.add("casa")
        return out

    def ativo(self):
        c = self.c
        if getattr(c, "dividido", False):
            return {i for i in (c.metades.get("cima"), c.metades.get("baixo"), getattr(c, "_pag_metade", None)) if i}
        if getattr(c, "_app_cheio", None):
            return {c._app_cheio}
        vis = c.pilha.get_visible_child_name()
        return {vis} if vis not in ("inicio", "lancador") else set()

    def atualiza(self, forca=False):
        try:
            abertos = self.abertos()
        except Exception as e:
            print("barra: abertos", e, flush=True)
            return
        # ordem em que os apps foram abertos (para o limite: o mais antigo e o que sai)
        ab = self.__dict__.setdefault("_aberto_em", {})
        agora = time.time()
        for i in abertos:
            ab.setdefault(i, agora)
        for i in list(ab):
            if i not in abertos:
                del ab[i]
        ativos = self.ativo()
        # grupo da tela dividida (dois apps): um lugar so, depois dos apps; os apps dele nao aparecem soltos
        # (os fixados continuam no lugar deles)
        g = self.c.grupo_valido() if hasattr(self.c, "grupo_valido") else None
        do_grupo = {g["cima"], g["baixo"]} if g else set()
        itens = [i for i in self.fixados if i in self.c.cat.apps]
        itens += sorted(i for i in abertos if i not in itens and i in self.c.cat.apps
                        and i not in ("bluetooth", "ajustes") and i not in do_grupo)
        grp = 1 if g else 0
        sobra = []
        if len(itens) + grp > MAX_BARRA:  # cabe 6: com 7+, 5 apps e o 6o lugar vira o botao "+N" com o resto
            # os fixados ficam sempre (sao no maximo 5); so os abertos nao fixados vao para o "+N" - o app na
            # tela entre eles tem a preferencia do lugar que sobrar
            cabe = MAX_BARRA - 1 - grp
            if sum(1 for i in itens if i in self.fixados) > cabe:  # 5 fixados: o grupo nao cabe
                grp, g, cabe = 0, None, MAX_BARRA - 1
            fix = [i for i in itens if i in self.fixados][:cabe]
            soltos = [i for i in itens if i not in fix]
            soltos = [i for i in soltos if i in ativos] + [i for i in soltos if i not in ativos]
            ficam = set(fix) | set(soltos[:cabe - len(fix)])
            sobra = [i for i in itens if i not in ficam]
            itens = [i for i in itens if i in ficam]
        gchave = (g["cima"], g["baixo"]) if g else None
        chave = (tuple(itens), tuple(sobra), tuple(sorted(abertos)), tuple(sorted(ativos)), gchave)
        self._abertos_ult, self._ativos_ult = abertos, ativos
        if chave == self._chave and not forca:
            return
        self._chave = chave
        self._sobra = sobra
        self._espaco = None
        M.limpa(self.prateleira)
        self.bt_mais = None
        self.bt_grupo = None
        n = len(itens) + grp + (1 if sobra else 0)
        self.prateleira.set_size_request(max(0, n * SLOT - (SLOT - 58)), -1)
        for k, ident in enumerate(itens):
            app = self.c.cat.apps.get(ident)
            b = Gtk.Button()
            b.add_css_class("nb-app")
            if ident in ativos:
                b.add_css_class("ativo")
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
            v.append(circulo_app(app))
            p = Gtk.Box(halign=Gtk.Align.CENTER)
            p.add_css_class("nb-ponto")
            if ident not in abertos:
                p.add_css_class("oculto")
            elif ident in ativos:
                p.add_css_class("ativo")
            v.append(p)
            b.set_child(v)
            b.connect("clicked", lambda _b, i=ident: self._toca(i))
            # segurar: o app levanta - soltar parado abre o menu do app, arrastar muda de lugar (_arr_*)
            dr = Gtk.GestureClick(button=3)
            dr.connect("pressed", lambda *_a, i=ident, w=b: self.menu(w, i))
            b.add_controller(dr)
            # arrastar para o lado: muda a ordem. Para cima, para a tela: abre cheia / em cima / embaixo
            arr = Gtk.GestureDrag()
            arr.connect("drag-begin", lambda g, x, y, w=b: self._arr_comeca(g, w, x, y))
            arr.connect("drag-update", lambda g, dx, dy, w=b: self._arr_mexe(g, w, dx, dy))
            arr.connect("drag-end", lambda g, dx, dy, w=b: self._arr_solta(w))
            b.add_controller(arr)
            # mouse em cima de um app aberto: previa da janela dele (como no Windows)
            mv = Gtk.EventControllerMotion()
            mv.connect("enter", lambda m, *_a, w=b, i=ident: self.previa.entra(m, w, i))
            mv.connect("leave", lambda m, *_a: self.previa.sai())
            b.add_controller(mv)
            b._ident = ident
            b._x = b._alvo = k * SLOT
            self.prateleira.put(b, b._x, 0)
        if g:
            self._poe_grupo(g, len(itens) * SLOT)
        if sobra:
            b = Gtk.Button(valign=Gtk.Align.START)
            b.add_css_class("nb-app")
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
            c = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
            c.add_css_class("nb-mais")
            c.set_size_request(46, 46)
            lb = Gtk.Label(label="+%d" % len(sobra), hexpand=True)
            c.append(lb)
            v.append(c)
            p = Gtk.Box(halign=Gtk.Align.CENTER)
            p.add_css_class("nb-ponto")
            # algum app escondido aberto (ou na tela): o pontinho aparece no botao tambem
            if any(i in ativos for i in sobra):
                p.add_css_class("ativo")
            elif not any(i in abertos for i in sobra):
                p.add_css_class("oculto")
            v.append(p)
            b.set_child(v)
            b.connect("clicked", lambda w: self._mais_toque(w))
            b._ident = None
            b._x = b._alvo = (len(itens) + grp) * SLOT
            self.prateleira.put(b, b._x, 0)
            self.bt_mais = b
            self._mais_aceso()
        if self.mais is not None and self.mais.aberto():
            if sobra:
                self.mais.monta(sobra)
            else:
                self.mais.fecha()

    # -- grupo da tela dividida
    def _poe_grupo(self, g, x):
        c = self.c
        nome = lambda i: c.cat.apps[i].nome if i in c.cat.apps else i
        b = Gtk.Button(valign=Gtk.Align.START)
        b.add_css_class("nb-app")
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        # redondo como a pasta da gaveta: as duas metades empilhadas, na ordem da tela
        q = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        q.add_css_class("nb-grupo")
        q.set_size_request(46, 46)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, halign=Gtk.Align.CENTER,
                      valign=Gtk.Align.CENTER, hexpand=True)
        for i in (g["cima"], g["baixo"]):
            col.append(circulo_app(c.cat.apps.get(i), 18, 11))
        q.append(col)
        v.append(q)
        p = Gtk.Box(halign=Gtk.Align.CENTER)
        p.add_css_class("nb-ponto")
        if c.dividido and {c.metades.get("cima"), c.metades.get("baixo")} == {g["cima"], g["baixo"]}:
            p.add_css_class("ativo")
        v.append(p)
        b.set_child(v)
        b.connect("clicked", lambda *_: self._grupo_toque())
        dr = Gtk.GestureClick(button=3)
        dr.connect("pressed", lambda *_a: self._grupo_menu(b))
        b.add_controller(dr)
        lp = Gtk.GestureLongPress()
        lp.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        lp.connect("pressed", lambda gg, *_a: (gg.set_state(Gtk.EventSequenceState.CLAIMED), self._grupo_menu(b)))
        b.add_controller(lp)
        mv = Gtk.EventControllerMotion()
        rot = "%s + %s" % (nome(g["cima"]), nome(g["baixo"]))
        mv.connect("enter", lambda m_, *_a: self.previa.entra(m_, b, rot))
        mv.connect("leave", lambda m_, *_a: self.previa.sai())
        b.add_controller(mv)
        b._ident = None
        b._x = b._alvo = x
        self.prateleira.put(b, x, 0)
        self.bt_grupo = b

    def _grupo_toque(self):
        if getattr(self, "_menu_aberto_em", 0) > time.time() - 0.6:
            return
        self.previa.esconde()
        self.c.abre_grupo()

    def _grupo_menu(self, b):
        self._menu_aberto_em = time.time()
        self.previa.esconde()
        g = self.c.grupo_valido()
        if not g:
            return
        import appinfo_ui
        r = b.translate_coordinates(self.c.barra, b.get_width() / 2, 0)

        def fecha_os_dois():
            self.c._grupo = None
            for i in (g["cima"], g["baixo"]):
                appinfo_ui.fechar(self.c, i)
        appinfo_ui.menu_simples(self.c, [("call_split", "Separar", self.c.separa_grupo, False),
                                         ("close", "Fechar os dois", fecha_os_dois, True)],
                                xc=r[-2] if r else 360)

    # -- botao "+N"
    def _mais_toque(self, w):
        if getattr(self, "_arrastou_em", 0) > time.time() - 0.4:
            return
        self.previa.esconde()
        if self.mais is None:
            self.mais = PainelMais(self.c, self)
        self.mais.alterna(w)

    def _mais_aceso(self):
        b = self.bt_mais
        if b is None:
            return
        f = b.get_child().get_first_child()
        aberto = self.mais is not None and self.mais.aberto()
        (f.add_css_class if aberto else f.remove_css_class)("aberto")

    def fecha_mais(self):
        if self.mais is not None:
            self.mais.fecha()

    # -- app vindo do "+N" passando por cima da barra: os outros abrem espaco (como na gaveta)
    def _slot_de(self, x, n):
        r = self.prateleira.translate_coordinates(self.c.barra, 0, 0)
        px = x - (r[-2] if r else 0)
        return int(max(0, min(n, (px - 29) // SLOT + 1)))  # quantos centros de app ficam a esquerda

    def abre_espaco(self, x):
        if not self.pode_fixar():
            return  # 5 fixados: nao cabe (ao soltar, volta para o "+N" com o aviso)
        vis = sorted(self._botoes(), key=lambda b: b._x if self._espaco is None else b._k0)
        if self._espaco is None:
            for i, b in enumerate(vis):
                b._k0 = i
        nfix = sum(1 for b in vis if b._ident in self.fixados)
        k = min(self._slot_de(x, len(vis) - 1 if self.bt_mais is not None else len(vis)), nfix)
        if k == self._espaco:
            return
        self._espaco = k
        cheia = self.bt_mais is not None
        for i, b in enumerate(vis):
            j = i if i < k else i + 1
            if cheia and i == len(vis) - 1 and j >= len(vis):
                b._alvo = self.bt_mais._x  # o ultimo desliza para o "+N" e some nele
                b.add_css_class("nb-indo")
            else:
                b._alvo = j * SLOT
                b.remove_css_class("nb-indo")
        self._anima()

    def fecha_espaco(self):
        if self._espaco is None:
            return
        self._espaco = None
        for b in self._botoes():
            b._alvo = getattr(b, "_k0", int(round(b._alvo / SLOT))) * SLOT
            b.remove_css_class("nb-indo")
        self._anima()

    def fixa_em(self, ident, x):
        """Solto em cima da barra (vindo do "+N"): fica fixado no lugar mais perto de x (posicao na tela)."""
        bts = sorted(self._botoes(), key=lambda b: getattr(b, "_k0", 0) if self._espaco is not None else b._x)
        vis = [b._ident for b in bts]
        k = self._espaco if self._espaco is not None else self._slot_de(x, len(vis))
        self._espaco = None
        if ident not in self.fixados and not self.pode_fixar():
            self._aviso_cheia()
            return False
        vis = [i for i in vis if i != ident]
        nova = vis[:k] + [ident] + vis[k:]
        fix = [i for i in nova if i in self.fixados or i == ident]
        self.fixados = fix + [i for i in self.fixados if i not in fix]
        self._grava()
        self.atualiza(forca=True)
        return True

    def mais_aberto(self):
        return self.mais is not None and self.mais.aberto()

    def mais_menu_vivo(self):
        return self.mais_aberto() and self.mais.menu_vivo

    # -- arrastar na barra
    def _botoes(self):
        """Botoes dos apps (o "+N" fica de fora: nao arrasta nem entra na ordem)."""
        out, f = [], self.prateleira.get_first_child()
        while f:
            if getattr(f, "_ident", None):
                out.append(f)
            f = f.get_next_sibling()
        return out

    def _arr_comeca(self, g, w, x, y):
        self.previa.esconde()
        a = {"w": w, "x0": w._x, "ativo": False, "segurou": False, "g": g, "tela": False, "y0": y, "px0": x}
        a["ordem"] = sorted(self._botoes(), key=lambda b: b._alvo)

        def segurou():
            a["job"] = None
            if self._arr is a and not a["ativo"]:
                a["segurou"] = True
                g.set_state(Gtk.EventSequenceState.CLAIMED)  # nao vira toque (nao abre o app)
                w.add_css_class("arrastando")
            return False
        a["job"] = GLib.timeout_add(450, segurou)
        self._arr = a

    def _na_tela(self, w, x, y):
        """Posicao (x, y) do botao w -> posicao na tela (a barra fica colada embaixo)."""
        b = self.c.barra
        r = w.translate_coordinates(b, x, y)
        if not r:
            return x, y
        H = self.c.zonas.win.get_height() or tema._tela[1]  # (sem tamanho ainda: o da tela)
        return r[-2], H - b.get_height() + r[-1]

    def _arr_mexe(self, g, w, dx, dy):
        a = self._arr
        if not a or a["w"] is not w:
            return
        if not a["ativo"]:
            if abs(dx) < (8 if a["segurou"] else 16) and dy > (-14 if a["segurou"] else -30):
                return
            a["ativo"] = True
            if a.get("job"):
                GLib.source_remove(a["job"])
                a["job"] = None
            g.set_state(Gtk.EventSequenceState.CLAIMED)  # o toque vira arrasto: nao abre o app nem o menu
            w.add_css_class("arrastando")
            w.insert_before(self.prateleira, None)  # desenhado por cima dos outros
        z = self.c.zonas
        # subiu para a tela: o app sai da barra e vai para as zonas (cheia / cima / baixo)
        if dy < -70 and not a["tela"] and not self._so_pagina(w._ident):
            a["tela"] = True
            w.set_opacity(0.0)
            z.comeca(w._ident)
        elif a["tela"] and dy > -40:
            a["tela"] = False
            z.cancela()
            w.set_opacity(1.0)
        if a["tela"]:
            z.mexe(*self._na_tela(w, a["px0"] + dx, a["y0"] + dy))
            return
        # na barra: so anda de lado, sem sair dela; os outros abrem espaco
        n = len(a["ordem"])
        # dx vem em coordenadas do proprio botao (que anda junto com o dedo): e o quanto o dedo saiu do ponto
        # onde pegou -> soma a posicao atual. (Somar a posicao inicial fazia o botao ir e voltar: piscava.)
        x = max(0.0, min((n - 1) * SLOT, w._x + dx))
        w._x = w._alvo = x
        self.prateleira.move(w, x, 0)
        k = int(round(x / SLOT))
        outros = [b for b in a["ordem"] if b is not w]
        nova = outros[:k] + [w] + outros[k:]
        for i, b in enumerate(nova):
            if b is not w:
                b._alvo = i * SLOT
        a["nova"] = nova
        self._anima()

    def _so_pagina(self, ident):
        app = self.c.cat.apps.get(ident)
        return app is None or app.atalho

    def _anima(self):
        if self._tick is not None:
            return
        t0 = {}

        def passo(_w, clock):
            t = clock.get_frame_time() / 1e6
            dt = min(0.05, t - t0.get("t", t))
            t0["t"] = t
            k = 1 - 0.00002 ** dt  # ~150 ms
            anda = False
            a = self._arr
            for b in self._botoes():
                if a and a["ativo"] and b is a["w"] and not a["tela"]:
                    continue  # o arrastado segue o dedo
                d = b._alvo - b._x
                if abs(d) > 0.5:
                    b._x += d * k
                    anda = True
                else:
                    b._x = b._alvo
                self.prateleira.move(b, b._x, 0)
            if not anda:
                self._tick = None
                return False
            return True
        self._tick = self.prateleira.add_tick_callback(passo)

    def _arr_solta(self, w):
        a, self._arr = self._arr, None
        if a and a.get("job"):
            GLib.source_remove(a["job"])
        if a and a["segurou"] and not a["ativo"]:  # segurou e soltou parado: menu do app
            w.remove_css_class("arrastando")
            self.menu(w, w._ident)
            return
        if not a or not a["ativo"]:
            return
        w.remove_css_class("arrastando")
        self._arrastou_em = time.time()
        if a["tela"]:  # soltou na tela: abre la (a barra volta como estava)
            ident, zona = self.c.zonas.termina()
            w.set_opacity(1.0)
            for i, b in enumerate(a["ordem"]):
                b._alvo = i * SLOT
            w._x = w._alvo
            self._anima()
            if ident and zona:
                GLib.timeout_add(60, lambda: (self.c.abrir_na_metade(ident, zona) if zona in ("cima", "baixo")
                                              else self.c.abrir(ident), False)[1])
            return
        nova = a.get("nova") or a["ordem"]
        w._alvo = nova.index(w) * SLOT
        self._anima()  # o solto encaixa no lugar dele, deslizando
        ordem = [b._ident for b in nova]
        ident = w._ident
        fix = [i for i in ordem if i in self.fixados]
        if ident not in self.fixados:
            if ordem.index(ident) <= len(fix) and not self.pode_fixar():
                self._aviso_cheia()
                GLib.timeout_add(220, lambda: (self.atualiza(forca=True), False)[1])
                return
            if ordem.index(ident) > len(fix):
                GLib.timeout_add(220, lambda: (self.atualiza(forca=True), False)[1])  # entre os so abertos: volta
                return
            fix = [i for i in ordem if i in self.fixados or i == ident]
        # fixados que nao estao na barra agora (app desinstalado etc.) continuam no fim
        self.fixados = fix + [i for i in self.fixados if i not in fix]
        self._grava()
        GLib.timeout_add(220, lambda: (self.atualiza(forca=True), False)[1])

    def _no_inicio(self):
        c = self.c
        return (not getattr(c, "dividido", False) and not self.ativo()
                and c.pilha.get_visible_child_name() in ("inicio", "lancador")
                and not getattr(c, "casa_cheia", False))

    def _lanc_toque(self):
        """Tocar no botao: tela inicial (a gaveta, se aberta, fecha)."""
        if getattr(self, "_lanc_segurou_em", 0) > time.time() - 0.6:
            return
        d = getattr(self.c, "drawer", None)
        if d is not None and d.aberto():
            d.fecha()
        self.c.inicio()

    def _lanc_segura(self):
        """Segurar o botao (ou a tecla Windows): a gaveta de apps, em qualquer tela."""
        self._lanc_segurou_em = time.time()
        d = getattr(self.c, "drawer", None)
        if d is not None:
            d.alterna()

    def _toca(self, ident):
        if getattr(self, "_menu_aberto_em", 0) > time.time() - 0.6:
            return  # o toque que abriu o menu (segurar) nao abre o app
        if getattr(self, "_arrastou_em", 0) > time.time() - 0.4:
            return
        if ident in self.ativo() and not getattr(self.c, "dividido", False):
            self.c.inicio()  # tocar no app que ja esta na tela: minimiza (como no ChromeOS)
            return
        self.c.abrir(ident, flutuante=True)  # pela barra: o Ajustes abre flutuante

    def tique(self):
        a = time.localtime()
        self.lbl_data.set_text(f"{a.tm_mday} {MESES_C[a.tm_mon - 1]}")

    def aplica(self, e):
        con = e.get("conectado")
        self.ic_bt.set_text("bluetooth_connected" if con else "bluetooth")
        v = e.get("volume")
        if v is not None:
            self.ic_vol.set_text("volume_off" if v == 0 else ("volume_down" if v < 40 else "volume_up"))

    def pilulas(self):
        """Pilula acesa enquanto o painel dela esta aberto."""
        for b, w in ((self.bt_status, getattr(self.c.rapida, "win", None)),
                     (self.bt_data, getattr(self.c.calendario, "win", None))):
            # (nao olha a opacidade: ao abrir o painel comeca transparente, no fade, e a pilula nao acendia)
            aberto = w is not None and w.get_visible() and not getattr(w, "_saindo", False)
            (b.add_css_class if aberto else b.remove_css_class)("aberta")

    # -- menu do app (segurar / botao direito), como o do ChromeOS
    def menu_teste(self):
        b = self.prateleira.get_first_child()
        if b is not None:
            self.menu(b, self.fixados[0] if self.fixados else "ytmusic")

    def menu(self, w, ident, no_painel=False):
        """Menu estreito como o da gaveta. Na barra: logo acima dela, centrado no app. No painel "+N": em cima
        do app."""
        self._menu_aberto_em = time.time()
        self.previa.esconde_ja()
        import appinfo_ui
        extras = None
        app = self.c.cat.apps.get(ident)
        d = getattr(self.c, "drawer", None)
        if no_painel and d is not None and app is not None and not app.atalho and ident not in M.PAGINAS:
            extras = [("minimize", "Abrir minimizado", lambda: d._minimizado(ident))]
        appinfo_ui.menu_app(self.c, w, ident, extras=extras, compacto=True, junto=no_painel, acima=no_painel,
                            sem_fixar=no_painel)


# ===================================================================== central rapida
class CentralRapida:
    def __init__(self, c):
        self.c = c
        self.vol = None
        self.win, p = janela_painel(c, "rapida", largura=M.FLUT_W, altura=M.FLUT_H, fechar=self.fecha)
        self.painel = p
        self.altura = self.largura = 0

        def mede(*_):  # guarda o tamanho da central enquanto ela esta na tela (os Ajustes usam o mesmo)
            # largura TOTAL (com o padding e a borda): e o que o set_size_request dos Ajustes pede; o get_width()
            # e so o miolo e os Ajustes ficavam 38 px mais estreitos
            hh, ww = p.get_height(), p.get_allocation().width
            if hh > 0:
                self.altura = hh
            if ww > 0:
                self.largura = ww
            return False
        self.win.connect("map", lambda *_: GLib.timeout_add(300, mede))
        self.win.connect("notify::visible", lambda *_: GLib.idle_add(lambda: (c.barra_nova.pilulas(), False)[1]))
        # cabecalho
        cab = Gtk.Box(spacing=12)
        av = Gtk.Box(valign=Gtk.Align.CENTER, halign=Gtk.Align.START, hexpand=False)
        av.add_css_class("rp-avatar")
        i = icone("speaker")
        i.set_hexpand(True)
        av.append(i)
        av.set_hexpand(False)
        cab.append(av)
        tx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
        self.lbl_nome = rotulo(getattr(c, "nome_caixinha", None) or "Caixinha", "rp-nome", xalign=0)
        tx.append(self.lbl_nome)  # nome da caixinha (Ajustes > Sobre > Nome)
        self.lbl_sub = rotulo("", "rp-sub", xalign=0, visible=False)  # (sem o IP: tecnico demais aqui)
        tx.append(self.lbl_sub)
        cab.append(tx)
        b = bt_redondo("monitor_heart", lambda: c.ajustes_flut.abre("sistema", de_rapida=True), "pequeno")
        b.set_tooltip_text("Monitor do servidor")
        cab.append(b)
        b = bt_redondo("schedule", lambda: self._vai(lambda: c.descanso.abre()), "pequeno")
        b.set_tooltip_text("Modo descanso (relógio)")
        cab.append(b)
        b = bt_redondo("settings", lambda: c.ajustes_flut.abre("lista", de_rapida=True), "pequeno")
        b.set_tooltip_text("Ajustes")
        cab.append(b)
        p.append(cab)
        # player (o mesmo do inicio, compacto): atualizado junto com os outros (c.cartoes)
        self.player = M.CartaoPlayer(c, "compacto")
        self.player.faixa.set_max_width_chars(14)
        self.player.artista.set_max_width_chars(16)
        self.player.raiz.set_spacing(12)
        p.append(self.player.raiz)
        c.cartoes.append(self.player)
        # botoes
        g = Gtk.Grid(column_spacing=10, row_spacing=10, column_homogeneous=True, margin_top=4)
        self.tiles = {}
        defs = [("bt", "Conexões", "bluetooth", True, lambda: c.ajustes_flut.abre("bluetooth", de_rapida=True)),
                ("casa", "Casa", "home", True, lambda: self._vai(c.casa_alterna_flutuante)),
                ("saida", "Som", "speaker", True, lambda: c.ajustes_flut.abre("som", de_rapida=True)),
                ("noturno", "Modo noturno", "dark_mode", True,
                 lambda: c.ajustes_flut.abre("noturno", de_rapida=True)),
                ("dnd", "Não perturbe", "do_not_disturb_on", True,
                 lambda: c.ajustes_flut.abre("dnd", de_rapida=True)),
                ("papel", "Papel de parede", "wallpaper", True, lambda: c.ajustes_flut.abre("papel", de_rapida=True))]
        for k, (chave, nome, ic, chev, cb) in enumerate(defs):
            t = Gtk.Button(hexpand=True)
            t.add_css_class("rp-tile")
            cx = Gtk.Box(spacing=12)
            bola = Gtk.Box(valign=Gtk.Align.CENTER, halign=Gtk.Align.START)
            bola.add_css_class("rp-tile-ic")
            ii = icone(ic)
            ii.set_hexpand(True)
            bola.append(ii)
            bola.set_hexpand(False)
            cx.append(bola)
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
            n = rotulo(nome, "rp-tile-nome", xalign=0, ellipsize=Pango.EllipsizeMode.END)
            s = rotulo("", "rp-tile-sub", xalign=0, ellipsize=Pango.EllipsizeMode.END)
            v.append(n)
            v.append(s)
            cx.append(v)
            liga = chave in ("bt", "noturno", "dnd")  # como no Android: o bloco liga/desliga, a setinha abre o menu
            if chev:
                seta = Gtk.Box(valign=Gtk.Align.FILL)
                seta.add_css_class("rp-seta")
                ch_ = icone("chevron_right", "rp-chev")
                ch_.set_valign(Gtk.Align.CENTER)
                seta.append(ch_)
                cx.append(seta)
            t.set_child(cx)
            if liga:
                # onde apertou (o botao inteiro recebe o clique): na faixa da setinha abre o menu, no resto liga/desliga
                gx = Gtk.GestureClick(button=0)
                gx.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
                gx.connect("pressed", lambda _g, _n, x, _y, t=t: setattr(t, "_x", x))
                t.add_controller(gx)

                def clicou(b, k=chave, f=cb):
                    if getattr(b, "_x", 0) > b.get_width() - 56:
                        f()
                    else:
                        self._alterna_tile(k)
                t.connect("clicked", clicou)
            else:
                t.connect("clicked", lambda *_a, f=cb: f())
            g.attach(t, k % 2, k // 2, 1, 1)
            self.tiles[chave] = (t, s, ii)
        p.append(g)
        # volume / brilho
        lv = Gtk.Box(spacing=12, margin_top=6)
        lv.add_css_class("rp-slider")
        self.ic_vol = icone("volume_up")
        lv.append(self.ic_vol)
        self.vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.vol.add_css_class("rp-escala")
        self.vol.set_hexpand(True)
        self.vol.set_draw_value(False)
        self.vol.connect("value-changed", self._vol)
        lv.append(self.vol)
        self.pct_vol = rotulo("--%", "rp-pct", xalign=1)
        lv.append(self.pct_vol)
        p.append(lv)
        self.lb = Gtk.Box(spacing=12, visible=False)
        self.lb.add_css_class("rp-slider")
        self.lb.append(icone("brightness_medium"))
        self.brilho = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.brilho.add_css_class("rp-escala")
        self.brilho.set_hexpand(True)
        self.brilho.set_draw_value(False)
        self._brilho_lendo = False
        self.brilho.connect("value-changed", self._brilho)
        self.lb.append(self.brilho)
        self.pct_brilho = rotulo("", "rp-pct", xalign=1)
        self.lb.append(self.pct_brilho)
        p.append(self.lb)
        # rodape
        rod = Gtk.Box(spacing=8, margin_top=4)
        self.bt_data = Gtk.Button(valign=Gtk.Align.CENTER)
        self.bt_data.add_css_class("rp-data")
        dcx = Gtk.Box(spacing=8)
        dcx.append(icone("calendar_today"))
        self.lbl_data = Gtk.Label()
        dcx.append(self.lbl_data)
        self.bt_data.set_child(dcx)
        self.bt_data.connect("clicked", lambda *_: self._vai(c.calendario.abre))
        rod.append(self.bt_data)
        rod.append(Gtk.Box(hexpand=True))
        dk = Gtk.Button(valign=Gtk.Align.CENTER)  # Modo desktop: o KDE
        dk.add_css_class("rp-data")
        kx = Gtk.Box(spacing=8)
        kx.append(icone("desktop_windows"))
        kx.append(Gtk.Label(label="Modo desktop"))
        dk.set_child(kx)
        dk.connect("clicked", lambda *_: self._vai(self._desktop))
        rod.append(dk)
        kb = bt_redondo("keyboard", lambda: self._vai(c.teclado.alterna_externo), "pequeno")
        kb.set_tooltip_text("Teclado na tela")
        rod.append(kb)
        self.bt_energia = bt_redondo("power_settings_new", self._energia, "pequeno")
        self.bt_energia.set_tooltip_text("Reiniciar / desligar")
        rod.append(self.bt_energia)
        p.append(rod)
        tema.ouvir(self._tiles)

    def _vai(self, f):
        self.fecha()
        GLib.timeout_add(60, lambda: (f(), False)[1])

    def _alterna_tile(self, k):
        import ajustes_ui
        if k == "dnd":
            ajustes_ui.poe(dnd_agora=not ajustes_ui.dnd_ativo())
        elif k == "bt":
            e = self.c.estado or {}
            liga = e.get("bt_ligado", True) is False
            e["bt_ligado"] = liga  # o bloco ja muda; o servico confirma no proximo estado
            self.c.api_cmd("bt_ligado", "ON" if liga else "OFF")
        else:
            tema.muda(modo="colorido" if tema.noturno() else "noturno")
        self._tiles()

    def _desktop(self):
        c = self.c
        ident = next((i for i in c.cat.apps if "kde" in i.lower() and "plasma" in i.lower()), None) or \
            next((i for i in c.cat.apps if c.cat.apps[i].nome.upper() == "KDE"), "kde-plasma")
        c.abrir(ident)

    def _energia(self):
        """Menu compacto acima do botao: reiniciar a interface / reiniciar ou desligar a caixinha (com confirmacao)."""
        c = self.c
        b = self.bt_energia
        ok, pt = b.compute_point(b.get_root(), _ponto(0, 0))
        y = pt.y if ok else 1000
        import local
        alvo = {"vmid": local.ct_id(), "name": "Caixinha", "type": "lxc"}

        def faz(f):
            self.fecha()
            GLib.timeout_add(120, lambda: (f(), False)[1])
        M.appinfo_ui.menu_simples(c, [
            ("refresh", "Reiniciar a interface", lambda: faz(c.reinicia_interface), False),
            ("restart_alt", "Reiniciar a caixinha", lambda: faz(lambda: c.sistema.confirma(alvo, "reboot")), False),
            None,
            ("power_settings_new", "Desligar a caixinha", lambda: faz(lambda: c.sistema.confirma(alvo, "shutdown")),
             True)], 560, y_acima=y - 6)

    def _vol(self, scale):
        v = int(scale.get_value())
        aj = getattr(self.c, "ajustes", None)
        lim = aj.efeitos.limite_volume() if aj else 100  # Nao perturbe / volume maximo: a barra nao passa disso
        if v > lim:
            scale.set_value(lim)
            return
        self.pct_vol.set_text(f"{v}%")
        self.c._vol_mexeu(scale)

    def _brilho(self, s):
        v = int(s.get_value())
        self.pct_brilho.set_text(f"{v}%")
        if not self._brilho_lendo:
            import ajustes_ui
            ajustes_ui.brilho_limitado(self.c, s)

    def _brilho_chegou(self, v):
        self.lb.set_visible(v is not None)
        if v is not None:
            self._brilho_lendo = True
            self.brilho.set_value(v)
            self.pct_brilho.set_text(f"{int(v)}%")
            self._brilho_lendo = False

    def _tile(self, chave, ligado, sub, ic=None, sensivel=True):
        t, s, ii = self.tiles[chave]
        (t.add_css_class if ligado else t.remove_css_class)("ligado")
        s.set_text(sub)
        if ic:
            ii.set_text(ic)
        t.set_sensitive(sensivel)

    def _tiles(self):
        e = self.c.estado or {}
        con = e.get("conectado") or {}
        bt_on = e.get("bt_ligado", True) is not False
        # Bluetooth e rede no mesmo botao: ele acende (e liga / desliga) so pelo Bluetooth - o cabo esta sempre la
        import redes_ui
        self._tile("bt", bt_on, " · ".join(x for x in (con.get("nome") or ("Bluetooth" if bt_on else ""), redes_ui.curto()) if x),
                   "bluetooth_connected" if con else ("bluetooth" if bt_on else "bluetooth_disabled"))
        saida = next((s["nome"] for s in e.get("saidas", []) if s["id"] == e.get("saida_atual")), None)
        self._tile("saida", bool(saida), saida or "—")
        tc = tema.conf()
        self._tile("noturno", tema.noturno(), ("Ligado" if tema.noturno() else "Desligado") +
                   (f" · auto {int(tc.get('noite_ini', 18))}h–{int(tc.get('noite_fim', 6))}h" if tc["modo"] == "auto" else ""))
        c = self.c
        import ajustes_ui
        ap = ajustes_ui.prefs()
        on = ajustes_ui.dnd_ativo()
        self._tile("dnd", on, ("Ligado" if on else "Desligado") +
                   (f" · {ap['dnd_ini']}h–{ap['dnd_fim']}h" if ap["dnd_prog"] else ""),
                   "do_not_disturb_on" if on else "do_not_disturb_off")
        self._tile("papel", False, tema.nome_papel())
        casa = getattr(c, "casa", None)
        luzes = None
        if casa and getattr(casa, "ha", None):
            ls = [s for k, s in casa.ha.estados.items() if k.startswith("light.")]
            if ls:
                on = sum(1 for s in ls if s.get("state") == "on")
                luzes = f"{on} luz{'es' if on != 1 else ''} acesa{'s' if on != 1 else ''}" if on else \
                    f"{len(ls)} luzes apagadas"
        self._tile("casa", False, luzes or "Home Assistant")
        a = time.localtime()
        self.lbl_data.set_text(f"{DIAS_C[a.tm_wday]}, {a.tm_mday} de {MESES_C[a.tm_mon - 1]}.")


    # -- interface com a central (lista self.c.paineis)
    def aplica(self, e):
        if e.get("nome") and self.lbl_nome.get_text() != e["nome"]:
            self.lbl_nome.set_text(e["nome"])
        v = e.get("volume")
        if v is not None and not getattr(self.c, "_vol_timer", None):
            self.c._mexendo_vol = True
            self.vol.set_value(v)
            self.c._mexendo_vol = False
            self.pct_vol.set_text(f"{v}%")
            self.ic_vol.set_text("volume_off" if v == 0 else ("volume_down" if v < 40 else "volume_up"))
        if self.win.get_visible():
            self._tiles()

    def mostra_player(self, _m):
        pass

    def abre(self, troca=False):
        _fecha_drawer(self.c)
        self.c.calendario.fecha()
        aj = self.c.ajustes_flut
        if troca and aj.volta_central():  # a central ja esta ali por baixo: so mostra o conteudo dela
            self._tiles()
            self.c.barra_nova.pilulas()
            return
        if not troca:
            aj.fecha()
            # fechou os Ajustes que estavam por cima e reabriu a central antes do fade acabar: o fim do fade (que
            # devolve o conteudo da central) era cancelado e ela abria so com o fundo, vazia
            self.painel.remove_css_class("so-fundo")
            _toque_passa(self.win, False)
        self.c.fechar_flutuante()
        self._tiles()
        b = self.c.brilho_ddc()
        if b.ultimo is not None:  # barra de brilho ja aparece com o ultimo valor (o DDC demora ~meio segundo)
            self._brilho_chegou(b.ultimo)
        b.consulta(self._brilho_chegou)
        self.c._mostra_suave(self.win, instante=troca)
        if troca:  # voltando dos ajustes: a central aparece por cima e o painel dos ajustes some por baixo
            def tira():
                self.c._esconde_ja(aj.win)
                self.c.ajustes.devolve()
                return False
            GLib.timeout_add(60, tira)
        self.c.barra_nova.pilulas()

    def fecha(self):
        self.c._esconde_suave(self.win, lambda: self.c.barra_nova.pilulas())
        self.c.barra_nova.pilulas()  # apaga ja, sem esperar o fade

    def alterna(self):
        self.fecha() if self.win.get_visible() else self.abre()


# ===================================================================== calendario
def pascoa(ano):
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return datetime.date(ano, mes, dia)


def feriados(ano):
    p = pascoa(ano)
    d = datetime.date
    td = datetime.timedelta
    return {d(ano, 1, 1): "Confraternização Universal", p - td(48): "Carnaval", p - td(47): "Carnaval",
            p - td(2): "Sexta-feira Santa", p: "Páscoa", d(ano, 4, 21): "Tiradentes", d(ano, 5, 1): "Dia do Trabalho",
            p + td(60): "Corpus Christi", d(ano, 9, 7): "Independência do Brasil", d(ano, 10, 12): "Nossa Senhora Aparecida",
            d(ano, 11, 2): "Finados", d(ano, 11, 15): "Proclamação da República", d(ano, 11, 20): "Consciência Negra",
            d(ano, 12, 24): "Véspera de Natal", d(ano, 12, 25): "Natal", d(ano, 12, 31): "Véspera de Ano-Novo"}


class Calendario:
    def __init__(self, c):
        self.c = c
        self.win, p = janela_painel(c, "calendario", fechar=self.fecha)
        self.win.connect("notify::visible", lambda *_: GLib.idle_add(lambda: (c.barra_nova.pilulas(), False)[1]))
        hoje = datetime.date.today()
        self.ano, self.mes, self.escolhido = hoje.year, hoje.month, None
        self.eventos = {}  # date -> [(titulo, origem)]
        self._lendo = set()
        cab = Gtk.Box(spacing=12)
        cab.append(bt_redondo("arrow_back", self.fecha, "pequeno"))
        cab.append(rotulo("Calendário", "cal-titulo", xalign=0, hexpand=True))
        h = Gtk.Button(label="Hoje")
        h.add_css_class("cal-hoje")
        h.set_valign(Gtk.Align.CENTER)
        h.connect("clicked", lambda *_: self.vai(hoje=True))
        cab.append(h)
        p.append(cab)
        nav = Gtk.Box(spacing=8, margin_top=4)
        self.lbl_mes = rotulo("", "cal-mes", xalign=0)
        self.lbl_ano = rotulo("", "cal-ano", xalign=0, hexpand=True)
        nav.append(self.lbl_mes)
        nav.append(self.lbl_ano)
        nav.append(bt_redondo("expand_less", lambda: self.vai(-1), "pequeno"))
        nav.append(bt_redondo("expand_more", lambda: self.vai(1), "pequeno"))
        p.append(nav)
        self.grade = Gtk.Grid(column_homogeneous=True, row_spacing=2)
        p.append(self.grade)
        sep = Gtk.Box()
        sep.add_css_class("cal-sep")
        p.append(sep)
        self.lista = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        rol = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True,
                                 max_content_height=220)
        rol.set_child(self.lista)
        p.append(rol)
        # deslizar para cima/baixo na grade troca o mes
        sc = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL |
                                       Gtk.EventControllerScrollFlags.DISCRETE)
        sc.connect("scroll", lambda _c, _dx, dy: (self.vai(1 if dy > 0 else -1), True)[1])
        self.grade.add_controller(sc)

    def vai(self, d=0, hoje=False):
        if hoje:
            t = datetime.date.today()
            self.ano, self.mes, self.escolhido = t.year, t.month, None
        else:
            m = self.mes - 1 + d
            self.ano, self.mes = self.ano + m // 12, m % 12 + 1
            self.escolhido = None
        self.monta()

    def _eventos_dia(self, dia):
        out = list(self.eventos.get(dia, []))
        f = feriados(dia.year).get(dia)
        if f:
            out.append((f, "Feriado"))
        return out

    def monta(self):
        M.limpa(self.grade)
        self.lbl_mes.set_text(MESES[self.mes - 1])
        self.lbl_ano.set_text(str(self.ano))
        for k, d in enumerate("DSTQQSS"):
            self.grade.attach(rotulo(d, "cal-sem"), k, 0, 1, 1)
        pri = datetime.date(self.ano, self.mes, 1)
        ini = pri - datetime.timedelta(days=(pri.weekday() + 1) % 7)  # semana comeca no domingo
        hoje = datetime.date.today()
        self._le_ha(ini, ini + datetime.timedelta(days=42))
        for k in range(42):
            dia = ini + datetime.timedelta(days=k)
            if k >= 35 and dia.month != self.mes:
                break
            b = Gtk.Button(halign=Gtk.Align.CENTER)
            b.add_css_class("cal-dia")
            if dia.month != self.mes:
                b.add_css_class("fora")
            if dia == hoje:
                b.add_css_class("hoje")
            if dia == self.escolhido:
                b.add_css_class("escolhido")
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
            v.append(Gtk.Label(label=str(dia.day)))
            pt = Gtk.Box(halign=Gtk.Align.CENTER)
            pt.add_css_class("cal-ponto")
            pt.set_opacity(1 if self._eventos_dia(dia) else 0)
            v.append(pt)
            b.set_child(v)
            b.connect("clicked", lambda _b, d=dia: self._escolhe(d))
            self.grade.attach(b, k % 7, 1 + k // 7, 1, 1)
        self._lista()

    def _escolhe(self, d):
        self.escolhido = None if d == self.escolhido else d
        self.monta()

    def _lista(self):
        M.limpa(self.lista)
        hoje = datetime.date.today()

        def item(t, s):
            b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            b.add_css_class("cal-ev")
            b.append(rotulo(t, "cal-ev-t", xalign=0, ellipsize=Pango.EllipsizeMode.END))
            b.append(rotulo(s, "cal-ev-s", xalign=0))
            self.lista.append(b)

        def nome_dia(d):
            return "Hoje" if d == hoje else f"{DIAS_C[d.weekday()]}, {d.day} de {MESES_C[d.month - 1]}."
        if self.escolhido:
            evs = self._eventos_dia(self.escolhido)
            if not evs:
                item(nome_dia(self.escolhido), "Nenhum evento")
            for t, o in evs:
                item(f"{nome_dia(self.escolhido)} · {t}", o)
            return
        evs_hoje = self._eventos_dia(hoje)
        if not evs_hoje:
            item("Hoje", "Nenhum evento")
        for t, o in evs_hoje:
            item(f"Hoje · {t}", o)
        n = 0
        for k in range(1, 60):  # proximos eventos (ate 2 meses)
            d = hoje + datetime.timedelta(days=k)
            for t, o in self._eventos_dia(d):
                item(f"{nome_dia(d)} · {t}", o)
                n += 1
            if n >= 4:
                break

    def _le_ha(self, ini, fim):
        """Eventos das agendas (calendar.*) do Home Assistant, pela API REST."""
        chave = (ini, fim)
        if chave in self._lendo:
            return
        self._lendo.add(chave)
        casa = getattr(self.c, "casa", None)
        if not casa or not getattr(casa, "ha", None):
            return
        ha = casa.ha
        agendas = [(k, (s.get("attributes") or {}).get("friendly_name") or k)
                   for k, s in ha.estados.items() if k.startswith("calendar.")]
        if not agendas:
            self._lendo.discard(chave)  # o HA ainda nao conectou: tenta na proxima vez
            return
        hoje = datetime.date.today()
        ini, fim = min(ini, hoje), max(fim, hoje + datetime.timedelta(days=60))

        def le():
            novos = {}
            for eid, nome in agendas:
                q = urllib.parse.urlencode({"start": ini.isoformat() + "T00:00:00", "end": fim.isoformat() + "T23:59:59"})
                req = urllib.request.Request(f"{ha.url}/api/calendars/{eid}?{q}",
                                             headers={"Authorization": f"Bearer {ha.token}"})
                try:
                    with urllib.request.urlopen(req, timeout=8) as r:
                        for ev in json.loads(r.read()):
                            s = ev.get("start") or {}
                            ds = s.get("date") or (s.get("dateTime") or "")[:10]
                            try:
                                d = datetime.date.fromisoformat(ds)
                            except ValueError:
                                continue
                            hora = (s.get("dateTime") or "")[11:16]
                            titulo = (ev.get("summary") or "Evento") + (f" às {hora}" if hora else "")
                            novos.setdefault(d, []).append((titulo, nome))
                except Exception as e:
                    print("calendario:", eid, e, flush=True)

            def pronto():
                for d, l in novos.items():
                    self.eventos[d] = l
                if self.win.get_visible():
                    self.monta()
                return False
            GLib.idle_add(pronto)
        threading.Thread(target=le, daemon=True).start()

    def abre(self):
        _fecha_drawer(self.c)
        self.c.rapida.fecha()
        self.c.ajustes_flut.fecha()
        self.vai(hoje=True)
        self._lendo.clear()
        self.monta()
        self.c._mostra_suave(self.win)
        self.c.barra_nova.pilulas()

    def fecha(self):
        self.c._esconde_suave(self.win, lambda: self.c.barra_nova.pilulas())
        self.c.barra_nova.pilulas()  # apaga ja, sem esperar o fade

    def alterna(self):
        self.fecha() if self.win.get_visible() else self.abre()


# ===================================================================== ajustes flutuante
class AjustesFlutuante:
    """Os Ajustes (ajustes_ui, o mesmo widget da pagina) num painel flutuante: cada submenu abre aqui dentro; o
    voltar da raiz fecha o painel ou, se ele veio da central de acoes, volta para ela. ⤢ leva para a tela cheia."""

    def __init__(self, c, conteudo):
        self.c, self.conteudo = c, conteudo
        self.pagina = conteudo.get_parent()
        self.win, p = janela_painel(c, "ajustes", largura=M.FLUT_W, altura=M.FLUT_H, fechar=self.fecha)
        p.set_spacing(0)
        p.add_css_class("aj-flut")
        self.caixa = Gtk.Box(vexpand=True, hexpand=True)
        p.append(self.caixa)
        self.painel = p
        c.ajustes.ao_expandir = self.expande
        c.ajustes.ao_pagina = self.tamanho
        c.ajustes.ao_fechar = self.fecha

    # todos tem o tamanho da central de acoes: o voltar nao muda de lugar (o papel de parede tambem rola por dentro)
    LIVRES = set()

    def tamanho(self, pagina=None):
        if pagina in self.LIVRES:
            self._solta_central(esconde=True)  # tamanho diferente do da central: fundo proprio
            self.painel.set_size_request(M.FLUT_W, M.FLUT_H)
            return
        rp = getattr(self.c, "rapida", None)
        alvo = getattr(rp, "altura", 0) or 0  # altura real da central, guardada da ultima vez que ela apareceu
        if not alvo:
            self.painel.set_size_request(M.FLUT_W, M.FLUT_H)
            return
        # a central cresce quando o conteudo pede (texto maior, tela deitada): os Ajustes por cima ficavam mais
        # estreitos, encostados a direita, com a borda da central aparecendo do lado
        larg = max(M.FLUT_W, getattr(rp, "largura", 0) or 0)
        # o pedido de tamanho e a altura que sai na tela nao batem 1:1 (cabecalho / rolagem): corrige pela medida
        corr = getattr(self, "_corr", 0)
        self.painel.set_size_request(larg, alvo + corr)

        def confere(n=[0]):
            h = self.painel.get_height()
            if h <= 0 or not self.win.get_visible():
                n[0] += 1
                return n[0] < 20
            if h != alvo:
                self._corr = getattr(self, "_corr", 0) + (alvo - h)
                self.painel.set_size_request(larg, alvo + self._corr)
            return False
        GLib.timeout_add(60, confere)

    def _poe_aqui(self):
        if self.conteudo.get_parent() is self.caixa:
            return
        pai = self.conteudo.get_parent()
        if pai is not None:
            pai.remove(self.conteudo)
        self.caixa.append(self.conteudo)

    def _volta(self):
        self.c.ajustes.modo(False)
        if self.conteudo.get_parent() is self.pagina:
            return
        par = self.conteudo.get_parent()
        if par is not None:
            par.remove(self.conteudo)
        self.pagina.append(self.conteudo)

    def abre(self, pagina="lista", de_rapida=False):
        aj = self.c.ajustes
        cheia = self.c.pilha.get_visible_child_name() == "ajustes" and self.conteudo.get_parent() is self.pagina
        if cheia and not de_rapida:
            aj.reinicia(pagina)  # ja esta em tela cheia: so navega
            return
        if cheia:  # atalho da central (Modo noturno, Som...) com os Ajustes em tela cheia: sempre no flutuante -
            # antes navegava a tela cheia e o flutuante nunca mais abria; a tela cheia vazia da lugar ao inicio
            self.c.pilha.set_visible_child_name("inicio")
        _fecha_drawer(self.c)
        rp = self.c.rapida
        troca = de_rapida and rp.win.get_visible() and not getattr(rp.win, "_saindo", False) \
            and pagina not in self.LIVRES
        if troca:  # a central fica por baixo, so com o fundo (o conteudo dela some quando o dos Ajustes estiver pronto)
            self.painel.add_css_class("sem-fundo")
            self._sobre = True
        else:
            self._solta_central()
            self.painel.remove_css_class("sem-fundo")  # (sobra de um fechamento interrompido no meio do fade)
            rp.fecha()
        self.c.calendario.fecha()
        self.c.fechar_flutuante()
        self._poe_aqui()
        aj.modo(True, de_rapida)
        aj.reinicia(pagina)
        # abrindo: o toque que abriu (ou o foco que o GTK poe no 1o botao) acendia a 1a opcao por um instante
        self.painel.add_css_class("abrindo")
        self.c._mostra_suave(self.win, instante=troca)
        if troca:
            # o painel dos Ajustes entra invisivel e so aparece quando ja tem o tamanho exato da central (antes
            # aparecia menor e pulava para o lugar)
            self.win.set_opacity(0)
            alvo = getattr(rp, "altura", 0) or rp.painel.get_height()
            t0 = time.monotonic()

            def pronto_central():
                if not getattr(self, "_sobre", False) or not self.win.get_visible():
                    return False
                h = self.painel.get_height()
                if (h <= 0 or abs(h - alvo) > 1) and time.monotonic() - t0 < 0.5:
                    return True
                rp.painel.add_css_class("so-fundo")
                _toque_passa(rp.win, True)  # a central pode ficar por cima no sway: os toques vao para os Ajustes
                self.win.set_opacity(1)
                return False
            GLib.timeout_add(16, pronto_central)
        self.win.set_focus(None)
        self.win.set_focus_visible(False)

        def pronto():
            self.win.set_focus(None)
            self.painel.remove_css_class("abrindo")
            return False
        GLib.timeout_add(450, pronto)

    def _solta_central(self, esconde=False):
        """Sai do modo "central por baixo": o painel dos Ajustes volta a ter fundo proprio."""
        if not getattr(self, "_sobre", False):
            return
        self._sobre = False
        rp = self.c.rapida
        if esconde:
            self.c._esconde_ja(rp.win)
            self.c.barra_nova.pilulas()
        self.painel.remove_css_class("sem-fundo")
        _toque_passa(rp.win, False)
        GLib.timeout_add(40, lambda: (rp.painel.remove_css_class("so-fundo"), False)[1])

    def volta_central(self):
        """Voltar da raiz para a central: os Ajustes somem e o conteudo da central aparece (o fundo e o mesmo)."""
        if not getattr(self, "_sobre", False):
            return False
        self._sobre = False
        self.c._esconde_ja(self.win)
        self.painel.remove_css_class("sem-fundo")
        self.c.ajustes.devolve()
        rp = self.c.rapida
        _toque_passa(rp.win, False)
        GLib.timeout_add(30, lambda: (rp.painel.remove_css_class("so-fundo"), False)[1])
        return True

    def fecha(self):
        if self.win.get_visible():
            if getattr(self, "_sobre", False):  # a central por baixo fecha junto (as duas com o mesmo fade)
                self._sobre = False
                rp = self.c.rapida

                def fim_central():
                    rp.painel.remove_css_class("so-fundo")
                    _toque_passa(rp.win, False)
                    self.c.barra_nova.pilulas()
                self.c._esconde_suave(rp.win, fim_central)
                self.c._esconde_suave(self.win, lambda: (self.painel.remove_css_class("sem-fundo"),
                                                         self.c.ajustes.devolve()))
                return
            self.c._esconde_suave(self.win, lambda: self.c.ajustes.devolve())

    def fecha_ja(self):
        self._solta_central(esconde=True)
        self.win.set_visible(False)
        self.c.ajustes.devolve()

    def alterna(self):
        self.fecha() if self.win.get_visible() else self.abre()

    def expande(self):
        self._solta_central(esconde=True)
        self.win.set_visible(False)  # some na hora (o fade deixava a pagina abrir por baixo do painel)
        self._volta()
        self.c.abrir("ajustes", mostrar=True)  # mostrar: continua no submenu em que estava

    def garante_pagina(self):
        """A pagina Ajustes vai abrir em tela cheia: o conteudo volta para ela."""
        self._solta_central(esconde=True)
        if self.win.get_visible():
            self.win.set_visible(False)
        self._volta()


# limite de apps: 5 na barra + 15 linhas de 5 no "+N" (o painel nao passa do topo da tela)
def limite_apps():
    return MAX_FIXOS + 15 * PainelMais.COLS


def pergunta(c, icone_nome, titulo, sub, ok, ao_ok):
    """Pergunta na tela (janela da caixinha, no meio): Cancelar / ok. Tocar fora cancela."""
    w = getattr(c, "_pergunta_win", None)
    if w is None:
        w = c._janela_overlay("pergunta", "casa-janela")
        sobre = Gtk.Overlay()
        fundo = Gtk.Box(hexpand=True, vexpand=True)
        c.liga_fora(fundo, lambda: c._esconde_suave(w))
        sobre.set_child(fundo)
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, halign=Gtk.Align.CENTER,
                     valign=Gtk.Align.CENTER, width_request=520)
        cx.add_css_class("lm-dlg")
        cx.add_controller(Gtk.GestureClick())
        w._ic = M.icone("info")
        w._ic.set_halign(Gtk.Align.START)
        w._t = Gtk.Label(xalign=0, wrap=True)
        w._t.add_css_class("lm-tit")
        w._s = Gtk.Label(xalign=0, wrap=True)
        w._s.add_css_class("lm-sub")
        bts = Gtk.Box(spacing=10, halign=Gtk.Align.END, margin_top=6)
        nao = Gtk.Button(label="Cancelar")
        nao.add_css_class("lm-bt")
        nao.connect("clicked", lambda *_: c._esconde_suave(w))
        w._ok = Gtk.Button()
        w._ok.add_css_class("lm-bt")
        w._ok.add_css_class("ok")
        w._ok.connect("clicked", lambda *_: (c._esconde_suave(w), w._cb and GLib.timeout_add(
            120, lambda: (w._cb(), False)[1])))
        bts.append(nao)
        bts.append(w._ok)
        for x in (w._ic, w._t, w._s, bts):
            cx.append(x)
        sobre.add_overlay(cx)
        w.set_child(sobre)
        c._pergunta_win = w
    w._ic.set_text(icone_nome)
    w._t.set_text(titulo)
    w._s.set_text(sub)
    w._ok.set_label(ok)
    w._cb = ao_ok
    c._mostra_suave(w)


def _clique_fecha_menu(c, janela):
    """Qualquer toque / clique nesta janela fecha o menu de acoes de app que estiver aberto (o botao direito num
    app abre o dele logo em seguida)."""
    g = Gtk.GestureClick(button=0)
    g.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)

    def apertou(*_):
        m = getattr(c, "_menu_app_win", None)
        b = getattr(c, "barra_nova", None)
        if m is None or not m.get_visible() or getattr(m, "_saindo", False):
            return
        if b is not None and time.time() - getattr(b, "_menu_aberto_em", 0) < 0.3:
            return  # e o proprio toque que abriu o menu
        c._esconde_suave(m)
    g.connect("pressed", apertou)
    janela.add_controller(g)


def _toque_passa(win, passa):
    """Janela que nao recebe toque nenhum (passa para a de baixo) - ou volta a receber."""
    import cairo
    sup = win.get_surface()
    if sup is not None:
        sup.set_input_region(cairo.Region() if passa else __import__("borda_mouse").regiao())


def _ponto(x, y):
    from gi.repository import Graphene
    p = Graphene.Point()
    p.x, p.y = x, y
    return p


def _fecha_drawer(c):
    """Abrir outro painel da barra troca: a gaveta fecha (como calendario <-> acoes rapidas)."""
    d = getattr(c, "drawer", None)
    if d is not None and d.aberto():
        d.fecha()
    b = getattr(c, "barra_nova", None)
    if b is not None:
        b.fecha_mais()  # o painel do "+N" tambem


def fecha_tudo(c):
    for n in ("rapida", "calendario", "ajustes_flut"):
        o = getattr(c, n, None)
        if o is not None and o.win.get_visible():
            o.fecha()
    b = getattr(c, "barra_nova", None)
    if b is not None and not b.mais_menu_vivo():  # tocar fora do menu de um app do "+N": fecha so o menu
        b.fecha_mais()
    d = getattr(c, "drawer", None)
    m = getattr(c, "_menu_app_win", None)
    # tocar fora do menu de um app da gaveta fecha so o menu (a gaveta continua aberta)
    if d is not None and d.aberto() and not (m is not None and m.get_visible()) and not d.menu_vivo:
        d.fecha()
