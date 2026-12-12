"""
Tela de verdade (HDMI): resolucao, frequencia e calibracao do toque.

 - Resolucao / Hz: gravados em /var/lib/multimidia/tela-resolucao (WxH@Hz) ou tela-hz, aplicados pelo
   /usr/local/bin/multimidia-orientacao (que tambem acerta giro e escala: a interface continua em 720x1280).
 - Calibracao: matriz do libinput (calibration_matrix do sway) por aparelho de toque, guardada em
   /var/lib/multimidia/toque.conf (incluido pelo sway.conf). A matriz fica no espaco do PAINEL (antes do giro
   da saida), entao continua certa em retrato e em paisagem: o sway gira o toque junto com a tela.
"""
import json
import os
import subprocess

VAR = "/var/lib/multimidia"
RES = f"{VAR}/tela-resolucao"
HZ = f"{VAR}/tela-hz"
TOQUE = f"{VAR}/toque.conf"
IDENT = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0]


def _sway(*args):
    try:
        return subprocess.run(["swaymsg", *args], capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return ""


def _le(caminho):
    try:
        with open(caminho) as f:
            return f.read().strip()
    except OSError:
        return ""


def _grava(caminho, txt):
    if txt is None:
        try:
            os.remove(caminho)
        except FileNotFoundError:
            pass
        return
    tmp = caminho + ".tmp"
    with open(tmp, "w") as f:
        f.write(txt + "\n")
    os.replace(tmp, caminho)


# ---------------------------------------------------------------- saida
def modo():
    """("hdmi"|"virtual", saida, cardN) do multimidia-tela."""
    p = (_le(f"{os.environ.get('XDG_RUNTIME_DIR', '/run/som')}/tela-modo").split() + ["", "", ""])[:3]
    return p[0] or "virtual", p[1], p[2]


def hdmi():
    return modo()[0] == "hdmi"


def _saida_json():
    _m, saida, _c = modo()
    try:
        for o in json.loads(_sway("-t", "get_outputs") or "[]"):
            if o.get("name") == saida or (not saida and o.get("active")):
                return o
    except ValueError:
        pass
    return {}


def nativa():
    """WxH que o monitor prefere (1a linha dos modos do DRM)."""
    _m, saida, card = modo()
    linhas = _le(f"/sys/class/drm/{card}-{saida}/modes").splitlines()
    return linhas[0] if linhas else ""


def _hz(mhz):
    return round(mhz / 1000, 3)


def modos():
    """{(w, h): [hz, ...]} so 16:9 (a interface e montada para 720x1280; outra proporcao cortaria)."""
    out = {}
    for m in _saida_json().get("modes", []):
        w, h = m["width"], m["height"]
        if abs(max(w, h) * 9 - min(w, h) * 16) > max(w, h) * 0.02:
            continue
        hz = _hz(m["refresh"])
        lst = out.setdefault((w, h), [])
        if all(abs(hz - x) > 0.05 for x in lst):
            lst.append(hz)
    for lst in out.values():
        lst.sort(reverse=True)
    return dict(sorted(out.items(), key=lambda kv: -kv[0][0]))


def hz_padrao(res):
    """A taxa mais perto de 60 que a resolucao "WxH" aceita (60 nem sempre existe: 59.94, 59.943...)."""
    try:
        w, h = (int(x) for x in res.split("x"))
    except ValueError:
        return ""
    taxas = modos().get((w, h)) or []
    return f"{min(taxas, key=lambda x: abs(x - 60)):g}" if taxas else ""


def atual():
    """(w, h, hz) em uso agora."""
    m = _saida_json().get("current_mode") or {}
    return m.get("width", 0), m.get("height", 0), _hz(m.get("refresh", 0))


def escolha():
    """(WxH ou "", hz ou "") gravados."""
    r = _le(RES)
    if "@" in r:
        return r.split("@", 1)
    return r, _le(HZ)


def estado_arquivos():
    return _le(RES) or None, _le(HZ) or None


def grava_escolha(res, hz):
    """res "WxH" ou "" (nativa); hz "60" ou "" (60 padrao)."""
    if res:
        _grava(RES, f"{res}@{hz}" if hz else res)
        _grava(HZ, None)
    else:
        _grava(RES, None)
        _grava(HZ, hz or None)


def restaura_arquivos(antes):
    _grava(RES, antes[0])
    _grava(HZ, antes[1])


def aplica():
    try:
        subprocess.run(["/usr/local/bin/multimidia-orientacao", "aplicar"], timeout=8)
    except Exception as e:
        print("tela:", e, flush=True)
    # o Sunshine captura no tamanho antigo: reinicia (o Moonlight reconecta)
    subprocess.Popen(["/usr/local/bin/multimidia-sunshine"], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------- toque
def toques():
    """[(identificador, nome, matriz)] dos aparelhos de toque."""
    out, vistos = [], set()
    try:
        for i in json.loads(_sway("-t", "get_inputs") or "[]"):
            if i.get("type") != "touch" or i["identifier"] in vistos:
                continue
            vistos.add(i["identifier"])
            m = (i.get("libinput") or {}).get("calibration_matrix") or IDENT
            out.append((i["identifier"], i.get("name", i["identifier"]).replace("_", " "), list(m)))
    except ValueError:
        pass
    return out


def giro():
    """Giro da saida como o sway mostra (normal, 90, 180, 270)."""
    return _saida_json().get("transform") or "normal"


def para_painel(lx, ly, t):
    """Ponto da tela (0..1, ja girado) -> espaco do painel de toque (0..1), desfazendo o giro da saida.
    (o sway chama de "90" o que o wlroots chama de 270 e vice-versa; ver wlr_cursor.c apply_output_transform)"""
    if t == "90":
        return 1 - ly, lx
    if t == "270":
        return ly, 1 - lx
    if t == "180":
        return 1 - lx, 1 - ly
    return lx, ly


def _resolve3(a, b):
    """a (3x3) . x = b"""
    m = [list(a[i]) + [b[i]] for i in range(3)]
    for c in range(3):
        p = max(range(c, 3), key=lambda r: abs(m[r][c]))
        if abs(m[p][c]) < 1e-12:
            raise ValueError("pontos alinhados")
        m[c], m[p] = m[p], m[c]
        for r in range(3):
            if r != c:
                f = m[r][c] / m[c][c]
                m[r] = [m[r][k] - f * m[c][k] for k in range(4)]
    return [m[i][3] / m[i][i] for i in range(3)]


def ajuste(medidos, alvos):
    """Afim (2x3) que leva os pontos medidos aos alvos (minimos quadrados)."""
    ata = [[0.0] * 3 for _ in range(3)]
    atx, aty = [0.0] * 3, [0.0] * 3
    for (mx, my), (tx, ty) in zip(medidos, alvos):
        v = (mx, my, 1.0)
        for i in range(3):
            for j in range(3):
                ata[i][j] += v[i] * v[j]
            atx[i] += v[i] * tx
            aty[i] += v[i] * ty
    return _resolve3(ata, atx) + _resolve3(ata, aty)


def compoe(a, m):
    """a . m (matrizes 2x3 como afins 3x3)."""
    return [a[0] * m[0] + a[1] * m[3], a[0] * m[1] + a[1] * m[4], a[0] * m[2] + a[1] * m[5] + a[2],
            a[3] * m[0] + a[4] * m[3], a[3] * m[1] + a[4] * m[4], a[3] * m[2] + a[4] * m[5] + a[5]]


def calcula(ident, matriz, toques_tela, alvos_tela, giro_atual):
    """toques/alvos em fracao da tela (0..1). -> (matriz nova, erro medio em fracao da tela) ou ValueError."""
    med = [para_painel(x, y, giro_atual) for x, y in toques_tela]
    alv = [para_painel(x, y, giro_atual) for x, y in alvos_tela]
    a = ajuste(med, alv)
    det = a[0] * a[4] - a[1] * a[3]
    if not 0.4 < abs(det) < 2.5:
        raise ValueError("toques muito diferentes dos alvos")
    erro = 0.0
    for (mx, my), (tx, ty) in zip(med, alv):
        erro += ((a[0] * mx + a[1] * my + a[2] - tx) ** 2 + (a[3] * mx + a[4] * my + a[5] - ty) ** 2) ** 0.5
    return compoe(a, matriz), erro / len(med)


def _fmt(m):
    return [f"{v:.6f}" for v in m]


def aplica_matriz(ident, m):
    # "--": sem ele o swaymsg le os numeros negativos (-0.005...) como opcoes e nao aplica nada
    r = _sway("--", "input", ident, "calibration_matrix", *_fmt(m))
    print("calibra: sway ->", "".join(r.split())[:120], flush=True)


def salva_matrizes():
    """Grava a matriz de todos os aparelhos de toque (as que nao sao a identidade) para o proximo boot."""
    linhas = ["# calibracao do toque (Ajustes > Tela > Calibrar toque); incluido pelo sway.conf"]
    for ident, _n, m in toques():
        if any(abs(a - b) > 1e-6 for a, b in zip(m, IDENT)):
            linhas.append(f"input {ident} calibration_matrix {' '.join(_fmt(m))}")
    _grava(TOQUE, "\n".join(linhas))


def calibrado(ident):
    return f"input {ident} " in _le(TOQUE)
