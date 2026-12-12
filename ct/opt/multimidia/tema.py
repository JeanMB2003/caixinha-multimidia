"""
Tema da central (como o "Papel de parede e estilo" do ChromeOS).

Um matiz (tirado do papel de parede, ou escolhido) gera as cores de tudo: cada CSS da central passa por
carrega(), que troca os azuis (os de sempre: #06143d, #0d2a74, #2f6fe4, #6CCBFF ...) pela mesma cor no matiz do
tema. O "Azul (padrao)" colorido e exatamente o visual antigo (CSS sem mudanca nenhuma).
Modo noturno: os fundos azuis viram cinza escuro, os destaques ficam suaves.

Config: /var/lib/multimidia/tema.json
Papeis do sistema: /opt/multimidia/papeis/*.jpg; enviados pelo usuario: /var/lib/multimidia/papeis/
Cortes no tamanho da tela e miniaturas: /var/lib/multimidia/papeis-cache/
"""
import colorsys
import glob
import json
import math
import os
import re
import threading
import time

from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

CONF = "/var/lib/multimidia/tema.json"
PAPEIS = "/opt/multimidia/papeis"
MEUS = "/var/lib/multimidia/papeis"
CACHE = "/var/lib/multimidia/papeis-cache"
BASE_H = 222  # matiz do azul de sempre
# papeis do ChromeOS (github.com/pacman2108/wallpapers-chromeos, pasta Colors): matiz ja medido
SISTEMA = [("Berry", 344), ("Bubbly", 21), ("Dreamy", 175), ("Fizzy", 210), ("Hazy", 229), ("Misty", 196),
           ("Mystery", 261), ("Peachy", 18), ("Shimmery", 162), ("Spacey", 217), ("Stormy", 227), ("Swirly", 356)]
# amostras de cor (a 1a e sempre a do papel de parede): None = cinza
AMOSTRAS = [None, 268, 22, 214, 160, "cinza"]

_PADRAO = {"papel": "azul", "auto": True, "matiz": None, "modo": "colorido", "fonte_auto": True,
           "noite_ini": 18, "noite_fim": 6}  # modo Auto: noturno das noite_ini as noite_fim (horas cheias)
_HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")

_provs = []  # (provider, css original)
# "Tamanho do texto" (Ajustes): o CSS usa font-size em px, que o gtk-xft-dpi nao muda - multiplica aqui
_FONTE_RE = re.compile(r"font-size:\s*([0-9.]+)px")
_fonte = 1.0


def _fontes(css):
    if _fonte == 1.0:
        return css
    def sub(m):
        n = float(m.group(1))  # so texto: relogio gigante e icones grandes (> 40 px) ficam como estao
        return f"font-size: {round(n * _fonte) if n <= 40 else m.group(1)}px"
    return _FONTE_RE.sub(sub, css)


def poe_fonte(f):
    """Muda o tamanho do texto da interface toda (todos os provedores do tema)."""
    global _fonte
    f = float(f)
    if f == _fonte:
        return
    _fonte = f
    for p, css in _provs:
        p.load_from_data(remapeia(css).encode())
_ouvintes = []
_conf = dict(_PADRAO)
_fundo = None
_noturno_agora = None
_tela = (720, 1280)


def _le():
    global _conf
    try:
        c = json.load(open(CONF))
        _conf = {**_PADRAO, **{k: c[k] for k in _PADRAO if k in c}}
    except (OSError, ValueError):
        _conf = dict(_PADRAO)


def _grava():
    try:
        os.makedirs(os.path.dirname(CONF), exist_ok=True)
        with open(CONF + ".tmp", "w") as f:
            json.dump(_conf, f)
        os.replace(CONF + ".tmp", CONF)
    except OSError as e:
        print("tema:", e, flush=True)


def conf():
    return dict(_conf)


# ------------------------------------------------------------------ papeis
def papeis():
    """[(id, nome, caminho)] - azul primeiro, depois os do sistema, depois os do usuario (mais novo antes)."""
    out = [("azul", "Azul (padrão)", None)]
    for nome, _h in SISTEMA:
        p = os.path.join(PAPEIS, nome + ".jpg")
        if os.path.exists(p):
            out.append((nome, nome, p))
    meus = sorted(glob.glob(os.path.join(MEUS, "*")), key=os.path.getmtime, reverse=True)
    for i, p in enumerate(meus):
        out.append(("meu:" + os.path.basename(p), "Sua foto" if i == 0 else f"Sua foto {i + 1}", p))
    return out


def caminho(pid):
    for i, _n, p in papeis():
        if i == pid:
            return p
    return None


def nome_papel(pid=None):
    pid = pid or _conf["papel"]
    for i, n, _p in papeis():
        if i == pid:
            return n
    return "Azul (padrão)"


def _cache_nome(pid, w, h):
    base = pid.replace("meu:", "meu-").replace("/", "_")
    return os.path.join(CACHE, f"{base}-{w}x{h}.jpg")


def corte(pid, w, h):
    """Arquivo do papel recortado para w x h (como background-size: cover), feito uma vez e guardado."""
    src = caminho(pid)
    if not src:
        return None
    dst = _cache_nome(pid, w, h)
    try:
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
            return dst
        os.makedirs(CACHE, exist_ok=True)
        pb = GdkPixbuf.Pixbuf.new_from_file(src)
        pb = pb.apply_embedded_orientation() or pb
        iw, ih = pb.get_width(), pb.get_height()
        f = max(w / iw, h / ih)
        sw, sh = max(w, round(iw * f)), max(h, round(ih * f))
        esc = pb.scale_simple(sw, sh, GdkPixbuf.InterpType.BILINEAR)
        sub = esc.new_subpixbuf((sw - w) // 2, (sh - h) // 2, w, h)
        sub.savev(dst + ".tmp", "jpeg", ["quality"], ["90"])
        os.replace(dst + ".tmp", dst)
        return dst
    except Exception as e:
        print("tema: corte", pid, e, flush=True)
        return None


def miniatura(pid, w=320, h=230):
    return corte(pid, w, h)


def matiz_imagem(path):
    """Matiz dominante da imagem: media circular dos pixels mais vivos (saturacao x brilho)."""
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 64, 64, False)
    except Exception:
        return BASE_H
    n, rs, px = pb.get_n_channels(), pb.get_rowstride(), pb.get_pixels()
    sx = sy = 0.0
    for y in range(pb.get_height()):
        for x in range(pb.get_width()):
            i = y * rs + x * n
            r, g, b = px[i] / 255, px[i + 1] / 255, px[i + 2] / 255
            hh, s, v = colorsys.rgb_to_hsv(r, g, b)
            p = (s * v) ** 2
            sx += math.cos(hh * 2 * math.pi) * p
            sy += math.sin(hh * 2 * math.pi) * p
    if abs(sx) + abs(sy) < 1e-6:
        return BASE_H
    return round(math.degrees(math.atan2(sy, sx)) % 360)


def matiz_papel(pid=None):
    pid = pid or _conf["papel"]
    if pid == "azul":
        return BASE_H
    for nome, h in SISTEMA:
        if nome == pid:
            return h
    p = caminho(pid)
    if not p:
        return BASE_H
    try:
        c = json.load(open(os.path.join(CACHE, "matizes.json")))
    except (OSError, ValueError):
        c = {}
    chave = f"{os.path.basename(p)}:{int(os.path.getmtime(p))}"
    if chave not in c:
        c[chave] = matiz_imagem(p)
        try:
            os.makedirs(CACHE, exist_ok=True)
            json.dump(c, open(os.path.join(CACHE, "matizes.json"), "w"))
        except OSError:
            pass
    return c[chave]


# ------------------------------------------------------------------ cores
def no_horario_noturno():
    """Dentro do horario definido para o modo noturno (Auto), esteja o modo noturno ligado ou nao."""
    h = time.localtime().tm_hour
    ini, fim = int(_conf.get("noite_ini", 18)) % 24, int(_conf.get("noite_fim", 6)) % 24
    if ini == fim:
        return False
    return (h >= ini or h < fim) if ini > fim else (ini <= h < fim)


def noturno():
    m = _conf["modo"]
    if m == "auto":
        h = time.localtime().tm_hour
        ini, fim = int(_conf.get("noite_ini", 18)) % 24, int(_conf.get("noite_fim", 6)) % 24
        if ini == fim:
            return False
        return (h >= ini or h < fim) if ini > fim else (ini <= h < fim)
    return m == "noturno"


def matiz():
    """Matiz do tema agora: None = cinza."""
    if _conf["auto"] or _conf["matiz"] is None:
        return matiz_papel()
    return None if _conf["matiz"] == "cinza" else int(_conf["matiz"])


def identidade():
    return not noturno() and matiz() == BASE_H and _conf["papel"] == "azul"


def _troca(rgb):
    """Uma cor do CSS -> a cor no tema atual (so a familia dos azuis muda)."""
    r, g, b = rgb
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    hd = h * 360
    if not (188 <= hd <= 256 and s > 0.25):
        return rgb
    H = matiz()
    if noturno():
        nh = ((hd + (H if H is not None else BASE_H) - BASE_H) % 360) / 360
        if l < 0.36:  # fundos: cinza escuro (um tiquinho mais claro que o azul-marinho)
            return colorsys.hls_to_rgb(nh, min(0.30, l * 0.9 + 0.07), 0.04)
        return colorsys.hls_to_rgb(nh, max(l, 0.62), min(s, 0.24 if H is not None else 0.0))
    if H is None:  # cinza
        return colorsys.hls_to_rgb(h, l * 0.95 + 0.02, 0.05 if l < 0.36 else 0.10)
    nh = ((hd + H - BASE_H) % 360) / 360
    if l < 0.36:
        s = s * 0.62
    return colorsys.hls_to_rgb(nh, l, min(s, 0.88))


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(c * 255))) for c in rgb)


_lum_cache = {}
_claro_agora = False


def brilho_imagem(path):
    """Luminancia media (0..1) da imagem, olhando mais o meio/baixo da tela (onde ficam os botoes)."""
    if path in _lum_cache:
        return _lum_cache[path]
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 32, 56, False)
    except Exception:
        return 0.3
    n, rs, px = pb.get_n_channels(), pb.get_rowstride(), pb.get_pixels()
    tot = 0.0
    cont = 0
    for y in range(pb.get_height()):
        for x in range(pb.get_width()):
            i = y * rs + x * n
            tot += (0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]) / 255
            cont += 1
    _lum_cache[path] = tot / max(cont, 1)
    return _lum_cache[path]


def claro():
    """Papel de parede claro: os botoes translucidos brancos somem nele, entao viram escuros."""
    if noturno() or _conf.get("papel", "azul") == "azul" or not _conf.get("fonte_auto", True):
        return False
    try:
        arq = corte(_conf["papel"], *_tela)
    except Exception:
        return False
    return bool(arq) and brilho_imagem(arq) > 0.42


def remapeia(css):
    css = _fontes(css)
    if identidade():
        return css

    def sub(m):
        t = m.group(1)
        if len(t) == 3:
            t = "".join(c * 2 for c in t)
        rgb = tuple(int(t[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return _hex(_troca(rgb))
    return _HEX.sub(sub, css)


def cor(hex_azul):
    """Uma cor 'azul' usada no codigo (desenho com cairo etc.) -> (r, g, b) 0..1 no tema atual."""
    t = hex_azul.lstrip("#")
    rgb = tuple(int(t[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return rgb if identidade() else _troca(rgb)


def cor_hex(hex_azul):
    return _hex(cor(hex_azul))


def acento():
    return cor_hex("#6CCBFF")


# ------------------------------------------------------------------ providers
def provedor(css, prioridade=Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION):
    """CssProvider da tela toda que acompanha o tema."""
    p = Gtk.CssProvider()
    p.load_from_data(remapeia(css).encode())
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p, prioridade)
    _provs.append((p, css))
    return p


def recarrega(p, css):
    """Troca o CSS de um provedor criado por provedor()."""
    for i, (q, _c) in enumerate(_provs):
        if q is p:
            _provs[i] = (p, css)
    p.load_from_data(remapeia(css).encode())


def _css_fundo():
    w, h = _tela
    if noturno():
        return ("window.principal { background-image: linear-gradient(170deg, #26282c 0%, #1d1e21 55%, #18191b 100%);"
                " color: #ececee; }")
    if _conf["papel"] == "azul":
        return ""
    arq = corte(_conf["papel"], w, h)
    if not arq:
        return ""
    H = matiz() if matiz() is not None else 0
    s = 0.45 if matiz() is not None else 0.0
    v1 = _hex(colorsys.hls_to_rgb(H / 360, 0.10, s))
    v2 = _hex(colorsys.hls_to_rgb(H / 360, 0.08, s))
    a = (0.30, 0.16, 0.40)
    return ("window.principal { background-image: "
            f"linear-gradient(180deg, alpha({v1}, {a[0]}) 0%, alpha({v1}, {a[1]}) 40%, alpha({v2}, {a[2]}) 100%), "
            f"url('file://{arq}'); background-size: cover, cover; background-position: center, center; }}")


def desfocado(raio=22):
    """O papel atual (recortado para a tela) desfocado - fundo de vidro das paginas e do modo descanso. None sem
    papel (azul) ou no noturno."""
    if noturno() or _conf["papel"] == "azul":
        return None
    arq = corte(_conf["papel"], *_tela)
    if not arq:
        return None
    dst = arq[:-4] + f"-blur{raio}.jpg"
    try:
        if not (os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(arq)):
            from PIL import Image, ImageFilter
            Image.open(arq).convert("RGB").filter(ImageFilter.GaussianBlur(raio)).save(dst + ".tmp", "JPEG",
                                                                                         quality=88)
            os.replace(dst + ".tmp", dst)
        return dst
    except Exception as e:
        print("tema: desfocado", e, flush=True)
        return None


def _css_vidro():
    """.pagina-vidro: a cor do tema (a mesma das Cameras) a 80% por cima do papel desfocado, como um vidro."""
    c = cor_hex("#121a33")
    # cor solida do tema (sem o papel desfocado por tras)
    return f".pagina-vidro {{ background-color: {c}; background-image: none; }}"
    arq = desfocado()
    if not arq:
        return f".pagina-vidro {{ background-color: alpha({c}, 0.80); background-image: none; }}"
    return (f".pagina-vidro {{ background-image: linear-gradient(alpha({c}, 0.80), alpha({c}, 0.80)), "
            f"url('file://{arq}'); background-size: cover, cover; background-position: center, center; }}")


# ------------------------------------------------------------------ fonte escura em papel claro
ESCURO = "#1c1b1f"
# superficies escuras de dentro da central (cartoes, player, linhas...): o texto nelas continua branco
_CONTEINER = re.compile(r"cartao|card|player|linha|guest|aovivo|previa|toast|dlg|dialogo|popup|flutuante|painel|"
                        r"lista|caixa|busca|selo|fundo|tag|pagina")
_REGRA = re.compile(r"([^{}]+)\{([^{}]*)\}")
_COR = re.compile(r"(?<![-\w])color:\s*([^;]+);?")
_BG = re.compile(r"background(?:-color)?:\s*(alpha\(\s*(#[0-9a-fA-F]{6}|black|white)\s*,\s*([\d.]+)\)|#[0-9a-fA-F]{6}|"
                 r"white|black)")


def _branco(v):
    """'white' -> 1.0, 'alpha(white, .7)' -> 0.7, outra cor -> None"""
    v = v.strip()
    if v in ("white", "#fff", "#ffffff", "#FFFFFF"):
        return 1.0
    m = re.fullmatch(r"alpha\(\s*white\s*,\s*([\d.]+)\s*\)", v)
    return float(m.group(1)) if m else None


def _fundo_escuro(dec):
    m = _BG.search(dec)
    if not m:
        return False
    cor, a = (m.group(2), float(m.group(3))) if m.group(2) else (m.group(1), 1.0)
    if cor == "black":
        lum = 0.0
    elif cor == "white":
        return False
    else:
        lum = sum(k * int(cor[1 + 2 * i:3 + 2 * i], 16) / 255 for i, k in enumerate((0.2126, 0.7152, 0.0722)))
    return a >= 0.3 and lum < 0.5


def _css_claro():
    """Papel claro: o texto que fica direto em cima do papel (inicio, paginas dos apps) vira escuro; o que esta dentro
    de cartoes / botoes escuros continua branco. Gera uma camada so de 'color' com as mesmas regras de todos os
    provedores, prefixadas por window.principal (as janelas flutuantes nao sao afetadas)."""
    if not _claro_agora:
        return ""
    brancas, outras, superf, conteiner = [], [], [], []
    for _p, css in _provs:
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        for m in _REGRA.finditer(css):
            sels = [x.strip() for x in m.group(1).split(",") if x.strip()]
            sels = [x for x in sels if not x.startswith(("window", "popover", "@", "body", "<")) and "popover" not in x]
            if not sels:
                continue
            dec = m.group(2)
            c = _COR.search(dec)
            escuro = _fundo_escuro(dec)
            for sel in sels:
                cont = bool(_CONTEINER.search(sel))
                if escuro:
                    superf.append(sel)
                    if cont:
                        conteiner.append(sel)
                if c:
                    v = c.group(1).strip()
                    if _branco(v) is not None and not escuro and not cont:
                        brancas.append((sel, v))
                    else:
                        outras.append((sel, v))
    out = [f"window.principal {{ color: {ESCURO}; }}"]
    for sel, v in brancas:
        out.append(f"window.principal {sel} {{ color: alpha({ESCURO}, {min(1.0, _branco(v) + 0.12):.2f}); }}")
    for sel, v in outras:  # as outras cores entram na mesma camada (senao a camada passava por cima delas)
        out.append(f"window.principal {sel} {{ color: {v}; }}")
    for sel in superf:
        out.append(f"window.principal {sel} {{ color: white; }}")
    for cont in conteiner:
        for sel, v in brancas:
            out.append(f"window.principal {cont} {sel} {{ color: {v}; }}")
        for sel, v in outras:
            if sel not in superf:
                out.append(f"window.principal {cont} {sel} {{ color: {v}; }}")
    return remapeia(chr(10).join(out))


_claro_prov = None


def aplica():
    """Recalcula tudo e redesenha a central com o tema atual."""
    global _fundo, _noturno_agora, _claro_agora
    _noturno_agora = noturno()
    _claro_agora = claro()
    for p, css in _provs:
        p.load_from_data(remapeia(css).encode())
    if _fundo is None:
        _fundo = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), _fundo,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 6)
    _fundo.load_from_data((_css_fundo() + " " + _css_vidro()).encode())
    global _claro_prov
    if _claro_prov is None:
        _claro_prov = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), _claro_prov,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 5)
    t0 = time.time()
    try:
        css = _css_claro()
        _claro_prov.load_from_data(css.encode())
        if css:
            print(f"tema: papel claro, fonte escura ({css.count(chr(10)) + 1} regras, {time.time() - t0:.2f}s)",
                  flush=True)
    except Exception as e:
        print("tema: fonte escura", e, flush=True)
        _claro_prov.load_from_data(b"")
    _sway_fundo()
    for f in list(_ouvintes):
        try:
            f()
        except Exception as e:
            print("tema: ouvinte", e, flush=True)


def _sway_fundo():
    """O fundo do proprio sway (aparece por um instante quando os apps mudam de tamanho) segue o tema."""
    import subprocess
    if noturno():
        arg = ["#1e1f22", "solid_color"]
    elif _conf["papel"] == "azul":
        arg = ["#0a2a6b", "solid_color"]
    else:
        arq = corte(_conf["papel"], *_tela)
        arg = [arq, "fill"] if arq else ["#0a2a6b", "solid_color"]
    try:
        subprocess.Popen(["swaymsg", "output", "*", "bg", *arg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def ouvir(f):
    _ouvintes.append(f)


def muda(**k):
    """muda(papel=..., auto=..., matiz=..., modo=...) e aplica."""
    _conf.update({a: v for a, v in k.items() if a in _PADRAO})
    _grava()
    aplica()


def inicia(tela=(720, 1280)):
    global _tela
    _tela = tela
    _le()
    try:
        os.makedirs(CACHE, exist_ok=True)
    except OSError:
        pass

    def vigia():  # modo Auto: noturno no horario escolhido (padrao 18h as 6h)
        if _conf["modo"] == "auto" and noturno() != _noturno_agora:
            aplica()
        return True
    GLib.timeout_add_seconds(60, vigia)

    def prepara():  # cortes e miniaturas prontos antes de abrir o seletor
        for pid, _n, _p in papeis()[1:]:
            corte(pid, *_tela)
            miniatura(pid)
    threading.Thread(target=prepara, daemon=True).start()


def novo_papel(dados, ext="jpg"):
    """Guarda uma foto enviada (bytes) e devolve o id dela."""
    os.makedirs(MEUS, exist_ok=True)
    nome = time.strftime("foto-%Y%m%d-%H%M%S.") + ext
    p = os.path.join(MEUS, nome)
    with open(p, "wb") as f:
        f.write(dados)
    try:  # confere se e mesmo uma imagem
        GdkPixbuf.Pixbuf.new_from_file_at_scale(p, 32, 32, True)
    except Exception:
        os.remove(p)
        raise ValueError("não é uma imagem")
    return "meu:" + nome


def apaga_papel(pid):
    if not pid.startswith("meu:"):
        return
    p = caminho(pid)
    if p and os.path.exists(p):
        os.remove(p)
    for c in glob.glob(os.path.join(CACHE, pid.replace("meu:", "meu-") + "-*")):
        os.remove(c)
    if _conf["papel"] == pid:
        muda(papel="azul")


_pb_fundo = {"arq": None, "pb": None}


def pinta_fundo(cr, w=None, h=None):
    """Pinta (cairo, em coordenadas da tela) o mesmo fundo da central: papel de parede + veu, cinza no noturno ou o
    azul de sempre. Usado nas transicoes (antes elas pintavam sempre azul)."""
    w, h = w or _tela[0], h or _tela[1]
    if noturno():
        cr.set_source_rgb(0.12, 0.125, 0.135)
        cr.paint()
        return
    arq = corte(_conf["papel"], *_tela) if _conf["papel"] != "azul" else None
    if not arq:
        cr.set_source_rgb(0.06, 0.21, 0.59)
        cr.paint()
        return
    if _pb_fundo["arq"] != arq:
        _pb_fundo["arq"], _pb_fundo["pb"] = arq, GdkPixbuf.Pixbuf.new_from_file(arq)
    Gdk.cairo_set_source_pixbuf(cr, _pb_fundo["pb"], 0, 0)
    cr.paint()
    H = matiz() if matiz() is not None else 0
    r, g, b = colorsys.hls_to_rgb(H / 360, 0.10, 0.45 if matiz() is not None else 0)
    cr.set_source_rgba(r, g, b, 0.28)
    cr.paint()
