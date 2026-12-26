"""Programa GTK 4 como a loja do GNOME (cabecalho proprio, botoes em varias alturas). Anota onde cada botao esta e o que recebeu."""
import json, os, sys, time
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

SAI, botoes, visto = sys.argv[1], {}, {"n": 0, "cliques": [], "toques": []}


def monta(app):
    j = Adw.ApplicationWindow(application=app, title="Clique", default_width=600, default_height=640)
    t, h = Adw.ToolbarView(), Adw.HeaderBar()
    t.add_top_bar(h)

    def bt(nome, **k):
        b = Gtk.Button(label=nome, **k); b.connect("clicked", lambda *_: visto["cliques"].append(nome)); botoes[nome] = b
        return b
    h.pack_start(bt("volta")); h.pack_end(bt("busca"))
    cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=4)
    for i in range(6):
        l = Gtk.Box(spacing=8, homogeneous=True)
        for c in "ab":
            l.append(bt(f"{c}{i}"))
        cx.append(l)
    r = Gtk.ScrolledWindow(vexpand=True); r.set_child(cx); t.set_content(r); j.set_content(t)
    g = Gtk.GestureClick(propagation_phase=Gtk.PropagationPhase.CAPTURE, button=0)
    g.connect("pressed", lambda g, n, x, y: visto["toques"].append([round(x), round(y)])); j.add_controller(g)

    def diz():
        x, y = j.get_surface_transform(); o = {}
        for n, b in botoes.items():
            ok, r = b.compute_bounds(j)
            if ok:
                o[n] = [r.origin.x + x, r.origin.y + y, r.size.width, r.size.height]
        open(SAI + ".p", "w").write(json.dumps({**visto, "botoes": o, "w": j.get_width(), "h": j.get_height(), "sombra": [x, y], "ativa": j.is_active(), "max": j.is_maximized(), "t": time.time()})); os.replace(SAI + ".p", SAI)
        return True
    GLib.timeout_add(150, diz); j.present()


a = Adw.Application(application_id="cx.prova.Clique"); a.connect("activate", monta); a.run([])
