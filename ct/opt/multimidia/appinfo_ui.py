"""
Menu do app na barra (segurar / botao direito, como no ChromeOS) e a pagina "Informacoes do app".
Desinstalar: apps .deb pelo ajudante /usr/local/sbin/multimidia-desinstala (sudo, so remove pacote que tem um
.desktop e nao leva nenhum outro pacote junto); apps Flatpak do usuario direto com flatpak uninstall --user.
"""
import glob
import json
import os
import re
import signal
import subprocess
import threading
import time

from gi.repository import Gdk, Gio, GLib, Gtk, Pango

import rapida_ui
import tema


def _metades():
    """Nomes e icones das duas metades: em pe cima / baixo, deitada esquerda / direita."""
    if tema._tela[0] > tema._tela[1]:
        return ("Metade da esquerda", "align_horizontal_left"), ("Metade da direita", "align_horizontal_right")
    return ("Metade de cima", "vertical_align_top"), ("Metade de baixo", "vertical_align_bottom")

M = None  # modulo da central

CSS = """
.ma-caixa { background: alpha(#0a1d58, 0.98); border-radius: 22px; padding: 8px 0;
                              border: 1px solid alpha(white, 0.10); }
.ma-player { padding: 6px 16px 10px 16px; }
.ma-t { font-size: 15px; font-weight: 600; }
.ma-s { font-size: 12px; color: alpha(white, 0.65); }
.ma-sep { min-height: 1px; background: alpha(white, 0.10); margin: 4px 0; }
button.ma-item { background: none; border: none; box-shadow: none; border-radius: 0; padding: 11px 22px; color: white;
                 font-size: 16px; min-width: 340px; }
button.ma-item:hover { background: alpha(white, 0.08); }
.ma-item .icone { font-size: 22px; color: alpha(white, 0.9); }
.ma-dica { font-size: 12px; color: alpha(white, 0.5); }
.ma-caixa.compacto button.ma-item { min-width: 0; padding: 9px 18px; font-size: 15px; }
.ma-caixa.compacto .ma-item .icone { font-size: 20px; }
button.ma-item:disabled { opacity: 0.38; }
button.ma-item.perigo:hover { background: alpha(#d6453d, 0.25); }
/* pagina */
.ai-raiz { padding: 18px 22px 24px 22px; }
.ai-titulo { font-size: 28px; font-weight: 300; }
.ai-cartao { background: alpha(#06143d, 0.55); border-radius: 22px; padding: 18px 20px; border: 1px solid alpha(white, 0.06); }
.ai-nome { font-size: 28px; font-weight: 500; }
.ai-sub { font-size: 14px; color: alpha(white, 0.7); }
.ai-rot { font-size: 14px; font-weight: 700; letter-spacing: 1.4px; color: alpha(white, 0.6); }
.ai-k { font-size: 16px; }
.ai-v { font-size: 15px; color: alpha(white, 0.75); }
.ai-linha { padding: 10px 0; border-bottom: 1px solid alpha(white, 0.08); }
button.ai-bt { background: alpha(white, 0.08); border-radius: 16px; border: none; box-shadow: none; color: white;
               padding: 12px; font-size: 15px; font-weight: 600; }
button.ai-bt:hover { background: alpha(white, 0.14); }
button.ai-bt.perigo { color: #ff8a80; }
.ai-bt .icone { font-size: 24px; }
dropdown.ai-dd > button { background: alpha(white, 0.08); border-radius: 12px; border: none; box-shadow: none; color: white; }
"""

USADO_POR = {"ytmusic": "agente de voz, extensão “Tocar na Caixinha”", "radio": "agente de voz",
             "casa": "Home Assistant", "cameras": "Frigate"}
# como cada app interno aparece em "Pacote"
PACOTE_INTERNO = {"ytmusic": "youtube-music", "radio": "shortwave"}


def c_apagavel(c, ident):
    return getattr(c, "apagavel", lambda i: False)(ident)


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


def conf():
    try:
        return json.load(open(rapida_ui.BARRA_CONF))
    except (OSError, ValueError):
        return {}


def grava_conf(**k):
    c = conf()
    c.update(k)
    try:
        with open(rapida_ui.BARRA_CONF + ".tmp", "w") as f:
            json.dump(c, f)
        os.replace(rapida_ui.BARRA_CONF + ".tmp", rapida_ui.BARRA_CONF)
    except OSError as e:
        print("appinfo:", e, flush=True)


# ------------------------------------------------------------------ processos / pacotes
def janelas(rx):
    """[(con_id, pid)] das janelas do app no sway."""
    out = []

    def andar(n):
        aid = M.id_janela(n)  # (o KDE do CT 113 vem pelo titulo e sem pid: fecha pelo sway)
        if aid and (n.get("pid") or aid != n.get("app_id")) and M.rx_casa(rx, aid):
            out.append((n.get("id"), n.get("pid") or 0))
        for f in n.get("nodes", []) + n.get("floating_nodes", []):
            andar(f)
    try:
        andar(json.loads(M.sway("-t", "get_tree") or "{}"))
    except ValueError:
        pass
    return out


def arvore(pids):
    """Os processos e todos os filhos deles (Electron/Chromium abrem varios)."""
    filhos = {}
    for st in glob.glob("/proc/[0-9]*/stat"):
        try:
            t = open(st).read()
            pp = int(t[t.rindex(")") + 2:].split()[1])
            filhos.setdefault(pp, []).append(int(st.split("/")[2]))
        except (OSError, ValueError):
            pass
    tudo, pilha = set(), list(pids)
    while pilha:
        p = pilha.pop()
        if p in tudo:
            continue
        tudo.add(p)
        pilha += filhos.get(p, [])
    return tudo


def mem_pss(pids):
    tot = 0
    for p in pids:
        try:
            for l in open(f"/proc/{p}/smaps_rollup"):
                if l.startswith("Pss:"):
                    tot += int(l.split()[1]) * 1024
                    break
        except OSError:
            pass
    return tot


def cpu_ticks(pids):
    tot = 0
    for p in pids:
        try:
            t = open(f"/proc/{p}/stat").read()
            c = t[t.rindex(")") + 2:].split()
            tot += int(c[11]) + int(c[12])
        except (OSError, ValueError, IndexError):
            pass
    return tot


def inicio_proc(pid):
    try:
        t = open(f"/proc/{pid}/stat").read()
        ini = int(t[t.rindex(")") + 2:].split()[19]) / os.sysconf("SC_CLK_TCK")
        up = float(open("/proc/uptime").read().split()[0])
        return time.time() - (up - ini)
    except (OSError, ValueError, IndexError):
        return None


def pacote(c, ident):
    """{"nome", "versao", "tipo", "tamanho", "instalado", "desktop"} ou None (paginas da central)."""
    app = c.cat.apps.get(ident)
    if app is None or (app.pagina and ident not in PACOTE_INTERNO):
        return None
    info = None
    try:
        info = Gio.DesktopAppInfo.new(ident + ".desktop")
    except TypeError:
        pass
    if info is None and ident in PACOTE_INTERNO:
        info = Gio.DesktopAppInfo.new({"ytmusic": "com.github.th-ch.youtube-music",
                                       "radio": "de.haeckerfelix.Shortwave"}[ident] + ".desktop")
    arq = info.get_filename() if info else None
    if arq and "/flatpak/" in arq:
        fid = os.path.basename(arq).removesuffix(".desktop")
        r = subprocess.run(["flatpak", "info", "--user", fid], capture_output=True, text=True, timeout=10).stdout
        campo = lambda k: next((l.split(":", 1)[1].strip() for l in r.splitlines() if l.strip().startswith(k + ":")), "")
        dep = glob.glob(os.path.expanduser(f"~/.local/share/flatpak/app/{fid}"))
        return {"nome": fid, "versao": campo("Version"), "tipo": "Flatpak", "tamanho": campo("Installed"),
                "instalado": os.path.getmtime(dep[0]) if dep else None, "desktop": fid, "flatpak": True}
    if not arq:
        return None
    r = subprocess.run(["dpkg", "-S", arq], capture_output=True, text=True, timeout=10).stdout
    if ":" not in r:
        return None
    pkg = r.split(":")[0].strip()
    q = subprocess.run(["dpkg-query", "-W", "-f", "${Version}\t${Installed-Size}", pkg], capture_output=True,
                       text=True, timeout=10).stdout.split("\t")
    lst = f"/var/lib/dpkg/info/{pkg}.list"
    tam = int(q[1]) * 1024 if len(q) > 1 and q[1].strip().isdigit() else None
    return {"nome": pkg, "versao": q[0] if q else "", "tipo": ".deb",
            "tamanho": f"{tam / 1024 ** 2:.0f} MB" if tam else "", "instalado":
            os.path.getmtime(lst) if os.path.exists(lst) else None,
            "desktop": os.path.basename(arq).removesuffix(".desktop"), "flatpak": False}


def rx_de(c, ident):
    app = c.cat.apps.get(ident)
    return M.APP_RX.get(ident) or (app.rx if app else None)


def fechar(c, ident, forcar=False):
    """Fecha o app (janelas pelo sway; forcar: mata o processo). Paginas da central: volta ao inicio."""
    rx = rx_de(c, ident)
    if not rx or ident in M.PAGINAS:
        if ident == "casa" and getattr(c, "casa_win", None) is not None and c.casa_win.get_visible():
            c.casa_alterna_flutuante()
        if c.pilha.get_visible_child_name() == ident or getattr(c, "_pag_metade", None) == ident:
            c.inicio()
        return
    js = janelas(rx)
    if ident in (c.metades or {}).values() or getattr(c, "_app_cheio", None) == ident:
        c.inicio()
    if forcar:
        for p in arvore([p for _i, p in js if p > 0]):  # pid 0 = janela de fora (KDE do CT 113): nunca
            try:
                os.kill(p, signal.SIGKILL)
            except OSError:
                pass
        c._aviso(f"{c._nome_app(ident)} foi forçado a parar", 2.5, "block")
    else:
        for cid, _p in js:
            M.sway(f"[con_id={cid}]", "kill")
    GLib.timeout_add(900, lambda: (c.barra_nova.atualiza(forca=True), False)[1])


def abrir_em(c, ident, onde):
    c.abrir_na_metade(ident, onde) if onde in ("cima", "baixo") else c.abrir(ident)


# ------------------------------------------------------------------ menu
def _menu_janela(c):
    """Janela do menu (a mesma do menu dos apps): (janela, caixa) - a caixa vem vazia."""
    if not hasattr(c, "_menu_app_win"):
        win = c._janela_overlay("menu-app", "casa-janela")
        win._acima_da_barra = True  # com a doca, abre acima dela
        sobre = Gtk.Overlay()
        fundo = Gtk.Box(hexpand=True, vexpand=True)
        c.liga_fora(fundo, lambda: c._esconde_suave(win))  # tocar / rolar fora fecha (e a doca desce)
        sobre.set_child(fundo)
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.START, valign=Gtk.Align.END,
                        margin_bottom=8, width_request=380)
        caixa.add_css_class("ma-caixa")
        caixa.add_controller(Gtk.GestureClick())
        sobre.add_overlay(caixa)
        win.set_child(sobre)
        c._menu_app_win, c._menu_app_caixa = win, caixa
    win, cx = c._menu_app_win, c._menu_app_caixa
    ch = cx.get_first_child()
    while ch:
        n_ = ch.get_next_sibling()
        cx.remove(ch)
        ch = n_
    return win, cx


def _larg_tela():
    """largura real da tela (deitada: 1280 / 1920) - antes 720 fixo, e em 16:9 o menu abria fora do lugar"""
    mon = Gdk.Display.get_default().get_monitors().get_item(0)
    return mon.get_geometry().width if mon is not None else 720


def menu_simples(c, itens, xc=360, y_abaixo=None, y_acima=None):
    """Menu estreito (como o da gaveta) com itens [(icone, texto, acao, perigo) | None = separador].
    y_abaixo / y_acima: abre logo abaixo de y_abaixo (ou, se nao couber, acima de y_acima); sem eles, logo acima
    da barra. Nenhum item fica em destaque ao abrir."""
    win, cx = _menu_janela(c)
    larg = 280
    cx.set_size_request(larg, -1)
    cx.add_css_class("compacto")
    cx.set_margin_start(int(max(12, min(_larg_tela() - larg - 12, xc - larg / 2))))
    for it in itens:
        if it is None:
            s = Gtk.Box()
            s.add_css_class("ma-sep")
            cx.append(s)
            continue
        ic, txt, cb, perigo = it
        b = Gtk.Button(focusable=False)
        b.add_css_class("ma-item")
        if perigo:
            b.add_css_class("perigo")
        h = Gtk.Box(spacing=18)
        h.append(icone(ic))
        h.append(rotulo(txt, "ma-k", xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END))
        b.set_child(h)
        b.connect("clicked", lambda *_a, f=cb: (c._esconde_suave(win), GLib.timeout_add(110, lambda: (f(), False)[1])))
        cx.append(b)
    cx.set_margin_top(0)
    cx.set_margin_bottom(0)
    if y_abaixo is not None:
        alt = cx.measure(Gtk.Orientation.VERTICAL, larg)[1]
        mon = Gdk.Display.get_default().get_monitors().get_item(0)
        H = mon.get_geometry().height if mon is not None else 1280
        y = y_abaixo
        if y + alt > H - 8 and y_acima is not None:
            y = y_acima - alt
        cx.set_valign(Gtk.Align.START)
        cx.set_margin_top(int(max(8, y)))
    elif y_acima is not None:  # so acima (botao no rodape de um painel)
        alt = cx.measure(Gtk.Orientation.VERTICAL, larg)[1]
        cx.set_valign(Gtk.Align.START)
        cx.set_margin_top(int(max(8, y_acima - alt)))
    else:
        cx.set_valign(Gtk.Align.END)
        cx.set_margin_bottom(8)
    c._mostra_suave(win)
    GLib.idle_add(lambda: (win.set_focus(None), False)[1])


def menu_app(c, w, ident, extras=None, compacto=False, junto=True, acima=False, sem_fixar=False):
    """compacto: menu estreito (o da gaveta). junto: abre colado no app (gaveta, painel "+N" da barra) - senao logo
    acima da barra. acima: colado em cima do app (cai para baixo se nao couber)."""
    app = c.cat.apps.get(ident)
    if app is None:
        return
    # janela propria por cima de tudo (um Gtk.Popover saindo da barra layer-shell ficava miudo e cortado)
    if not hasattr(c, "_menu_app_win"):
        win = c._janela_overlay("menu-app", "casa-janela")
        win._acima_da_barra = True  # com a doca, abre acima dela
        sobre = Gtk.Overlay()
        fundo = Gtk.Box(hexpand=True, vexpand=True)
        c.liga_fora(fundo, lambda: c._esconde_suave(win))  # tocar / rolar fora fecha (e a doca desce)
        sobre.set_child(fundo)
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.START, valign=Gtk.Align.END,
                        margin_bottom=8, width_request=380)
        caixa.add_css_class("ma-caixa")
        caixa.add_controller(Gtk.GestureClick())
        sobre.add_overlay(caixa)
        win.set_child(sobre)
        c._menu_app_win, c._menu_app_caixa = win, caixa
    win, cx = c._menu_app_win, c._menu_app_caixa
    ch = cx.get_first_child()
    while ch:
        n_ = ch.get_next_sibling()
        cx.remove(ch)
        ch = n_
    raiz = w.get_root()  # o botao pode ter saido da barra (ela se refaz): sem raiz, menu no meio
    r = w.translate_coordinates(raiz, w.get_width() / 2, 0) if raiz is not None else None
    xc = r[-2] if r else 360
    yt = r[-1] if r else None  # topo do botao (na gaveta o menu abre junto do app)
    larg = 280 if compacto else 380  # na gaveta: mais estreito
    cx.set_size_request(larg, -1)
    (cx.add_css_class if compacto else cx.remove_css_class)("compacto")
    cx.set_margin_start(int(max(12, min(_larg_tela() - larg - 12, xc - larg / 2))))

    class _Pop:
        def popdown(self_):
            c._esconde_suave(win)
    pop = _Pop()

    def sep():
        s = Gtk.Box()
        s.add_css_class("ma-sep")
        cx.append(s)

    def item(ic, txt, cb, perigo=False, dica=None, segurar=None):
        b = Gtk.Button()
        b.add_css_class("ma-item")
        if perigo:
            b.add_css_class("perigo")
        h = Gtk.Box(spacing=18)
        h.append(icone(ic))
        h.append(rotulo(txt, "ma-k", xalign=0, hexpand=True))
        if dica:
            h.append(rotulo(dica, "ma-dica"))
        b.set_child(h)
        b.connect("clicked", lambda *_: (pop.popdown(), GLib.timeout_add(80, lambda: (cb(), False)[1])))
        if segurar:
            lp = Gtk.GestureLongPress()
            lp.connect("pressed", lambda g, *_: (g.set_state(Gtk.EventSequenceState.CLAIMED), pop.popdown(),
                                                 segurar()))
            b.add_controller(lp)
            dr = Gtk.GestureClick(button=3)
            dr.connect("pressed", lambda *_: (pop.popdown(), segurar()))
            b.add_controller(dr)
        cx.append(b)
        return b
    tem = False
    # mini player (app que esta tocando)
    if c._ident_tocando() == ident:
        pl = Gtk.Box(spacing=10)
        pl.add_css_class("ma-player")
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, valign=Gtk.Align.CENTER)
        txt = c.barra_faixa.get_text() if hasattr(c, "barra_faixa") else ""
        faixa, _, art = txt.partition(" — ")
        mc = (8, 10) if compacto else (18, 22)  # menu estreito: o player nao pode alargar o menu
        v.append(rotulo(faixa or app.nome, "ma-t", xalign=0, ellipsize=Pango.EllipsizeMode.END, max_width_chars=mc[0]))
        v.append(rotulo(art or app.nome, "ma-s", xalign=0, ellipsize=Pango.EllipsizeMode.END, max_width_chars=mc[1]))
        pl.append(v)
        for ic, m in (("skip_previous", "Previous"), ("play_arrow", "PlayPause"), ("skip_next", "Next")):
            pl.append(rapida_ui.bt_redondo(ic, lambda m=m: c.mpris.chama(m), "pequeno"))
        cx.append(pl)
        sep()
    # atalhos do app
    if ident == "ytmusic":
        item("search", "Pesquisar música", c.abre_busca)
        tem = True
    if ident == "cameras":
        import frigate_cam
        for n in frigate_cam.Cameras.nomes[:5]:
            item("videocam", frigate_cam.Cameras.nome(n), lambda n=n: c.abrir_camera(n))
            tem = True
    if tem:
        sep()
    if c.pode_dividir(ident) and not app.atalho:
        item("fullscreen", "Tela cheia", lambda: c.abrir(ident))
        (n1, i1), (n2, i2) = _metades()
        item(i1, n1, lambda: c.abrir_na_metade(ident, "cima"))
        item(i2, n2, lambda: c.abrir_na_metade(ident, "baixo"))
        sep()
    elif not app.atalho and ident not in M.PAGINAS:  # nao divide: as metades aparecem apagadas
        item("fullscreen", "Tela cheia", lambda: c.abrir(ident))
        (n1, i1), (n2, i2) = _metades()
        item(i1, n1, lambda: None, dica="não divide").set_sensitive(False)
        item(i2, n2, lambda: None, dica="não divide").set_sensitive(False)
        sep()
    for ic, txt, cb in (extras or []):  # ex.: gaveta > pasta > "Tirar da pasta"
        item(ic, txt, cb)
    if extras:
        sep()
    b = c.barra_nova
    if sem_fixar:  # app no painel "+N": fixa arrastando para a barra
        pass
    elif b.fixado(ident):
        item("push_pin", "Desafixar da barra", lambda: b.fixa(ident, False))
    else:
        item("push_pin", "Fixar na barra", lambda: b.fixa(ident, True))
    item("info", "Informações do app", lambda: c.appinfo.mostra(ident))
    if ident in b.abertos():
        item("close", "Fechar", lambda: fechar(c, ident), True, "segure: forçar",
             segurar=lambda: fechar(c, ident, True) if rx_de(c, ident) else None)
    if compacto and junto and yt is not None:
        # na gaveta: logo abaixo do app (ou logo acima, se nao couber embaixo), como a pasta
        cx.set_margin_top(0)  # a medida inclui a margem (a da vez anterior somava)
        cx.set_margin_bottom(0)
        alt = cx.measure(Gtk.Orientation.VERTICAL, larg)[1]
        H = (raiz.get_height() if raiz is not None else 0) or 1200
        y = yt + w.get_height() - 6
        if acima and yt - alt - 4 >= 8:  # painel "+N": em cima do app, sem cobrir ele
            y = yt - alt - 4
        elif y + alt > H - 8:
            y = yt - alt + 6
        cx.set_valign(Gtk.Align.START)
        cx.set_margin_bottom(0)
        cx.set_margin_top(int(max(8, y)))
    else:
        cx.set_valign(Gtk.Align.END)
        cx.set_margin_top(0)
        cx.set_margin_bottom(8)
    c._mostra_suave(win)


# ------------------------------------------------------------------ pagina
class PaginaInfo:
    def __init__(self, central):
        self.c = central
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        self.raiz = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, hexpand=True)
        self.ident = None
        self._job = None
        self.raiz.connect("unmap", lambda *_: self._para())

    def _para(self):
        if self._job:
            GLib.source_remove(self._job)
            self._job = None

    def nav_embutido(self, sim):
        self._embutido = sim
        if getattr(self, "topo", None) is not None:
            self.topo.set_visible(not sim)

    def mostra(self, ident):
        self.ident = ident
        self._monta()
        self.c.abrir("appinfo")

    def _monta(self):
        c, ident = self.c, self.ident
        app = c.cat.apps.get(ident)
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        cx.add_css_class("ai-raiz")
        self.raiz.set_child(cx)
        topo = Gtk.Box(spacing=14)
        topo.append(rapida_ui.bt_redondo("arrow_back", c.inicio, "pequeno"))
        topo.append(rotulo("Informações do app", "ai-titulo", xalign=0))
        cx.append(topo)
        self.topo = topo
        topo.set_visible(not getattr(self, "_embutido", False))
        self.pk = None
        # cabecalho
        cab = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        cab.add_css_class("ai-cartao")
        h = Gtk.Box(spacing=20)
        h.append(rapida_ui.circulo_app(app, 96, 52))
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER)
        v.append(rotulo(app.nome if app else ident, "ai-nome", xalign=0))
        self.lbl_pkg = rotulo("…", "ai-sub", xalign=0)
        self.lbl_aberto = rotulo("", "ai-sub", xalign=0)
        v.append(self.lbl_pkg)
        v.append(self.lbl_aberto)
        h.append(v)
        cab.append(h)
        bts = Gtk.Box(spacing=12, homogeneous=True)

        def bt(ic, nome, cb, perigo=False):
            b = Gtk.Button()
            b.add_css_class("ai-bt")
            if perigo:
                b.add_css_class("perigo")
            vv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            vv.append(icone(ic))
            vv.append(Gtk.Label(label=nome))
            b.set_child(vv)
            b.connect("clicked", lambda *_: cb())
            bts.append(b)
            return b
        bt("open_in_new", "Abrir", lambda: c.abrir(ident))
        self.bt_forcar = bt("block", "Forçar parada", lambda: (fechar(c, ident, True), self._atualiza()), True)
        self.bt_desinst = bt("delete", "Desinstalar", lambda: c.desinstalar(ident), True)
        cab.append(bts)
        cx.append(cab)
        # uso
        uso = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        uso.add_css_class("ai-cartao")
        uso.append(rotulo("USO AGORA", "ai-rot", xalign=0, margin_bottom=6))
        self.v_mem = self._linha(uso, "Memória")
        import sistema_ui
        self.bar_mem = sistema_ui.Barra("#6CCBFF", 6)
        lb = Gtk.Box(spacing=12, margin_bottom=8)
        lb.append(self.bar_mem)
        self.lbl_mem_pct = rotulo("", "ai-v")
        lb.append(self.lbl_mem_pct)
        uso.append(lb)
        self.v_cpu = self._linha(uso, "CPU")
        self.v_disco = self._linha(uso, "Espaço em disco", ultima=True)
        cx.append(uso)
        # comportamento
        cp = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        cp.add_css_class("ai-cartao")
        cp.append(rotulo("COMPORTAMENTO", "ai-rot", xalign=0, margin_bottom=6))
        cf = conf()
        sw = self._linha_sw(cp, "Fixado na barra", None, c.barra_nova.fixado(ident),
                            lambda v: c.barra_nova.fixa(ident, v))
        externo = bool(rx_de(c, ident)) and ident not in M.PAGINAS
        if externo:
            self._linha_sw(cp, "Abrir ao ligar a caixinha", "Fica pronto para tocar (ex.: pelo agente de voz)",
                           ident in cf.get("autostart", []), lambda v: self._lista("autostart", v))
        if app and c.pode_dividir(ident) and not app.atalho:
            l = Gtk.Box(spacing=10)
            l.add_css_class("ai-linha")
            l.append(rotulo("Como abrir", "ai-k", xalign=0, hexpand=True))
            dd = Gtk.DropDown.new_from_strings(["Tela cheia", _metades()[0][0], _metades()[1][0]])
            dd.add_css_class("ai-dd")
            modos = ["cheia", "cima", "baixo"]
            dd.set_selected(modos.index((cf.get("como_abrir") or {}).get(ident, "cheia")))
            dd.connect("notify::selected", lambda d, *_: self._como(modos[d.get_selected()]))
            l.append(dd)
            cp.append(l)
        if externo and ident not in M.NUNCA_DIVIDE:
            self._linha_sw(cp, "Pode usar a tela dividida", None, ident not in cf.get("sem_divisao", []),
                           lambda v: self._lista("sem_divisao", not v), ultima=True)
        del sw
        cx.append(cp)
        # sobre
        sb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        sb.add_css_class("ai-cartao")
        sb.append(rotulo("SOBRE", "ai-rot", xalign=0, margin_bottom=6))
        self.v_pacote = self._linha(sb, "Pacote")
        self.v_inst = self._linha(sb, "Instalado em")
        self.v_usado = self._linha(sb, "Usado por", ultima=True)
        self.v_usado.set_text(USADO_POR.get(ident, "—"))
        cx.append(sb)
        self._ticks = None
        threading.Thread(target=self._le_pacote, args=(ident,), daemon=True).start()
        self._atualiza()
        self._para()
        self._job = GLib.timeout_add_seconds(2, self._atualiza)

    def _linha(self, pai, k, ultima=False):
        l = Gtk.Box(spacing=10)
        if not ultima:
            l.add_css_class("ai-linha")
        else:
            l.set_margin_top(10)
        l.append(rotulo(k, "ai-k", xalign=0, hexpand=True))
        v = rotulo("", "ai-v", xalign=1, wrap=True, max_width_chars=40, justify=Gtk.Justification.RIGHT)
        l.append(v)
        pai.append(l)
        return v

    def _linha_sw(self, pai, k, sub, ativo, cb, ultima=False):
        l = Gtk.Box(spacing=10)
        if not ultima:
            l.add_css_class("ai-linha")
        else:
            l.set_margin_top(10)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        v.append(rotulo(k, "ai-k", xalign=0))
        if sub:
            v.append(rotulo(sub, "ai-v", xalign=0))
        l.append(v)
        sw = Gtk.Switch(active=ativo, valign=Gtk.Align.CENTER)
        sw.connect("state-set", lambda _s, x: (cb(x), False)[1])
        l.append(sw)
        pai.append(l)
        return sw

    def _lista(self, chave, sim):
        cf = conf()
        l = [i for i in cf.get(chave, []) if i != self.ident]
        if sim:
            l.append(self.ident)
        grava_conf(**{chave: l})
        if chave == "sem_divisao":
            self.c.cat._le()
            self.c.reconstroi_grades()

    def _como(self, modo):
        cf = conf().get("como_abrir") or {}
        cf[self.ident] = modo
        grava_conf(como_abrir=cf)

    def _le_pacote(self, ident):
        try:
            pk = pacote(self.c, ident)
        except Exception as e:
            print("appinfo:", e, flush=True)
            pk = None

        def poe():
            if ident != self.ident:
                return False
            self.pk = pk
            app = self.c.cat.apps.get(ident)
            if pk:
                self.lbl_pkg.set_text(f"{pk['nome']}" + (f" · versão {pk['versao']}" if pk["versao"] else ""))
                self.v_pacote.set_text(f"{pk['nome']} ({pk['tipo']})")
                self.v_disco.set_text(pk["tamanho"] or "—")
                if pk["instalado"]:
                    t = time.localtime(pk["instalado"])
                    self.v_inst.set_text(f"{t.tm_mday} {rapida_ui.MESES_C[t.tm_mon - 1]}. {t.tm_year}")
                else:
                    self.v_inst.set_text("—")
            else:
                parte = app and (app.pagina or app.atalho)
                self.lbl_pkg.set_text("atalho do início" if app and app.atalho else
                                      ("parte da central da caixinha" if parte else "—"))
                self.v_pacote.set_text("central da caixinha" if parte else "—")
                self.v_disco.set_text("—")
                self.v_inst.set_text("—")
            # apps da propria central nao saem: nem aparece o botao
            self.bt_desinst.set_visible(c_apagavel(self.c, ident))
            self.bt_desinst.get_child().get_last_child().set_text(
                "Remover do início" if app and app.atalho else "Desinstalar")
            return False
        GLib.idle_add(poe)

    def _atualiza(self):
        if self.ident is None:
            return False
        c, ident = self.c, self.ident
        rx = rx_de(c, ident)
        js = janelas(rx) if rx and ident not in M.PAGINAS else []
        aberto = bool(js) or ident in c.barra_nova.abertos()
        self.bt_forcar.set_sensitive(any(p > 0 for _i, p in js))
        if js:
            pids = arvore([p for _i, p in js if p > 0])  # pid 0 = janela de fora (KDE do CT 113)
            mem = mem_pss(pids)
            tot = 2 * 1024 ** 3
            try:
                tot = int(next(l for l in open("/proc/meminfo") if l.startswith("MemTotal")).split()[1]) * 1024
            except (OSError, StopIteration, ValueError):
                pass
            self.v_mem.set_text(f"{mem / 1024 ** 2:.0f} MB")
            self.bar_mem.poe(100 * mem / tot)
            self.lbl_mem_pct.set_text(f"{100 * mem / tot:.0f}% dos {tot / 1024 ** 3:.0f} GB da caixinha")
            tk, agora = cpu_ticks(pids), time.time()
            if self._ticks:
                dt = agora - self._ticks[1]
                pct = 100 * (tk - self._ticks[0]) / os.sysconf("SC_CLK_TCK") / dt / (os.cpu_count() or 1)
                self.v_cpu.set_text(f"{max(0, pct):.0f}%")
            self._ticks = (tk, agora)
            ini = inicio_proc(js[0][1]) if js[0][1] > 0 else None
            toc = " · tocando agora" if c._ident_tocando() == ident else ""
            self.lbl_aberto.set_text(f"● Aberto há {rapida_ui_dur(time.time() - ini)}{toc}" if ini else "● Aberto")
        else:
            self.v_mem.set_text("—")
            self.bar_mem.poe(0)
            self.lbl_mem_pct.set_text("")
            self.v_cpu.set_text("—")
            self.lbl_aberto.set_text("Aberto agora" if aberto else "Fechado")
        return True


def rapida_ui_dur(s):
    s = int(s)
    h, m = s // 3600, (s % 3600) // 60
    return f"{h} h {m} min" if h else f"{m} min"
