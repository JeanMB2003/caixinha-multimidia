"""
drawer_ui - gaveta de apps (como o launcher do ChromeOS), aberta pelo botao ○ da barra fora da tela inicial.

 - Busca no topo (filtra pelo nome, inclusive dentro das pastas) e grade de 5 colunas que rola na vertical.
 - Tocar: abre o app (ou a pasta). Segurar: o app levanta; soltar sem mexer abre o menu do app (o mesmo da barra);
   arrastar muda a ordem; soltar em cima de outro app cria uma pasta (ou entra na pasta).
 - Pasta: abre por cima da grade, com o nome editavel. Segurar um app dentro dela: menu com "Tirar da pasta".
 - Ordem e pastas em /var/lib/multimidia/drawer.json (apps novos entram no fim; desinstalados saem sozinhos).
"""
import json
import os
import subprocess
import time
import uuid

from gi.repository import GLib, Gtk, Pango

import rapida_ui
import tema

CONF = "/var/lib/multimidia/drawer.json"
_DEITADA = tema._tela[0] > tema._tela[1]  # tema.inicia ja rodou quando a gaveta e importada
COLS = 4  # no maximo 4 colunas (mais que isso cansa a vista, mesmo na tela deitada)
LARG = 520  # mesma largura dos outros flutuantes da barra
CW = (LARG - 36) // COLS  # coluna
CH = 108  # linha
REORDENA_MS = 320  # parado nesse vao por esse tempo: os outros abrem espaco (antes disso da para cair em cima)
SEGURA_MS = 450

ALT = (tema._tela[1] - 210) if _DEITADA else 5 * CH  # deitada: a altura toda da tela (rola)  # altura fixa da grade (nao encolhe na busca / com poucos apps)

CSS = """
.dr-painel { padding: 10px 18px 10px 18px; }
entry.dr-busca { border-radius: 0; min-height: 36px; padding: 0 6px; border: none; box-shadow: none;
                 background: none; color: white; font-size: 15px; }
entry.dr-busca image { color: alpha(white, 0.7); }
entry.dr-busca:focus, entry.dr-busca:focus-within, entry.dr-busca:focus-visible,
entry.dr-busca > text:focus, entry.dr-busca > text:focus-visible { outline: none; box-shadow: none; border: none; }
.dr-sep { min-height: 1px; background: alpha(white, 0.12); margin: 0 4px 6px 4px; }
.dr-tile { padding: 12px 0 0 0; }  /* folga em cima: o circulo de "vai virar pasta" nao e cortado na 1a linha */
/* so o circulo principal do bloco (">"): os iconezinhos dentro da pasta nunca ganham efeito */
.dr-tile > .nb-circ, .dr-tile > .dr-pasta-circ { transition: box-shadow 150ms ease, transform 120ms ease, filter 100ms ease; }
.dr-tile.apertado > .nb-circ, .dr-tile.apertado > .dr-pasta-circ { filter: brightness(0.82); }
.dr-tile.levantado > .nb-circ, .dr-tile.levantado > .dr-pasta-circ { transform: scale(1.1); }
/* em cima de outro app: um circulo claro maior, centrado atras dele (vai virar pasta) */
.dr-tile.alvo > .nb-circ, .dr-tile.alvo > .dr-pasta-circ { box-shadow: 0 0 0 10px alpha(white, 0.22); }
.dr-nome { font-size: 14px; color: alpha(white, 0.92); margin-top: 6px; }
.dr-pasta-circ { border-radius: 999px; min-width: 64px; min-height: 64px; background: alpha(white, 0.16); }
.dr-pasta-circ .nb-circ { min-width: 24px; min-height: 24px; }
.dr-pasta-circ .nb-circ .icone { font-size: 13px; }
.dr-pasta { background: alpha(white, 0.10); border-radius: 24px; padding: 12px 0 8px 0;
            border: 1px solid alpha(white, 0.08); }
entry.dr-pasta-nome { background: none; border: none; box-shadow: none; color: white; font-size: 16px;
                      font-weight: 500; min-height: 36px; margin: 0 24px; border-radius: 10px; }
entry.dr-pasta-nome:focus-within { background: alpha(white, 0.10); }
.dr-vazio { font-size: 15px; color: alpha(white, 0.6); padding: 30px; }
"""


def _le():
    try:
        d = json.load(open(CONF))
        itens = [i for i in d.get("itens", []) if isinstance(i, str)]
        pastas = {k: {"nome": str(v.get("nome") or ""), "apps": [a for a in v.get("apps", [])
                                                                       if isinstance(a, str)]}
                  for k, v in (d.get("pastas") or {}).items() if isinstance(v, dict)}
        return itens, pastas
    except (OSError, ValueError, AttributeError):
        return [], {}


def _sem_acento(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", (t or "").lower()) if unicodedata.category(c) != "Mn")


def _bate(busca, nome):
    """Como no Android: a busca casa com o comeco de alguma palavra do nome ("k" acha Kate/KDE, nao Links)."""
    b = _sem_acento(busca)
    palavras = _sem_acento(nome).replace("-", " ").replace(".", " ").split()
    return any(p.startswith(b) for p in palavras) or _sem_acento(nome).startswith(b)


class Drawer:
    def __init__(self, c):
        self.c = c
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        self.itens, self.pastas = _le()
        self.win, p = rapida_ui.janela_painel(c, "drawer", largura=LARG, fechar=self.fecha)
        p.set_halign(Gtk.Align.START)
        p.set_margin_start(14)
        p.set_margin_end(0)
        p.add_css_class("dr-painel")
        self.painel = p
        self.busca = Gtk.SearchEntry(placeholder_text="Buscar apps")
        self.busca.add_css_class("dr-busca")
        self.busca.connect("search-changed", lambda *_: self.monta())
        self.busca.connect("activate", lambda *_: self._abre_primeiro())
        # sem foco sozinho ao abrir: so quando tocar nele
        self.busca.set_focusable(False)
        gb = Gtk.GestureClick()
        gb.connect("pressed", lambda *_: (self.busca.set_focusable(True), self.busca.grab_focus()))
        self.busca.add_controller(gb)
        p.append(self.busca)
        sep = Gtk.Box()
        sep.add_css_class("dr-sep")
        p.append(sep)

        # tudo = grade (rola na vertical) + pasta aberta por cima + camada do app levantado (acima de tudo)
        self.tudo = Gtk.Overlay()
        self.sobre = Gtk.Overlay()
        self.vista = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                        vscrollbar_policy=Gtk.PolicyType.AUTOMATIC, overlay_scrolling=True,
                                        height_request=ALT, kinetic_scrolling=False)
        self.faixa = Gtk.Fixed()
        self.vista.set_child(self.faixa)
        self.sobre.set_child(self.vista)
        self.vazio = Gtk.Label(label="Nenhum app encontrado", visible=False, valign=Gtk.Align.START)
        self.vazio.add_css_class("dr-vazio")
        self.sobre.add_overlay(self.vazio)
        self.tudo.set_child(self.sobre)
        sc = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL)
        sc.connect("scroll", lambda _c, _dx, dy: (self._para_inercia(), self._rola(self._rol() + dy * 60), True)[2])
        self.sobre.add_controller(sc)

        self.pasta_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, visible=False,
                                 halign=Gtk.Align.START, valign=Gtk.Align.START)
        self.pasta_box.add_css_class("dr-pasta")
        self.pasta_nome = Gtk.Entry(xalign=0.5, placeholder_text="Sem nome")
        self.pasta_nome.add_css_class("dr-pasta-nome")
        self.pasta_nome.connect("changed", lambda e: self._renomeia(e.get_text()))
        self.pasta_nome.connect("activate", lambda *_: (self.pasta_nome.set_focusable(False), self.win.set_focus(None)))
        self.pasta_nome.set_focusable(False)
        self.pasta_box.append(self.pasta_nome)
        self.pasta_rola = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True,
                                             max_content_height=4 * CH)
        self.pasta_fixa = Gtk.Fixed()
        self.pasta_rola.set_child(self.pasta_fixa)
        self.pasta_box.append(self.pasta_rola)
        self.tudo.add_overlay(self.pasta_box)
        self.pasta_aberta = None
        self.ptiles, self.ppos = {}, {}

        self.camada = Gtk.Fixed(can_target=False)
        self.tudo.add_overlay(self.camada)
        g = Gtk.GestureDrag()
        g.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        g.connect("drag-begin", self._comeca)
        g.connect("drag-update", self._mexe)
        g.connect("drag-end", self._termina)
        self.tudo.add_controller(g)
        p.append(self.tudo)

        self.tiles = {}
        self.pos = {}
        self._ini = self._ptr = (0, 0)
        self._apertado = self._seg = None
        self.pegado = self.pegado_p = self.fant = None
        self._modo = None
        self._assin = None
        self._v = None
        self._amostras = []
        self.menu_vivo = False
        GLib.timeout_add(2500, self._pre)  # monta antes: abrir fica instantaneo

    def _pre(self):
        try:
            self.monta()
        except Exception as e:  # noqa: BLE001 - catalogo ainda carregando: monta ao abrir
            print("drawer: pre", e, flush=True)
        return False

# ---------------------------------------------------------------- dados
    def _grava(self):
        try:
            with open(CONF + ".tmp", "w") as f:
                json.dump({"itens": self.itens, "pastas": self.pastas}, f, ensure_ascii=False)
            os.replace(CONF + ".tmp", CONF)
        except OSError as e:
            print("drawer:", e, flush=True)

    def _sincroniza(self):
        """Apps instalados agora x ordem salva: novos no fim, removidos saem, pasta com 1 app desfaz."""
        validos = [a.id for a in self.c.cat.lista() if not a.atalho]
        conj = set(validos)
        for k, p in list(self.pastas.items()):
            p["apps"] = [a for a in p["apps"] if a in conj]
        novos = []
        vistos = set()
        for i in self.itens:
            if i.startswith("pasta:"):
                k = i[6:]
                p = self.pastas.get(k)
                if not p or not p["apps"]:
                    self.pastas.pop(k, None)
                    continue
                if len(p["apps"]) == 1:
                    a = p["apps"][0]
                    self.pastas.pop(k, None)
                    if a not in vistos:
                        novos.append(a)
                        vistos.add(a)
                    continue
                novos.append(i)
                vistos.update(p["apps"])
            elif i in conj and i not in vistos:
                novos.append(i)
                vistos.add(i)
        novos += [a for a in validos if a not in vistos]
        self.pastas = {k: v for k, v in self.pastas.items() if "pasta:" + k in novos}
        mudou = novos != self.itens
        self.itens = novos
        if mudou:
            self._grava()

    # ---------------------------------------------------------------- abrir / fechar
    def aberto(self):
        return self.win.get_visible() and not getattr(self.win, "_saindo", False)

    def abre(self):
        rapida_ui.fecha_tudo(self.c)
        m = getattr(self.c, "_menu_app_win", None)
        if m is not None and m.get_visible():  # menu de um app da barra aberto: sai (a gaveta nao fica por baixo)
            self.c._esconde_suave(m)
        self.c.fechar_flutuante()
        if self.busca.get_text():
            self.busca.set_text("")
        self.busca.set_focusable(False)
        self._fecha_pasta(remonta=False)
        self.monta()
        self._para_inercia()
        self._rola(0)
        c = self.c
        if getattr(c, "_barra_auto", False) and hasattr(c, "_barra_desliza"):
            c._barra_desliza(True)  # com a gaveta aberta a doca fica a vista (ex.: aberta pela tecla Windows)
            c._barra_agenda_some()
        c._mostra_suave(self.win)
        GLib.idle_add(lambda: (self.win.set_focus(None), False)[1])

    def fecha(self):
        self._fecha_pasta()
        self.c._esconde_suave(self.win)

    def alterna(self):
        self.fecha() if self.aberto() else self.abre()

    def _abre_app(self, ident):
        self.fecha()
        GLib.timeout_add(60, lambda: (self.c.abrir(ident), False)[1])

    def _abre_primeiro(self):
        if self._visiveis:
            i = self._visiveis[0]
            if not i.startswith("pasta:"):
                self._abre_app(i)

    # ---------------------------------------------------------------- montagem
    def _filtro(self):
        return self.busca.get_text().strip().lower()

    def _tile(self, item, menu=True):
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, width_request=CW, height_request=CH)
        b.add_css_class("dr-tile")
        b._item = item
        if menu:  # botao direito do mouse: o mesmo menu de segurar
            dr = Gtk.GestureClick(button=3)
            dr.connect("pressed", lambda *_x: self._menu_de(b))
            b.add_controller(dr)
        if item.startswith("pasta:"):
            p = self.pastas[item[6:]]
            circ = Gtk.Box(halign=Gtk.Align.CENTER)
            circ.add_css_class("dr-pasta-circ")
            gr = Gtk.Grid(row_spacing=3, column_spacing=3, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER,
                          hexpand=True)
            for k, a in enumerate(p["apps"][:4]):
                gr.attach(rapida_ui.circulo_app(self.c.cat.apps.get(a), 24, 13), k % 2, k // 2, 1, 1)
            circ.append(gr)
            nome = p["nome"] or "Sem nome"
        else:
            app = self.c.cat.apps.get(item)
            circ = rapida_ui.circulo_app(app, 64, 34)
            nome = app.nome if app else item
        b.append(circ)
        n = Gtk.Label(label=nome, ellipsize=Pango.EllipsizeMode.END, max_width_chars=9)
        n.add_css_class("dr-nome")
        b.append(n)
        return b

    def _slot(self, k):
        r, col = divmod(k, COLS)
        return col * CW, r * CH

    def monta(self, forca=False):
        self._sincroniza()
        f = self._filtro()
        if f:  # busca: lista corrida, inclusive o que esta dentro das pastas
            todos = []
            for i in self.itens:
                todos += self.pastas[i[6:]]["apps"] if i.startswith("pasta:") else [i]
            vis = [i for i in todos if _bate(f, self.c.cat.apps[i].nome)]
        else:
            vis = list(self.itens)
        self._visiveis = vis
        assin = (tuple(vis), json.dumps(self.pastas, sort_keys=True),
                 tuple((self.c.cat.apps[i].nome, id(self.c.cat.apps[i])) for i in vis if i in self.c.cat.apps))
        if assin == self._assin and not forca:  # nada mudou: reaproveita (abrir fica instantaneo)
            for t in self.tiles.values():
                t.set_opacity(1)
            return
        self._assin = assin
        rapida_ui.M.limpa(self.faixa)
        self.tiles, self.pos = {}, {}
        for k, i in enumerate(vis):
            t = self._tile(i)
            x, y = self._slot(k)
            self.faixa.put(t, x, y)
            self.tiles[i] = t
            self.pos[i] = (x, y)
        linhas = max(1, (len(vis) + COLS - 1) // COLS)
        self.faixa.set_size_request(COLS * CW, linhas * CH)
        self.vazio.set_visible(not vis)

    # ---------------------------------------------------------------- rolagem (com inercia, como no ChromeOS)
    def _rol(self):
        return self.vista.get_vadjustment().get_value()

    def _rola(self, v):
        a = self.vista.get_vadjustment()
        a.set_value(max(0, min(v, a.get_upper() - a.get_page_size())))

    def _para_inercia(self):
        self._v = None

    def _inercia(self, v):
        if abs(v) < 80:
            return
        self._v = v
        t0 = {}

        def passo(_w, clock):
            if self._v is None:
                return False
            t = clock.get_frame_time() / 1e6
            dt = t - t0.get("t", t)
            t0["t"] = t
            if dt <= 0:
                return True
            antes = self._rol()
            self._rola(antes + self._v * dt)
            self._v *= 0.045 ** dt
            if abs(self._v) < 25 or (dt > 0 and abs(self._rol() - antes) < 0.01):
                self._v = None
                return False
            return True
        self.vista.add_tick_callback(passo)

    # ---------------------------------------------------------------- toque / segurar / arrastar
    def _sob(self, x, y, menos=None):
        w = self.vista.pick(x, y, Gtk.PickFlags.DEFAULT)
        while w is not None and not hasattr(w, "_item"):
            w = w.get_parent()
        return None if w is None or w is menos else w

    def _rect(self, w):
        """Retangulo de w nas coordenadas de self.tudo."""
        r = w.translate_coordinates(self.tudo, 0, 0)
        if not r:
            return 0, 0, 0, 0
        return r[-2], r[-1], w.get_width(), w.get_height()

    def _dentro(self, w, x, y):
        rx, ry, rw, rh = self._rect(w)
        return rx <= x < rx + rw and ry <= y < ry + rh

    def _sob_pasta(self, x, y):
        r = self.tudo.translate_coordinates(self.pasta_fixa, x, y)
        if not r:
            return None
        w = self.pasta_fixa.pick(r[-2], r[-1], Gtk.PickFlags.DEFAULT)
        while w is not None and not hasattr(w, "_item"):
            w = w.get_parent()
        return w

    def _comeca(self, g, x, y):
        self._para_inercia()
        self._antes_pasta = None  # (itens, pastas, pasta) de antes de puxar um app para fora da pasta
        self._ini = self._ptr = (x, y)
        self._movido = False
        self._rol0 = self._rol()
        self._alvo = None
        self._amostras = [(time.monotonic(), y)]
        self._apertado = None
        if self.pasta_aberta is not None:
            if self._dentro(self.pasta_nome, x, y):  # o nome da pasta: deixa o campo receber o toque
                self._modo = None
                g.set_state(Gtk.EventSequenceState.DENIED)
                self.pasta_nome.set_focusable(True)
                self.pasta_nome.grab_focus()
                return
            self._modo = "pasta" if self._dentro(self.pasta_box, x, y) else "fora"
            if self._modo == "pasta":
                self._apertado = self._sob_pasta(x, y)
        else:
            self._modo = "grade"
            self._apertado = self._sob(x, y)
        g.set_state(Gtk.EventSequenceState.CLAIMED)
        if self._apertado is not None:
            self._apertado.add_css_class("apertado")
            self._seg = GLib.timeout_add(SEGURA_MS, self._segurou)

    def _cancela_seg(self):
        if self._seg:
            GLib.source_remove(self._seg)
            self._seg = None

    def _na_tela(self, x, y):
        """Coordenadas de self.tudo -> tela (a janela da gaveta ocupa a tela toda, como a das zonas)."""
        r = self.tudo.translate_coordinates(self.win, x, y)
        return (r[-2], r[-1]) if r else (x, y)

    def _levanta(self, t):
        """Copia do app que segue o dedo - na camada das zonas (acima de tudo): nao e cortada na borda da
        gaveta e e a mesma do comeco ao fim do arrasto (dentro da gaveta, na tela, voltando)."""
        fx, fy, _w, _h = self._rect(t)
        self._agarre = (self._ptr[0] - fx, self._ptr[1] - fy)
        self.fant = self._tile(t._item, menu=False)
        self.fant.set_can_target(False)
        self.fant.add_css_class("levantado")
        self.c.zonas.segura(self.fant, *self._na_tela(fx, fy), self._agarre)
        t.set_opacity(0)
        self._arrastou = False

    def _segurou(self):
        self._seg = None
        t = self._apertado
        if t is None or self._movido:
            return False
        t.remove_css_class("apertado")
        if self._modo == "pasta":
            self.pegado_p = t._item
            self._levanta(t)
            return False
        if self._filtro():  # na busca nao ha ordem para mexer: segurar so abre o menu
            self._menu_de(t)
            self._apertado = None
            return False
        self.pegado = t._item
        self._ordem0 = list(self.itens)
        self._ins = self.itens.index(self.pegado)
        self._levanta(t)
        return False

    def _mexe(self, _g, dx, dy):
        if self._modo is None:
            return
        self._ptr = (self._ini[0] + dx, self._ini[1] + dy)
        x, y = self._ptr
        segurando = self.pegado is not None or self.pegado_p is not None
        if not segurando:
            if not self._movido and dx * dx + dy * dy > 144:
                self._movido = True
                self._cancela_seg()
                if self._apertado is not None:
                    self._apertado.remove_css_class("apertado")
            if self._movido and self._modo == "grade":
                self._rola(self._rol0 - dy)  # rolar a grade com o dedo
                self._amostras.append((time.monotonic(), y))
                self._amostras = self._amostras[-8:]
            return
        if not self._arrastou and dx * dx + dy * dy < 100:
            return
        self._arrastou = True
        self.c.zonas.poe(*self._na_tela(x - self._agarre[0], y - self._agarre[1]))
        if self.pegado is not None and self._tela(x, y):
            return
        if self.pegado_p is not None:
            if not self._dentro(self.pasta_box, x, y):
                self._puxa_fora()  # arrastou para fora da pasta: o app sai e continua no dedo, na grade
            else:
                self._reordena_pasta(x, y)
            return
        self._mexe_grade(x, y)

    def _tela(self, x, y):
        """App da grade arrastado para fora da gaveta: vai para a tela (zonas cheia / cima / baixo).
        Voltando para dentro da gaveta, continua o arrasto normal. Devolve True enquanto esta na tela."""
        z = self.c.zonas
        r = self.tudo.translate_coordinates(self.win, x, y)
        sx, sy = (r[-2], r[-1]) if r else (x, y)
        fora = not self._dentro(self.painel, x, y)
        pode = not self.pegado.startswith("pasta:") and not self._filtro()
        if fora and pode and not z.ativo():
            # saiu da gaveta: o icone passa para a camada das zonas; a gaveta continua a vista como esta
            self._cancela_reord()
            if self._alvo is not None:
                self._alvo.remove_css_class("alvo")
                self._alvo = None
            z.comeca(self.pegado)  # a mesma copia continua seguindo o dedo, agora com as zonas
        if z.ativo():
            z.mexe(sx, sy)
            return True
        return False

    def _mexe_grade(self, x, y):
        # perto da borda de cima / de baixo: a grade rola sozinha
        h = self.vista.get_height()
        if y < 40:
            self._rola(self._rol() - 14)
        elif y > h - 40:
            self._rola(self._rol() + 14)
        # em cima do centro de outro app: vira pasta (o app pegado nao pode ser pasta)
        alvo = None
        sob = self._sob(x, y, self.tiles.get(self.pegado))
        if sob is not None and not self.pegado.startswith("pasta:"):
            sx, sy = self.pos[sob._item]
            cx, cy = sx + CW / 2, sy - self._rol() + 44
            if (x - cx) ** 2 + (y - cy) ** 2 < 36 ** 2:
                alvo = sob
        if alvo is not self._alvo:
            if self._alvo is not None:
                self._alvo.remove_css_class("alvo")
            if alvo is not None:
                alvo.add_css_class("alvo")
            self._alvo = alvo
        if alvo is not None:
            self._cancela_reord()
            return
        # senao: abre espaco onde vai cair (depois de parar um pouco ali)
        fy = y + self._rol()
        k = int(max(0, min(len(self.itens) - 1, (fy // CH) * COLS + min(COLS - 1, max(0, x // CW)))))
        if k != self._ins and k != getattr(self, "_k_pend", None):
            self._cancela_reord()
            self._k_pend = k
            self._reord = GLib.timeout_add(REORDENA_MS, self._reordena)

    def _cancela_reord(self):
        if getattr(self, "_reord", None):
            GLib.source_remove(self._reord)
        self._reord = None
        self._k_pend = None

    def _reordena(self):
        k = self._k_pend
        self._reord = None
        self._k_pend = None
        if self.pegado is None or k is None:
            return False
        if k != self._ins:
            self._ins = k
            outros = [i for i in self._ordem0 if i != self.pegado]
            ordem = outros[:k] + [self.pegado] + outros[k:]
            for n, i in enumerate(ordem):
                sx, sy = self._slot(n)
                if self.pos.get(i) != (sx, sy):
                    self.faixa.move(self.tiles[i], sx, sy)
                    self.pos[i] = (sx, sy)
            self.itens = ordem
        return False

    def _volta_pasta(self, monta=True):
        """Desfaz o "puxar para fora da pasta" deste arrasto. Devolve a pasta (ou None se nao veio de uma)."""
        antes, self._antes_pasta = getattr(self, "_antes_pasta", None), None
        if antes is None:
            return None
        self.itens, self.pastas, k = antes
        self._grava()
        if monta:
            self.monta(forca=True)
        return k if "pasta:" + k in self.itens else None

    def _destino(self, t):
        """Canto do tile t no lugar dele na grade, em coordenadas da tela (janela da gaveta)."""
        if t is None:
            return None
        sx, sy = self.pos.get(t._item, (0, 0))  # posicao nova (a alocacao do Fixed ainda nao foi refeita)
        r = self.faixa.translate_coordinates(self.win, sx, sy)
        return (r[-2], r[-1]) if r else None

    def _solta_fant(self):
        if self.fant is not None:
            if not self.c.zonas.ativo():  # na tela: quem tira a copia e a camada (deslize / abrir)
                self.c.zonas.solta()
            self.fant = None

    def _termina(self, _g, _dx, _dy):
        self._cancela_seg()
        t, self._apertado = self._apertado, None
        if t is not None:
            t.remove_css_class("apertado")
        modo, self._modo = self._modo, None
        if modo is None:
            return
        if modo == "fora":
            if not self._movido:
                self._fecha_pasta()  # tocar fora da pasta fecha a pasta
            return
        if modo == "pasta":
            item, self.pegado_p = self.pegado_p, None
            if item is None:
                if t is not None and not self._movido:
                    self._abre_app(t._item)
                return
            self._solta_fant()
            if item in self.ptiles:
                self.ptiles[item].set_opacity(1)
            if not self._arrastou:
                self._menu_pasta(self.ptiles[item])
            else:
                self._grava()
                self._pasta_monta()
            return
        if self.pegado is None:
            if t is not None and not self._movido:  # toque
                i = t._item
                if i.startswith("pasta:"):
                    self._abre_pasta(i[6:])
                else:
                    self._abre_app(i)
            elif self._movido and len(self._amostras) > 1:  # soltou rolando: continua com inercia
                agora = time.monotonic()
                am = [a for a in self._amostras if agora - a[0] < 0.12] or self._amostras[-2:]
                if len(am) > 1 and am[-1][0] > am[0][0]:
                    self._inercia(-(am[-1][1] - am[0][1]) / (am[-1][0] - am[0][0]))
            return
        self._cancela_reord()
        item, self.pegado = self.pegado, None
        self._solta_fant()
        z = self.c.zonas
        if z.ativo() and z.zona in (None, "cancela"):  # cancelou: o app desliza de volta ao lugar dele
            self.itens = self._ordem0
            if self._alvo is not None:
                self._alvo.remove_css_class("alvo")
                self._alvo = None
            self.painel.set_opacity(1)
            k = self._volta_pasta()
            if k is not None:  # veio de uma pasta: ela volta como estava e o app desliza para dentro dela
                t = self.tiles.get("pasta:" + k)
                z.volta(self._destino(t), lambda: None)
                return
            for n, i in enumerate(self.itens):
                if i in self.tiles and self.pos.get(i) != self._slot(n):
                    self.faixa.move(self.tiles[i], *self._slot(n))
                    self.pos[i] = self._slot(n)
            t = self.tiles.get(item)
            z.volta(self._destino(t), lambda: t is not None and t.set_opacity(1))
            return
        if item in self.tiles:
            self.tiles[item].set_opacity(1)
        if z.ativo():  # soltou na tela: abre la (a ordem da gaveta fica como estava)
            ident, zona = z.termina()
            self.itens = self._ordem0
            self._volta_pasta(monta=False)  # abriu na tela: o app continua na pasta dele
            if self._alvo is not None:
                self._alvo.remove_css_class("alvo")
                self._alvo = None
            if ident and zona:
                self._fecha_pasta(remonta=False)
                self.win.set_visible(False)  # ja estava invisivel (fechou ao sair): sem fade
                self.painel.set_opacity(1)
                GLib.timeout_add(80, lambda: (self.c.abrir_na_metade(ident, zona) if zona in ("cima", "baixo")
                                              else self.c.abrir(ident), False)[1])
                self.monta(forca=True)
            else:  # cancelou: a gaveta (que so ficou invisivel) reaparece como estava - sem remontar a grade
                for n, i in enumerate(self.itens):
                    if i in self.tiles and self.pos.get(i) != self._slot(n):
                        self.faixa.move(self.tiles[i], *self._slot(n))
                        self.pos[i] = self._slot(n)
                self._reaparece()
            return
        alvo, self._alvo = self._alvo, None
        if alvo is not None:
            alvo.remove_css_class("alvo")
        if not self._arrastou:  # segurou e soltou: menu
            self.itens = self._ordem0
            self._menu_de(self.tiles[item])
            return
        if alvo is not None:  # soltou em cima de outro: pasta
            self.itens = [i for i in self.itens if i != item]
            a = alvo._item
            if a.startswith("pasta:"):
                self.pastas[a[6:]]["apps"].append(item)
            else:
                k = uuid.uuid4().hex[:8]
                self.pastas[k] = {"nome": "", "apps": [a, item]}
                self.itens[self.itens.index(a)] = "pasta:" + k
        self._grava()
        self.monta()

    # ---------------------------------------------------------------- menu do app (o mesmo da barra)
    def _reaparece(self):
        # parte de onde o painel esta: se a gaveta continuou a vista durante o arrasto, nada muda (nao pisca)
        de = self.painel.get_opacity()
        if de >= 0.99:
            self.painel.set_opacity(1)
            return
        t0 = {}

        def passo(_w, clock):
            agora = clock.get_frame_time() / 1e6
            t0.setdefault("t", agora)
            p = min(1.0, (agora - t0["t"]) / 0.15)
            self.painel.set_opacity(de + (1 - de) * (1 - (1 - p) ** 3))
            return p < 1
        self.painel.add_tick_callback(passo)
        GLib.timeout_add(400, lambda: (self.painel.set_opacity(1), False)[1])  # garante

    def _menu_de(self, tile, extras=None):
        i = tile._item
        if i.startswith("pasta:"):
            self._abre_pasta(i[6:])
            return
        M = rapida_ui.M
        app = self.c.cat.apps.get(i)
        mais = []
        if app is not None and not app.atalho and i not in M.PAGINAS:
            mais.append(("minimize", "Abrir minimizado", lambda: self._minimizado(i)))
        extras = mais + (extras or [])
        import appinfo_ui
        self.menu_vivo = True  # tocar fora do menu fecha so o menu (ver rapida_ui.fecha_tudo)
        appinfo_ui.menu_app(self.c, tile, i, extras=extras, compacto=True)
        w = getattr(self.c, "_menu_app_win", None)
        if w is not None and not getattr(w, "_vigia_drawer", False):
            w._vigia_drawer = True

            def mudou(*_):
                if not w.get_visible():
                    GLib.timeout_add(400, lambda: (setattr(self, "menu_vivo", False), False)[1])
            w.connect("notify::visible", mudou)

    def _minimizado(self, ident):
        """Abre o app por tras: ele vai para o espaco dele e a tela continua onde estava."""
        M, c = rapida_ui.M, self.c
        app = c.cat.apps.get(ident)
        interno = next((a for a in M.APPS if a[0] == ident), None)
        cmd = interno[4] if interno else (app.cmd if app else None)
        rx = M.APP_RX.get(ident) or (app.rx if app else None)
        self.fecha()
        if not cmd or not rx:
            c.abrir(ident)
            return
        if any(M.rx_casa(rx, a) for a in M.app_ids_abertos()):
            return  # ja aberto: continua onde esta
        log = open(f"/var/log/multimidia/app-{ident}.log", "ab")
        env = {k: v for k, v in os.environ.items() if k != "LD_PRELOAD"}
        subprocess.Popen(cmd, stdout=log, stderr=log, start_new_session=True, env=env)
        t0 = time.time()

        def espera():
            if any(M.rx_casa(rx, a) for a in M.app_ids_abertos()):
                M.sway_lote(f'[app_id="{rx}"] move container to workspace {ident}',
                            f'[class="{rx}"] move container to workspace {ident}')
                GLib.timeout_add(300, lambda: (c.barra_nova.atualiza(forca=True), False)[1])
                return False
            return time.time() - t0 < 20
        GLib.timeout_add(250, espera)

    # ---------------------------------------------------------------- pastas (como no ChromeOS)
    def _abre_pasta(self, k):
        p = self.pastas.get(k)
        if not p:
            return
        self.pasta_aberta = k
        self._pasta_monta()
        self.pasta_nome.set_focusable(False)
        self._sem_renomear = True
        self.pasta_nome.set_text(p["nome"])
        self._sem_renomear = False
        # abre em cima de onde a pasta esta (centrada no icone, sem sair da gaveta)
        t = self.tiles.get("pasta:" + k)
        tx, ty, tw, _th = self._rect(t) if t is not None else (0, 0, CW, 0)
        larg = self._pcols * CW
        linhas = min(4, (len(p["apps"]) + self._pcols - 1) // self._pcols)
        alt = 12 + 36 + 6 + linhas * CH + 8
        W, H = self.tudo.get_width() or COLS * CW, self.tudo.get_height() or ALT
        self.pasta_box.set_margin_start(int(max(0, min(W - larg, tx + tw / 2 - larg / 2))))
        self.pasta_box.set_margin_top(int(max(0, min(H - alt, ty - 48))))
        self.pasta_box.set_visible(True)
        self.sobre.set_opacity(0.04)  # a grade some por tras (a pasta fica sozinha em cima)
        self.busca.set_opacity(0.3)

    def _pasta_monta(self):
        p = self.pastas[self.pasta_aberta]
        rapida_ui.M.limpa(self.pasta_fixa)
        self.ptiles, self.ppos = {}, {}
        self._pcols = max(2, min(COLS, len(p["apps"])))  # a pasta cresce com o tanto de apps
        for n, a in enumerate(p["apps"]):
            t = self._tile(a, menu=False)
            x, y = self._pslot(n)
            self.pasta_fixa.put(t, x, y)
            self.ptiles[a], self.ppos[a] = t, (x, y)
            dr = Gtk.GestureClick(button=3)
            dr.connect("pressed", lambda *_x, w=t: self._menu_pasta(w))
            t.add_controller(dr)
        self.pasta_fixa.set_size_request(self._pcols * CW, max(1, (len(p["apps"]) + self._pcols - 1) // self._pcols) * CH)

    def _pslot(self, k):
        r, col = divmod(k, self._pcols)
        return col * CW, r * CH

    def _reordena_pasta(self, x, y):
        k = self.pasta_aberta
        r = self.tudo.translate_coordinates(self.pasta_fixa, x, y)
        if not r or k not in self.pastas:
            return
        apps = self.pastas[k]["apps"]
        pc = self._pcols
        n = int(max(0, min(len(apps) - 1, (r[-1] // CH) * pc + min(pc - 1, max(0, r[-2] // CW)))))
        a = self.pegado_p
        if apps.index(a) == n:
            return
        apps.remove(a)
        apps.insert(n, a)
        for m, b in enumerate(apps):
            sx, sy = self._pslot(m)
            if self.ppos.get(b) != (sx, sy):
                self.pasta_fixa.move(self.ptiles[b], sx, sy)
                self.ppos[b] = (sx, sy)

    def _puxa_fora(self):
        """O app arrastado para fora da pasta: sai dela e o arrasto continua na grade (a pasta fecha)."""
        k, a = self.pasta_aberta, self.pegado_p
        self.pegado_p = None
        # se o arrasto acabar na tela (abrir / cancelar), o app volta para a pasta como estava
        self._antes_pasta = (list(self.itens), json.loads(json.dumps(self.pastas)), k)
        p = self.pastas.get(k)
        if p and a in p["apps"]:
            p["apps"].remove(a)
            pos = self.itens.index("pasta:" + k) + 1 if "pasta:" + k in self.itens else len(self.itens)
            self.itens.insert(pos, a)
        self._fecha_pasta(remonta=False)
        self.monta()
        self._modo = "grade"
        self.pegado = a
        self._ordem0 = list(self.itens)
        self._ins = self.itens.index(a)
        if a in self.tiles:
            self.tiles[a].set_opacity(0)
        self._arrastou = True
        self._alvo = None

    def _menu_pasta(self, tile):
        a, k = tile._item, self.pasta_aberta
        self._menu_de(tile, extras=[("drive_file_move_rtl", "Tirar da pasta", lambda: self._tira(k, a))])

    def _tira(self, k, a):
        p = self.pastas.get(k)
        if not p or a not in p["apps"]:
            return
        p["apps"].remove(a)
        pos = self.itens.index("pasta:" + k) + 1 if "pasta:" + k in self.itens else len(self.itens)
        self.itens.insert(pos, a)
        self._grava()
        if len(p["apps"]) >= 2 and k in self.pastas:
            self.monta()
            self._pasta_monta()
        else:
            self._fecha_pasta()

    def _renomeia(self, nome):
        k = self.pasta_aberta
        if getattr(self, "_sem_renomear", False) or not k or k not in self.pastas:
            return
        if nome != self.pastas[k]["nome"]:
            self.pastas[k]["nome"] = nome.strip()
            self._grava()

    def _fecha_pasta(self, remonta=True):
        if self.pasta_aberta is None:
            return
        self.pasta_aberta = None
        self.pasta_box.set_visible(False)
        self.pasta_nome.set_focusable(False)
        self.sobre.set_opacity(1)
        self.busca.set_opacity(1)
        if remonta:
            self.monta()
