#!/usr/bin/env python3
"""
Gera fontes LVGL 8 (lv_font_fmt_txt, 4 bpp, sem compressao) a partir de um TTF, com acentos do portugues.
As fontes embutidas do LVGL so tem ASCII; os simbolos (LV_SYMBOL_*) continuam vindo delas pelo `fallback`.

Uso:  python gera_fontes.py <pasta com NotoSans-*.ttf e MaterialIcons-Regular.ttf> <pasta de saida> [<pasta com mdi.json + materialdesignicons-webfont.ttf>]
Noto Sans (OFL) e Material Icons (Apache 2.0).  Requer Pillow com FreeType.
"""
import os
import sys

from PIL import ImageFont

LATIN = [(0x20, 0x7E), (0xA0, 0xFF), (0x2013, 0x2014), (0x2018, 0x201D), (0x2022, 0x2022), (0x2026, 0x2026)]
FONTES = [  # Noto Sans: a mesma letra da tela da caixinha
    # nome, arquivo, tamanho, faixas, fallback (fonte embutida do LVGL com os simbolos)
    ("fonte_11", "NotoSans-Regular.ttf", 11, LATIN, None),
    ("fonte_14", "NotoSans-Medium.ttf", 14, LATIN, "lv_font_montserrat_14"),
    ("fonte_18", "NotoSans-Medium.ttf", 18, LATIN, "lv_font_montserrat_18"),
    ("fonte_relogio", "NotoSans-Light.ttf", 48, [(0x30, 0x3A)], None),  # codigo do PIN
    ("fonte_relogio_grande", "NotoSans-Light.ttf", 80, [(0x30, 0x3A)], None),  # relogio do Inicio
    ("fonte_relogio_descanso", "NotoSans-Light.ttf", 110, [(0x30, 0x3A)], None),  # tela de descanso
]
# Icones da tela da caixinha (Material Icons): nome -> codigo. include/icones_tela.h traz os IC_*.
ICONES_TELA = {
    "HOME": 0xE88A, "MUSICA": 0xE405, "VOZ": 0xE1B8, "AJUSTES": 0xE8B8, "INICIO": 0xE836, "TOCAR": 0xE037,
    "PAUSAR": 0xE034, "PROXIMA": 0xE044, "ANTERIOR": 0xE045, "BT": 0xE1A7, "VOL": 0xE050, "VOL_MENOS": 0xE04D,
    "PALETA": 0xE40A, "TELINHA": 0xE330, "VOLTAR": 0xE5C4, "SETA": 0xE5CC, "ABRE": 0xE5CF, "FECHAR": 0xE5CD,
    "ATUALIZAR": 0xE5D5, "MIC": 0xE029, "PARAR": 0xE047, "CAIXA": 0xE32D, "MPD": 0xE030, "FALA": 0xE91F,
    "PAPEL": 0xE1BC, "VISIVEL": 0xE8F4, "CELULAR": 0xE32C, "BUSCAR": 0xE8B6, "CAMERA": 0xE04B, "WIFI": 0xE63E,
    "MAIS": 0xE145, "MENOS": 0xE15B, "BRILHO": 0xE3AB, "TEMPO": 0xE425, "MEMORIA": 0xE322, "DESLIGAR": 0xE8AC,
    "CERTO": 0xE5CA, "SOL": 0xE430, "PARCIAL": 0xE42D, "NUVEM": 0xE2BD, "CHUVA": 0xE3EA, "RAIO": 0xE3E7, "LUA": 0xE3A8,
    "ALARME": 0xE855, "GOTA": 0xE798, "EDITAR": 0xE3C9, "TIRAR": 0xE872, "SEM_CONTATO": 0xE2C1,
}
GRANDES = ("TOCAR", "PAUSAR", "PROXIMA", "ANTERIOR", "SOL", "PARCIAL", "NUVEM", "CHUVA", "RAIO", "LUA")  # tambem em 28 px

# Icones Material Design (os mesmos do app Casa): dominio/classe do HA -> icone. Ficam numa fonte so com eles.
ICONES = [
    "lightbulb", "lightbulb-outline", "toggle-switch-variant", "toggle-switch-variant-off", "fan", "thermostat",
    "cast", "window-shutter", "lock", "lock-open-variant", "palette", "script-text", "robot", "toggle-switch-outline",
    "gesture-tap-button", "cctv", "robot-vacuum", "eye", "checkbox-blank-circle-outline", "account",
    "white-balance-sunny", "weather-partly-cloudy", "format-list-bulleted", "ray-vertex", "shield-home", "bullhorn",
    "package-up", "map-marker", "thermometer", "air-humidifier", "remote", "valve", "timer-outline", "counter",
    "help-circle-outline", "google-circles-communities", "water-percent", "flash", "lightning-bolt", "battery",
    "brightness-5", "motion-sensor", "door", "door-open", "window-closed", "window-open", "home-account", "water",
    "smoke-detector", "wifi", "power-plug", "power-socket-de", "television", "speaker", "garage", "garage-open",
    "gate", "blinds", "curtains", "gauge", "walk", "plus", "chevron-left", "magnify", "backspace-outline",
    "home", "delete-outline", "power", "keyboard-outline", "music", "play", "pause",
]
ICONES_TAM = 24


def gera_icones(ttf_mdi, mdi_json, dst_c, dst_h):
    import json
    mapa = json.load(open(mdi_json, encoding="utf8"))
    cps = sorted({mapa[n] for n in ICONES})
    c = gera("icones_mdi", ttf_mdi, ICONES_TAM, [(cp, cp) for cp in cps], None)
    with open(dst_c, "w", encoding="utf8", newline="\n") as f:
        f.write(c)
    linhas = ["// Gerado por ferramentas/gera_fontes.py: icones MDI na fonte icones_mdi. Nao editar.",
              "#pragma once", "", "struct IconeMdi { const char *nome; const char *utf8; };",
              "static const IconeMdi ICONES_MDI[] = {"]
    for n in ICONES:
        b = chr(mapa[n]).encode("utf8")
        linhas.append(f'    {{"{n}", "' + "".join(f"\\x{x:02x}" for x in b) + '"},')
    linhas += ["};", f"static const int ICONES_MDI_N = {len(ICONES)};", ""]
    with open(dst_h, "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(linhas))
    print(f"icones_mdi: {len(cps)} icones")


def gera(nome, ttf, tamanho, faixas, fallback):
    f = ImageFont.truetype(ttf, tamanho)
    ascent, descent = f.getmetrics()
    if "NotoSans" in ttf:  # a Noto reserva altura para outras escritas: aperta as linhas
        ascent, descent = round(tamanho * .97), round(tamanho * .25)
    bitmap = bytearray()
    glifos = ["    {.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0} /* id 0 */"]
    cmaps = []
    gid = 1
    for ini, fim in faixas:
        cmaps.append((ini, fim - ini + 1, gid))
        for cp in range(ini, fim + 1):
            ch = chr(cp)
            adv = round(f.getlength(ch) * 16)
            mask, (ox, oy) = f.getmask2(ch, mode="L", anchor="ls")
            w, h = mask.size
            px = [mask.getpixel((x, y)) for y in range(h) for x in range(w)] if w and h else []
            # recorta linhas/colunas vazias
            if px and any(px):
                linhas = [px[y * w:(y + 1) * w] for y in range(h)]
                top = next(y for y in range(h) if any(linhas[y]))
                bot = max(y for y in range(h) if any(linhas[y]))
                esq = min(x for y in range(h) for x in range(w) if linhas[y][x])
                dir_ = max(x for y in range(h) for x in range(w) if linhas[y][x])
                linhas = [l[esq:dir_ + 1] for l in linhas[top:bot + 1]]
                ox, oy, w, h = ox + esq, oy + top, dir_ - esq + 1, bot - top + 1
                px = [v for l in linhas for v in l]
            else:
                px, w, h, ox, oy = [], 0, 0, 0, 0
            idx = len(bitmap)
            # 4 bpp, pixels seguidos (sem alinhar linhas), glifo comeca em byte inteiro
            niveis = [min(15, (v + 8) // 17) for v in px]
            if len(niveis) % 2:
                niveis.append(0)
            for i in range(0, len(niveis), 2):
                bitmap.append((niveis[i] << 4) | niveis[i + 1])
            # oy: topo do glifo relativo a linha de base (negativo = acima); LVGL quer base do glifo, positivo p/ cima
            ofs_y = -(oy + h) if h else 0
            glifos.append(f"    {{.bitmap_index = {idx}, .adv_w = {adv}, .box_w = {w}, .box_h = {h}, "
                          f".ofs_x = {ox}, .ofs_y = {ofs_y}}} /* U+{cp:04X} */")
            gid += 1

    linhas_bmp = []
    for i in range(0, len(bitmap), 16):
        linhas_bmp.append("    " + ", ".join(f"0x{b:02x}" for b in bitmap[i:i + 16]) + ",")
    cm = ",\n".join(
        f"    {{.range_start = {a}, .range_length = {n}, .glyph_id_start = {g}, .unicode_list = NULL, "
        f".glyph_id_ofs_list = NULL, .list_length = 0, .type = LV_FONT_FMT_TXT_CMAP_FORMAT0_TINY}}"
        for a, n, g in cmaps)
    fb = f"extern const lv_font_t {fallback};\n" if fallback else ""
    return f"""/* Gerado por ferramentas/gera_fontes.py: {os.path.basename(ttf)} {tamanho}px, 4 bpp. Nao editar. */
#include "lvgl.h"

{fb}
static LV_ATTRIBUTE_LARGE_CONST const uint8_t glyph_bitmap[] = {{
{chr(10).join(linhas_bmp) or "    0x00,"}
}};

static const lv_font_fmt_txt_glyph_dsc_t glyph_dsc[] = {{
{("," + chr(10)).join(glifos)}
}};

static const lv_font_fmt_txt_cmap_t cmaps[] = {{
{cm}
}};

#if LV_VERSION_CHECK(8, 0, 0)
static lv_font_fmt_txt_glyph_cache_t cache;
#endif

static const lv_font_fmt_txt_dsc_t font_dsc = {{
    .glyph_bitmap = glyph_bitmap,
    .glyph_dsc = glyph_dsc,
    .cmaps = cmaps,
    .kern_dsc = NULL,
    .kern_scale = 0,
    .cmap_num = {len(cmaps)},
    .bpp = 4,
    .kern_classes = 0,
    .bitmap_format = 0,
#if LV_VERSION_CHECK(8, 0, 0)
    .cache = &cache
#endif
}};

const lv_font_t {nome} = {{
    .get_glyph_dsc = lv_font_get_glyph_dsc_fmt_txt,
    .get_glyph_bitmap = lv_font_get_bitmap_fmt_txt,
    .line_height = {ascent + descent},
    .base_line = {descent},
    .subpx = LV_FONT_SUBPX_NONE,
    .underline_position = -2,
    .underline_thickness = 1,
    .dsc = &font_dsc,
    .fallback = {"&" + fallback if fallback else "NULL"},
}};
"""


def gera_icones_tela(ttf, dst):
    for nome, tam, quais in (("icones_tela", 20, ICONES_TELA), ("icones_grandes", 28, GRANDES)):
        cps = sorted(ICONES_TELA[k] for k in quais)
        c = gera(nome, ttf, tam, [(cp, cp) for cp in cps], None)
        with open(os.path.join(dst, nome + ".c"), "w", encoding="utf8", newline="\n") as f:
            f.write(c)
    with open(os.path.join(dst, "..", "..", "include", "icones_tela.h"), "w", encoding="utf8", newline="\n") as f:
        f.write("// Gerado por ferramentas/gera_fontes.py: Material Icons. Nao editar.\n#pragma once\n")
        for k, cp in ICONES_TELA.items():
            f.write(f'#define IC_{k} "' + "".join(f"\\x{x:02x}" for x in chr(cp).encode("utf8")) + '"\n')


def main():
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for nome, arq, tam, faixas, fb in FONTES:
        c = gera(nome, os.path.join(src, arq), tam, faixas, fb)
        with open(os.path.join(dst, nome + ".c"), "w", encoding="utf8", newline="\n") as f:
            f.write(c)
        print(f"{nome}: {len(c) // 1024} KB de fonte C")
    gera_icones_tela(os.path.join(src, "MaterialIcons-Regular.ttf"), dst)
    if len(sys.argv) > 3:  # pasta com materialdesignicons-webfont.ttf e mdi.json (do app Casa)
        mdi = sys.argv[3]
        gera_icones(os.path.join(mdi, "materialdesignicons-webfont.ttf"), os.path.join(mdi, "mdi.json"),
                    os.path.join(dst, "icones_mdi.c"), os.path.join(dst, "..", "..", "include", "icones_mdi.h"))


if __name__ == "__main__":
    main()
