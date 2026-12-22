"""
navegador - qual navegador abre os links da caixinha (Ajustes > Apps > Apps padrao).

 - Os navegadores sao detectados: todo app instalado que diz abrir https.
 - Um so: abre nele, sem perguntar. Dois ou mais: pergunta na primeira vez e guarda. Instalou outro depois ou
   desinstalou o escolhido: pergunta de novo.
 - A escolha tambem vira o padrao do sistema (mimeapps.list), entao os links dos outros apps vao para o mesmo.
"""
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk  # noqa: E402

import ajustes_ui as A  # noqa: E402
import rapida_ui  # noqa: E402

TIPOS = ("x-scheme-handler/http", "x-scheme-handler/https", "text/html")


def lista(cat):
    # le o que cada app declara: Gio.AppInfo.get_all_for_type depende do mimeinfo.cache, que nem sempre existe
    ids = {(i.get_id() or "").removesuffix(".desktop") for i in Gio.AppInfo.get_all()
           if TIPOS[1] in (i.get_supported_types() or [])}
    return sorted((a for a in cat.apps.values() if a.id in ids and a.cmd), key=lambda a: a.nome.lower())


def atual(cat):
    """O app que abre os links agora, ou None quando falta escolher."""
    navs = lista(cat)
    if len(navs) < 2:
        return navs[0] if navs else None
    p = A.prefs()
    if {a.id for a in navs} - set(p["navegadores_vistos"]):
        return None
    return next((a for a in navs if a.id == p["navegador"]), None)


def define(cat, ident):
    A.poe(navegador=ident, navegadores_vistos=[a.id for a in lista(cat)])
    try:
        info = Gio.DesktopAppInfo.new(ident + ".desktop")
        for t in TIPOS:
            info.set_as_default_for_type(t)
    except (GLib.Error, TypeError) as e:
        print("navegador: padrao do sistema", repr(e), flush=True)


def comando(app, url):
    """Linha de comando com o link (o flatpak marca com @@u o lugar do endereco)."""
    return [x for x in app.cmd if x not in ("@@u", "@@U", "@@", "@@f", "@@F")] + [url]


def pergunta(central, escolhido):
    """Janela com os navegadores; escolhido(app) roda depois de guardar a escolha."""
    w = getattr(central, "_nav_win", None)
    if w is None:
        w = central._nav_win = central._janela_overlay("navegador-padrao", "casa-janela")
    cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, halign=Gtk.Align.CENTER,
                 valign=Gtk.Align.CENTER, width_request=520)
    cx.add_css_class("lm-dlg")
    for txt, classe in (("Qual navegador abre os links?", "lm-tit"),
                        ("Dá para trocar depois em Ajustes › Apps › Apps padrão", "lm-sub")):
        r = Gtk.Label(label=txt, xalign=0, wrap=True)
        r.add_css_class(classe)
        cx.append(r)

    def toca(a):
        define(central.cat, a.id)
        central._esconde_suave(w)
        escolhido(a)
    g = A.grupo(cx)
    for a in lista(central.cat):
        linha_app(g, a, lambda a=a: toca(a))
    nao = Gtk.Button(label="Agora não", halign=Gtk.Align.END)
    nao.add_css_class("lm-bt")
    nao.connect("clicked", lambda *_: central._esconde_suave(w))
    cx.append(nao)
    sobre = Gtk.Overlay()
    sobre.set_child(Gtk.Box(hexpand=True, vexpand=True))
    sobre.add_overlay(cx)
    w.set_child(sobre)
    central._mostra_suave(w)


def linha_app(g, a, cb, sub="", **k):
    """Linha com o icone do app (a mesma bola das outras linhas quando ele tem glifo)."""
    if a.glifo:
        return A.linha(g, a.nome, sub, a.glifo, a.cor or "#5b6b8c", cb=cb, **k)
    w, s = A.linha(g, a.nome, sub, cb=cb, **k)
    ic = rapida_ui.circulo_app(a, 44, 24)
    ic.set_hexpand(False)
    ic.set_halign(Gtk.Align.START)
    w.get_child().prepend(ic)
    return w, s
