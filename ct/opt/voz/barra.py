#!/usr/bin/env python3
"""Barra da voz na telinha: sobe quando a Kronos ouve o nome e acompanha o estado real (ouvindo, pensando, respondendo).

Le /run/voz/estado.json (escrito pela ponte). E uma camada por cima de tudo que deixa o toque passar.
"""
import bisect, glob, json, math, os, socket, struct, sys, threading, time
import cairo, gi
gi.require_version("Gtk", "4.0"); gi.require_version("Gdk", "4.0"); gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango, PangoCairo, Gtk4LayerShell as LS

ESTADO = sys.argv[1] if len(sys.argv) > 1 else "/run/voz/estado.json"
POSICAO = "/run/voz/posicao.json"
ABERTA = "/run/voz/barra.json"       # para a central: altura ocupada (o alerta da camera sobe, o descanso clareia)
RAIO, XDIR = 36, 24                  # botao X redondo, montado na borda de cima
ALTURA, BARRA, MARGEM = 440, 20, 44
AZUIS = ("#042C53", "#378ADD", "#E6F1FB", "#85B7EB", "#E6F1FB", "#B5D4F4")     # as cores de sempre, no tema azul
AMBAR = (0xBA / 255, 0x75 / 255, 0x17 / 255)                            # erro: igual em qualquer tema
try:
    sys.path.append("/opt/multimidia")
    import tema
except Exception as e:      # sem o tema da central, fica o azul de sempre
    print("barra: sem tema:", e, flush=True); tema = None


def pinta():
    """Cores do tema da caixinha agora (papel de parede, cor escolhida, modo noturno)."""
    global FUNDO, FAIXA, LUZ, ROTULO, TEXTO, DITA
    try:
        tema._le(); c = [tema.cor(h) for h in AZUIS]
    except Exception:
        c = [tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)) for h in AZUIS]
    FUNDO, FAIXA, LUZ, ROTULO, TEXTO, DITA = c     # DITA: palavras que ja foram faladas


pinta()
TITULO = {"ouvindo": "Ouvindo", "pensando": "Só um instante", "respondendo": "Kronos"}


def suave(x):
    return 1 - (1 - max(0.0, min(1.0, x))) ** 3


class Barra:
    def __init__(self):
        self.estado, self.titulo, self.texto = "parado", "", ""
        self.antiga = ""; self.tempos, self.rola, self.leiaute = [], 0.0, None     # teleprompter
        self.sobe = self.alvo = 0.0         # 0 escondida, 1 aberta
        self.alt = None                     # altura do painel, animada quando o texto muda
        self.lum = [0.0, 0.3]               # centro e largura da luz (fracao da tela)
        self.ultimo = None
        w = self.win = Gtk.Window(decorated=False)
        w.add_css_class("voz")
        css = Gtk.CssProvider(); css.load_from_data(b"window.voz{background:transparent;box-shadow:none}", -1)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 900)
        LS.init_for_window(w); LS.set_namespace(w, "voz"); LS.set_layer(w, LS.Layer.OVERLAY)
        for b in (LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
            LS.set_anchor(w, b, True)
        LS.set_exclusive_zone(w, -1); LS.set_keyboard_mode(w, LS.KeyboardMode.NONE)
        self.area = Gtk.DrawingArea(content_height=ALTURA); self.area.set_draw_func(self.desenha)
        w.set_child(self.area)
        self.zona = None                    # so o X recebe toque; o resto deixa passar
        self.fechada = None                 # hora em que a pessoa fechou: fica fechada ate a conversa acabar
        w.connect("map", lambda *_: self.toque(None, True))
        g = Gtk.GestureClick(); g.connect("released", self.tocou); self.area.add_controller(g)
        self.area.add_tick_callback(self.quadro)
        self.mon = Gio.File.new_for_path(ESTADO).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.mon.connect("changed", lambda *_: self.le())
        GLib.timeout_add(1000, lambda: (self.le(), True)[1])
        # a central deixa a barra de tarefas uma camada abaixo enquanto este painel esta aberto (_barra_camada)
        self.avisa(0)
        self.le()

    def toque(self, y, forca=False):
        """Regiao que recebe toque: o quadrado do X (y = centro dele), ou nada."""
        z = None if y is None else (self.area.get_width() - XDIR - 2 * RAIO - 8, int(y) - RAIO - 8, 2 * RAIO + 16, 2 * RAIO + 16)
        if z == self.zona and not forca:
            return
        self.zona = z; sup = self.win.get_surface()
        if sup:
            sup.set_input_region(cairo.Region(cairo.RectangleInt(*z)) if z else cairo.Region())

    def tocou(self, _g, _n, x, y):
        z = self.zona
        if not (z and self.alvo and z[0] <= x <= z[0] + z[2] and z[1] <= y <= z[1] + z[3]):
            return
        self.fechada = time.time(); respondia = self.estado == "respondendo"; self.alvo = 0.0; self.toque(None); self.avisa(0)
        threading.Thread(target=self.cala, args=(respondia,), daemon=True).start()

    @staticmethod
    def cala(respondia=False):
        """O mesmo que dizer "para": corta a fala, ou cancela o pedido se ainda ouve ou pensa."""
        try:
            import websocket
            c = websocket.create_connection("ws://127.0.0.1:6055/", timeout=3)
            c.send(json.dumps({"command": "stop_pipeline"})); time.sleep(.7)
            if respondia and json.load(open(ESTADO)).get("estado") != "parado":
                c.send(json.dumps({"command": "stop_pipeline"})); time.sleep(.2)   # a resposta terminava em pergunta
            c.close()
        except Exception as e:
            print("barra: parar:", e, flush=True)

    def avisa(self, altura):
        if altura == getattr(self, "_avisada", None):
            return
        self._avisada = altura
        try:
            with open(ABERTA + ".tmp", "w") as f:
                json.dump({"altura": altura}, f)
            os.replace(ABERTA + ".tmp", ABERTA)
        except OSError as e:
            print("barra:", e, flush=True)

    def le(self):
        try:
            d = json.load(open(ESTADO))
        except (OSError, ValueError):
            return
        e = d.get("estado", "parado")
        if e == "parado" or time.time() - d.get("em", 0) > 200:
            self.alvo = 0.0; self.estado = "parado" if not self.sobe else self.estado
            self.fechada = None; self.toque(None); self.avisa(0)
            return
        if self.fechada:
            if e != "ouvindo" or d.get("em", 0) < self.fechada + 1.5:
                return
            self.fechada = None             # chamou de novo
        self.estado = e; pinta()
        if e == "erro":
            mudo = not d.get("fala")
            self.tempos = []
            self.titulo, self.texto = ("Não entendi", "Chame de novo e fale mais perto.") if mudo else ("Algo deu errado", "Tente de novo daqui a pouco.")
        else:
            self.titulo = TITULO.get(e, ""); self.antiga = d.get("antiga") or ""
            self.tempos = (d.get("tempos") or []) if e == "respondendo" else []
            self.texto = (d.get("resposta") if e == "respondendo" else d.get("fala")) or ""
        if not self.alvo:
            self.alvo = 1.0
            if not self.win.get_visible():
                self.sobe, self.alt, self.ultimo = 0.0, None, None
                self.win.present()
        self.area.queue_draw()

    def quadro(self, _w, relogio):
        t = relogio.get_frame_time() / 1e6
        dt = min(.05, t - self.ultimo) if self.ultimo else 0.0
        self.ultimo = t
        self.sobe = min(1, self.sobe + dt / .36) if self.alvo else max(0, self.sobe - dt / .28)
        if not self.alvo and self.sobe == 0:
            self.estado = "parado"
            GLib.idle_add(self.some)
        # a luz: respira ouvindo, vai e vem pensando, pulsa respondendo
        if self.estado == "ouvindo":
            c, l = 0, .30 + .16 * math.sin(t * 2.9)
        elif self.estado == "pensando":
            c, l = .36 * math.sin(t * 3.6), .22
        elif self.estado == "respondendo":
            c, l = 0, .58 + .20 * math.sin(t * 6.3) * (.7 + .3 * math.sin(t * 2.1))
        else:
            c, l = 0, 0
        k = 1 - math.exp(-dt * 12)      # passa de um estado ao outro sem salto
        self.lum[0] += (c - self.lum[0]) * k; self.lum[1] += (l - self.lum[1]) * k
        self._dt = dt
        self.area.queue_draw()
        return True

    def some(self):
        if not self.alvo:
            self.win.set_visible(False)
        return False

    def palavra(self):
        """Indice da palavra que esta sendo falada agora (-1 antes da primeira)."""
        try:
            p = json.load(open(POSICAO))
        except (OSError, ValueError):
            return -1
        if "/tts_proxy/" not in p.get("url", "") or p["url"] == self.antiga:    # a nova ainda nao comecou
            return -1
        agora = p["pos"] + min(1.0, time.monotonic() - p["em"]) + .05
        return bisect.bisect_right(self.tempos, agora) - 1

    def prompter(self, cr, larg):
        """Texto inteiro ja quebrado em linhas; refeito so quando o texto muda (o negrito nao pode mexer nas linhas)."""
        if not self.leiaute or self.leiaute[0] != (self.texto, larg):
            p = PangoCairo.create_layout(cr)
            p.set_font_description(Pango.FontDescription("Noto Sans 32px")); p.set_text(self.texto, -1)
            p.set_width(int(larg * Pango.SCALE)); p.set_wrap(Pango.WrapMode.WORD_CHAR)
            pos, b = [], 0
            for w in self.texto.split(" "):
                n = len(w.encode()); pos.append((b, b + n)); b += n + 1
            self.leiaute, self.rola = ((self.texto, larg), p, pos, p.get_pixel_size()[1], p.get_line_count()), 0.0
        return self.leiaute[1:]

    def desenha_prompter(self, cr, x, y, larg, a):
        p, pos, alt, linhas = self.prompter(cr, larg)
        hl = alt / max(1, linhas); vis = min(linhas, 4) * hl
        i = min(self.palavra(), len(pos) - 1)
        r = p.index_to_pos(pos[max(i, 0)][0]); topo = r.y / Pango.SCALE
        alvo = max(0, min(alt - vis, topo - hl))        # a palavra atual fica na segunda linha
        self.rola += (alvo - self.rola) * (1 - math.exp(-getattr(self, "_dt", 0) * 7))
        l = Pango.AttrList()
        def cor(c, de, ate):
            t = Pango.attr_foreground_new(*(int(v * 65535) for v in c)); t.start_index, t.end_index = de, ate; l.insert(t)
        fim = pos[-1][1]
        if i >= 0:
            cor(DITA, 0, pos[i][0]); cor((1, 1, 1), *pos[i])
        cor(ROTULO, pos[i][1] if i >= 0 else 0, fim + 1)
        p.set_attributes(l)
        cr.save(); cr.rectangle(0, y, larg + 2 * x, vis); cr.clip(); cr.translate(x, y - self.rola)
        cr.push_group(); cr.move_to(0, 0); PangoCairo.show_layout(cr, p)
        if i >= 0:      # negrito por contorno: engrossa sem mudar a largura da palavra
            f = p.index_to_pos(max(pos[i][0], pos[i][1] - 1)); x1 = (f.x + f.width) / Pango.SCALE; x0 = r.x / Pango.SCALE
            if f.y == r.y:
                cr.rectangle(x0 - 1, topo, x1 - x0 + 2, hl); cr.clip()
                cr.move_to(0, 0); PangoCairo.layout_path(cr, p); cr.set_source_rgb(1, 1, 1); cr.set_line_width(1.5); cr.stroke(); cr.reset_clip()
        cr.pop_group_to_source(); cr.paint_with_alpha(a); cr.restore()

    def escrita(self, cr, s, tam, larg, linhas):
        p = PangoCairo.create_layout(cr)
        p.set_font_description(Pango.FontDescription(f"Noto Sans {tam}px")); p.set_text(s, -1)
        p.set_width(int(larg * Pango.SCALE)); p.set_wrap(Pango.WrapMode.WORD_CHAR)
        p.set_height(-linhas); p.set_ellipsize(Pango.EllipsizeMode.END)
        return p, p.get_pixel_size()[1]

    def desenha(self, _a, cr, w, h):
        a = suave(self.sobe)
        rot, hr = self.escrita(cr, self.titulo, 22, w - 2 * MARGEM, 1)
        tele = bool(self.texto) and len(self.tempos) == len(self.texto.split(" "))
        if tele:
            _p, _b, alt, linhas = self.prompter(cr, w - 2 * MARGEM); txt, ht = None, alt / max(1, linhas) * min(linhas, 4)
        else:
            txt, ht = self.escrita(cr, self.texto, 32, w - 2 * MARGEM, 4) if self.texto else (None, 0)
        alvo = 30 + hr + (8 + ht if ht else 0) + 32 + BARRA
        self.alt = alvo if self.alt is None else self.alt + (alvo - self.alt) * (1 - math.exp(-getattr(self, "_dt", 0) * 14))
        topo = h - self.alt * a
        if self.alvo:
            self.avisa(int(alvo) + RAIO); self.toque(topo)
        cr.set_source_rgb(*FUNDO); cr.rectangle(0, topo, w, h - topo); cr.fill()
        cr.save(); cr.rectangle(0, topo, w, h - topo); cr.clip()
        cr.set_source_rgba(*ROTULO, a); cr.move_to(MARGEM, topo + 30); PangoCairo.show_layout(cr, rot)
        if txt:
            cr.set_source_rgba(*TEXTO, a); cr.move_to(MARGEM, topo + 30 + hr + 8); PangoCairo.show_layout(cr, txt)
        if tele:
            self.desenha_prompter(cr, MARGEM, topo + 30 + hr + 8, w - 2 * MARGEM, a)
        cr.restore()
        lb = w * a                      # a faixa abre do meio para as pontas
        cr.set_source_rgb(*(AMBAR if self.estado == "erro" else FAIXA)); cr.rectangle((w - lb) / 2, h - BARRA, lb, BARRA); cr.fill()
        l = self.lum[1] * lb
        if l > BARRA:
            x, r = w / 2 + self.lum[0] * w - l / 2, BARRA / 2
            cr.set_source_rgb(*LUZ); cr.new_sub_path()
            cr.arc(x + r, h - r, r, math.pi / 2, 1.5 * math.pi); cr.arc(x + l - r, h - r, r, -math.pi / 2, math.pi / 2); cr.close_path(); cr.fill()

        # X: redondo, metade para fora do painel
        x = w - XDIR - RAIO
        cr.new_path(); cr.arc(x, topo, RAIO, 0, 2 * math.pi); cr.set_source_rgba(*FUNDO, a); cr.fill_preserve()
        cr.set_source_rgba(*ROTULO, .55 * a); cr.set_line_width(2); cr.stroke()
        cr.set_source_rgba(*LUZ, a); cr.set_line_width(3.2); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        for d in (-1, 1):
            cr.move_to(x - 9, topo - 9 * d); cr.line_to(x + 9, topo + 9 * d)
        cr.stroke()


if __name__ == "__main__":
    if not Gtk.init_check():
        sys.exit("sem tela")
    b = Barra()
    GLib.MainLoop().run()
