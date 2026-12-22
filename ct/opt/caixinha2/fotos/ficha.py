"""O que uma imagem conta: quando foi tirada, medidas, camera, cor. So le o que existe no arquivo; nada e inventado."""
import os
import time

from arquivos import disco

MES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
_dia = {}      # (caminho, mudou) -> segundos


def _exif(im):
    try:
        e = im.getexif()
        return {**dict(e), **dict(e.get_ifd(0x8769))}
    except Exception:
        return {}


def _hora(e):
    for k in (36867, 36868, 306):
        try:
            return time.mktime(time.strptime(str(e.get(k, "")).strip("\0 ")[:19], "%Y:%m:%d %H:%M:%S"))
        except (ValueError, OverflowError):
            pass
    return None


def tirada(p, m):
    """Quando a foto foi feita; sem isso no arquivo, quando ele mudou."""
    if (p, m) not in _dia:
        h = None
        if p.lower().endswith((".jpg", ".jpeg", ".webp", ".tif", ".tiff")):
            try:
                from PIL import Image
                with Image.open(p) as im:
                    h = _hora(_exif(im))
            except Exception:
                pass
        _dia[p, m] = h if h and 0 < h < time.time() + 86400 else m
    return _dia[p, m]


def dia(t):
    d, h = time.localtime(t), time.localtime()
    if d[:3] == h[:3]:
        return "Hoje"
    if d[:3] == time.localtime(time.time() - 86400)[:3]:
        return "Ontem"
    return f"{d.tm_mday} de {MES[d.tm_mon - 1]}" + ("" if d.tm_year == h.tm_year else f" de {d.tm_year}")


def _num(x, casas=1):
    return f"{float(x):.{casas}f}".rstrip("0").rstrip(".").replace(".", ",")


def _camera(e):
    marca, modelo = (str(e.get(k, "")).strip("\0 ") for k in (271, 272))
    nome = modelo if modelo.lower().startswith(marca.lower().split(" ")[0]) else f"{marca} {modelo}".strip()
    r = []
    try:
        t = float(e.get(33434) or 0)
        if t > 0:
            r.append(f"1/{round(1 / t)} s" if t < .5 else f"{_num(t)} s")
        if e.get(33437):
            r.append("f/" + _num(e[33437]))
        iso = e.get(34855)
        iso = iso[0] if isinstance(iso, (tuple, list)) else iso
        if iso:
            r.append(f"ISO {iso}")
        if e.get(37386):
            r.append(_num(e[37386]) + " mm")
    except (TypeError, ValueError, ZeroDivisionError):
        pass
    return nome or ("Câmera" if r else ""), " · ".join(r)


def cor(im):
    """A cor da foto, escura o bastante para letra branca por cima."""
    import colorsys
    from PIL import Image
    r, g, b = im.convert("RGB").resize((1, 1), Image.BOX).getpixel((0, 0))
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    return "#%02x%02x%02x" % tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, min(.24, max(.10, l * .45)), min(.5, s)))


def conta(p):
    st = os.stat(p)
    f = {"p": p, "nome": os.path.basename(p), "cor": "#15131c", "linhas": []}
    medidas, tipo, e = "", os.path.splitext(p)[1][1:].upper().replace("JPG", "JPEG"), {}
    try:
        from PIL import Image
        with Image.open(p) as im:
            e, (w, h), tipo = _exif(im), im.size, im.format or tipo
            if e.get(274) in (5, 6, 7, 8):
                w, h = h, w
            medidas = f"{w} × {h}"
            im.draft("RGB", (64, 64))
            f["cor"] = cor(im)
    except Exception:
        pass      # formato que o PIL nao abre: fica o que o disco sabe
    h = _hora(e)
    t = time.localtime(h or st.st_mtime)
    f["quando"] = f"{t.tm_mday} de {MES[t.tm_mon - 1]} de {t.tm_year}, {t.tm_hour:02d}:{t.tm_min:02d}"
    f["linhas"].append(["image", "#D4477A", f["nome"], " · ".join(x for x in (disco.bytes_txt(st.st_size), medidas, tipo) if x), "nome"])
    d, raiz = os.path.dirname(p), disco.raiz_de(p) or "/"
    rel = os.path.relpath(d, raiz)
    onde = "Memória da caixinha" if raiz == disco.CASA else "Pendrive"
    f["linhas"].append(["folder", "#C98A12", onde if rel == "." else rel.replace("/", " / "), "" if rel == "." else onde, "pasta"])
    cam, como = _camera(e)
    if cam:
        f["linhas"].append(["photo_camera", "#5A4BC0", cam, como, ""])
    desc = str(e.get(270, "")).strip("\0 ")
    if desc and desc.isprintable():
        f["linhas"].append(["notes", "#0F7F8C", desc[:200], "Descrição", ""])
    m = time.localtime(st.st_mtime)
    if h and abs(h - st.st_mtime) > 120:
        f["linhas"].append(["schedule", "#2F88D8", f"{m.tm_mday}/{m.tm_mon:02d}/{m.tm_year}, {m.tm_hour:02d}:{m.tm_min:02d}", "Última mudança do arquivo", ""])
    return f
