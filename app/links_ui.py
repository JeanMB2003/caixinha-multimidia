"""
links_ui - app Links da central: o mesmo "Stream Deck" do painel Casa, so que de sites.
Tocar abre no Chromium; destravado, tocar edita e as celulas vazias tem "+". Cada link pode virar atalho
no inicio. Paginas sem rolagem. Dados: /var/lib/multimidia/links.json
"""
import json
import os
import uuid

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

import apps_central  # noqa: E402

ARQ = "/var/lib/multimidia/links.json"
# glifo (Material Icons) e cor de cada icone que da para escolher
ICONES = [("public", "#1e88e5"), ("smart_display", "#e62117"), ("dns", "#13b5ea"), ("home", "#18bcf2"),
          ("videocam", "#00897b"), ("storage", "#e57000"), ("router", "#5b6b8c"), ("dashboard", "#7b3fe4"),
          ("forum", "#ff5722"), ("group", "#3b5998"), ("code", "#37474f"), ("cloud", "#0288d1"),
          ("shopping_cart", "#43a047"), ("mail", "#c62828"), ("settings", "#546e7a"), ("star", "#f9a825")]
COR = dict(ICONES)
INICIAIS = [  # vieram do app Casa do PC
    {"id": "58f067cf6e", "nome": "YouTube", "url": "https://youtube.com", "glifo": "smart_display"},
    {"id": "341ec0aa7f", "nome": "Facebook", "url": "https://facebook.com", "glifo": "group"},
    {"id": "e52eed0d6e", "nome": "Reddit", "url": "https://reddit.com", "glifo": "forum"},
]

CSS = """
.lk-pagina { color: white; }
.lk-titulo { font-size: 38px; font-weight: 300; }
.lk-sub { font-size: 16px; color: alpha(white, 0.7); }
.lk-cel { border-radius: 18px; background: alpha(white, 0.10); border: none; box-shadow: none; color: white; padding: 4px; }
.lk-cel.vazio { background: none; border: 2px dashed alpha(white, 0.16); }
.lk-cel .lk-circ { border-radius: 999px; min-width: 70px; min-height: 70px; }
.lk-cel .lk-circ .icone { font-size: 36px; }
.lk-cel .lk-nome { font-size: 16px; font-weight: 700; margin-top: 8px; }
.lk-cel .mais { font-size: 30px; color: alpha(white, 0.45); }
.lk-fundo { background: alpha(black, 0.55); }
.lk-popup { background: #0d2a74; border-radius: 26px; padding: 22px 24px; box-shadow: 0 10px 40px alpha(black, 0.6); }
.lk-campo { background: alpha(white, 0.08); border-radius: 14px; padding: 4px 14px; }
.lk-campo entry { background: none; border: none; box-shadow: none; color: white; font-size: 19px; min-height: 44px; }
.lk-ic { border-radius: 999px; min-width: 46px; min-height: 46px; padding: 0; border: 2px solid transparent; box-shadow: none; }
.lk-ic.ativo { border-color: white; }
.lk-ic .icone { font-size: 24px; color: white; }
.lk-pil { border-radius: 999px; padding: 6px 18px; background: alpha(white, 0.10); border: none; box-shadow: none; color: white; }
.lk-pil.ativo { background: #6CCBFF; color: #0A2A4D; font-weight: 700; }
.lk-pil.perigo { color: #ff8a80; }
.lk-atalho { background: alpha(#6CCBFF, 0.12); border: 2px solid #6CCBFF; border-radius: 14px; padding: 8px 14px; }
"""


def icone(nome, *classes):
    l = Gtk.Label(label=nome)
    l.add_css_class("icone")
    for c in classes:
        l.add_css_class(c)
    return l


def pil(texto, cb, *classes):
    b = Gtk.Button(label=texto)
    b.add_css_class("lk-pil")
    for c in classes:
        b.add_css_class(c)
    b.connect("clicked", lambda *_: cb())
    return b


def circulo(glifo, cor, cls="lk-circ"):
    c = Gtk.Box(halign=Gtk.Align.CENTER)
    c.add_css_class(cls)
    prov = Gtk.CssProvider()
    prov.load_from_data(f"box {{ background: {cor}; }}".encode())
    c.get_style_context().add_provider(prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 3)
    i = icone(glifo)
    i.set_hexpand(True)
    c.append(i)
    return c


def limpa(w):
    c = w.get_first_child()
    while c:
        p = c.get_next_sibling()
        w.remove(c)
        c = p


class PaginaLinks:
    def __init__(self, central, retrato=True):
        self.c = central
        self.cols, self.linhas = (4, 6) if retrato else (6, 3)
        self.pag = 0
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS.encode())
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        self._le()
        self.raiz = Gtk.Overlay(hexpand=True, vexpand=True)
        self.raiz.add_css_class("lk-pagina")
        corpo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=18, margin_bottom=14,
                        margin_start=22, margin_end=22)
        topo = Gtk.Box(spacing=14)
        t = Gtk.Label(label="Links", xalign=0)
        t.add_css_class("lk-titulo")
        topo.append(t)
        self.sub = Gtk.Label(label="toque abre no Chromium", xalign=0, valign=Gtk.Align.CENTER, margin_top=6)
        self.sub.add_css_class("lk-sub")
        topo.append(self.sub)
        corpo.append(topo)
        self.grade = Gtk.Grid(row_spacing=10, column_spacing=10, row_homogeneous=True, column_homogeneous=True,
                              vexpand=True, hexpand=True)
        corpo.append(self.grade)
        import frigate_cam  # bolinha do mouse troca de pagina
        frigate_cam.rodinha(self.grade, lambda d: self._vai(self.pag + d))
        self.pager = Gtk.Box(spacing=8)
        corpo.append(self.pager)
        self.raiz.set_child(corpo)
        self.fundo = Gtk.Box(hexpand=True, vexpand=True)
        self.fundo.add_css_class("lk-fundo")
        self.fundo.set_visible(False)
        self.raiz.add_overlay(self.fundo)
        self.desenha()

    # ------------------------------------------------ dados
    def _le(self):
        try:
            d = json.load(open(ARQ))
        except (OSError, ValueError):
            d = None
        if not d or "paginas" not in d:
            n = 4 * 6
            pag = INICIAIS + [None] * (n - len(INICIAIS))
            d = {"paginas": [pag], "trava": True}
        self.d = d

    def salva(self):
        try:
            tmp = ARQ + ".tmp"
            with open(tmp, "w") as f:
                json.dump(self.d, f, ensure_ascii=False, indent=1)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, ARQ)
        except OSError as e:
            print("links: salvar:", e, flush=True)

    def _n(self):
        return self.cols * self.linhas

    def _pagina(self, p):
        pags = self.d["paginas"]
        while len(pags) <= p:
            pags.append([None] * self._n())
        pg = pags[p]
        pg.extend([None] * (self._n() - len(pg)))
        return pg

    # ------------------------------------------------ tela
    def set_modo(self, modo):
        """Metade da tela dividida: menos linhas (mesmas colunas)."""
        self.linhas_vis = 2 if modo == "dividida" else self.linhas
        self.desenha()

    def ajusta(self, h):
        """Metade da tela dividida com altura h: as linhas que cabem (e as paginas acompanham)."""
        util = h - 18 - 14 - 56 - 50 - 24  # margens, titulo, paginas e espacos
        n = max(1, min(self.linhas, int((util + 10) // 150)))  # celula ~140 px + espaco
        if n != getattr(self, "linhas_vis", None):
            self.linhas_vis = n
            self.desenha()

    def desenha(self):
        trava = self.d.get("trava", True)
        linhas = getattr(self, "linhas_vis", self.linhas)
        por = self.cols * linhas
        todos = [s for pg in self.d["paginas"] for s in pg]
        # paginas da vista atual (na metade da tela cabem menos)
        n_pag = max(1, (len(todos) + por - 1) // por)
        if not trava:
            n_pag = max(n_pag, 1)
        self.pag = max(0, min(self.pag, n_pag - 1))
        limpa(self.grade)
        for k in range(por):
            i = self.pag * por + k
            s = todos[i] if i < len(todos) else None
            r, c = divmod(k, self.cols)
            self.grade.attach(self._cel(i, s, trava), c, r, 1, 1)
        limpa(self.pager)
        self.pager.append(self._bt_mini("chevron_left", lambda: self._vai(self.pag - 1)))
        for p in range(n_pag):
            b = Gtk.Button(label=str(p + 1))
            b.add_css_class("lk-pil")
            if p == self.pag:
                b.add_css_class("ativo")
            b.connect("clicked", lambda _b, p=p: self._vai(p))
            self.pager.append(b)
        self.pager.append(self._bt_mini("chevron_right", lambda: self._vai(self.pag + 1)))
        self.pager.append(Gtk.Box(hexpand=True))
        if not trava:
            self.pager.append(pil("＋ página", self._nova_pagina))
        cad = self._bt_mini("lock" if trava else "lock_open", self._alterna_trava)
        if trava:
            cad.add_css_class("ativo")
        self.pager.append(cad)
        self.sub.set_text("toque abre no Chromium" if trava else "toque num link para editar · ＋ para adicionar")

    def _bt_mini(self, ic, cb):
        b = Gtk.Button()
        b.set_child(icone(ic))
        b.add_css_class("lk-pil")
        b.connect("clicked", lambda *_: cb())
        return b

    def _vai(self, p):
        self.pag = max(0, p)
        self.desenha()

    def _nova_pagina(self):
        self.d["paginas"].append([None] * self._n())
        self.salva()
        linhas = getattr(self, "linhas_vis", self.linhas)
        todos = sum(len(pg) for pg in self.d["paginas"])
        self.pag = (todos - 1) // (self.cols * linhas)
        self.desenha()

    def _alterna_trava(self):
        self.d["trava"] = not self.d.get("trava", True)
        # paginas vazias no fim somem ao travar
        while self.d["trava"] and len(self.d["paginas"]) > 1 and not any(self.d["paginas"][-1]):
            self.d["paginas"].pop()
        self.salva()
        self.desenha()

    def _cel(self, i, s, trava):
        b = Gtk.Button()
        b.add_css_class("lk-cel")
        if not s:
            b.add_css_class("vazio")
            if not trava:
                b.set_child(icone("add", "mais"))
                b.connect("clicked", lambda *_: self.edita(i))
            else:
                b.set_sensitive(False)
            return b
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        cx.append(circulo(s.get("glifo") or "public", COR.get(s.get("glifo"), "#1e88e5")))
        n = Gtk.Label(label=s.get("nome") or s["url"], ellipsize=Pango.EllipsizeMode.END, max_width_chars=12)
        n.add_css_class("lk-nome")
        cx.append(n)
        b.set_child(cx)
        b.connect("clicked", lambda *_: self.c.abre_link(s["url"]) if trava else self.edita(i))
        return b

    def _onde(self, i):
        """indice global -> (pagina, celula) nas paginas salvas."""
        n = self._n()
        return divmod(i, n)

    # ------------------------------------------------ editar / adicionar
    def edita(self, i):
        p, k = self._onde(i)
        pg = self._pagina(p)
        s = dict(pg[k]) if pg[k] else {"id": uuid.uuid4().hex[:10], "nome": "", "url": "https://", "glifo": "public"}
        novo = pg[k] is None
        limpa(self.fundo)
        self.fundo.set_visible(True)
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, halign=Gtk.Align.CENTER,
                        valign=Gtk.Align.CENTER, width_request=600)
        caixa.add_css_class("lk-popup")
        topo = Gtk.Box()
        t = Gtk.Label(label="Novo link" if novo else "Editar link", xalign=0, hexpand=True)
        t.add_css_class("lk-titulo")
        t.set_markup(f"<span size='x-large' weight='bold'>{'Novo link' if novo else 'Editar link'}</span>")
        topo.append(t)
        topo.append(self._bt_mini("close", self.fecha))
        caixa.append(topo)

        def campo(rot, texto):
            l = Gtk.Label(label=rot, xalign=0)
            l.add_css_class("lk-sub")
            caixa.append(l)
            cx = Gtk.Box()
            cx.add_css_class("lk-campo")
            e = Gtk.Entry(hexpand=True, text=texto)
            cx.append(e)
            caixa.append(cx)
            return e
        e_nome = campo("Nome", s.get("nome", ""))
        e_url = campo("Endereço", s.get("url", ""))
        l = Gtk.Label(label="Ícone", xalign=0)
        l.add_css_class("lk-sub")
        caixa.append(l)
        fl = Gtk.FlowBox(max_children_per_line=8, selection_mode=Gtk.SelectionMode.NONE, column_spacing=6,
                         row_spacing=6, homogeneous=True)
        escolha = {"g": s.get("glifo") or "public"}
        bts = {}

        def marca(g):
            escolha["g"] = g
            for k_, b_ in bts.items():
                (b_.add_css_class if k_ == g else b_.remove_css_class)("ativo")
        for g, cor in ICONES:
            b = Gtk.Button()
            b.add_css_class("lk-ic")
            b.set_child(circulo(g, cor, "lk-circ-mini"))
            b.connect("clicked", lambda _b, g=g: marca(g))
            bts[g] = b
            fl.append(b)
        caixa.append(fl)
        marca(escolha["g"])
        at = Gtk.Box(spacing=12)
        at.add_css_class("lk-atalho")
        at.append(icone("add_to_home_screen"))
        atl = Gtk.Label(label="Atalho no início", xalign=0, hexpand=True)
        at.append(atl)
        sw = Gtk.Switch(active=apps_central.atalho_existe("link:" + s["id"]), valign=Gtk.Align.CENTER)
        at.append(sw)
        caixa.append(at)
        rod = Gtk.Box(spacing=10, margin_top=6)
        if not novo:
            rod.append(pil("Remover", lambda: self._remove(p, k, s), "perigo"))
        rod.append(Gtk.Box(hexpand=True))
        rod.append(pil("Cancelar", self.fecha))

        def salvar():
            u = e_url.get_text().strip()
            if not u or u == "https://":
                return
            if "://" not in u:
                u = "https://" + u
            s.update(nome=e_nome.get_text().strip() or u.split("://", 1)[1].split("/")[0], url=u, glifo=escolha["g"])
            pg[k] = s
            self.salva()
            if sw.get_active():
                apps_central.atalho_poe({"id": "link:" + s["id"], "tipo": "link", "alvo": u, "nome": s["nome"],
                                         "glifo": s["glifo"], "cor": COR.get(s["glifo"], "#1e88e5"), "selo": "public"})
            else:
                apps_central.atalho_tira("link:" + s["id"])
            self.c.atalhos_mudaram()
            self.fecha()
        rod.append(pil("Salvar", salvar, "ativo"))
        caixa.append(rod)
        self.fundo.append(caixa)
        e_nome.grab_focus()

    def _remove(self, p, k, s):
        self._pagina(p)[k] = None
        self.salva()
        apps_central.atalho_tira("link:" + s["id"])
        self.c.atalhos_mudaram()
        self.fecha()

    def fecha(self):
        limpa(self.fundo)
        self.fundo.set_visible(False)
        self.desenha()
