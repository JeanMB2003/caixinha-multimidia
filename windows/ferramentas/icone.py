"""Desenha o simbolo da caixinha com as cores das barras da abertura. Uso: python icone.py <app/ui> <extensao>"""
import sys
from PIL import Image, ImageDraw, ImageFilter
CORES = [(255, 143, 112), (255, 94, 168), (166, 107, 255), (94, 140, 255), (84, 214, 232)]
ESCURO = (20, 14, 38, 255)
def cor(u):
    u = max(0, min(.9999, u)) * 4; i = int(u); f = u - i; return tuple(round(a + (b - a) * f) for a, b in zip(CORES[i], CORES[i + 1]))
def faz(t):
    s = 1024; g = Image.new("RGBA", (s, s)); p = g.load()
    peq = Image.new("RGB", (64, 64)); q = peq.load()
    for y in range(64):
        for x in range(64): q[x, y] = cor((x * .55 + y) / (63 * 1.55))
    fundo = peq.resize((s, s), Image.BICUBIC).convert("RGBA")
    m = Image.new("L", (s, s)); d = ImageDraw.Draw(m); fino = t <= 32
    l = 150 if fino else 180; d.rounded_rectangle((l, 40, s - l, s - 40), 190, fill=255)
    luz = Image.new("L", (s, s)); ImageDraw.Draw(luz).ellipse((-100, -420, s + 100, 420), fill=46); luz = luz.filter(ImageFilter.GaussianBlur(60))
    fundo = Image.composite(Image.new("RGBA", (s, s), "white"), fundo, luz)
    g.paste(fundo, (0, 0), m); d = ImageDraw.Draw(g); c = s // 2
    r = 82 if fino else 66; d.ellipse((c - r, 262 - r, c + r, 262 + r), fill=ESCURO)
    r = 226 if fino else 212; y = 640; d.ellipse((c - r, y - r, c + r, y + r), fill=ESCURO)
    # no lugar do cone, as barras de musica
    n, larg, passo = (3, 62, 106) if fino else (5, 34, 62); alt = (120, 210, 120) if fino else (84, 158, 226, 158, 84)
    for i in range(n):
        x = c + (i - (n - 1) / 2) * passo; h = alt[i] / 2; b = Image.new("L", (s, s)); ImageDraw.Draw(b).rounded_rectangle((x - larg / 2, y - h, x + larg / 2, y + h), larg / 2, fill=255); g.paste(Image.new("RGBA", (s, s), cor(i / (n - 1)) + (255,)), (0, 0), b)
    return g.resize((t, t), Image.LANCZOS)
ui, ext = sys.argv[1:3]
faz(256).save(ui + "/icone.png"); im = {t: faz(t) for t in (16, 20, 24, 32, 48, 64, 128, 256)}
im[256].save(ui + "/icone.ico", sizes=[(t, t) for t in im], append_images=[im[t] for t in im if t != 256])
im[32].save(ext + "/icone32.png"); im[128].save(ext + "/icone128.png")
v = Image.new("RGBA", (760, 270), (32, 24, 56, 255)); x = 10
for t in (256, 128, 48, 32, 24, 16): v.alpha_composite(im[t], (x, 7)); x += t + 14
w = Image.new("RGBA", (760, 60), (245, 245, 248, 255)); [w.alpha_composite(im[t], (20 + i * 60, 6)) for i, t in enumerate((48, 32, 24, 16))]
o = Image.new("RGBA", (760, 330)); o.paste(v, (0, 0)); o.paste(w, (0, 270)); o.save(sys.argv[3])
