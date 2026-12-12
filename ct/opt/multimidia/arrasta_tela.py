"""
arrasta_tela - arrastar um app (da barra ou da gaveta) para a tela, como as abas do Chrome:
 - solto no meio da tela: abre em tela cheia;
 - levado para cima: abre na metade de cima; para baixo: na metade de baixo (so apps que dividem).
Uma janela transparente por cima de tudo desenha o icone seguindo o dedo e a previa (animada) de onde o app vai
abrir. Ela nao recebe toques: o arrasto continua sendo da barra / gaveta (o "grab" do toque fica com elas).
"""
import cairo
from gi.repository import GLib, Gtk

import rapida_ui
import tema

CSS = """
.at-previa { background: alpha(white, 0.14); border: 2px solid alpha(white, 0.55); border-radius: 22px; }
.at-rotulo { background: alpha(#050e30, 0.92); color: white; border-radius: 999px; padding: 8px 18px;
             font-size: 15px; font-weight: 500; }
.at-icone .nb-circ { box-shadow: 0 0 0 4px alpha(white, 0.7); }
.at-cancela { background: alpha(#050e30, 0.92); color: white; border-radius: 999px; padding: 12px 22px;
              border: 1px solid alpha(white, 0.18); font-size: 15px; font-weight: 500;
              transition: background 150ms ease, transform 150ms ease; }
.at-cancela .icone { font-size: 20px; }
.at-cancela.ativo { background: #d6453d; border-color: transparent; transform: scale(1.12); }
"""

MARGEM = 10  # previa: folga das bordas da tela
NOMES = {"cima": "Metade de cima", "cheia": "Tela cheia", "baixo": "Metade de baixo", "barra": "Fixar na barra"}
NOMES_DEITADA = {"cima": "Metade da esquerda", "baixo": "Metade da direita"}
CANCELA_H = 110  # faixa de baixo (logo acima da doca): soltar ali desiste de abrir
DUR_VOLTA = 0.22  # cancelou: o app desliza de volta ao lugar dele


class ZonasTela:
    def __init__(self, c):
        self.c = c
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 3)
        self.win = c._janela_overlay("arrasta-tela", "casa-janela")
        self.fixo = Gtk.Fixed(can_target=False)
        self.win.set_child(self.fixo)
        self.previa = Gtk.Box(can_target=False)
        self.previa.add_css_class("at-previa")
        self.fixo.put(self.previa, 0, 0)
        self.rotulo = Gtk.Label(can_target=False)
        self.rotulo.add_css_class("at-rotulo")
        self.fixo.put(self.rotulo, 0, 0)
        # "Cancelar": arrependeu? leva o app ate aqui e solta
        self.bt_cancela = Gtk.Box(spacing=8, can_target=False)
        self.bt_cancela.add_css_class("at-cancela")
        self.bt_cancela.append(rapida_ui.icone("close"))
        self.bt_cancela.append(Gtk.Label(label="Soltar aqui para cancelar"))
        self.fixo.put(self.bt_cancela, 0, -200)
        self.icone = None
        self.ident = None
        self.zona = None
        self.aceita_barra = False  # do painel "+N": soltar em cima da barra fixa o app nela (zona "barra")
        self._ret = [0.0, 0.0, 0.0, 0.0]  # previa agora (x, y, l, a)
        self._alvo = None
        self._tick = None
        self.win.connect("realize", lambda w: self._sem_toque())

    def _sem_toque(self):
        s = self.win.get_surface()
        if s is not None:
            s.set_input_region(cairo.Region())  # toques passam direto (o arrasto continua com quem comecou)

    # ------------------------------------------------------------------ tamanho da tela util (acima da doca)
    def _tela(self):
        # antes de aparecer a 1a vez a janela ainda nao tem tamanho: o da tela (deitada 1280x720 - antes caia
        # em 720x1280 e o primeiro arrasto deitado errava o lado e a posicao)
        w = self.win.get_width() or tema._tela[0]
        h = self.win.get_height() or tema._tela[1]
        b = getattr(self.c, "barra", None)
        doca = (b.get_height() or 80) if b is not None and b.get_visible() else 0
        return w, h - doca

    def _ret_da(self, zona):
        W, H = self._tela()
        m = MARGEM
        if W > H and zona in ("cima", "baixo"):  # deitada: "cima" = metade da esquerda, "baixo" = da direita
            x = m if zona == "cima" else W / 2 + m / 2
            return [x, m, W / 2 - 1.5 * m, H - 2 * m]
        if zona == "cima":
            return [m, m, W - 2 * m, H / 2 - 1.5 * m]
        if zona == "baixo":
            return [m, H / 2 + m / 2, W - 2 * m, H / 2 - 1.5 * m]
        return [m, m, W - 2 * m, H - 2 * m]

    # ------------------------------------------------------------------ api
    def ativo(self):
        return self.ident is not None

    def _mostra(self):
        self.win._fade = getattr(self.win, "_fade", 0) + 1  # para um fade de saida que ainda esteja rodando
        self.win._saindo = False
        self.win.set_opacity(1)
        self.win.present()

    def segura(self, w, x, y, off):
        """A gaveta levantou um app: o widget w segue o dedo nesta camada (acima de tudo, nunca cortado) desde
        o comeco do arrasto. x, y: canto de w na tela; off: onde o dedo pegou dentro de w. Ainda sem zonas."""
        self._gen = getattr(self, "_gen", 0) + 1
        self.ident = None
        self.zona = None
        self._alvo = None
        if self.icone is not None:
            self.fixo.remove(self.icone)
        self.icone = w
        self._off = off
        self._segurando = True
        self.fixo.put(w, x, y)
        self.previa.set_opacity(0)
        self.rotulo.set_opacity(0)
        self.bt_cancela.set_opacity(0)
        self._mostra()

    def poe(self, x, y):
        """Move o widget segurado (x, y: canto dele na tela)."""
        if self.icone is not None:
            self.fixo.move(self.icone, x, y)

    def solta(self):
        """O arrasto acabou dentro da gaveta: o widget segurado sai e a camada some (sem fade: o app ja
        apareceu no lugar dele na grade)."""
        self._segurando = False
        if self.icone is not None:
            self.fixo.remove(self.icone)
            self.icone = None
        if self.ident is None:
            self.win.set_visible(False)

    def comeca(self, ident, aceita_barra=False):
        self.aceita_barra = aceita_barra
        self._gen = getattr(self, "_gen", 0) + 1  # um deslize de volta ainda rodando nao esconde esta camada
        self.bt_cancela.set_opacity(1)
        self.ident = ident
        self.zona = None
        self._alvo = None
        if not getattr(self, "_segurando", False):  # da barra: o circulo do app (o da gaveta ja esta aqui)
            if self.icone is not None:
                self.fixo.remove(self.icone)
            app = self.c.cat.apps.get(ident)
            self.icone = Gtk.Box(can_target=False)
            self.icone.add_css_class("at-icone")
            self.icone.append(rapida_ui.circulo_app(app, 64, 34))
            self.fixo.put(self.icone, -200, -200)
            self._off = (32, 32)
        self.previa.set_opacity(0)
        self.rotulo.set_opacity(0)
        self.bt_cancela.remove_css_class("ativo")
        self._mostra()
        GLib.idle_add(self._poe_cancela)

    def _poe_cancela(self):
        W, H = self._tela()
        bw = self.bt_cancela.get_width() or 260
        self.fixo.move(self.bt_cancela, W / 2 - bw / 2, H - CANCELA_H / 2 - 24)
        return False

    def mexe(self, x, y):
        """x, y: posicao do dedo na tela. Devolve a zona ("cima" / "cheia" / "baixo")."""
        if self.ident is None:
            return None
        ox, oy = getattr(self, "_off", (32, 32))
        self.fixo.move(self.icone, x - ox, y - oy)
        W, H = self._tela()
        divide = self.c.pode_dividir(self.ident)
        if self.aceita_barra and y > H:
            z = "barra"
        elif y > H - CANCELA_H:
            z = "cancela"
        elif not divide:
            z = "cheia"
        elif (x if W > H else y) < (W if W > H else H) * 0.30:  # deitada: bordas da esquerda / direita
            z = "cima"
        elif (x if W > H else y) > (W if W > H else H) * 0.70:
            z = "baixo"
        else:
            z = "cheia"
        if z != self.zona:
            novo = self.zona is None
            self.zona = z
            (self.bt_cancela.add_css_class if z == "cancela" else self.bt_cancela.remove_css_class)("ativo")
            if z == "cancela":  # a previa encolhe e some no botao
                self._alvo = [W / 2 - 20, H - CANCELA_H / 2, 40, 1]
                self.rotulo.set_text("")
                self._anima()
                return z
            if z == "barra":  # em cima da barra: sem previa (a propria barra abre espaco para o app)
                self._alvo = [x - 20, y - 20, 40, 1]
                self.rotulo.set_text("")
                self._anima()
                return z
            self._alvo = self._ret_da(z)
            if novo:  # a previa nasce pequena em volta do dedo e cresce ate a zona
                self._ret = [x - 40, y - 40, 80, 80]
            self.rotulo.set_text(NOMES_DEITADA.get(z, NOMES[z]) if W > H else NOMES[z])
            self._anima()
        return z

    def termina(self):
        """Fim do arrasto: devolve a zona escolhida (ou None) e some com a camada."""
        z, ident = self.zona, self.ident
        if z == "cancela":
            z = None
        self.aceita_barra = False
        self._segurando = False
        self.ident = None
        self.zona = None
        self._some()
        return ident, z

    def volta(self, alvo, fim):
        """Desistiu (soltou em "cancelar"): o icone desliza do dedo ate alvo (x, y na tela, canto do circulo
        do app no lugar dele) e a camada some. fim() mostra o app de volta no lugar - chamado antes de esconder
        a camada, para nao haver quadro sem nenhum dos dois."""
        self._segurando = False
        self.aceita_barra = False
        self.ident = None
        self.zona = None
        self._alvo = None
        self.previa.set_opacity(0)
        self.rotulo.set_opacity(0)
        ic = self.icone
        if ic is None or alvo is None or not self.win.get_visible():
            fim()
            self._some()
            return
        x0, y0 = self.fixo.get_child_position(ic)
        ic.remove_css_class("levantado")  # volta ao tamanho normal enquanto desliza
        gen = self._gen
        feito = []

        def acaba():
            if feito:
                return False
            feito.append(1)
            fim()
            if self._gen == gen:  # nenhum arrasto novo comecou enquanto deslizava
                self.win.set_visible(False)
                self.bt_cancela.set_opacity(1)
                if self.icone is ic:
                    self.fixo.remove(ic)
                    self.icone = None
            return False

        t0 = {}

        def passo(_w, clock):
            if feito or self._gen != gen:
                return False
            t = clock.get_frame_time() / 1e6
            t0.setdefault("t", t)
            p = min(1.0, (t - t0["t"]) / DUR_VOLTA)
            e = 1 - (1 - p) ** 3
            self.fixo.move(ic, x0 + (alvo[0] - x0) * e, y0 + (alvo[1] - y0) * e)
            self.bt_cancela.set_opacity(1 - e)
            if p >= 1:
                acaba()
                return False
            return True
        self.win.add_tick_callback(passo)
        GLib.timeout_add(int(DUR_VOLTA * 1000) + 250, acaba)  # garante (compositor sem quadros)

    def cancela(self):
        self.aceita_barra = False
        self.ident = None
        self.zona = None
        self._some()

    # ------------------------------------------------------------------ animacao
    def _some(self):
        self._alvo = None
        if self.win.get_visible():
            self.c._esconde_suave(self.win)

    def _anima(self):
        if self._tick is not None:
            return
        t0 = {}

        def passo(_w, clock):
            if self._alvo is None:
                self._tick = None
                return False
            t = clock.get_frame_time() / 1e6
            dt = min(0.05, t - t0.get("t", t))
            t0["t"] = t
            k = 1 - 0.0005 ** dt  # aproxima rapido e suave (~90% em 0,3 s)
            r = self._ret
            for i in range(4):
                r[i] += (self._alvo[i] - r[i]) * k
            self.previa.set_size_request(max(1, int(r[2])), max(1, int(r[3])))
            self.fixo.move(self.previa, r[0], r[1])
            op = self.previa.get_opacity() + dt * (-6 if self.zona in ("cancela", "barra") else 6)
            op = max(0.0, min(1.0, op))
            self.previa.set_opacity(op)
            self.rotulo.set_opacity(op)
            lw = self.rotulo.get_width() or 140
            self.fixo.move(self.rotulo, r[0] + r[2] / 2 - lw / 2, r[1] + 22)  # no alto da area (o dedo fica no meio)
            return True
        self._tick = self.win.add_tick_callback(passo)
