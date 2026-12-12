"""
Lixeira (arrastar um app do inicio ate a bolinha vermelha no alto) e a confirmacao de desinstalar.

 - Apps .deb: /usr/local/sbin/multimidia-desinstala <id do .desktop> (via sudo; ele confere tudo de novo).
 - Apps Flatpak do usuario: flatpak uninstall --user.
 - Atalhos do inicio (botao do Casa / link): so saem do inicio.
 - Apps da propria central (Radio, YT Music, Casa, Cameras...): nao saem.
"""
import subprocess
import threading

from gi.repository import GLib, Gtk

import apps_central
import tema

AJUDANTE = "/usr/local/sbin/multimidia-desinstala"

CSS = """
.lx-fundo { background: alpha(black, 0.5); }
.lx-zona { padding-top: 40px; padding-bottom: 40px;
           background-image: linear-gradient(to bottom, alpha(black, 0.92), alpha(black, 0.85) 75%, transparent); }
.lx-bola { background: #d6453d; border-radius: 999px; min-width: 112px; min-height: 112px;
           box-shadow: 0 8px 26px alpha(black, 0.5); transition: all 150ms ease; }
.lx-bola .icone { font-size: 54px; color: white; }
.lx-zona.perto .lx-bola { background: #ff5a4f; min-width: 136px; min-height: 136px;
                          box-shadow: 0 0 0 6px alpha(white, 0.5), 0 10px 30px alpha(black, 0.6); }
.lx-txt { font-size: 17px; font-weight: 600; color: white; margin-top: 14px; padding: 6px 16px;
          border-radius: 999px; background: alpha(black, 0.45); }
.lx-dlg { background: alpha(#0a1d58, 0.98); border-radius: 26px; padding: 26px; border: 1px solid alpha(white, 0.12);
          box-shadow: 0 14px 44px alpha(black, 0.6); }
.lx-t { font-size: 24px; font-weight: 600; }
.lx-s { font-size: 15px; color: alpha(white, 0.8); }
button.lx-bt { border-radius: 999px; padding: 14px; border: none; box-shadow: none; background: alpha(white, 0.14);
               color: white; font-size: 17px; font-weight: 600; }
button.lx-bt.vermelho { background: #e53935; }
"""

ZONA = 230  # altura (px, do alto da tela) onde soltar o app cai na lixeira


def icone(nome):
    l = Gtk.Label(label=nome)
    l.add_css_class("icone")
    return l


def _janela(c):
    if hasattr(c, "_lx_win"):
        return c._lx_win
    tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
    w = c._janela_overlay("lixeira", "casa-janela")
    from gi.repository import Gtk4LayerShell as LS
    z = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.FILL, valign=Gtk.Align.START,
                height_request=ZONA)
    z.add_css_class("lx-zona")
    b = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
    b.add_css_class("lx-bola")
    i = icone("delete")
    i.set_hexpand(True)
    b.append(i)
    z.append(b)
    t = Gtk.Label(label="Solte aqui para desinstalar", halign=Gtk.Align.CENTER)
    t.add_css_class("lx-txt")
    z.append(t)
    fundo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
    fundo.add_css_class("lx-fundo")  # escurece a tela toda: a lixeira fica limpa por cima
    fundo.append(z)
    w.set_child(fundo)
    w._zona = z
    c._lx_win = w
    return w


def mostra(c, sim):
    w = _janela(c)
    if sim:
        w._zona.remove_css_class("perto")
        c._mostra_suave(w)
        sup = w.get_surface()
        if sup:  # nao rouba o dedo que esta arrastando
            import cairo
            sup.set_input_region(cairo.Region())
        GLib.idle_add(lambda: (w.get_surface() and w.get_surface().set_input_region(
            __import__("cairo").Region()), False)[1])
    else:
        c._esconde_suave(w)


def perto(c, sim):
    w = _janela(c)
    (w._zona.add_css_class if sim else w._zona.remove_css_class)("perto")


# ------------------------------------------------------------------ confirmacao
def _dialogo(c):
    if hasattr(c, "_lx_dlg"):
        return c._lx_dlg
    tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
    w = c._janela_overlay("desinstalar", "casa-janela")
    sobre = Gtk.Overlay()
    fundo = Gtk.Box(hexpand=True, vexpand=True)
    fundo.add_css_class("fundo-pin")
    g = Gtk.GestureClick()
    g.connect("released", lambda *_: c._esconde_suave(w))
    fundo.add_controller(g)
    sobre.set_child(fundo)
    d = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER,
                width_request=600)
    d.add_css_class("lx-dlg")
    d.add_controller(Gtk.GestureClick())
    w._circ = Gtk.Box(halign=Gtk.Align.CENTER)
    d.append(w._circ)
    w._t = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
    w._t.add_css_class("lx-t")
    w._s = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
    w._s.add_css_class("lx-s")
    d.append(w._t)
    d.append(w._s)
    bts = Gtk.Box(spacing=14, homogeneous=True, margin_top=6)
    w._cancela = Gtk.Button(label="Cancelar")
    w._cancela.add_css_class("lx-bt")
    w._cancela.connect("clicked", lambda *_: c._esconde_suave(w))
    bts.append(w._cancela)
    w._ok = Gtk.Button()
    w._ok.add_css_class("lx-bt")
    w._ok.add_css_class("vermelho")
    w._ok.connect("clicked", lambda *_: (c._esconde_suave(w), w._acao and w._acao()))
    bts.append(w._ok)
    d.append(bts)
    sobre.add_overlay(d)
    w.set_child(sobre)
    c._lx_dlg = w
    return w


def confirma(c, ident, depois=None):
    import appinfo_ui
    import rapida_ui
    app = c.cat.apps.get(ident)
    if app is None:
        return
    w = _dialogo(c)
    ch = w._circ.get_first_child()
    if ch:
        w._circ.remove(ch)
    w._circ.append(rapida_ui.circulo_app(app, 84, 46))
    w._ok.set_visible(True)
    w._cancela.set_label("Cancelar")
    if app.atalho:
        w._t.set_text(f"Remover “{app.nome}” do início?")
        w._s.set_text("O atalho sai do início; o aparelho / site continua no Casa e nos Links.")
        w._ok.set_label("Remover")

        def acao():
            apps_central.atalho_tira(ident)
            c.cat._le()
            c.reconstroi_grades()
            c._aviso(f"“{app.nome}” saiu do início", 2, "delete")
            depois and depois()
        w._acao = acao
    elif ident in c.PAGINAS_SPLIT or ident in appinfo_ui.PACOTE_INTERNO or app.pagina or not app.cmd:
        w._t.set_text(f"{app.nome} faz parte da central")
        w._s.set_text("Os apps da própria caixinha não podem ser desinstalados.")
        w._ok.set_visible(False)
        w._cancela.set_label("Entendi")
        w._acao = None
    else:
        w._t.set_text(f"Desinstalar o {app.nome}?")
        w._s.set_text("O app sai da caixinha. Dá para instalar de novo pela Loja.")
        w._ok.set_label("Desinstalar")
        w._acao = lambda: _desinstala(c, ident, app.nome, depois)
    c._mostra_suave(w)


def _desinstala(c, ident, nome, depois):
    import appinfo_ui
    c._aviso(f"Desinstalando {nome}…", 3, "delete")

    def faz():
        try:
            pk = appinfo_ui.pacote(c, ident)
            if pk is None:
                raise RuntimeError("pacote não encontrado")
            if pk.get("flatpak"):
                cmd = ["flatpak", "uninstall", "--user", "-y", "--noninteractive", pk["desktop"]]
            else:
                cmd = ["sudo", "-n", AJUDANTE, pk["desktop"]]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if r.returncode != 0:
                raise RuntimeError((r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip()
                                   else f"código {r.returncode}")
            ok = True
            msg = f"{nome} foi desinstalado"
        except Exception as e:
            ok = False
            msg = f"Não deu para desinstalar: {e}"[:90]

        def fim():
            c._aviso(msg, 3.5, "check_circle" if ok else "error_outline")
            if ok:
                c.barra_nova.fixa(ident, False) if c.barra_nova.fixado(ident) else None
                if c.pilha.get_visible_child_name() == "appinfo":
                    c.inicio()
                depois and depois()
            return False
        GLib.idle_add(fim)
    threading.Thread(target=faz, daemon=True).start()
