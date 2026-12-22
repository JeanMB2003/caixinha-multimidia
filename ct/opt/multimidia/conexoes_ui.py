"""
App Conexoes: tudo de fora que a caixinha usa (Home Assistant, Frigate, MQTT, Proxmox, Music Assistant / MPD,
YouTube Music, App do PC, Sunshine, extensao "Tocar na Caixinha"). Lista com o estado de cada uma; tocando, os
dados dela (enderecos, tokens e senhas - visiveis), Testar e Salvar.

Cada conexao mora no arquivo dela (KEY=valor), que os modulos da central leem ao abrir: salvar grava o arquivo e
"Aplicar" reinicia a central (o multimidia-ui sobe de novo em 1 s).
"""
import os
import re
import threading
import time

from gi.repository import GLib, Gtk, Pango

import conexoes_dados
import rapida_ui
import tema
from conexoes_dados import (CONEXOES, DICA, IA_DIRETO, grava_valores, ia_endereco, le_env,  # noqa: F401
                            le_valores, testa)

CSS = """
.cx-raiz { padding: 22px 22px 18px 22px; }
.cx-titulo { font-size: 26px; font-weight: 600; color: white; }
.cx-grupo { background: alpha(white, 0.08); border-radius: 24px; }
button.cx-item, .cx-item { background: none; border: none; box-shadow: none; border-radius: 0; padding: 12px 18px;
                 color: white; border-bottom: 1px solid alpha(white, 0.07); }
button.cx-item:hover { background: alpha(white, 0.05); }
button.cx-item.ultimo, .cx-grupo > :last-child { border-bottom: none; }
.cx-ic { min-width: 44px; min-height: 44px; border-radius: 999px; }
.cx-ic .icone { font-size: 24px; color: white; }
.cx-nome { font-size: 17px; font-weight: 600; }
.cx-sub { font-size: 13px; color: alpha(white, 0.62); }
.cx-dot { min-width: 10px; min-height: 10px; border-radius: 999px; background: alpha(white, 0.25); }
.cx-dot.ok { background: #5DCAA5; }
.cx-dot.erro { background: #E24B4A; }
.cx-rot { font-size: 13px; color: alpha(white, 0.7); margin: 0 4px; }
entry.cx-campo { background: alpha(white, 0.08); color: white; border-radius: 14px; min-height: 46px;
                 border: 1px solid alpha(white, 0.10); font-size: 15px; padding: 0 14px; }
entry.cx-campo:focus-within { border-color: #6CCBFF; }
entry.cx-campo.mono { font-family: monospace; font-size: 13px; }
button.cx-bt { border-radius: 999px; min-height: 46px; padding: 0 24px; border: none; box-shadow: none;
               background: alpha(white, 0.10); color: white; font-size: 15px; font-weight: 600; }
button.cx-bt.forte { background: #6CCBFF; color: #0A2A4D; }
.cx-res { font-size: 14px; color: alpha(white, 0.8); }
.cx-res.ok { color: #5DCAA5; }
.cx-res.erro { color: #F09595; }
"""


# ---------------------------------------------------------------- pagina
class PaginaConexoes:
    def __init__(self, c):
        self.c = c
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        self.raiz = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=180,
                              hexpand=True, vexpand=True)
        self.dots, self.subs = {}, {}
        self.raiz.add_named(self._lista(), "lista")
        self.det = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.det.add_css_class("cx-raiz")
        self.raiz.add_named(self.det, "detalhe")
        self.atual = None
        self.raiz.connect("map", lambda *_: self.testa_todos())

    def _cab(self, titulo, volta):
        cab = Gtk.Box(spacing=14, margin_bottom=6)
        cab.append(rapida_ui.bt_redondo("arrow_back", volta, "pequeno"))
        cab.append(rapida_ui.rotulo(titulo, "cx-titulo", xalign=0, hexpand=True,
                                    ellipsize=Pango.EllipsizeMode.END))
        return cab

    def _icone(self, glifo, cor):
        b = Gtk.Box(valign=Gtk.Align.CENTER, halign=Gtk.Align.START)
        b.add_css_class("cx-ic")
        rapida_ui.cor_box(b, cor)
        i = rapida_ui.icone(glifo)
        i.set_hexpand(True)
        b.append(i)
        b.set_hexpand(False)
        return b

    def _resumo(self, cid, v):
        if cid == "ha":
            return v.get("HA_URL") or "sem endereço"
        if cid == "frigate":
            return v.get("FRIGATE_URL", "")
        if cid == "mqtt":
            return f'{v.get("MQTT_HOST")}:{v.get("MQTT_PORT")}'
        if cid == "proxmox":
            return v.get("PVE_URL") or "sem endereço"
        if cid == "musica":
            return f'{v.get("MA_URL")} · MPD {v.get("MPD_HOST")}:{v.get("MPD_PORT")}'
        if cid == "ytm":
            return v.get("YTM_URL", "")
        if cid == "pcs":
            l = conexoes_dados.pcs()
            return "Nenhum PC pareado" if not l else " · ".join(x[1] for x in l)
        if cid == "sunshine":
            return f'usuário {v.get("SUNSHINE_USUARIO")}'
        if cid == "ia":
            return re.sub(r"^\w+://", "", next(iter(v.values()), ""))
        if cid == "ponte":
            return "chave " + (v.get("CHAVE") or "—")
        return ""

    def _lista(self):
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        cx.add_css_class("cx-raiz")
        self.cab_lista = self._cab("Conexões", lambda: self.c.volta_de_sub())
        cx.append(self.cab_lista)
        g = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        g.add_css_class("cx-grupo")
        for n, (cid, nome, glifo, cor, arq, campos, _t) in enumerate(CONEXOES):
            if cid == "ia":  # daqui para baixo, o servidor ia-local num grupo so dele
                cx.append(g)
                cx.append(rapida_ui.rotulo("ia-local", "cx-rot", xalign=0, margin_top=6))
                g = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                g.add_css_class("cx-grupo")
            b = Gtk.Button()
            b.add_css_class("cx-item")
            if n == len(CONEXOES) - 1 or CONEXOES[n + 1][0] == "ia":
                b.add_css_class("ultimo")
            h = Gtk.Box(spacing=16)
            h.append(self._icone(glifo, cor))
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
            v.append(rapida_ui.rotulo(nome, "cx-nome", xalign=0, ellipsize=Pango.EllipsizeMode.END))
            s = rapida_ui.rotulo(self._resumo(cid, le_valores(cid, arq, campos)), "cx-sub", xalign=0,
                                 ellipsize=Pango.EllipsizeMode.END)
            v.append(s)
            h.append(v)
            d = Gtk.Box(valign=Gtk.Align.CENTER)
            d.add_css_class("cx-dot")
            h.append(d)
            b.set_child(h)
            b.connect("clicked", lambda _b, i=cid: self.abre(i))
            g.append(b)
            self.dots[cid], self.subs[cid] = d, s
        cx.append(g)
        return cx

    def _marca(self, cid, ok):
        d = self.dots.get(cid)
        if d is None:
            return
        d.remove_css_class("ok")
        d.remove_css_class("erro")
        if ok is not None:
            d.add_css_class("ok" if ok else "erro")

    def testa_todos(self):
        for cid, _n, _g, _c, arq, campos, teste in CONEXOES:
            self._marca(cid, None)
            self.subs[cid].set_text(self._resumo(cid, le_valores(cid, arq, campos)))
            v = le_valores(cid, arq, campos)

            def roda(cid=cid, teste=teste, v=v):
                ok, _txt = testa(teste, v)
                GLib.idle_add(lambda: (self._marca(cid, ok), False)[1])
            threading.Thread(target=roda, daemon=True).start()

    # -- detalhe: campos editaveis, Testar, Salvar
    def abre(self, cid):
        con = next(c for c in CONEXOES if c[0] == cid)
        self.atual = con
        _cid, nome, glifo, cor, arq, campos, teste = con
        M = rapida_ui.M
        M.limpa(self.det)
        self.cab_det = self._cab(nome, self.fecha_detalhe)
        self.cab_det.set_visible(not self.embutido)
        self.det.append(self.cab_det)
        self.entradas = {}
        if cid == "pcs":
            self._pcs()
            self.raiz.set_visible_child_name("detalhe")
            self._nav_avisa()
            return
        v = le_valores(cid, arq, campos)
        for k, rot, _pad in campos:
            self.det.append(rapida_ui.rotulo(rot, "cx-rot", xalign=0))
            e = Gtk.Entry(text=v.get(k, ""), hexpand=True)
            e.add_css_class("cx-campo")
            if "TOKEN" in k or k == "CHAVE":
                e.add_css_class("mono")
            self.det.append(e)
            self.entradas[k] = e
        if cid in DICA:
            self.det.append(rapida_ui.rotulo(DICA[cid], "cx-sub", xalign=0, wrap=True))
        self.det.append(rapida_ui.rotulo("Arquivo: " + arq, "cx-sub", xalign=0, ellipsize=Pango.EllipsizeMode.MIDDLE))
        bts = Gtk.Box(spacing=12, margin_top=8)
        t = Gtk.Button(label="Testar")
        t.add_css_class("cx-bt")
        t.connect("clicked", lambda *_: self._testa())
        bts.append(t)
        s = Gtk.Button(label="Salvar")
        s.add_css_class("cx-bt")
        s.add_css_class("forte")
        s.connect("clicked", lambda *_: self._salva())
        bts.append(s)
        self.bt_aplica = Gtk.Button(label="Aplicar agora", visible=False)
        self.bt_aplica.add_css_class("cx-bt")
        self.bt_aplica.connect("clicked", lambda *_: self._aplica())
        bts.append(self.bt_aplica)
        self.det.append(bts)
        self.res = rapida_ui.rotulo("", "cx-res", xalign=0, wrap=True)
        self.det.append(self.res)
        self.raiz.set_visible_child_name("detalhe")
        self._nav_avisa()
        self._testa()

    # -- App do PC: quem esta pareado, sem nada para digitar
    def _pcs(self):
        l = conexoes_dados.pcs()
        if l:
            g = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            g.add_css_class("cx-grupo")
            for h_, nome, desde, agora in l:
                h = Gtk.Box(spacing=16, margin_start=18, margin_end=18, margin_top=12, margin_bottom=12)
                h.append(self._icone("computer", "#185FA5"))
                v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
                v.append(rapida_ui.rotulo(nome, "cx-nome", xalign=0, ellipsize=Pango.EllipsizeMode.END))
                v.append(rapida_ui.rotulo("Conectado agora" if agora else
                                          "Pareado em " + time.strftime("%d/%m/%Y", time.localtime(desde)), "cx-sub", xalign=0))
                h.append(v)
                b = Gtk.Button(label="Remover", valign=Gtk.Align.CENTER)
                b.add_css_class("cx-bt")
                b.connect("clicked", lambda _b, h_=h_, nome=nome: rapida_ui.pergunta(
                    self.c, "computer", f"Remover {nome}?", "Ele deixa de controlar a caixinha. Para voltar, é só parear de novo.",
                    "Remover", lambda: self._tira_pc(h_)))
                h.append(b)
                g.append(h)
            self.det.append(g)
        self.det.append(rapida_ui.rotulo(
            "O app leva o teclado, o mouse e os textos do PC para a caixinha. Não há endereço nem porta para configurar aqui." if l else
            "Abra o app Caixinha no PC e escolha Procurar na rede. O código para parear aparece nesta tela.", "cx-sub", xalign=0, wrap=True))

    def _tira_pc(self, h):
        try:
            conexoes_dados.tira_pc(h)
        except (OSError, ValueError):
            self.c._aviso("Não consegui remover", 4, "error")
        self.abre("pcs")

    # -- dentro dos Ajustes (o cabecalho deles faz o voltar e mostra o titulo)
    embutido = False

    def nav_embutido(self, sim):
        self.embutido = sim
        self.cab_lista.set_visible(not sim)
        if getattr(self, "cab_det", None) is not None:
            self.cab_det.set_visible(not sim)
        if not sim and self.raiz.get_visible_child_name() == "detalhe":
            self.raiz.set_visible_child_name("lista")

    def nav_voltar(self):
        if self.raiz.get_visible_child_name() == "detalhe":
            self.fecha_detalhe()
            return True
        return False

    def nav_titulo(self):
        return self.atual[1] if self.raiz.get_visible_child_name() == "detalhe" and self.atual else "Conexões"

    def _nav_avisa(self):
        aj = getattr(self.c, "ajustes", None)
        if self.embutido and aj:
            aj._cabecalho()

    def fecha_detalhe(self):
        self.raiz.set_visible_child_name("lista")
        self._nav_avisa()
        self.testa_todos()

    def _valores(self):
        return {k: e.get_text().strip() for k, e in self.entradas.items()}

    def _mostra(self, ok, txt):
        self.res.set_text(txt)
        for c in ("ok", "erro"):
            self.res.remove_css_class(c)
        if ok is not None:
            self.res.add_css_class("ok" if ok else "erro")
        return False

    def _testa(self):
        cid, teste, v = self.atual[0], self.atual[6], self._valores()
        self._mostra(None, "Testando…")

        def roda():
            ok, txt = testa(teste, v)
            GLib.idle_add(lambda: (self._mostra(ok, txt), self._marca(cid, ok), False)[2])
        threading.Thread(target=roda, daemon=True).start()

    def _salva(self):
        cid, arq = self.atual[0], self.atual[4]
        try:
            grava_valores(cid, arq, self._valores())
        except OSError as e:
            self._mostra(False, f"Não consegui salvar: {e}")
            return
        self.subs[cid].set_text(self._resumo(cid, self._valores()))
        if cid == "ia":  # lidos na hora do uso: nada para reiniciar
            self._mostra(True, "Salvo. A caixinha já usa o endereço novo." if cid in IA_DIRETO else
                         "Salvo aqui. Falta mudar também no Home Assistant.")
            return
        self._mostra(True, "Salvo. Toque em “Aplicar agora” para a caixinha usar os dados novos.")
        self.bt_aplica.set_visible(True)

    def _aplica(self):
        cid = self.atual[0]
        # o resto e lido pela central ao abrir: ela reinicia (o multimidia-ui sobe de novo em 1 s)
        self._mostra(None, "Reiniciando a caixinha…")
        GLib.timeout_add(400, lambda: os._exit(0))
