"""
Painel "Casa" da central: o mesmo Stream Deck do app Casa do PC (e da telinha), em GTK.

 - grade 4 x 5 com paginas; player do HA fixado no topo (tira uma linha); botoes 1x1, 2x1 (largo), 2x2
 - toque = liga/desliga (ou cena/script/botao/fechadura/cortina); segurar lampada = cor/temperatura/brilho
 - lapis (editar: nome, tamanho, trocar aparelho, nome do HA), X (remover), alca (redimensionar),
   arrastar (mover; os outros andam como na tela de um celular), cadeado (trava tudo isso)
 - paginas: < 1 2 >, + nova, - remover (pede confirmacao), "Fixar media player"
 - estados em tempo real pelo WebSocket do HA (casa_ha.HA)
"""
import colorsys
import math
import threading
import time
from datetime import datetime

from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Pango
import tema  # noqa: E402

import casa_ha as ch

CSS = """
.casa-titulo { font-size: 30px; font-weight: 300; }
.casa-status { font-size: 14px; color: alpha(white, 0.7); }
.casa-ponto { font-size: 12px; color: #4cd07d; }
.casa-ponto.erro { color: #ff8a80; }
.casa-tile { border-radius: 18px; background: alpha(white, 0.10); color: white; }
.casa-tile.vazio { background: alpha(white, 0.05); }
.casa-tile.vazio .casa-icone { color: alpha(white, 0.45); }
.casa-tile.ligado { background: #6CCBFF; color: #0A2A4D; }
.casa-tile.arrastando { opacity: 0.55; }
.casa-tile.alvo { box-shadow: inset 0 0 0 3px white; }
.mdi { font-family: "Material Design Icons"; font-weight: normal; }
.casa-icone { font-size: 34px; }
.casa-icone.grande { font-size: 60px; }
.casa-icone.pequeno { font-size: 28px; }
.casa-nome { font-size: 15px; font-weight: 600; }
.casa-nome.grande { font-size: 19px; }
.casa-estado { font-size: 12px; opacity: 0.8; }
.casa-estado.grande { font-size: 15px; }
.casa-canto button { min-width: 30px; min-height: 30px; padding: 0; border-radius: 999px; background: none;
                     border: none; box-shadow: none; color: inherit; }
.casa-canto button:hover { background: alpha(black, 0.22); }
.casa-canto button.fechar:hover { background: #d6453d; color: white; }
.casa-canto .mdi { font-size: 17px; }
.casa-alca { font-size: 16px; opacity: 0.7; }
.casa-player { border-radius: 20px; background: alpha(#06143d, 0.60); color: white; padding: 10px 14px; }
.casa-capa { border-radius: 12px; background: alpha(white, 0.08); }
.casa-pl-nome { font-size: 13px; color: alpha(white, 0.6); }
.casa-pl-titulo { font-size: 19px; font-weight: 600; }
.casa-pl-artista { font-size: 14px; color: alpha(white, 0.7); }
.casa-pl-bt { min-width: 44px; min-height: 44px; border-radius: 999px; padding: 0; background: alpha(white, 0.12);
              border: none; box-shadow: none; color: white; }
.casa-pl-bt:hover { background: alpha(white, 0.22); }
.casa-pl-bt.play { background: #6CCBFF; color: #0A2A4D; }
.casa-pl-bt .mdi { font-size: 22px; }
.casa-tempo { font-size: 12px; color: alpha(white, 0.6); }
.casa-pager button { min-width: 40px; min-height: 36px; border-radius: 999px; padding: 0 10px; border: none;
                     box-shadow: none; background: alpha(white, 0.10); color: white; font-size: 15px; }
.casa-pager button:hover { background: alpha(white, 0.20); }
.casa-pager button.ativo { background: #6CCBFF; color: #0A2A4D; font-weight: 700; }
.casa-pager .mdi { font-size: 18px; }
.casa-atalho { background: alpha(#6CCBFF, 0.12); border: 2px solid #6CCBFF; border-radius: 16px; padding: 10px 14px; }
.casa-cam { background: black; padding: 0; }
.casa-grade-cel { background: alpha(white, 0.22); border-radius: 5px; }
.casa-passo { font-size: 30px; font-weight: 600; min-width: 50px; }
/* tela cheia: o HOME do Casa e uma copia exata do HOME da barra (mesmo lugar, tamanho e formato) */
.casa-pager.cheia { min-height: 50px; }
.casa-pager button.barra-home { border-radius: 14px; padding: 4px 22px; min-width: 64px; min-height: 0;
                                font-weight: 700; letter-spacing: 1px; background: alpha(white, 0.10); }
.casa-fundo { background: alpha(black, 0.55); }
.casa-popup { background: #0d2a74; border-radius: 26px; padding: 22px 24px; color: white;
              box-shadow: 0 10px 40px alpha(black, 0.6); }
.casa-popup-titulo { font-size: 22px; font-weight: 600; }
.casa-popup-sub { font-size: 14px; color: alpha(white, 0.65); }
.casa-campo { border-radius: 14px; background: alpha(white, 0.12); padding: 4px 12px; }
.casa-campo entry { background: none; border: none; box-shadow: none; color: white; font-size: 18px; }
.casa-res { border-radius: 12px; padding: 6px 10px; background: none; border: none; box-shadow: none; color: white; }
.casa-res.sel { background: alpha(white, 0.16); }
.casa-res .mdi { font-size: 24px; }
.casa-res-nome { font-size: 16px; font-weight: 600; }
.casa-res-sub { font-size: 12px; color: alpha(white, 0.6); }
.casa-pilula { border-radius: 999px; padding: 6px 16px; background: alpha(white, 0.12); border: none; box-shadow: none;
               color: white; font-size: 15px; }
.casa-pilula:hover { background: alpha(white, 0.22); }
.casa-pilula.ativo { background: #6CCBFF; color: #0A2A4D; font-weight: 600; }
.casa-pilula.perigo { background: #d6453d; }
.casa-flutuante { background: alpha(#0a1d58, 0.97); border-radius: 26px; border: 1px solid alpha(white, 0.08);
                  box-shadow: 0 12px 40px alpha(black, 0.55); }
.casa-fav { min-width: 38px; min-height: 38px; border-radius: 999px; padding: 0; border: 2px solid alpha(white, 0.35);
            box-shadow: none; }
"""

CLIMA_PT = {"clear-night": "Céu limpo", "cloudy": "Nublado", "fog": "Neblina", "hail": "Granizo",
            "lightning": "Raios", "lightning-rainy": "Tempestade", "partlycloudy": "Parcialmente nublado",
            "pouring": "Chuva forte", "rainy": "Chuva", "snowy": "Neve", "snowy-rainy": "Neve e chuva",
            "sunny": "Ensolarado", "windy": "Vento", "windy-variant": "Vento", "exceptional": "Tempo severo"}
CLIMA_ICONE = {"clear-night": "weather-night", "cloudy": "weather-cloudy", "fog": "weather-fog",
               "hail": "weather-hail", "lightning": "weather-lightning", "lightning-rainy": "weather-lightning-rainy",
               "partlycloudy": "weather-partly-cloudy", "pouring": "weather-pouring", "rainy": "weather-rainy",
               "snowy": "weather-snowy", "snowy-rainy": "weather-snowy-rainy", "sunny": "weather-sunny",
               "windy": "weather-windy", "windy-variant": "weather-windy-variant", "exceptional": "alert-circle"}
SEGURAR_MS = 450


def kelvin_rgb(kelvin):
    t = kelvin / 100
    r = 255 if t <= 66 else 329.698727446 * ((t - 60) ** -0.1332047592)
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * ((t - 60) ** -0.0755148492)
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    return tuple(int(max(0, min(255, v))) for v in (r, g, b))


def hs_rgb(h, s):
    return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h / 360, s / 100, 1))


def claro(rgb):
    r, g, b = rgb[:3]
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 > 0.6


def mdi_label(nome, *classes):
    l = Gtk.Label(label=ch.mdi(nome))
    l.add_css_class("mdi")
    for c in classes:
        l.add_css_class(c)
    return l


def bt_mdi(nome, cb, *classes):
    b = Gtk.Button()
    b.set_child(mdi_label(nome))
    for c in classes:
        b.add_css_class(c)
    b.connect("clicked", lambda *_: cb())
    return b


def pilula(texto, cb, *classes):
    b = Gtk.Button(label=texto)
    b.add_css_class("casa-pilula")
    for c in classes:
        b.add_css_class(c)
    b.connect("clicked", lambda *_: cb())
    return b


def limpa(w):
    c = w.get_first_child()
    while c:
        n = c.get_next_sibling()
        w.remove(c) if not isinstance(w, Gtk.Grid) else w.remove(c)
        c = n


def cor_fundo(widget, rgb):
    """Fundo com a cor do LED (provider proprio do widget)."""
    prov = getattr(widget, "_prov", None)
    if prov is None:
        prov = Gtk.CssProvider()
        widget.get_style_context().add_provider(prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        widget._prov = prov
    css = (f"* {{ background: rgb({rgb[0]},{rgb[1]},{rgb[2]}); color: {'#161616' if claro(rgb) else 'white'}; }}"
           if rgb else "")
    prov.load_from_data(css.encode())


def mp_tempo(st):
    """(segundos atuais, duracao) da musica; anda sozinho enquanto toca."""
    if not st:
        return None
    a = st["attributes"]
    dur, pos = a.get("media_duration"), a.get("media_position")
    if not dur or pos is None:
        return None
    if st["state"] == "playing" and a.get("media_position_updated_at"):
        try:
            pos += time.time() - datetime.fromisoformat(a["media_position_updated_at"]).timestamp()
        except ValueError:
            pass
    return max(0, min(pos, dur)), dur


def mmss(s):
    s = int(s)
    return f"{s // 60}:{s % 60:02d}"


class PaginaCasa:
    def __init__(self, app, retrato):
        self.app, self.retrato = app, retrato
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        self.orient = "retrato" if retrato else "paisagem"
        self.modo_grade = "flutuante"  # o painel comeca flutuante; tela cheia tem a grade dela
        self._cam_max()
        ch.define_grade(*ch.grade_salva(self.orient, self.modo_grade))  # colunas x linhas do botao Grade
        self.deck = ch.Deck()
        if ch.CAM_MAX:  # camera menor que a salva: os botoes sobem para perto dela (sem buracos), na mesma ordem
            self.deck.reflui()
            self.deck.overflow()
        self.pagina = 0
        self.tiles = {}       # entity_id -> [funcoes que redesenham o botao]
        self.capas = {}       # entity_picture -> Gdk.Texture
        self.popup = None
        self._luz = None
        self._seek_job = None
        self._monta()
        self.ha = ch.HA(lambda eids: GLib.idle_add(self._mudou, eids),
                        lambda txt: GLib.idle_add(self._status, txt))
        GLib.timeout_add_seconds(1, self._relogio_player)

    # ================================================================== montagem
    def _monta(self):
        self.raiz = Gtk.Overlay()
        m = 22 if self.retrato else 26
        corpo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=18, margin_bottom=14,
                        margin_start=m, margin_end=m)
        self.corpo, self._margem = corpo, m
        topo = Gtk.Box(spacing=14)
        t = Gtk.Label(label="Casa", xalign=0)
        t.add_css_class("casa-titulo")
        topo.append(t)
        st = Gtk.Box(spacing=6, valign=Gtk.Align.CENTER, margin_top=6)
        self.ponto = Gtk.Label(label="●")
        self.ponto.add_css_class("casa-ponto")
        self.status = Gtk.Label(label="Conectando ao Home Assistant…", xalign=0,
                                ellipsize=Pango.EllipsizeMode.END)
        self.status.add_css_class("casa-status")
        st.append(self.ponto)
        st.append(self.status)
        topo.append(st)
        topo.append(Gtk.Box(hexpand=True))
        # painel flutuante (como o do Bluetooth): tela cheia / fechar
        cantos = Gtk.Box(spacing=8)
        # tamanho da grade (colunas x linhas): so aparece com o painel destravado
        self.bt_grade = bt_mdi("view-grid-outline", self.abre_grade, "casa-pl-bt")
        cantos.append(self.bt_grade)
        self.bt_tela = bt_mdi("fullscreen", lambda: self.app.casa_alterna_tela(), "casa-pl-bt")
        cantos.append(self.bt_tela)
        cantos.append(bt_mdi("close", lambda: self.app.casa_fecha(), "casa-pl-bt"))
        topo.append(cantos)
        corpo.append(topo)
        self.topo = topo

        self.player_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        corpo.append(self.player_box)
        self.grade = Gtk.Grid(row_homogeneous=True, column_homogeneous=True, row_spacing=10, column_spacing=10,
                              vexpand=True, hexpand=True)
        # a grade mantem a proporcao das celulas (quase quadradas) em qualquer tamanho de painel
        self.quadro = Gtk.AspectFrame(obey_child=False, xalign=0.5, yalign=0.0, vexpand=True, hexpand=True)
        self.quadro.set_child(self.grade)
        corpo.append(self.quadro)
        import frigate_cam  # bolinha do mouse troca de pagina
        frigate_cam.rodinha(self.quadro, lambda d: self.vai(self.pagina + d))
        self.pager = Gtk.Box(spacing=8)
        self.pager.add_css_class("casa-pager")
        corpo.append(self.pager)
        self.raiz.set_child(corpo)

        self.fundo = Gtk.Box(hexpand=True, vexpand=True)
        self.fundo.add_css_class("casa-fundo")
        clique = Gtk.GestureClick()

        def fora(_g, _n, x, y):  # toque fora da janela fecha (dentro dela, nao)
            w = self.fundo.pick(x, y, 0)
            while w is not None:
                if w is getattr(self, "_janela_box", None):
                    return
                w = w.get_parent()
            self.fecha_popup()
        clique.connect("released", fora)
        self.fundo.add_controller(clique)
        self.fundo.set_visible(False)
        self.raiz.add_overlay(self.fundo)
        self.desenha()

    # ================================================================== HA -> tela
    def _status(self, txt):
        if txt:
            self.status.set_text(txt)
            self.ponto.add_css_class("erro")
        else:
            self.status.set_text("Home Assistant conectado")
            self.ponto.remove_css_class("erro")
        return False

    def _mudou(self, eids):
        try:  # atalhos do HA no inicio da central acompanham o estado (cor)
            import apps_central
            apps_central.pinta_atalhos_ha(None if eids is None else set(eids))
        except Exception as e:
            print("casa: atalhos:", e, flush=True)
        if eids is None:
            self.desenha()
            if self.popup == "busca":
                self._busca_atualiza()
        else:
            for eid in eids:
                for f in self.tiles.get(eid, ()):
                    f()
        return False

    def st(self, eid):
        return self.ha.estados.get(eid) if hasattr(self, "ha") else None

    def nome(self, slot, st):
        curto = self.ha.nomes_curtos.get(slot["entity_id"]) if hasattr(self, "ha") else None
        return (slot.get("name") or curto or (st["attributes"].get("friendly_name") if st else None)
                or slot["entity_id"]).strip()

    def travado(self):
        return bool(self.deck.cfg.get("deck_lock"))

    # ================================================================== desenho
    def desenha(self):
        self.tiles = {}
        self.pagina = max(0, min(self.pagina, len(self.deck.paginas) - 1))
        self._desenha_player()
        celula = 1.3 if self.retrato else 1.45  # largura/altura de cada botao (nao precisa ser quadrado)
        self.quadro.set_ratio(ch.COLS * celula / self.deck.rows())
        limpa(self.grade)
        for i, slot, w, h in self.deck.layout(self.pagina):
            r, c = divmod(i, ch.COLS)
            tile = self._tile(i, slot, w, h)
            self.grade.attach(tile, c, r, w, h)
        # linhas vazias tambem ocupam espaco (grade sempre do mesmo tamanho)
        self._desenha_pager()

    # ---------------------------------------------------------------- botao
    def _tile(self, i, slot, w, h):
        ov = Gtk.Overlay()
        base = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.FILL, halign=Gtk.Align.FILL,
                       hexpand=True, vexpand=True)
        base.add_css_class("casa-tile")
        ov.set_child(base)
        ov._indice, ov._slot = i, slot
        if not slot:
            base.add_css_class("vazio")
            if not self.travado():
                ic = mdi_label("plus", "casa-icone")
                ic.set_vexpand(True)
                base.append(ic)
            self._gestos(ov, base, i, None)
            return ov
        eid = slot["entity_id"]
        if ch.e_mp(slot):
            return self._tile_mp(ov, base, i, slot, w, h)
        if ch.e_cam(slot):
            return self._tile_cam(ov, base, i, slot)
        grande = h >= 2
        miolo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER, vexpand=True,
                        margin_start=8, margin_end=8)
        ic = mdi_label("help-circle-outline", "casa-icone")
        ic.add_css_class("grande" if grande else ("pequeno" if not self.retrato else "casa-icone"))
        nome = Gtk.Label(wrap=True, lines=2, ellipsize=Pango.EllipsizeMode.END, justify=Gtk.Justification.CENTER,
                         max_width_chars=14)
        nome.add_css_class("casa-nome")
        est = Gtk.Label(ellipsize=Pango.EllipsizeMode.END, max_width_chars=18)
        est.add_css_class("casa-estado")
        if grande:
            nome.add_css_class("grande")
            est.add_css_class("grande")
        for x in (ic, nome, est):
            miolo.append(x)
        base.append(miolo)

        def atualiza():
            st = self.st(eid)
            if eid.startswith("weather.") and st:
                a = st["attributes"]
                ic.set_text(ch.mdi(CLIMA_ICONE.get(st["state"], "weather-partly-cloudy")))
                temp = a.get("temperature")
                est.set_text((f"{temp}{a.get('temperature_unit', '°')} · " if temp is not None else "")
                             + CLIMA_PT.get(st["state"], st["state"]))
            else:
                ic.set_text(ch.mdi(ch.ha_icone(st) if st else "help-circle-outline"))
                est.set_text(ch.texto_estado(st))
            nome.set_text(self.nome(slot, st))
            led = ch.cor_led(st)
            if ch.ligado(st):
                base.add_css_class("ligado")
            else:
                base.remove_css_class("ligado")
            cor_fundo(base, led)
        atualiza()
        self.tiles.setdefault(eid, []).append(atualiza)
        self._cantos(ov, i, slot)
        self._gestos(ov, base, i, slot)
        return ov

    def _cantos(self, ov, i, slot, alca=True):
        if self.travado():
            return
        cantos = Gtk.Box(spacing=2, halign=Gtk.Align.END, valign=Gtk.Align.START, margin_top=4, margin_end=4)
        cantos.add_css_class("casa-canto")
        cantos.append(bt_mdi("pencil", lambda: self.abre_editar(i)))
        cantos.append(bt_mdi("close", lambda: self.remove(i), "fechar"))
        ov.add_overlay(cantos)
        if alca:
            a = mdi_label("resize-bottom-right", "casa-alca")
            a.set_halign(Gtk.Align.END)
            a.set_valign(Gtk.Align.END)
            a.set_margin_end(6)
            a.set_margin_bottom(4)
            g = Gtk.GestureDrag()
            g.connect("drag-end", lambda gg, dx, dy: self._redimensiona(ov, slot, dx, dy))
            a.add_controller(g)
            ov.add_overlay(a)

    # ---------------------------------------------------------------- media player na grade (2x1 / 4x1)
    def _tile_mp(self, ov, base, i, slot, w, h):
        eid = slot["entity_id"]
        conteudo, atualiza = self._player(eid, slot, compacto=w < 4)
        base.append(conteudo)
        self.tiles.setdefault(eid, []).append(atualiza)
        self._cantos(ov, i, slot)
        self._gestos(ov, base, i, slot, clicavel=False)
        return ov

    # ---------------------------------------------------------------- player (fixado ou na grade)
    def _player(self, eid, slot, compacto=False):
        # vexpand so dentro da grade: o player fixado nao pode puxar a altura que e dos botoes
        caixa = Gtk.Box(spacing=12, margin_start=10, margin_end=10, margin_top=8, margin_bottom=8,
                        vexpand=slot is not self.deck.cfg.get("player"))
        lado = 64 if compacto else 84
        capa = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.COVER)
        capa.add_css_class("casa-capa")
        quadro = Gtk.AspectFrame(ratio=1.0, obey_child=False, valign=Gtk.Align.CENTER, halign=Gtk.Align.START,
                                 hexpand=False, vexpand=False)
        quadro.set_size_request(lado, lado)
        quadro.set_child(capa)
        caixa.append(quadro)
        meio = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True, valign=Gtk.Align.CENTER)
        lnome = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        lnome.add_css_class("casa-pl-nome")
        ltit = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        ltit.add_css_class("casa-pl-titulo")
        lart = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        lart.add_css_class("casa-pl-artista")
        for x in (lnome, ltit, lart):
            meio.append(x)
        barra = Gtk.Box(spacing=8, margin_top=4)
        t1 = Gtk.Label(label="0:00")
        t1.add_css_class("casa-tempo")
        sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1)
        sc.set_draw_value(False)
        sc.set_hexpand(True)
        t2 = Gtk.Label(label="0:00")
        t2.add_css_class("casa-tempo")
        for x in (t1, sc, t2):
            barra.append(x)
        meio.append(barra)
        caixa.append(meio)
        if slot is self.deck.cfg.get("player"):  # tocar no player fixado (capa/textos): vai para o app que toca
            for w in (quadro, lnome, ltit, lart):
                clique = Gtk.GestureClick()
                clique.connect("released", lambda *_: (self.app.casa_fecha(), self.app.abrir_tocando()))
                w.add_controller(clique)
        ctl = Gtk.Box(spacing=8, valign=Gtk.Align.CENTER)
        partes = ("prev", "play", "next") if compacto else ("prev", "play", "stop", "next")
        botoes = {}
        for p in partes:
            nome_ic = {"prev": "skip-previous", "play": "play", "stop": "stop", "next": "skip-next"}[p]
            b = bt_mdi(nome_ic, lambda p=p: self.player_cmd(p, eid), "casa-pl-bt")
            if p == "play":
                b.add_css_class("play")
            botoes[p] = b
            ctl.append(b)
        caixa.append(ctl)
        estado = {"mexendo": False}

        def solta(_s, _scroll, valor):
            estado["mexendo"] = True
            if self._seek_job:
                GLib.source_remove(self._seek_job)
            self._seek_job = GLib.timeout_add(350, lambda: (self._seek(eid, valor), estado.update(mexendo=False),
                                                            setattr(self, "_seek_job", None), False)[3])
            return False
        sc.connect("change-value", solta)

        def atualiza():
            st = self.st(eid)
            a = st["attributes"] if st else {}
            lnome.set_text(self.nome(slot or {"entity_id": eid}, st))
            ltit.set_text(a.get("media_title") or ch.texto_estado(st))
            lart.set_text(a.get("media_artist") or a.get("media_album_name") or a.get("app_name") or "")
            botoes["play"].get_child().set_text(ch.mdi("pause" if st and st["state"] == "playing" else "play"))
            tempo = mp_tempo(st)
            barra.set_visible(bool(tempo) and st["state"] in ("playing", "paused"))
            if tempo and not estado["mexendo"]:
                sc.set_range(0, max(1, tempo[1]))
                sc.set_value(tempo[0])
                t1.set_text(mmss(tempo[0]))
                t2.set_text(mmss(tempo[1]))
            pic = a.get("entity_picture")
            if pic != getattr(capa, "_pic", None):
                capa._pic = pic
                self._capa(capa, pic)
        atualiza()
        caixa._atualiza = atualiza
        return caixa, atualiza

    def _capa(self, pic_widget, caminho):
        if not caminho:
            pic_widget.set_paintable(None)
            return
        if caminho in self.capas:
            pic_widget.set_paintable(self.capas[caminho])
            return

        def baixa():
            try:
                # reduz para o tamanho do quadro (a imagem original faria o cartao crescer)
                ld = GdkPixbuf.PixbufLoader()
                ld.write(self.ha.baixa(caminho))
                ld.close()
                pb = ld.get_pixbuf()
                lado = min(pb.get_width(), pb.get_height())
                pb = pb.new_subpixbuf((pb.get_width() - lado) // 2, (pb.get_height() - lado) // 2, lado, lado)
                pb = pb.scale_simple(168, 168, GdkPixbuf.InterpType.HYPER)
                tex = Gdk.Texture.new_for_pixbuf(pb)
                self.capas = {caminho: tex}  # so a ultima (nao acumula memoria)
                GLib.idle_add(lambda: (getattr(pic_widget, "_pic", None) == caminho and pic_widget.set_paintable(tex), False)[1])
            except Exception as e:
                print("casa: capa:", e, flush=True)
        threading.Thread(target=baixa, daemon=True).start()

    def _desenha_player(self):
        limpa(self.player_box)
        pl = self.deck.cfg.get("player")
        if not pl:
            self.player_box.set_visible(False)
            return
        self.player_box.set_visible(True)
        ov = Gtk.Overlay()
        caixa, atualiza = self._player(pl["entity_id"], pl)
        caixa.add_css_class("casa-player")
        ov.set_child(caixa)
        if not self.travado():
            cantos = Gtk.Box(spacing=2, halign=Gtk.Align.END, valign=Gtk.Align.START, margin_top=4, margin_end=6)
            cantos.add_css_class("casa-canto")
            cantos.append(bt_mdi("pencil", lambda: self.abre_busca(player=True)))
            cantos.append(bt_mdi("close", self.solta_player, "fechar"))
            ov.add_overlay(cantos)
        self.player_box.append(ov)
        self.tiles.setdefault(pl["entity_id"], []).append(atualiza)
        self._pl_atualiza = atualiza

    def _relogio_player(self):  # a barra de tempo anda sozinha enquanto toca
        for eid, fs in list(self.tiles.items()):
            if eid.startswith("media_player.") and self.st(eid) and self.st(eid)["state"] == "playing":
                for f in fs:
                    f()
        return True

    def _cam_max(self):
        """Casa flutuante deitado: a camera fica pequena (2 x 2) para os botoes caberem ao lado dela."""
        novo = (2, 2) if self.orient == "paisagem" and self.modo_grade == "flutuante" else None
        mudou = novo != ch.CAM_MAX
        ch.CAM_MAX = novo
        return mudou

    # ---------------------------------------------------------------- paginas
    def _aplica_grade(self, modo):
        """Flutuante e tela cheia tem cada um a sua grade: ao trocar, os botoes se recolocam na mesma ordem."""
        self.modo_grade = modo
        c, l = ch.grade_salva(self.orient, modo)
        mudou_cam = self._cam_max()
        if (c, l) != (ch.COLS, ch.ROWS) or mudou_cam:
            ch.define_grade(c, l)
            self.deck.reflui()
            self.deck.overflow()
            self.pagina = 0

    def modo_dividida(self, h):
        """Numa metade da tela dividida: colunas da grade da tela cheia; linhas = as que cabem na altura h
        (nunca mais que a grade escolhida). h=None: saiu da metade, volta a grade do painel flutuante."""
        if h is None:
            if getattr(self, "_em_metade", False):  # volta o deck de verdade (com as cameras) e a grade dele
                self._em_metade = False
                self.deck = self._deck_real
                ch.define_grade(*self._grade_antes)
                self._aplica_grade("flutuante")
                self.pagina = 0
            self.bt_grade.set_visible(not self.travado())
            self.desenha()
            return
        if not getattr(self, "_em_metade", False):
            self._em_metade = True
            self._deck_real, self._grade_antes, self._vista_cl = self.deck, (ch.COLS, ch.ROWS), None
        self.bt_grade.set_visible(False)
        c, lmax = ch.grade_salva(self.orient, "cheia")
        larg = 720 - 2 * self._margem
        if not self.retrato:  # deitada: colunas pela LARGURA real da metade (a barrinha muda), linhas pela altura -
            # o botao mantem o formato (antes eram as 8 colunas da tela cheia, esticadas)
            med = getattr(self.app, "lanc_pag_med", None)
            larg = ((med.get_width() if med is not None else 0) or 640) - 2 * self._margem
            c, lmax = max(2, min(8, int((larg + 10) // 150))), 8
        cel_h = ((larg - 10 * (c - 1)) / c) / (1.3 if self.retrato else 1.45)
        util = h - 18 - 14 - 56 - 52 - 24 - 10  # margens, titulo, paginas e espacos
        minimo = 2 if self.deck.cfg.get("player") else 1
        l = max(minimo, min(lmax, int((util + 10) // (cel_h + 10))))
        self.modo_grade = "dividida"
        if (c, l) != self._vista_cl:
            # vista da metade: copia do deck SEM as cameras (na metade elas ficam no app Cameras), so leitura -
            # o deck de verdade (tela cheia / flutuante) nao muda nada
            import copy
            self._vista_cl = (c, l)
            ch.define_grade(c, l)
            d = ch.Deck.__new__(ch.Deck)
            d.cfg = copy.deepcopy(self._deck_real.cfg)
            d.cfg["deck"] = [[s for s in p if s and not ch.e_cam(s)] for p in d.cfg["deck"]]
            d.cfg["deck_lock"] = True
            d.salva = lambda: None
            d.reflui()
            d.overflow()
            self.deck = d
            self.pagina = 0
            self.desenha()

    def modo_tela_cheia(self, cheia):
        """Tela cheia: a ultima linha (paginas) fica onde fica a 2a linha da barra de baixo (que some), com as
        mesmas margens (14 px dos lados, 8 px embaixo, 50 px de altura): o HOME nao sai do lugar ao trocar."""
        # a barra de baixo da central continua aparecendo na tela cheia: margens normais e sem HOME proprio;
        # so a grade muda (cada modo tem a sua)
        self._aplica_grade("cheia" if cheia else "flutuante")

    def _desenha_pager(self):
        limpa(self.pager)
        n = len(self.deck.paginas)
        cheia = False  # o HOME proprio so existia quando a tela cheia escondia a barra (nao esconde mais)
        if cheia:
            # tela cheia (sem a barra): o HOME fica exatamente no lugar do HOME da barra
            home = Gtk.Button(label="HOME")
            home.add_css_class("barra-home")
            home.connect("clicked", lambda *_: self.app.inicio())
            self.pager.append(home)
            self.pager.append(Gtk.Box(width_request=4))
        self.pager.append(bt_mdi("chevron-left", lambda: self.vai(self.pagina - 1)))
        for i in range(n):
            b = Gtk.Button(label=str(i + 1))
            if i == self.pagina:
                b.add_css_class("ativo")
            b.connect("clicked", lambda _b, i=i: self.vai(i))
            self.pager.append(b)
        self.pager.append(bt_mdi("chevron-right", lambda: self.vai(self.pagina + 1)))
        self.pager.append(Gtk.Box(hexpand=True))
        trava = self.travado()
        if not trava:
            if not self.deck.cfg.get("player"):
                b = Gtk.Button()
                cx = Gtk.Box(spacing=6)
                cx.append(mdi_label("music"))
                # em pe (720 px) o texto nao cabe junto do HOME e dos outros botoes: a linha passava da largura da
                # tela e empurrava tudo para fora -> so o icone (com dica)
                if not self.retrato:
                    cx.append(Gtk.Label(label="Fixar media player"))
                b.set_tooltip_text("Fixar media player")
                b.set_child(cx)
                b.connect("clicked", lambda *_: self.abre_busca(player=True))
                self.pager.append(b)
            self.pager.append(bt_mdi("plus", self.nova_pagina))
            self.pager.append(bt_mdi("minus", self.remove_pagina))
        self.bt_grade.set_visible(not trava and not getattr(self, "_em_metade", False))
        cad = bt_mdi("lock" if trava else "lock-open-variant", self.alterna_trava)
        cad.set_visible(not getattr(self, "_em_metade", False))  # na metade e so para usar (editar: tela cheia)
        if trava:
            cad.add_css_class("ativo")
        self.pager.append(cad)
        if cheia:  # a linha tem 50 px (como a barra): so o HOME ocupa a altura toda, o resto fica no meio
            c = self.pager.get_first_child()
            while c:
                if not c.has_css_class("barra-home"):
                    c.set_valign(Gtk.Align.CENTER)
                c = c.get_next_sibling()

    def vai(self, i):
        pags = self.deck.paginas
        i = max(0, min(i, len(pags) - 1))
        if i == self.pagina:
            return
        if len(pags) > 1 and not any(pags[self.pagina]):  # saindo de uma pagina vazia: ela some
            pags.pop(self.pagina)
            if i > self.pagina:
                i -= 1
            self.deck.overflow()
        self.pagina = i
        self.desenha()

    def nova_pagina(self):
        self.deck.paginas.append([None] * ch.N)
        self.deck.salva()
        self.pagina = len(self.deck.paginas) - 1
        self.desenha()

    def remove_pagina(self, confirmado=False):
        pags = self.deck.paginas
        n = sum(1 for s in pags[self.pagina] if s)
        if n and not confirmado:
            self.confirma(f"Remover a página {self.pagina + 1}?",
                          f"Os {n} botões desta página serão apagados da central (no Home Assistant nada muda)."
                          if n > 1 else "O botão desta página será apagado da central (no Home Assistant nada muda).",
                          "Remover página", lambda: self.remove_pagina(True))
            return
        self.fecha_popup()
        if len(pags) > 1:
            pags.pop(self.pagina)
        else:
            pags[0] = [None] * ch.N
        self.deck.overflow()
        self.deck.salva()
        self.pagina = min(self.pagina, len(pags) - 1)
        self.desenha()

    def alterna_trava(self):
        self.deck.cfg["deck_lock"] = not self.travado()
        self.deck.salva()
        self.desenha()

    def solta_player(self):
        self.deck.cfg["player"] = None
        self.deck.overflow()
        self.deck.salva()
        self.desenha()

    # ================================================================== toque / segurar / arrastar
    def _gestos(self, ov, base, i, slot, clicavel=True):
        g = Gtk.GestureDrag()
        g.set_button(0)
        estado = {}

        def comeca(_g, x, y):
            estado.update(movendo=False, segurou=False, x=x, y=y, job=None)
            if slot and clicavel and ch.tem_popup(self.st(slot["entity_id"])):
                estado["job"] = GLib.timeout_add(SEGURAR_MS, segura)

        def segura():
            estado["job"] = None
            estado["segurou"] = True
            self.abre_luz(slot)
            return False

        def mexe(_g, dx, dy):
            if estado.get("segurou") or not slot or self.travado():
                return
            if not estado["movendo"] and math.hypot(dx, dy) > 14:
                estado["movendo"] = True
                if estado["job"]:
                    GLib.source_remove(estado["job"])
                    estado["job"] = None
                base.add_css_class("arrastando")

        def termina(_g, dx, dy):
            if estado.get("job"):
                GLib.source_remove(estado["job"])
                estado["job"] = None
            if estado.get("movendo"):
                base.remove_css_class("arrastando")
                self._solta_em(ov, slot, estado["x"] + dx, estado["y"] + dy)
            elif not estado.get("segurou") and math.hypot(dx, dy) < 14:
                if not slot:
                    if not self.travado():
                        self.abre_busca(slot=i)
                elif clicavel:
                    self.toca(slot)

        g.connect("drag-begin", comeca)
        g.connect("drag-update", mexe)
        g.connect("drag-end", termina)
        base.add_controller(g)

    def _celula(self, ov, x, y):
        """Ponto (x, y) dentro do botao ov -> celula da grade."""
        r = ov.translate_coordinates(self.grade, x, y)
        if r is None:
            return None
        gx, gy = (r[1], r[2]) if len(r) == 3 else r
        cw = (self.grade.get_width() + 10) / ch.COLS
        chh = (self.grade.get_height() + 10) / self.deck.rows()
        c = int(max(0, min(ch.COLS - 1, gx // cw)))
        lin = int(max(0, min(self.deck.rows() - 1, gy // chh)))
        return lin * ch.COLS + c

    def _solta_em(self, ov, slot, x, y):
        alvo = self._celula(ov, x, y)
        if alvo is None:
            return
        pag = self.deck.paginas[self.pagina]
        j = self.deck.indice(self.pagina, slot)
        if j is None or alvo == j:
            return
        pag[j] = None
        self.deck.arrumar(self.pagina, [(slot, alvo)])
        self.deck.salva()
        self.desenha()

    def _redimensiona(self, ov, slot, dx, dy):
        """Alca do canto: o tamanho permitido mais perto do que foi puxado."""
        if self.travado() or not slot:
            return
        cw = (self.grade.get_width() + 10) / ch.COLS
        chh = (self.grade.get_height() + 10) / self.deck.rows()
        w0, h0 = ch.tam(slot)
        w = w0 + round(dx / cw)
        h = h0 + round(dy / chh)
        novo = min(ch.tamanhos(slot), key=lambda t: abs(t[0] - w) + abs(t[1] - h))
        self._muda_tam(slot, novo)

    def _muda_tam(self, slot, wh):
        j = self.deck.indice(self.pagina, slot)
        if j is None or tuple(wh) == ch.tam(slot):
            return
        ch.poe_tam(slot, wh)
        self.deck.arrumar(self.pagina, [(slot, j)])
        self.deck.salva()
        self.desenha()

    def remove(self, i):
        pags = self.deck.paginas
        pags[self.pagina][i] = None
        self.deck.salva()
        if len(pags) > 1 and not any(pags[self.pagina]):
            pags.pop(self.pagina)
            self.deck.overflow()
            self.pagina = min(self.pagina, len(pags) - 1)
        self.desenha()

    # ---------------------------------------------------------------- camera do Frigate (nao e do HA)
    def _tile_cam(self, ov, base, i, slot):
        import frigate_cam
        cam = slot["entity_id"].split(".", 1)[1]
        base.add_css_class("casa-cam")
        foto = frigate_cam.AoVivo(cam)  # video ao vivo (nao foto que "salta")
        foto.set_vexpand(True)
        foto.set_hexpand(True)
        base.append(foto)
        ov.add_overlay(frigate_cam.selo_ao_vivo("AO VIVO · " + cam))
        cantos = Gtk.Box(spacing=8, halign=Gtk.Align.END, valign=Gtk.Align.END, margin_end=10, margin_bottom=10)
        nomes = frigate_cam.Cameras.nomes or [cam]

        def troca():  # setas: a proxima camera do Frigate no mesmo botao
            k = (nomes.index(cam) + 1) % len(nomes) if cam in nomes else 0
            slot["entity_id"] = "frigate." + nomes[k]
            self.deck.salva()
            self.desenha()
        if len(nomes) > 1:
            cantos.append(bt_mdi("swap-horizontal", troca, "casa-pl-bt"))
        cantos.append(bt_mdi("fullscreen", lambda: self.app.abrir_camera(cam), "casa-pl-bt"))
        ov.add_overlay(cantos)
        self._gestos(ov, base, i, slot)
        return ov

    # ================================================================== acoes no HA (mesmas do app Casa)
    def toca(self, slot):
        eid = slot["entity_id"]
        if eid.startswith("frigate."):  # camera: abre o app Cameras nela
            self.app.abrir_camera(eid.split(".", 1)[1])
            return
        st = self.st(eid)
        antes = st["state"] if st else None
        dom = eid.split(".")[0]
        if st and dom in ch.LIGAVEIS and dom not in ("cover", "lock", "media_player", "climate"):
            self.ha.otimista(eid, state="off" if antes == "on" else "on")  # resposta imediata
            self._mudou({eid})
        if dom in ("scene", "script"):
            svc = f"{dom}/turn_on"
        elif dom in ("button", "input_button"):
            svc = f"{dom}/press"
        elif dom == "lock":
            svc = "lock/unlock" if antes == "locked" else "lock/lock"
        elif dom == "cover":
            svc = "cover/toggle"
        elif dom == "media_player":
            svc = "media_player/media_play_pause"
        elif dom in ch.LIGAVEIS:
            svc = "homeassistant/toggle"
        else:
            return  # sensores: so mostram o valor
        self.ha.servico(svc, {"entity_id": eid})

    def player_cmd(self, parte, eid):
        svc = {"prev": "media_previous_track", "play": "media_play_pause", "stop": "media_stop",
               "next": "media_next_track"}[parte]
        self.ha.servico(f"media_player/{svc}", {"entity_id": eid})

    def _seek(self, eid, seg):
        self.ha.servico("media_player/media_seek", {"entity_id": eid, "seek_position": round(seg, 1)})
        self.ha.otimista(eid, attributes={"media_position": seg,
                                          "media_position_updated_at": datetime.now().astimezone().isoformat()})

    # ================================================================== janelas (por cima da pagina)
    def _janela(self, titulo, largura=520, nome="janela"):
        self.fecha_popup()
        self.popup = nome
        j = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, halign=Gtk.Align.CENTER,
                    valign=Gtk.Align.CENTER, width_request=min(largura, 680 if self.retrato else largura))
        j.add_css_class("casa-popup")
        self._janela_box = j
        topo = Gtk.Box(spacing=8)
        t = Gtk.Label(label=titulo, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
        t.add_css_class("casa-popup-titulo")
        topo.append(t)
        fechar = bt_mdi("close", self.fecha_popup)
        fechar.add_css_class("casa-pl-bt")
        topo.append(fechar)
        j.append(topo)
        limpa(self.fundo)
        self.fundo.append(Gtk.Box(hexpand=True))
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        col.append(Gtk.Box(vexpand=True))
        col.append(j)
        col.append(Gtk.Box(vexpand=True))
        self.fundo.append(col)
        self.fundo.append(Gtk.Box(hexpand=True))
        self.fundo.set_visible(True)
        return j

    def fecha_popup(self):
        if self._luz and self._luz.get("job"):
            GLib.source_remove(self._luz["job"])
            self._luz_envia(True)
        self._luz = None
        self.popup = None
        self.fundo.set_visible(False)
        limpa(self.fundo)

    def confirma(self, titulo, texto, botao, acao):
        j = self._janela(titulo, 460, "confirma")
        l = Gtk.Label(label=texto, wrap=True, xalign=0, max_width_chars=40)
        l.add_css_class("casa-popup-sub")
        j.append(l)
        bts = Gtk.Box(spacing=8, halign=Gtk.Align.END, margin_top=6)
        bts.append(pilula("Cancelar", self.fecha_popup))
        bts.append(pilula(botao, acao, "perigo"))
        j.append(bts)

    # ---------------------------------------------------------------- adicionar botao / escolher player
    def abre_busca(self, slot=None, player=False):
        j = self._janela("Escolher media player" if player else "Adicionar botão", 560, "busca")
        campo = Gtk.Box(spacing=8)
        campo.add_css_class("casa-campo")
        campo.append(mdi_label("magnify", "casa-status"))
        self._b_entry = Gtk.Entry(hexpand=True, placeholder_text="Nome ou iniciais do aparelho")
        campo.append(self._b_entry)
        j.append(campo)
        self._b_lista = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        j.append(self._b_lista)
        self._b_msg = Gtk.Label(xalign=0)
        self._b_msg.add_css_class("casa-popup-sub")
        j.append(self._b_msg)
        dica = Gtk.Label(label="Digite o nome ou as iniciais · ↑ ↓ escolher · Enter adicionar · Esc fechar", xalign=0,
                         wrap=True)
        dica.add_css_class("casa-res-sub")
        j.append(dica)
        self._busca = {"slot": slot, "player": player, "res": [], "sel": 0}
        self._b_entry.connect("changed", lambda *_: self._busca_atualiza())
        teclas = Gtk.EventControllerKey()

        def tecla(_c, kv, _kc, _st):
            b = self._busca
            if kv == Gdk.KEY_Down:
                b["sel"] = min(b["sel"] + 1, max(0, len(b["res"]) - 1))
            elif kv == Gdk.KEY_Up:
                b["sel"] = max(b["sel"] - 1, 0)
            elif kv in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
                self._busca_escolhe(b["sel"])
                return True
            elif kv == Gdk.KEY_Escape:
                self.fecha_popup()
                return True
            else:
                return False
            self._busca_pinta()
            return True
        teclas.connect("key-pressed", tecla)
        self._b_entry.add_controller(teclas)
        self._busca_atualiza()
        self._b_entry.grab_focus()

    def _busca_atualiza(self):
        b = getattr(self, "_busca", None)
        if not b or self.popup != "busca":
            return
        q = self._b_entry.get_text()
        cands = []
        if not b["player"]:  # cameras do Frigate tambem viram botao (nao sao do HA, mas fazem parte da casa)
            import frigate_cam
            for cam in frigate_cam.Cameras.nomes:
                nome = f"Câmera {frigate_cam.Cameras.nome(cam)} (Frigate)"
                p = ch.busca_pontua(q, nome, "frigate." + cam) if q else 1
                if p:
                    st = {"entity_id": "frigate." + cam, "state": "ao vivo",
                          "attributes": {"friendly_name": nome, "icon": "mdi:cctv"}}
                    cands.append((-p - 100, -1, ch.sem_acento(nome), "frigate." + cam, nome, st))
        for eid, st in self.ha.estados.items():
            dom = eid.split(".")[0]
            if b["player"] and dom != "media_player":
                continue
            if not b["player"] and dom in ch.FORA_DA_BUSCA:
                continue
            nome = st["attributes"].get("friendly_name") or eid
            p = ch.busca_pontua(q, nome, eid)
            if p:
                pref = 1 if dom in ("light", "switch", "fan", "media_player", "scene", "script", "climate", "cover") else 0
                cands.append((-p, -pref, ch.sem_acento(nome), eid, nome, st))
        cands.sort(key=lambda c: c[:3])
        n = 6 if not self.retrato else 9
        b["res"] = [(eid, nome, st) for *_x, eid, nome, st in cands[:n]]
        b["sel"] = 0
        if not self.ha.estados:
            msg = "Carregando aparelhos do Home Assistant…" if self.ha.token else "Falta o token do Home Assistant."
        elif not b["res"]:
            msg = "Nada encontrado."
        else:
            msg = f"{len(cands)} resultado(s)" if len(cands) > n else ""
        self._b_msg.set_text(msg)
        self._busca_pinta()

    def _busca_pinta(self):
        b = self._busca
        limpa(self._b_lista)
        for j, (eid, nome, st) in enumerate(b["res"]):
            bt = Gtk.Button()
            bt.add_css_class("casa-res")
            if j == b["sel"]:
                bt.add_css_class("sel")
            linha = Gtk.Box(spacing=12)
            linha.append(mdi_label(ch.ha_icone(st)))
            tx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
            a = Gtk.Label(label=nome, xalign=0, ellipsize=Pango.EllipsizeMode.END)
            a.add_css_class("casa-res-nome")
            s = Gtk.Label(label=f"{eid}  ·  {ch.texto_estado(st)}", xalign=0, ellipsize=Pango.EllipsizeMode.END)
            s.add_css_class("casa-res-sub")
            tx.append(a)
            tx.append(s)
            linha.append(tx)
            bt.set_child(linha)
            bt.connect("clicked", lambda _b, j=j: self._busca_escolhe(j))
            self._b_lista.append(bt)

    def _busca_escolhe(self, j):
        b = self._busca
        if j >= len(b["res"]):
            return
        eid = b["res"][j][0]
        if b["player"]:
            self.deck.cfg["player"] = {"entity_id": eid}
            self.deck.overflow()
        else:
            pag = self.deck.paginas[self.pagina]
            antigo = pag[b["slot"]] if b["slot"] is not None else None
            novo = {"entity_id": eid}
            if antigo and antigo.get("tam"):  # trocar o aparelho mantem o tamanho
                novo["tam"] = antigo["tam"]
            if ch.tam(novo) not in ch.tamanhos(novo):
                ch.poe_tam(novo, ch.tamanhos(novo)[0])
            if b["slot"] is None:
                b["slot"] = self.deck.livre(self.pagina, *ch.tam(novo)) or 0
            pag[b["slot"]] = novo
            self.deck.arrumar(self.pagina, [(novo, b["slot"])])
        self.deck.salva()
        self.fecha_popup()
        self.desenha()

    # ---------------------------------------------------------------- tamanho da grade (destravado)
    def abre_grade(self):
        modo = self.modo_grade
        j = self._janela("Tamanho da grade · " + ("tela cheia" if modo == "cheia" else "flutuante"), 560, "grade")
        sub = Gtk.Label(label=("Só para o painel em tela cheia" if modo == "cheia" else "Só para o painel flutuante")
                        + " (o outro tem a grade dele). Tudo cabe numa página só, sem rolagem.", xalign=0, wrap=True)
        sub.add_css_class("casa-popup-sub")
        j.append(sub)
        mx, mn = ch.grade_max(self.orient, modo), ch.GRADE_MIN
        v = {"c": ch.COLS, "l": ch.ROWS}
        meio = Gtk.Box(spacing=26)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, valign=Gtk.Align.CENTER)
        prev = Gtk.Grid(row_spacing=4, column_spacing=4, row_homogeneous=True, column_homogeneous=True,
                        width_request=120, height_request=190, valign=Gtk.Align.CENTER)
        linhas_ui = {}

        def pinta():
            limpa(prev)
            for r in range(v["l"]):
                for c in range(v["c"]):
                    cel = Gtk.Box(hexpand=True, vexpand=True)
                    cel.add_css_class("casa-grade-cel")
                    prev.attach(cel, c, r, 1, 1)
            for k, (lbl, menos, mais, m) in linhas_ui.items():
                lbl.set_text(str(v[k]))
                menos.set_sensitive(v[k] > mn[0 if k == "c" else 1])
                mais.set_sensitive(v[k] < m)

        def muda(k, d):
            lim = (mx[0], mn[0]) if k == "c" else (mx[1], mn[1])
            v[k] = max(lim[1], min(lim[0], v[k] + d))
            pinta()
        for k, rot, m in (("c", "Colunas", mx[0]), ("l", "Linhas", mx[1])):
            lin = Gtk.Box(spacing=12)
            r = Gtk.Label(label=rot, xalign=0, width_chars=8)
            r.add_css_class("casa-res-nome")
            lin.append(r)
            menos = bt_mdi("minus", lambda k=k: muda(k, -1), "casa-pl-bt")
            lin.append(menos)
            lbl = Gtk.Label()
            lbl.add_css_class("casa-passo")
            lin.append(lbl)
            mais = bt_mdi("plus", lambda k=k: muda(k, 1), "casa-pl-bt")
            lin.append(mais)
            mxl = Gtk.Label(label=f"máx. {m}")
            mxl.add_css_class("casa-res-sub")
            lin.append(mxl)
            col.append(lin)
            linhas_ui[k] = (lbl, menos, mais, m)
        meio.append(col)
        meio.append(prev)
        j.append(meio)
        lim = Gtk.Label(xalign=0, wrap=True, use_markup=True, label=(
            "<b>Limites</b> (botão menor que isso esconde o nome/estado):\n"
            f"Em pé 9:16: até <b>{ch.grade_max('retrato', modo)[0]} colunas × {ch.grade_max('retrato', modo)[1]} linhas</b>\n"
            f"Deitada 16:9: até <b>{ch.grade_max('paisagem', modo)[0]} colunas × {ch.grade_max('paisagem', modo)[1]} linhas</b>\n"
            "Botões grandes que não couberem descem para a próxima página."))
        lim.add_css_class("casa-res-sub")
        j.append(lim)

        def padrao():
            v["c"], v["l"] = ch.GRADE_PADRAO[self.orient]
            pinta()

        def salvar():
            self.deck.cfg.setdefault("grade", {})[f"{self.orient}-{modo}"] = [v["c"], v["l"]]
            if (v["c"], v["l"]) != (ch.COLS, ch.ROWS):
                ch.define_grade(v["c"], v["l"])
                self.deck.reflui()
                self.deck.overflow()
            self.deck.salva()
            self.fecha_popup()
            self.pagina = 0
            self.desenha()
        bts = Gtk.Box(spacing=8, margin_top=6)
        p0 = ch.GRADE_PADRAO[self.orient]
        bts.append(pilula(f"Padrão ({p0[0]} × {p0[1]})", padrao))
        bts.append(Gtk.Box(hexpand=True))
        bts.append(pilula("Cancelar", self.fecha_popup))
        bts.append(pilula("Salvar", salvar, "ativo"))
        j.append(bts)
        pinta()

    # ---------------------------------------------------------------- editar botao
    def abre_editar(self, i):
        slot = self.deck.paginas[self.pagina][i]
        if not slot:
            return
        st = self.st(slot["entity_id"])
        nome_ha = (st["attributes"].get("friendly_name") if st else None) or slot["entity_id"]
        j = self._janela("Editar botão", 560, "editar")
        info = Gtk.Box(spacing=12)
        info.append(mdi_label(ch.ha_icone(st) if st else "help-circle-outline", "casa-icone"))
        tx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        a = Gtk.Label(label=f"No Home Assistant: {nome_ha}", xalign=0, ellipsize=Pango.EllipsizeMode.END)
        a.add_css_class("casa-res-nome")
        b = Gtk.Label(label=slot["entity_id"], xalign=0)
        b.add_css_class("casa-res-sub")
        tx.append(a)
        tx.append(b)
        info.append(tx)
        j.append(info)
        l = Gtk.Label(label="Nome na central (só muda aqui, o Home Assistant fica igual)", xalign=0)
        l.add_css_class("casa-popup-sub")
        j.append(l)
        campo = Gtk.Box()
        campo.add_css_class("casa-campo")
        ent = Gtk.Entry(hexpand=True, text=slot.get("name") or self.nome(slot, st))
        campo.append(ent)
        j.append(campo)
        tamb = Gtk.Box(spacing=8)
        tl = Gtk.Label(label="Tamanho")
        tl.add_css_class("casa-popup-sub")
        tamb.append(tl)
        pills = {}

        def muda(wh):
            self._muda_tam(slot, wh)
            for t, p in pills.items():
                (p.add_css_class if t == tuple(wh) else p.remove_css_class)("ativo")
        for w_, h_ in ch.tamanhos(slot):
            p = pilula(f"{h_}×{w_}", lambda w_=w_, h_=h_: muda((w_, h_)))
            if (w_, h_) == ch.tam(slot):
                p.add_css_class("ativo")
            pills[(w_, h_)] = p
            tamb.append(p)
        j.append(tamb)
        # atalho na tela inicial (so no inicio, nao no lancador da tela dividida): tocar = liga/desliga
        import apps_central
        aid = "ha:" + slot["entity_id"]
        sw = None
        if not ch.e_cam(slot):
            at = Gtk.Box(spacing=12)
            at.add_css_class("casa-atalho")
            at.append(mdi_label("cellphone-arrow-down", "casa-icone"))
            tx2 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
            a2 = Gtk.Label(label="Atalho no início", xalign=0)
            a2.add_css_class("casa-res-nome")
            b2 = Gtk.Label(label="Aparece na tela inicial (não no lançador da tela dividida). Tocar = liga/desliga.",
                           xalign=0, wrap=True)
            b2.add_css_class("casa-res-sub")
            tx2.append(a2)
            tx2.append(b2)
            at.append(tx2)
            sw = Gtk.Switch(active=apps_central.atalho_existe(aid), valign=Gtk.Align.CENTER)
            at.append(sw)
            j.append(at)

        def salvar():
            novo = ent.get_text().strip()
            if novo and novo != nome_ha and novo != (self.ha.nomes_curtos.get(slot["entity_id"]) or ""):
                slot["name"] = novo
            else:
                slot.pop("name", None)
            if sw is not None:
                if sw.get_active():
                    dom = slot["entity_id"].split(".")[0]
                    glifo = {"light": "lightbulb", "switch": "toggle_on", "fan": "mode_fan_off", "cover": "blinds",
                             "lock": "lock", "media_player": "speaker", "climate": "thermostat",
                             "scene": "palette", "script": "play_arrow", "button": "touch_app"}.get(dom, "home")
                    cor = {"light": "#f9a825", "switch": "#43a047", "fan": "#00acc1", "cover": "#8d6e63",
                           "lock": "#5b6b8c", "scene": "#7b3fe4", "script": "#1e88e5"}.get(dom, "#13a37a")
                    apps_central.atalho_poe({"id": aid, "tipo": "ha", "alvo": slot["entity_id"],
                                             "nome": novo or self.nome(slot, st), "glifo": glifo, "cor": cor,
                                             "selo": "home"})
                else:
                    apps_central.atalho_tira(aid)
                self.app.atalhos_mudaram()
            self.deck.salva()
            self.fecha_popup()
            self.desenha()

        def trocar():
            self.abre_busca(slot=self.deck.indice(self.pagina, slot))

        bts = Gtk.Box(spacing=8, margin_top=6)
        bts.append(pilula("Trocar aparelho", trocar))
        bts.append(pilula("Nome do HA", lambda: ent.set_text(nome_ha)))
        bts.append(Gtk.Box(hexpand=True))
        bts.append(pilula("Cancelar", self.fecha_popup))
        bts.append(pilula("Salvar", salvar, "ativo"))
        j.append(bts)
        ent.connect("activate", lambda *_: salvar())
        ent.grab_focus()

    # ---------------------------------------------------------------- lampada: roda / temperatura / brilho
    LUZ_W, LUZ_H, RODA_D = 420, 250, 240
    BARRA_W, BARRA_H = 116, 236

    def abre_luz(self, slot):
        eid = slot["entity_id"]
        st = self.st(eid) or {"state": "off", "attributes": {}}
        a = st["attributes"]
        modos = set(a.get("supported_color_modes") or [])
        tem_cor, tem_temp = bool(modos & ch.MODOS_COR), "color_temp" in modos
        hs = a.get("hs_color") or [30, 60]
        kmin, kmax = a.get("min_color_temp_kelvin") or 2700, a.get("max_color_temp_kelvin") or 6500
        j = self._janela(self.nome(slot, st), 480, "luz")
        self._luz = {"eid": eid, "h": float(hs[0]), "s": float(hs[1]),
                     "k": float(a.get("color_temp_kelvin") or (kmin + kmax) / 2), "kmin": kmin, "kmax": kmax,
                     "brilho": round((a.get("brightness") or 255) / 2.55), "on": st["state"] == "on",
                     "modo": "temp" if (not tem_cor or a.get("color_mode") == "color_temp") else "cor",
                     "tem_cor": tem_cor, "tem_temp": tem_temp, "job": None}
        topo = Gtk.Box(spacing=8)
        self._luz_txt = Gtk.Label(xalign=0, hexpand=True)
        self._luz_txt.add_css_class("casa-popup-sub")
        topo.append(self._luz_txt)
        self._luz_bt = pilula("Ligar", self._luz_liga)
        topo.append(self._luz_bt)
        j.append(topo)

        self._luz_area = Gtk.DrawingArea(content_width=self.LUZ_W, content_height=self.LUZ_H, halign=Gtk.Align.CENTER)
        self._luz_area.set_draw_func(self._luz_desenha)
        g = Gtk.GestureDrag()
        g.set_button(0)
        g.connect("drag-begin", lambda gg, x, y: (gg.__setattr__("_o", (x, y)), self._luz_toque(x, y)))
        g.connect("drag-update", lambda gg, dx, dy: self._luz_toque(gg._o[0] + dx, gg._o[1] + dy))
        g.connect("drag-end", lambda gg, dx, dy: self._luz_envia(True))
        self._luz_area.add_controller(g)
        j.append(self._luz_area)

        abas = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        self._luz_abas = {}
        if tem_cor:
            self._luz_abas["cor"] = pilula("Cor", lambda: self._luz_modo("cor"))
            abas.append(self._luz_abas["cor"])
        if tem_temp:
            self._luz_abas["temp"] = pilula("Temperatura", lambda: self._luz_modo("temp"))
            abas.append(self._luz_abas["temp"])
        j.append(abas)

        self._luz_bri = Gtk.DrawingArea(content_width=self.LUZ_W, content_height=40, halign=Gtk.Align.CENTER)
        self._luz_bri.set_draw_func(self._luz_desenha_brilho)
        gb = Gtk.GestureDrag()
        gb.set_button(0)
        gb.connect("drag-begin", lambda gg, x, y: (gg.__setattr__("_o", x), self._luz_brilho(x)))
        gb.connect("drag-update", lambda gg, dx, dy: self._luz_brilho(gg._o + dx))
        gb.connect("drag-end", lambda gg, dx, dy: self._luz_envia(True))
        self._luz_bri.add_controller(gb)
        j.append(self._luz_bri)

        favs = []  # os mesmos favoritos do app Casa
        if tem_temp:
            favs += [("temp", kv) for kv in (kmin, int(kmin + (kmax - kmin) * 0.3), int(kmin + (kmax - kmin) * 0.6), kmax)]
        if tem_cor:
            favs += [("cor", v) for v in ((220, 50), (275, 45), (300, 40), (8, 70))]
        linha = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=4)
        for tipo, v in favs:
            b = Gtk.Button()
            b.add_css_class("casa-fav")
            cor_fundo(b, kelvin_rgb(v) if tipo == "temp" else hs_rgb(*v))
            b.connect("clicked", lambda _b, tipo=tipo, v=v: self._luz_favorito(tipo, v))
            linha.append(b)
        j.append(linha)
        self._luz_atualiza()

    def _roda(self):
        """Roda de cores HS (vermelho a direita, como no HA), feita uma vez."""
        if getattr(self, "_roda_pb", None):
            return self._roda_pb
        D = self.RODA_D
        px = bytearray(D * D * 4)
        c = (D - 1) / 2
        for y in range(D):
            for x in range(D):
                dx, dy = x - c, y - c
                r = math.hypot(dx, dy) / (D / 2)
                alfa = max(0.0, min(1.0, (1 - r) * D / 2 + 0.5))
                if alfa <= 0:
                    continue
                cor = colorsys.hsv_to_rgb((math.degrees(math.atan2(dy, dx)) % 360) / 360, min(r, 1.0), 1)
                i = (y * D + x) * 4
                px[i:i + 4] = bytes((int(cor[0] * 255), int(cor[1] * 255), int(cor[2] * 255), int(alfa * 255)))
        self._roda_pb = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(px)), GdkPixbuf.Colorspace.RGB, True, 8,
                                                        D, D, D * 4)
        return self._roda_pb

    def _luz_desenha(self, _a, cr, W, H):
        L = self._luz
        if not L:
            return
        if L["modo"] == "cor":
            D = self.RODA_D
            Gdk.cairo_set_source_pixbuf(cr, self._roda(), (W - D) / 2, (H - D) / 2)
            cr.paint()
            ang = math.radians(L["h"])
            rr = L["s"] / 100 * (D / 2 - 2)
            mx, my = W / 2 + math.cos(ang) * rr, H / 2 + math.sin(ang) * rr
            cor = self._luz_preview()
            for raio, rgba in ((16, (0, 0, 0, 0.35)), (15, (1, 1, 1, 1)), (11, tuple(c / 255 for c in cor) + (1,))):
                cr.set_source_rgba(*rgba)
                cr.arc(mx, my, raio, 0, 2 * math.pi)
                cr.fill()
        else:  # barra em pilula: quente em cima, frio embaixo (como no HA)
            bw, bh = self.BARRA_W, self.BARRA_H
            x0, y0 = (W - bw) / 2, (H - bh) / 2
            import cairo
            grad = cairo.LinearGradient(0, y0, 0, y0 + bh)
            for n in range(11):
                f = n / 10
                rgb = kelvin_rgb(L["kmin"] + (L["kmax"] - L["kmin"]) * f)
                grad.add_color_stop_rgb(f, *(c / 255 for c in rgb))
            r = 36
            cr.new_sub_path()
            cr.arc(x0 + bw - r, y0 + r, r, -math.pi / 2, 0)
            cr.arc(x0 + bw - r, y0 + bh - r, r, 0, math.pi / 2)
            cr.arc(x0 + r, y0 + bh - r, r, math.pi / 2, math.pi)
            cr.arc(x0 + r, y0 + r, r, math.pi, 3 * math.pi / 2)
            cr.close_path()
            cr.set_source(grad)
            cr.fill()
            y = y0 + 10 + (L["k"] - L["kmin"]) / max(1, L["kmax"] - L["kmin"]) * (bh - 20)
            cr.set_source_rgba(0, 0, 0, 0.4)
            cr.rectangle(x0 + 12, y - 5, bw - 24, 10)
            cr.fill()
            cr.set_source_rgb(1, 1, 1)
            cr.rectangle(x0 + 14, y - 3, bw - 28, 6)
            cr.fill()
            cr.set_source_rgba(1, 1, 1, 0.75)
            cr.select_font_face("Noto Sans")
            cr.set_font_size(14)
            cr.move_to(x0 + bw + 14, y + 5)
            cr.show_text(f"{int(L['k'])} K")

    def _luz_desenha_brilho(self, _a, cr, W, H):
        L = self._luz
        if not L:
            return
        r = H / 2
        cr.new_sub_path()
        cr.arc(W - r, r, r, -math.pi / 2, math.pi / 2)
        cr.arc(r, r, r, math.pi / 2, 3 * math.pi / 2)
        cr.close_path()
        cr.save()
        cr.clip()
        cr.set_source_rgba(1, 1, 1, 0.14)
        cr.paint()
        cor = self._luz_preview()
        cr.set_source_rgb(*(c / 255 for c in cor))
        cr.rectangle(0, 0, W * L["brilho"] / 100, H)
        cr.fill()
        cr.restore()
        sobre = W * L["brilho"] / 100 > 80
        txt = ((0.09, 0.09, 0.09) if claro(cor) else (1, 1, 1)) if sobre else (1, 1, 1)
        cr.set_source_rgb(*txt)
        cr.select_font_face("Material Design Icons")
        cr.set_font_size(18)
        cr.move_to(16, H / 2 + 7)
        cr.show_text(ch.mdi("brightness-6"))
        cr.select_font_face("Noto Sans")
        cr.set_font_size(15)
        cr.move_to(42, H / 2 + 5)
        cr.show_text(f"{L['brilho']}%")

    def _luz_preview(self):
        L = self._luz
        return hs_rgb(L["h"], L["s"]) if L["modo"] == "cor" else kelvin_rgb(L["k"])

    def _luz_atualiza(self):
        L = self._luz
        if not L:
            return
        self._luz_area.queue_draw()
        self._luz_bri.queue_draw()
        for m, b in self._luz_abas.items():
            (b.add_css_class if m == L["modo"] else b.remove_css_class)("ativo")
        self._luz_txt.set_text(("Ligada" if L["on"] else "Desligada") + (f" · {L['brilho']}%" if L["on"] else ""))
        self._luz_bt.set_label("Desligar" if L["on"] else "Ligar")
        (self._luz_bt.add_css_class if L["on"] else self._luz_bt.remove_css_class)("ativo")

    def _luz_toque(self, x, y):
        L = self._luz
        W, H = self._luz_area.get_width(), self._luz_area.get_height()
        if L["modo"] == "cor":
            dx, dy = x - W / 2, y - H / 2
            L["h"] = math.degrees(math.atan2(dy, dx)) % 360
            L["s"] = min(100.0, math.hypot(dx, dy) / (self.RODA_D / 2 - 2) * 100)
        else:
            y0 = (H - self.BARRA_H) / 2
            frac = (y - y0 - 10) / (self.BARRA_H - 20)
            L["k"] = max(L["kmin"], min(L["kmax"], L["kmin"] + frac * (L["kmax"] - L["kmin"])))
        self._luz_atualiza()
        self._luz_envia()

    def _luz_brilho(self, x):
        L = self._luz
        L["brilho"] = max(1, min(100, round(x / max(1, self._luz_bri.get_width()) * 100)))
        self._luz_atualiza()
        self._luz_envia()

    def _luz_modo(self, modo):
        self._luz["modo"] = modo
        self._luz_atualiza()
        self._luz_envia(True)

    def _luz_favorito(self, tipo, v):
        L = self._luz
        if tipo == "temp":
            L["modo"], L["k"] = "temp", float(v)
        else:
            L["modo"], L["h"], L["s"] = "cor", float(v[0]), float(v[1])
        self._luz_atualiza()
        self._luz_envia(True)

    def _luz_envia(self, agora=False):
        """Manda cor/brilho ao HA (enquanto arrasta, no maximo 4x por segundo)."""
        L = self._luz
        if not L:
            return False
        if L["job"]:
            GLib.source_remove(L["job"])
            L["job"] = None
        if not agora:
            L["job"] = GLib.timeout_add(250, lambda: (L.update(job=None), self._luz_envia(True), False)[2])
            return False
        dados = {"entity_id": L["eid"], "brightness_pct": L["brilho"]}
        if L["modo"] == "cor":
            dados["hs_color"] = [round(L["h"], 1), round(L["s"], 1)]
        else:
            dados["color_temp_kelvin"] = int(L["k"])
        self.ha.servico("light/turn_on", dados)
        L["on"] = True
        self.ha.otimista(L["eid"], state="on", attributes={
            "brightness": round(L["brilho"] * 2.55), "rgb_color": list(self._luz_preview()),
            "color_mode": "hs" if L["modo"] == "cor" else "color_temp"})
        self._mudou({L["eid"]})
        self._luz_atualiza()
        return False

    def _luz_liga(self):
        L = self._luz
        if L["on"]:
            self.ha.servico("light/turn_off", {"entity_id": L["eid"]})
            L["on"] = False
            self.ha.otimista(L["eid"], state="off")
            self._mudou({L["eid"]})
            self._luz_atualiza()
        else:
            self._luz_envia(True)
