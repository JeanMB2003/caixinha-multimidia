"""O tema que vale agora na caixinha: papel de parede, cores e onde o papel e claro ou escuro. So le os arquivos dela.
As contas sao as da caixinha: combinacoes em caixinha2/papel/mistura.py, luz do papel em papel/luz.py e a troca do azul em
multimidia/tema.py (que carrega o GTK; por isso a conta dela esta repetida aqui)."""
import colorsys
import importlib.util
import json
import os
import re
import time

VAR, CX2 = os.environ.get("CXWEB_VAR", "/var/lib/multimidia"), os.environ.get("CXWEB_CX2", "/opt/caixinha2")
PAPEIS = os.environ.get("CXWEB_PAPEIS", "/opt/multimidia/papeis")
AZUL = 222
MATIZ = {"azul": AZUL, "Berry": 344, "Bubbly": 21, "Dreamy": 175, "Fizzy": 210, "Hazy": 229, "Misty": 196, "Mystery": 261, "Peachy": 18,
         "Shimmery": 162, "Spacey": 217, "Stormy": 227, "Swirly": 356}
_guardado = {"marca": None, "tema": None}


def json_de(nome, vazio):
    try:
        with open(f"{VAR}/{nome}", encoding="utf8") as f:
            v = json.load(f)
        return v if type(v) is type(vazio) else vazio
    except (OSError, ValueError):
        return vazio


def _modulo(nome):
    s = importlib.util.spec_from_file_location("cx2_" + nome, f"{CX2}/papel/{nome}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def arquivo(pid):
    """O arquivo da imagem; o nome vem do tema.json, nunca do navegador."""
    if pid.startswith("meu:"):
        n = pid[4:]
        p = f"{VAR}/papeis/{n}" if re.fullmatch(r"[\w][\w.-]*", n) else ""
    else:
        p = f"{PAPEIS}/{pid}.jpg" if pid in MATIZ and pid != "azul" else f"{CX2}/papel/azul.jpg"
    return p if p and os.path.isfile(p) else ""


def _matiz_da_foto(p):
    return json_de("papeis-cache/matizes.json", {}).get(f"{os.path.basename(p)}:{int(os.path.getmtime(p))}", AZUL) if p else AZUL


def noturno(c):
    if c["modo"] != "auto":
        return c["modo"] == "noturno"
    h, i, f = time.localtime().tm_hour, int(c["noite_ini"]) % 24, int(c["noite_fim"]) % 24
    return i != f and ((h >= i or h < f) if i > f else i <= h < f)


def troca(azul, H, noite):
    """Uma cor da familia do azul de fabrica no tema de agora (tema.py: _troca)."""
    rgb = [int(azul[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    h, l, s = colorsys.rgb_to_hls(*rgb)
    nh = ((h * 360 + (AZUL if H is None else H) - AZUL) % 360) / 360
    if noite:
        rgb = colorsys.hls_to_rgb(nh, min(.30, l * .9 + .07), .04) if l < .36 else colorsys.hls_to_rgb(nh, max(l, .62), min(s, .0 if H is None else .24))
    elif H is None:
        rgb = colorsys.hls_to_rgb(h, l * .95 + .02, .05 if l < .36 else .10)
    elif H != AZUL:
        rgb = colorsys.hls_to_rgb(nh, l, min(s * .62 if l < .36 else s, .88))
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(x * 255))) for x in rgb)


def tema():
    c = {"papel": "azul", "auto": True, "matiz": None, "modo": "colorido", "fonte_auto": True, "fonte_cor": "branca", "vivo": True, "vivo_vel": 1,
         "noite_ini": 18, "noite_fim": 6, **json_de("tema.json", {})}
    p, noite = arquivo(str(c["papel"])), noturno(c)
    marca = (json.dumps(c, sort_keys=True), noite, p and os.path.getmtime(p))
    if marca == _guardado["marca"]:
        return _guardado["tema"]
    h = c["matiz"] if not c["auto"] and c["matiz"] is not None else MATIZ.get(c["papel"]) or _matiz_da_foto(p)
    H = None if h == "cinza" else int(h)
    t = {k: troca(v, H, noite) for k, v in (("realce", "#6CCBFF"), ("sobreRealce", "#0A2A4D"), ("painel", "#0a1d58"), ("barra", "#040d2b"), ("cartao", "#0c2050"))}
    if c.get("mix") and not noite and not c["auto"]:
        try:
            t.update({k: v for k, v in _modulo("mistura").tons(c["mix"]).items() if k in t})
        except Exception as e:
            print("[cores] combinacao:", type(e).__name__, flush=True)
    luzes = []
    if p and not noite:
        try:
            luzes = _modulo("luz").grade(p)
        except Exception as e:
            print("[cores] luz do papel:", type(e).__name__, flush=True)
    t.update(papel=str(c["papel"]), foto=f"{int(os.path.getmtime(p))}" if p and not noite else "", vivo=bool(c["vivo"]), vel=c["vivo_vel"], luzes=luzes,
             letra="auto" if c["fonte_auto"] else c["fonte_cor"])
    _guardado.update(marca=marca, tema=t)
    return t
