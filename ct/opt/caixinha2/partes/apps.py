"""Apps instalados: quais sao, como abrir e de quem e cada janela."""
import os
import re
import shlex
import subprocess

from gi.repository import Gio, GLib

from partes.arquivos import le

_FP = os.path.expanduser("~/.local/share/flatpak/exports/share")
SOQUETE = "caixinha2-0"
COMANDOS = {"radio": ["shortwave"],
            "chromium": ["/usr/bin/chromium", "--ozone-platform=wayland"] + os.environ.get("CX_CHROMIUM", "").split(),      # CX_CHROMIUM: os testes usam outro perfil
            "ytmusic": ["youtube-music", "--ozone-platform=wayland", "--enable-features=UseOzonePlatform", "--remote-debugging-port=26539"]}      # a porta e para a velocidade (nucleo/ytm_vel.py)
JANELAS = [(r"youtube.music", "ytmusic"), (r"shortwave", "radio"), (r"chromium", "chromium")]
# telas da propria caixinha que podem ainda nao estar no apps.json
NOSSOS = [("arquivos", "Arquivos", "folder", "#e0a526"), ("video", "Vídeo", "movie", "#8a5af0"), ("musicas", "Música", "music_note", "#e8622c"), ("fotos", "Fotos", "photo_library", "#d4477a"), ("lixeira", "Lixeira", "delete", "#6b6485"),
          ("monitor", "Monitor", "monitor_heart", "#0f7f8c"), ("devquiron", "Assistente de voz", "record_voice_over", "#5b4bd6"), ("trackpad", "Trackpad", "touch_app", "#3d7bd9")]
GLIFOS = {"links": "link"}      # o globo e do Chromium; Links e a corrente
ESCONDE = {"kde-plasma", "org.kde.plasma", "systemsettings"}  # sessao inteira dentro de outra: fica para depois


def icone(ic):
    if ic is None:
        return ""
    nomes = ic.get_names() if isinstance(ic, Gio.ThemedIcon) else [ic.get_file().get_path()] if isinstance(ic, Gio.FileIcon) else []
    for n in nomes:
        if n.startswith("/") and os.path.exists(n):
            return n
        for base in (f"{_FP}/icons/hicolor", "/usr/share/icons/hicolor", "/usr/share/icons/breeze-dark/apps"):
            for tam in ("scalable", "512x512", "256x256", "128x128", "64x64", "48x48", "48"):
                for ext in ("svg", "png"):
                    p = f"{base}/{tam}/apps/{n}.{ext}" if "hicolor" in base else f"{base}/{tam}/{n}.{ext}"
                    if os.path.exists(p):
                        return p
    return ""


def lista():
    """Apps instalados: os da caixinha (apps.json) e os do sistema."""
    out, vistos = [], set()
    for a in le("apps.json", []):
        if a["id"] in ESCONDE:
            continue
        vistos.add(a["id"]); out.append({**{k: a.get(k) or "" for k in ("id", "nome", "glifo", "cor", "arq")}, **({"glifo": GLIFOS[a["id"]]} if a["id"] in GLIFOS else {})})
    out += [{"id": i, "nome": n, "glifo": g, "cor": c, "arq": ""} for i, n, g, c in NOSSOS if i not in vistos]
    vistos.update(x[0] for x in NOSSOS)
    ja = {"chromium", "de.haeckerfelix.Shortwave", "com.github.th-ch.youtube-music"}
    for i in Gio.AppInfo.get_all():
        ident = (i.get_id() or "").removesuffix(".desktop")
        if not i.should_show() or i.get_display_name() == "KDE" or ident in ESCONDE or ident in vistos or ident in ja or ident.startswith(("kcm_", "dev.lizardbyte", "gammastep", "gcr-")):
            continue
        out.append({"id": ident, "nome": i.get_display_name(), "glifo": "", "cor": "", "arq": icone(i.get_icon())})
    return out


def comando(ident):
    if ident in COMANDOS:
        return COMANDOS[ident]
    try:
        i = Gio.DesktopAppInfo.new(ident + ".desktop")
    except TypeError:
        i = None
    if not i:
        return None
    return [p for p in shlex.split(i.get_commandline() or "") if not re.fullmatch(r"%[a-zA-Z]|@@u?", p)]


def lanca(cmd, extra=None):
    amb = {k: v for k, v in os.environ.items() if not k.startswith(("QT_", "QML", "QSG", "DISPLAY"))}
    amb.update(WAYLAND_DISPLAY=SOQUETE, XDG_SESSION_TYPE="wayland", XDG_CURRENT_DESKTOP="Caixinha", GDK_BACKEND="wayland",
               QT_QPA_PLATFORM="wayland", MOZ_ENABLE_WAYLAND="1", ELECTRON_OZONE_PLATFORM_HINT="wayland",
               GTK_THEME="Adwaita:dark", ADW_DEBUG_COLOR_SCHEME="prefer-dark", QT_WAYLAND_DISABLE_WINDOWDECORATION="1")
    amb.setdefault("SHELL", "/bin/bash")  # sem isto o terminal abre e fecha na hora
    amb.update({k[4:]: v for k, v in os.environ.items() if k.startswith("APP_")})
    amb.update(extra or {})
    try:
        log = open("/var/log/multimidia/apps2.log", "ab")
    except OSError:
        log = subprocess.DEVNULL
    subprocess.Popen(cmd, env=amb, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)


def da_janela(app_id):
    for rx, ident in JANELAS:
        if re.search(rx, app_id, re.I):
            return ident
    return app_id


class Vigia:
    """Avisa (uma vez so) quando um app e instalado ou removido."""
    def __init__(self, f):
        self.f, self.job = f, 0
        self.m = Gio.AppInfoMonitor.get()
        self.m.connect("changed", self._mudou)

    def _mudou(self, *_a):
        if self.job:
            GLib.source_remove(self.job)
        self.job = GLib.timeout_add(1500, self._pronto)

    def _pronto(self):
        self.job = 0
        self.f()
        return False
