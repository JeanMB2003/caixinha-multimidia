"""
apps_central - os apps da central: catalogo (instalados aparecem sozinhos) e a grade do inicio.

 - Catalogo: os apps da propria central (Radio, YT Music, Casa, Bluetooth, Ajustes) + todo app com .desktop
   visivel (Chromium, Loja/GNOME Software, o que for instalado depois). Ordem salva em ORDEM; app novo
   entra no fim, desinstalado sai.
 - GradeApps: paginas lado a lado (deslizar acompanha o dedo, pontinhos embaixo como no Meta Quest).
   Segurar um app levanta ele: o app segue o dedo e os outros deslizam abrindo espaco; encostando na
   borda passa de pagina. filtro=so os que redimensionam (tela dividida).
"""
import json
import os
import re
import shlex

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gio, GLib, Gtk, Pango  # noqa: E402

ORDEM = "/var/lib/multimidia/inicio.json"
LISTA = "/var/lib/multimidia/apps.json"

# id, nome, glifo (Material Icons), cor, redimensiona, abre como pagina da central
INTERNOS = [
    ("radio", "Rádio", "radio", "#f26b1d", True, False),
    ("ytmusic", "YT Music", "smart_display", "#e62117", True, False),
    ("casa", "Casa", "home", "#13a37a", True, True),  # tambem numa metade da tela dividida
    ("conexoes", "Conexões", "hub", "#1d9e75", False, True),  # pontes: HA, Frigate, MQTT... (conexoes_ui.py)
    ("ajustes", "Ajustes", "settings", "#5b6b8c", False, True),
    ("cameras", "Câmeras", "videocam", "#00897b", True, True),  # Frigate (frigate_cam.py)
    ("links", "Links", "public", "#1e88e5", True, True),  # sites (links_ui.py)
    ("relogio", "Relógio", "schedule", "#3949ab", True, True),  # so na tela dividida (relogio + player)
]
SO_DIVISAO = set()  # (o Relogio agora e app do drawer: sozinho abre o modo descanso)

# atalhos no inicio (botao do Casa / link): [{"id": "ha:<entity>"|"link:<id>", "tipo", "alvo", "nome", "glifo",
# "cor", "selo"}] - aparecem so na grade do inicio, com um selinho de onde vieram
ATALHOS = "/var/lib/multimidia/atalhos.json"


def atalhos():
    try:
        return [a for a in json.load(open(ATALHOS)) if isinstance(a, dict) and a.get("id")]
    except (OSError, ValueError):
        return []


def _salva_atalhos(lista):
    try:
        tmp = ATALHOS + ".tmp"
        with open(tmp, "w") as f:
            json.dump(lista, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, ATALHOS)
    except OSError as e:
        print("atalhos:", e, flush=True)


# atalho do HA mostra o estado pela cor (ligado = cor dele, desligado = cinza). A central diz o estado de cada
# entidade (ESTADO_HA) e avisa quando muda (pinta_atalhos_ha).
ESTADO_HA = lambda eid: None  # noqa: E731
CINZA = "#5b6474"
_circulos_ha = {}  # entity_id -> [(circulo, provider, cor)]


def _cor_circulo(circ, prov, cor):
    prov.load_from_data(f"box {{ background: {cor}; }}".encode())


def pinta_atalhos_ha(eids=None):
    for eid, lista in list(_circulos_ha.items()):
        if eids is not None and eid not in eids:
            continue
        vivos = [x for x in lista if x[0].get_root() is not None]
        _circulos_ha[eid] = vivos
        ligado = ESTADO_HA(eid)
        for circ, prov, cor in vivos:
            _cor_circulo(circ, prov, cor if ligado or ligado is None else CINZA)


def atalho_existe(ident):
    return any(a["id"] == ident for a in atalhos())


def atalho_poe(item):
    lista = [a for a in atalhos() if a["id"] != item["id"]]
    lista.append(item)
    _salva_atalhos(lista)


def atalho_tira(ident):
    lista = atalhos()
    if any(a["id"] == ident for a in lista):
        _salva_atalhos([a for a in lista if a["id"] != ident])
# .desktop que ja sao apps internos (nao repetem) ou do sistema (nao aparecem)
NAO_MOSTRAR = {"de.haeckerfelix.Shortwave", "com.github.th-ch.youtube-music", "dev.lizardbyte.app.Sunshine",
               "gnome-software-local-file-flatpak", "org.freedesktop.Xwayland", "vim", "python3.13",
               "xdg-desktop-portal-gtk", "gcr-prompter", "gcr-viewer",
               # apps do KDE: ficam so no menu do KDE (app "kde-plasma"), nao na caixinha
               "kdesystemsettings", "org.kde.dolphin", "org.kde.konsole"}
# visual da central (circulo colorido + glifo branco) para apps conhecidos
GLIFO = {"chromium": ("public", "#4285f4", "Chromium"), "org.gnome.Software": ("shopping_bag", "#7b3fe4", "Loja")}


def _log(*a):
    if os.path.exists("/tmp/grade-log"):
        print("grade:", *a, flush=True)


class App:
    def __init__(self, ident, nome, glifo=None, cor=None, gicon=None, redim=True, pagina=False, cmd=None, rx=None,
                 selo=None, atalho=None):
        self.id, self.nome, self.glifo, self.cor, self.gicon = ident, nome, glifo, cor, gicon
        self.redim, self.pagina, self.cmd, self.rx = redim, pagina, cmd, rx
        self.selo, self.atalho = selo, atalho  # atalho do inicio: o dict salvo em ATALHOS


class Catalogo:
    def __init__(self, ao_mudar):
        self.ao_mudar = ao_mudar
        self.apps = {}
        self.ordem = []
        self._le()
        self.monitor = Gio.AppInfoMonitor.get()  # app instalado/removido: aparece/some sozinho
        self.monitor.connect("changed", lambda *_: GLib.timeout_add(1500, lambda: (self._le(), self.ao_mudar(), False)[2]))

    def _le(self):
        apps = {}
        for ident, nome, glifo, cor, redim, pagina in INTERNOS:
            apps[ident] = App(ident, nome, glifo, cor, redim=redim, pagina=pagina)
        for info in Gio.AppInfo.get_all():
            if not isinstance(info, Gio.DesktopAppInfo) or not info.should_show():
                continue
            if info.get_boolean("Terminal"):
                continue
            ident = (info.get_id() or "").removesuffix(".desktop")
            if not ident or ident in NAO_MOSTRAR:
                continue
            cmd = [p for p in shlex.split(info.get_commandline() or "") if not re.fullmatch(r"%[a-zA-Z]", p)]
            if not cmd:
                continue
            classe = info.get_startup_wm_class() or ident
            glifo, cor, nome = GLIFO.get(ident, (None, None, info.get_display_name() or ident))
            apps[ident] = App(ident, nome, glifo, cor, gicon=info.get_icon(), cmd=cmd,
                              rx=f"(?i){re.escape(classe)}|{re.escape(ident)}")
        for a in atalhos():  # botoes do Casa / links mandados para o inicio (nao redimensionam: so no inicio)
            apps[a["id"]] = App(a["id"], a.get("nome") or a["id"], a.get("glifo") or "star", a.get("cor") or "#5b6b8c",
                                redim=False, pagina=True, selo=a.get("selo"), atalho=a)
        try:  # Informacoes do app > "Pode usar a tela dividida" desligado
            for i in json.load(open("/var/lib/multimidia/barra.json")).get("sem_divisao", []):
                if i in apps:
                    apps[i].redim = False
        except (OSError, ValueError, AttributeError):
            pass
        self.apps = apps
        self._anota()
        try:
            salva = json.load(open(ORDEM))
        except (OSError, ValueError):
            salva = []
        ordem = [i for i in salva if i in apps]
        ordem += [i for i in apps if i not in ordem]  # instalados depois: no fim
        self.ordem = ordem
        if ordem != salva:
            self.salva()

    @staticmethod
    def _arq_icone(a):
        """Arquivo do icone de um app instalado (os da central usam glifo + cor)."""
        if a.glifo or not a.gicon:
            return ""
        try:
            gi.require_version("Gdk", "4.0")
            from gi.repository import Gdk
            t = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
            i = t.lookup_by_gicon(a.gicon, 64, 1, Gtk.TextDirection.NONE, 0)
            f = i.get_file() if i else None
            return (f.get_path() or "") if f else ""
        except Exception as e:  # sem icone o PC mostra a letra
            print("apps: icone:", a.id, e, flush=True)
            return ""

    def _anota(self):
        """Lista dos apps para o app do PC (caixinha-bt/pc.py)."""
        lista = [{"id": a.id, "nome": a.nome, "glifo": a.glifo or "", "cor": a.cor or "", "arq": self._arq_icone(a)}
                 for a in self.apps.values() if not a.atalho]
        try:
            with open(LISTA + ".tmp", "w", encoding="utf8") as f:
                json.dump(lista, f, ensure_ascii=False)
            os.replace(LISTA + ".tmp", LISTA)
        except OSError as e:
            print("apps: lista:", e, flush=True)

    def salva(self):
        try:
            tmp = ORDEM + ".tmp"
            with open(tmp, "w") as f:
                json.dump(self.ordem, f)
            os.replace(tmp, ORDEM)
        except OSError as e:
            print("apps: salvar ordem:", e, flush=True)

    def reordena(self, nova):
        """nova = ordem dos apps de uma grade (pode ser filtrada): os outros ficam onde estavam."""
        conj = set(nova)
        lugares = [k for k, i in enumerate(self.ordem) if i in conj]
        for k, ident in zip(lugares, nova):
            self.ordem[k] = ident
        self.salva()

    def lista(self, filtro=None):
        if filtro is None:  # grade do inicio: sem os apps que so existem na tela dividida
            return [self.apps[i] for i in self.ordem if i in self.apps and i not in SO_DIVISAO]
        return [self.apps[i] for i in self.ordem if i in self.apps and filtro(self.apps[i])]


class GradeApps:
    """Paginas de atalhos com pontinhos. central.abrir(id) ao tocar; segurar + arrastar reorganiza."""

    def __init__(self, central, catalogo, cols=3, linhas=3, filtro=None, largura=720):
        self.central, self.cat, self.cols, self.linhas, self.filtro = central, catalogo, cols, linhas, filtro
        self.W = largura
        self.pagina = 0
        self.f = 1.0  # escala (metade da tela dividida encolhe)
        self.pegado = None
        self.fantasma = None
        self._acabou_de_soltar = False
        self.tiles = {}  # id -> botao
        self.pos = {}  # botao -> (x, y) atual na faixa / na camada do fantasma
        self.alvos = {}  # botao -> (fixed, x, y) para onde esta deslizando
        self.rolagem = 0.0
        self.rolagem_alvo = None
        self._anim = None

        self.raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        sobre = Gtk.Overlay(halign=Gtk.Align.CENTER)  # grade + camada do arrasto juntas (mesmas coordenadas)
        # janela de uma pagina; a faixa com todas as paginas lado a lado rola por dentro
        # largura de UMA pagina e no meio: num espaco maior (escala 80%, coluna larga) a janela da grade mostrava o
        # comeco da pagina seguinte
        self.vista = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.EXTERNAL,
                                        vscrollbar_policy=Gtk.PolicyType.NEVER, kinetic_scrolling=False,
                                        hexpand=False)
        self.faixa = Gtk.Fixed()
        self.vista.set_child(self.faixa)
        sobre.set_child(self.vista)
        self.camada = Gtk.Fixed(can_target=False)  # o app levantado anda por cima de tudo
        sobre.add_overlay(self.camada)
        self.raiz.append(sobre)
        self.pontos = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        self.pontos.add_css_class("pontos-pagina")
        self.raiz.append(self.pontos)
        g = Gtk.GestureDrag()
        g.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        g.connect("drag-begin", self._comeca)
        g.connect("drag-update", self._mexe)
        g.connect("drag-end", self._termina)
        sobre.add_controller(g)
        self._g = g
        self._sobre = sobre
        self._na_lixeira = False
        # bolinha do mouse troca de pagina (um passo por giro)
        sc = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.BOTH_AXES |
                                       Gtk.EventControllerScrollFlags.DISCRETE)
        self._giro = 0.0

        def gira(_c, dx, dy):
            import time
            d = dy if abs(dy) >= abs(dx) else dx
            if d and time.time() - self._giro > 0.25:
                self._giro = time.time()
                self.vai(self.pagina + (1 if d > 0 else -1))
            return True
        sc.connect("scroll", gira)
        # CAPTURE: a faixa das paginas e uma ScrolledWindow, que engolia o giro antes de chegar aqui
        sc.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        sobre.add_controller(sc)
        self.monta()

    # ---------------------------------------------------------------- medidas
    @property
    def cw(self):
        return int(140 * self.f + 40)

    @property
    def ch(self):
        return int(150 * self.f + 42)

    @property
    def por(self):
        return self.cols * self.linhas

    def _slot(self, i, total):
        """(x, y) do lugar i na faixa: linha incompleta fica centralizada."""
        p, resto = divmod(i, self.por)
        li, c = divmod(resto, self.cols)
        n = min(self.cols, total - p * self.por - li * self.cols)
        x0 = p * self.W + (self.W - n * self.cw) // 2
        return x0 + c * self.cw, li * self.ch

    def _n_paginas(self, total=None):
        total = len(self.ids) if total is None else total
        return max(1, (total + self.por - 1) // self.por)

    # ---------------------------------------------------------------- montagem
    def monta(self):
        self.ids = [a.id for a in self.cat.lista(self.filtro)]
        for t in list(self.tiles.values()):
            self.faixa.remove(t)
        self.tiles, self.pos, self.alvos = {}, {}, {}
        for i, ident in enumerate(self.ids):
            t = self._tile(self.cat.apps[ident])
            self.tiles[ident] = t
            x, y = self._slot(i, len(self.ids))
            self.faixa.put(t, x, y)
            self.pos[t] = (x, y)
        self.pagina = min(self.pagina, self._n_paginas() - 1)
        self._medidas()
        self._rola_para(self.pagina, animado=False)
        self._pontos()

    def _medidas(self):
        linhas = min(self.linhas, max(1, (len(self.ids) + self.cols - 1) // self.cols))
        self.vista.set_size_request(self.W, linhas * self.ch)
        self.faixa.set_size_request(self._n_paginas() * self.W, linhas * self.ch)
        for t in self.tiles.values():
            t.set_size_request(self.cw, self.ch)

    def espaco(self, f):
        """Escala junto com a metade da tela dividida (o tamanho dos circulos vem do CSS)."""
        if abs(f - self.f) < 0.005:
            return
        self.f = f
        self._medidas()
        for i, ident in enumerate(self.ids):
            t = self.tiles[ident]
            x, y = self._slot(i, len(self.ids))
            self.faixa.move(t, x, y)
            self.pos[t] = (x, y)

    def _pontos(self):
        filho = self.pontos.get_first_child()
        while filho:
            prox = filho.get_next_sibling()
            self.pontos.remove(filho)
            filho = prox
        n = self._n_paginas()
        self.pontos.set_visible(n > 1)
        for i in range(n):
            b = Gtk.Button()
            b.add_css_class("ponto")
            if i == self.pagina:
                b.add_css_class("ativo")
            b.connect("clicked", lambda _b, i=i: self.vai(i))
            self.pontos.append(b)

    def _tile(self, app):
        b = Gtk.Box()  # nao e Gtk.Button: o botao pegaria o toque e a grade nao veria o arraste
        b.add_css_class("tile")
        b._app = app.id
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, hexpand=True)
        circ = Gtk.Box(halign=Gtk.Align.CENTER)
        circ.add_css_class("circulo")
        if app.glifo:
            prov = Gtk.CssProvider()
            cor = app.cor
            if app.atalho and app.atalho.get("tipo") == "ha":  # estado pela cor (desligado = cinza)
                eid = app.atalho["alvo"]
                _circulos_ha.setdefault(eid, []).append((circ, prov, app.cor))
                ligado = ESTADO_HA(eid)
                cor = app.cor if ligado or ligado is None else CINZA
            prov.load_from_data(f"box {{ background: {cor}; }}".encode())
            circ.get_style_context().add_provider(prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
            l = Gtk.Label(label=app.glifo)
            l.add_css_class("icone")
            l.set_hexpand(True)
            circ.append(l)
        else:  # app instalado sem glifo proprio: o icone dele num circulo claro
            circ.add_css_class("circulo-icone")
            img = Gtk.Image.new_from_gicon(app.gicon) if app.gicon else Gtk.Image.new_from_icon_name("application-x-executable")
            img.set_pixel_size(64)
            img.set_hexpand(True)
            circ.append(img)
        if app.selo:  # atalho: selinho de onde veio (casinha = Casa/HA, globo = link)
            ov = Gtk.Overlay(halign=Gtk.Align.CENTER)
            ov.set_child(circ)
            s = Gtk.Label(label=app.selo, halign=Gtk.Align.END, valign=Gtk.Align.START)
            s.add_css_class("icone")
            s.add_css_class("selo-atalho")
            ov.add_overlay(s)
            caixa.append(ov)
        else:
            caixa.append(circ)
        n = Gtk.Label(label=app.nome, ellipsize=Pango.EllipsizeMode.END, max_width_chars=11)
        n.add_css_class("tile-nome")
        caixa.append(n)
        b.append(caixa)
        return b

    # ---------------------------------------------------------------- animacao (um laco para tudo)
    def _desliza(self, w, fixed, x, y):
        self.alvos[w] = (fixed, x, y)
        self._liga()

    def _liga(self):
        # anda pelo relogio de quadros da tela (cada passo casa com um quadro desenhado; antes um temporizador de
        # 16 ms escorregava em relacao aos quadros e a rolagem tremia)
        if not self.raiz.get_mapped():  # fora da tela nao ha quadros: vai direto para o fim
            for _ in range(60):
                if not self._passo():
                    break
            self._anim = None
            return
        if not self._anim:
            self._anim = self.raiz.add_tick_callback(lambda *_: self._passo())
            if not hasattr(self, "_solta_anim"):  # saiu da tela no meio: o tique para, nao pode ficar preso
                self._solta_anim = self.raiz.connect("unmap", lambda *_: setattr(self, "_anim", None))

    def _passo(self):
        for w, (fixed, tx, ty) in list(self.alvos.items()):
            cx, cy = self.pos.get(w, (tx, ty))
            nx, ny = cx + (tx - cx) * 0.32, cy + (ty - cy) * 0.32
            if abs(tx - nx) < 1 and abs(ty - ny) < 1:
                nx, ny = tx, ty
                del self.alvos[w]
                fim = getattr(w, "_ao_chegar", None)
                if fim:
                    w._ao_chegar = None
                    GLib.idle_add(lambda f=fim: (f(), False)[1])
            if w.get_parent() is fixed:
                fixed.move(w, nx, ny)
            self.pos[w] = (nx, ny)
        if self.rolagem_alvo is not None:
            r = self.rolagem + (self.rolagem_alvo - self.rolagem) * 0.3
            if abs(self.rolagem_alvo - r) < 1:
                r, self.rolagem_alvo = self.rolagem_alvo, None
            self._rola(r)
        if not self.alvos and self.rolagem_alvo is None:
            self._anim = None
            return False
        return True

    def _rola(self, v):
        self.rolagem = v
        self.vista.get_hadjustment().set_value(v)

    def _rola_para(self, pagina, animado=True):
        if animado:
            self.rolagem_alvo = pagina * self.W
            self._liga()
        else:
            self.rolagem_alvo = None
            GLib.idle_add(lambda: (self._rola(pagina * self.W), False)[1])  # depois do tamanho valer
            self.rolagem = pagina * self.W

    # ---------------------------------------------------------------- paginas
    def vai(self, i):
        i = max(0, min(i, self._n_paginas() - 1))
        mudou = i != self.pagina
        self.pagina = i
        self._rola_para(i)
        if mudou:
            self._pontos()
            if self.pegado:
                self._reorganiza()

    # ---------------------------------------------------------------- toque / segurar / arrastar
    def _pega(self, botao):
        if self.pegado or botao._app not in self.ids:
            return
        self.pegado = botao._app
        self.ins = self.ids.index(self.pegado)
        bx, by = self.pos[botao]
        # camada da pagina inteira (se a central der uma): o app levantado passa por cima dos widgets tambem
        ext = getattr(self.central, "camada_inicio", None) if self.filtro is None else None
        r = self._sobre.translate_coordinates(ext, 0, 0) if ext is not None and ext.get_mapped() else None
        self._cam, self._off = (ext, (r[-2], r[-1])) if r else (self.camada, (0, 0))
        gx, gy = bx - self.rolagem, by  # na grade
        self._agarre = (self._ptr[0] - gx, self._ptr[1] - gy)
        gx, gy = gx + self._off[0], gy + self._off[1]  # na camada
        fant = self._tile(self.cat.apps[self.pegado])
        fant.add_css_class("levantado")
        fant.set_size_request(self.cw, self.ch)
        self._cam.put(fant, gx, gy)
        self.pos[fant] = (gx, gy)
        self.fantasma = fant
        botao.set_opacity(0)  # o lugar dele vira o buraco
        self._ordem_antes = list(self.ids)
        self._na_lixeira = False
        # lixeira so na grade do inicio e so para o que pode sair (apps da propria central nao)
        self._com_lixeira = (self.filtro is None and hasattr(self.central, "lixeira_mostra")
                             and getattr(self.central, "apagavel", lambda i: False)(self.pegado))
        if self._com_lixeira:
            self.central.lixeira_mostra(True)

    def _sob(self, x, y):
        w = self.vista.pick(x, y, Gtk.PickFlags.DEFAULT)
        while w is not None and not hasattr(w, "_app"):
            w = w.get_parent()
        return w

    def _comeca(self, g, x, y):
        """Um gesto so para tudo: tocar abre, segurar levanta o app, deslizar troca de pagina."""
        g.set_state(Gtk.EventSequenceState.CLAIMED)
        self._ini = (x, y)
        self._ptr = (x, y)
        self._borda_job = None
        self._arrastando = False
        self._movido = False
        self._apertado = self._sob(x, y)
        if self._apertado is not None:
            self._apertado.add_css_class("apertado")
            self._seg_job = GLib.timeout_add(450, self._segurou)

    def _segurou(self):
        self._seg_job = None
        if self._apertado is not None and not self._movido:
            self._apertado.remove_css_class("apertado")
            self._pega(self._apertado)
        return False

    def _solta_aperto(self):
        if getattr(self, "_seg_job", None):
            GLib.source_remove(self._seg_job)
            self._seg_job = None
        if getattr(self, "_apertado", None) is not None:
            self._apertado.remove_css_class("apertado")

    def _reorganiza(self):
        """Os outros apps deslizam para abrir o buraco onde o levantado vai cair."""
        x, y = self._ptr[0] + self.rolagem, self._ptr[1]
        outros = [i for i in self.ids if i != self.pegado]
        total = len(self.ids)
        ini = self.pagina * self.por
        fim = min(total, ini + self.por)
        melhor, dist = self.ins, None
        for k in range(ini, fim):
            sx, sy = self._slot(k, total)
            d = (sx + self.cw / 2 - x) ** 2 + (sy + self.ch / 2 - y) ** 2
            if dist is None or d < dist:
                melhor, dist = k, d
        self.ins = melhor
        ordem = outros[:melhor] + [self.pegado] + outros[melhor:]
        for k, ident in enumerate(ordem):
            sx, sy = self._slot(k, total)
            t = self.tiles[ident]
            if ident == self.pegado:
                self.faixa.move(t, sx, sy)
                self.pos[t] = (sx, sy)
            elif self.pos.get(t) != (sx, sy):
                self._desliza(t, self.faixa, sx, sy)
        self._ordem_nova = ordem

    def _mexe(self, _g, dx, dy):
        self._ptr = (self._ini[0] + dx, self._ini[1] + dy)
        if not self._movido and not self.pegado and dx * dx + dy * dy > 144:
            self._movido = True  # mexeu antes de segurar: nao e toque nem segurar
            self._solta_aperto()
        if self.pegado:
            fx = self._ptr[0] - self._agarre[0] + self._off[0]
            fy = self._ptr[1] - self._agarre[1] + self._off[1]
            self.alvos.pop(self.fantasma, None)
            self._cam.move(self.fantasma, fx, fy)
            self.pos[self.fantasma] = (fx, fy)
            if getattr(self, "_com_lixeira", False):
                r = self._sobre.translate_coordinates(self._sobre.get_root(), *self._ptr)
                y = r[-1] if r else 9999
                perto = y < getattr(self.central, "LIXEIRA_ZONA", 230)
                if perto != self._na_lixeira:
                    self._na_lixeira = perto
                    self.central.lixeira_perto(perto)
                if perto:
                    return  # em cima da lixeira: os outros apps nao se mexem
            self._reorganiza()
            x = self._ptr[0]
            perto = -1 if x < 50 else (1 if x > self.W - 50 else 0)  # encostou na borda: muda de pagina
            if perto and not self._borda_job:
                def troca():
                    self._borda_job = None
                    self.vai(self.pagina + perto)
                    return False
                self._borda_job = GLib.timeout_add(600, troca)
            elif not perto and self._borda_job:
                GLib.source_remove(self._borda_job)
                self._borda_job = None
            return
        # deslizar para o lado: as paginas acompanham o dedo
        if not self._arrastando and abs(dx) > 14 and abs(dx) > abs(dy):
            self._arrastando = True
        if self._arrastando and self._n_paginas() > 1:
            maxr = (self._n_paginas() - 1) * self.W
            r = self.pagina * self.W - dx
            if r < 0 or r > maxr:  # alem da ultima pagina: resiste
                r = (r if r < 0 else r - maxr) / 3 + (0 if r < 0 else maxr)
            self.rolagem_alvo = None
            self._rola(r)

    def _termina(self, _g, dx, _dy):
        tocou = self._apertado if (not self._movido and not self.pegado and self._apertado is not None) else None
        self._solta_aperto()
        self._apertado = None
        if tocou is not None:
            ident = tocou._app
            GLib.idle_add(lambda: (self.central.abrir(ident), False)[1])
            return
        if self._borda_job:
            GLib.source_remove(self._borda_job)
            self._borda_job = None
        if self.pegado:
            ident, fant = self.pegado, self.fantasma
            ordem = getattr(self, "_ordem_nova", self.ids)
            lixo = self._na_lixeira
            self._na_lixeira = False
            if getattr(self, "_com_lixeira", False):
                self.central.lixeira_mostra(False)
            self._com_lixeira = False
            if lixo:  # soltou na lixeira: volta para o lugar de antes e pergunta se desinstala
                ordem = self._ordem_antes
                for k, i in enumerate(ordem):
                    sx, sy = self._slot(k, len(ordem))
                    t = self.tiles[i]
                    if i != ident and self.pos.get(t) != (sx, sy):
                        self._desliza(t, self.faixa, sx, sy)
                    elif i == ident:
                        self.faixa.move(t, sx, sy)
                        self.pos[t] = (sx, sy)
                GLib.idle_add(lambda: (self.central.desinstalar(ident), False)[1])
            self.pegado = self.fantasma = None
            self._ordem_nova = None
            t = self.tiles[ident]
            sx, sy = self.pos[t]

            def pousou():  # o fantasma chegou no lugar: o app de verdade aparece
                t.set_opacity(1)
                self.alvos.pop(fant, None)
                self.pos.pop(fant, None)
                cam = fant.get_parent()
                if cam is not None:
                    cam.remove(fant)
            fant._ao_chegar = pousou
            self._desliza(fant, self._cam, sx - self.rolagem + self._off[0], sy + self._off[1])
            if ordem != self.ids:
                self.ids = list(ordem)
                self.cat.reordena(self.ids)
                self.central.reconstroi_grades(exceto=self)
            return
        if self._arrastando:
            pag = self.pagina
            if dx < -self.W * 0.18:
                pag += 1
            elif dx > self.W * 0.18:
                pag -= 1
            self._arrastando = False
            self.vai(pag)
            self._rola_para(self.pagina)
