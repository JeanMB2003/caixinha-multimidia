"""
Modo descanso: relogio grande na vertical (horas em cima, minutos embaixo) por cima de tudo (barra e gaveta somem).
Fundo: o papel do tema desfocando ao abrir (e voltando ao fechar), com o mesmo veu da central; fonte escura em papel
claro, cinza no noturno. Tocar na tela volta.
Abre sozinho (se ligado em Ajustes) depois de N minutos sem toque e sem musica tocando; ou pelo relogio da central
rapida. Sai sozinho quando uma musica comeca a tocar. Preferencias: /var/lib/multimidia/descanso.json {"ativo": true, "minutos": 5}
"""
import colorsys
import json
import os
import threading
import time

import cairo

import borda_mouse
from gi.repository import GLib, Gtk, Pango, PangoCairo

import tema

PREFS = "/var/lib/multimidia/descanso.json"
NIVEIS = (5, 12, 28)  # raios do desfoque (a animacao passa por eles)
OPCOES_MIN = (1, 5, 10, 30)
DIAS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")
MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro")


def prefs():
    try:
        p = json.load(open(PREFS))
    except (OSError, ValueError):
        p = {}
    return {"ativo": p.get("ativo", True) is not False, "minutos": int(p.get("minutos", 5) or 5),
            "escurecer": p.get("escurecer", True) is not False,  # 5 min depois: tela escura (relogio fraco)
            "antiburn": p.get("antiburn", True) is not False,  # o relogio muda de lugar aos poucos
            "dois_toques": p.get("dois_toques", True) is not False,  # escuro: 1o toque acorda, 2o sai
            "brilho_noite": p.get("brilho_noite", False) is True,
            "musica_sai": p.get("musica_sai", True) is not False,  # musica comecando a tocar tira do descanso
            "escuro_min": int(p.get("escuro_min", 5) or 5)}  # minutos no descanso ate escurecer  # escuro no horario noturno: baixa o brilho

ESCURECER_S = 300  # padrao (o tempo vem de prefs()["escuro_min"])
OPCOES_ESCURO = (1, 2, 5, 10, 15)


def poe_pref(**k):
    p = prefs()
    p.update(k)
    try:
        os.makedirs(os.path.dirname(PREFS), exist_ok=True)
        with open(PREFS + ".tmp", "w") as f:
            json.dump(p, f)
        os.replace(PREFS + ".tmp", PREFS)
    except OSError as e:
        print("descanso:", e, flush=True)


def _superficie(img):
    """PIL RGB -> cairo.ImageSurface (ARGB32 = BGRA na memoria)."""
    r, g, b = img.convert("RGB").split()
    from PIL import Image
    dados = bytearray(Image.merge("RGBA", (b, g, r, Image.new("L", img.size, 255))).tobytes())
    return cairo.ImageSurface.create_for_data(dados, cairo.FORMAT_ARGB32, img.width, img.height, img.width * 4)


def _superficie_rgba(cinza, alfa):
    """cinza (L, ja pre-multiplicado) + alfa (L) -> cairo.ImageSurface ARGB32."""
    from PIL import Image
    dados = bytearray(Image.merge("RGBA", (cinza, cinza, cinza, alfa)).tobytes())
    w, h = alfa.size
    return cairo.ImageSurface.create_for_data(dados, cairo.FORMAT_ARGB32, w, h, w * 4)


def _veu(img):
    """O mesmo veu de tema._css_fundo: degrade vertical na cor do tema (0.30 / 0.16 / 0.40)."""
    from PIL import Image
    H = tema.matiz()
    s = 0.45 if H is not None else 0.0
    H = (H or 0) / 360
    v1 = [round(c * 255) for c in colorsys.hls_to_rgb(H, 0.10, s)]
    v2 = [round(c * 255) for c in colorsys.hls_to_rgb(H, 0.08, s)]
    w, h = img.size
    cor = Image.new("RGB", (1, h))
    alfa = Image.new("L", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        if t <= 0.4:
            a, c = 0.30 + (0.16 - 0.30) * t / 0.4, v1
        else:
            k = (t - 0.4) / 0.6
            a, c = 0.16 + (0.40 - 0.16) * k, [round(v1[i] + (v2[i] - v1[i]) * k) for i in range(3)]
        cor.putpixel((0, y), tuple(c))
        alfa.putpixel((0, y), round(a * 255))
    return Image.composite(cor.resize((w, h)), img.convert("RGB"), alfa.resize((w, h)))


class Descanso:
    def __init__(self, c, LS):
        self.c = c
        self.niveis, self.chave, self.p, self.anim, self.saindo = [], None, 0.0, None, False
        self.ultimo_ocupado = time.time()  # ultima vez com musica tocando / toque (para abrir sozinho)
        w = Gtk.Window(application=c, title="descanso")
        w.add_css_class("descanso-janela")
        if LS:
            LS.init_for_window(w)
            LS.set_layer(w, LS.Layer.OVERLAY)
            for borda in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
                LS.set_anchor(w, borda, True)
            LS.set_exclusive_zone(w, -1)  # por cima da barra tambem
            LS.set_keyboard_mode(w, LS.KeyboardMode.NONE)
            LS.set_namespace(w, "descanso")
            borda_mouse.libera(w)  # o mouse do Lan Mouse consegue voltar para o PC
        self.area = Gtk.DrawingArea(hexpand=True, vexpand=True)
        self.area.set_draw_func(self._desenha)
        w.set_child(self.area)
        self.escuro, self._esc_anim, self.entrou = 0.0, None, 0.0
        self.desvio, self._desvio_alvo = (0.0, 0.0), (0.0, 0.0)
        g = Gtk.GestureClick()
        g.connect("released", lambda *_: self._tocou())
        w.add_controller(g)
        w.set_visible(False)
        self.win = w
        self._hora = ""
        GLib.timeout_add_seconds(1, self._relogio)
        GLib.timeout_add_seconds(5, self._vigia_escuro)
        GLib.timeout_add_seconds(45, self._move_relogio)
        GLib.timeout_add_seconds(15, self._vigia)
        self._tocava = False
        GLib.timeout_add_seconds(2, self._musica)
        tema.ouvir(lambda: self._prepara())

    # ------------------------------------------------ fundo
    def _prepara(self, depois=None):
        """Monta (em segundo plano) o papel nitido + niveis de desfoque, ja com o veu. Noturno/azul: sem imagem."""
        conf = tema.conf()
        chave = (conf["papel"], tema.noturno(), tema.matiz())
        if chave == self.chave and (self.niveis or tema.noturno() or conf["papel"] == "azul"):
            if depois:
                depois()
            return
        self.chave = chave
        arq = None if tema.noturno() or conf["papel"] == "azul" else tema.corte(conf["papel"], *tema._tela)

        def faz():
            niveis = []
            if arq:
                try:
                    from PIL import Image, ImageFilter
                    base = Image.open(arq).convert("RGB")
                    niveis = [_superficie(_veu(base))] + [
                        _superficie(_veu(base.filter(ImageFilter.GaussianBlur(r)))) for r in NIVEIS]
                except Exception as e:
                    print("descanso: fundo", e, flush=True)

            def pronto():
                self.niveis = niveis
                self.area.queue_draw()
                if depois:
                    depois()
                return False
            GLib.idle_add(pronto)
        threading.Thread(target=faz, daemon=True).start()

    # ------------------------------------------------ escuro / anti-burn-in
    def _tocou(self):
        p = prefs()
        if self.escuro > 0.5:
            if p["dois_toques"]:
                self.entrou = time.time()  # 1o toque: volta o papel de parede (e conta os 5 min de novo)
                self._escurece(False)
                self._move_relogio(alvo=(0.0, 0.0), dur=0.6)  # e o relogio volta para o meio
                return
        pin = getattr(self.c, "pede_pin", None)
        if pin and getattr(self.c, "pin_no_descanso", lambda: False)():
            pin(self.fecha, "Digite o PIN para desbloquear")
            return
        self.fecha()

    def _escurece(self, sim):
        alvo = 1.0 if sim else 0.0
        if self._esc_anim:
            GLib.source_remove(self._esc_anim)
        ini, t0, dur = self.escuro, time.monotonic(), 1.2 if sim else 0.5

        def passo():
            k = min(1.0, (time.monotonic() - t0) / dur)
            self.escuro = ini + (alvo - ini) * (1 - (1 - k) ** 3)
            self.area.queue_draw()
            if k >= 1:
                self._esc_anim = None
                self._brilho_noite()
                return False
            return True
        self._esc_anim = GLib.timeout_add(30, passo)
        if not sim:
            self._brilho_noite()  # acordando: o brilho volta ja no 1o toque

    # ------------------------------------------------ brilho no horario noturno (so no escuro)
    def _brilho_noite(self):
        """Escuro + horario do modo noturno (mesmo com o modo noturno desligado): baixa o brilho de verdade para o
        nivel do modo noturno; saindo do escuro (ou do horario), volta ao brilho de antes."""
        quer = (self.visivel() and self.escuro > 0.5 and not self._esc_anim and prefs()["brilho_noite"]
                and tema.no_horario_noturno())
        salvo = getattr(self, "_brilho_salvo", None)
        try:
            b = self.c.brilho_ddc()
        except Exception:
            return
        if quer and salvo is None:
            try:
                import ajustes_ui
                alvo = int(ajustes_ui.prefs()["not_brilho_pct"])
            except Exception:
                alvo = 20
            atual = b.ultimo
            if atual is None or atual <= alvo:
                return
            self._brilho_salvo = atual
            print(f"descanso: brilho noturno {atual}% -> {alvo}%", flush=True)
            b.define(alvo)
        elif not quer and salvo is not None:
            self._brilho_salvo = None
            print(f"descanso: brilho volta a {salvo}%", flush=True)
            b.define(salvo)

    def abre_espaco(self, sim):
        """Cartao de alerta da camera aparecendo / sumindo: o relogio sobe e encolhe (e volta) suavemente."""
        self.sem_dica = sim
        alvo = 1.0 if sim else 0.0
        if getattr(self, "_kc_anim", None):
            GLib.source_remove(self._kc_anim)
        ini, t0 = getattr(self, "cartao_k", 0.0), time.monotonic()

        def passo():
            k = min(1.0, (time.monotonic() - t0) / 0.5)
            self.cartao_k = ini + (alvo - ini) * (1 - (1 - k) ** 3)
            self.area.queue_draw()
            if k >= 1:
                self._kc_anim = None
                return False
            return True
        self._kc_anim = GLib.timeout_add(16, passo)

    def _kronos(self):
        """O painel do Kronos esta aberto (ouvindo, pensando ou respondendo)?"""
        return bool(getattr(self.c, "_kronos_alt", 0))

    def _vigia_escuro(self):
        if self._kronos():
            self.entrou = time.time()  # conversando no descanso: nao escurece no meio
        self._brilho_noite()
        if self.visivel() and self.escuro < 0.5 and not self._esc_anim and prefs()["escurecer"] \
                and not self.c.aviso_aberto() and time.time() - self.entrou >= prefs()["escuro_min"] * 60:
            print("descanso: escurecendo", flush=True)
            self._escurece(True)
        return True

    def _move_relogio(self, alvo=None, dur=3.0):
        """Anti-burn-in: o relogio anda um pouco de tempos em tempos (no escuro, mais longe)."""
        if alvo is None and (not self.win.get_visible() or not prefs()["antiburn"]):
            self.desvio = (0.0, 0.0)
            return True
        import random
        raio = 110 if self.escuro > 0.5 else 26
        if alvo is None:
            deitada = self.area.get_width() > self.area.get_height()
            alvo = ((random.uniform(-raio, raio) * 1.6, random.uniform(-raio, raio) * 0.5) if deitada else
                    (random.uniform(-raio, raio) * 0.6, random.uniform(-raio, raio)))
        ini, t0 = self.desvio, time.monotonic()
        if getattr(self, "_mov_anim", None):  # um movimento so por vez (dois brigando = relogio pulando)
            GLib.source_remove(self._mov_anim)

        def passo():
            k = min(1.0, (time.monotonic() - t0) / dur)
            e = k * k * (3 - 2 * k)
            self.desvio = (ini[0] + (alvo[0] - ini[0]) * e, ini[1] + (alvo[1] - ini[1]) * e)
            self.area.queue_draw()
            if k >= 1:
                self._mov_anim = None
                return False
            return True
        self._mov_anim = GLib.timeout_add(33, passo)
        return True

    # ------------------------------------------------ abrir / fechar
    def visivel(self):
        return self.win.get_visible() and not self.saindo

    def abre(self):
        if self.visivel():
            return
        self._prepara(self._abre_ja)

    def _abre_ja(self):
        if self.visivel():
            return
        getattr(self.c, "__dict__", {}).get("_liberados", set()).clear()  # apps bloqueados voltam a pedir o PIN
        self.saindo = False
        self.escuro, self.entrou, self.desvio = 0.0, time.time(), (0.0, 0.0)
        self._hora = ""
        self._relogio()
        try:
            w, h = self.area.get_width(), self.area.get_height()
            if w > 0 and h > 0:
                self._sombra(w, h)
        except Exception as e:
            print("descanso: sombra", e, flush=True)
        self.win.set_opacity(0)
        self.win.present()
        self.c._barra_camada()  # a doca fica atras do descanso
        self._anima(1.0, 0.6)

    def fecha(self):
        if not self.win.get_visible() or self.saindo:
            return
        self.saindo = True
        self.ultimo_ocupado = time.time()
        GLib.idle_add(lambda: (self._brilho_noite(), False)[1])  # saindo: brilho de antes
        self._anima(0.0, 0.45, lambda: (self.win.set_visible(False), setattr(self, "saindo", False), self.c._barra_camada()))

    def _anima(self, alvo, dur, fim=None):
        if self.anim:
            GLib.source_remove(self.anim)
        ini, t0 = self.p, time.monotonic()

        def passo():
            k = min(1.0, (time.monotonic() - t0) / dur)
            e = 1 - (1 - k) ** 3  # desacelera no fim
            self.p = ini + (alvo - ini) * e
            self.win.set_opacity(min(1.0, self.p * 3))
            self.area.queue_draw()
            if k >= 1:
                self.anim = None
                if fim:
                    fim()
                return False
            return True
        self.anim = GLib.timeout_add(16, passo)

    # ------------------------------------------------ automatico
    def _vigia(self):
        """Sem musica tocando e sem toque por N minutos (com o descanso ligado): abre sozinho."""
        try:
            agora = time.time()
            tocando = any(v.get("estado") == "Playing" for v in self.c.mpris.players.values())
            toque = getattr(self.c, "_ultimo_toque", 0)
            if tocando or self.visivel() or self._kronos():  # conversando: os minutos contam do fim da conversa
                self.ultimo_ocupado = agora
            self.ultimo_ocupado = max(self.ultimo_ocupado, toque)
            p = prefs()
            cam = self.c.pilha.get_visible_child_name() == "cameras" or (
                getattr(self.c, "_cam_cheia", None) is not None and self.c._cam_cheia.get_visible())
            # aviso na tela: espera ele sair. Nao recomeca a conta: se o tempo ja passou, entra logo depois
            if p["ativo"] and not cam and not self.c.aviso_aberto() and not self.win.get_visible() and \
                    agora - self.ultimo_ocupado >= p["minutos"] * 60:
                print("descanso: abrindo sozinho", flush=True)
                self.abre()
        except Exception as e:
            print("descanso: vigia", e, flush=True)
        return True

    def _musica(self):
        """Musica comecou a tocar (estava parada) com o descanso na tela: volta sozinho."""
        try:
            tocando = any(v.get("estado") == "Playing" for v in self.c.mpris.players.values())
        except Exception:
            return True
        if tocando and not self._tocava and self.visivel() and prefs()["musica_sai"]:
            print("descanso: musica tocando - saindo", flush=True)
            self.fecha()
        self._tocava = tocando
        return True

    def _relogio(self):
        h = time.strftime("%H:%M")
        if h != self._hora:
            self._hora = h
            if self.win.get_visible():
                self.area.queue_draw()
        return True

    # ------------------------------------------------ desenho
    def _cores(self):
        if tema.noturno():
            return (0.925, 0.925, 0.933)
        if tema.claro():
            return (0.11, 0.106, 0.12)
        return (1.0, 1.0, 1.0)

    def _fundo(self, cr, w, h):
        if tema.noturno():
            g = cairo.LinearGradient(0, 0, w * 0.18, h)
            g.add_color_stop_rgb(0, 0x26 / 255, 0x28 / 255, 0x2c / 255)
            g.add_color_stop_rgb(0.55, 0x1d / 255, 0x1e / 255, 0x21 / 255)
            g.add_color_stop_rgb(1, 0x18 / 255, 0x19 / 255, 0x1b / 255)
            cr.set_source(g)
            cr.paint()
            return
        if not self.niveis:
            tema.pinta_fundo(cr, w, h)
            return
        # nitido -> desfocado: passa pelos niveis, cada um aparecendo por cima do anterior
        pos = max(0.0, min(1.0, self.p)) * (len(self.niveis) - 1)
        i = int(pos)
        sw, sh = self.niveis[0].get_width(), self.niveis[0].get_height()
        cr.save()
        f = max(w / sw, h / sh)
        cr.translate((w - sw * f) / 2, (h - sh * f) / 2)
        cr.scale(f, f)
        cr.set_source_surface(self.niveis[i], 0, 0)
        cr.paint()
        if i + 1 < len(self.niveis) and pos > i:
            cr.set_source_surface(self.niveis[i + 1], 0, 0)
            cr.paint_with_alpha(pos - i)
        cr.restore()

    def _texto(self, cr, txt, fonte, px, esp=0):
        lay = PangoCairo.create_layout(cr)
        # sem hinting: com hinting, cada posicao fracionada (o relogio andando) encaixava as letras no pixel de
        # um jeito diferente e os numeros tremiam / piscavam durante o movimento
        fo = cairo.FontOptions()
        fo.set_hint_style(cairo.HINT_STYLE_NONE)
        fo.set_hint_metrics(cairo.HINT_METRICS_OFF)
        fo.set_antialias(cairo.ANTIALIAS_GRAY)
        PangoCairo.context_set_font_options(lay.get_context(), fo)
        lay.context_changed()
        d = Pango.FontDescription.from_string(fonte)
        d.set_absolute_size(px * Pango.SCALE)
        lay.set_font_description(d)
        lay.set_text(txt, -1)
        if esp:
            at = Pango.AttrList()
            at.insert(Pango.attr_letter_spacing_new(int(esp * Pango.SCALE)))
            lay.set_attributes(at)
        return lay

    def _textos(self, cr, w, h):
        """[(layout, x, y, alfa)] do relogio e da data (sem a escala da animacao)."""
        if w > h:
            return self._textos_deitado(cr, w, h)
        s = min(w / 720, h / 1280)
        hh, mm = (self._hora or time.strftime("%H:%M")).split(":")
        # digitos: mesma altura de tinta para os dois numeros (como no mockup: 560 px numa tela 720x1280)
        l1 = self._texto(cr, hh, "Noto Sans ExtraLight", 560 * s, -14 * s)
        l2 = self._texto(cr, mm, "Noto Sans ExtraLight", 560 * s, -14 * s)
        i1, i2 = l1.get_pixel_extents()[0], l2.get_pixel_extents()[0]
        alt = max(i1.height, i2.height)
        vao = 70 * s
        bloco = 2 * alt + vao + 46 * s + 36 * s  # digitos + data
        topo = max(40 * s, (h - bloco) / 2 - 40 * s)
        out = [(l1, (w - i1.width) / 2 - i1.x, topo - i1.y, 1.0),
               (l2, (w - i2.width) / 2 - i2.x, topo + alt + vao - i2.y, 1.0)]
        t = time.localtime()
        data = f"{DIAS[t.tm_wday]}, {t.tm_mday} de {MESES[t.tm_mon - 1]}"
        ld = self._texto(cr, data, "Noto Sans Light", 26 * s)
        lg = ld.get_pixel_extents()[1]
        out.append((ld, (w - lg.width) / 2, topo + 2 * alt + vao + 46 * s, 0.85))
        return out

    def _textos_deitado(self, cr, w, h):
        """Tela deitada: hora e minutos lado a lado (um vao no meio), a data embaixo."""
        s = min(w / 1280, h / 720)
        hh, mm = (self._hora or time.strftime("%H:%M")).split(":")
        l1 = self._texto(cr, hh, "Noto Sans ExtraLight", 400 * s, -10 * s)
        l2 = self._texto(cr, mm, "Noto Sans ExtraLight", 400 * s, -10 * s)
        i1, i2 = l1.get_pixel_extents()[0], l2.get_pixel_extents()[0]
        alt = max(i1.height, i2.height)
        vao = 90 * s
        larg = i1.width + vao + i2.width
        bloco = alt + 50 * s + 36 * s
        topo = (h - bloco) / 2 - 10 * s
        x0 = (w - larg) / 2
        out = [(l1, x0 - i1.x, topo - i1.y, 1.0), (l2, x0 + i1.width + vao - i2.x, topo - i2.y, 1.0)]
        t = time.localtime()
        data = f"{DIAS[t.tm_wday]}, {t.tm_mday} de {MESES[t.tm_mon - 1]}"
        ld = self._texto(cr, data, "Noto Sans Light", 30 * s)
        lg = ld.get_pixel_extents()[1]
        out.append((ld, (w - lg.width) / 2, topo + alt + 50 * s, 0.85))
        return out

    def _textos_pilha(self, cr, w, h):
        """Deitada com o alerta da camera: horas em cima, minutos embaixo e a data, centrados na faixa da
        esquerda (36% da largura)."""
        s = min(w / 1280, h / 720)
        hh, mm = (self._hora or time.strftime("%H:%M")).split(":")
        l1 = self._texto(cr, hh, "Noto Sans ExtraLight", 250 * s, -8 * s)
        l2 = self._texto(cr, mm, "Noto Sans ExtraLight", 250 * s, -8 * s)
        i1, i2 = l1.get_pixel_extents()[0], l2.get_pixel_extents()[0]
        alt = max(i1.height, i2.height)
        vao = 34 * s
        t = time.localtime()
        ld = self._texto(cr, f"{DIAS[t.tm_wday]}, {t.tm_mday} de {MESES[t.tm_mon - 1]}", "Noto Sans Light", 22 * s)
        lg = ld.get_pixel_extents()[1]
        bloco = 2 * alt + vao + 30 * s + lg.height
        topo = (h - bloco) / 2
        cx = getattr(self, "cartao_x", w * 0.42) / 2  # meio do espaco livre a esquerda do cartao
        return [(l1, cx - i1.width / 2 - i1.x, topo - i1.y, 1.0),
                (l2, cx - i2.width / 2 - i2.x, topo + alt + vao - i2.y, 1.0),
                (ld, cx - lg.width / 2, topo + 2 * alt + vao + 30 * s, 0.85)]

    def _sombra(self, w, h):
        """Sombra suave dos numeros e da data (desfocada uma vez por minuto). No papel claro (fonte escura) vira um
        brilho claro."""
        claro = not tema.noturno() and tema.claro()
        chave = (self._hora, time.strftime("%j"), w, h, claro)
        if getattr(self, "_sombra_chave", None) == chave:
            return self._sombra_sup
        from PIL import Image, ImageFilter
        s = min(w / 720, h / 1280) if h > w else min(w / 1280, h / 720)
        sup = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        cr = cairo.Context(sup)
        cr.set_source_rgba(1, 1, 1, 1)
        for lay, x, y, _al in self._textos(cr, w, h):
            cr.move_to(x, y)
            PangoCairo.show_layout(cr, lay)
        sup.flush()
        m = Image.frombuffer("RGBA", (w, h), bytes(sup.get_data()), "raw", "BGRA", sup.get_stride(), 1)
        m = m.getchannel("A").filter(ImageFilter.GaussianBlur(14 * s))
        cor = m if claro else Image.new("L", (w, h), 0)  # pre-multiplicado: branco = a propria mascara
        self._sombra_sup = _superficie_rgba(cor, m)
        self._sombra_chave = chave
        return self._sombra_sup

    def _desenha(self, _a, cr, w, h, *_):
        # cantos redondos da tela (o mesmo raio do resto do sistema): preto fora, tudo dentro do recorte
        import math
        r = getattr(self.c, "RAIO", 18)
        cr.set_source_rgb(0, 0, 0)
        cr.paint()
        cr.new_sub_path()
        cr.arc(w - r, r, r, -math.pi / 2, 0)
        cr.arc(w - r, h - r, r, 0, math.pi / 2)
        cr.arc(r, h - r, r, math.pi / 2, math.pi)
        cr.arc(r, r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()
        cr.clip()
        self._fundo(cr, w, h)
        e = self.escuro
        if e > 0:  # escuro: o fundo apaga
            cr.set_source_rgba(0, 0, 0, e)
            cr.paint()
        s = min(w / 720, h / 1280) if h > w else min(w / 1280, h / 720)
        a = max(0.0, min(1.0, (self.p - 0.35) / 0.65))
        if a <= 0:
            return
        r, g, b = self._cores()
        if e > 0:  # relogio cinza fraco
            r, g, b = (r + (0.42 - r) * e, g + (0.42 - g) * e, b + (0.44 - b) * e)
        esc = (0.94 + 0.06 * a) * (1 - 0.22 * e)  # no escuro encolhe um pouco (antes 45%: ficava pequeno demais)
        kc = getattr(self, "cartao_k", 0.0)  # cartao de alerta da camera embaixo: o relogio sobe e encolhe
        dx, dy = self.desvio
        deitada_k = kc if w > h else 0.0  # deitada com o cartao: o relogio deitado some e o em pe aparece a esquerda
        if w > h:
            dx, dy = dx * (1 - kc), dy * (1 - kc)
            esc *= 1 - 0.10 * kc
            cy = h * 0.5
        else:
            esc *= 1 - 0.32 * kc
            dy = dy * (1 - kc) - 190 * kc
            cy = h * 0.42
        cr.save()
        cr.translate(w / 2 + dx * s, cy + dy * s)
        cr.scale(esc, esc)
        cr.translate(-w / 2, -cy)
        try:
            claro = not tema.noturno() and tema.claro()
            cr.set_source_surface(self._sombra(w, h), 0, 4 * s)
            cr.paint_with_alpha(a * (0.35 if claro else 0.30) * (1 - deitada_k))
        except Exception as e:
            print("descanso: sombra", e, flush=True)
        for lay, x, y, al in self._textos(cr, w, h):
            cr.set_source_rgba(r, g, b, a * al * (1 - deitada_k))
            cr.move_to(x, y)
            PangoCairo.show_layout(cr, lay)
        cr.restore()
        if deitada_k > 0:  # opcao B: horas em cima dos minutos, na faixa da esquerda (o cartao no meio da direita)
            for lay, x, y, al in self._textos_pilha(cr, w, h):
                cr.set_source_rgba(r, g, b, a * al * deitada_k)
                cr.move_to(x - (1 - deitada_k) * 30 * s, y)
                PangoCairo.show_layout(cr, lay)
        if getattr(self, "sem_dica", False):  # cartao de alerta da camera na tela: sem o texto do rodape
            return
        lt = self._texto(cr, "toque para acordar" if e > 0.5 else "toque na tela para voltar", "Noto Sans Light",
                         18 * s)
        lg = lt.get_pixel_extents()[1]
        cr.set_source_rgba(r, g, b, a * (0.6 - 0.35 * e))
        cr.move_to((w - lg.width) / 2, h - 54 * s - lg.height / 2)
        PangoCairo.show_layout(cr, lt)
