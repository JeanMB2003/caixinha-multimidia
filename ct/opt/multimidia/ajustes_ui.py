"""
Ajustes da caixinha (estilo Android): uma lista em grupos e submenus, com um cabecalho so (voltar + titulo) que
navega entre eles. O MESMO widget vive na pagina "ajustes" (tela cheia) ou no painel flutuante (AjustesFlutuante,
em rapida_ui); paginas de outros modulos (Conexoes, Papel de parede, Sistema, Informacoes do app) sao emprestadas
para dentro dele enquanto estao abertas e devolvidas depois.

Tambem mora aqui o que esses ajustes fazem de verdade (Efeitos): cor da tela (gammastep: modo de tela, balanco de
branco, noturno quente), brilho no noturno, Nao perturbe, volume maximo, desligar a tela (swayidle), tamanho do
texto, notificacoes e PIN. Preferencias: /var/lib/multimidia/ajustes.json
"""
import datetime
import json
import os
import shutil
import subprocess
import tarfile
import time

from gi.repository import Gdk, GLib, Gtk, Pango

import descanso
import rapida_ui
import tela_hw
import tema

PREFS = "/var/lib/multimidia/ajustes.json"
OTA = "/usr/local/sbin/multimidia-ota"


def versao():
    """Versao do programa: 1a linha de /opt/multimidia/VERSAO (muda a cada leva de mudancas)."""
    try:
        return open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSAO")).readline().strip() or "?"
    except OSError:
        return "?"


def _ver_tupla(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except ValueError:
        return (0,)
BACKUPS = "/var/lib/multimidia/backups"
PADRAO = {
    "cor_modo": "vivido", "cor_balanco": 0,  # -3 (frio) .. +3 (quente)
    "not_brilho": True, "not_brilho_pct": 30, "not_quente": True, "not_dnd": False,
    "dnd_agora": False, "dnd_prog": False, "dnd_ini": 23, "dnd_fim": 7, "dnd_dias": [0, 1, 2, 3, 4, 5, 6],
    "dnd_silenciar": True, "dnd_limitar": True, "dnd_limite": 30, "dnd_cam_urgente": False,
    "vol_max": 100, "tela_desligar": 0, "escala": 1.0, "inicio_widgets": False,
    "notif_pessoa": True, "notif_outros": False, "notif_ha": True,
    "notif_carro": True, "notif_moto": True, "notif_pip": True,
    "pin": "", "pin_descanso": False, "pin_conexoes": False, "pin_apps": [],
    "teclado_virtual": True, "teclado_com_fisico": False, "teclado_tam": 1.25,
    "navegador": "", "navegadores_vistos": [],  # Apps > Apps padrao (navegador.py)
}
FUSOS = [("America/Sao_Paulo", "Brasília (São Paulo, Rio, Curitiba)"), ("America/Manaus", "Manaus (Amazonas)"),
         ("America/Cuiaba", "Cuiabá (Mato Grosso)"), ("America/Recife", "Recife / Nordeste"),
         ("America/Rio_Branco", "Rio Branco (Acre)"), ("America/Noronha", "Fernando de Noronha")]
DIAS_C = ("S", "T", "Q", "Q", "S", "S", "D")

CSS = """
.aj-cab { padding: 18px 20px 6px 20px; }
.aj-pg { padding: 6px 20px 20px 20px; }
.aj-lbl { font-size: 13px; color: alpha(white, 0.62); margin: 6px 6px 0 6px; }
.aj-linha { padding: 12px 18px; border-bottom: 1px solid alpha(white, 0.07); color: white; }
.aj-grupo > :last-child { border-bottom: none; }
button.aj-linha { background: none; border: none; box-shadow: none; border-radius: 0; }
button.aj-linha:hover { background: alpha(white, 0.05); }
.aj-linha.com-controle { border-bottom: none; padding-bottom: 8px; }
.aj-controle { padding: 0 18px 14px 18px; border-bottom: 1px solid alpha(white, 0.07); }
.aj-linha.desligada { opacity: 0.45; }
.aj-tag { background: #EF9F27; color: #412402; border-radius: 8px; padding: 1px 7px; font-size: 11px;
          font-weight: 600; margin-left: 8px; }
.aj-hora { font-size: 17px; font-weight: 600; min-width: 64px; }
button.aj-passo { border-radius: 999px; min-width: 38px; min-height: 38px; padding: 0; border: none;
                  box-shadow: none; background: alpha(white, 0.10); color: white; }
button.aj-chip { border-radius: 999px; padding: 6px 14px; border: none; box-shadow: none;
                 background: alpha(white, 0.10); color: white; font-size: 14px; }
button.aj-chip.ativo { background: #6CCBFF; color: #0A2A4D; font-weight: 600; }
button.aj-chip.dia { min-width: 38px; padding: 6px 0; }
.aj-radio { min-width: 22px; min-height: 22px; border-radius: 999px; border: 2px solid alpha(white, 0.55); }
.aj-radio.on { border-color: #6CCBFF; background: radial-gradient(circle, #6CCBFF 42%, transparent 48%); }
scale.aj-balanco trough { min-height: 14px; border-radius: 999px;
    background: linear-gradient(to right, #7fd3ee, #f1ead0, #ee9466); }
scale.aj-balanco highlight { background: none; }
scale.aj-balanco slider { min-width: 26px; min-height: 26px; background: white; border-radius: 999px;
    border: 2px solid #555; }
.aj-previa { border-radius: 22px; }
/* no painel flutuante: a borda e so a do painel (18 px, como a central de acoes) e o texto tem o tamanho dela.
   O voltar fica no mesmo ponto e do mesmo tamanho em todas as paginas */
.aj-flut .aj-cab { padding: 0 0 12px 0; }
.aj-flut .aj-pg, .aj-flut .cx-raiz, .aj-flut .pp-raiz, .aj-flut .si-raiz, .aj-flut .ai-raiz { padding: 0; }
.aj-flut .aj-cab .cx-titulo { font-size: 21px; }
.aj-flut stack, .aj-flut scrolledwindow, .aj-flut viewport { background: none; }
.aj-flut .cx-grupo { border-radius: 20px; }
.aj-flut .cx-nome { font-size: 16px; }
.aj-flut .cx-sub, .aj-flut .aj-lbl { font-size: 13px; }
.aj-flut .cx-ic { min-width: 42px; min-height: 42px; }
.aj-flut .cx-ic .icone { font-size: 23px; }
.aj-flut .aj-linha, .aj-flut .cx-item { padding: 10px 16px; }
.aj-flut .aj-controle { padding: 0 16px 12px 16px; }
.aj-flut .aj-linha .redondo.pequeno { min-width: 44px; min-height: 44px; }
.aj-flut .aj-linha .redondo.pequeno .icone { font-size: 23px; }
.aj-flut .pp-cartao, .aj-flut .si-cartao { padding: 14px; border-radius: 20px; }
.aj-flut .pp-sub { font-size: 14px; }
.aj-flut .pp-rot, .aj-flut .si-rot { font-size: 13px; }
.aj-flut button.pp-amostra { min-height: 60px; }
.aj-flut .pp-papel-nome { font-size: 13px; padding: 14px 7px 6px 7px; }
.aj-flut .pp-previa-hora { font-size: 44px; }
.aj-flut .pp-previa-bola { min-width: 30px; min-height: 30px; }
.aj-abas { background: alpha(white, 0.08); border-radius: 999px; padding: 4px; margin-bottom: 12px; }
button.aj-aba { border-radius: 999px; min-height: 42px; padding: 0 12px; border: none; box-shadow: none; background: none;
                color: alpha(white, 0.75); font-size: 15px; font-weight: 600; }
button.aj-aba.ativo { background: #6CCBFF; color: #0A2A4D; }
.aj-aba .icone { font-size: 20px; }
.aj-pin-dlg { background: #16213f; border-radius: 28px; padding: 26px; }
.aj-pin-pontos { font-size: 34px; letter-spacing: 12px; color: white; min-height: 46px; }
button.aj-tecla { min-width: 76px; min-height: 64px; border-radius: 999px; font-size: 26px; border: none;
                  box-shadow: none; background: alpha(white, 0.08); color: white; }
.aj-titulo-pin { font-size: 19px; font-weight: 600; color: white; }
.aj-erro { color: #F09595; font-size: 14px; }
.calib-janela { background: #06102e; }
.calib-txt { font-size: 22px; font-weight: 600; color: white; }
"""


# ===================================================================== preferencias
def app_bloqueado(ident):
    """Ajustes > Seguranca > Apps bloqueados: o app pede o PIN para abrir."""
    p = prefs()
    return bool(p["pin"]) and ident in (p.get("pin_apps") or [])


def pin_conexoes():
    """Ajustes > Seguranca: PIN definido e pedido para abrir Conexoes."""
    p = prefs()
    return bool(p["pin"]) and p["pin_conexoes"]


def prefs():
    try:
        p = json.load(open(PREFS))
    except (OSError, ValueError):
        p = {}
    return {**PADRAO, **{k: p[k] for k in PADRAO if k in p}}


def poe(**k):
    p = prefs()
    p.update(k)
    try:
        os.makedirs(os.path.dirname(PREFS), exist_ok=True)
        with open(PREFS + ".tmp", "w") as f:
            json.dump(p, f)
        os.replace(PREFS + ".tmp", PREFS)
    except OSError as e:
        print("ajustes:", e, flush=True)
    if _ouvinte:
        for f in list(_ouvinte):
            try:
                f()
            except Exception as e:
                print("ajustes: ouvinte", e, flush=True)


_ouvinte = []


def _na_faixa(h, ini, fim):
    if ini == fim:
        return False
    return (h >= ini or h < fim) if ini > fim else (ini <= h < fim)


def dnd_ativo():
    p = prefs()
    if p["dnd_agora"]:
        return True
    if p["not_dnd"] and tema.noturno():
        return True
    if p["dnd_prog"]:
        t = time.localtime()
        # a faixa que passa da meia-noite conta pelo dia em que comecou
        dia = t.tm_wday if t.tm_hour >= p["dnd_ini"] or p["dnd_ini"] <= p["dnd_fim"] else (t.tm_wday - 1) % 7
        return dia in p["dnd_dias"] and _na_faixa(t.tm_hour, int(p["dnd_ini"]), int(p["dnd_fim"]))
    return False


# ===================================================================== efeitos (o que os ajustes fazem)
class Efeitos:
    def __init__(self, c):
        self.c = c
        self.gamma, self.gamma_args = None, None
        self.idle, self.idle_min = None, None
        self.noturno_antes, self.brilho_salvo = None, None
        _ouvinte.append(self.aplica)
        tema.ouvir(self.aplica)
        GLib.timeout_add_seconds(2, lambda: (self.aplica(), False)[1])
        GLib.timeout_add_seconds(20, self._tique)

    def _tique(self):
        self.aplica()
        return True

    def aplica(self):
        p = prefs()
        self._cor(p)
        self._noturno_brilho(p)
        self._volume(p)
        self._idle(p)
        self._escala(p)

    # -- cor da tela: gammastep segura a curva enquanto roda (wlr-gamma-control); trocar = reiniciar ele
    def _cor(self, p):
        temp = 6500 - 450 * int(p["cor_balanco"])
        gama = 0.94 if p["cor_modo"] == "vivido" else 1.0
        if p["cor_modo"] == "natural":
            temp -= 250
        if tema.noturno() and p["not_quente"]:
            temp = min(temp, 4200)
        args = (int(temp), gama)
        if args == self.gamma_args and self.gamma and self.gamma.poll() is None:
            return
        self.gamma_args = args
        if self.gamma and self.gamma.poll() is None:
            self.gamma.terminate()
            try:
                self.gamma.wait(2)
            except Exception:
                self.gamma.kill()
        self.gamma = None
        # so um cliente segura a curva de cor: sobras de interfaces anteriores (reiniciadas com kill) travavam a troca
        subprocess.run(["pkill", "-x", "gammastep"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if args == (6500, 1.0) or not shutil.which("gammastep"):
            return
        try:
            self.gamma = subprocess.Popen(["gammastep", "-P", "-m", "wayland", "-O", str(args[0]), "-g", f"{gama:.2f}"],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                          start_new_session=True)
        except OSError as e:
            print("ajustes: gammastep", e, flush=True)

    # -- noturno: brilho mais baixo (DDC) enquanto durar, volta ao que era depois
    def _noturno_brilho(self, p):
        n = tema.noturno()
        quer = int(p["not_brilho_pct"]) if (n and p["not_brilho"]) else None  # brilho que o noturno pede agora
        if n == self.noturno_antes and quer == getattr(self, "_not_pct", None):
            return
        antes, self.noturno_antes = self.noturno_antes, n
        if antes is None:  # interface acabou de abrir: a tela ja esta como estava
            self._not_pct = quer
            return
        try:
            b = self.c.brilho_ddc()
        except Exception:
            return
        if quer is not None:
            if self.brilho_salvo is None:
                self.brilho_salvo = b.ultimo
            b.define(quer)  # entrou no noturno ou mudou o limite com ele ligado: aplica na hora
            self._not_pct = quer
            return
        self._not_pct = None
        if self.brilho_salvo is not None:  # saiu do noturno (ou desligou o "diminuir o brilho"): volta como era
            b.define(self.brilho_salvo)
            self.brilho_salvo = None

    def limite_brilho(self, p=None):
        """Modo noturno com "diminuir o brilho": a barra de brilho nao passa do limite escolhido."""
        p = p or prefs()
        return int(p["not_brilho_pct"]) if (tema.noturno() and p["not_brilho"]) else 100

    # -- volume maximo / Nao perturbe
    def limite_volume(self, p=None):
        p = p or prefs()
        lim = int(p["vol_max"])
        if p["dnd_limitar"] and dnd_ativo():
            lim = min(lim, int(p["dnd_limite"]))
        return lim

    def _volume(self, p):
        v = (getattr(self.c, "estado", None) or {}).get("volume")
        lim = self.limite_volume(p)
        if v is not None and v > lim:
            rapida_ui.M.api_cmd("volume", lim)

    # -- desligar a tela sem uso (swayidle: o monitor dorme pelo cabo e acorda com qualquer toque)
    def _idle(self, p):
        m = int(p["tela_desligar"])
        if m == self.idle_min and (not m or (self.idle and self.idle.poll() is None)):
            return
        self.idle_min = m
        if self.idle and self.idle.poll() is None:
            self.idle.terminate()
        self.idle = None
        if not m or not shutil.which("swayidle"):
            return
        self.idle = subprocess.Popen(["swayidle", "-w", "timeout", str(m * 60), 'swaymsg "output * power off"',
                                      "resume", 'swaymsg "output * power on"'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

    def _escala(self, p):
        s = Gtk.Settings.get_default()
        dpi = int(96 * 1024 * float(p["escala"]))
        if s.get_property("gtk-xft-dpi") != dpi:
            s.set_property("gtk-xft-dpi", dpi)
        tema.poe_fonte(p["escala"])  # o CSS e em px: o dpi sozinho nao mudava nada

    def para(self):
        for proc in (self.gamma, self.idle):
            if proc and proc.poll() is None:
                proc.terminate()


# ===================================================================== pecas de interface
def rotulo(txt, classe, **k):
    return rapida_ui.rotulo(txt, classe, **k)


def grupo(pai):
    g = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    g.add_css_class("cx-grupo")
    g.add_css_class("aj-grupo")
    pai.append(g)
    return g


def bola(glifo, cor):
    b = Gtk.Box(valign=Gtk.Align.CENTER, halign=Gtk.Align.START)
    b.add_css_class("cx-ic")
    rapida_ui.cor_box(b, cor)
    i = rapida_ui.icone(glifo)
    i.set_hexpand(True)
    b.append(i)
    b.set_hexpand(False)
    return b


def linha(g, nome, sub="", glifo=None, cor=None, cb=None, extra=None, seta=None, desligada=False, tag=None):
    """Linha da lista: [bola] nome/resumo [extra] [>]. Devolve (widget, rotulo do resumo)."""
    w = Gtk.Button() if cb else Gtk.Box()
    w.add_css_class("aj-linha")
    if desligada:
        w.add_css_class("desligada")
    h = Gtk.Box(spacing=16)
    if glifo:
        h.append(bola(glifo, cor))
    v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
    t = Gtk.Box()
    t.append(rotulo(nome, "cx-nome", xalign=0, ellipsize=Pango.EllipsizeMode.END))
    if tag:
        t.append(rotulo(tag, "aj-tag", valign=Gtk.Align.CENTER))
    v.append(t)
    s = rotulo(sub, "cx-sub", xalign=0, ellipsize=Pango.EllipsizeMode.END)
    s.set_visible(bool(sub))
    v.append(s)
    h.append(v)
    for x in (extra or []):
        x.set_valign(Gtk.Align.CENTER)
        h.append(x)
    if cb and (seta if seta is not None else True):
        h.append(rapida_ui.icone("chevron_right"))
    if cb:
        w.set_child(h)
        w.connect("clicked", lambda *_: cb())
    else:
        w.append(h)
    g.append(w)
    return w, s


def resumo(s, txt):
    s.set_text(txt or "")
    s.set_visible(bool(txt))


def chave(ativo, cb):
    sw = Gtk.Switch(active=bool(ativo), valign=Gtk.Align.CENTER)
    sw.connect("notify::active", lambda w, _p: cb(w.get_active()))
    return sw


def chips(opcoes, atual, cb, classe=None):
    """opcoes [(valor, texto)]: botoes pilula, um aceso."""
    cx = Gtk.Box(spacing=8)
    bts = {}

    def marca(v):
        for k, b in bts.items():
            (b.add_css_class if k == v else b.remove_css_class)("ativo")
    for v, txt in opcoes:
        b = Gtk.Button(label=txt)
        b.add_css_class("aj-chip")
        if classe:
            b.add_css_class(classe)
        b.connect("clicked", lambda _b, v=v: (marca(v), cb(v)))
        cx.append(b)
        bts[v] = b
    marca(atual)
    cx.marca = marca
    return cx


def radio(on):
    r = Gtk.Box(valign=Gtk.Align.CENTER)
    r.add_css_class("aj-radio")
    if on:
        r.add_css_class("on")
    return r


def grupo_radios(pai, opcoes, atual, cb):
    """opcoes [(valor, nome, resumo)] numa lista com bolinhas de escolha."""
    g = grupo(pai)
    marcas = {}

    def escolhe(v):
        for k, r in marcas.items():
            (r.add_css_class if k == v else r.remove_css_class)("on")
        cb(v)
    for v, nome, sub, *resto in opcoes:
        des = bool(resto and resto[0])
        r = radio(v == atual)
        w, _s = linha(g, nome, sub, cb=None if des else (lambda v=v: escolhe(v)), seta=False, desligada=des,
                      tag=resto[1] if len(resto) > 1 else None)
        h = w.get_child() if isinstance(w, Gtk.Button) else w.get_first_child()
        h.prepend(r)
        marcas[v] = r
    g.marca = lambda v: [(r.add_css_class if k == v else r.remove_css_class)("on") for k, r in marcas.items()]
    return g


def passo_hora(valor, cb):
    """[-] 18:00 [+] (horas cheias)."""
    cx = Gtk.Box(spacing=8)
    lb = rotulo(f"{int(valor):02d}:00", "aj-hora", xalign=0.5)
    st = {"v": int(valor)}

    def muda(d):
        st["v"] = (st["v"] + d) % 24
        lb.set_text(f"{st['v']:02d}:00")
        cb(st["v"])
    for d, ic in ((-1, "remove"), (0, None), (1, "add")):
        if d == 0:
            cx.append(lb)
            continue
        b = Gtk.Button()
        b.add_css_class("aj-passo")
        b.set_child(rapida_ui.icone(ic))
        b.connect("clicked", lambda _b, d=d: muda(d))
        cx.append(b)
    return cx


# ===================================================================== os Ajustes
class Ajustes:
    def __init__(self, c):
        self.c = c
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 3)
        self.efeitos = Efeitos(c)
        c.pin_no_descanso = lambda: bool(prefs()["pin"]) and prefs()["pin_descanso"]
        c.pede_pin = self.pede_pin
        self.flutuante, self.de_rapida = False, False
        self.raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        cab = Gtk.Box(spacing=12)
        cab.add_css_class("aj-cab")
        self.bt_volta = rapida_ui.bt_redondo("arrow_back", self.volta, "pequeno")
        cab.append(self.bt_volta)
        self.titulo = rotulo("Ajustes", "cx-titulo", xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
        cab.append(self.titulo)
        self.bt_cheia = rapida_ui.bt_redondo("open_in_full", lambda: self.ao_expandir and self.ao_expandir(),
                                             "pequeno")
        self.bt_fechar = rapida_ui.bt_redondo("close", lambda: self.ao_fechar and self.ao_fechar(), "pequeno")
        cab.append(self.bt_cheia)
        cab.append(self.bt_fechar)
        self.raiz.append(cab)
        # flutuante: Bluetooth e Redes sao duas abas do mesmo painel
        self.abas = Gtk.Box(homogeneous=True, visible=False)
        self.abas.add_css_class("aj-abas")
        self.bt_abas = {}
        for k, nome, ic in (("bluetooth", "Bluetooth", "bluetooth"), ("redes", "Rede", "lan")):
            b = Gtk.Button()
            b.add_css_class("aj-aba")
            h = Gtk.Box(spacing=7, halign=Gtk.Align.CENTER)
            h.append(rapida_ui.icone(ic))
            h.append(Gtk.Label(label=nome))
            b.set_child(h)
            b.connect("clicked", lambda _b, k=k: self.vai(k, empilha=False))
            self.abas.append(b)
            self.bt_abas[k] = b
        self.raiz.append(self.abas)
        self.ao_expandir = self.ao_fechar = None
        self.pilha = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=180,
                               hexpand=True, vexpand=True, vhomogeneous=False)
        self.raiz.append(self.pilha)
        self.hist = []
        self.titulos = {}
        self.emprestado = None  # (nome, widget, pai original)
        self.ext = {}  # nome -> caixa onde o widget emprestado entra
        self._monta()
        self.modo(False)

    # ---------------------------------------------------------------- navegacao
    def _pagina(self, nome, titulo, rolar=True):
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        cx.add_css_class("aj-pg")
        if rolar:
            r = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
            r.set_child(cx)
            self.pilha.add_named(r, nome)
        else:
            self.pilha.add_named(cx, nome)
        self.titulos[nome] = titulo
        return cx

    def _externa(self, nome, titulo):
        cx = Gtk.Box(hexpand=True, vexpand=True)
        # rolagem sem barra na horizontal: a pagina emprestada (ex.: Monitor do servidor) nao estica o painel
        r = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.EXTERNAL,
                               vscrollbar_policy=Gtk.PolicyType.AUTOMATIC, hexpand=True, vexpand=True)
        r.set_child(cx)
        self.pilha.add_named(r, nome)
        self.titulos[nome] = titulo
        self.ext[nome] = cx

    def modo(self, flutuante, de_rapida=False):
        self.flutuante, self.de_rapida = flutuante, de_rapida
        self.bt_cheia.set_visible(flutuante)
        self.bt_fechar.set_visible(flutuante)
        self._cabecalho()

    def _cabecalho(self):
        atual = self.pilha.get_visible_child_name() or "lista"
        self.titulo.set_text(self._titulo_ext() or self.titulos.get(atual, "Ajustes"))
        # na raiz em tela cheia o voltar leva ao inicio; no painel, fecha (ou volta para a central de acoes)
        self.bt_volta.set_visible(bool(self.hist) or not self.flutuante or self.de_rapida)
        self.abas.set_visible(self.flutuante and atual in self.bt_abas)
        if self.abas.get_visible():  # o mesmo nome do botao da central; a aba acesa diz qual das duas
            self.titulo.set_text("Conexões")
        for k, b in self.bt_abas.items():
            (b.add_css_class if k == atual else b.remove_css_class)("ativo")

    def _titulo_ext(self):
        if self.emprestado:
            obj = self._obj(self.emprestado[0])
            f = getattr(obj, "nav_titulo", None)
            return f() if f else None
        return None

    def _obj(self, nome):
        return {"conexoes": getattr(self.c, "conexoes", None), "papel": getattr(self.c, "papel", None),
                "sistema": getattr(self.c, "sistema", None), "appinfo": getattr(self.c, "appinfo", None)}.get(nome)

    def vai(self, nome, empilha=True):
        # (antes usava self._pin_ok, o mesmo nome do callback do pede_pin: depois de qualquer PIN, nunca mais pedia)
        if nome in ("conexoes",) and pin_conexoes() and not getattr(self, "_pin_livre", False):
            self.pede_pin(lambda: (setattr(self, "_pin_livre", True), self.vai(nome, empilha),
                                   setattr(self, "_pin_livre", False)), "PIN para abrir Conexões")
            return
        atual = self.pilha.get_visible_child_name()
        if atual == nome:
            return
        self.devolve()
        if nome in self.ext:
            self._empresta(nome)
            self._topo_da_pagina(nome)
        if empilha and atual:
            self.hist.append(atual)
        self.pilha.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT)
        self.pilha.set_visible_child_name(nome)
        self._ao_mostrar(nome)
        self._cabecalho()

    def volta(self):
        if self.emprestado:
            obj = self._obj(self.emprestado[0])
            f = getattr(obj, "nav_voltar", None)
            if f and f():  # a pagina emprestada voltou um nivel dela mesma
                self._cabecalho()
                return
        if not self.hist:
            if self.flutuante:
                if self.de_rapida:  # volta para a central no mesmo lugar (sem fechar e abrir com fade)
                    self.c.rapida.abre(troca=True)
                elif self.ao_fechar:
                    self.ao_fechar()
            else:
                self.c.inicio()
            return
        ant = self.hist.pop()
        self.devolve()
        if ant in self.ext:
            self._empresta(ant)
        self.pilha.set_transition_type(Gtk.StackTransitionType.SLIDE_RIGHT)
        self.pilha.set_visible_child_name(ant)
        self._ao_mostrar(ant)
        self._cabecalho()

    def reinicia(self, nome="lista"):
        """Abre direto numa pagina (o voltar dela fecha / volta para quem chamou)."""
        self.devolve()
        self.hist = []
        if nome in self.ext:
            self._empresta(nome)
            self._topo_da_pagina(nome)
        self.pilha.set_transition_type(Gtk.StackTransitionType.NONE)
        self.pilha.set_visible_child_name(nome)
        self._ao_mostrar(nome)
        self._cabecalho()

    def _topo_da_pagina(self, nome):
        w = self.pilha.get_child_by_name(nome)
        if isinstance(w, Gtk.ScrolledWindow):
            GLib.idle_add(lambda: (w.get_vadjustment().set_value(0), False)[1])

    def _empresta(self, nome):
        obj = self._obj(nome)
        if obj is None:
            return
        w = obj.raiz
        pai = w.get_parent()
        lugar = None
        if isinstance(pai, Gtk.Stack):  # pagina da pilha da central: guarda o nome para voltar igual
            lugar = pai.get_page(w).get_name()
            self._era_visivel = pai.get_visible_child() is w
        if pai is not None:
            _solta(w)
        self.ext[nome].append(w)
        w.set_hexpand(True)
        self.emprestado = (nome, w, (pai, lugar))
        f = getattr(obj, "nav_embutido", None)
        if f:
            f(True)

    def devolve(self):
        """A pagina emprestada volta para o lugar dela (a central a abre sozinha de novo)."""
        if not self.emprestado:
            return
        nome, w, (pai, lugar) = self.emprestado
        self.emprestado = None
        obj = self._obj(nome)
        f = getattr(obj, "nav_embutido", None)
        if f:
            f(False)
        if w.get_parent() is not None:
            _solta(w)
        if isinstance(pai, Gtk.Stack):
            pai.add_named(w, lugar)
        elif isinstance(pai, (Gtk.Overlay, Gtk.ScrolledWindow, Gtk.Window)):
            pai.set_child(w)
        elif pai is not None:
            pai.append(w)

    def _ao_mostrar(self, nome):
        cb = getattr(self, "ao_pagina", None)
        if cb and self.flutuante:
            cb(nome)  # painel flutuante: tamanho da central de acoes (ou maior, para o Papel de parede)
        f = getattr(self, f"_mostra_{nome}", None)
        if f:
            f()

    # ---------------------------------------------------------------- paginas
    def _monta(self):
        self._lista()
        self._bluetooth()
        import redes_ui
        self.redes = redes_ui.Redes(self)
        self._mostra_redes = self.redes.mostra
        self._externa("conexoes", "Conexões")
        self._som()
        self._dnd()
        self._notif()
        self._tela()
        self._resolucao()
        self._hz()
        self._escala_tela()
        self._modo_tela()
        self._noturno()
        self._desligar()
        self._texto()
        self._descanso()
        self._externa("papel", "Papel de parede e estilo")
        self._apps()
        self._entrada()
        self._externa("appinfo", "Informações do app")
        self._seguranca()
        self._sistema()
        self._ota()
        self._nome()
        self._externa("sistema", "Monitor do servidor")
        self._datahora()
        self._backup()
        self._sobre()
        self.voz = None
        try:  # Microfone e Voz: se falharem, o resto dos Ajustes abre igual
            import voz_ui
            self.voz = voz_ui.Voz(self)
        except Exception as e:
            print("ajustes: voz", repr(e), flush=True)

    def _lista(self):
        p = self._pagina("lista", "Ajustes")
        g = grupo(p)
        _w, self.r_rede = linha(g, "Redes", "", "lan", "#0f8f9c", lambda: self.vai("redes"))
        _w, self.r_bt = linha(g, "Bluetooth", "", "bluetooth", "#2f6fe4", lambda: self.vai("bluetooth"))
        _w, self.r_con = linha(g, "Conexões", "Home Assistant · Frigate · MQTT", "hub", "#1d9e75",
                               lambda: self.vai("conexoes"))
        g = grupo(p)
        _w, self.r_som = linha(g, "Som", "", "volume_up", "#7F77DD", lambda: self.vai("som"))
        _w, self.r_mic = linha(g, "Microfone", "", "mic", "#1d9e75", lambda: self.voz and self.vai("microfone"))
        _w, self.r_voz = linha(g, "Voz", "", "graphic_eq", "#D4537E", lambda: self.voz and self.vai("voz"))
        _w, self.r_dnd = linha(g, "Não perturbe", "", "do_not_disturb_on", "#534AB7", lambda: self.vai("dnd"))
        _w, self.r_notif = linha(g, "Notificações", "Frigate · Home Assistant", "notifications", "#D85A30",
                                 lambda: self.vai("notif"))
        g = grupo(p)
        _w, self.r_tela = linha(g, "Tela", "", "light_mode", "#639922", lambda: self.vai("tela"))
        _w, self.r_desc = linha(g, "Modo descanso", "", "bedtime", "#BA7517", lambda: self.vai("descanso"))
        linha(g, "Papel de parede e estilo", "Papéis · Cores", "wallpaper", "#D4537E", lambda: self.vai("papel"))
        g = grupo(p)
        linha(g, "Apps", "Informações de cada app", "apps", "#378ADD", lambda: self.vai("apps"))
        _w, self.r_entrada = linha(g, "Teclado e entrada", "", "keyboard", "#7F77DD", lambda: self.vai("entrada"))
        _w, self.r_seg = linha(g, "Segurança", "", "lock", "#0F6E56", lambda: self.vai("seguranca"))
        linha(g, "Sistema", "Servidor · Data e hora · Backup", "monitor_heart", "#5F5E5A", lambda: self.vai("sistema_menu"))
        _w, self.r_sobre = linha(g, "Sobre", "", "info", "#185FA5", lambda: self.vai("sobre"))

    def _mostra_lista(self):
        e = getattr(self.c, "estado", None) or {}
        p = prefs()
        con = (e.get("conectado") or {}).get("nome")
        import redes_ui
        resumo(self.r_rede, redes_ui.resumo())
        resumo(self.r_bt, "Desligado" if e.get("bt_ligado") is False else (f"Ligado · {con}" if con else "Ligado"))
        saida = next((s["nome"] for s in e.get("saidas", []) if s["id"] == e.get("saida_atual")), None)
        resumo(self.r_som, " · ".join(x for x in (saida, f"máx. {p['vol_max']}%" if p["vol_max"] < 100 else None) if x))
        if getattr(self, "voz", None):
            resumo(self.r_mic, self.voz.resumo_mic())
            resumo(self.r_voz, self.voz.resumo_voz())
        resumo(self.r_dnd, ("Ligado agora" if dnd_ativo() else "Desligado") +
               (f" · {p['dnd_ini']:02d}:00 às {p['dnd_fim']:02d}:00" if p["dnd_prog"] else ""))
        resumo(self.r_tela, "Brilho · " + ("Vívido" if p["cor_modo"] == "vivido" else "Natural") + " · Noturno " +
               {"auto": "automático", "noturno": "ligado"}.get(tema.conf()["modo"], "desligado"))
        dp = descanso.prefs()
        resumo(self.r_desc, f"Após {dp['minutos']} min" + (" · anti-burn-in" if dp["antiburn"] else "")
               if dp["ativo"] else "Desligado")
        resumo(self.r_seg, "PIN definido" if p["pin"] else "Sem PIN")
        resumo(self.r_entrada, "Teclado virtual " + ("ligado" if p["teclado_virtual"] else "desligado") +
               " · Português (Brasil)")
        resumo(self.r_sobre, f"{getattr(self.c, 'nome_caixinha', None) or 'Caixinha'} · ligada há {self._uptime()}")

    # ---- Bluetooth: so a conexao (a saida de audio fica em Som)
    def _bluetooth(self):
        p = self._pagina("bluetooth", "Bluetooth")
        g = grupo(p)
        self.sw_bt = chave(True, lambda v: self._api_sync("bt_ligado", v))
        linha(g, "Bluetooth", "Fica como você deixar, mesmo depois de reiniciar", extra=[self.sw_bt])
        self.sw_vis = chave(False, lambda v: self._api_sync("visivel", v))
        linha(g, "Visível", "Outros aparelhos encontram a caixinha para parear", extra=[self.sw_vis])
        p.append(rotulo("Aparelhos pareados", "aj-lbl", xalign=0))
        self.g_pareados = grupo(p)
        p.append(rotulo("Disponíveis", "aj-lbl", xalign=0))
        self.g_proximos = grupo(p)
        self._bt_chave = None

    def _api_sync(self, cmd, v):
        if getattr(self, "_sinc", False):
            return
        rapida_ui.M.api_cmd(cmd, "ON" if v else "OFF")

    def _mostra_bluetooth(self):
        self.atualiza_estado(forca=True)

    def atualiza_estado(self, forca=False):
        """Chamado pela central a cada estado novo do servico de som."""
        e = getattr(self.c, "estado", None) or {}
        vis = self.pilha.get_visible_child_name()
        if vis == "lista":
            self._mostra_lista()
        if vis == "som":
            self._som_estado(e)
        if vis != "bluetooth" and not forca:
            return
        self._sinc = True
        self.sw_bt.set_active(e.get("bt_ligado", True) is not False)
        if e.get("visivel") is not None:
            self.sw_vis.set_active(bool(e.get("visivel")))
        self._sinc = False
        ligado = e.get("bt_ligado", True) is not False
        self.sw_vis.set_sensitive(ligado)
        k = json.dumps([e.get("pareados"), e.get("proximos"), e.get("conectado"), e.get("procurando"), ligado])
        if k == self._bt_chave:
            return
        self._bt_chave = k
        rapida_ui.M.limpa(self.g_pareados)
        rapida_ui.M.limpa(self.g_proximos)
        con = (e.get("conectado") or {}).get("mac")
        for d in e.get("pareados", []):
            mais = rapida_ui.bt_redondo("more_vert", lambda: None, "pequeno")
            mais.connect("clicked", lambda b, d=d: self._menu_aparelho(b, d, d["mac"] == con))
            linha(self.g_pareados, d["nome"], "Conectado" if d["mac"] == con else "Pareado",
                  "speaker" if d["mac"] == con else "bluetooth", "#2f6fe4" if d["mac"] == con else "#3a4670",
                  extra=[mais])
        if not e.get("pareados"):
            linha(self.g_pareados, "Nenhum aparelho pareado", "")
        for d in e.get("proximos", [])[:8]:
            linha(self.g_proximos, d["nome"], "Toque para parear", "bluetooth_searching", "#3a4670",
                  lambda m=d["mac"]: rapida_ui.M.api_cmd("parear", m))
        txt = "Procurando…" if e.get("procurando") else "Procurar aparelhos"
        w, _s = linha(self.g_proximos, txt, "", "search", "#3a4670",
                      (lambda: rapida_ui.M.api_cmd("procurar")) if ligado and not e.get("procurando") else None)
        self.g_pareados.set_sensitive(ligado)
        self.g_proximos.set_sensitive(ligado)

    def _menu_aparelho(self, b, d, conectado):
        pt = b.compute_point(b.get_root(), _ponto(0, 0))
        y = pt[1].y if pt and pt[0] else 600
        itens = [("bluetooth_disabled" if conectado else "bluetooth_connected",
                  "Desconectar" if conectado else "Conectar",
                  (lambda: rapida_ui.M.api_cmd("desconectar")) if conectado else (lambda: rapida_ui.M.api_cmd("conectar", d["mac"])),
                  False),
                 None, ("delete", "Esquecer", lambda: rapida_ui.M.api_cmd("esquecer", d["mac"]), True)]
        rapida_ui.M.appinfo_ui.menu_simples(self.c, itens, 360, y_abaixo=y + 44, y_acima=y - 4)

    # ---- Som: saida de audio, volume, volume maximo, MPD
    def _som(self):
        p = self._pagina("som", "Som")
        p.append(rotulo("Saída de áudio", "aj-lbl", xalign=0))
        self.g_saidas = grupo(p)
        self._saidas_chave = None
        p.append(rotulo("Volume", "aj-lbl", xalign=0))
        g = grupo(p)
        cx = Gtk.Box(spacing=12)
        cx.add_css_class("aj-linha")
        cx.append(rapida_ui.icone("volume_down"))
        self.som_vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.som_vol.set_hexpand(True)
        self.som_vol.set_draw_value(False)
        self.som_vol.add_css_class("rp-escala")
        self.som_vol.connect("value-changed", self._som_vol_mexeu)
        cx.append(self.som_vol)
        cx.append(rapida_ui.icone("volume_up"))
        g.append(cx)
        p_ = prefs()
        ch = chips([(50, "50%"), (70, "70%"), (80, "80%"), (100, "Sem limite")], p_["vol_max"],
                   lambda v: (poe(vol_max=v), self._mostra_lista()))
        w, self.r_volmax = linha(g, "Volume máximo", "O volume nunca passa disso", extra=[])
        g.append(_margem(ch))
        p.append(rotulo("Music Assistant", "aj-lbl", xalign=0))
        g = grupo(p)
        self.sw_mpd2 = chave(True, lambda v: self._api_sync("mpd", v))
        linha(g, "Saída do MPD", "Som do Music Assistant / Home Assistant", extra=[self.sw_mpd2])

    def _som_vol_mexeu(self, s):
        if getattr(self, "_sinc", False):
            return
        v = int(s.get_value())
        lim = self.efeitos.limite_volume()
        if v > lim:
            v = lim
            self._sinc = True
            s.set_value(v)
            self._sinc = False
        if getattr(self, "_vol_t", None):
            GLib.source_remove(self._vol_t)
        self._vol_t = GLib.timeout_add(120, lambda: (rapida_ui.M.api_cmd("volume", v), setattr(self, "_vol_t", None),
                                                     False)[2])

    def _mostra_som(self):
        self._saidas_chave = None
        self._som_estado(getattr(self.c, "estado", None) or {})

    def _som_estado(self, e):
        self._sinc = True
        if e.get("volume") is not None and not getattr(self, "_vol_t", None):
            self.som_vol.set_value(e["volume"])
        if e.get("mpd") is not None:
            self.sw_mpd2.set_active(bool(e["mpd"]))
        self._sinc = False
        k = json.dumps([e.get("saidas"), e.get("saida_atual")])
        if k == self._saidas_chave:
            return
        self._saidas_chave = k
        rapida_ui.M.limpa(self.g_saidas)
        for s in e.get("saidas", []):
            on = s["id"] == e.get("saida_atual")
            w, _r = linha(self.g_saidas, s["nome"], "Bluetooth" if ":" in s["id"] or "bluez" in s["id"] else "Saída local",
                          cb=lambda i=s["id"]: rapida_ui.M.api_cmd("saida", i), seta=False)
            w.get_child().prepend(radio(on))
        if not e.get("saidas"):
            linha(self.g_saidas, "Nenhuma saída de som", "")

    # ---- Nao perturbe
    def _dnd(self):
        p = self._pagina("dnd", "Não perturbe")
        pr = prefs()
        g = grupo(p)
        self.sw_dnd = chave(pr["dnd_agora"], lambda v: (poe(dnd_agora=v), self.c.rapida._tiles()))
        linha(g, "Ligar agora", "Até você desligar", extra=[self.sw_dnd])
        linha(g, "Programado", "Liga e desliga sozinho no horário",
              extra=[chave(pr["dnd_prog"], lambda v: poe(dnd_prog=v))])
        p.append(rotulo("Horário", "aj-lbl", xalign=0))
        g = grupo(p)
        linha(g, "Começa", extra=[passo_hora(pr["dnd_ini"], lambda v: poe(dnd_ini=v))])
        linha(g, "Termina", extra=[passo_hora(pr["dnd_fim"], lambda v: poe(dnd_fim=v))])
        dias = Gtk.Box(spacing=6)
        st = set(pr["dnd_dias"])
        for i, d in enumerate(DIAS_C):
            b = Gtk.Button(label=d)
            b.add_css_class("aj-chip")
            b.add_css_class("dia")
            if i in st:
                b.add_css_class("ativo")

            def troca(b, i=i):
                s = set(prefs()["dnd_dias"])
                s.symmetric_difference_update({i})
                (b.add_css_class if i in s else b.remove_css_class)("ativo")
                poe(dnd_dias=sorted(s))
            b.connect("clicked", troca)
            dias.append(b)
        linha(g, "Dias", extra=[dias])
        p.append(rotulo("Enquanto estiver ligado", "aj-lbl", xalign=0))
        g = grupo(p)
        linha(g, "Silenciar notificações", "Os avisos não aparecem na tela",
              extra=[chave(pr["dnd_silenciar"], lambda v: poe(dnd_silenciar=v))])
        linha(g, "Limitar o volume", "", extra=[chave(pr["dnd_limitar"], lambda v: poe(dnd_limitar=v))])
        g.append(_margem(chips([(10, "10%"), (20, "20%"), (30, "30%"), (50, "50%")], pr["dnd_limite"],
                               lambda v: poe(dnd_limite=v))))
        linha(g, "Câmeras urgentes avisam", "Pessoa detectada aparece mesmo assim",
              extra=[chave(pr["dnd_cam_urgente"], lambda v: poe(dnd_cam_urgente=v))])

    def _mostra_dnd(self):
        self.sw_dnd.set_active(prefs()["dnd_agora"])

    # ---- Notificacoes
    def _notif(self):
        p = self._pagina("notif", "Notificações")
        pr = prefs()
        p.append(rotulo("Câmeras (Frigate)", "aj-lbl", xalign=0))
        g = grupo(p)
        linha(g, "Pessoa detectada", "Aviso na tela com a câmera", "person", "#534AB7",
              extra=[chave(pr["notif_pessoa"], lambda v: poe(notif_pessoa=v))])
        linha(g, "Carro detectado", "", "directions_car", "#534AB7",
              extra=[chave(pr["notif_carro"], lambda v: poe(notif_carro=v))])
        linha(g, "Moto detectada", "", "two_wheeler", "#534AB7",
              extra=[chave(pr["notif_moto"], lambda v: poe(notif_moto=v))])
        linha(g, "Animais e outros", "", "pets", "#534AB7",
              extra=[chave(pr["notif_outros"], lambda v: poe(notif_outros=v))])
        linha(g, "Mostrar a câmera no aviso", "A câmera ao vivo aparece junto, até no modo descanso",
              "picture_in_picture_alt", "#534AB7",
              extra=[chave(pr["notif_pip"], lambda v: poe(notif_pip=v))])
        p.append(rotulo("Casa", "aj-lbl", xalign=0))
        g = grupo(p)
        linha(g, "Notificações do Home Assistant", "Avisos persistentes do HA", "home", "#13a37a",
              extra=[chave(pr["notif_ha"], lambda v: poe(notif_ha=v))])
        p.append(rotulo("O Não perturbe silencia estes avisos no horário dele.", "cx-sub", xalign=0, wrap=True,
                        margin_start=6))

    # ---- Tela
    def _tela(self):
        p = self._pagina("tela", "Tela")
        g = grupo(p)
        self.lb_brilho = Gtk.Box(spacing=12)
        self.lb_brilho.add_css_class("aj-linha")
        self.lb_brilho.append(rapida_ui.icone("brightness_low"))
        self.tela_brilho = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.tela_brilho.set_hexpand(True)
        self.tela_brilho.set_draw_value(False)
        self.tela_brilho.add_css_class("rp-escala")
        self.tela_brilho.connect("value-changed", lambda s: None if getattr(self, "_sinc", False)
                                 else brilho_limitado(self.c, s))
        self.lb_brilho.append(self.tela_brilho)
        self.lb_brilho.append(rapida_ui.icone("brightness_high"))
        linha(g, "Brilho", "")
        g.append(self.lb_brilho)
        self.r_brilho_aviso = rotulo("O monitor não respondeu ao controle de brilho pelo cabo.", "cx-sub", xalign=0,
                                     wrap=True, margin_start=18, margin_bottom=10, visible=False)
        g.append(self.r_brilho_aviso)
        g = grupo(p)
        _w, self.r_modo_tela = linha(g, "Modo de tela", "", "palette", "#D85A30", lambda: self.vai("modo_tela"))
        _w, self.r_noturno = linha(g, "Modo noturno", "", "dark_mode", "#534AB7", lambda: self.vai("noturno"))
        _w, self.r_desligar = linha(g, "Desligar a tela", "", "desktop_access_disabled", "#5F5E5A",
                                    lambda: self.vai("desligar"))
        _w, self.r_texto = linha(g, "Tamanho do texto", "", "format_size", "#378ADD", lambda: self.vai("texto"))
        self.lbl_hdmi = rotulo("Tela HDMI", "aj-lbl", xalign=0)
        p.append(self.lbl_hdmi)
        self.g_hdmi = grupo(p)
        _w, self.r_res = linha(self.g_hdmi, "Resolução", "", "aspect_ratio", "#185FA5", lambda: self.vai("resolucao"))
        _w, self.r_hz = linha(self.g_hdmi, "Taxa de atualização", "", "speed", "#0F6E56", lambda: self.vai("hz"))
        self.g_toque = grupo(p)
        _w, self.r_toque = linha(self.g_toque, "Calibrar toque", "", "touch_app", "#993C1D", self._calibra_inicio)
        p.append(rotulo("Tamanho", "aj-lbl", xalign=0))
        g_esc = grupo(p)
        _w, self.r_escala = linha(g_esc, "Escala da tela", "", "zoom_out_map", "#534AB7", lambda: self.vai("escala"))
        p.append(rotulo("Início", "aj-lbl", xalign=0))
        g_ini = grupo(p)
        linha(g_ini, "Só widgets no início", "Relógio, player e câmeras, sem os apps (eles ficam na gaveta)",
              extra=[chave(prefs()["inicio_widgets"],
                           lambda v: (poe(inicio_widgets=v), self.c.aplica_inicio_widgets()))])
        p.append(rotulo("Orientação", "aj-lbl", xalign=0))
        atual = "paisagem" if tema._tela[0] > tema._tela[1] else "retrato"
        grupo_radios(p, [("retrato", "Retrato", "Tela em pé (9:16)"),
                         ("paisagem", "Paisagem", "Tela deitada (16:9)")], atual,
                     lambda v: GLib.timeout_add(250, lambda: (self.c.trocar_orientacao(v), False)[1]))

    def _escala_pct(self):
        try:
            return int(open("/var/lib/multimidia/tela-escala").read().strip() or 100)
        except (OSError, ValueError):
            return 100

    def _escala_tela(self):
        p = self._pagina("escala", "Escala da tela")
        p.append(rotulo("Menor = cabe mais coisa na tela (tudo fica menor). A interface reinicia ao trocar.",
                        "cx-sub", xalign=0, wrap=True, margin_start=6))
        grupo_radios(p, [(100, "100%", "Padrão"), (90, "90%", ""), (80, "80%", "Parecido com um Chromebook")],
                     self._escala_pct(),
                     lambda v: None if v == self._escala_pct() else
                     GLib.timeout_add(250, lambda: (self.c.trocar_escala(v), False)[1]))

    def _mostra_tela(self):
        resumo(self.r_escala, f"{self._escala_pct()}%")
        hd = tela_hw.hdmi()
        self.lbl_hdmi.set_visible(hd)
        self.g_hdmi.set_visible(hd)
        if hd:
            w, h, hz = tela_hw.atual()
            res, _hz = tela_hw.escolha()
            nat = tela_hw.nativa()
            resumo(self.r_res, f"{w}×{h}" + (" · nativa" if not res else (f" · nativa {nat.replace('x', '×')}"
                                                                          if nat else "")))
            resumo(self.r_hz, f"{hz:g} Hz")
        toques = tela_hw.toques()
        self.g_toque.set_visible(bool(toques))
        if toques:
            resumo(self.r_toque, toques[0][1] + (" · calibrado" if tela_hw.calibrado(toques[0][0]) else "")
                   + (f" (+{len(toques) - 1})" if len(toques) > 1 else ""))
        p = prefs()
        resumo(self.r_modo_tela, ("Vívido" if p["cor_modo"] == "vivido" else "Natural") +
               {0: " · neutro"}.get(int(p["cor_balanco"]), " · mais frio" if p["cor_balanco"] < 0 else " · mais quente"))
        c = tema.conf()
        resumo(self.r_noturno, {"auto": f"Automático · {int(c.get('noite_ini', 18)):02d}:00 às "
                                        f"{int(c.get('noite_fim', 6)):02d}:00",
                                "noturno": "Ligado"}.get(c["modo"], "Desligado"))
        m = int(p["tela_desligar"])
        resumo(self.r_desligar, f"Após {m} min sem uso" if m else "Nunca")
        resumo(self.r_texto, {1.0: "Normal", 1.15: "Grande", 1.3: "Maior"}.get(float(p["escala"]), "Normal"))
        b = self.c.brilho_ddc()

        def chegou(v):
            self.lb_brilho.set_visible(v is not None)
            self.r_brilho_aviso.set_visible(v is None)
            if v is not None:
                self._sinc = True
                self.tela_brilho.set_value(v)
                self._sinc = False
        if b.ultimo is not None:
            chegou(b.ultimo)
        b.consulta(chegou)

    # ---- Resolucao e taxa (so na saida HDMI de verdade)
    def _resolucao(self):
        p = self._pagina("resolucao", "Resolução")
        p.append(rotulo("Só aparecem as resoluções 16:9 do monitor. Com 1280×720 a imagem fica mais nítida "
                        "(sem escala fracionada).", "cx-sub", xalign=0, wrap=True, margin_start=6))
        self.cx_res = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        p.append(self.cx_res)

    def _mostra_resolucao(self):
        _solta_filhos(self.cx_res)
        nat = tela_hw.nativa()
        res, _hz = tela_hw.escolha()
        ops = [("", "Automática", f"A do monitor ({nat.replace('x', '×')})" if nat else "A do monitor")]
        for (w, h), hzs in tela_hw.modos().items():
            sub = "Recomendada · mais nítida" if min(w, h) == 720 else ("Nativa" if f"{w}x{h}" == nat else "")
            ops.append((f"{w}x{h}", f"{w}×{h}", sub))
        grupo_radios(self.cx_res, ops, res, lambda v: self._troca_tela(v, tela_hw.hz_padrao(v) if v else ""))

    def _hz(self):
        p = self._pagina("hz", "Taxa de atualização")
        p.append(rotulo("60 Hz é o mais seguro: telas baratas podem piscar em taxas mais altas.", "cx-sub",
                        xalign=0, wrap=True, margin_start=6))
        self.cx_hz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        p.append(self.cx_hz)

    def _mostra_hz(self):
        _solta_filhos(self.cx_hz)
        w, h, agora = tela_hw.atual()
        res, hz = tela_hw.escolha()
        taxas = tela_hw.modos().get((w, h)) or [agora]
        perto = min(taxas, key=lambda x: abs(x - 60))
        ops = [(f"{x:g}", f"{x:g} Hz", "Padrão" if x == perto else "") for x in taxas]
        marcado = next((v for v, *_ in ops if abs(float(v) - agora) < 0.05), "")
        grupo_radios(self.cx_hz, ops, marcado, lambda v: self._troca_tela(res, v))

    def _troca_tela(self, res, hz):
        antes = tela_hw.estado_arquivos()
        tela_hw.grava_escolha(res, hz)
        if tela_hw.estado_arquivos() == antes:
            return
        tela_hw.aplica()

        def volta():
            tela_hw.restaura_arquivos(antes)
            tela_hw.aplica()
            self._apos_tela()
        GLib.timeout_add(900, lambda: (self._confirma("Manter esta tela?", self._apos_tela, volta), False)[1])

    def _apos_tela(self):
        nome = self.pilha.get_visible_child_name()
        f = getattr(self, f"_mostra_{nome}", None)
        if f:
            f()

    def _confirma(self, titulo, manter, voltar, segundos=15):
        """Manter / Voltar com contagem: sem resposta, volta como estava (tela preta ou toque torto nao prendem)."""
        w = getattr(self, "conf_win", None)
        if w is None:
            w = self.c._janela_overlay("confirma-tela", "casa-janela")
            sobre = Gtk.Overlay()
            sobre.set_child(Gtk.Box(hexpand=True, vexpand=True))
            cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, halign=Gtk.Align.CENTER,
                         valign=Gtk.Align.CENTER, width_request=520)
            cx.add_css_class("lm-dlg")
            w._t = Gtk.Label(xalign=0, wrap=True)
            w._t.add_css_class("lm-tit")
            w._s = Gtk.Label(xalign=0, wrap=True)
            w._s.add_css_class("lm-sub")
            bts = Gtk.Box(spacing=10, halign=Gtk.Align.END, margin_top=6)
            nao = Gtk.Button(label="Voltar")
            nao.add_css_class("lm-bt")
            nao.connect("clicked", lambda *_: self._conf_fim(False))
            sim = Gtk.Button(label="Manter")
            sim.add_css_class("lm-bt")
            sim.add_css_class("ok")
            sim.connect("clicked", lambda *_: self._conf_fim(True))
            bts.append(nao)
            bts.append(sim)
            for x in (w._t, w._s, bts):
                cx.append(x)
            sobre.add_overlay(cx)
            w.set_child(sobre)
            self.conf_win = w
        if getattr(self, "_conf_timer", None):
            GLib.source_remove(self._conf_timer)
        w._t.set_text(titulo)
        self._conf = (manter, voltar)
        self._conf_resta = segundos

        def tique():
            if self._conf_resta <= 0:
                self._conf_timer = None
                self._conf_fim(False)
                return False
            w._s.set_text(f"Volta como estava em {self._conf_resta} s")
            self._conf_resta -= 1
            return True
        tique()
        self._conf_timer = GLib.timeout_add(1000, tique)
        self.c._mostra_suave(w)

    def _conf_fim(self, manter):
        if getattr(self, "_conf_timer", None):
            GLib.source_remove(self._conf_timer)
            self._conf_timer = None
        conf, self._conf = getattr(self, "_conf", None), None
        self.c._esconde_suave(self.conf_win)
        if conf:
            GLib.idle_add(lambda: ((conf[0] if manter else conf[1])(), False)[1])

    # ---- Calibrar toque: 4 alvos em tela cheia; a matriz nova vale nos dois giros (ver tela_hw)
    ALVOS = ((0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9))

    def _calibra_inicio(self):
        toques = tela_hw.toques()
        if not toques:
            self.c._aviso("Nenhuma tela de toque na caixinha", 3, "touch_app")
            return
        if len(toques) == 1:
            self._calibra(toques[0])
            return
        rapida_ui.M.appinfo_ui.menu_simples(self.c, [
            ("touch_app", n, lambda t=(i, n, m): self._calibra(t), False) for i, n, m in toques], 420)

    def _calibra(self, toque):
        if not hasattr(self, "cal_win"):
            w = self.c._janela_overlay("calibra-toque", "calib-janela")
            sobre = Gtk.Overlay()
            area = Gtk.DrawingArea(hexpand=True, vexpand=True)
            area.set_draw_func(self._cal_desenha)
            g = Gtk.GestureClick(button=0)
            g.set_touch_only(True)  # mouse (Moonlight, Lan Mouse) nao conta: so o dedo na tela
            g.connect("pressed", self._cal_toque)
            area.add_controller(g)
            sobre.set_child(area)
            cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, halign=Gtk.Align.CENTER,
                         valign=Gtk.Align.CENTER)
            self.cal_txt = rotulo("", "calib-txt")
            self.cal_sub = rotulo("", "cx-sub", wrap=True, justify=Gtk.Justification.CENTER)
            cancela = Gtk.Button(label="Cancelar", halign=Gtk.Align.CENTER, margin_top=10)
            cancela.add_css_class("lm-bt")
            cancela.connect("clicked", lambda *_: self._cal_fecha())
            for x in (self.cal_txt, self.cal_sub, cancela):
                cx.append(x)
            sobre.add_overlay(cx)
            w.set_child(sobre)
            self.cal_win, self.cal_area = w, area
        self.cal = {"toque": toque, "pts": [], "giro": tela_hw.giro()}
        self._cal_textos()
        self.c._mostra_suave(self.cal_win)
        self.cal_area.queue_draw()
        self._cal_vigia = GLib.timeout_add_seconds(40, lambda: (self._cal_fecha(), False)[1])

    def _cal_textos(self, erro=""):
        n = len(self.cal["pts"])
        self.cal_txt.set_text("Toque no centro do alvo")
        self.cal_sub.set_text(erro or f"{n + 1} de {len(self.ALVOS)}")

    def _cal_desenha(self, _a, cr, w, h, *_):
        import math
        if not getattr(self, "cal", None):
            return
        n = len(self.cal["pts"])
        for i, (ax, ay) in enumerate(self.ALVOS):
            x, y = ax * w, ay * h
            if i < n:
                cr.set_source_rgba(0.36, 0.79, 0.65, 0.9)
            elif i == n:
                cr.set_source_rgba(0.43, 0.66, 1, 1)
            else:
                cr.set_source_rgba(1, 1, 1, 0.12)
            cr.set_line_width(3 if i == n else 2)
            cr.arc(x, y, 34, 0, 2 * math.pi)
            cr.stroke()
            if i == n:
                cr.move_to(x - 50, y)
                cr.line_to(x + 50, y)
                cr.move_to(x, y - 50)
                cr.line_to(x, y + 50)
                cr.set_line_width(1.5)
                cr.stroke()
                cr.arc(x, y, 5, 0, 2 * math.pi)
                cr.fill()

    def _cal_toque(self, _g, _n, x, y):
        if not getattr(self, "cal", None):
            return
        w, h = self.cal_area.get_width(), self.cal_area.get_height()
        self.cal["pts"].append((x / w, y / h))
        if len(self.cal["pts"]) < len(self.ALVOS):
            self._cal_textos()
            self.cal_area.queue_draw()
            return
        ident, _nome, antes = self.cal["toque"]
        try:
            nova, erro = tela_hw.calcula(ident, antes, self.cal["pts"], self.ALVOS, self.cal["giro"])
        except ValueError:
            self.cal["pts"] = []
            self._cal_textos("Os toques ficaram muito longe dos alvos. Vamos de novo.")
            self.cal_area.queue_draw()
            return
        print(f"calibra: giro={self.cal['giro']} toques={[(round(x, 4), round(y, 4)) for x, y in self.cal['pts']]} "
              f"antes={antes} nova={[round(v, 5) for v in nova]} erro={erro:.4f}", flush=True)
        self._cal_fecha()
        tela_hw.aplica_matriz(ident, nova)

        def manter():
            tela_hw.salva_matrizes()
            self._mostra_tela()
            self.c._aviso("Toque calibrado", 2, "touch_app")

        def voltar():
            tela_hw.aplica_matriz(ident, antes)
            self._mostra_tela()
        GLib.timeout_add(300, lambda: (self._confirma("O toque ficou certo?", manter, voltar), False)[1])

    def _cal_fecha(self):
        if getattr(self, "_cal_vigia", None):
            GLib.source_remove(self._cal_vigia)
            self._cal_vigia = None
        self.cal = None
        if hasattr(self, "cal_win"):
            self.c._esconde_suave(self.cal_win)

    # ---- Modo de tela (Vivido / Natural + balanco de branco), previa com o papel de parede do sistema
    def _modo_tela(self):
        p = self._pagina("modo_tela", "Modo de tela")
        pr = prefs()
        prev = Gtk.DrawingArea(content_height=230, hexpand=True)
        prev.add_css_class("aj-previa")
        prev.set_draw_func(self._desenha_previa)
        prev.set_overflow(Gtk.Overflow.HIDDEN)
        self.previa = prev
        p.append(prev)
        self.g_cor = grupo_radios(p, [("vivido", "Vívido", "Cores mais fortes"),
                                      ("natural", "Natural", "Cores mais suaves e fiéis")], pr["cor_modo"],
                                  lambda v: poe(cor_modo=v))
        g = grupo(p)
        linha(g, "Balanço de branco", "")
        sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -3, 3, 1)
        sc.set_draw_value(False)
        sc.set_round_digits(0)
        for k in range(-3, 4):
            sc.add_mark(k, Gtk.PositionType.BOTTOM, None)
        sc.add_css_class("aj-balanco")
        sc.set_value(pr["cor_balanco"])
        sc.set_margin_start(16)
        sc.set_margin_end(16)
        sc.connect("value-changed", lambda s: poe(cor_balanco=int(round(s.get_value()))))
        self.sc_balanco = sc
        g.append(sc)
        fq = Gtk.Box(margin_start=18, margin_end=18, margin_bottom=12)
        fq.append(rotulo("Frio", "cx-sub", xalign=0, hexpand=True))
        fq.append(rotulo("Quente", "cx-sub", xalign=1))
        g.append(fq)
        b = Gtk.Button(label="Voltar ao padrão", halign=Gtk.Align.CENTER, margin_top=6)
        b.add_css_class("cx-bt")
        b.connect("clicked", lambda *_: (poe(cor_modo="vivido", cor_balanco=0), self.sc_balanco.set_value(0),
                                         self.g_cor.marca("vivido")))
        p.append(b)

    def _desenha_previa(self, _a, cr, w, h, *_):
        import math
        r = 22
        cr.new_sub_path()
        cr.arc(w - r, r, r, -math.pi / 2, 0)
        cr.arc(w - r, h - r, r, 0, math.pi / 2)
        cr.arc(r, h - r, r, math.pi / 2, math.pi)
        cr.arc(r, r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()
        cr.clip()
        pid = tema.conf()["papel"]
        arq = tema.corte(pid, 720, 1280) if pid != "azul" else None
        if arq:
            try:
                from gi.repository import GdkPixbuf
                if getattr(self, "_prev_arq", None) != arq:
                    self._prev_pb, self._prev_arq = GdkPixbuf.Pixbuf.new_from_file(arq), arq
                pb = self._prev_pb
                f = max(w / pb.get_width(), h / pb.get_height())
                cr.translate((w - pb.get_width() * f) / 2, (h - pb.get_height() * f) / 2 - pb.get_height() * f * 0.15)
                cr.scale(f, f)
                Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
                cr.paint()
                return
            except Exception as e:
                print("ajustes: previa", e, flush=True)
        tema.pinta_fundo(cr, w, h)

    def _mostra_modo_tela(self):
        self.previa.queue_draw()

    # ---- Modo noturno
    def _noturno(self):
        p = self._pagina("noturno", "Modo noturno")
        pr = prefs()
        c = tema.conf()
        self.g_not = grupo_radios(p, [("colorido", "Desligado", ""), ("noturno", "Ligado", "Até você desligar"),
                                      ("auto", "Automático", "No horário abaixo")], c["modo"],
                                  lambda v: tema.muda(modo=v))
        p.append(rotulo("Horário", "aj-lbl", xalign=0))
        g = grupo(p)
        linha(g, "Começa", extra=[passo_hora(c.get("noite_ini", 18), lambda v: tema.muda(noite_ini=v))])
        linha(g, "Termina", extra=[passo_hora(c.get("noite_fim", 6), lambda v: tema.muda(noite_fim=v))])
        p.append(rotulo("Junto com o noturno", "aj-lbl", xalign=0))
        g = grupo(p)
        linha(g, "Diminuir o brilho", "O brilho volta ao normal quando o noturno acabar",
              extra=[chave(pr["not_brilho"], lambda v: poe(not_brilho=v))])
        g.append(_margem(chips([(10, "10%"), (20, "20%"), (30, "30%"), (50, "50%")], pr["not_brilho_pct"],
                               lambda v: poe(not_brilho_pct=v))))
        linha(g, "Cor mais quente", "Menos luz azul à noite", extra=[chave(pr["not_quente"],
                                                                          lambda v: poe(not_quente=v))])
        linha(g, "Ativar o Não perturbe", "Enquanto o noturno estiver ligado",
              extra=[chave(pr["not_dnd"], lambda v: poe(not_dnd=v))])

    def _mostra_noturno(self):
        self.g_not.marca(tema.conf()["modo"])

    # ---- Desligar a tela / Tamanho do texto
    def _desligar(self):
        p = self._pagina("desligar", "Desligar a tela")
        p.append(rotulo("Sem nenhum toque por este tempo, o monitor desliga pelo cabo. Qualquer toque liga de novo.",
                        "cx-sub", xalign=0, wrap=True, margin_start=6))
        grupo_radios(p, [(0, "Nunca", ""), (5, "5 minutos", ""), (15, "15 minutos", ""), (30, "30 minutos", ""),
                         (60, "1 hora", "")], int(prefs()["tela_desligar"]), lambda v: poe(tela_desligar=v))

    def _texto(self):
        p = self._pagina("texto", "Tamanho do texto")
        grupo_radios(p, [(1.0, "Normal", ""), (1.15, "Grande", ""), (1.3, "Maior", "")], float(prefs()["escala"]),
                     lambda v: poe(escala=v))
        p.append(rotulo("Aa  Assim fica o texto dos menus e das listas.", "cx-nome", xalign=0, margin_start=6,
                        margin_top=8))

    # ---- Modo descanso
    def _descanso(self):
        p = self._pagina("descanso", "Modo descanso")
        dp = descanso.prefs()
        g = grupo(p)
        linha(g, "Modo descanso", "Sem música e sem toque, mostra o relógio",
              extra=[chave(dp["ativo"], lambda v: descanso.poe_pref(ativo=v))])
        p.append(rotulo("Entrar após", "aj-lbl", xalign=0))
        p.append(_margem(chips([(m, f"{m} min") for m in descanso.OPCOES_MIN], dp["minutos"],
                               lambda v: descanso.poe_pref(minutos=v)), 0))
        g = grupo(p)
        linha(g, "Música tira do descanso", "Quando uma música começa a tocar, volta para a tela",
              extra=[chave(dp["musica_sai"], lambda v: descanso.poe_pref(musica_sai=v))])
        linha(g, "Anti-burn-in", "O relógio muda de lugar aos poucos para não marcar a tela",
              extra=[chave(dp["antiburn"], lambda v: descanso.poe_pref(antiburn=v))])
        # modo escuro: as opcoes dele so aparecem com ele ligado
        p.append(rotulo("Modo escuro", "aj-lbl", xalign=0))
        g = grupo(p)
        sub = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=p.get_spacing(), visible=dp["escurecer"])

        def escuro(v):
            descanso.poe_pref(escurecer=v)
            sub.set_visible(v)
        linha(g, "Escurecer", "Tela escura, relógio fraco", extra=[chave(dp["escurecer"], escuro)])
        p.append(sub)
        sub.append(rotulo("Escurecer após", "aj-lbl", xalign=0))
        sub.append(_margem(chips([(m, f"{m} min") for m in descanso.OPCOES_ESCURO], dp["escuro_min"],
                                 lambda v: descanso.poe_pref(escuro_min=v)), 0))
        g = grupo(sub)
        linha(g, "Desbloquear com 2 toques", "1º toque volta o papel, 2º sai",
              extra=[chave(dp["dois_toques"], lambda v: descanso.poe_pref(dois_toques=v))])
        linha(g, "Baixar o brilho à noite", "No horário do modo noturno (mesmo desligado)",
              extra=[chave(dp["brilho_noite"], lambda v: descanso.poe_pref(brilho_noite=v))])
        bts = Gtk.Box(spacing=10, homogeneous=True, margin_top=4)
        for txt, esc in (("Ver descanso", False), ("Ver escuro", True)):
            b = Gtk.Button(label=txt)
            b.add_css_class("cx-bt")
            b.connect("clicked", lambda _b, esc=esc: self._ver_descanso(esc))
            bts.append(b)
        p.append(bts)

    def _ver_descanso(self, escuro):
        if self.flutuante and self.ao_fechar:
            self.ao_fechar()
        d = self.c.descanso
        d.abre()
        if escuro:
            GLib.timeout_add(900, lambda: (d._escurece(True), False)[1])

    # ---- Apps
    def _apps(self):
        self.p_apps = self._pagina("apps", "Apps")
        self._apps_chave = None
        self.p_padrao = self._pagina("apps_padrao", "Apps padrão")

    def _mostra_apps(self):
        import navegador
        cat = self.c.cat
        k = (tuple(sorted(cat.apps)), getattr(navegador.atual(cat), "id", None))
        if k == self._apps_chave:
            return
        self._apps_chave = k
        rapida_ui.M.limpa(self.p_apps)
        g = grupo(self.p_apps)
        nav = navegador.atual(cat)
        linha(g, "Apps padrão", f"Links: {nav.nome}" if nav else "Escolha o navegador dos links", "tune", "#0F6E56",
              cb=lambda: self.vai("apps_padrao"))
        g = grupo(self.p_apps)
        for a in sorted(cat.apps.values(), key=lambda a: a.nome.lower()):
            if getattr(a, "atalho", None):
                continue
            if a.glifo:  # a mesma bola das outras linhas (cor do app, simbolo branco)
                linha(g, a.nome, "", a.glifo, a.cor or "#5b6b8c", cb=lambda i=a.id: self._abre_info(i))
                continue
            w, _s = linha(g, a.nome, "", cb=lambda i=a.id: self._abre_info(i))
            ic = rapida_ui.circulo_app(a, 44, 24)  # app de fora: o icone dele num circulo claro
            ic.set_hexpand(False)
            ic.set_halign(Gtk.Align.START)
            w.get_child().prepend(ic)

    def _mostra_apps_padrao(self):
        import navegador
        cat = self.c.cat
        navs, p = navegador.lista(cat), self.p_padrao
        rapida_ui.M.limpa(p)
        p.append(rotulo("Navegador", "aj-lbl", xalign=0))
        if not navs:
            linha(grupo(p), "Nenhum navegador instalado", "Instale um pela Loja", "public", "#5F5E5A")
            return
        nav = navegador.atual(cat)
        grupo_radios(p, [(a.id, a.nome, "") for a in navs], nav.id if nav else None,
                     lambda v: navegador.define(cat, v))
        p.append(rotulo("Abre os links da caixinha e dos outros apps. Os instalados pela Loja aparecem aqui sozinhos.",
                        "aj-lbl", xalign=0, wrap=True))

    def _abre_info(self, ident):
        ai = self.c.appinfo
        ai.ident = ident
        ai._monta()
        self.vai("appinfo")

    # ---- Teclado e entrada
    def _entrada(self):
        p = self._pagina("entrada", "Teclado e entrada")
        pr = prefs()
        p.append(rotulo("Teclado virtual", "aj-lbl", xalign=0))
        g = grupo(p)
        linha(g, "Teclado na tela", "Aparece quando você toca num campo de texto", "keyboard", "#7F77DD",
              extra=[chave(pr["teclado_virtual"], lambda v: (poe(teclado_virtual=v), self._teclado_vigia()))])
        self.sw_fisico = chave(pr["teclado_com_fisico"],
                               lambda v: (poe(teclado_com_fisico=v), self._teclado_vigia()))
        _w, self.r_fisico = linha(g, "Mostrar com teclado físico", "", "keyboard_alt", "#5F5E5A",
                                  extra=[self.sw_fisico])
        linha(g, "Tamanho das teclas", "")
        g.append(_margem(chips([(1.0, "Pequeno"), (1.25, "Normal"), (1.5, "Grande")], float(pr["teclado_tam"]),
                               lambda v: (poe(teclado_tam=v), self._teclado_vigia()))))
        p.append(rotulo("Teclado físico", "aj-lbl", xalign=0))
        g = grupo(p)
        linha(g, "Layout", "Português (Brasil) · ABNT2", "language", "#1d9e75")
        linha(g, "Atalhos", "Super: drawer · Ctrl+Alt+H: início · Alt+Tab: trocar de app · Ctrl+Alt+N: central "
                            "de ações · Ctrl+Alt+S: Ajustes", "keyboard_command_key", "#378ADD")

    def _teclado_vigia(self):
        t = getattr(self.c, "teclado", None)
        if t:
            t._estado = None
            t._vigia()
            GLib.timeout_add(400, lambda: (self._mostra_entrada(), False)[1])

    def _mostra_entrada(self):
        t = getattr(self.c, "teclado", None)
        f = t.fisicos if t else []
        resumo(self.r_fisico, ("Conectado: " + ", ".join(f)) if f else "Nenhum teclado físico conectado agora")

    # ---- Seguranca (PIN)
    def _seguranca(self):
        p = self._pagina("seguranca", "Segurança")
        g = grupo(p)
        _w, self.r_pin = linha(g, "PIN", "", "pin", "#0F6E56", lambda: self._troca_pin())
        self.bt_tira_pin = Gtk.Button(label="Remover PIN", halign=Gtk.Align.START, margin_start=4)
        self.bt_tira_pin.add_css_class("cx-bt")
        self.bt_tira_pin.connect("clicked", lambda *_: self.pede_pin(lambda: (poe(pin=""), self._mostra_seguranca()),
                                                                      "Digite o PIN atual"))
        p.append(rotulo("Pedir o PIN para", "aj-lbl", xalign=0))
        self.g_usos = grupo(p)
        pr = prefs()
        linha(self.g_usos, "Sair do modo descanso", "", extra=[chave(pr["pin_descanso"],
                                                                      lambda v: poe(pin_descanso=v))])
        linha(self.g_usos, "Abrir Conexões", "Lá ficam os tokens e senhas", extra=[chave(pr["pin_conexoes"],
                                                                                        lambda v: poe(pin_conexoes=v))])
        _w, self.r_bloq = linha(self.g_usos, "Apps bloqueados", "", "apps", "#534AB7",
                                lambda: self.vai("seg_apps"))
        # lista dos apps (montada a cada visita: apps instalados/removidos entram e saem)
        pa = self._pagina("seg_apps", "Apps bloqueados")
        pa.append(rotulo("Estes apps pedem o PIN para abrir. Depois de liberado, o app fica livre até fechar "
                         "ou a caixinha entrar no modo descanso.", "aj-lbl", xalign=0, wrap=True))
        self.g_bloq = grupo(pa)
        p.append(self.bt_tira_pin)

    def _mostra_seg_apps(self):
        g = self.g_bloq
        while g.get_first_child():
            g.remove(g.get_first_child())
        bloq = set(prefs().get("pin_apps") or [])
        cat = getattr(self.c, "cat", None)
        apps = sorted((a for i, a in (cat.apps.items() if cat else []) if i not in ("ajustes", "conexoes")),  # Conexoes tem a chave propria
                      key=lambda a: a.nome.lower())

        def muda(ident, v):
            atual = [i for i in (prefs().get("pin_apps") or []) if i != ident]
            if v:
                atual.append(ident)
            poe(pin_apps=atual)
        for a in apps:
            w, _s = linha(g, a.nome, "", extra=[chave(a.id in bloq, lambda v, i=a.id: muda(i, v))])
            h = w.get_first_child()
            if a.gicon:
                im = Gtk.Image.new_from_gicon(a.gicon)
                im.set_pixel_size(36)
                h.prepend(im)
            else:
                h.prepend(bola(a.glifo or "apps", a.cor or "#5F5E5A"))

    def _mostra_seguranca(self):
        n = len(prefs().get("pin_apps") or [])
        resumo(self.r_bloq, f"{n} app{'s' if n != 1 else ''}" if n else "Nenhum")
        tem = bool(prefs()["pin"])
        resumo(self.r_pin, "Trocar o PIN" if tem else "Definir um PIN de 4 a 6 números")
        self.g_usos.set_sensitive(tem)
        self.bt_tira_pin.set_visible(tem)

    def _troca_pin(self):
        def novo():
            def conf(p1):
                self.pede_pin(lambda p2=None: None, "Repita o novo PIN", novo=True,
                              confere=lambda p2: (poe(pin=p2), self._mostra_seguranca(),
                                                  self.c._aviso("PIN salvo", 2, "lock"))[0] if p2 == p1 else False)
            self.pede_pin(None, "Novo PIN", novo=True, confere=lambda p1: (GLib.idle_add(lambda: (conf(p1), False)[1]),
                                                                           True)[1])
        if prefs()["pin"]:
            self.pede_pin(novo, "Digite o PIN atual")
        else:
            novo()

    def pede_pin(self, ok, titulo="Digite o PIN", novo=False, confere=None):
        """Teclado numerico proprio (por cima de tudo). confere(pin) -> True fecha; sem confere: compara com o PIN."""
        if not hasattr(self, "pin_win"):
            self._monta_pin()
        self._pin_ok, self._pin_conf, self._pin_txt = ok, confere, ""
        self.pin_titulo.set_text(titulo)
        self.pin_erro.set_text("")
        self.pin_pontos.set_text("")
        self.c._mostra_suave(self.pin_win)

    def _monta_pin(self):
        w = self.c._janela_overlay("pin", "casa-janela")
        self.pin_win = w
        sobre = Gtk.Overlay()
        fundo = Gtk.Box(hexpand=True, vexpand=True)
        fundo.add_css_class("fundo-pin")
        g = Gtk.GestureClick()
        g.connect("released", lambda *_: self.c._esconde_suave(self.pin_win))
        fundo.add_controller(g)
        sobre.set_child(fundo)
        d = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, halign=Gtk.Align.CENTER,
                    valign=Gtk.Align.CENTER)
        d.add_css_class("aj-pin-dlg")
        d.add_controller(Gtk.GestureClick())
        d.append(rapida_ui.icone("lock", "topo-icone"))
        self.pin_titulo = rotulo("", "aj-titulo-pin")
        d.append(self.pin_titulo)
        self.pin_pontos = rotulo("", "aj-pin-pontos")
        d.append(self.pin_pontos)
        self.pin_erro = rotulo("", "aj-erro")
        d.append(self.pin_erro)
        gr = Gtk.Grid(row_spacing=12, column_spacing=16, halign=Gtk.Align.CENTER)
        teclas = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "⌫", "0", "✓"]
        for i, t in enumerate(teclas):
            b = Gtk.Button(label=t)
            b.add_css_class("aj-tecla")
            b.connect("clicked", lambda _b, t=t: self._tecla(t))
            gr.attach(b, i % 3, i // 3, 1, 1)
        d.append(gr)
        sobre.add_overlay(d)
        w.set_child(sobre)

    def _tecla(self, t):
        if t == "⌫":
            self._pin_txt = self._pin_txt[:-1]
        elif t == "✓":
            self._pin_fim()
            return
        elif len(self._pin_txt) < 6:
            self._pin_txt += t
        self.pin_pontos.set_text("●" * len(self._pin_txt))
        self.pin_erro.set_text("")
        alvo = prefs()["pin"]
        if not self._pin_conf and alvo and len(self._pin_txt) == len(alvo):
            self._pin_fim()

    def _pin_fim(self):
        txt = self._pin_txt
        if self._pin_conf:
            if len(txt) < 4:
                self.pin_erro.set_text("Use de 4 a 6 números")
                return
            res = self._pin_conf(txt)
            if res is False:
                self.pin_erro.set_text("Os PINs não batem")
                self._pin_txt = ""
                self.pin_pontos.set_text("")
                return
            self.c._esconde_suave(self.pin_win)
            return
        if txt == prefs()["pin"]:
            self.c._esconde_suave(self.pin_win)
            if self._pin_ok:
                GLib.idle_add(lambda: (self._pin_ok(), False)[1])
        else:
            self.pin_erro.set_text("PIN errado")
            self._pin_txt = ""
            self.pin_pontos.set_text("")

    # ---- Sistema: monitor do servidor, data e hora, backup, armazenamento, reiniciar a interface
    def _sistema(self):
        p = self._pagina("sistema_menu", "Sistema")
        g = grupo(p)
        _w, self.r_serv = linha(g, "Monitor do servidor", "", "monitor_heart", "#5F5E5A", lambda: self.vai("sistema"))
        _w, self.r_hora = linha(g, "Data e hora", "", "schedule", "#3949ab", lambda: self.vai("datahora"))
        linha(g, "Backup das configurações", "Exportar · Restaurar", "backup", "#1e88e5", lambda: self.vai("backup"))
        _w, self.r_ota_menu = linha(g, "Atualizações", "", "system_update", "#13a37a", lambda: self.vai("ota"))
        _w, self.r_disco = linha(g, "Armazenamento", "", "storage", "#BA7517")
        g = grupo(p)
        linha(g, "Reiniciar a interface", "A tela recarrega em 2 segundos (as músicas continuam)", "refresh",
              "#378ADD", lambda: self.c.reinicia_interface())

    def _mostra_sistema_menu(self):
        resumo(self.r_ota_menu, f"Versão {versao()}" + (f" · {self._ota_nova} disponível" if self._ota_nova else ""))
        sis = getattr(self.c, "sistema", None)
        resumo(self.r_serv, sis.resumo() if sis else "")
        resumo(self.r_hora, time.strftime("%H:%M · ") + _fuso_nome())
        try:
            u = shutil.disk_usage("/")
            resumo(self.r_disco, f"{u.used / 1024 ** 3:.1f} GB usados de {u.total / 1024 ** 3:.0f} GB "
                                 f"({u.free / 1024 ** 3:.1f} GB livres)")
        except OSError:
            resumo(self.r_disco, "")

    def _datahora(self):
        p = self._pagina("datahora", "Data e hora")
        g = grupo(p)
        _w, self.r_agora = linha(g, "Agora", "", "schedule", "#3949ab")
        linha(g, "Sincronização", "Automática, pelo relógio do servidor", "sync", "#5F5E5A")
        p.append(rotulo("Fuso horário", "aj-lbl", xalign=0))
        self.g_fuso = grupo_radios(p, [(z, n, z.replace("_", " ")) for z, n in FUSOS], _fuso(), self._muda_fuso)

    def _mostra_datahora(self):
        resumo(self.r_agora, time.strftime("%d/%m/%Y · %H:%M"))
        self.g_fuso.marca(_fuso())

    def _muda_fuso(self, z):
        r = subprocess.run(["sudo", "-n", "/usr/local/bin/caixinha-fuso", z], capture_output=True, text=True)
        if r.returncode != 0:
            self.c._aviso("Não consegui trocar o fuso", 3, "error_outline")
            return
        os.environ["TZ"] = z
        time.tzset()
        self._mostra_datahora()
        self.c._aviso(f"Fuso: {dict(FUSOS)[z].split(' (')[0]}", 2.5, "schedule")

    def _backup(self):
        self.p_backup = self._pagina("backup", "Backup das configurações")

    def _mostra_backup(self):
        p = self.p_backup
        rapida_ui.M.limpa(p)
        p.append(rotulo("Guarda a barra, o drawer (com as pastas), os papéis, as câmeras, os ajustes e as conexões. "
                        "Restaurar volta tudo como estava e recarrega a tela.", "cx-sub", xalign=0, wrap=True,
                        margin_start=6))
        b = Gtk.Button(label="Fazer backup agora", halign=Gtk.Align.START)
        b.add_css_class("cx-bt")
        b.add_css_class("forte")
        b.connect("clicked", lambda *_: (self._faz_backup(), self._mostra_backup()))
        p.append(b)
        p.append(rotulo("Backups guardados", "aj-lbl", xalign=0))
        g = grupo(p)
        lst = _backups()
        for nome in lst[:12]:
            data = nome[7:-7].replace("_", " ")
            mais = rapida_ui.bt_redondo("more_vert", lambda: None, "pequeno")
            mais.connect("clicked", lambda bt, n=nome: self._menu_backup(bt, n))
            linha(g, data, f"{os.path.getsize(os.path.join(BACKUPS, nome)) / 1024:.0f} KB", "inventory_2", "#1e88e5",
                  extra=[mais])
        if not lst:
            linha(g, "Nenhum backup ainda", "")

    def _faz_backup(self):
        try:
            os.makedirs(BACKUPS, exist_ok=True)
            nome = os.path.join(BACKUPS, time.strftime("backup-%Y-%m-%d_%H-%M.tar.gz"))
            with tarfile.open(nome, "w:gz") as t:
                for arq in _arquivos_backup():
                    t.add(arq)
            for velho in _backups()[20:]:
                os.remove(os.path.join(BACKUPS, velho))
            self.c._aviso("Backup feito", 2, "backup")
        except Exception as e:
            self.c._aviso(f"Backup falhou: {e}"[:70], 4, "error_outline")

    def _menu_backup(self, b, nome):
        pt = b.compute_point(b.get_root(), _ponto(0, 0))
        y = pt[1].y if pt and pt[0] else 600
        rapida_ui.M.appinfo_ui.menu_simples(self.c, [
            ("settings_backup_restore", "Restaurar este backup", lambda: self._restaura(nome), False), None,
            ("delete", "Apagar", lambda: (os.remove(os.path.join(BACKUPS, nome)), self._mostra_backup()), True)],
            360, y_abaixo=y + 44, y_acima=y - 4)

    def _restaura(self, nome):
        try:
            self._faz_backup()  # antes de restaurar, guarda o estado de agora
            permitidos = set(_arquivos_backup(todos=True))
            with tarfile.open(os.path.join(BACKUPS, nome)) as t:
                for m in t.getmembers():
                    destino = "/" + m.name.lstrip("/")
                    if m.isfile() and destino in permitidos:
                        dados = t.extractfile(m).read()
                        with open(destino, "wb") as f:
                            f.write(dados)
            self.c._aviso("Restaurado: recarregando…", 2, "settings_backup_restore")
            GLib.timeout_add(1500, lambda: self.c.reinicia_interface())
        except Exception as e:
            self.c._aviso(f"Não consegui restaurar: {e}"[:70], 4, "error_outline")

    # ---- Sobre
    # ---- Atualizacoes (OTA): /usr/local/sbin/multimidia-ota via sudo; baixa do GitHub e troca so o programa
    _ota_nova = None
    _ota_confirma = None

    def _ota(self):
        p = self._pagina("ota", "Atualizações")
        g = grupo(p)
        _w, self.r_ota_ver = linha(g, "Versão instalada", "", "info", "#185FA5")
        self.b_ota_busca, self.r_ota_busca = linha(g, "Procurar atualização", "", "refresh", "#378ADD",
                                                   self._ota_verifica, seta=False)
        g = grupo(p)
        self.b_ota_inst, self.r_ota_inst = linha(g, "Instalar", "", "system_update", "#13a37a",
                                                 self._ota_instala, seta=False)
        self.g_ota_inst = g
        self.l_ota_notas = rotulo("", "cx-sub", xalign=0, wrap=True, margin_start=6)
        p.append(self.l_ota_notas)
        g = grupo(p)
        self.b_ota_volta, self.r_ota_volta = linha(g, "Voltar para a versão anterior",
                                                   "Desfaz a última atualização", "history", "#5F5E5A",
                                                   self._ota_volta, seta=False)
        self.g_ota_volta = g
        p.append(rotulo("Só o programa é trocado: configurações, senhas, apps e o que está salvo ficam como estão. "
                        "A interface reinicia sozinha no fim.", "cx-sub", xalign=0, wrap=True, margin_start=6))

    def _mostra_ota(self):
        resumo(self.r_ota_ver, f"Caixinha {versao()}")
        self._ota_confirma = None
        self.g_ota_inst.set_visible(bool(self._ota_nova))
        self.l_ota_notas.set_visible(bool(self._ota_nova))
        self.g_ota_volta.set_visible(subprocess.run(["sudo", "-n", OTA, "tem-anterior"],
                                                    capture_output=True).returncode == 0)
        if self._ota_nova:
            resumo(self.r_ota_inst, "Toque para instalar")
        else:
            resumo(self.r_ota_busca, "")

    def _ota_roda(self, args, fim):
        """Roda o ajudante numa thread (baixar demora) e chama fim(codigo, saida, erro) na thread da tela."""
        import threading

        def vai():
            try:
                r = subprocess.run(["sudo", "-n", OTA] + args, capture_output=True, text=True, timeout=600)
                res = (r.returncode, r.stdout, r.stderr.strip())
            except (OSError, subprocess.TimeoutExpired) as e:
                res = (99, "", str(e))
            GLib.idle_add(lambda: (fim(*res), False)[1])
        threading.Thread(target=vai, daemon=True).start()

    def _ota_verifica(self):
        resumo(self.r_ota_busca, "Procurando…")
        self.b_ota_busca.set_sensitive(False)

        def fim(cod, out, err):
            self.b_ota_busca.set_sensitive(True)
            if cod != 0:
                resumo(self.r_ota_busca, f"Não deu: {err or 'erro ' + str(cod)}")
                return
            linhas = out.splitlines()
            nova = linhas[1].split(" ", 1)[1] if len(linhas) > 1 and " " in linhas[1] else ""
            if nova and _ver_tupla(nova) > _ver_tupla(versao()):
                self._ota_nova = nova
                resumo(self.r_ota_busca, f"Versão {nova} disponível")
                notas = [l for l in linhas[2:] if l.strip()]
                self.l_ota_notas.set_text("Novidades:\n" + "\n".join("• " + l for l in notas) if notas else "")
            else:
                self._ota_nova = None
                resumo(self.r_ota_busca, f"Tudo em dia ({time.strftime('%H:%M')})")
            self._mostra_ota()
            if self._ota_nova:
                resumo(self.r_ota_busca, f"Versão {self._ota_nova} disponível")
        self._ota_roda(["verificar"], fim)

    def _ota_instala(self):
        if not self._ota_nova:
            return
        if self._ota_confirma != "instalar":  # segundo toque confirma (nada de instalar por engano)
            self._ota_confirma = "instalar"
            resumo(self.r_ota_inst, f"Toque de novo para instalar a {self._ota_nova}")
            return
        self._ota_confirma = None
        resumo(self.r_ota_inst, "Baixando e instalando… a tela reinicia sozinha")
        self.b_ota_inst.set_sensitive(False)

        def fim(cod, out, err):
            self.b_ota_inst.set_sensitive(True)
            resumo(self.r_ota_inst, "Pronto, reiniciando…" if cod == 0 else f"Não instalou: {err or cod}")
        self._ota_roda(["aplicar"], fim)

    def _ota_volta(self):
        if self._ota_confirma != "voltar":
            self._ota_confirma = "voltar"
            resumo(self.r_ota_volta, "Toque de novo para voltar")
            return
        self._ota_confirma = None
        resumo(self.r_ota_volta, "Voltando… a tela reinicia sozinha")

        def fim(cod, out, err):
            resumo(self.r_ota_volta, "Pronto, reiniciando…" if cod == 0 else f"Não deu: {err or cod}")
        self._ota_roda(["voltar"], fim)

    # ---- Nome da caixinha (central de acoes, Home Assistant, Bluetooth e Moonlight)
    def _nome(self):
        p = self._pagina("nome", "Nome da caixinha")
        p.append(rotulo("Aparece na central de ações, no Home Assistant, no Bluetooth dos celulares e no Moonlight.",
                        "cx-sub", xalign=0, wrap=True, margin_start=6))
        campo = Gtk.Box(margin_start=6, margin_end=6)
        campo.add_css_class("casa-campo")
        self.e_nome = Gtk.Entry(hexpand=True, max_length=40, placeholder_text="Ex.: Caixinha da sala")
        self.e_nome.connect("activate", lambda *_: self._salva_nome())
        campo.append(self.e_nome)
        p.append(campo)
        bts = Gtk.Box(halign=Gtk.Align.END, margin_end=6)
        b = Gtk.Button(label="Salvar")
        b.add_css_class("botao")
        b.add_css_class("azul")
        b.connect("clicked", lambda *_: self._salva_nome())
        bts.append(b)
        p.append(bts)

    def _mostra_nome(self):
        self.e_nome.set_text(getattr(self.c, "nome_caixinha", None) or "Caixinha")

    def _salva_nome(self):
        nome = self.e_nome.get_text().strip()
        if nome:
            self.c.renomear(nome)
            self.volta()

    def _sobre(self):
        p = self._pagina("sobre", "Sobre")
        g = grupo(p)
        _w, self.r_nome = linha(g, "Nome da caixinha", "", "edit", "#7F77DD", lambda: self.vai("nome"))
        self.r_sobre_l = {}
        for k, nome, ic, cor in (("versao", "Versão", "info", "#185FA5"), ("ligada", "Ligada há", "timer", "#5F5E5A"),
                                 ("rede", "Rede", "lan", "#1d9e75"), ("bt", "Bluetooth", "bluetooth", "#2f6fe4"),
                                 ("ha", "Home Assistant (MQTT)", "home", "#13a37a"),
                                 ("ponte", "Extensão “Tocar na Caixinha”", "extension", "#D4537E")):
            _w, s = linha(g, nome, "", ic, cor)
            self.r_sobre_l[k] = s

    def _uptime(self):
        try:
            s = float(open("/proc/uptime").read().split()[0])
        except (OSError, ValueError):
            return "?"
        d, h, m = int(s // 86400), int(s % 86400 // 3600), int(s % 3600 // 60)
        return f"{d} dia{'s' if d != 1 else ''} e {h} h" if d else (f"{h} h {m} min" if h else f"{m} min")

    def _mostra_sobre(self):
        e = getattr(self.c, "estado", None) or {}
        ver = versao()
        try:
            mac = open("/sys/class/net/eth0/address").read().strip()
        except OSError:
            mac = "?"
        import local
        meu_ip = local.ip()
        resumo(self.r_nome, getattr(self.c, "nome_caixinha", None) or "Caixinha")
        txt = {"versao": f"Caixinha {ver}", "ligada": self._uptime(), "rede": f"{meu_ip} · cabo · MAC {mac}",
               "bt": str(e.get("bluetooth") or "—"), "ha": "conectado" if e.get("mqtt") else "desconectado",
               "ponte": f"{meu_ip} · chave {rapida_ui.M.ponte_chave()}"}
        for k, s in self.r_sobre_l.items():
            resumo(s, txt[k])


# ===================================================================== utilidades
def _ponto(x, y):
    from gi.repository import Graphene
    p = Graphene.Point()
    p.x, p.y = x, y
    return p


def _margem(w, cima=0):
    """Controle (pilulas, barra) embaixo do titulo da opcao: os dois sao um item so. O risco fica depois do controle,
    separando da proxima opcao, e nao entre o titulo e o controle."""
    w.add_css_class("aj-controle")
    w.set_margin_top(cima)

    def entrou(*_):
        ant = w.get_prev_sibling()
        if ant is not None and ant.has_css_class("aj-linha"):
            ant.add_css_class("com-controle")
        return False
    w.connect("notify::parent", lambda *_: GLib.idle_add(entrou))
    return w


def _fuso():
    try:
        return open("/etc/timezone").read().strip() or os.path.realpath("/etc/localtime").split("zoneinfo/")[-1]
    except OSError:
        return os.path.realpath("/etc/localtime").split("zoneinfo/")[-1]


def _fuso_nome():
    z = _fuso()
    return dict(FUSOS).get(z, z).split(" (")[0]


def _arquivos_backup(todos=False):
    base = ["/var/lib/multimidia/" + f for f in ("barra.json", "drawer.json", "inicio.json", "atalhos.json",
                                                 "cameras.json", "casa.json", "descanso.json", "links.json",
                                                 "relogio.json", "tema.json", "ajustes.json", "apps.modo",
                                                 "tela-resolucao", "grade.json")]
    base += ["/etc/multimidia/" + f for f in ("ha.env", "frigate.env", "proxmox.env", "conexoes.env")]
    base += ["/etc/caixinha/mqtt.env"]
    return base if todos else [a for a in base if os.path.isfile(a) and os.access(a, os.R_OK)]


def _backups():
    try:
        return sorted((f for f in os.listdir(BACKUPS) if f.startswith("backup-") and f.endswith(".tar.gz")),
                      reverse=True)
    except OSError:
        return []


def _solta_filhos(cx):
    while (f := cx.get_first_child()) is not None:
        cx.remove(f)


def _solta(w):
    p = w.get_parent()
    if p is None:
        return
    if isinstance(p, (Gtk.Overlay, Gtk.ScrolledWindow, Gtk.Viewport, Gtk.Window)) and p.get_child() is w:
        p.set_child(None)
    elif hasattr(p, "remove"):
        p.remove(w)
    else:
        w.unparent()


def brilho_limitado(c, escala):
    """Barra de brilho mexida: respeita o limite do modo noturno (volta a barra para ele) e manda para a tela."""
    v = int(escala.get_value())
    aj = getattr(c, "ajustes", None)
    lim = aj.efeitos.limite_brilho() if aj else 100
    if v > lim:
        escala.set_value(lim)
        return
    c.brilho_ddc().define(v)
