"""
Teclado virtual proprio da caixinha (no lugar do squeekboard, que reservava espaco no sway e redimensionava tudo):
uma janela layer-shell por cima (sem zona exclusiva: nada muda de tamanho), no estilo do sistema.
 - Sobe quando um campo de texto da caixinha e TOCADO (o drawer, que ja foca a busca, nao abre o teclado) e some
   quando o campo perde o foco ou no botao de esconder. Paineis flutuantes sobem junto para o campo nao ficar coberto.
 - Nos campos da caixinha o texto entra direto no campo; nos apps de fora (Chromium...) vai pelo wtype - para eles ha
   o botao de teclado na barra (aparece com um app de fora na tela).
 - ABNT2 com ç, acentos segurando a tecla (á à â ã...), pagina de numeros e simbolos, ⇧ (2 toques = caps), ⌫ repete.
 - Ajustes > Teclado e entrada: ligar/desligar, aparecer ou nao com teclado fisico conectado, tamanho das teclas.
"""
import subprocess
import time

from gi.repository import GLib, Gtk

import tema

LETRAS = ["qwertyuiop", "asdfghjklç", "zxcvbnm"]
SIMBOLOS = ["1234567890", "@#$_&-+()/", "*\"':;!?"]
SIMBOLOS2 = ["~`|•√π÷×¶∆", "£€¥^°={}\\", "%©®™✓[]"]
ACENTOS = {"a": "áàâãä", "e": "éêèë", "i": "íìîï", "o": "óôõòö", "u": "úùûü", "c": "ç", "n": "ñ",
           "s": "ß", ".": "…", "-": "–—", "?": "¿", "!": "¡", "$": "€£¥"}
# (AVRCP: os botoes de midia de uma caixa de som / fone Bluetooth - ex.: "HT-S400 (AVRCP)" - aparecem no sway como
# teclado e faziam o teclado virtual sumir sozinho enquanto se escrevia)
VIRTUAIS = ("wlr_virtual_keyboard", "libvirtualhid", "Touchscreen", "Video_Bus", "Power_Button", "Sleep_Button",
            "AVRCP")
CSS = """
.tv-janela { background: transparent; }
.tv-painel { background: alpha(#0b1430, 0.97); border-radius: 26px 26px 0 0; padding: 8px 6px 10px 6px;
             box-shadow: 0 -4px 18px alpha(black, 0.35); }
button.tv-tecla { border-radius: 14px; border: none; box-shadow: none; padding: 0; min-width: 0;
                  background: alpha(white, 0.12); color: white; font-size: 22px; }
button.tv-tecla:active, button.tv-tecla.apertada { background: alpha(white, 0.32); }
button.tv-tecla.esp { background: alpha(white, 0.06); font-size: 17px; font-weight: 600; }
button.tv-tecla.esp .icone { font-size: 24px; }
button.tv-tecla.ok { background: #6CCBFF; color: #0A2A4D; }
button.tv-tecla.shift-on { background: white; color: #0A2A4D; }
button.tv-tecla.caps { background: #6CCBFF; color: #0A2A4D; }
.tv-barra { padding: 0 6px 6px 10px; }
.tv-dica { font-size: 13px; color: alpha(white, 0.5); }
button.tv-esconde { border-radius: 999px; min-width: 40px; min-height: 30px; border: none; box-shadow: none;
                    background: alpha(white, 0.08); color: white; }
.tv-pop { background: #1c2a52; border-radius: 16px; padding: 6px; }
button.tv-var { border-radius: 12px; min-width: 52px; min-height: 56px; border: none; box-shadow: none;
                background: alpha(white, 0.10); color: white; font-size: 22px; }
"""


def teclados_fisicos():
    """Nomes dos teclados de verdade ligados (sem os virtuais: lan-mouse, Sunshine, a tela de toque)."""
    try:
        import json
        r = subprocess.run(["swaymsg", "-t", "get_inputs", "-r"], capture_output=True, text=True, timeout=3)
        return [i["name"] for i in json.loads(r.stdout or "[]")
                if i.get("type") == "keyboard" and not any(v in i.get("identifier", "") for v in VIRTUAIS)]
    except Exception:
        return []


class Teclado:
    def __init__(self, app):
        self.app = app
        self.visivel = False
        self.externo = False
        self._job = None
        self._ligadas = set()
        self.toque = 0.0
        self.manual = False  # aberto a mao (botao / pagina): so fecha a mao ou quando o campo some
        self.apertadas = 0   # teclas com o dedo em cima: nao esconde a janela no meio de um toque
        self.fisicos = []
        self.shift, self.caps, self._shift_t = False, False, 0
        self.pagina = "letras"
        self.win = None
        self.margens = {}
        app.connect("window-added", lambda _a, w: self._liga(w))
        for w in app.get_windows():
            self._liga(w)
        self.im = None
        try:  # apps de fora (Chromium...) pedem o teclado pelo sway; o texto entra direto no campo
            import im_wayland
            self.im = im_wayland.MetodoEntrada(self._im_mudou)
        except Exception as e:
            print("teclado: im", e, flush=True)
        GLib.timeout_add_seconds(3, lambda: (self._vigia(), False)[1])
        GLib.timeout_add_seconds(8, lambda: (self._vigia(), True)[1])

    # ---------------------------------------------------------------- quando aparecer
    def _liga(self, w):
        if id(w) in self._ligadas or w is self.win:
            return
        self._ligadas.add(id(w))
        w.connect("notify::focus-widget", lambda *_: self._agenda())
        w.connect("notify::visible", lambda *_: self._agenda())
        g = Gtk.GestureClick()
        g.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        g.connect("pressed", lambda *_: (setattr(self, "toque", time.time()), setattr(self, "_ultima", w),
                                         self._agenda()))
        w.add_controller(g)

    def _prefs(self):
        try:
            import ajustes_ui
            p = ajustes_ui.prefs()
            return p["teclado_virtual"], p["teclado_com_fisico"], float(p["teclado_tam"])
        except Exception:
            return True, False, 1.25

    def permitido(self):
        lig, com_fisico, _t = self._prefs()
        return lig and (com_fisico or not self.fisicos)

    def _vigia(self):
        self.fisicos = teclados_fisicos()
        tam = self._prefs()[2]
        if self.win is not None and tam != getattr(self, "_tam", None):
            self._monta()
        if not self.permitido() and not self.manual:
            self.mostra(False)

    def _campo(self):
        """(janela, widget) do campo de texto em foco numa janela da caixinha."""
        # 1o a janela ativa (a que tem o teclado do sway): o drawer fechado ainda guarda o foco na busca dele e
        # pegava as letras de quem estava escrevendo num app (Radio...)
        janelas = [w for w in self.app.get_windows() if w is not self.win and w.get_visible()
                   and not getattr(w, "_saindo", False) and w.get_opacity() > 0.5]
        # o campo em que o teclado esta escrevendo continua sendo o alvo enquanto tiver o foco da janela dele
        # (o drawer por cima de um app perde o "ativo" do sway logo depois do toque)
        a = getattr(self, "_alvo", None)
        if a is not None:
            w, f = a
            if w.get_visible() and w.get_opacity() > 0.5 and w.get_focus() is f and f.get_mapped():
                return a
            self._alvo = None
        # a janela tocada por ultimo (o drawer aberto por cima de um app nem sempre fica "ativa") e as ativas
        ult = getattr(self, "_ultima", None)
        for w in [w for w in janelas if w is ult] + [w for w in janelas if w.is_active() and w is not ult]:
            f = w.get_focus()
            if isinstance(f, (Gtk.Text, Gtk.TextView)) and f.get_editable() and f.get_mapped():
                return w, f
        return None

    def _agenda(self):
        if self._job:
            GLib.source_remove(self._job)
        self._job = GLib.timeout_add(150, self._confere)

    def _confere(self):
        self._job = None
        campo = self._campo()
        if campo is not None and time.time() - self.toque < 1.2 and self.permitido():
            # tocou num campo da caixinha (ex.: busca do drawer aberto por cima do YT): o teclado passa a escrever
            # nele, mesmo que tenha subido antes para o app de fora
            self.externo = False
            self._alvo = campo
            if self.visivel:
                return False
            self.mostra(True)
            return False
        if self.externo or self.manual:
            return False  # aberto a mao / para um app de fora: so o botao de esconder (ou o app largar o campo) fecha
        if campo is None:
            self.mostra(False)
        elif self.permitido() and (self.visivel or time.time() - self.toque < 1.2):
            self.mostra(True)  # so com um toque de verdade no campo (foco automatico nao abre)
        return False

    def _im_mudou(self, ativo):
        """O sway diz que um campo de texto ganhou (ou perdeu) o foco."""
        nosso = any(w is not self.win and w.get_visible() and w.is_active() for w in self.app.get_windows())
        if ativo:
            if nosso or not self.permitido():
                return  # campo da caixinha: so abre com toque (regra de sempre)
            self.externo = True
            self.mostra(True)
        elif self.externo and self.visivel:
            self.mostra(False)

    def alterna_externo(self):
        """Botao da barra: teclado para o app de fora que esta na tela."""
        if self.visivel:
            self.externo = False
            self.mostra(False)
        else:
            self.externo = True
            self.manual = True
            self.mostra(True)

    # ---------------------------------------------------------------- janela
    def _janela(self):
        M = self.app
        import tema
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 6)
        w = Gtk.Window(application=M, title="teclado")
        w.add_css_class("tv-janela")
        LS = getattr(__import__("__main__"), "LS", None)
        if LS:
            LS.init_for_window(w)
            LS.set_layer(w, LS.Layer.OVERLAY)
            for b in (LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
                LS.set_anchor(w, b, True)
            LS.set_exclusive_zone(w, -1)  # por cima de tudo, sem empurrar nada (nem a barra)
            LS.set_keyboard_mode(w, LS.KeyboardMode.NONE)  # nunca rouba o foco do campo
            LS.set_namespace(w, "teclado")
            __import__("borda_mouse").libera(w)  # o mouse do Lan Mouse consegue voltar para o PC
        self.win = w
        self._ligadas.add(id(w))
        self._monta()
        w.set_visible(False)

    def _monta(self):
        lig, _c, tam = self._prefs()
        self._tam = tam
        kh = int(round((44 if tema._tela[0] > tema._tela[1] else 52) * tam))  # deitada: mais baixo (e largo)
        self.kh = kh
        p = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        p.add_css_class("tv-painel")
        topo = Gtk.Box(spacing=8)
        topo.add_css_class("tv-barra")
        self.dica = Gtk.Label(label="Segure uma letra para os acentos", xalign=0, hexpand=True)
        self.dica.add_css_class("tv-dica")
        topo.append(self.dica)
        esc = Gtk.Button(focusable=False)
        esc.add_css_class("tv-esconde")
        esc.set_child(_icone("keyboard_hide"))
        esc.connect("clicked", lambda *_: (setattr(self, "externo", False), self.mostra(False)))
        topo.append(esc)
        p.append(topo)
        self.linhas = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        p.append(self.linhas)
        self.win.set_child(p)
        self.altura = 4 * kh + 3 * 8 + 52 + 18
        self._teclas()

    def _tecla(self, rotulo, acao, peso=1.0, classes=(), icone=None, repete=False, variantes=None):
        b = Gtk.Button(focusable=False, hexpand=True)
        b.set_size_request(int(48 * peso), self.kh)
        b.add_css_class("tv-tecla")
        for c in classes:
            b.add_css_class(c)
        b.set_child(_icone(icone) if icone else Gtk.Label(label=rotulo))
        b._peso = peso
        g = Gtk.GestureClick()
        estado = {}

        def aperta(*_):
            g.set_state(Gtk.EventSequenceState.CLAIMED)
            if not estado.get("dedo"):
                estado["dedo"] = True
                self.apertadas += 1
            b.add_css_class("apertada")
            estado["usou"] = False
            if repete:
                acao()
                estado["usou"] = True
                estado["job"] = GLib.timeout_add(420, lambda: self._repete(estado, acao))
            elif variantes:
                estado["job"] = GLib.timeout_add(380, lambda: self._variantes(b, variantes, estado))

        def larga():
            if estado.pop("dedo", False):
                self.apertadas = max(0, self.apertadas - 1)

        def solta(*_):
            larga()
            b.remove_css_class("apertada")
            if estado.get("job"):
                GLib.source_remove(estado["job"])
                estado["job"] = None
            if not estado.get("usou"):
                acao()
        g.connect("pressed", aperta)
        g.connect("released", solta)
        g.connect("cancel", lambda *_: (larga(), b.remove_css_class("apertada"),
                                        estado.get("job") and GLib.source_remove(estado["job"]),
                                        estado.update(job=None)))
        b.add_controller(g)
        return b

    def _repete(self, estado, acao):
        def passo():
            acao()
            return estado.get("job") is not None
        estado["job"] = GLib.timeout_add(60, passo)
        return False

    def _variantes(self, b, letras, estado):
        estado["job"] = None
        estado["usou"] = True
        b.remove_css_class("apertada")
        pop = Gtk.Popover(has_arrow=False, position=Gtk.PositionType.TOP, autohide=True)
        pop.set_parent(b)
        cx = Gtk.Box(spacing=6)
        cx.add_css_class("tv-pop")
        for l in letras:
            l = l.upper() if (self.shift or self.caps) else l
            v = Gtk.Button(label=l, focusable=False)
            v.add_css_class("tv-var")
            v.connect("clicked", lambda _v, l=l: (pop.popdown(), self._digita(l)))
            cx.append(v)
        pop.set_child(cx)
        pop.connect("closed", lambda *_: GLib.idle_add(lambda: (pop.unparent(), False)[1]))
        pop.popup()
        return False

    def _teclas(self):
        cx = self.linhas
        ch = cx.get_first_child()
        while ch is not None:
            nx = ch.get_next_sibling()
            cx.remove(ch)
            ch = nx
        alto = self.shift or self.caps
        if self.pagina == "letras":
            fileiras = LETRAS
        else:
            fileiras = SIMBOLOS if self.pagina == "simbolos" else SIMBOLOS2
        for n, fileira in enumerate(fileiras):
            lin = Gtk.Box(spacing=6, homogeneous=False)
            if n == 2:
                if self.pagina == "letras":
                    cls = ("esp", "caps") if self.caps else (("esp", "shift-on") if self.shift else ("esp",))
                    lin.append(self._tecla("", self._shift, 1.5, cls, icone="keyboard_capslock" if self.caps
                                           else "arrow_upward"))
                else:
                    outra = "simbolos2" if self.pagina == "simbolos" else "simbolos"
                    lin.append(self._tecla("=\\<" if self.pagina == "simbolos" else "?123",
                                           lambda o=outra: self._pagina(o), 1.5, ("esp",)))
            for ch_ in fileira:
                t = ch_.upper() if alto and self.pagina == "letras" else ch_
                lin.append(self._tecla(t, lambda t=t: self._digita(t), 1.0, (),
                                       variantes=ACENTOS.get(ch_.lower())))
            if n == 2:
                lin.append(self._tecla("", self._apaga, 1.5, ("esp",), icone="backspace", repete=True))
            cx.append(lin)
        lin = Gtk.Box(spacing=6)
        lin.append(self._tecla("?123" if self.pagina == "letras" else "ABC",
                               lambda: self._pagina("simbolos" if self.pagina == "letras" else "letras"), 1.6,
                               ("esp",)))
        lin.append(self._tecla(",", lambda: self._digita(","), 1.0, ("esp",)))
        lin.append(self._tecla("Português", lambda: self._digita(" "), 5.0, ("esp",)))
        lin.append(self._tecla(".", lambda: self._digita("."), 1.0, ("esp",), variantes=ACENTOS["."]))
        lin.append(self._tecla("", self._enter, 1.6, ("esp", "ok"), icone="keyboard_return"))
        cx.append(lin)

    # ---------------------------------------------------------------- teclas
    def _shift(self):
        agora = time.time()
        if self.caps:
            self.caps = self.shift = False
        elif self.shift and agora - self._shift_t < 0.45:
            self.caps = True  # dois toques: caps lock
        else:
            self.shift = not self.shift
        self._shift_t = agora
        self._teclas()

    def _pagina(self, p):
        self.pagina = p
        self._teclas()

    def _digita(self, txt):
        alvo = None if self.externo else self._campo()
        if alvo is None:
            if not (self.im and self.im.escreve(txt)):
                self._wtype([txt])
        else:
            f = alvo[1]
            if isinstance(f, Gtk.TextView):
                f.get_buffer().insert_interactive_at_cursor(txt, -1, True)
            else:
                if f.get_selection_bounds():
                    f.delete_selection()
                pos = f.get_position()
                novo = f.insert_text(txt, pos)  # PyGObject: (texto, posicao) -> nova posicao
                f.set_position(novo if isinstance(novo, int) else pos + len(txt))
        if self.shift and not self.caps and self.pagina == "letras":
            self.shift = False
            self._teclas()

    def _apaga(self):
        alvo = None if self.externo else self._campo()
        if alvo is None:
            if not (self.im and self.im.apaga()):
                self._wtype(["-k", "BackSpace"])
            return
        f = alvo[1]
        if isinstance(f, Gtk.TextView):
            buf = f.get_buffer()
            if not buf.delete_selection(True, True):
                it = buf.get_iter_at_mark(buf.get_insert())
                buf.backspace(it, True, True)
            return
        if f.get_selection_bounds():
            f.delete_selection()
            return
        pos = f.get_position()
        if pos > 0:
            f.delete_text(pos - 1, pos)

    def _enter(self):
        alvo = None if self.externo else self._campo()
        if alvo is None:
            self._wtype(["-k", "Return"])
            return
        f = alvo[1]
        if isinstance(f, Gtk.TextView):
            f.get_buffer().insert_interactive_at_cursor("\n", -1, True)
        else:
            f.activate() if hasattr(f, "activate") else None
            f.emit("activate")

    def _wtype(self, args):
        try:
            subprocess.Popen(["wtype", *(args if args[0].startswith("-") else ["--", *args])],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as e:
            print("teclado: wtype", e, flush=True)

    # ---------------------------------------------------------------- mostrar
    def mostra(self, sim):
        if not sim and self.apertadas > 0 and self.visivel:
            if not getattr(self, "_esconde_job", None):
                def tenta():
                    self._esconde_job = None
                    self.mostra(False)
                    return False
                self._esconde_job = GLib.timeout_add(250, tenta)
            return
        if sim == self.visivel:
            return
        self.visivel = sim
        if self.win is None:
            if not sim:
                return
            self._janela()
        if sim:
            self.shift, self.caps, self.pagina = False, False, "letras"
            self._teclas()
            self._sobe_paineis(True)
            self.app._mostra_suave(self.win)
        else:
            self.externo = False
            self.manual = False
            self._sobe_paineis(False)
            self.app._esconde_suave(self.win)

    def _sobe_paineis(self, sim):
        """Paineis flutuantes do canto (Ajustes, Casa...) sobem para o campo nao ficar debaixo do teclado."""
        LS = getattr(__import__("__main__"), "LS", None)
        if not LS:
            return
        if sim:
            for w in self.app.get_windows():
                if w is not self.win and w.get_visible() and getattr(w, "_acima_da_barra", False):
                    m = LS.get_margin(w, LS.Edge.BOTTOM)
                    self.margens[w] = m
                    LS.set_margin(w, LS.Edge.BOTTOM, self.altura + 6)
        else:
            for w, m in self.margens.items():
                LS.set_margin(w, LS.Edge.BOTTOM, m)
            self.margens = {}


def _icone(nome):
    l = Gtk.Label(label=nome)
    l.add_css_class("icone")
    return l
