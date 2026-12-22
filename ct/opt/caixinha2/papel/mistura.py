"""As combinacoes de cores de um papel de parede. Todas saem da propria imagem: as cores que mais aparecem, misturadas entre si.
b, bs = matiz e forca do fundo; a, as, al = matiz, forca e luz do destaque; n = nome."""
import colorsys
import math

NOMES = ("vermelho", "laranja", "amarelo", "verde-limão", "verde", "verde-água", "ciano", "azul", "azul-escuro", "roxo", "magenta", "rosa")


def nome(h):
    return NOMES[round(h / 30) % 12]


def _cores(arq):
    """[matizes, do que mais aparece para o que menos aparece] (ate 4)."""
    from PIL import Image, ImageOps
    im = ImageOps.fit(Image.open(arq).convert("RGB"), (54, 96))
    h = [[0.0, 0.0, 0.0] for _ in range(36)]
    for r, g, b in im.getdata():
        m, d = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)[0] * 360, (max(r, g, b) - min(r, g, b)) / 255
        if d >= .06:
            q = h[int(m / 10) % 36]
            q[0] += d; q[1] += d * math.sin(math.radians(m)); q[2] += d * math.cos(math.radians(m))
    viz = lambda i, j: h[(i + 35) % 36][j] + h[i][j] + h[(i + 1) % 36][j]  # noqa: E731
    peso = [viz(i, 0) for i in range(36)]
    topo = []
    for i in sorted(range(36), key=lambda i: -peso[i]):
        if peso[i] <= 0 or peso[i] < max(peso) * .05 or len(topo) > 3:
            break
        m = math.degrees(math.atan2(viz(i, 1), viz(i, 2))) % 360
        if all(min(abs(t - m), 360 - abs(t - m)) > 18 for t in topo):
            topo.append(m)
    return topo


def misturas(arq, primeiro=None):
    """Ate 12 combinacoes. primeiro: a de sempre daquele papel (vem na frente)."""
    topo, out = _cores(arq), [primeiro] if primeiro else []

    def poe(b, a, bs, as_, al, n):
        n = n[0].upper() + n[1:]
        if len(out) < 12 and not any(q["n"] == n for q in out):
            out.append({"b": round(b), "a": round(a), "bs": bs, "as": as_, "al": al, "n": n})
    if not topo:
        for luz, n in ((82, "cinza claro"), (68, "cinza"), (92, "quase branco")):
            poe(0, 0, 0, 0, luz, n)
        return out
    poe(topo[0], topo[0], 42, 90, 79, nome(topo[0]))
    for s in range(1, len(topo) * 2 - 1):
        for i in range(s + 1):
            j = s - i
            if i != j and i < len(topo) and j < len(topo):
                poe(topo[i], topo[j], 40, 88, 77, f"{nome(topo[i])} com {nome(topo[j])}")
    for t in topo[1:]:
        poe(t, t, 42, 90, 78, nome(t))
    for bs, as_, al, fim in ((14, 42, 82, " suave"), (60, 96, 70, " forte"), (7, 88, 78, " em fundo neutro"), (48, 55, 90, " bem claro"), (30, 68, 66, " fechado")):
        for t in topo:
            poe(t, t, bs, as_, al, nome(t) + fim)
    return out


def hexa(h, s, l):
    return "#%02x%02x%02x" % tuple(round(x * 255) for x in colorsys.hls_to_rgb((h % 360) / 360, l / 100, min(100, s) / 100))


def tons(m):
    """Uma combinacao -> as cores que a tela usa."""
    b, a, bs, as_, al = m["b"], m["a"], m["bs"], m["as"], m["al"]
    return {"realce": hexa(a, as_, al), "sobreRealce": hexa(a, min(as_, 60), 13), "painel": hexa(b, bs, 14.5), "barra": hexa(b, bs + 5, 11),
            "cartao": hexa(b, bs, 18), "kFundo": hexa(b, bs + 4, 17), "kFaixa": hexa(a, min(as_, 62), 50), "kLuz": hexa(a, as_, 94),
            "kRotulo": hexa(a, min(as_, 62), 76), "kDita": hexa(a, min(as_, 70), 86), "veu1": hexa(b, min(45, bs + 5), 10), "veu2": hexa(b, min(45, bs + 5), 8)}
