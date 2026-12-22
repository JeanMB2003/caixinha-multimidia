"""Widgets do Linux (plasmoides do KDE): quais estao instalados e como abrir um numa janela so dele.
Entram os do sistema e os baixados da KDE Store (~/.local/share/plasma/plasmoids)."""
import glob
import json
import os
import re
import shutil

from partes import apps

PASTAS = ("/usr/share/plasma/plasmoids", os.path.expanduser("~/.local/share/plasma/plasmoids"))
# pecas da propria area de trabalho do KDE: nao fazem sentido (ou nada) sozinhas
FORA = {"org.kde." + n for n in ("desktopcontainment", "panel", "kscreen", "milou")} | {"org.kde.plasma." + n for n in (
    "activitybar", "activitypager", "appmenu", "cameraindicator", "icon", "icontasks", "keyboardlayout", "kicker", "kickoff", "kimpanel",
    "lock_logout", "manage-inputmethod", "marginsseparator", "minimizeall", "pager", "panelspacer", "private.systemtray",
    "showActivityManager", "showdesktop", "systemtray", "taskmanager", "windowlist", "notifications")}


def tem():
    return bool(shutil.which("plasmawindowed"))


def _icone(nome):
    if not nome:
        return ""
    for base in ("/usr/share/icons/breeze-dark", "/usr/share/icons/breeze", "/usr/share/icons/hicolor"):
        for p in (f"{base}/*/64/{nome}.svg", f"{base}/*/48/{nome}.svg", f"{base}/*/32/{nome}.svg", f"{base}/*/22/{nome}.svg", f"{base}/*/apps/{nome}.*"):
            a = glob.glob(p)
            if a:
                return a[0]
    return ""


def lista():
    if not tem():
        return []
    out = {}
    for base in PASTAS:
        for m in glob.glob(base + "/*/metadata.json"):
            try:
                with open(m, encoding="utf8") as f:
                    d = json.load(f)
                k = d["KPlugin"]
                if k["Id"] in FORA or d.get("NoDisplay"):
                    continue
                out[k["Id"]] = {"id": k["Id"], "nome": (k.get("Name[pt_BR]") or k.get("Name") or k["Id"]).strip(), "arq": _icone(k.get("Icon")),
                                "sub": "KDE" if k["Id"].startswith("org.kde.") else "Baixado"}
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return sorted(out.values(), key=lambda x: x["nome"].lower())


def _roupa(painel):
    """Tema escuro na cor da caixinha, so para os widgets: os apps do KDE (Kate...) continuam com o deles."""
    pasta = os.path.expanduser("~/.config/caixinha-widgets")
    tema = os.path.join(pasta, "dados/plasma/desktoptheme/caixinha")
    os.makedirs(tema, exist_ok=True)

    def pinta(de, para, mais=""):
        with open(de, encoding="utf8") as f:
            t = f.read()
        if re.fullmatch(r"#[0-9a-fA-F]{6}", painel or ""):
            rgb = ",".join(str(int(painel[i:i + 2], 16)) for i in (1, 3, 5))
            t = re.sub(r"(\[Colors:(?:Window|View)\][^\[]*?BackgroundNormal=)[^\n]*", lambda m: m.group(1) + rgb, t)
        with open(para, "w", encoding="utf8") as f:
            f.write(t + mais)
    try:
        pinta("/usr/share/color-schemes/BreezeDark.colors", os.path.join(pasta, "kdeglobals"))
        pinta("/usr/share/plasma/desktoptheme/breeze-dark/colors", os.path.join(tema, "colors"))
        with open(os.path.join(tema, "metadata.json"), "w", encoding="utf8") as f:
            json.dump({"KPlugin": {"Id": "caixinha", "Name": "Caixinha", "Version": "1.0"}, "X-Plasma-API": "5.0"}, f)
        with open(os.path.join(pasta, "plasmarc"), "w", encoding="utf8") as f:
            f.write("[Theme]\nname=caixinha\n")
    except OSError as e:
        print("tema dos widgets:", e, flush=True)
    return {"XDG_CONFIG_HOME": pasta, "QT_QPA_PLATFORMTHEME": "kde",
            "XDG_DATA_DIRS": os.path.join(pasta, "dados") + ":" + (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share")}


def abre(ident, painel=""):
    if ident not in {x["id"] for x in lista()}:
        return False
    apps.lanca(["plasmawindowed", ident], _roupa(painel))
    return True
