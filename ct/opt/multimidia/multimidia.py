#!/usr/bin/env python3
"""
Central multimidia da Caixinha - tela 1280x720 vista pelo Moonlight / navegador.

 - Inicio: relogio grande, data e atalhos redondos (Radio, YT Music, Bluetooth, Ajustes)
 - Bluetooth: seletor de reprodutor (MPRIS), saida de audio, aparelhos, procurar/parear
 - Ajustes: saida do MPD, tocar musica (HA), informacoes
 - Barra de baixo (layer-shell, sempre visivel): HOME, VOL -/+, faixa atual, anterior/play/proxima, Bluetooth, Ajustes
 - Pedido de pareamento (PIN) aparece como janela dentro do app, por cima de tudo.

Os apps abrem em tela cheia, cada um no seu espaco do sway; HOME volta para o inicio.
Estado e comandos de audio/Bluetooth: API local do caixinha_bt.py (127.0.0.1:8095).
"""
import json
import math
import os
import shutil
import socket
import subprocess
import sys
import threading
import struct
import time
import urllib.request

# Loja (GNOME Software): os apps instalam no Flatpak do usuario "som" (o do sistema precisaria do barramento
# do sistema do CT, que aqui aponta para o do host). Antes do GLib ler XDG_DATA_DIRS: os atalhos desses apps
# entram no inicio e a Loja, aberta daqui, herda o mesmo caminho.
_FLATPAK_USUARIO = os.path.expanduser("~/.local/share/flatpak/exports/share")
if _FLATPAK_USUARIO not in os.environ.get("XDG_DATA_DIRS", ""):
    os.environ["XDG_DATA_DIRS"] = ":".join(
        [_FLATPAK_USUARIO, os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"])

# apps Flatpak (instalados pela Loja) nao abriam: o bwrap do Flatpak tenta escrever em /proc/sys (somente leitura no
# CT). bwrap-lxc tira so essa opcao; vale para os apps abertos daqui e para a Loja (que herda este ambiente).
if os.path.exists("/usr/local/bin/bwrap-lxc"):
    os.environ["FLATPAK_BWRAP"] = "/usr/local/bin/bwrap-lxc"
# cameras (GStreamer): o decodificador VA da Intel falha no H.265 da camera ("vah265dec: Failed at end picture", imagem
# verde) -> so o H.265 vai para o software (gravacoes/clipes, um por vez). O ao vivo usa sempre o substream H.264,
# decodificado por HARDWARE (o software com varias cameras juntas derrubou a central).
os.environ.setdefault("GST_PLUGIN_FEATURE_RANK", ",".join(
    f"{d}:NONE" for d in ("vah265dec", "vah265lpdec", "vaapih265dec")))

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
try:
    gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gtk4LayerShell as LS
except (ValueError, ImportError):
    LS = None
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apps_central  # noqa: E402
import frigate_cam  # noqa: E402
import brilho  # noqa: E402
import links_ui  # noqa: E402
import tema  # noqa: E402
import rapida_ui  # noqa: E402
import descanso  # noqa: E402
import borda_mouse  # noqa: E402
import appinfo_ui  # noqa: E402
rapida_ui.M = appinfo_ui.M = sys.modules[__name__]

def _conexao(k, padrao):  # app Conexoes (/etc/multimidia/conexoes.env)
    try:
        for _l in open("/etc/multimidia/conexoes.env", encoding="utf8"):
            _k, _, _v = _l.strip().partition("=")
            if _k == k and _v.strip():
                return _v.strip()
    except OSError:
        pass
    return padrao


API = _conexao("MA_URL", "http://127.0.0.1:8095").rstrip("/")
ICONES = "Material Icons"

# Orientacao da tela virtual: paisagem 1280x720 ou retrato 720x1280.
# A escolha (Ajustes > Tela) fica em TELA_CONF, incluido pelo sway.conf (vale no proximo boot).
TELA_CONF = "/var/lib/multimidia/tela.conf"
SAIDA = "HEADLESS-1"
MODOS = {"paisagem": (1280, 720), "retrato": (720, 1280)}


def tela_logica():
    """(largura, altura) logicas da saida ativa (ja girada e na escala escolhida), ou None."""
    try:
        for o in json.loads(subprocess.run(["swaymsg", "-t", "get_outputs"], capture_output=True,
                                           text=True, timeout=4).stdout or "[]"):
            r = o.get("rect") or {}
            if o.get("active", True) and r.get("width"):
                return r["width"], r["height"]
    except Exception:
        pass
    return None


def orientacao_atual():
    try:
        for o in json.loads(subprocess.run(["swaymsg", "-t", "get_outputs"], capture_output=True,
                                           text=True, timeout=4).stdout or "[]"):
            if not o.get("active", True):
                continue
            m = o.get("rect") or o.get("current_mode") or {}  # rect = tamanho logico (ja girado/escalado no HDMI)
            if m.get("height", 0) > m.get("width", 0):
                return "retrato"
    except Exception:
        pass
    return "paisagem"


RETRATO = False  # definido no inicio do app
TELA_W, TELA_H = 720, 1280  # tamanho logico da tela (deitada: 1280 x 720), definido no inicio do app
FLUT_W, FLUT_H = 520, 606  # = tamanho da Central rapida (todos os flutuantes do canto iguais)  # paineis flutuantes Bluetooth / Saida / Ajustes: todos do mesmo tamanho
DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]

# atalhos da tela inicial: id, nome, icone (ligadura Material Icons), cor, comando, app_id no sway
APPS = [
    ("radio", "Rádio", "radio", "#f26b1d", ["shortwave"], "de.haeckerfelix.Shortwave"),
    ("ytmusic", "YT Music", "smart_display", "#e62117",
     ["youtube-music", "--ozone-platform=wayland", "--enable-features=UseOzonePlatform"], "youtube-music"),
    ("casa", "Casa", "home", "#13a37a", None, None),
    ("bluetooth", "Bluetooth", "bluetooth", "#2f6fe4", None, None),
    ("ajustes", "Ajustes", "settings", "#5b6b8c", None, None),
]
PAGINAS = ("bluetooth", "conexoes", "ajustes", "casa", "cameras", "links", "papel", "sistema", "calendario", "appinfo")  # paginas da propria central (nao sao apps)
PAGINAS_DIV = ("cameras", "links", "sistema")  # paginas que tambem abrem numa metade da tela dividida
APP_RX = {"radio": "^de.haeckerfelix.Shortwave$",  # janela de cada app no sway (como no sway.conf)
          "ytmusic": "(?i)youtube-music|com.github.th_ch.youtube_music"}
CENTRAL = '[app_id="^br.casa.multimidia$"]'  # a janela principal desta central no sway
# esconder a 1a linha da barra (faixa + controles) quando o player ja esta na tela: o usuario achou confuso
# (2026-12-01) e a barra mudando de altura atrapalhava as transicoes -> desligado, a barra fica sempre igual
OCULTAR_FAIXA = True  # ... mas na TELA INICIAL ela some (o cartao do player ja esta ali) - so la
APPS_MODO = "/var/lib/multimidia/apps.modo"
RELOGIO_CONF = "/var/lib/multimidia/relogio.json"  # card do player no Relogio da tela dividida: visivel ou nao
# tela dividida: altura minima de cada metade (px) antes do app comecar a esconder controles
# (None = o relogio/atalhos da central). Ajuste aqui se algum app ainda esconder coisas.
ALTURA_MIN = {"ytmusic": 470, "radio": 330, None: 420, "apps": 420, "relogio": 500, "links": 440,
              "cameras": 520, "casa": 480, "sistema": 480}
LARGURA_MIN = {"ytmusic": 480, "chromium": 480, "cameras": 520, "casa": 520}  # deitada (o resto: 420)  # None = relogio + player (capa, tempo e botoes inteiros)  # retrato: apps em "cheia" | "cima" | "baixo"

# YT Music: plugin "API Server" (127.0.0.1:26538), o mesmo que a telinha usa
YTM = _conexao("YTM_URL", "http://127.0.0.1:26538").rstrip("/")
_ytm_tok = {"v": None}


def ytm(metodo, caminho, dados=None):
    import urllib.error
    for tentativa in (1, 2):
        if not _ytm_tok["v"]:
            req = urllib.request.Request(f"{YTM}/auth/caixinha-bt", method="POST")
            with urllib.request.urlopen(req, timeout=8) as r:
                _ytm_tok["v"] = json.loads(r.read())["accessToken"]
        req = urllib.request.Request(YTM + caminho, method=metodo,
                                     data=json.dumps(dados).encode() if dados is not None else None,
                                     headers={"Authorization": f"Bearer {_ytm_tok['v']}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                corpo = r.read()
                return json.loads(corpo) if corpo else None
        except urllib.error.HTTPError as e:
            if e.code == 401 and tentativa == 1:
                _ytm_tok["v"] = None
                continue
            raise


def ytm_itens(resposta, limite=10):
    """Resposta do YouTube Music -> [{"id", "t", "a"}], musicas antes dos videos (igual a telinha)."""
    itens, vistos = [], set()

    def texto(col):
        return "".join(x.get("text", "") for x in col.get("musicResponsiveListItemFlexColumnRenderer", {})
                       .get("text", {}).get("runs", []))

    def anda(o):
        if isinstance(o, dict):
            r = o.get("musicResponsiveListItemRenderer")
            if r:
                cols = r.get("flexColumns", [])
                vid = (r.get("playlistItemData") or {}).get("videoId")
                for run in (cols[0].get("musicResponsiveListItemFlexColumnRenderer", {}).get("text", {})
                            .get("runs", []) if cols else []):
                    vid = vid or run.get("navigationEndpoint", {}).get("watchEndpoint", {}).get("videoId")
                if vid and vid not in vistos and cols:
                    vistos.add(vid)
                    sub = texto(cols[1]) if len(cols) > 1 else ""
                    musica = sub.startswith(("Música", "Song"))
                    for pre in ("Música • ", "Song • ", "Vídeo • ", "Video • "):
                        sub = sub[len(pre):] if sub.startswith(pre) else sub
                    itens.append({"id": vid, "t": texto(cols[0])[:90], "a": sub[:90], "m": musica})
            for v in o.values():
                anda(v)
        elif isinstance(o, list):
            for v in o:
                anda(v)
    anda(resposta)
    itens.sort(key=lambda x: not x["m"])
    return itens[:limite]


def _fila():
    """[(videoId, tocando)] da fila do YT Music."""
    out = []
    for it in (ytm("GET", "/api/v1/queue") or {}).get("items") or []:
        r = it.get("playlistPanelVideoRenderer") or ((it.get("playlistPanelVideoWrapperRenderer") or {})
                                                     .get("primaryRenderer") or {}).get("playlistPanelVideoRenderer") or {}
        out.append((r.get("videoId"), bool(r.get("selected"))))
    return out


def ytm_tocar(video_id, ja=True):
    """ja=True: toca agora (entra logo depois da atual e vai direto para esse item da fila); False: fim da fila.
    (Antes: inseria e mandava "proxima" depois de 0,6 s - se a fila demorava, tocava outra musica.)"""
    if not ja:
        ytm("POST", "/api/v1/queue", {"videoId": video_id, "insertPosition": "INSERT_AT_END"})
        return
    antes = _fila()
    atual = next((i for i, (_v, sel) in enumerate(antes) if sel), None)
    ytm("POST", "/api/v1/queue", {"videoId": video_id, "insertPosition": "INSERT_AFTER_CURRENT_VIDEO"})
    alvo, fim = None, time.time() + 4
    while time.time() < fim:
        f = _fila()
        # a fila cresceu e o item logo depois da atual e o pedido (so tamanho maior: a fila pode ter repetidas)
        if atual is not None and len(f) > len(antes) and len(f) > atual + 1 and f[atual + 1][0] == video_id:
            alvo = atual + 1
            break
        time.sleep(0.15)
    if alvo is not None:
        ytm("PATCH", "/api/v1/queue", {"index": alvo})
    else:  # fila sem item "tocando" (ex.: vazia): o jeito antigo
        ytm("POST", "/api/v1/next")
    time.sleep(0.3)
    ytm("POST", "/api/v1/play")
def ytm_ir_para(seg, video_id=None, prazo=8.0):
    """Pula para seg segundos. Com video_id: espera o YT Music estar tocando esse video (o pedido feito antes do
    video novo carregar era perdido e ele comecava do zero)."""
    if not seg or seg <= 2:
        return
    fim = time.time() + prazo
    while video_id and time.time() < fim:
        s = ytm("GET", "/api/v1/song") or {}
        # acabou de comecar (se ja era a mesma musica, a copia antiga - no meio - nao conta)
        if s.get("videoId") == video_id and not s.get("isPaused") and (s.get("songDuration") or 0) > 0 \
                and (s.get("elapsedSeconds") or 0) <= 4:
            break
        time.sleep(0.3)
    time.sleep(0.3)
    ytm("POST", "/api/v1/seek-to", {"seconds": int(seg)})


# ---------------------------------------------------------------- ponte da extensao "Tocar na Caixinha"
# A extensao do navegador (PC) manda o video do YouTube / YT Music que esta tocando para ca: POST
# http://<caixinha>:8097/tocar {"chave", "video", "t"}. A chave (aleatoria, em PONTE_CHAVE) e colada uma vez nas
# opcoes da extensao; sem ela nada toca (a porta fica aberta so na rede da casa).
PONTE_PORTA = 8097
PONTE_CHAVE = "/var/lib/multimidia/ponte.chave"


def ponte_chave():
    try:
        return open(PONTE_CHAVE).read().strip()
    except OSError:
        import secrets
        c = secrets.token_hex(8)
        try:
            with open(PONTE_CHAVE, "w") as f:
                f.write(c + "\n")
            os.chmod(PONTE_CHAVE, 0o600)
        except OSError as e:
            print("ponte:", e, flush=True)
        return c


def ponte_inicia(central):
    import re
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    chave = ponte_chave()

    class H(BaseHTTPRequestHandler):
        def _resp(self, code, d):
            corpo = json.dumps(d).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)

        def do_OPTIONS(self):
            self._resp(204, {})

        def _papel_tok(self):
            from urllib.parse import parse_qs, urlparse
            t = (parse_qs(urlparse(self.path).query).get("t") or [""])[0]
            pp = getattr(central, "papel", None)
            return pp is not None and pp.token_ok(t)

        def do_GET(self):
            if self.path.startswith("/papel"):  # pagina de envio da foto (Papel de parede > Sua foto)
                if not self._papel_tok():
                    corpo = ("<h3 style='font-family:sans-serif'>Link vencido ou incompleto.</h3><p style='font-family:"
                             "sans-serif'>Na caixinha, toque em <b>Sua foto</b> e abra o endereço completo que aparece "
                             "lá (termina com <b>?t=</b> e um código), ou leia o QR code.</p>")
                else:
                    import papel_ui
                    corpo = papel_ui.PAGINA_ENVIO
                corpo = corpo.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)
                return
            self._resp(200, {"ok": True, "nome": getattr(central, "nome_caixinha", None) or "Caixinha"}
                       if self.path.startswith("/status") else {"ok": False})

        def do_POST(self):
            if self.path.startswith("/papel"):
                if not self._papel_tok():
                    return self._resp(403, {"ok": False, "erro": "Link vencido: toque em Sua foto na caixinha de novo"})
                n = int(self.headers.get("Content-Length") or 0)
                if n <= 0 or n > 40 * 1024 * 1024:
                    return self._resp(413, {"ok": False, "erro": "Foto grande demais (máx. 40 MB)"})
                dados = self.rfile.read(n)
                try:
                    central.papel.recebeu(dados, self.headers.get("Content-Type") or "image/jpeg")
                except Exception as e:
                    return self._resp(400, {"ok": False, "erro": str(e)})
                return self._resp(200, {"ok": True})
            try:
                n = min(int(self.headers.get("Content-Length") or 0), 4096)
                d = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return self._resp(400, {"ok": False, "erro": "json"})
            if d.get("chave") != chave:
                return self._resp(403, {"ok": False, "erro": "chave errada"})
            if self.path.startswith("/tocar"):
                vid = str(d.get("video") or "")
                if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
                    return self._resp(400, {"ok": False, "erro": "video"})
                try:
                    t = float(d.get("t") or 0)
                except ValueError:
                    t = 0
                try:
                    atual = ytm("GET", "/api/v1/song") or {}
                    if atual.get("videoId") == vid:  # ja esta tocando essa: so vai para o ponto (fila intacta)
                        ytm("POST", "/api/v1/seek-to", {"seconds": int(t)})
                        if atual.get("isPaused"):
                            ytm("POST", "/api/v1/play")
                    else:
                        ytm_tocar(vid, True)
                        ytm_ir_para(t, vid)
                except Exception as e:
                    return self._resp(502, {"ok": False, "erro": f"YT Music da caixinha: {e}"})
                GLib.idle_add(central._aviso, f"Do PC: {d.get('titulo') or 'YouTube'}"[:80], 3, "cast")
                return self._resp(200, {"ok": True})
            if self.path.startswith("/controle"):  # play/pause/next/previous a partir do PC
                acao = {"play": "/api/v1/toggle-play", "next": "/api/v1/next", "previous": "/api/v1/previous"}.get(
                    d.get("acao"))
                if not acao:
                    return self._resp(400, {"ok": False})
                try:
                    ytm("POST", acao)
                except Exception as e:
                    return self._resp(502, {"ok": False, "erro": str(e)})
                return self._resp(200, {"ok": True})
            self._resp(404, {"ok": False})

        def log_message(self, *a):
            pass
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", PONTE_PORTA), H)
    except OSError as e:
        print("ponte: porta", PONTE_PORTA, e, flush=True)
        return
    threading.Thread(target=srv.serve_forever, daemon=True).start()


ICONE_APP = {  # icone do proprio app, se instalado (fica dentro do circulo)
    "ytmusic": ["/usr/share/icons/hicolor/512x512/apps/youtube-music.png",
                "/usr/share/icons/hicolor/256x256/apps/youtube-music.png"],
    "radio": ["/usr/share/icons/hicolor/scalable/apps/de.haeckerfelix.Shortwave.svg"],
}

CSS = """
* { font-family: "Noto Sans"; }
window.principal {
  background-image:
    radial-gradient(circle at 78% 18%, alpha(#9cc0ff, 0.30), transparent 32%),
    radial-gradient(circle at 62% 60%, alpha(#6f8cff, 0.20), transparent 28%),
    radial-gradient(circle at 15% 85%, alpha(#2a6bff, 0.40), transparent 40%),
    linear-gradient(135deg, #071a52 0%, #0f3596 50%, #0a2368 100%);
  color: white;
}
.icone { font-family: "Material Icons"; font-weight: normal; }
.relogio { font-size: 170px; font-weight: 200; letter-spacing: -2px; }
.data { font-size: 26px; font-weight: 300; color: alpha(white, 0.85); margin-top: -8px; }
.topo-icone { font-size: 30px; color: alpha(white, 0.85); }
.tile { background: none; border: none; box-shadow: none; padding: 10px 14px; border-radius: 24px; color: white; }
.tile:hover { background: none; }
.tile:active { background: none; }
.circulo { min-width: 112px; min-height: 112px; border-radius: 999px; padding: 0;
           box-shadow: 0 6px 18px alpha(black, 0.35); }
.circulo .icone { font-size: 58px; color: white; }
.tile-nome { font-size: 22px; font-weight: 400; margin-top: 12px; color: white; }
.pontos { color: alpha(white, 0.6); font-size: 14px; }

.pagina-titulo { font-size: 30px; font-weight: 300; }
.cartao { background: alpha(#06143d, 0.55); border-radius: 22px; padding: 18px; }
/* paginas de vidro (Ajustes, Casa, Links, Bluetooth, Cameras): cor do tema a 80% sobre o papel desfocado (tema.py) */
.pagina-vidro { background-color: alpha(#121a33, 0.80); }
.pagina-vidro .cartao { background: alpha(white, 0.05); }
.cartao-titulo { font-size: 15px; font-weight: 600; color: alpha(white, 0.6); letter-spacing: 1px; }
.faixa { font-size: 28px; font-weight: 500; }
.artista { font-size: 19px; color: alpha(white, 0.75); }
.capa { border-radius: 16px; background: alpha(white, 0.08); }
.redondo { min-width: 64px; min-height: 64px; border-radius: 999px; padding: 0;
           background: alpha(white, 0.12); border: none; box-shadow: none; color: white; }
.redondo:hover { background: alpha(white, 0.2); }
.redondo .icone { font-size: 36px; }
.redondo.grande { min-width: 84px; min-height: 84px; background: white; color: #0d2f86; }
.redondo.grande .icone { font-size: 52px; }
.redondo.pequeno { min-width: 48px; min-height: 48px; }
.redondo.pequeno .icone { font-size: 26px; }
.redondo.ativo { background: #2f6fe4; }
.chip { border-radius: 999px; padding: 6px 16px; background: alpha(white, 0.10); border: none;
        box-shadow: none; color: white; font-size: 16px; }
.chip.ativo { background: white; color: #0d2f86; font-weight: 600; }
.linha { padding: 8px 4px; }
.linha-nome { font-size: 19px; }
.linha-sub { font-size: 14px; color: alpha(white, 0.6); }
.botao { border-radius: 999px; padding: 8px 20px; background: alpha(white, 0.14); border: none;
         box-shadow: none; color: white; font-size: 16px; font-weight: 500; }
.botao:hover { background: alpha(white, 0.22); }
.botao.azul { background: #2f6fe4; }
.botao.vermelho { background: #d6453d; }
.vazio { color: alpha(white, 0.5); font-size: 16px; }
scale trough { min-height: 8px; border-radius: 999px; background: alpha(white, 0.18); }
scale highlight { border-radius: 999px; background: white; }
scale slider { min-width: 26px; min-height: 26px; border-radius: 999px; background: white; border: none; }
switch { border-radius: 999px; background: alpha(white, 0.2); }
switch:checked { background: #2f6fe4; }
switch slider { border-radius: 999px; background: white; min-width: 26px; min-height: 26px; }
entry { border-radius: 14px; background: alpha(white, 0.12); color: white; padding: 8px 14px; font-size: 18px;
        border: none; box-shadow: none; }

.fundo-pin { background: alpha(black, 0.74); }
.janela-pin { background: #0d2a74; border-radius: 26px; padding: 30px 40px; box-shadow: 0 10px 40px alpha(black, 0.6); }
.pin-codigo { font-size: 64px; font-weight: 300; letter-spacing: 10px; }
.pin-texto { font-size: 21px; }

window.flutuante { background: transparent; }
.painel-flutuante { background: alpha(#0a1d58, 0.97); border-radius: 24px; padding: 18px 18px 14px 18px;
                    color: white; border: 1px solid alpha(white, 0.08); }
.capa-mini { border-radius: 12px; background: alpha(white, 0.08); }
.faixa-mini { font-size: 18px; font-weight: 500; }
.artista-mini { font-size: 14px; color: alpha(white, 0.7); }
.linha-nome-mini { font-size: 16px; }
.painel-flutuante .linha { padding: 3px 2px; }
.painel-flutuante scrollbar slider { min-width: 6px; border-radius: 999px; background: alpha(white, 0.35); }
.painel-flutuante scrollbar { background: transparent; }
.painel-flutuante .botao { padding: 6px 14px; font-size: 14px; }
window.barra { background: alpha(#040d2b, 0.94); color: white; }
/* tela dividida: a barra vira uma doca flutuante (cantos redondos, solta das bordas) que desliza por cima dos apps */
window.barra.flutua { background: transparent; }
.alca-area { background: alpha(white, 0.004); }
.alca.apagada { opacity: 0; }
.pegador { background: alpha(white, 0.004); }
.alca { transition: opacity 600ms ease; min-width: 120px; min-height: 6px; border-radius: 3px; background: alpha(white, 0.6);
        box-shadow: 0 0 6px alpha(black, 0.5); }
window.barra.flutua > box.barra { background: alpha(#050e30, 0.97); border-radius: 28px; padding: 2px 8px;
                                  border: 1px solid alpha(white, 0.08);  /* um pouco mais escura que os flutuantes */
                                  transition: transform 260ms cubic-bezier(0.2, 0.8, 0.2, 1), opacity 200ms ease; }
window.barra.flutua > box.barra.fora { transform: translateY(110px); opacity: 0;
                                       transition: transform 340ms cubic-bezier(0.45, 0, 0.75, 0.6), opacity 140ms ease 220ms; }
.barra .redondo { min-width: 50px; min-height: 50px; background: alpha(white, 0.08); }
.barra .redondo .icone { font-size: 28px; }
.barra-home { border-radius: 14px; padding: 4px 22px; min-width: 64px; background: alpha(white, 0.10); border: none;
              box-shadow: none; color: white; font-size: 15px; font-weight: 700; letter-spacing: 1px; }
.barra-vol { font-size: 15px; min-width: 52px; color: alpha(white, 0.85); }
.barra-faixa { font-size: 16px; }
.barra-relogio { font-size: 17px; font-weight: 500; }

/* hover/press: no fim e com seletor forte para vencer .barra .redondo, .redondo.grande etc. */
button { transition: background 120ms ease, filter 120ms ease, box-shadow 120ms ease; }
.tile .circulo:hover { filter: brightness(1.18); box-shadow: 0 0 0 4px alpha(white, 0.35), 0 8px 22px alpha(black, 0.4); }
.tile:active .circulo { filter: brightness(0.85); }
.circulo-icone { background: alpha(white, 0.92); }
.tile.levantado .circulo { box-shadow: 0 0 0 5px alpha(white, 0.7), 0 12px 28px alpha(black, 0.5); }
.tile.levantado { opacity: 0.9; }
.tile.levantado .circulo { transform: scale(1.08); }
.tile.apertado .circulo { filter: brightness(0.85); }
.tile.alvo .circulo { box-shadow: 0 0 0 4px #7fb0ff; }
button.ponto { min-width: 9px; min-height: 9px; padding: 0; border-radius: 999px; border: none;
               box-shadow: none; background: alpha(white, 0.35); }
button.ponto.ativo { background: white; min-width: 22px; }
button.redondo:hover, .barra button.redondo:hover { background: alpha(white, 0.24); }
button.redondo:active, .barra button.redondo:active { background: alpha(white, 0.34); }
button.redondo.grande:hover { background: #dfe8ff; }
button.redondo.grande:active { background: #b9ccff; }
button.redondo.ativo:hover { background: #4a84f0; }
button.barra-home:hover { background: alpha(white, 0.22); }
button.barra-home:active { background: alpha(white, 0.32); }
button.chip:hover { background: alpha(white, 0.2); }
button.chip.ativo:hover { background: #e6eeff; }
button.botao:active { background: alpha(white, 0.3); }
button.botao.azul:hover { background: #4a84f0; }
button.botao.vermelho:hover { background: #e4625a; }

/* retrato (720x1280) */
.relogio.retrato { font-size: 150px; }
.relogio.deitado { font-size: 112px; margin-top: -6px; }
.relogio.deitado.grande { font-size: 170px; }
.lanc .relogio.retrato { font-size: 104px; }  /* tela dividida: coluna ao lado do player */
.player-linha .redondo .icone, .player-coluna .redondo .icone { font-size: 28px; }
.data.retrato { font-size: 24px; }
.tocando-cartao { background: alpha(#06143d, 0.55); border-radius: 26px; padding: 18px 20px; }
.tocando-faixa { font-size: 24px; font-weight: 500; }
.tocando-artista { font-size: 17px; color: alpha(white, 0.75); }
.tocando-tempo { font-size: 12px; color: alpha(white, 0.65); }
.player-vol { margin-top: 6px; }
.borda-quente { background: alpha(white, 0.012); min-height: 14px; }
.player-vol .icone { font-size: 20px; color: alpha(white, 0.75); }
.player-vol .vol-bt { min-width: 40px; min-height: 40px; padding: 0; }
.player-vol .vol-bt .icone { font-size: 22px; color: white; }
.rel-card { padding: 20px 22px; }
.rel-card .rel-sep { min-width: 1px; background: alpha(white, 0.15); margin: 10px 0; }
.rel-card.em-pe .rel-sep { min-width: 0; min-height: 1px; margin: 0 10px; }
.rel-card-hora { font-size: 64px; font-weight: 200; color: white; }
.rel-card-data { font-size: 16px; font-weight: 300; color: alpha(white, 0.85); }
button.redondo.olho { background: alpha(white, 0.10); min-width: 42px; min-height: 42px; }
button.redondo.olho .icone { font-size: 22px; color: alpha(white, 0.8); }
button.redondo.olho.ativo { background: #2f6fe4; }
button.redondo.olho.ativo .icone { color: white; }
.toast { background: alpha(#0b1f5c, 0.96); color: white; border-radius: 999px; padding: 12px 22px 12px 16px;
         border: 1px solid alpha(white, 0.10); font-size: 17px; }
.toast .icone { font-size: 24px; color: #6CCBFF; }
.cam-dot { min-width: 8px; min-height: 8px; border-radius: 999px; background: alpha(white, 0.35); }
.cam-dot.ativo { min-width: 20px; background: white; }
.cam-card { padding: 12px; }
.selo-atalho { font-size: 18px; background: #18bcf2; color: white; border-radius: 999px; padding: 5px;
               border: 3px solid #163c9e; margin: -4px -4px 0 0; }
.lanc .lk-pagina { background: none; }
/* Cameras numa metade: o fundo dela cobre a metade inteira, inclusive a faixa da barrinha (sem tira de papel) */
.lanc-raiz.com-cam { background: #121a33; }
.player-linha { padding: 14px 16px; }
.player-linha .tocando-faixa { font-size: 20px; }
.player-linha .tocando-artista { font-size: 15px; }
.player-linha .redondo { min-width: 46px; min-height: 46px; }
.player-compacto { padding: 10px 12px; border-radius: 22px; background: alpha(white, 0.08); }
.player-compacto .tocando-faixa { font-size: 17px; font-weight: 600; }
.player-compacto .tocando-artista { font-size: 13px; }
.player-compacto .tocando-tempo { font-size: 11px; }
.player-compacto .redondo { min-width: 42px; min-height: 42px; }
.player-compacto .redondo .icone { font-size: 24px; }
.player-coluna { background: none; padding: 0; }
.player-coluna .tocando-faixa { font-size: 19px; }
.player-coluna .tocando-artista { font-size: 14px; }
.player-coluna .redondo { min-width: 54px; min-height: 54px; }
/* barra de tempo: fina, azul clara, bolinha so para arrastar */
scale.progresso { padding: 6px 0; min-height: 0; }
scale.progresso trough { min-height: 5px; border-radius: 999px; background: alpha(white, 0.18); }
scale.progresso highlight { min-height: 5px; border-radius: 999px; background: #6CCBFF; }
scale.progresso slider { min-width: 14px; min-height: 14px; margin: -5px; border-radius: 999px;
                         background: white; box-shadow: none; border: none; }
.barra-faixa-linha { border-bottom: 1px solid alpha(white, 0.08); padding-bottom: 6px; }

/* busca do YT Music (barra flutuante) */
window.busca-yt { background: alpha(black, 0.45); }
.busca-barra { background: alpha(#101a3a, 0.98); border-radius: 22px; padding: 6px 10px 6px 18px;
               border: 1px solid alpha(white, 0.12); }
.busca-barra entry { background: none; border: none; box-shadow: none; color: white; font-size: 20px; min-height: 44px; }
.busca-barra .icone { font-size: 26px; color: #ff5a5a; }
.busca-lista { background: alpha(#101a3a, 0.98); border-radius: 20px; padding: 8px; margin-top: 10px;
               border: 1px solid alpha(white, 0.08); }
.busca-item { border-radius: 14px; padding: 8px 12px; background: none; border: none; box-shadow: none; color: white; }
.busca-item:hover { background: alpha(white, 0.10); }
.busca-item.fila { background: #2f6fe4; }
.busca-item .icone { font-size: 26px; color: #ff5a5a; }
.busca-t { font-size: 17px; font-weight: 500; }
.busca-a { font-size: 13px; color: alpha(white, 0.6); }
.busca-dica { font-size: 13px; color: alpha(white, 0.55); padding: 4px 12px; }
window.casa-janela { background: transparent; }
.al-cartao { background: alpha(#0a1d58, 0.97); border-radius: 22px; border: 1px solid alpha(white, 0.12); }
.al-vivo { background: alpha(black, 0.55); color: white; font-size: 12px; border-radius: 999px; padding: 2px 10px; }
.al-texto { color: white; font-size: 16px; }
.al-ic { color: #8fb4ff; font-size: 24px; }
popover.menu-div > contents { background: alpha(#0a1d58, 0.97); border-radius: 22px; padding: 8px;
                              border: 1px solid alpha(white, 0.10); }
popover.menu-div .item-div { background: none; border: none; box-shadow: none; border-radius: 16px;
                             padding: 6px 14px 6px 6px; color: white; font-size: 16px; }
popover.menu-div .item-div:hover { background: alpha(white, 0.10); }
popover.menu-div .item-div .bola { min-width: 38px; min-height: 38px; border-radius: 999px;
                                   background: alpha(white, 0.12); }
popover.menu-div .item-div .bola .icone { font-size: 22px; }
popover.menu-div .item-div.perigo .bola { background: #d6453d; }
"""


# ---------------------------------------------------------------- utilidades
def icone(nome, classe=None):
    l = Gtk.Label(label=nome)
    l.add_css_class("icone")
    if classe:
        l.add_css_class(classe)
    return l


def botao_redondo(nome, cb, *classes):
    b = Gtk.Button()
    b.set_child(icone(nome))
    b.add_css_class("redondo")
    for c in classes:
        b.add_css_class(c)
    b.connect("clicked", lambda *_: cb())
    b.set_valign(Gtk.Align.CENTER)
    b.set_halign(Gtk.Align.CENTER)
    return b


def api_get():
    try:
        with urllib.request.urlopen(API + "/estado", timeout=3) as r:
            return json.loads(r.read())
    except Exception:
        return None


def api_cmd(comando, valor=""):
    def _f():
        try:
            req = urllib.request.Request(API + "/comando", data=json.dumps({"comando": comando, "valor": valor}).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(req, timeout=5).read()
        except Exception as e:
            print("api:", e, flush=True)
    threading.Thread(target=_f, daemon=True).start()


def sway(*args):
    try:
        r = subprocess.run(["swaymsg", *args], capture_output=True, text=True, timeout=4).stdout
        if os.environ.get("SWAY_LOG") or os.path.exists("/tmp/sway-log"):
            print("sway:", " ".join(args), "->", "".join(r.split())[:80], flush=True)
        return r
    except Exception:
        return ""


def sway_lote(*cmds):
    """Varios comandos numa mensagem so: o sway aplica tudo junto (a janela nao passa por posicoes no meio)."""
    return sway("; ".join(c for c in cmds if c))


# janelas sem app_id reconhecidas pelo titulo: o KDE (kwin aninhado, /usr/local/bin/kde-app) vira o app "kde-plasma"
JANELAS_POR_TITULO = ((r"^Compositor KDE Wayland", "kde-plasma"),)
# apps que rodam em outro container: antes de abrir, o gatilho dele precisa responder (senao: aviso, nada abre)
EXTERNOS = {}
NUNCA_DIVIDE = {"kde-plasma", "moonlight", "tela-do-pc"}  # alem de "Pode usar a tela dividida" desligado: nem aparece a opcao


def id_janela(n):
    """app_id da janela no sway (ou a classe X11, ou um id pelo titulo para janelas sem app_id)."""
    aid = n.get("app_id") or (n.get("window_properties") or {}).get("class")
    if aid or n.get("type") not in ("con", "floating_con") or n.get("nodes"):
        return aid
    import re
    return next((i for rx, i in JANELAS_POR_TITULO if re.search(rx, n.get("name") or "")), None)


def app_ids_abertos():
    ids = set()

    def andar(n):
        if n.get("app_id"):
            ids.add(n["app_id"])
        cls = (n.get("window_properties") or {}).get("class")
        if cls:
            ids.add(cls)
        aid = id_janela(n)
        if aid:
            ids.add(aid)
        for f in n.get("nodes", []) + n.get("floating_nodes", []):
            andar(f)
    try:
        andar(json.loads(sway("-t", "get_tree") or "{}"))
    except ValueError:
        pass
    return ids


def mascara_canto(cr, x, y, cx, cy, r):
    """Pinta de preto o quadrado do canto menos o quarto de circulo: o app parece ter borda redonda."""
    cr.save()
    cr.rectangle(x, y, r, r)
    cr.clip()
    cr.set_source_rgb(0, 0, 0)
    cr.rectangle(x, y, r, r)
    cr.arc(cx, cy, r, 0, 2 * math.pi)
    cr.set_fill_rule(1)  # cairo.FILL_RULE_EVEN_ODD
    cr.fill()
    cr.restore()


def casa_ui_mdi(nome):
    import casa_ha
    return casa_ha.mdi(nome)


def rx_casa(rx, app_id):
    import re
    return bool(re.search(rx, app_id or ""))


def limpa(container):
    c = container.get_first_child()
    while c:
        n = c.get_next_sibling()
        container.remove(c)
        c = n


# ---------------------------------------------------------------- MPRIS (reprodutores)
class Mpris:
    def __init__(self, ao_mudar):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.ao_mudar = ao_mudar
        self.escolhido = None
        self.players = {}  # nome dbus -> dict
        self.bus.signal_subscribe("org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged",
                                  "/org/freedesktop/DBus", None, Gio.DBusSignalFlags.NONE,
                                  lambda *a: GLib.timeout_add(400, self.atualiza), None)
        self.bus.signal_subscribe(None, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                                  "/org/mpris/MediaPlayer2", None, Gio.DBusSignalFlags.NONE,
                                  lambda *a: GLib.idle_add(self.atualiza), None)
        GLib.timeout_add_seconds(3, lambda: (self.atualiza(), True)[1])
        self.atualiza()

    def _nomes(self):
        try:
            r = self.bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                                   "ListNames", None, None, Gio.DBusCallFlags.NONE, 1000, None)
            return [n for n in r.unpack()[0] if n.startswith("org.mpris.MediaPlayer2.")]
        except GLib.Error:
            return []

    def _prop(self, nome, iface, prop):
        try:
            r = self.bus.call_sync(nome, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "Get",
                                   GLib.Variant("(ss)", (iface, prop)), None, Gio.DBusCallFlags.NONE, 800, None)
            return r.unpack()[0]
        except GLib.Error:
            return None

    @staticmethod
    def _nome_amigavel(dbus_nome, ident):
        if "media_player" in dbus_nome.lower() or "media player" in str(ident).lower():
            # celular por Bluetooth (mpris-proxy / AVRCP): "S23 de Jean Media Player" -> "S23 de Jean"
            nome = str(ident).replace("_", " ")
            return nome.replace("Media Player", "").strip() or "Celular"
        n = (dbus_nome + " " + str(ident)).lower()
        for chave, nome in (("shortwave", "Rádio"), ("youtube", "YT Music"), ("chromium", "YT Music"),
                            ("mpd", "Music Assistant")):
            if chave in n:
                return nome
        return ident

    # -- MPD (Music Assistant / HA): nao tem MPRIS, e lido direto pelo socket
    @staticmethod
    def _mpd(*cmds):
        import socket
        try:
            with socket.create_connection((_conexao("MPD_HOST", "127.0.0.1"), int(_conexao("MPD_PORT", "6600"))), timeout=1) as s:
                f = s.makefile("rw", encoding="utf8", newline="\n")
                f.readline()
                out = {}
                for c in cmds:
                    f.write(c + "\n"); f.flush()
                    while True:
                        l = f.readline()
                        if not l or l.startswith("OK") or l.startswith("ACK"):
                            break
                        k, _, v = l.rstrip("\n").partition(": ")
                        out.setdefault(k, v)
                return out
        except OSError:
            return None

    def _ler_mpd(self):
        d = self._mpd("status", "currentsong")
        if d is None:
            return None
        if "/announcement/" in (d.get("file") or ""):
            # anuncio do Music Assistant (resposta do assistente de voz): toca por cima, nao e reprodutor
            # (senao a regra "um reprodutor por vez" pausava o YT Music a cada resposta)
            return None
        estado = {"play": "Playing", "pause": "Paused"}.get(d.get("state"), "Stopped")
        titulo = d.get("Title") or d.get("Name") or (os.path.basename(d["file"]) if d.get("file") else "")
        if estado == "Stopped" and not titulo:
            return None  # MPD parado e vazio: nao aparece como reprodutor
        return {"nome": "Music Assistant", "estado": estado, "titulo": titulo,
                "artista": d.get("Artist") or d.get("Album") or "", "capa": "",
                "duracao": float(d.get("duration") or d.get("Time") or 0), "trackid": "", "pode_seek": True}

    def atualiza(self):
        novos = {}
        for n in self._nomes():
            md = self._prop(n, "org.mpris.MediaPlayer2.Player", "Metadata") or {}
            ident = self._prop(n, "org.mpris.MediaPlayer2", "Identity") or n.rsplit(".", 1)[-1]
            artista = md.get("xesam:artist") or []
            novos[n] = {
                "nome": self._nome_amigavel(n, ident),
                "estado": self._prop(n, "org.mpris.MediaPlayer2.Player", "PlaybackStatus") or "Stopped",
                "titulo": md.get("xesam:title") or "",
                "artista": ", ".join(artista) if isinstance(artista, list) else str(artista),
                "capa": md.get("mpris:artUrl") or "",
                "duracao": (md.get("mpris:length") or 0) / 1e6,  # s (radio ao vivo: 0)
                "trackid": md.get("mpris:trackid") or "",
                "pode_seek": bool(self._prop(n, "org.mpris.MediaPlayer2.Player", "CanSeek")),
            }
        mpd = self._ler_mpd()
        if mpd:
            novos["mpd"] = mpd

        # um reprodutor por vez: quem acabou de comecar a tocar pausa os outros
        comecou = [k for k, v in novos.items()
                   if v["estado"] == "Playing" and self.players.get(k, {}).get("estado") != "Playing"]
        if comecou and self.players:  # na 1a leitura (central recem-aberta) nao pausa ninguem
            novo = comecou[-1]
            self.escolhido = novo
            for k, v in novos.items():
                if k != novo and v["estado"] == "Playing":
                    self._comando(k, "Pause")
                    v["estado"] = "Paused"

        if novos != self.players:
            self.players = novos
            if self.escolhido not in novos:
                tocando = [k for k, v in novos.items() if v["estado"] == "Playing"]
                self.escolhido = tocando[0] if tocando else (next(iter(novos)) if novos else None)
            self.ao_mudar()
        return False

    def atual(self):
        tocando = [k for k, v in self.players.items() if v["estado"] == "Playing"]
        if self.escolhido in self.players and (self.players[self.escolhido]["estado"] == "Playing" or not tocando):
            return self.escolhido
        return tocando[0] if tocando else self.escolhido

    def _comando(self, n, metodo):
        if n == "mpd":
            st = (self.players.get("mpd") or {}).get("estado")
            cmd = {"Pause": "pause 1", "Play": "play", "Next": "next", "Previous": "previous",
                   "PlayPause": "pause 1" if st == "Playing" else "play"}.get(metodo)
            if cmd:
                self._mpd(cmd)
            return
        self.bus.call(n, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", metodo,
                      None, None, Gio.DBusCallFlags.NONE, 2000, None, None, None)

    def chama(self, metodo):
        n = self.atual()
        if n:
            self._comando(n, metodo)
            GLib.timeout_add(500, self.atualiza)

    # -- tempo de reproducao (barra de progresso do player): a posicao nao tem aviso, e lida a cada segundo
    def posicao(self, cb):
        """cb(posicao_s, duracao_s, pode_buscar) do reprodutor atual (assincrono, nao trava a tela)."""
        n = self.atual()
        p = self.players.get(n or "", {})
        if not n or not p:
            cb(0, 0, False)
            return
        if n == "mpd":
            d = self._mpd("status") or {}
            cb(float(d.get("elapsed") or 0), float(d.get("duration") or p.get("duracao") or 0), True)
            return

        def pronto(bus, res):
            try:
                pos = bus.call_finish(res).unpack()[0] / 1e6
            except GLib.Error:
                pos = 0
            cb(pos, p.get("duracao", 0), p.get("pode_seek", False))
        self.bus.call(n, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "Get",
                      GLib.Variant("(ss)", ("org.mpris.MediaPlayer2.Player", "Position")), None,
                      Gio.DBusCallFlags.NONE, 800, None, pronto)

    def busca_tempo(self, seg):
        """Vai para seg segundos da faixa atual."""
        n = self.atual()
        p = self.players.get(n or "", {})
        if not n or not p:
            return
        if n == "mpd":
            self._mpd(f"seekcur {max(0, seg):.1f}")
            return
        if p.get("trackid"):
            self.bus.call(n, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", "SetPosition",
                          GLib.Variant("(ox)", (p["trackid"], int(max(0, seg) * 1e6))), None,
                          Gio.DBusCallFlags.NONE, 2000, None, None, None)
            return

        def com_pos(pos, _d, _p):  # sem trackid: Seek e relativo a posicao atual
            self.bus.call(n, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", "Seek",
                          GLib.Variant("(x)", (int((seg - pos) * 1e6),)), None,
                          Gio.DBusCallFlags.NONE, 2000, None, None, None)
        self.posicao(com_pos)


# ---------------------------------------------------------------- painel de audio (pagina e flutuante)
def linha_aparelho(nome, sub, botoes, compacto=False):
    l = Gtk.Box(spacing=8)
    l.add_css_class("linha")
    tx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
    a = Gtk.Label(label=nome, xalign=0, ellipsize=Pango.EllipsizeMode.END)
    a.add_css_class("linha-nome-mini" if compacto else "linha-nome")
    b = Gtk.Label(label=sub, xalign=0)
    b.add_css_class("linha-sub")
    tx.append(a)
    tx.append(b)
    l.append(tx)
    for item in botoes:
        l.append(item)
    return l


def titulo_cartao(texto, **kw):
    t = Gtk.Label(label=texto, xalign=0, **kw)
    t.add_css_class("cartao-titulo")
    return t


class PainelAudio:
    """Reprodutor + volume + saida + aparelhos Bluetooth.
    compacto=False: pagina inteira (2 cartoes); compacto=True: painel flutuante do canto (estilo ChromeOS)."""

    def __init__(self, app, compacto):
        self.app, self.compacto = app, compacto
        self.assin = {}
        self.capa_url = None
        if compacto:
            self._monta_compacto()
        else:
            self._monta_pagina()

    # -- partes comuns
    def _chips(self, por_linha):
        return Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=por_linha,
                           min_children_per_line=1, column_spacing=8, row_spacing=8)

    def _volume(self):
        vol = Gtk.Box(spacing=12)
        vol.append(icone("volume_up", "topo-icone"))
        self.vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.vol.set_hexpand(True)
        self.vol.set_draw_value(False)
        self.vol.connect("value-changed", self.app._vol_mexeu)
        vol.append(self.vol)
        return vol

    def _brilho(self):
        """Brilho do monitor (DDC/CI): so aparece se a caixinha esta no HDMI e a tela aceita (ver brilho.py).
        Confere toda vez que o painel abre (a tela pode ter mudado)."""
        lin = Gtk.Box(spacing=12, visible=False)
        lin.append(icone("brightness_6", "topo-icone"))
        self.brilho = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.brilho.set_hexpand(True)
        self.brilho.set_draw_value(False)
        self._brilho_lendo = False
        self.brilho.connect("value-changed",
                            lambda e: self._brilho_lendo or __import__("ajustes_ui").brilho_limitado(self.app, e))
        lin.append(self.brilho)

        def chegou(v):
            lin.set_visible(v is not None)
            if v is not None:
                self._brilho_lendo = True
                self.brilho.set_value(v)
                self._brilho_lendo = False
        self.raiz_brilho = lin
        GLib.idle_add(lambda: (self.app.brilho_ddc().consulta(chegou), False)[1])
        self._brilho_chegou = chegou
        return lin

    def brilho_atualiza(self):
        if hasattr(self, "_brilho_chegou"):
            self.app.brilho_ddc().consulta(self._brilho_chegou)

    def _cab_aparelhos(self):
        cab = Gtk.Box(spacing=10, margin_top=4)
        cab.append(titulo_cartao("APARELHOS", hexpand=True))
        vis = Gtk.Label(label="Visível")
        vis.add_css_class("linha-sub")
        cab.append(vis)
        self.sw_visivel = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.sw_visivel.connect("state-set", lambda _s, v: self.app._chave("visivel", v))
        cab.append(self.sw_visivel)
        self.bt_procurar = Gtk.Button(label="Procurar")
        self.bt_procurar.add_css_class("botao")
        self.bt_procurar.add_css_class("azul")
        self.bt_procurar.connect("clicked", lambda *_: api_cmd("procurar"))
        cab.append(self.bt_procurar)
        return cab

    def _controles(self, *classes):
        m = lambda metodo: self.app.mpris.chama(metodo)
        ctl = Gtk.Box(spacing=18 if self.compacto else 26, halign=Gtk.Align.CENTER)
        ctl.append(botao_redondo("skip_previous", lambda: m("Previous"), *classes))
        self.bt_play = botao_redondo("play_arrow", lambda: m("PlayPause"), *(classes or ("grande",)))
        ctl.append(self.bt_play)
        ctl.append(botao_redondo("skip_next", lambda: m("Next"), *classes))
        return ctl

    # -- pagina inteira em retrato: reprodutor em cima, saida/aparelhos embaixo
    def _monta_pagina_retrato(self):
        raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=24, margin_bottom=18,
                       margin_start=22, margin_end=22)
        cima = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        cima.add_css_class("cartao")
        cima.append(titulo_cartao("REPRODUTOR"))
        self.chips = self._chips(3)
        cima.append(self.chips)
        # capa de tamanho fixo (a Gtk.Picture crescia ate ocupar a tela e espremia os aparelhos embaixo)
        self.capa = CapaFixa(260, 260, raio=16)
        cima.append(self.capa)
        self.faixa = Gtk.Label(xalign=0.5, justify=Gtk.Justification.CENTER, wrap=True, max_width_chars=30,
                               lines=2, ellipsize=Pango.EllipsizeMode.END)
        self.faixa.add_css_class("faixa")
        self.artista = Gtk.Label(xalign=0.5, ellipsize=Pango.EllipsizeMode.END)
        self.artista.add_css_class("artista")
        cima.append(self.faixa)
        cima.append(self.artista)
        cima.append(self._controles())
        raiz.append(cima)

        baixo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, vexpand=True)
        baixo.add_css_class("cartao")
        baixo.append(titulo_cartao("SAÍDA DE ÁUDIO"))
        self.saidas = self._chips(3)
        baixo.append(self.saidas)
        baixo.append(self._volume())
        baixo.append(self._cab_aparelhos())
        self.aparelhos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        rolagem = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True,
                                     vscrollbar_policy=Gtk.PolicyType.AUTOMATIC)
        rolagem.set_child(self.aparelhos)
        baixo.append(rolagem)
        raiz.append(baixo)
        self.raiz = raiz

    # -- pagina inteira (como era)
    def _monta_pagina(self):
        if RETRATO:
            return self._monta_pagina_retrato()
        raiz = Gtk.Box(spacing=22, margin_top=24, margin_bottom=20, margin_start=28, margin_end=28)
        esq = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, hexpand=True)
        esq.add_css_class("cartao")
        esq.append(titulo_cartao("REPRODUTOR"))
        self.chips = self._chips(4)
        esq.append(self.chips)
        corpo = Gtk.Box(spacing=22, vexpand=True, valign=Gtk.Align.CENTER)
        self.capa = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.COVER)
        self.capa.set_size_request(190, 190)
        self.capa.add_css_class("capa")
        corpo.append(self.capa)
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.CENTER, hexpand=True)
        self.faixa = Gtk.Label(xalign=0, wrap=True, max_width_chars=22, lines=2, ellipsize=Pango.EllipsizeMode.END)
        self.faixa.add_css_class("faixa")
        self.artista = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.artista.add_css_class("artista")
        info.append(self.faixa)
        info.append(self.artista)
        corpo.append(info)
        esq.append(corpo)
        c = self._controles()
        c.set_margin_bottom(6)
        esq.append(c)
        raiz.append(esq)

        dir_ = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, hexpand=True)
        dir_.add_css_class("cartao")
        dir_.append(titulo_cartao("SAÍDA DE ÁUDIO"))
        self.saidas = self._chips(3)
        dir_.append(self.saidas)
        dir_.append(self._volume())
        dir_.append(self._cab_aparelhos())
        self.aparelhos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, vexpand=True)
        dir_.append(self.aparelhos)
        raiz.append(dir_)
        self.raiz = raiz

    # -- painel flutuante (canto inferior direito, acima da barra)
    def _monta_compacto(self):
        # mesmo tamanho para Bluetooth, Saida e Ajustes (nao "samba" de tamanho; nao ocupa a tela toda)
        p = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, halign=Gtk.Align.END,
                    valign=Gtk.Align.END, margin_end=12, margin_bottom=12,
                    width_request=FLUT_W if RETRATO else 460, height_request=FLUT_H if RETRATO else -1)
        p.add_css_class("painel-flutuante")
        p.add_css_class("rp-painel")  # mesmo visual da Central rapida
        topo = Gtk.Box(spacing=8)
        self.titulo_flut = titulo_cartao("BLUETOOTH", hexpand=True, valign=Gtk.Align.CENTER)
        topo.append(self.titulo_flut)
        exp = botao_redondo("open_in_full", self.app.expandir, "pequeno")
        exp.set_tooltip_text("Abrir em tela cheia")
        topo.append(exp)
        topo.append(botao_redondo("close", self.app.fechar_flutuante, "pequeno"))
        p.append(topo)
        self.chips = self._chips(3)
        p.append(self.chips)

        tocando = Gtk.Box(spacing=14)
        self.capa = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.COVER)
        self.capa.set_size_request(76, 76)
        self.capa.add_css_class("capa-mini")
        tocando.append(self.capa)
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER, hexpand=True)
        self.faixa = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, max_width_chars=26)
        self.faixa.add_css_class("faixa-mini")
        self.artista = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, max_width_chars=30)
        self.artista.add_css_class("artista-mini")
        info.append(self.faixa)
        info.append(self.artista)
        tocando.append(info)
        p.append(tocando)
        ctl = self._controles("pequeno")
        p.append(ctl)
        if RETRATO:  # em pe a musica ja aparece no inicio e na barra: o painel nao repete o reprodutor
            tocando.set_visible(False)
            ctl.set_visible(False)
        self.vol_linha = self._volume()
        p.append(self.vol_linha)

        self.saida_tit = titulo_cartao("SAÍDA DE ÁUDIO", margin_top=4)
        p.append(self.saida_tit)
        self.saidas = self._chips(3)
        p.append(self.saidas)
        # modo Saida: so as saidas onde da para tocar agora, uma por linha
        self.saidas_lista = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        rol_s = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        rol_s.set_child(self.saidas_lista)
        self.saidas_rol = rol_s
        p.append(rol_s)
        self.cab_ap = self._cab_aparelhos()
        p.append(self.cab_ap)
        self.aparelhos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        rolagem = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                     vscrollbar_policy=Gtk.PolicyType.AUTOMATIC, vexpand=True)
        rolagem.set_child(self.aparelhos)
        self.ap_rol = rolagem
        p.append(rolagem)
        self.raiz = p
        self.modo("bt")

    def modo(self, m):
        """Painel flutuante: "bt" = so os aparelhos Bluetooth; "saida" = volume e onde tocar."""
        self._modo = m
        bt = m == "bt"
        self.titulo_flut.set_text("BLUETOOTH" if bt else "SAÍDA DE ÁUDIO")
        self.chips.set_visible(False)
        self.vol_linha.set_visible(not bt)
        self.saida_tit.set_visible(False)
        self.saidas.set_visible(False)
        self.saidas_rol.set_visible(not bt)
        self.cab_ap.set_visible(bt)
        self.ap_rol.set_visible(bt)

    def _saidas_linhas(self, e):
        limpa(self.saidas_lista)
        for s_ in e.get("saidas", []):
            atual = s_["id"] == e.get("saida_atual")
            if atual:
                b = Gtk.Button(label="Tocando aqui")
                b.set_sensitive(False)
            else:
                b = Gtk.Button(label="Usar")
                b.add_css_class("azul")
                b.connect("clicked", lambda _b, i=s_["id"]: api_cmd("saida", i))
            b.add_css_class("botao")
            self.saidas_lista.append(linha_aparelho(s_["nome"], "Saída atual" if atual else "Disponível", [b], True))
        if not e.get("saidas"):
            v = Gtk.Label(label="Nenhuma saída de áudio disponível.", xalign=0)
            v.add_css_class("vazio")
            self.saidas_lista.append(v)

    # -- atualizacao (so redesenha o que mudou: sem piscar)
    def _mudou(self, chave, valor):
        s = json.dumps(valor, sort_keys=True)
        if self.assin.get(chave) == s:
            return False
        self.assin[chave] = s
        return True

    def aplica(self, e):
        if e.get("volume") is not None and self._mudou("vol", e["volume"]) and not getattr(self.app, "_vol_timer", None):
            self.app._mexendo_vol = True
            self.vol.set_value(e["volume"])
            self.app._mexendo_vol = False
        if self._mudou("saidas", [e.get("saidas"), e.get("saida_atual")]):
            limpa(self.saidas)
            for s in e.get("saidas", []):
                b = Gtk.Button(label=s["nome"])
                b.add_css_class("chip")
                if s["id"] == e.get("saida_atual"):
                    b.add_css_class("ativo")
                b.connect("clicked", lambda _b, i=s["id"]: api_cmd("saida", i))
                self.saidas.append(b)
            if self.compacto:
                self._saidas_linhas(e)
        if self._mudou("aparelhos", [e.get("pareados"), e.get("proximos"), e.get("conectado"), e.get("procurando")]):
            limpa(self.aparelhos)
            conectado = (e.get("conectado") or {}).get("mac")
            for d in e.get("pareados", []):
                if d["mac"] == conectado:
                    acao = Gtk.Button(label="Desconectar")
                    acao.connect("clicked", lambda *_: api_cmd("desconectar"))
                    sub = "Conectado"
                else:
                    acao = Gtk.Button(label="Conectar")
                    acao.add_css_class("azul")
                    acao.connect("clicked", lambda _b, m=d["mac"]: api_cmd("conectar", m))
                    sub = "Pareado"
                acao.add_css_class("botao")
                esquecer = botao_redondo("delete", lambda m=d["mac"]: api_cmd("esquecer", m), "pequeno")
                self.aparelhos.append(linha_aparelho(d["nome"], sub, [acao, esquecer], self.compacto))
            for d in e.get("proximos", [])[:4 if self.compacto else 6]:
                b = Gtk.Button(label="Parear")
                b.add_css_class("botao")
                b.connect("clicked", lambda _b, m=d["mac"]: api_cmd("parear", m))
                self.aparelhos.append(linha_aparelho(d["nome"], "Por perto", [b], self.compacto))
            if not e.get("pareados") and not e.get("proximos"):
                v = Gtk.Label(label="Nenhum aparelho. Toque em Procurar ou deixe a caixinha visível.",
                              wrap=True, xalign=0)
                v.add_css_class("vazio")
                self.aparelhos.append(v)
            self.bt_procurar.set_label("Procurando…" if e.get("procurando") else "Procurar")
            self.bt_procurar.set_sensitive(not e.get("procurando"))
        v = e.get("visivel")
        self.sw_visivel.set_sensitive(v is not None)
        if v is not None and self.sw_visivel.get_active() != bool(v):
            self.app._sincronizando = True
            self.sw_visivel.set_active(bool(v))
            self.app._sincronizando = False

    def mostra_player(self, m):
        if self._mudou("players", [m.players, m.escolhido, m.atual()]):
            limpa(self.chips)
            if not m.players:
                v = Gtk.Label(label="Nenhum reprodutor aberto")
                v.add_css_class("vazio")
                self.chips.append(v)
            for nome, p in m.players.items():
                b = Gtk.Button(label=p["nome"])
                b.add_css_class("chip")
                if nome == m.atual():
                    b.add_css_class("ativo")
                b.connect("clicked", lambda _b, n=nome: self.app.escolher_player(n))
                self.chips.append(b)
        atual = m.players.get(m.atual() or "", {})
        self.faixa.set_text(atual.get("titulo") or ("Nada tocando" if not atual else atual.get("nome", "")))
        self.artista.set_text(atual.get("artista", ""))
        self.bt_play.get_child().set_text("pause" if atual.get("estado") == "Playing" else "play_arrow")
        url = atual.get("capa", "")
        if url != self.capa_url:
            self.capa_url = url
            carrega_capa(self.capa, url, lambda: self.capa_url == url)


CAPA_LADO = 120  # capa enviada para o HA/telinha: quadrada, JPEG pequeno


def capa_jpeg(dados):
    """Imagem qualquer -> JPEG CAPA_LADO x CAPA_LADO (recorte central, como ContentFit.COVER)."""
    ld = GdkPixbuf.PixbufLoader()
    ld.write(dados)
    ld.close()
    pb = ld.get_pixbuf()
    w, h = pb.get_width(), pb.get_height()
    lado = min(w, h)
    pb = pb.new_subpixbuf((w - lado) // 2, (h - lado) // 2, lado, lado)
    pb = pb.scale_simple(CAPA_LADO, CAPA_LADO, GdkPixbuf.InterpType.HYPER)  # HYPER: sem serrilhado ao reduzir muito
    if pb.get_has_alpha():  # JPEG nao tem alfa: fundo escuro
        fundo = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, CAPA_LADO, CAPA_LADO)
        fundo.fill(0x0a1d58ff)
        pb.composite(fundo, 0, 0, CAPA_LADO, CAPA_LADO, 0, 0, 1, 1, GdkPixbuf.InterpType.NEAREST, 255)
        pb = fundo
    ok, buf = pb.save_to_bufferv("jpeg", ["quality"], ["93"])
    return bytes(buf) if ok else b""



def carrega_capa(pic, url, ainda_vale):
    if not url:
        pic.set_paintable(None)
        return
    if url.startswith("file://"):
        pic.set_filename(url[7:])
        return

    def _baixa():
        try:
            with urllib.request.urlopen(url, timeout=6) as r:
                dados = r.read()
            tex = Gdk.Texture.new_from_bytes(GLib.Bytes.new(dados))
            GLib.idle_add(lambda: (ainda_vale() and pic.set_paintable(tex), False)[1])
        except Exception:
            pass
    threading.Thread(target=_baixa, daemon=True).start()


class Medidor(Gtk.Box):
    """Box que avisa quando a altura dela muda (a altura real, depois do sway redimensionar a janela)."""

    def __init__(self, ao_mudar, **kw):
        super().__init__(**kw)
        self._ao_mudar, self._h, self._w = ao_mudar, 0, 0

    def do_size_allocate(self, w, h, base):
        Gtk.Box.do_size_allocate(self, w, h, base)
        self._w = w
        if h != self._h or (not RETRATO and w != getattr(self, "_w_avisado", w)):
            self._h, self._w_avisado = h, w
            GLib.idle_add(lambda: (self._ao_mudar(h), False)[1])


class Encolhe(Gtk.Widget):
    """Encaixe adaptativo: se o conteudo nao cabe na altura que sobrou, ele e desenhado MENOR, inteiro e na
    proporcao (texto, video e botoes juntos; o toque acompanha) - nunca cortado nem por baixo de outra coisa."""

    def __init__(self, filho, ao_mudar=None, **kw):
        super().__init__(hexpand=True, vexpand=True, **kw)
        self.filho = filho
        filho.set_parent(self)
        self.escala = 1.0
        self._ao_mudar, self._h = ao_mudar, 0

    def troca(self, filho):
        if self.filho is not None:
            self.filho.unparent()
        self.filho = filho
        filho.set_parent(self)
        self.queue_resize()

    def do_measure(self, orient, for_size):
        if self.filho is None:
            return 0, 0, -1, -1
        _mn, nat, _b1, _b2 = self.filho.measure(orient, -1)
        return 0, nat, -1, -1  # pode receber menos que o minimo do conteudo: ai ele encolhe

    def do_size_allocate(self, w, h, _base):
        if self.filho is None or w <= 0 or h <= 0:
            return
        if h != self._h or w != getattr(self, "_w", w):  # tamanho real novo: quem usa (Links / Casa) recalcula
            # (deitada a barrinha muda a LARGURA da metade: antes so a altura avisava e as colunas nao mudavam)
            self._h, self._w = h, w
            if self._ao_mudar:
                GLib.idle_add(lambda: (self._ao_mudar(h), False)[1])
        gi.require_version("Gsk", "4.0")
        from gi.repository import Gsk
        s = 1.0
        for _ in range(3):  # mais estreito (no espaco do conteudo) pode pedir outra altura: converge rapido
            mw = self.filho.measure(Gtk.Orientation.HORIZONTAL, -1)[0]
            cw = max(int(w / s), mw)
            mh = self.filho.measure(Gtk.Orientation.VERTICAL, cw)[0]
            s = min(1.0, h / mh if mh > 0 else 1.0, w / mw if mw > 0 else 1.0)
        self.escala = s
        if s >= 0.999:
            self.filho.allocate(w, h, -1, None)
        else:
            cw, ch = int(w / s), int(h / s)
            self.filho.allocate(cw, ch, -1, Gsk.Transform().scale(s, s))

    def do_snapshot(self, snap):
        if self.filho is not None:
            self.snapshot_child(self.filho, snap)


class CapaFixa(Gtk.Widget):
    """Capa de tamanho FIXO: a imagem e recortada para caber (cover) com cantos redondos. (Gtk.Picture pede o
    tamanho da propria imagem e, no carrossel/troca de faixa, crescia e distorcia o layout.)"""

    def __init__(self, w, h, raio=12):
        super().__init__()
        self.w, self.h, self.raio, self.tex = w, h, raio, None
        self.set_halign(Gtk.Align.CENTER)
        self.set_valign(Gtk.Align.CENTER)

    def tamanho(self, w, h):
        if (w, h) != (self.w, self.h):
            self.w, self.h = w, h
            self.queue_resize()

    def do_measure(self, orient, _for_size):
        v = self.w if orient == Gtk.Orientation.HORIZONTAL else self.h
        return v, v, -1, -1

    def set_paintable(self, tex):
        self.tex = tex
        self.queue_draw()

    def get_paintable(self):
        return self.tex

    def set_filename(self, arq):
        try:
            self.set_paintable(Gdk.Texture.new_from_filename(arq))
        except GLib.Error:
            self.set_paintable(None)

    def do_snapshot(self, s):
        gi.require_version("Gsk", "4.0")
        gi.require_version("Graphene", "1.0")
        from gi.repository import Graphene, Gsk
        W, H = self.get_width(), self.get_height()
        r = Graphene.Rect().init(0, 0, W, H)
        rr = Gsk.RoundedRect()
        rr.init_from_rect(r, self.raio)
        s.push_rounded_clip(rr)
        cor = Gdk.RGBA()
        cor.parse("rgba(255,255,255,0.08)")
        s.append_color(cor, r)
        if self.tex:
            tw, th = self.tex.get_width(), self.tex.get_height()
            k = max(W / max(1, tw), H / max(1, th))
            dw, dh = tw * k, th * k
            s.append_texture(self.tex, Graphene.Rect().init((W - dw) / 2, (H - dh) / 2, dw, dh))
        s.pop()


def mmss(s):
    s = int(max(0, s))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


class CartaoPlayer:
    """Player da central: capa, faixa, artista, barra de tempo (arrastar = ir para aquele ponto) e
    anterior / tocar / proxima. modo "linha" = cartao do inicio; "coluna" = ao lado do relogio na tela dividida."""

    def __init__(self, central, modo="linha"):
        self.c, self.modo = central, modo
        self.url = None
        self._mexendo_ate = 0
        self._busca_job = None
        coluna = modo == "coluna"
        compacto = modo == "compacto"  # central rapida: capa menor, sem a lupa
        self.raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if coluna else Gtk.Orientation.HORIZONTAL,
                            spacing=10 if coluna else 16)
        self.raiz.add_css_class("tocando-cartao")
        self.raiz.add_css_class("player-" + modo)
        # coluna: 16:9 (capas do YT Music sao videos); linha: quadrada
        self.capa = CapaFixa(300, 169) if coluna else (CapaFixa(72, 72) if compacto else CapaFixa(96, 96))
        self.raiz.append(self.capa)
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER, hexpand=True)
        al = 0.5 if coluna else 0
        self.faixa = Gtk.Label(xalign=al, ellipsize=Pango.EllipsizeMode.END, max_width_chars=18)
        self.faixa.add_css_class("tocando-faixa")
        self.artista = Gtk.Label(xalign=al, ellipsize=Pango.EllipsizeMode.END, max_width_chars=22)
        self.artista.add_css_class("tocando-artista")
        info.append(self.faixa)
        info.append(self.artista)
        # barra de tempo: some quando nao ha duracao (radio ao vivo)
        self.tempo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0, margin_top=2)
        self.escala = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, draw_value=False, hexpand=True)
        self.escala.add_css_class("progresso")
        self.escala.set_range(0, 1)
        self.escala.connect("change-value", self._mexeu)
        self.tempo.append(self.escala)
        tempos = Gtk.Box()
        self.t_pos = Gtk.Label(xalign=0, hexpand=True)
        self.t_dur = Gtk.Label(xalign=1)
        for l in (self.t_pos, self.t_dur):
            l.add_css_class("tocando-tempo")
            tempos.append(l)
        self.tempo.append(tempos)
        self.tempo.set_visible(False)
        info.append(self.tempo)
        self.raiz.append(info)
        central._clique_tocando(self.faixa)
        central._clique_tocando(self.capa)
        bts = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.bt_busca = None
        if not coluna and not compacto:
            bts.append(botao_redondo("search", central.abre_busca))
        elif compacto:  # central de acoes: a lupa so aparece com o YouTube Music tocando
            self.bt_busca = botao_redondo("search", lambda: (central.rapida.fecha(), central.abre_busca()))
            self.bt_busca.set_visible(False)
            bts.append(self.bt_busca)
        bts.append(botao_redondo("skip_previous", lambda: central.mpris.chama("Previous")))
        self.play = botao_redondo("play_arrow", lambda: central.mpris.chama("PlayPause"))
        bts.append(self.play)
        bts.append(botao_redondo("skip_next", lambda: central.mpris.chama("Next")))
        self.raiz.append(bts)
        self.vol = None
        if coluna:  # volume embaixo dos controles (o mesmo da barra e do painel Bluetooth)
            lv = Gtk.Box(spacing=10)
            lv.add_css_class("player-vol")
            lv.append(botao_redondo("volume_down", lambda: self._vol_passo(-5), "vol-bt"))
            self.vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
            self.vol.set_valign(Gtk.Align.CENTER)
            self.vol.add_css_class("progresso")
            self.vol.set_hexpand(True)
            self.vol.set_draw_value(False)
            self.vol.set_value(central.estado.get("volume") or 0)
            self.vol.connect("value-changed", central._vol_mexeu)
            lv.append(self.vol)
            lv.append(botao_redondo("volume_up", lambda: self._vol_passo(5), "vol-bt"))
            self.raiz.append(lv)
        self._vol_ass = None

    def _vol_passo(self, d):
        self.vol.set_value(max(0, min(100, round(self.vol.get_value()) + d)))  # value-changed -> volume real

    # mesma interface do painel de audio (a central atualiza o volume de todos os "paineis")
    def aplica(self, e):
        if self.vol is not None and e.get("volume") is not None and e["volume"] != self._vol_ass \
                and not getattr(self.c, "_vol_timer", None):
            self._vol_ass = e["volume"]
            self.c._mexendo_vol = True
            self.vol.set_value(e["volume"])
            self.c._mexendo_vol = False

    def mostra_player(self, _m):
        pass

    def atualiza(self, atual):
        self.faixa.set_text(atual.get("titulo") or ("Nada tocando" if not atual else atual.get("nome", "")))
        self.artista.set_text(atual.get("artista") or atual.get("nome", ""))
        self.play.get_child().set_text("pause" if atual.get("estado") == "Playing" else "play_arrow")
        if self.bt_busca is not None:
            self.bt_busca.set_visible("youtube" in str(atual.get("nome", "")).lower() or
                                      "yt music" in str(atual.get("nome", "")).lower())
        url = atual.get("capa", "")
        if url != self.url:
            self.url = url
            carrega_capa(self.capa, url, lambda: self.url == url)

    def tempo_atual(self, pos, dur, pode):
        if dur <= 0:
            self.tempo.set_visible(False)
            return
        self.tempo.set_visible(True)
        self.escala.set_sensitive(bool(pode))
        if time.time() < self._mexendo_ate:
            return  # o dedo esta na barra: nao briga com ele
        self.escala.set_range(0, dur)
        self.escala.set_value(min(pos, dur))
        self.t_pos.set_text(mmss(pos))
        self.t_dur.set_text(mmss(dur))

    def _mexeu(self, _escala, _tipo, valor):
        self._mexendo_ate = time.time() + 1.5
        self.t_pos.set_text(mmss(valor))
        if self._busca_job:
            GLib.source_remove(self._busca_job)

        def vai():
            self._busca_job = None
            self.c.mpris.busca_tempo(valor)
            self._mexendo_ate = time.time() + 0.8  # o player demora um pouco a informar a posicao nova
            return False
        self._busca_job = GLib.timeout_add(250, vai)
        return False


class _Fixo(Gtk.Widget):
    """Caixa de tamanho fixo: o filho (ex.: video) nao faz a janela crescer para o tamanho natural dele."""

    def __init__(self, w, h, filho):
        super().__init__()
        self._w, self._h, self._f = w, h, filho
        self.set_overflow(Gtk.Overflow.HIDDEN)
        filho.set_parent(self)

    def do_measure(self, orient, _for):
        v = self._w if orient == Gtk.Orientation.HORIZONTAL else self._h
        return v, v, -1, -1

    def do_size_allocate(self, w, h, base):
        self._f.allocate(w, h, base, None)


# ---------------------------------------------------------------- app
class Central(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="br.casa.multimidia", flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.estado = {}
        self.assinaturas = {}
        self.capa_url = None

    def _vaga_mostra(self):
        """Vaga do cursor estacionado: 4x4 px transparentes no canto de cima a direita, por cima de tudo."""
        if not LS:
            return False
        w = getattr(self, "_vaga_w", None)
        if w is None:
            w = Gtk.Window(application=self, title="vaga")
            w.add_css_class("casa-janela")
            LS.init_for_window(w)
            LS.set_layer(w, LS.Layer.OVERLAY)
            LS.set_anchor(w, LS.Edge.TOP, True)
            LS.set_anchor(w, LS.Edge.RIGHT, True)
            LS.set_exclusive_zone(w, 0)
            LS.set_namespace(w, "vaga")
            area = Gtk.Box(width_request=4, height_request=4)
            area.add_css_class("pegador")  # quase transparente: recebe o ponteiro
            w.set_child(area)
            w.set_default_size(4, 4)
            self._vaga_w = w
        # remapeia: fica por cima das janelas que abriram depois dela
        w.set_visible(False)
        w.present()
        return False

    # -------------------------------------------------- toque nao deixa nada "aceso"
    def _limpa_hover(self, janela):
        """Tira o estado "ponteiro em cima" (:hover) de todos os widgets da janela."""
        tira = Gtk.StateFlags.PRELIGHT  # (o "apertado" o GTK controla: mexer nele quebrava os cliques)
        pilha = [janela.get_child()] if janela.get_child() else []
        while pilha:
            w = pilha.pop()
            st = w.get_state_flags()
            if st & tira:
                w.unset_state_flags(st & tira)
            c = w.get_first_child()
            while c is not None:
                pilha.append(c)
                c = c.get_next_sibling()

    def _limpa_hover_todas(self):
        for j in self.get_windows():
            if j.get_visible():
                self._limpa_hover(j)
        return False

    def _vigia_hover(self):
        """Botoes acesos "sozinhos": o ponteiro do mouse (Lan Mouse / Sunshine) fica parado e escondido onde
        estava; quando algo abre embaixo dele, o GTK acende aquele botao. Mouse parado ha mais de 3 s (o sway ja
        escondeu a setinha): nada fica aceso."""
        if time.monotonic() - getattr(self, "_mouse_t", 0) > 3:
            self._limpa_hover_todas()
        return True

    def _toque_sem_hover(self, janela):
        """Com o dedo o GTK marca o widget tocado como "ponteiro em cima" (:hover) e nunca recebe o "saiu". Ao
        soltar o dedo, limpa o hover de TODAS as janelas (antes so da tocada: a barra ficava acesa). O mouse de
        verdade, mexendo, continua com hover normal."""
        leg = Gtk.EventControllerLegacy()
        leg.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)

        def evento(c, ev):
            ev = ev or c.get_current_event()  # (o PyGObject as vezes entrega None aqui)
            if ev is None:
                return False
            t = ev.get_event_type()
            dev = ev.get_device()
            toque = dev is not None and dev.get_source() == Gdk.InputSource.TOUCHSCREEN
            if t == Gdk.EventType.TOUCH_BEGIN:
                self._dedo_baixo = True
            elif t in (Gdk.EventType.TOUCH_END, Gdk.EventType.TOUCH_CANCEL) or (
                    t == Gdk.EventType.BUTTON_RELEASE and toque):
                self._dedo_baixo = False
                for ms in (150, 450, 900):  # a pagina nova pode acender algo embaixo do dedo depois de abrir
                    GLib.timeout_add(ms, self._limpa_hover_todas)
            elif t == Gdk.EventType.MOTION_NOTIFY and not toque:
                # so conta como "mouse mexendo" se a posicao mudou: quando algo abre embaixo da setinha parada
                # (escondida), o sway manda um movimento sem sair do lugar - isso acendia botoes sozinho
                ok, x, y = ev.get_position()
                ant = getattr(self, "_mouse_pos", None)
                agora = time.monotonic()
                if ant and ant[0] is janela and (abs(ant[1] - x) + abs(ant[2] - y)) > 0.5 and agora - ant[3] < 1:
                    self._mouse_t = agora
                elif agora - getattr(self, "_mouse_t", 0) > 3:
                    # setinha sumida (parada ha mais de 3 s) e algo abriu embaixo dela: nao acende nada, nem por
                    # um instante (o GTK aplica o hover logo depois deste evento: limpa em seguida)
                    GLib.timeout_add(20, self._limpa_hover_todas)
                self._mouse_pos = (janela, x, y, agora)
            return False
        leg.connect("event", evento)
        janela.add_controller(leg)

    # -------------------------------------------------- montagem
    def do_activate(self):
        global RETRATO, TELA_W, TELA_H
        self.connect("window-added", lambda _a, w: self._toque_sem_hover(w))
        GLib.timeout_add(500, self._vigia_hover)
        import teclado
        self.teclado = teclado.Teclado(self)  # teclado virtual em cima de qualquer campo de texto
        RETRATO = orientacao_atual() == "retrato"
        TELA_W, TELA_H = (720, 1280) if RETRATO else (1280, 720)
        tl = tela_logica()  # Ajustes > Tela > Escala (80% = 1600x900 deitada): tudo cabe mais na tela
        if tl and (tl[1] > tl[0]) == RETRATO and min(tl) >= 600:
            TELA_W, TELA_H = tl
        tema.inicia((TELA_W, TELA_H))
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        tema.provedor(rapida_ui.CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        self.descanso = descanso.Descanso(self, LS)  # relogio grande (central rapida / sozinho sem musica)
        # Links numa metade: sem o fundo proprio. As Cameras ficam com o fundo delas (cor de destaque), igual ao app
        # em tela cheia - por cima do papel de parede o video e os botoes brigavam com o fundo
        metade = Gtk.CssProvider()
        metade.load_from_data(b".lanc .lk-pagina { background: none; }")
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), metade,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 3)
        self.win = Gtk.ApplicationWindow(application=self, title="Caixinha")
        self.win.add_css_class("principal")
        self.win.set_default_size(*((720, 1150) if RETRATO else (1280, 656)))

        self.paineis = []  # pagina Bluetooth + painel flutuante
        self.cartoes = []  # players (CartaoPlayer) do inicio e da metade do relogio
        self.overlay = Gtk.Overlay()
        # vhomogeneous=False: a altura minima da janela e a da pagina visivel (na tela dividida a central vira uma
        # metade de ~570 px; com a de todas as paginas ela nao encolhia e o sway cortava o conteudo)
        self.pilha = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=180,
                               vhomogeneous=False, hhomogeneous=False)
        # pagina da central em tela cheia (Casa / Cameras / Links): a barra oferece o botao de dividir
        self.pilha.connect("notify::visible-child-name", lambda *_: GLib.idle_add(
            lambda: (self._atualiza_bt_dividir(), False)[1]))
        self.cat = apps_central.Catalogo(self.reconstroi_grades)
        self._regista_rx()
        self.grades = []
        import sistema_ui
        self.sistema = sistema_ui.PaginaSistema(self)
        # camada da pagina toda: o app arrastado da grade do inicio passa por cima dos widgets (relogio, cards)
        self.camada_inicio = Gtk.Fixed(can_target=False)
        ini = Gtk.Overlay()
        ini.set_child(self._pagina_inicio())
        ini.add_overlay(self.camada_inicio)
        self.pilha.add_named(ini, "inicio")
        self.pilha.add_named(self._pagina_bluetooth(), "bluetooth")
        self.ajustes_conteudo = self._pagina_ajustes()
        aj = Gtk.Box()
        aj.append(self.ajustes_conteudo)
        self.ajustes_conteudo.set_hexpand(True)
        aj.add_css_class("pagina-vidro")  # so a pagina: no painel flutuante o conteudo sai dela (fundo de sempre)
        self.pilha.add_named(aj, "ajustes")
        self.casa = None
        try:  # painel Casa (Home Assistant): se falhar, o resto da central continua
            import casa_ui
            self.casa = casa_ui.PaginaCasa(self, RETRATO)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print("casa: painel desligado:", e, flush=True)
        casa_pg = Gtk.Box()  # recebe o painel Casa quando ele vai para tela cheia
        casa_pg.add_css_class("pagina-vidro")
        self.pilha.add_named(casa_pg, "casa")
        if self.casa:  # atalhos do HA no inicio: ligado = cor do botao, desligado = cinza

            def estado_ha(eid):
                st = self.casa.st(eid)
                if not st:
                    return None
                return st["state"] not in ("off", "closed", "locked", "unavailable", "unknown", "idle", "standby",
                                           "paused")
            apps_central.ESTADO_HA = estado_ha
        # apps Cameras (Frigate) e Links: paginas da central que tambem abrem numa metade da tela dividida
        frigate_cam.Cameras.carrega()
        self.pag_apps = {"cameras": frigate_cam.PaginaCameras(self), "links": links_ui.PaginaLinks(self, RETRATO),
                         "sistema": self.sistema}  # Sistema tambem roda numa metade (carrossel do relogio)
        for nome, pag in self.pag_apps.items():
            if nome in ("cameras", "links", "sistema"):  # fundo solido do tema
                pag.raiz.add_css_class("pagina-vidro")
            caixa = Gtk.Box()
            caixa.append(pag.raiz)
            self.pilha.add_named(caixa, nome)
        frigate_cam.Cameras.ouvir(self.cameras_mudaram)
        self.metades, self._alvo, self._meia, self._livre = {"cima": None, "baixo": None}, None, None, None
        self._pag_metade, self._casa_metade = None, False
        self.dividido, self._div, self._app_cheio, self._div_topo = False, 0.5, None, 0
        self._trans = None  # transicao em andamento (capa por cima da tela)
        self._foco_metade = "-"  # app que recebe o foco (teclado) ao montar a tela dividida
        self.pilha.add_named(self._pagina_lancador(), "lancador")
        import papel_ui
        self.papel = papel_ui.PaginaPapel(self)
        self.pilha.add_named(self.papel.raiz, "papel")
        self.appinfo = appinfo_ui.PaginaInfo(self)
        self.pilha.add_named(self.appinfo.raiz, "appinfo")
        import conexoes_ui
        self.conexoes = conexoes_ui.PaginaConexoes(self)
        cx = Gtk.Box()
        cx.add_css_class("pagina-vidro")
        cx.append(self.conexoes.raiz)
        self.pilha.add_named(cx, "conexoes")
        self.overlay.set_child(self.pilha)
        self.pin_box = self._janela_pin()
        self.overlay.add_overlay(self.pin_box)
        self.win.set_child(self.overlay)
        tema.aplica()
        self.win.present()

        self._barra()
        self._flutuante()
        self._casa_janela()
        self._busca_janela()
        self.rapida = rapida_ui.CentralRapida(self)
        import drawer_ui
        self.drawer = drawer_ui.Drawer(self)
        import arrasta_tela
        self.zonas = arrasta_tela.ZonasTela(self)  # arrastar um app da barra / gaveta para a tela  # gaveta de apps (botao ○ da barra fora do inicio)
        self.paineis.append(self.rapida)
        self.calendario = rapida_ui.Calendario(self)
        self.ajustes_flut = rapida_ui.AjustesFlutuante(self, self.ajustes_conteudo)
        toque = Gtk.GestureClick()
        toque.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        toque.connect("pressed", self._toque_central)
        self.win.add_controller(toque)
        self._vigia_tela_cheia()
        self._previa()
        self._divisor()
        GLib.timeout_add(1500, self._cantos_sempre)
        acao = Gio.SimpleAction.new("abrir", GLib.VariantType.new("s"))  # gdbus: org.gtk.Actions.Activate
        acao.connect("activate", lambda _a, v: {"inicio": self.inicio, "painel": self.alternar_flutuante,
                                                     "drawer": lambda: self.drawer.alterna()}.get(
            v.get_string(), lambda: self.abrir(v.get_string()))())
        self.add_action(acao)
        tela = Gio.SimpleAction.new("tela", GLib.VariantType.new("s"))  # "paisagem" | "retrato" (scripts/HA)
        tela.connect("activate", lambda _a, v: self.trocar_orientacao(v.get_string()) if v.get_string() in MODOS else None)
        self.add_action(tela)
        # testes automaticos (gravacao das transicoes): as mesmas funcoes dos botoes/menus, chamadas por gdbus
        teste = Gio.SimpleAction.new("teste", GLib.VariantType.new("s"))
        testes = {"dividir": self.bt_dividir_clicado, "inverter": self.inverter,
                  "maximizar": lambda: self.sair_divisao(self.metades.get("cima") or self.metades.get("baixo")),
                  "fechar_baixo": lambda: self.metades.get("baixo") and self._tira_da_metade(self.metades["baixo"]),
                  "apps_baixo": lambda: self._mostra_metade("baixo", "apps"),
                  "bt": self.alternar_flutuante, "casa": self.casa_alterna_flutuante,
                  "casa_tela": lambda: self.casa_alterna_tela(), "busca": self.abre_busca,
                  "rapida": lambda: self.rapida.alterna(), "calendario": lambda: self.calendario.alterna(),
                  "ajustes": lambda: self.ajustes_flut.alterna(), "lixeira": lambda: (self.lixeira_mostra(True), self.lixeira_perto(True),
                                      GLib.timeout_add(2500, lambda: (self.lixeira_mostra(False), False)[1])),
                  "desinstalar": lambda: self.desinstalar("org.kde.kate"),
                  "appinfo": lambda: self.appinfo.mostra("ytmusic"), "fecha_menu": lambda: self._esconde_suave(
                      self._menu_app_win) if hasattr(self, "_menu_app_win") else None,
                  "menu": lambda: self.barra_nova.menu_teste(), "barra_div": self._alterna_barra_div, "doca": self._barra_sobe, "inicio": self.inicio,
                  "carrossel": lambda: self.lanc_carrossel.passa(1),
                  "carrossel_toca": lambda: self.lanc_carrossel._tocou(),
                  "tocando": self.abrir_tocando, "descanso": lambda: self.descanso.abre(), "medidas_pilha": lambda: print("medidas_pilha:", [(n, self.pilha.get_child_by_name(n).measure(Gtk.Orientation.VERTICAL, 640)[0])
                                                for n in [p.get_name() for p in self.pilha.get_pages()]],
                                               [(n, self.lanc_pilha.get_child_by_name(n).measure(Gtk.Orientation.VERTICAL, 600)[0])
                                                for n in [p.get_name() for p in self.lanc_pilha.get_pages()]], flush=True),
                  "medidas_cam": lambda: print("medidas_cam: win", self.win.get_width(), self.win.get_height(),
                                             "raiz", self.pag_apps["cameras"].raiz.get_height(),
                                             "nav", self.pag_apps["cameras"].nav.compute_bounds(self.win)[1].origin.y,
                                             self.pag_apps["cameras"].nav.get_height(),
                                             "med", self.lanc_pag_med.get_height(), getattr(self.lanc_pag_med, "escala", None),
                                             "conteudo", self.lanc_conteudo.compute_bounds(self.win)[1].origin.y,
                                             self.lanc_conteudo.get_height(), "espaco", self.lanc_espaco.get_height(),
                                             "pilha_min", self.pag_apps["cameras"].raiz.measure(Gtk.Orientation.VERTICAL, 560)[:2],
                                             flush=True),
                  "medidas": lambda: print("medidas: barra", self.barra.get_width(), self.barra.get_height(),
                                         "zonas", self.zonas.win.get_width(), self.zonas.win.get_height(),
                                         "margem", LS.get_margin(self.barra, LS.Edge.BOTTOM) if LS else None,
                                         "filho", self.barra.get_child().compute_bounds(self.barra)[1].origin.y
                                         if self.barra.get_child() else None, flush=True),
                  "acorda": lambda: (self._al_fecha(True), self.descanso.fecha()), "antiburn": self._demo_antiburn, "antiburn_claro": lambda: self._demo_antiburn(False),
                  "estado": lambda: print("estado:", {k: getattr(self, k, "-") for k in (
                      "_barra_auto", "_barra_casa", "_barra_fora", "_barra_dentro", "_barra_div_fixa", "_app_cheio",
                      "dividido")}, "pilha", self.pilha.get_visible_child_name(), "alca",
                      hasattr(self, "_alca_w") and (self._alca_w.get_visible(), self._alca_w.get_mapped(),
                                                     self._alca_w.get_opacity()), flush=True),
                  "camera_aqui": lambda: self.abrir_camera((frigate_cam.prefs().get("inicio") or [None])[0]),
                  "camera_x": lambda: self.pag_apps["cameras"]._volta_relogio(),
                  "sistema_fecha": lambda: self.sistema._fechar(),
                  "sistema_inicio": lambda: self.sistema._alterna_inicio(),
                  "grupo": self.abre_grupo, "menu_div": lambda: self._menu_divisor(None),
                  "aj_cheia": lambda: self.ajustes_flut.expande(),
                  "aj_estado": lambda: print("AJ-ESTADO rapida", self.rapida.win.get_visible(),
                      self.rapida.win.get_opacity(), list(self.rapida.painel.get_css_classes()),
                      "flut", self.ajustes_flut.win.get_visible(), self.ajustes_flut.win.get_opacity(),
                      list(self.ajustes_flut.painel.get_css_classes()), getattr(self.ajustes_flut, "_sobre", None),
                      "conteudo_em", type(self.ajustes_conteudo.get_parent()).__name__,
                      self.ajustes_conteudo.get_parent() is self.ajustes_flut.caixa,
                      "pilha", self.pilha.get_visible_child_name(),
                      "larguras rp", self.rapida.painel.get_width(), getattr(self.rapida, "largura", None),
                      "aj", self.ajustes_flut.painel.get_width(), self.ajustes_flut.painel.get_size_request(),
                      "conteudo", self.ajustes_conteudo.get_width(), "caixa", self.ajustes_flut.caixa.get_width(),
                      "alturas", self.rapida.painel.get_height(), self.ajustes_flut.painel.get_height(), flush=True)}
        def roda_teste(_a, v):
            nome, _, arg = v.get_string().partition(":")
            if nome == "escolhe":  # simula o toque no seletor da tela dividida
                self._outro_escolhido(arg)
            elif nome == "aj":  # "aj:tela" = Ajustes flutuante naquela pagina; "aj:tela:vai" navega dentro
                pg, _, modo = arg.partition(":")
                if modo == "vai":
                    self.ajustes.vai(pg)
                else:  # "aj:lista:rapida" = como o toque na engrenagem da central de acoes
                    self.ajustes_flut.abre(pg or "lista", de_rapida=(modo == "rapida"))
            elif nome == "cx":  # Conexoes > detalhe, com o 1o campo em foco (teste do teclado virtual)
                self.abrir("conexoes")
                self.conexoes.abre(arg or "ha")
                GLib.timeout_add(400, lambda: (list(self.conexoes.entradas.values())[0].grab_focus(), False)[1])
            elif nome == "aj_volta":
                self.ajustes.volta()
            elif nome == "limite_demo":  # teste: a pergunta do limite de apps (sem fechar nada de verdade)
                rapida_ui.pergunta(self, "apps", "Muitos apps abertos",
                                   f"Para abrir {self._nome_app('ytmusic')}, fechar {self._nome_app('org.kde.kate')} "
                                   "(o aberto há mais tempo)?", f"Fechar {self._nome_app('org.kde.kate')}",
                                   lambda: self._aviso("(teste) nada foi fechado", 2, "info"))
            elif nome == "alerta_antiburn":  # teste: alerta de 1 min no descanso com o anti-burn-in a cada 4 s
                d = self.descanso
                d.abre()
                GLib.timeout_add(1500, lambda: (self.cartao_camera("garagem", "Carro na câmera Garagem",
                                                                    "directions_car", segundos=60), False)[1])
                n = [0]

                def anda():
                    n[0] += 1
                    if not d.visivel():
                        return False
                    d._move_relogio()
                    return n[0] < 15
                GLib.timeout_add(4000, anda)
            elif nome == "ajustes_pagina":  # abre os Ajustes flutuantes numa pagina
                self.ajustes_flut.abre(arg or "voz")
            elif nome == "pip_demo":  # teste: deteccao falsa com o alerta da camera (como se tivesse um app aberto)
                cam = arg or "garagem"
                rot, ic = ("Pessoa", "person") if getattr(self, "_demo_alt", False) else ("Carro", "directions_car")
                self._demo_alt = not getattr(self, "_demo_alt", False)
                self.alerta_camera(cam, f"{rot} na câmera {cam.capitalize()}", ic)
            elif nome == "mais_demo":  # teste: painel do "+N" com N apps (repete os do catalogo)
                b = self.barra_nova
                ids = [i for i in self.cat.apps if not self.cat.apps[i].atalho] or ["ytmusic"]
                n = int(arg or 45)
                b._sobra = [ids[k % len(ids)] for k in range(n)]
                if b.mais is None:
                    b.mais = rapida_ui.PainelMais(self, b)
                bt = b.prateleira.get_last_child() or b.prateleira.get_first_child()
                b.mais.abre(bt)
            elif nome == "medir":
                def anda(w, n=0):
                    mn, nat, *_ = w.measure(Gtk.Orientation.HORIZONTAL, -1)
                    if nat > 480 and n < 14:
                        print("medir", "  " * n, type(w).__name__, ".".join(w.get_css_classes()), mn, nat, flush=True)
                        ch = w.get_first_child()
                        while ch is not None:
                            anda(ch, n + 1)
                            ch = ch.get_next_sibling()
                anda(self.ajustes.raiz)
            elif nome == "pick":
                x, _, y = arg.partition(":")
                for w in self.get_windows():
                    if not w.get_visible():
                        continue
                    p = w.pick(float(x), float(y), Gtk.PickFlags.DEFAULT)
                    cad = []
                    while p is not None:
                        cad.append(type(p).__name__ + ("." + ".".join(p.get_css_classes()) if p.get_css_classes() else "")
                                   + f"[{len(list(p.observe_controllers()))}]")
                        p = p.get_parent()
                    print("pick", w.get_title(), " < ".join(cad), flush=True)
            elif nome == "teclado":
                self.teclado.toque = time.time()
                self.teclado.manual = True
                self.teclado.mostra(True)
            elif nome == "teclado_x":
                self.teclado.mostra(False)
            elif nome == "energia":
                self.rapida._energia()
            elif nome == "metade":  # "metade:cameras:cima" = menu do app na barra > Metade de cima
                ident, _, lado = arg.partition(":")
                self.abrir_na_metade(ident, lado)
            else:
                testes.get(nome, lambda: None)()
        teste.connect("activate", roda_teste)
        self.add_action(teste)
        # tema por gdbus / HA: "papel=Berry", "modo=noturno|colorido|auto", "matiz=160", "auto=1"
        acao_tema = Gio.SimpleAction.new("tema", GLib.VariantType.new("s"))

        def tema_cmd(_a, v):
            k, _, val = v.get_string().partition("=")
            if k == "papel":
                tema.muda(papel=val)
            elif k == "modo" and val in ("colorido", "noturno", "auto"):
                tema.muda(modo=val)
            elif k == "matiz":
                tema.muda(auto=False, matiz="cinza" if val == "cinza" else int(val))
            elif k == "auto":
                tema.muda(auto=val == "1")
            elif k == "fonte":  # fonte escura automatica em papel claro
                tema.muda(fonte_auto=val == "1")
            elif k == "foto":
                self.papel.abre_foto()
        acao_tema.connect("activate", tema_cmd)
        self.add_action(acao_tema)
        aviso = Gio.SimpleAction.new("aviso", GLib.VariantType.new("s"))  # mensagens de scripts
        aviso.connect("activate", lambda _a, v: self._aviso(v.get_string(), 6))
        self.add_action(aviso)
        self.mpris = Mpris(lambda: GLib.idle_add(self._mostra_player))
        self._mostra_player()
        GLib.timeout_add_seconds(1, self._tique)
        self._tique()
        GLib.timeout_add(1000, self._tique_tempo)
        GLib.timeout_add(1000, self._vigia_barra)
        self.pilha.connect("notify::visible-child-name", lambda *_: GLib.idle_add(self._atualiza_barra))
        GLib.timeout_add(1500, lambda: (self._recoloca_apps(), False)[1])  # nenhum app preso numa metade
        threading.Thread(target=self._sonda, daemon=True).start()
        threading.Thread(target=self._ouve_midia, daemon=True).start()
        threading.Thread(target=self._vigia_ocioso, daemon=True).start()
        threading.Thread(target=self._vigia_atividade, daemon=True).start()
        threading.Thread(target=self._vigia_lan_mouse, daemon=True).start()
        self._usb_antes = self._usb_lista()
        GLib.timeout_add_seconds(3, self._vigia_usb)
        ponte_inicia(self)  # extensao "Tocar na Caixinha" (YouTube / YT Music do PC)
        GLib.timeout_add_seconds(8, self._autostart)

    def _autostart(self):
        """Informacoes do app > "Abrir ao ligar a caixinha": abre em segundo plano (cada um no espaco dele)."""
        abertos = app_ids_abertos()
        for ident in appinfo_ui.conf().get("autostart", []):
            app = self.cat.apps.get(ident)
            interno = next((a for a in APPS if a[0] == ident), None)
            cmd = interno[4] if interno else (app.cmd if app else None)
            rx = APP_RX.get(ident)
            if not cmd or not rx or not shutil.which(cmd[0]) or any(rx_casa(rx, a) for a in abertos):
                continue
            log = open(f"/var/log/multimidia/app-{ident}.log", "ab")
            env = {k: v for k, v in os.environ.items() if k != "LD_PRELOAD"}
            subprocess.Popen(cmd, stdout=log, stderr=log, start_new_session=True, env=env)
            t0 = time.time()

            def espera(ident=ident, rx=rx, t0=t0):
                if any(rx_casa(rx, a) for a in app_ids_abertos()):
                    if self.pilha.get_visible_child_name() == "inicio" and not self.dividido:
                        sway_lote(f'[app_id="{rx}"] move to workspace {ident}', "workspace inicio")
                    return False
                return time.time() - t0 < 30
            GLib.timeout_add(500, espera)
        return False

    USB_NOMES = {"04f3:8512": "Tela touch (ELAN)", "8087:0032": "Bluetooth", "1a86:e30b": "LEDs ARGB"}

    def _usb_lista(self):
        """USBs ligados agora (sem hubs nem controladoras): {porta: nome}. O CT ve o /sys do host."""
        out = {}
        base = "/sys/bus/usb/devices"
        try:
            for d in os.listdir(base):
                p = os.path.join(base, d)
                if ":" in d or d.startswith("usb") or not os.path.exists(os.path.join(p, "idVendor")):
                    continue
                le = lambda f: open(os.path.join(p, f)).read().strip() if os.path.exists(os.path.join(p, f)) else ""
                if le("bDeviceClass") == "09":
                    continue  # hub
                vid = f"{le('idVendor')}:{le('idProduct')}"
                out[d] = self.USB_NOMES.get(vid) or le("product") or f"Dispositivo USB {vid}"
        except OSError:
            pass
        return out

    def _vigia_usb(self):
        """A cada 3 s: USB que sumiu / voltou vira aviso (no CT nao chegam os eventos do udev)."""
        agora = self._usb_lista()
        antes = getattr(self, "_usb_antes", agora)
        caiu = self.__dict__.setdefault("_usb_caiu", {})  # porta -> quando sumiu
        msgs = []
        for porta, nome in antes.items():
            if porta not in agora:
                print(f"usb desconectado: {porta} {nome}", flush=True)
                caiu[porta] = time.time()
                msgs.append((f"USB desconectado: {nome}", 6, "usb_off"))
        for porta, nome in agora.items():
            if porta not in antes:
                print(f"usb conectado: {porta} {nome}", flush=True)
                volta = time.time() - caiu.pop(porta, 0) < 20  # caiu e voltou logo: um aviso so, "reconectado"
                msgs.append((f"USB {'reconectado' if volta else 'conectado'}: {nome}", 4, "usb"))
        if len(msgs) > 1:  # varios de uma vez: uma pilula so
            msgs = [(f"{len(msgs)} mudanças nos USBs: " + ", ".join(m[0].split(": ", 1)[1] for m in msgs), 6, "usb")]
        for m in msgs:
            self._aviso(*m)
        self._usb_antes = agora
        return True

    def _vigia_lan_mouse(self):
        """Log do Lan Mouse: o PC parou de responder -> aviso; voltou -> aviso (so depois de ter caido)."""
        caiu = False
        while True:
            try:
                p = subprocess.Popen(["journalctl", "-u", "lan-mouse-caixinha", "-f", "-n", "0", "-o", "cat"],
                                     stdout=subprocess.PIPE, text=True)
                for linha in p.stdout:
                    if "did not respond, closing connection" in linha or "connection closed" in linha:
                        if not caiu:
                            caiu = True
                            print("lan mouse: desconectado", flush=True)
                            GLib.idle_add(lambda: (self._aviso("Lan Mouse desconectado do PC", 6, "mouse"), False)[1])
                    elif caiu and ("acknowledged the connection" in linha or "entered this device" in linha):
                        caiu = False
                        print("lan mouse: conectado", flush=True)
                        GLib.idle_add(lambda: (self._aviso("Lan Mouse conectado", 3, "mouse"), False)[1])
            except Exception as e:
                print("vigia lan mouse:", e, flush=True)
            time.sleep(5)

    def _vigia_atividade(self):
        """Qualquer mexida no sway (toque, mouse do Lan Mouse / Sunshine, teclado) conta como "em uso" para o modo
        descanso. O Lan Mouse mexe pelo proprio sway (nao cria /dev/input): so o aviso de ocioso do sway ve ele.
        swayidle: 'idle' depois de 2 s sem nada; 'ativo' assim que algo mexe."""
        while True:
            try:
                pr = subprocess.Popen(["swayidle", "timeout", "2", "echo idle", "resume", "echo ativo"],
                                      stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
                self._em_uso = True

                def marca():  # enquanto esta em uso, a hora vai andando
                    while pr.poll() is None:
                        if self._em_uso:
                            self._ultimo_toque = time.time()
                        time.sleep(1)
                threading.Thread(target=marca, daemon=True).start()
                for linha in pr.stdout:
                    linha = linha.strip()
                    if linha == "idle":
                        self._em_uso = False
                        self._ultimo_toque = time.time() - 2
                    elif linha == "ativo":
                        self._em_uso = True
                        self._ultimo_toque = time.time()
                pr.wait()
            except Exception as e:
                print("atividade:", e, flush=True)
            time.sleep(5)

    def _vigia_ocioso(self):
        """Moonlight nao avisa quando o mouse sai da janela: o cursor fica parado em cima do app e o
        YT Music nunca esconde os controles do video. 3 s sem toque/mouse: o cursor vai para o canto da
        barra (o app recebe a saida do ponteiro, como num PC)."""
        import glob
        import select
        fds, ultimo, estacionado, varre = {}, time.time(), True, 0
        while True:
            try:
                if time.time() - varre > 10:  # o Moonlight cria os dispositivos ao conectar
                    varre = time.time()
                    for d in glob.glob("/dev/input/event*"):
                        if d not in fds:
                            try:
                                fds[d] = os.open(d, os.O_RDONLY | os.O_NONBLOCK)
                            except OSError:
                                pass
                prontos = select.select(list(fds.values()), [], [], 1)[0] if fds else time.sleep(1) or []
                for fd in prontos:
                    try:
                        dados = os.read(fd, 4096)
                        if dados:
                            ultimo, estacionado = time.time(), False
                            self._ultimo_toque = ultimo  # modo descanso: so abre sozinho sem toque
                            self._estacionado = False
                            # botao do mouse / dedo (o Moonlight manda o toque como mouse): marca a hora - a borda
                            # da barra ignora arrastos e o dedo que acabou de soltar ali embaixo
                            for k in range(0, len(dados) - 23, 24):
                                tipo, cod, val = struct.unpack_from("HHi", dados, k + 16)
                                if tipo == 1 and (0x110 <= cod <= 0x117 or cod == 0x14a):
                                    self._botao_em = time.time()
                                    self._botao_apertado = val != 0
                    except OSError:  # dispositivo sumiu (Moonlight desconectou)
                        for d, f in list(fds.items()):
                            if f == fd:
                                os.close(f)
                                del fds[d]
                if not estacionado and time.time() - ultimo > 3:
                    estacionado = True
                    self._estacionou_em = time.time()  # a borda da barra automatica ignora este movimento
                    self._estacionado = True  # mouse parado (a setinha sumiu): nao segura a barra nem a faz subir
                    # (antes a setinha era levada para um canto - tirado: ela so some, fica onde estava)
            except Exception as e:
                print("ocioso:", e, flush=True)
                time.sleep(5)

    # -------------------------------------------------- inicio
    def _tile(self, ident, nome, ic, cor):
        b = Gtk.Button()
        b.add_css_class("tile")
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        circ = Gtk.Box(halign=Gtk.Align.CENTER)
        circ.add_css_class("circulo")
        prov = Gtk.CssProvider()
        prov.load_from_data(f"box {{ background: {cor}; }}".encode())
        circ.get_style_context().add_provider(prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        l = icone(ic)
        l.set_hexpand(True)
        circ.append(l)
        caixa.append(circ)
        n = Gtk.Label(label=nome)
        n.add_css_class("tile-nome")
        caixa.append(n)
        b.set_child(caixa)
        b.connect("clicked", lambda _b, i=ident: self.abrir(i))
        return b

    def _pagina_inicio_retrato(self):
        raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        topo = Gtk.Box(spacing=22, margin_top=22, margin_end=30, halign=Gtk.Align.END)
        self.topo_bt = icone("bluetooth_disabled", "topo-icone")
        self.topo_wifi = icone("speaker", "topo-icone")
        topo.append(self.topo_bt)
        topo.append(self.topo_wifi)
        raiz.append(topo)

        self.relogio = Gtk.Label(xalign=0.5, margin_top=30)
        self.relogio.add_css_class("relogio")
        self.relogio.add_css_class("retrato")
        self.data = Gtk.Label(xalign=0.5)
        self.data.add_css_class("data")
        self.data.add_css_class("retrato")
        raiz.append(self.relogio)
        raiz.append(self.data)

        # tocando agora (aproveita a altura da tela em pe): com anterior/proxima e a barra de tempo, a 1a linha
        # da barra de baixo (faixa + controles) some no inicio
        self.ini_player = CartaoPlayer(self, "linha")
        self.ini_player.raiz.set_margin_start(30)
        self.ini_player.raiz.set_margin_end(30)
        self.ini_player.raiz.set_margin_top(36)
        self.cartoes.append(self.ini_player)
        raiz.append(self.ini_player.raiz)
        # cameras marcadas "No inicio" (app Cameras): card abaixo do player, deslizar troca de camera
        self.card_cams = frigate_cam.CardCameras(self)
        self.card_cams.raiz.set_margin_start(30)
        self.card_cams.raiz.set_margin_end(30)
        self.card_cams.raiz.set_margin_top(14)
        # card "Servidor" (app Sistema): desliza ao lado do card das cameras
        import sistema_ui
        self.card_servidor = sistema_ui.CardServidor(self, self.sistema)
        self.card_servidor.raiz.set_margin_start(30)
        self.card_servidor.raiz.set_margin_end(30)
        self.card_servidor.raiz.set_margin_top(14)
        self.card_pilha = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=220)
        self.card_pilha.add_named(self.card_cams.raiz, "cams")
        self.card_pilha.add_named(self.card_servidor.raiz, "servidor")
        self.card_pilha.set_visible_child_name("cams" if self.card_cams.raiz.get_visible() else "servidor")
        self.card_servidor.pontos(len(self.card_cams.lista()) + 1 if self.card_cams.raiz.get_visible() else 1,
                                  len(self.card_cams.lista()))
        raiz.append(self.card_pilha)
        GLib.idle_add(lambda: (self.servidor_mudou(), False)[1])  # card do Servidor ligado / desligado no app

        # escala reduzida (90% / 80%) deixa a tela mais alta: uma linha a mais de apps e a grade no meio do espaco
        # livre (antes ficava colada na barra, com um buraco enorme em cima)
        alta = TELA_H > 1360  # 90% (800x1422) e 80% (900x1600)
        g = apps_central.GradeApps(self, self.cat, cols=4 if TELA_W > 760 else 3, linhas=3 if alta else 2,
                                   largura=TELA_W)
        self.grade_inicio = g
        self.grades.append(g)
        grade = g.raiz
        grade.set_valign(Gtk.Align.CENTER if alta else Gtk.Align.END)
        grade.set_vexpand(True)
        grade.set_margin_bottom(26)
        raiz.append(grade)
        # a barra virou doca (flutua por cima, sem reservar espaco): no inicio ela fica sempre a mostra, entao o
        # conteudo deixa o lugar dela livre aqui embaixo (altura real da doca - _barra_layout)
        self.ini_espaco = Gtk.Box(height_request=74)
        raiz.append(self.ini_espaco)
        return raiz

    def _pagina_inicio_paisagem(self):
        """Inicio deitado (16:9): coluna da esquerda com relogio, data, player e o card das cameras/servidor;
        a direita so os apps."""
        raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        topo = Gtk.Box(spacing=22, margin_top=18, margin_end=30, halign=Gtk.Align.END)
        self.topo_bt = icone("bluetooth_disabled", "topo-icone")
        self.topo_wifi = icone("speaker", "topo-icone")
        topo.append(self.topo_bt)
        topo.append(self.topo_wifi)
        raiz.append(topo)
        corpo = Gtk.Box(spacing=36, margin_start=40, margin_end=40, vexpand=True, homogeneous=True)
        raiz.append(corpo)
        self.ini_corpo = corpo

        esq = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, valign=Gtk.Align.START)
        self.ini_esq = esq
        self.relogio = Gtk.Label(xalign=0.5)
        self.relogio.add_css_class("relogio")
        self.relogio.add_css_class("deitado")
        self.data = Gtk.Label(xalign=0.5)
        self.data.add_css_class("data")
        self.data.add_css_class("retrato")
        esq.append(self.relogio)
        esq.append(self.data)
        self.ini_player = CartaoPlayer(self, "linha")
        self.ini_player.raiz.set_margin_top(10)
        self.cartoes.append(self.ini_player)
        esq.append(self.ini_player.raiz)
        self.card_cams = frigate_cam.CardCameras(self)
        import sistema_ui
        self.card_servidor = sistema_ui.CardServidor(self, self.sistema)
        self.card_pilha = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=220)
        self.card_pilha.add_named(self.card_cams.raiz, "cams")
        self.card_pilha.add_named(self.card_servidor.raiz, "servidor")
        self.card_pilha.set_visible_child_name("cams" if self.card_cams.raiz.get_visible() else "servidor")
        self.card_servidor.pontos(len(self.card_cams.lista()) + 1 if self.card_cams.raiz.get_visible() else 1,
                                  len(self.card_cams.lista()))
        esq.append(self.card_pilha)
        GLib.idle_add(lambda: (self.servidor_mudou(), False)[1])
        corpo.append(esq)

        dir_ = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        self.ini_dir = dir_
        # largura = a da coluna da direita (cresce com a escala 90% / 80%)
        g = apps_central.GradeApps(self, self.cat, cols=3, linhas=2, largura=max(570, (TELA_W - 80 - 36) // 2))
        self.grade_inicio = g
        self.grades.append(g)
        dir_.append(g.raiz)
        corpo.append(dir_)
        self.ini_espaco = Gtk.Box(height_request=86)  # lugar da doca (com folga: nada encosta nela)
        raiz.append(self.ini_espaco)
        GLib.idle_add(lambda: (self.aplica_inicio_widgets(), False)[1])
        return raiz

    def _pagina_inicio(self):
        if RETRATO:
            return self._pagina_inicio_retrato()
        return self._pagina_inicio_paisagem()

    def _pagina_inicio_antiga(self):
        raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        topo = Gtk.Box(spacing=22, margin_top=22, margin_end=34, halign=Gtk.Align.END)
        self.topo_bt = icone("bluetooth_disabled", "topo-icone")
        self.topo_wifi = icone("speaker", "topo-icone")
        topo.append(self.topo_bt)
        topo.append(self.topo_wifi)
        raiz.append(topo)

        meio = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, vexpand=True, valign=Gtk.Align.START,
                       halign=Gtk.Align.START, margin_start=80, margin_top=6)
        self.relogio = Gtk.Label(xalign=0.5)
        self.relogio.add_css_class("relogio")
        self.data = Gtk.Label(xalign=0.5)  # centralizada sob o relogio
        self.data.add_css_class("data")
        meio.append(self.relogio)
        meio.append(self.data)
        raiz.append(meio)

        g = apps_central.GradeApps(self, self.cat, cols=5, linhas=1, largura=1280)
        self.grades.append(g)
        g.raiz.set_margin_bottom(30)
        raiz.append(g.raiz)
        return raiz

    # -------------------------------------------------- bluetooth / reprodutor
    def _pagina_bluetooth(self):
        self.painel_pagina = PainelAudio(self, compacto=False)
        self.paineis.append(self.painel_pagina)
        pg = Gtk.Box(hexpand=True, vexpand=True, orientation=Gtk.Orientation.VERTICAL)  # o vidro: pagina inteira
        pg.add_css_class("pagina-vidro")
        c = Gtk.Box(spacing=14, margin_top=22, margin_start=22, margin_end=22)
        c.append(botao_redondo("arrow_back", self.volta_de_sub, "pequeno"))
        t = Gtk.Label(label="Bluetooth", xalign=0, hexpand=True)
        t.add_css_class("cx-titulo")
        c.append(t)
        pg.append(c)
        self.painel_pagina.raiz.set_hexpand(True)
        self.painel_pagina.raiz.set_vexpand(True)
        pg.append(self.painel_pagina.raiz)
        return pg

    def _linha_aparelho(self, nome, sub, botoes):
        return linha_aparelho(nome, sub, botoes)

    # -------------------------------------------------- painel flutuante (estilo ChromeOS)
    def _flutuante(self):
        self.flut = Gtk.Window(application=self, title="painel")
        self.flut.add_css_class("flutuante")
        if LS:
            LS.init_for_window(self.flut)
            LS.set_layer(self.flut, LS.Layer.OVERLAY)
            for borda in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
                LS.set_anchor(self.flut, borda, True)
            LS.set_exclusive_zone(self.flut, 0)  # fica acima dos apps, sem cobrir a barra
            LS.set_keyboard_mode(self.flut, LS.KeyboardMode.ON_DEMAND)
            LS.set_namespace(self.flut, "painel")
            borda_mouse.libera(self.flut)
        sobre = Gtk.Overlay()
        fundo = Gtk.Box(hexpand=True, vexpand=True)  # toque fora do painel fecha
        self.liga_fora(fundo, self.fechar_flutuante)
        sobre.set_child(fundo)
        self.painel_flut = PainelAudio(self, compacto=True)
        self.paineis.append(self.painel_flut)
        sobre.add_overlay(self.painel_flut.raiz)
        self.flut.set_child(sobre)
        self.flut.set_visible(False)
        self.flut._acima_da_barra = True

    # ---- paineis flutuantes entram e saem com fade curto (relogio de quadros), em vez de surgir/sumir de repente
    FADE_PAINEL = 0.13

    def _fade_janela(self, w, entra, fim=None):
        t0 = {}
        de, ate = (0.0, 1.0) if entra else (w.get_opacity(), 0.0)
        w._fade = getattr(w, "_fade", 0) + 1
        meu = w._fade
        if entra:
            w.set_opacity(0)
            w.present()

        def passo(_w, clock):
            if w._fade != meu:  # outra animacao comecou nesta janela
                return False
            agora = clock.get_frame_time() / 1e6
            t0.setdefault("t", agora)
            p = min(1.0, (agora - t0["t"]) / self.FADE_PAINEL)
            e = 1 - (1 - p) ** 3
            w.set_opacity(de + (ate - de) * e)
            if p >= 1:
                if not entra:
                    w.set_visible(False)
                    w.set_opacity(1)
                if fim:
                    fim()
                return False
            return True
        w.add_tick_callback(passo)

        def garante():  # o compositor pode parar de mandar quadros: a barra ficava meio transparente
            if w._fade == meu:
                w._fade += 1
                if entra:
                    w.set_opacity(1)
                else:
                    w.set_visible(False)
                    w.set_opacity(1)
                if fim:
                    fim()
            return False
        GLib.timeout_add(int(self.FADE_PAINEL * 1000) + 120, garante)

    def _mostra_suave(self, w, instante=False):
        if LS and getattr(w, "_acima_da_barra", False):
            # paineis da barra: com a doca (barra flutuante, sem espaco reservado) abrem logo acima dela;
            # a faixa da doca fica livre para tocar nela
            doca = self._barra_auto and self.barra.get_visible()
            m = 0
            if doca:  # logo acima da doca visivel (a janela dela e mais alta que a pilula): ~8 px de folga
                m = getattr(self, "_doca_m", 68)
                ch = self.barra.get_child()
                h = self.barra.get_height()
                if ch is not None and h > 0 and 0 <= ch.get_allocation().y < h:
                    # posicao sem a animacao (translate_coordinates contaria o deslize); doca escondida: a ultima
                    m = self._doca_m = max(0, int(h - ch.get_allocation().y - 4))
            LS.set_margin(w, LS.Edge.BOTTOM, m)
        w._saindo = False
        if instante:  # troca de painel no mesmo lugar (central <-> ajustes): aparece ja inteiro, sem fade
            w._fade = getattr(w, "_fade", 0) + 1
            w.set_opacity(1)
            w.present()
            return
        self._fade_janela(w, True)

    def _esconde_ja(self, w):
        """Some na hora (sem fade): o painel que entrou no lugar dele ja esta por cima."""
        w._fade = getattr(w, "_fade", 0) + 1
        w._saindo = False
        w.set_visible(False)
        w.set_opacity(1)

    def _esconde_suave(self, w, fim=None):
        if not w.get_visible():
            if fim:
                fim()
            return
        w._saindo = True  # fechando (o fade ainda deixa a janela visivel)
        self._fade_janela(w, False, fim)

    def alternar_flutuante(self, modo="bt"):
        if self.flut.get_visible() and getattr(self.painel_flut, "_modo", "bt") == modo:
            self.fechar_flutuante()
        else:
            self.painel_flut.modo(modo)
            self.assinaturas.clear()  # redesenha com o estado atual
            self._aplica(self.estado or {})
            self._mostra_player()
            rapida_ui.fecha_tudo(self)
            self._mostra_suave(self.flut)

    def fechar_flutuante(self):
        self._esconde_suave(self.flut)

    def expandir(self):
        self.fechar_flutuante()
        self.abrir("bluetooth")

    # -------------------------------------------------- painel Casa flutuante (como o do Bluetooth)
    def _janela_overlay(self, nome, classe):
        w = Gtk.Window(application=self, title=nome)
        w.add_css_class(classe)
        if LS:
            LS.init_for_window(w)
            LS.set_layer(w, LS.Layer.OVERLAY)
            for borda in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
                LS.set_anchor(w, borda, True)
            LS.set_exclusive_zone(w, 0)
            LS.set_keyboard_mode(w, LS.KeyboardMode.ON_DEMAND)
            LS.set_namespace(w, nome)
            if nome not in borda_mouse.PROPRIA:
                borda_mouse.libera(w)  # o mouse do Lan Mouse consegue voltar para o PC
        w.set_visible(False)
        return w

    def _casa_janela(self):
        self.casa_win = self._janela_overlay("casa", "casa-janela")
        sobre = Gtk.Overlay()
        fundo = Gtk.Box(hexpand=True, vexpand=True)
        clique = Gtk.GestureClick()
        clique.connect("released", lambda *_: self.casa_fecha())
        fundo.add_controller(clique)
        sobre.set_child(fundo)
        if RETRATO:
            self.casa_caixa = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin_bottom=10,
                                      width_request=700, height_request=1000)
        else:  # deitada: painel estreito no canto, acima da doca (como os outros flutuantes), nao a tela toda
            self.casa_caixa = Gtk.Box()
        self.casa_caixa.add_css_class("casa-flutuante")
        if RETRATO:
            sobre.add_overlay(self.casa_caixa)
        else:  # tamanho fixo: a grade do Casa pede a largura toda e o painel crescia ate a tela inteira
            caixa = _Fixo(620, 560, self.casa_caixa)
            caixa.set_halign(Gtk.Align.END)
            caixa.set_valign(Gtk.Align.END)
            caixa.set_margin_end(12)
            caixa.set_margin_bottom(92)
            sobre.add_overlay(caixa)
        self.casa_win.set_child(sobre)
        self.casa_cheia = False
        if self.casa:
            self.casa_caixa.append(self.casa.raiz)

    def casa_abre(self):
        """Atalho Casa do inicio: abre direto em tela cheia."""
        if not self.casa:
            self._aviso("O painel Casa não abriu (veja /var/log/multimidia/ui.log)", 3, "error_outline")
            return
        self._casa_volta()
        if self.dividido or any(self.metades.values()):
            self._recoloca_apps()  # nada de app de metade flutuando por cima do Casa
        self._app_cheio = None
        self._atualiza_bt_dividir()
        if not self.casa_cheia:
            self._casa_para_tela_cheia()
        self.pilha.set_visible_child_name("casa")
        sway("workspace", "inicio")

    def casa_alterna_flutuante(self):
        """Botao Casa da barra (ao lado do Bluetooth): abre/fecha o painel flutuante."""
        if not self.casa:
            self._aviso("O painel Casa não abriu (veja /var/log/multimidia/ui.log)", 3, "error_outline")
            return
        if getattr(self, "_casa_metade", False):
            return  # o Casa ja esta na tela, numa metade
        if self.casa_cheia:
            self._casa_para_flutuante()
            self._mostra_suave(self.casa_win)
        elif self.casa_win.get_visible():
            self.casa.fecha_popup()
            self._esconde_suave(self.casa_win)
        else:
            self.fechar_flutuante()
            self._mostra_suave(self.casa_win)

    def casa_fecha(self):
        if not self.casa:
            return
        if getattr(self, "_casa_metade", False):
            self._fecha_pagina_metade()
            return
        self.casa.fecha_popup()
        if self.casa_cheia:
            self._casa_para_flutuante()
            self.pilha.set_visible_child_name("inicio")
            sway("workspace", "inicio")
        self._esconde_suave(self.casa_win)

    def casa_alterna_tela(self):
        """Botao de tela cheia do proprio painel."""
        if getattr(self, "_casa_metade", False):
            self.sair_divisao("casa")
            return
        if self.casa_cheia:
            self._casa_para_flutuante()
            if self.pilha.get_visible_child_name() == "casa":
                self.pilha.set_visible_child_name("inicio")
            self._mostra_suave(self.casa_win)
            return

        def vai():
            # a tela dividida acaba antes: os apps das metades flutuam no "inicio" e ficariam por cima do Casa
            if self.dividido or any(self.metades.values()):
                self._recoloca_apps()
            self._app_cheio = None
            self._atualiza_bt_dividir()
            self._casa_para_tela_cheia()
            self.pilha.set_visible_child_name("casa")
            sway("workspace", "inicio")
        # sempre por baixo de uma capa: antes, entre o painel flutuante sumir e a tela cheia aparecer, a tela inicial
        # piscava por ~3 quadros (crossfade nitido; com a tela dividida, a capa desfocada de sempre)
        if hasattr(self, "prev_win") and not getattr(self, "_trans", None):
            u = self._util()
            q = [(self._cheia(u), self._cheia(u))]
            div = self.dividido or any(self.metades.values())
            self._transicao(q, q, vai, nitida=not div, espera=0.12)
        else:
            vai()

    def _casa_para_tela_cheia(self):
        raiz = self.casa.raiz
        self.casa_caixa.remove(raiz)
        self.pilha.get_child_by_name("casa").append(raiz)
        raiz.set_hexpand(True)
        self.casa_win.set_visible(False)
        self.fechar_flutuante()
        self.casa_cheia = True
        self.casa.bt_tela.get_child().set_text(casa_ui_mdi("fullscreen-exit"))
        # a barra de baixo continua (o usuario nao quer o Casa "tela cheia de verdade", sem barra)
        self.casa.modo_tela_cheia(True)
        self.casa.desenha()

    def _casa_para_flutuante(self):
        raiz = self.casa.raiz
        self.pilha.get_child_by_name("casa").remove(raiz)
        self.casa_caixa.append(raiz)
        self.casa_cheia = False
        self.casa.bt_tela.get_child().set_text(casa_ui_mdi("fullscreen"))
        self.casa.modo_tela_cheia(False)
        self.casa.desenha()
        self._atualiza_barra()

    # -------------------------------------------------- busca do YT Music (barra flutuante, como a telinha)
    def _busca_janela(self):
        self.busca_win = self._janela_overlay("busca", "busca-yt")
        sobre = Gtk.Overlay()
        fundo = Gtk.Box(hexpand=True, vexpand=True)
        clique = Gtk.GestureClick()
        clique.connect("released", lambda *_: self.fecha_busca())
        fundo.add_controller(clique)
        sobre.set_child(fundo)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, valign=Gtk.Align.START,
                      margin_top=90 if RETRATO else 60, width_request=660 if RETRATO else 760)
        barra = Gtk.Box(spacing=12)
        barra.add_css_class("busca-barra")
        barra.append(icone("smart_display"))
        self.busca_entry = Gtk.Entry(hexpand=True, placeholder_text="Buscar música ou artista no YT Music")
        self.busca_entry.connect("activate", lambda *_: self._busca_faz())
        teclas = Gtk.EventControllerKey()
        teclas.connect("key-pressed", lambda _c, kv, *_: (self.fecha_busca(), True)[1] if kv == Gdk.KEY_Escape else False)
        self.busca_entry.add_controller(teclas)
        barra.append(self.busca_entry)
        barra.append(botao_redondo("search", self._busca_faz, "pequeno"))
        col.append(barra)
        self.busca_lista = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.busca_lista.add_css_class("busca-lista")
        self.busca_lista.set_visible(False)
        col.append(self.busca_lista)
        sobre.add_overlay(col)
        self.busca_win.set_child(sobre)

    def abre_busca(self):
        self.fechar_flutuante()
        if LS:
            LS.set_keyboard_mode(self.busca_win, LS.KeyboardMode.EXCLUSIVE)  # o teclado vai direto para a busca
        self.busca_entry.set_text("")
        limpa(self.busca_lista)
        self.busca_lista.set_visible(False)
        self._mostra_suave(self.busca_win)
        self.busca_entry.grab_focus()

    def fecha_busca(self):
        if LS:
            LS.set_keyboard_mode(self.busca_win, LS.KeyboardMode.ON_DEMAND)
        self._esconde_suave(self.busca_win)

    def _busca_dica(self, texto):
        limpa(self.busca_lista)
        l = Gtk.Label(label=texto, xalign=0, wrap=True)
        l.add_css_class("busca-dica")
        self.busca_lista.append(l)
        self.busca_lista.set_visible(True)

    def _busca_faz(self):
        q = self.busca_entry.get_text().strip()[:80]
        if not q:
            return
        self._busca_dica("Buscando no YT Music…")

        def _f():
            try:
                itens = ytm_itens(ytm("POST", "/api/v1/search", {"query": q}))
                GLib.idle_add(self._busca_mostra, itens)
            except Exception as e:
                print("ytmusic: busca:", e, flush=True)
                GLib.idle_add(self._busca_dica, "O YT Music não respondeu. Abra o YT Music uma vez e tente de novo.")
        threading.Thread(target=_f, daemon=True).start()

    def _busca_mostra(self, itens):
        limpa(self.busca_lista)
        if not itens:
            self._busca_dica("Nada encontrado.")
            return False
        d = Gtk.Label(label="Toque para tocar agora · segure para pôr na fila", xalign=0)
        d.add_css_class("busca-dica")
        self.busca_lista.append(d)
        for it in itens:
            b = Gtk.Button()
            b.add_css_class("busca-item")
            linha = Gtk.Box(spacing=12)
            linha.append(icone("music_note" if it["m"] else "smart_display"))
            tx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
            t = Gtk.Label(label=it["t"], xalign=0, ellipsize=Pango.EllipsizeMode.END)
            t.add_css_class("busca-t")
            a = Gtk.Label(label=it["a"], xalign=0, ellipsize=Pango.EllipsizeMode.END)
            a.add_css_class("busca-a")
            tx.append(t)
            tx.append(a)
            linha.append(tx)
            b.set_child(linha)
            b.connect("clicked", lambda _b, v=it["id"]: self._busca_toca(v, True))
            seg = Gtk.GestureLongPress()
            seg.connect("pressed", lambda g, x, y, v=it["id"], bb=b, aa=a: (
                g.set_state(Gtk.EventSequenceState.CLAIMED), self._busca_toca(v, False),
                bb.add_css_class("fila"), aa.set_text("Adicionada à fila")))
            b.add_controller(seg)
            self.busca_lista.append(b)
        return False

    def _busca_toca(self, video_id, ja):
        threading.Thread(target=lambda: self._ytm_seguro(ytm_tocar, video_id, ja), daemon=True).start()
        if ja:
            self.fecha_busca()

    @staticmethod
    def _ytm_seguro(f, *a):
        try:
            f(*a)
        except Exception as e:
            print("ytmusic:", e, flush=True)

    # -------------------------------------------------- tocar no player: vai para o app que esta tocando
    def _clique_tocando(self, widget):
        """Toque = abre o app que esta tocando; segurar = busca do YT Music."""
        c = Gtk.GestureClick()
        c.connect("released", lambda *_: self.abrir_tocando())
        widget.add_controller(c)
        s = Gtk.GestureLongPress()
        s.connect("pressed", lambda g, *_: (c.reset(), self.abre_busca()))
        widget.add_controller(s)

    def abrir_tocando(self):
        atual = self.mpris.players.get(self.mpris.atual() or "", {})
        nome = atual.get("nome", "")
        ident = self._ident_tocando()
        if ident and getattr(self, "dividido", False):
            # tela dividida (capa do player no carrossel do relogio): o app que toca vem para a metade do relogio;
            # se ele ja esta numa das metades, fica como esta
            if ident in self.metades.values():
                return
            livre = self._livre or next((m for m, i in self.metades.items() if not i), None)
            if livre and not getattr(self, "_trans", None):
                self._alvo = livre
                self.abrir(ident)
            return
        if nome == "YT Music":
            self.abrir("ytmusic", mostrar=True)
        elif nome == "Rádio":
            self.abrir("radio", mostrar=True)
        elif atual:
            self.alternar_flutuante()  # celular por Bluetooth / Music Assistant: o painel do reprodutor

    # -------------------------------------------------- apps Cameras / Links (paginas que vao para a metade)
    def _move_pagina(self, ident, destino):
        raiz = self.pag_apps[ident].raiz
        pai = raiz.get_parent()
        if pai is not destino:
            if pai is not None:
                pai.remove(raiz)
            if destino is self.lanc_pag if hasattr(self, "lanc_pag") else False:
                limpa(self.lanc_pag)
            destino.append(raiz)

    def _pagina_cheia(self, ident):
        self._pag_metade = None
        self._move_pagina(ident, self.pilha.get_child_by_name(ident))
        self.pag_apps[ident].set_modo("cheia")

    def _pagina_no_lugar(self, ident, metade):
        """Tela dividida com um app na metade pedida (menu do app na barra > Metade de X, com Cameras / Links /
        Sistema / Casa): o app sai (continua tocando no espaco dele) e a pagina entra no lugar. Se a outra metade
        era a central (relogio), o app vai para la - a central so cabe numa metade."""
        outra = "baixo" if metade == "cima" else "cima"
        dono = self.metades[metade]
        novo = {metade: None, outra: self.metades[outra] or dono}
        alvos = {i: self._tile_metade(m) for m, i in novo.items() if i}
        so_meia = self.metades[outra] is not None  # a outra metade (outro app) fica como esta: capa so nesta
        y, h = self._geo(metade)
        meia = self._ret(y, h)
        tela = self._cheia()
        q = meia if so_meia else tela

        def muda():
            self.metades = novo
            self._foco_metade = novo[outra]
            if ident == "casa" and self.casa:
                self._casa_na_metade(metade)
            else:
                self._pagina_na_metade(ident, metade)
            self._monta_divisao()
            self._mostra_divisor(True)
            self._atualiza_bt_dividir()
        self._transicao([(q, q)], [(q, q)], muda, alvos, regiao=meia if so_meia else None)

    def _pagina_na_metade(self, ident, metade):
        """A pagina (Cameras / Links) ocupa a metade livre: e a propria janela da central, em colunas."""
        self._casa_volta()
        self._move_pagina(ident, self.lanc_pag)
        self.pag_apps[ident].set_modo("dividida")
        self._pag_metade = ident
        self._mostra_metade(metade, "pagina")

    def abre_link(self, u):
        """Abre o site no Chromium e traz o Chromium para a tela."""
        cmd = (self.cat.apps.get("chromium").cmd if self.cat.apps.get("chromium") else None) or ["chromium"]
        env = {k: v for k, v in os.environ.items() if k != "LD_PRELOAD"}
        aberto = any(rx_casa(APP_RX.get("chromium", "(?i)chromium"), a) for a in app_ids_abertos())
        log = open("/var/log/multimidia/app-chromium.log", "ab")
        subprocess.Popen([cmd[0], u], stdout=log, stderr=log, start_new_session=True, env=env)
        GLib.timeout_add(300 if aberto else 1800, lambda: (self.abrir("chromium", mostrar=True), False)[1])

    def abrir_na_metade(self, ident, metade):
        """Menu do app na barra: abre o app numa metade da tela dividida (cima / baixo)."""
        if hasattr(self, "drawer") and self.drawer.aberto():
            self.drawer.fecha()
        if getattr(self, "_trans", None):
            return
        if ident == "relogio":  # arrastado para uma metade: abre minimizado junto do que estiver na tela
            if self.dividido:
                if self._livre and self._livre != metade:
                    self.inverter()
                elif not self._livre:
                    self._relogio_na_metade(metade)
            elif self._app_cheio and self.pode_dividir(self._app_cheio):
                self.dividir("baixo" if metade == "cima" else "cima")
            else:  # arrastado sem nada aberto: o modo descanso (tela cheia) so com toque, nunca pelo arraste
                self._aviso("Abra um app para dividir a tela com o relógio", 2.5, "schedule")
            return
        if not self.pode_dividir(ident):
            self._aviso(f"{self._nome_app(ident)} não usa a tela dividida", 2.5, "block")
            return
        if self.dividido:
            if self.metades.get(metade) == ident or (metade == self._livre and self._pag_metade == ident):
                return
            # ja esta na OUTRA metade: as duas so trocam de lugar (antes ele tomava o lugar do outro app, que
            # saia da tela, e a metade dele virava o relogio)
            onde = next((m for m, i in self.metades.items() if i == ident), None) or                 (self._livre if self._livre and self._pag_metade == ident else None)
            if onde and onde != metade:
                self.inverter()
                return
            if (ident in PAGINAS_DIV or ident == "casa") and self.metades.get(metade):
                self._pagina_no_lugar(ident, metade)  # o app daquela metade sai e a pagina entra no lugar dele
                return
            self._alvo = metade
            self.abrir(ident)
            return
        # o que estava na tela cheia (ex.: YT Music) vai para a OUTRA metade - antes sumia e ali ficava o relogio
        ant_app = self._app_cheio if self._app_cheio and self._app_cheio != ident else None
        vis = self.pilha.get_visible_child_name()
        ant_pag = vis if not ant_app and vis in PAGINAS_DIV and vis != ident else None
        outro_lado = "baixo" if metade == "cima" else "cima"
        rodando = lambda i: any(rx_casa(APP_RX.get(i) or (self.cat.apps[i].rx if i in self.cat.apps else "^$")
                                        or "^$", a) for a in app_ids_abertos())
        # numa transicao so (o da tela encolhe para a metade dele, o novo entra pela outra) - sem abrir o novo em
        # tela cheia antes nem passar pelo relogio
        if ant_app and rodando(ant_app):
            if ident in self.PAGINAS_SPLIT:  # app na tela + Cameras / Links / Casa
                self._lado_pag = metade
                self._dividir_pagina(ident, ant_app, foto_app=True)
                return
            if ident not in PAGINAS and self._dividir_com(ant_app, ident, metade):
                return
        if ant_pag and ident not in PAGINAS:  # Cameras / Links na tela + app
            self._esc_pag, self._lado_pag = ant_pag, outro_lado
            self._outro_escolhido(ident)
            return
        self._na_metade = True
        try:
            self.abrir(ident)  # primeiro em tela cheia...
        finally:
            self._na_metade = False
        pagina = ident in self.PAGINAS_SPLIT
        t0 = time.time()
        pediu = []  # pagina: o seletor ja foi aberto (uma vez so)

        def espera():  # ... quando a janela estiver la, divide (o app vai para cima; "baixo": inverte)
            # pagina (Cameras / Links): o seletor espera a pessoa escolher o outro app - da mais tempo
            if time.time() - t0 > (60 if pediu else 12):
                self._lado_pag = None
                return False
            if getattr(self, "_trans", None):
                return True
            if not self.dividido:
                if pagina:
                    if pediu:
                        # seletor aberto: so espera a escolha. Clicar de novo fechava e reabria o seletor a cada
                        # 250 ms (a tela "piscava igual doida"). Saiu da pagina (cancelou): desiste
                        if self.pilha.get_visible_child_name() == ident or getattr(self, "casa_cheia", False):
                            return True
                        self._lado_pag = None
                        return False
                    if self.pilha.get_visible_child_name() != ident and not getattr(self, "casa_cheia", False):
                        return True
                    pediu.append(1)
                    self._lado_pag = metade  # a pagina ja vai direto para a metade pedida
                    if ant_app and any(M_rx(ant_app, a) for a in app_ids_abertos()):
                        self._dividir_pagina(ident, ant_app)  # o app que estava na tela e o outro (sem seletor)
                    else:
                        self.bt_dividir_clicado()
                elif self._app_cheio == ident and any(M_rx(ident, a) for a in app_ids_abertos()):
                    self.dividir(metade)  # o app ja vai direto para a metade pedida (sem abrir em cima e inverter)
                else:
                    return True
                return True
            # dividido: a pagina da central fica embaixo e o app em cima
            onde = self._livre if pagina else next((m for m, i in self.metades.items() if i == ident), None)
            if onde and onde != metade:
                self.inverter()
                return True  # (depois da troca, ve se falta trazer o app de antes)
            livre = self._livre or next((m for m, i in self.metades.items() if not i), None)
            if ant_app and ant_app not in self.metades.values() and livre:
                self._alvo = livre
                self.abrir(ant_app)
            elif ant_pag and livre and self._pag_metade != ant_pag:
                self._pagina_na_metade(ant_pag, livre)
            return False
        M_rx = lambda i, a: rx_casa(APP_RX.get(i) or (self.cat.apps[i].rx or "^$"), a)
        GLib.timeout_add(250, espera)

    LIXEIRA_ZONA = 230

    def lixeira_mostra(self, sim):
        import lixeira_ui
        lixeira_ui.mostra(self, sim)

    def lixeira_perto(self, sim):
        import lixeira_ui
        lixeira_ui.perto(self, sim)

    def apagavel(self, ident):
        """Os apps que a gente fez (Casa, Camaras, Ajustes, Links, Bluetooth...) e os que a central usa (YT Music,
        Radio) nunca saem: so atalhos do inicio e apps instalados de fora."""
        import appinfo_ui
        app = self.cat.apps.get(ident)
        if app is None:
            return False
        if app.atalho:
            return True
        internos = {i[0] for i in apps_central.INTERNOS}
        return not (ident in internos or ident in PAGINAS or ident in appinfo_ui.PACOTE_INTERNO or app.pagina
                    or not app.cmd)

    def desinstalar(self, ident, depois=None):
        if not self.apagavel(ident):
            return
        """Lixeira / Informacoes do app: confirma e remove (atalho do inicio: so sai do inicio)."""
        import lixeira_ui
        lixeira_ui.confirma(self, ident, depois)

    def servidor_no_inicio(self):
        import sistema_ui
        return sistema_ui.no_inicio()

    def servidor_mudou(self):
        """App Sistema > "No inicio": mostra / tira o card do Servidor do inicio e do carrossel do relogio."""
        if not hasattr(self, "card_pilha"):
            return
        serv = self.servidor_no_inicio()
        cams = self.card_cams.raiz.get_visible()
        self.card_servidor.raiz.set_visible(serv)
        self.card_pilha.set_visible(serv or cams)
        if not serv and cams:
            self.card_pilha.set_visible_child_name("cams")
        elif serv and not cams:
            self.card_pilha.set_visible_child_name("servidor")
        n = len(self.card_cams.lista()) if cams else 0
        self.card_servidor.pontos(n + 1, n)
        self.card_cams.atualiza()
        if hasattr(self, "lanc_carrossel"):
            self.lanc_carrossel.atualiza()

    def card_passa(self, card, d):
        """Card das cameras: passando da ultima (ou antes da primeira) vai para o card do Servidor."""
        if not hasattr(self, "card_pilha") or not self.servidor_no_inicio():
            return False
        n = len(card.lista())
        if 0 <= card.i + d < n:
            return False
        self.card_pilha.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT if d > 0 else
                                            Gtk.StackTransitionType.SLIDE_RIGHT)
        self.card_pilha.set_visible_child_name("servidor")
        self.card_servidor.pontos(n + 1, n)
        return True

    def card_volta_cameras(self, d):
        c = self.card_cams
        if not c.raiz.get_visible():
            return
        n = len(c.lista())
        c.i = 0 if d > 0 else max(0, n - 1)
        c.atualiza()
        self.card_pilha.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT if d > 0 else
                                            Gtk.StackTransitionType.SLIDE_RIGHT)
        self.card_pilha.set_visible_child_name("cams")

    def abrir_aqui(self, ident):
        """Do carrossel do relogio (tela dividida): a pagina abre ali mesmo, na metade do relogio - o app da
        outra metade continua como esta. Fora da tela dividida: tela cheia, como sempre."""
        if getattr(self, "dividido", False) and self._livre and ident in PAGINAS_DIV and                 self.pilha.get_visible_child_name() == "lancador":
            self._pagina_na_metade(ident, self._livre)
        else:
            self.abrir(ident)

    def _demo_antiburn(self, escuro=True):
        """Teste: descanso ja escuro, com o relogio andando a cada 4 s por 1 minuto (normal: bem mais devagar)."""
        d = self.descanso
        d.abre()
        if escuro:
            GLib.timeout_add(1500, lambda: (d._escurece(True), False)[1])
        n = [0]

        def anda():
            n[0] += 1
            if not d.visivel():
                return False
            d._move_relogio()
            return n[0] < 15
        GLib.timeout_add(4000, anda)

    def _passa_limite(self, ident, abre, teste=None):
        """Ja tem o maximo de apps (os que cabem na barra + no "+N"): pergunta se pode fechar o aberto ha mais
        tempo para abrir este. Devolve True se perguntou (nao abre agora)."""
        b = getattr(self, "barra_nova", None)
        if b is None or getattr(self, "_limite_ok", False):
            return False
        app = self.cat.apps.get(ident)
        if teste is None:
            if app is None or app.atalho:
                return False
            try:
                abertos = b.abertos()
            except Exception:
                return False
            if ident in abertos:
                return False
            itens = {i for i in b.fixados if i in self.cat.apps} | abertos
            if len(itens | {ident}) <= rapida_ui.limite_apps():
                return False
            ordem = getattr(b, "_aberto_em", {})
            primeiro = min(abertos, key=lambda i: ordem.get(i, 0)) if abertos else None
        else:
            primeiro = teste
        if not primeiro:
            return False
        n1, n2 = self._nome_app(primeiro), self._nome_app(ident)

        def ok():
            import appinfo_ui
            appinfo_ui.fechar(self, primeiro)

            def depois():
                self._limite_ok = True
                try:
                    abre()
                finally:
                    self._limite_ok = False
                return False
            GLib.timeout_add(1200, depois)
        rapida_ui.pergunta(self, "apps", "Muitos apps abertos",
                           f"Para abrir {n2}, fechar {n1} (o aberto há mais tempo)?", f"Fechar {n1}", ok)
        return True

    def abrir_camera(self, cam):
        if not cam:
            return
        self.abrir_aqui("cameras")
        pag = self.pag_apps["cameras"]
        pag.escolhe(cam)
        pag.mostra("aovivo")

    def cameras_mudaram(self):
        """Lista de cameras chegou do Frigate ou o "No inicio" mudou: card do inicio e carrossel do relogio."""
        if hasattr(self, "card_cams"):
            self.card_cams.atualiza()
            self.servidor_mudou()  # o card do inicio aparece se tiver cameras ou o Servidor ligado
            linhas = 3 if (RETRATO and TELA_H > 1360) else 2  # o card esta sempre ali; escala reduzida: 4x3
            if self.grade_inicio.linhas != linhas:  # card visivel: a grade perde uma linha (tudo cabe na tela)
                self.grade_inicio.linhas = linhas
                self.grade_inicio.monta()
        if hasattr(self, "lanc_carrossel"):
            self.lanc_carrossel.atualiza()
        return False

    def atalhos_mudaram(self):
        self.cat._le()
        self.reconstroi_grades()

    def brilho_ddc(self):
        if not hasattr(self, "_brilho_ddc"):
            self._brilho_ddc = brilho.Brilho()
            self._brilho_ddc.consulta(lambda _v: None)  # ja le uma vez: o 1o painel aberto mostra o brilho na hora
        return self._brilho_ddc

    def cam_tela_cheia(self, cam):
        """Video da camera na tela toda (por cima da barra); tocar fecha. Usa o mesmo video do app/card."""
        if not hasattr(self, "_cam_cheia"):
            w = self._janela_overlay("camera", "cam-tela-cheia")
            if LS:
                LS.set_exclusive_zone(w, -1)
            self._cam_cheia_pic = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.CONTAIN)
            w.set_child(self._cam_cheia_pic)
            g = Gtk.GestureClick()
            g.connect("released", lambda *_: self._cam_cheia_fecha())
            w.add_controller(g)
            self._cam_cheia, self._cam_cheia_v = w, None
        self._cam_cheia_fecha()
        self._cam_cheia_v = frigate_cam.Video.de(cam)
        self._cam_cheia_v.usa(self._cam_cheia, self._cam_cheia_pic.set_paintable)
        self._cam_cheia.present()

    def _cam_cheia_fecha(self):
        if getattr(self, "_cam_cheia_v", None):
            self._cam_cheia_v.solta(self._cam_cheia)
            self._cam_cheia_v = None
        self._cam_cheia.set_visible(False)
        self._cam_cheia_pic.set_paintable(None)

    def cam_pip(self, cam):
        """Camera pequena no canto (acima da barra), por cima de qualquer app; tocar abre o app; X fecha."""
        if not cam:
            return
        if not hasattr(self, "_pip"):
            w = Gtk.Window(application=self, title="pip")
            w.add_css_class("casa-janela")
            if LS:
                LS.init_for_window(w)
                LS.set_layer(w, LS.Layer.OVERLAY)
                LS.set_anchor(w, LS.Edge.BOTTOM, True)
                LS.set_anchor(w, LS.Edge.RIGHT, True)
                LS.set_margin(w, LS.Edge.RIGHT, 14)
                LS.set_margin(w, LS.Edge.BOTTOM, 14)
                LS.set_namespace(w, "pip")
            ov = Gtk.Overlay()
            # embaixo a foto atual; o video so aparece quando ja esta tocando (o comeco vem quebrado)
            foto = frigate_cam.Foto(periodo=3.0, altura=360)
            foto.set_size_request(320, 180)
            foto.add_css_class("cam-pip")
            ov.set_child(foto)
            pic = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.COVER)
            pic.add_css_class("cam-pip")
            ov.add_overlay(pic)
            fecha = botao_redondo("close", lambda: self._pip_fecha(), "pequeno")
            fecha.set_halign(Gtk.Align.END)
            fecha.set_valign(Gtk.Align.START)
            fecha.set_margin_top(6)
            fecha.set_margin_end(6)
            ov.add_overlay(fecha)
            # tocar abre o app; arrastar leva o PiP para qualquer lugar da tela
            arr = Gtk.GestureDrag()
            pos = {"d": (14, 14), "ini": (14, 14), "mexeu": False}

            def comeca(_g, _x, _y):
                pos["ini"], pos["mexeu"] = pos["d"], False

            def mexe(_g, dx, dy):
                if abs(dx) + abs(dy) > 8:
                    pos["mexeu"] = True
                if pos["mexeu"] and LS:
                    dr = max(0, min(TELA_W - 334, pos["ini"][0] - dx))
                    db = max(0, min(self._util() - 194, pos["ini"][1] - dy))
                    pos["d"] = (dr, db)
                    LS.set_margin(w, LS.Edge.RIGHT, int(dr))
                    LS.set_margin(w, LS.Edge.BOTTOM, int(db))

            def termina(_g, _dx, _dy):
                if not pos["mexeu"]:
                    self.abrir_camera(self._pip_cam)
            arr.connect("drag-begin", comeca)
            arr.connect("drag-update", mexe)
            arr.connect("drag-end", termina)
            ov.add_controller(arr)
            w.set_child(_Fixo(320, 180, ov))  # o video nao estica a janela para o tamanho dele
            self._pip, self._pip_pic, self._pip_v, self._pip_foto = w, pic, None, foto
            self._pip_pos = pos
        self._pip_fecha()
        if LS:  # comeca acima da barra e do aviso (depois fica onde for arrastado)
            base = (self.barra.get_height() if self.barra.get_visible() else 0) + 84
            if self._pip_pos["d"] == (14, 14) or self._pip_pos["d"][1] < base:
                self._pip_pos["d"] = (14, base)
            LS.set_margin(self._pip, LS.Edge.RIGHT, int(self._pip_pos["d"][0]))
            LS.set_margin(self._pip, LS.Edge.BOTTOM, int(self._pip_pos["d"][1]))
        self._pip_cam = cam
        self._pip_foto.troca(cam)
        self._pip_pic.set_opacity(0)

        def mostra(paintable):  # o mesmo video do app/card (ja carregado se estava aberto em outro lugar)
            self._pip_pic.set_paintable(paintable)
            self._pip_pic.set_opacity(1 if paintable else 0)
        self._pip_v = frigate_cam.Video.de(cam)
        self._pip_v.usa(self._pip, mostra)
        self._pip.present()

    # ---- barra do Kronos (/opt/voz/barra.py diz em /run/voz/barra.json quanto da tela ela ocupa)
    def _liga_kronos(self):
        self._kronos_alt = 0
        arq = Gio.File.new_for_path("/run/voz/barra.json")
        try:
            self._kronos_mon = arq.monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
            self._kronos_mon.connect("changed", lambda *_: self._kronos_mudou())
        except GLib.Error as e:
            print("kronos:", e, flush=True)

    def _kronos_mudou(self):
        try:
            alt = int(json.load(open("/run/voz/barra.json")).get("altura") or 0)
        except (OSError, ValueError, TypeError):
            return
        antes, self._kronos_alt = self._kronos_alt, alt
        if alt == antes:
            return
        if bool(alt) != bool(antes):
            self._barra_camada()
        d = getattr(self, "descanso", None)
        if alt and not antes and d is not None and d.visivel():
            d.entrou = time.time()  # conta de novo o tempo para escurecer
            if d.escuro > 0.01 or d._esc_anim:  # tela escura: clareia sem sair do descanso (nem pular o PIN)
                d._escurece(False)
                d._move_relogio(alvo=(0.0, 0.0), dur=0.6)
        if hasattr(self, "_al_win") and self._al_win.get_visible():
            self._al_margem()
        if hasattr(self, "toast") and self.toast.get_visible() and alt and LS:
            LS.set_margin(self.toast, LS.Edge.BOTTOM, alt + 12)

    def _reserva_barra(self):
        """Altura da barra de tarefas + folga: o alerta nunca ocupa esse espaco, nem com a barra escondida."""
        h = self.barra.get_height()
        if h > 0:
            self._barra_alt = h
        return (getattr(self, "_barra_alt", 0) or 76) + 12

    def _al_margem(self):
        if LS:
            base = getattr(self, "_al_base", 0)
            k = getattr(self, "_kronos_alt", 0)
            LS.set_margin(self._al_win, LS.Edge.BOTTOM, max(base, k + 12 if k else 0))

    def alerta_camera(self, cam, texto, ic="visibility"):
        """Deteccao do Frigate. Com um app em tela cheia (Ajustes > Notificacoes > Mostrar a camera por cima do app):
        cartao centrado acima da barra com a camera ao vivo e o aviso embaixo. Senao, so o aviso (pilula)."""
        api_cmd("camera_aviso", {"cam": cam, "texto": texto, "icone": ic})  # telinha (ESP32)
        try:
            import ajustes_ui
            pip = ajustes_ui.prefs().get("notif_pip", True)
        except Exception:
            pip = True
        vis = self.pilha.get_visible_child_name()
        d = getattr(self, "descanso", None)
        no_descanso = d is not None and d.visivel()
        nas_cameras = vis == "cameras" and not getattr(self, "_app_cheio", None) and not no_descanso
        cam_cheia = getattr(self, "_cam_cheia", None) is not None and self._cam_cheia.get_visible()
        if pip and not nas_cameras and not cam_cheia:
            if no_descanso and d.escuro > 0.5:  # descanso escuro: volta o papel de parede (sem sair do descanso)
                d.entrou = time.time()
                d._escurece(False)
                d._move_relogio(alvo=(0.0, 0.0), dur=0.6)
            self.cartao_camera(cam, texto, ic)
        else:
            self._aviso(texto, 6, ic, lambda: self.abrir_camera(cam))
        return False

    def cartao_camera(self, cam, texto, ic="visibility", segundos=30):
        """Cartao de alerta: video ao vivo em cima, icone + texto + X embaixo; tocar abre a camera; some sozinho."""
        if not hasattr(self, "_al_win"):
            w = Gtk.Window(application=self, title="alerta-camera")
            w.add_css_class("casa-janela")
            if LS:
                LS.init_for_window(w)
                LS.set_layer(w, LS.Layer.OVERLAY)
                LS.set_anchor(w, LS.Edge.BOTTOM, True)
                LS.set_exclusive_zone(w, 0)
                LS.set_namespace(w, "alerta-camera")
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            card.add_css_class("al-cartao")
            card.set_overflow(Gtk.Overflow.HIDDEN)
            ov = Gtk.Overlay()
            foto = frigate_cam.Foto(periodo=3.0, altura=360)
            ov.set_child(foto)
            pic = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.COVER)
            ov.add_overlay(pic)
            vivo = Gtk.Label(label="● ao vivo", halign=Gtk.Align.START, valign=Gtk.Align.START,
                             margin_start=12, margin_top=12)
            vivo.add_css_class("al-vivo")
            ov.add_overlay(vivo)
            self._al_fixo = _Fixo(600, 300, ov)  # deitada fora do descanso: menor (ver abaixo)
            card.append(self._al_fixo)
            linha = Gtk.Box(spacing=12, margin_start=18, margin_end=10, margin_top=10, margin_bottom=10)
            self._al_ic = icone(ic)
            self._al_ic.add_css_class("al-ic")
            self._al_txt = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
            self._al_txt.add_css_class("al-texto")
            linha.append(self._al_ic)
            linha.append(self._al_txt)
            linha.append(botao_redondo("close", lambda: self._al_fecha(), "pequeno"))
            card.append(linha)
            g = Gtk.GestureClick()

            def tocou(gg, _n, x, y):
                alvo = card.pick(x, y, Gtk.PickFlags.DEFAULT)
                while alvo is not None and not isinstance(alvo, Gtk.Button):
                    alvo = alvo.get_parent()
                if alvo is None:  # nao foi no X: abre a camera (saindo do descanso, se estiver nele)
                    cam_ = self._al_cam
                    self._al_fecha()
                    d = getattr(self, "descanso", None)
                    if d is not None and d.visivel():
                        d.fecha()
                    self.abrir_camera(cam_)
            g.connect("released", tocou)
            card.add_controller(g)
            w.set_child(card)
            self._al_win, self._al_pic, self._al_foto, self._al_v = w, pic, foto, None
        aberto = self._al_win.get_visible() and not getattr(self._al_win, "_saindo", False)
        self._al_ic.set_text(ic)
        self._al_txt.set_text(texto)
        if not (aberto and getattr(self, "_al_cam", None) == cam and self._al_v):
            # outra camera (ou fechado): troca o video sem fechar o cartao - eventos seguidos nao piscam
            if self._al_v:
                self._al_v.solta(self._al_win)
                self._al_v = None
            self._al_cam = cam
            self._al_foto.troca(cam)
            self._al_pic.set_opacity(0)

            def mostra(paintable):
                self._al_pic.set_paintable(paintable)
                self._al_pic.set_opacity(1 if paintable else 0)
            self._al_v = frigate_cam.Video.de(cam)
            self._al_v.usa(self._al_win, mostra)
        d = getattr(self, "descanso", None)
        no_descanso = d is not None and d.visivel()
        barra_h = self._reserva_barra()
        tam_al = (440, 220) if not RETRATO and not no_descanso else (600, 300)  # no descanso: o tamanho de sempre
        if (self._al_fixo._w, self._al_fixo._h) != tam_al:
            self._al_fixo._w, self._al_fixo._h = tam_al
            self._al_fixo.queue_resize()
        if LS and RETRATO:  # acima da barra; no descanso (sem barra), perto da borda de baixo
            self._al_base = 40 if no_descanso else barra_h
            self._al_margem()
        elif LS:  # deitada: a direita; no descanso no meio da altura (o relogio vai para a esquerda)
            LS.set_anchor(self._al_win, LS.Edge.RIGHT, True)
            alt = tam_al[1] + 72
            larg = tam_al[0]  # descanso (opcao B): no meio da area a direita do relogio
            # descanso (opcao B): relogio em pe (~270 px) + cartao, com o mesmo vao nas bordas e entre os dois
            vao = max(14, int((TELA_W - 270 - larg) / 3))
            LS.set_margin(self._al_win, LS.Edge.RIGHT, vao if no_descanso else 14)
            if no_descanso:
                d.cartao_x = TELA_W - vao - larg  # o relogio centra no espaco livre a esquerda do cartao
            self._al_base = max(12, (TELA_H - alt) // 2) if no_descanso else barra_h
            self._al_margem()
        if no_descanso:  # o relogio sobe e encolhe; o "toque na tela para voltar" some
            d.abre_espaco(True)
        if not aberto:  # ja aberto (evento seguido): fica como esta, so o texto / video mudam e o tempo recomeca
            self._al_win.present()  # por cima de tudo (inclusive do descanso)
            self._mostra_suave(self._al_win)
        self._al_n = n = getattr(self, "_al_n", 0) + 1
        GLib.timeout_add_seconds(segundos, lambda: (self._al_n == n and self._al_fecha(), False)[1])

    def _al_fecha(self, instante=False):
        if not hasattr(self, "_al_win"):
            return
        d = getattr(self, "descanso", None)
        if d is not None and getattr(d, "sem_dica", False):
            d.abre_espaco(False)
        if self._al_v:
            self._al_v.solta(self._al_win)
            self._al_v = None
        if instante:
            self._esconde_ja(self._al_win)
            self._al_pic.set_paintable(None)
        else:
            self._esconde_suave(self._al_win, lambda: self._al_pic.set_paintable(None))

    def _pip_fecha(self):
        if getattr(self, "_pip_v", None):
            self._pip_v.solta(self._pip)
            self._pip_v = None
        if hasattr(self, "_pip"):
            self._pip_pic.set_paintable(None)
            self._pip.set_visible(False)

    # -------------------------------------------------- retrato: apps em tela cheia, metade de cima ou de baixo
    def modo_apps(self):
        return "cheia"  # os apps sempre abrem em tela cheia; a divisao e pelo botao da barra

    def muda_modo_apps(self, modo):
        try:
            with open(APPS_MODO, "w") as f:
                f.write(modo + "\n")
        except OSError as e:
            print("apps.modo:", e, flush=True)
        for b in getattr(self, "bts_modo", {}).values():
            b.remove_css_class("ativo")
        if modo in getattr(self, "bts_modo", {}):
            self.bts_modo[modo].add_css_class("ativo")
        self._recoloca_apps()

    def _recoloca_apps(self):
        """Tira os apps das metades (cada um volta ao seu espaco) e a central volta a ocupar tudo."""
        cmds = []
        for ident, rx in APP_RX.items():
            cmds += [f'[app_id="{rx}"] floating disable', f'[app_id="{rx}"] move container to workspace {ident}']
        for rx, ident in JANELAS_POR_TITULO:
            cmds += [f'[title="{rx}"] floating disable', f'[title="{rx}"] move container to workspace {ident}']
        cmds += [f'{CENTRAL} floating disable', f'{CENTRAL} move container to workspace inicio', "workspace inicio",
                 f"{CENTRAL} focus", "layout splith", "unmark _topo"]
        sway_lote(*cmds)
        self.metades = {"cima": None, "baixo": None}
        self._alvo = None
        self.dividido = False
        self._ws_h = None
        self._cutucado = None
        self._mostra_divisor(False)
        self.lanc_espaco.set_size_request(-1, 0) if hasattr(self, "lanc_espaco") else None
        self._barra_modo_confere()  # fora da tela dividida: fixa so se for o inicio; app na tela = doca
        self._atualiza_bt_dividir()

    # ---- tela dividida com janelas LADO A LADO (tiled), nao flutuantes: o sway manda no tamanho e na posicao.
    #      Flutuando, o app mudava o proprio tamanho ao abrir (Chromium "sambava" para 708x1129) e dava para
    #      arrasta-lo pela barra de abas; o sway ignora esses pedidos de janelas tiled.
    def _sel(self, ident):
        """Criterio do sway para o app (None = a propria central, que mostra relogio/atalhos na metade livre)."""
        if ident is None:
            return CENTRAL
        con = self._janelas_app(ident)[0]
        return f"[con_id={con}]" if con else f'[app_id="{APP_RX[ident]}"]'

    def _janelas_app(self, ident):
        """(janela escolhida, outras) do app. Um app com DUAS janelas (Chromium: "restaurar paginas" + outra) ia
        inteiro para a metade pelo app_id e a tela dividida virava 3 faixas. So uma vai: a que esta com o foco,
        senao a que ja estava na metade, senao a mais nova; as outras voltam para o espaco do app."""
        rx = APP_RX.get(ident)
        if not rx:
            return None, []
        try:
            arv = json.loads(sway("-t", "get_tree") or "{}")
        except ValueError:
            return None, []
        cons, pilha = [], [arv]
        while pilha:
            n = pilha.pop()
            cls = (n.get("window_properties") or {}).get("class")
            if n.get("type") in ("con", "floating_con") and (rx_casa(rx, n.get("app_id")) or rx_casa(rx, cls))                     and not n.get("nodes"):
                cons.append(n)
            pilha += n.get("nodes", []) + n.get("floating_nodes", [])
        if not cons:
            return None, []
        ids = [c["id"] for c in cons]
        esc = self.__dict__.setdefault("_con_escolhido", {})
        esc_id = next((c["id"] for c in cons if c.get("focused")), None)
        if esc_id is None:
            esc_id = esc.get(ident) if esc.get(ident) in ids else max(ids)
        esc[ident] = esc_id
        return esc_id, [i for i in ids if i != esc_id]

    def _tile_metade(self, metade):
        """(x, y, w, h) da janela no sway: as duas metades se encostam na linha da barrinha (o vao preto e os
        cantos redondos sao desenhados por cima, na janela da barrinha)."""
        u = self._eixo()
        yd = int(u * self._div)
        return self._ret(0, yd) if metade == "cima" else self._ret(yd, u - yd)

    def _monta_divisao(self):
        """Arruma o espaco "inicio" numa mensagem so (uma transacao do sway: nada aparece no meio do caminho):
        app de cima, app de baixo (ou a central na metade livre), um embaixo do outro, na altura da barrinha."""
        cima, baixo = self.metades["cima"], self.metades["baixo"]
        cmds = []
        for ident, rx in APP_RX.items():  # quem nao esta numa metade volta para o espaco dele
            if ident not in (cima, baixo):
                cmds += [f'[app_id="{rx}"] floating disable', f'[app_id="{rx}"] move container to workspace {ident}']
        if cima is not None and baixo is not None:  # dois apps: a central sai de cena
            cmds.append(f"{CENTRAL} move container to workspace central")
        sc, sb = self._sel(cima), self._sel(baixo)
        for ident in (cima, baixo):  # janelas a mais do mesmo app: ficam no espaco dele, fora da divisao
            if ident is not None:
                for con in self._janelas_app(ident)[1]:
                    cmds += [f"[con_id={con}] floating disable", f"[con_id={con}] move container to workspace {ident}"]
        # o "inicio" e remontado do zero (nada de container aninhado sobrando): as duas metades passam por um
        # espaco auxiliar e voltam, a de cima primeiro e a de baixo logo depois dela
        for s in (sc, sb):
            cmds += [f"{s} fullscreen disable", f"{s} floating disable", f"{s} move container to workspace montagem"]
        foco = self._sel(self._foco_metade) if getattr(self, "_foco_metade", "-") in (cima, baixo) else sc
        cmds += [f"{sc} move container to workspace inicio", f"{sc} mark --replace _topo",
                 f"{sb} move container to mark _topo", "workspace inicio", f"{sc} focus",
                 "layout splitv" if RETRATO else "layout splith",
                 f"{sc} resize set height {self._tile_metade('cima')[3]} px" if RETRATO else
                 f"{sc} resize set width {self._tile_metade('cima')[2]} px", "unmark _topo", f"{foco} focus"]
        sway_lote(*cmds)
        self._foco_sel = foco
        chave = (sc, sb, self._tile_metade("cima"), self._util())
        if chave != getattr(self, "_cutucado", None):
            self._cutucado = chave
            GLib.timeout_add(220, self._cutuca_apps)
        self._atualiza_bt_dividir()
        GLib.idle_add(self._atualiza_barra)
        if self.dividido and not getattr(self, "_conf_id", None):
            self._conf_id = GLib.timeout_add(300, self._confere_divisao)

    def _cutuca_apps(self):
        """O Chromium so aplica o tamanho novo direito quando e ativado de novo (entrava na metade com as abas
        cortadas em cima e so endireitava ao tocar nele). Tira o foco e devolve: cada app da metade se ajeita."""
        if not self.dividido:
            return False
        sels = [self._sel(i) for i in self.metades.values() if i]
        if not sels:
            return False
        sway(f"{CENTRAL} focus")

        def devolve():
            if self.dividido:
                sway_lote(*[f"{s} focus" for s in sels], f"{getattr(self, '_foco_sel', sels[0])} focus")
            return False
        GLib.timeout_add(120, devolve)
        return False

    def _prepara_lancamento(self, dono):
        """Antes de abrir um app novo numa metade: a janela dele nasce DENTRO dessa metade (o sway abre a janela
        nova ao lado da que tem o foco; "split v" cria um container so para quem esta ali hoje - outro app ou a
        central), entao a outra metade nem pisca. _monta_divisao desfaz esse container depois."""
        sway_lote(f"{self._sel(dono)} focus", "split v" if RETRATO else "split h")

    def _alvos_divisao(self):
        return {i: self._tile_metade(m) for m, i in self.metades.items() if i}

    # -------------------------------------------------- retrato: tela dividida (como no Android)
    def dividir(self, lado="cima"):
        """Botao da barra (so com um app em tela cheia): o app sobe, embaixo aparece o relogio.
        lado="baixo" (menu do app > Metade de baixo): o app ja desce direto e o relogio fica em cima."""
        ident = self._app_cheio
        if not ident or self.dividido or getattr(self, "_trans", None):
            return
        if not self.pode_dividir(ident):
            self._aviso(f"{self._nome_app(ident)} não usa a tela dividida", 2.5, "block")
            return
        u = self._util()
        outro = "baixo" if lado == "cima" else "cima"
        self.dividido, self._div = True, 0.5
        self.metades = {lado: ident, outro: None}
        # na tela dividida a barra se esconde sozinha: as metades ja nascem com a tela toda (1280)
        auto = LS is not None
        self._util_fixo = TELA_H if auto else None
        y_c, h_c = self._geo("cima")
        y_b, h_b = self._geo("baixo")
        alvos = self._alvos_divisao()
        self._util_fixo = None
        uf = TELA_H if auto else u
        k = u / uf  # os quadros ficam na escala da altura de agora (a capa reescala quando a barra some)

        def muda():  # por baixo da capa: a barra se esconde, o app vai para o lado dele e o relogio para o outro
            if auto:
                self._barra_auto_liga(True)
                self._barra_doca_esconde()  # por baixo da capa: a doca do inicio sai de vista
            self._mostra_metade(outro, "relogio")
            self._monta_divisao()
            self._mostra_divisor(True)
            self._atualiza_bt_dividir()
        # a foto da tela encolhe para a metade do app e a metade do relogio entra pelo outro lado
        ya, ha = (y_c, h_c) if lado == "cima" else (y_b, h_b)
        yo, ho = (y_b, h_b) if lado == "cima" else (y_c, h_c)
        entra = self._ret_borda(True, u) if outro == "baixo" else self._ret_borda(False, u)
        self._transicao([(self._cheia(u), self._cheia(u)), (None, entra)],
                        [(self._cheia(u), self._ret_k(ya, ha, k)), (None, self._ret_k(yo, ho, k))],
                        muda, alvos)

    def sair_divisao(self, maximizar=None):
        """Fim da divisao: o app escolhido cresce para a tela cheia (os outros continuam tocando)."""
        u = self._util()
        antes, depois, escolhido = [], [], None
        for m in ("cima", "baixo"):
            y, h = self._geo(m)
            q = self._ret(y, h)
            if maximizar and self._ident_metade(m) == maximizar:
                escolhido = (q, self._cheia(u))
            else:
                antes.append((q, q))
                depois.append((q, q))
        if escolhido:  # desenhado por ultimo: cresce por cima da outra metade
            antes.append((escolhido[0], escolhido[0]))
            depois.append(escolhido)

        def muda():
            self._recoloca_apps()
            if maximizar:
                self.abrir(maximizar, mostrar=True)
            else:
                self._app_cheio = None
                self.pilha.set_visible_child_name("inicio")
            self._atualiza_bt_dividir()
        # o app maximizado fica com a altura da barra FIXA (ela volta ao sair da tela dividida)
        self._transicao(antes, depois, muda, {maximizar: self._cheia(self._util_normal())}
                        if maximizar in APP_RX else None)

    def inverter(self):
        """As duas metades trocam de lugar (cada foto desliza para o lugar da outra)."""
        cima, baixo = self.metades["cima"], self.metades["baixo"]
        gc, gb = self._geo("cima"), self._geo("baixo")
        self.metades = {"cima": baixo, "baixo": cima}
        if self._livre:  # a metade da central (relogio / Cameras / Links / Casa) tambem troca de lado
            self._livre = "cima" if self._livre == "baixo" else "baixo"
        self._div = 1 - self._div  # cada app leva o tamanho dele: o de baixo sobe do mesmo tamanho
        ngc, ngb = self._geo("cima"), self._geo("baixo")
        ac, ab = self._ret(*gc), self._ret(*gb)
        self._transicao([(ac, ac), (ab, ab)], [(ac, self._ret(*ngb)), (ab, self._ret(*ngc))],
                        self._reposiciona, self._alvos_divisao())

    def _ident_metade(self, m):
        """App de uma metade: app de fora (sway) ou, na metade da central, Cameras / Links / Casa / Relogio."""
        if self.metades.get(m):
            return self.metades[m]
        if m != self._livre:
            return None
        vista = self.lanc_pilha.get_visible_child_name()
        if vista == "pagina":
            return getattr(self, "_pag_metade", None)
        return "relogio" if vista == "relogio" else None

    def _min_metade(self, m, vista=None):
        """Altura minima da metade (os apps da caixinha nao encolhem a ponto de cortar / distorcer)."""
        ident = self.metades.get(m)
        if not RETRATO:  # deitada: largura minima (as metades tem sempre a altura toda)
            return LARGURA_MIN.get(ident, 420)
        if ident is None and m == self._livre:
            v = vista or self.lanc_pilha.get_visible_child_name()
            ident = getattr(self, "_pag_metade", None) if v == "pagina" else v
            return ALTURA_MIN.get(ident, 420) + (self.FAIXA if ident else 0)
        return ALTURA_MIN.get(ident, 300)

    def _garante_min(self, metade, vista):
        """Abrindo um app da caixinha numa metade pequena demais: a barrinha anda ate caber."""
        if not self.dividido:
            return False
        u = self._eixo()
        outra = "baixo" if metade == "cima" else "cima"
        mins = {metade: self._min_metade(metade, vista), outra: self._min_metade(outra)}
        yd = int(u * self._div)
        novo = max(mins["cima"] + self.VAO // 2, min(u - mins["baixo"] - self.VAO // 2, yd))
        if novo == yd:
            return False
        self._div = novo / u
        self._monta_divisao()
        self._mostra_divisor(True)
        return True

    def _alterna_barra_div(self):
        """Menu da pilula (tela dividida): a barra sobe flutuando por cima dos apps, com cantos redondos, e fica ate
        "Ocultar barra". Os apps NAO mudam de tamanho (antes as metades encolhiam: o sway redimensionava os apps no
        meio da animacao e tudo distorcia)."""
        if not self.dividido or not self._barra_auto:
            return
        self._barra_div_fixa = not getattr(self, "_barra_div_fixa", False)
        if self._barra_div_fixa:
            self._barra_cancela_some()
            self._barra_desliza(True)
        else:
            self._barra_desliza(False)

    def _fecha_pagina_metade(self):
        """Fechar um app da caixinha numa metade: o app da outra metade estica para a tela toda (sem app do
        outro lado - so o relogio: volta ao inicio)."""
        if not self._livre:
            return
        outra = self.metades.get("baixo" if self._livre == "cima" else "cima")
        if outra and self.dividido:
            self.sair_divisao(outra)
        else:
            self.inicio()

    def _reposiciona(self):
        if self.dividido and not getattr(self, "_conf_id", None):
            self._conf_id = GLib.timeout_add(300, self._confere_divisao)
        livre = next((m for m, i in self.metades.items() if not i), None)
        if livre and self.pilha.get_visible_child_name() == "lancador":
            self._mostra_metade(livre, self.lanc_pilha.get_visible_child_name())
        self._monta_divisao()
        self._mostra_divisor(True)

    def pode_dividir(self, ident):
        """O app pode ir para uma metade? (NUNCA_DIVIDE ou "Pode usar a tela dividida" desligado: nao)"""
        if not ident or ident in NUNCA_DIVIDE:
            return not ident
        app = self.cat.apps.get(ident) if hasattr(self, "cat") else None
        return app.redim if app else True

    def _atualiza_bt_dividir(self):
        """Com um app em tela cheia: divide. Na tela dividida continua ali (aceso): estica o app de cima."""
        if hasattr(self, "bt_dividir"):
            cheio = self._app_cheio and self.pode_dividir(self._app_cheio)
            self.bt_dividir.set_visible(bool(cheio) or getattr(self, "dividido", False) or
                                        bool(self._pagina_divisivel() and self._outro_app()))
            (self.bt_dividir.add_css_class if self.dividido else self.bt_dividir.remove_css_class)("ativo")

    PAGINAS_SPLIT = ("casa", "cameras", "links")  # paginas da central que dividem a tela pela barra

    def _pagina_divisivel(self):
        """Casa / Cameras / Links em tela cheia (paginas da propria central)."""
        if getattr(self, "dividido", False) or getattr(self, "_app_cheio", None) or not hasattr(self, "pilha"):
            return None
        p = self.pilha.get_visible_child_name()
        if p == "casa" and not getattr(self, "casa_cheia", False):
            return None
        return p if p in self.PAGINAS_SPLIT else None

    def _outro_app(self):
        """Quem fica na outra metade ao dividir a partir de uma pagina da central (a central so pode ocupar uma
        metade): o app que esta tocando, senao o ultimo aberto em tela cheia, senao qualquer app aberto."""
        abertos = app_ids_abertos()
        aberto = lambda i: i in APP_RX and any(rx_casa(APP_RX[i], a) for a in abertos)
        for i in (self._ident_tocando(), getattr(self, "_ult_app", None)):
            if i and aberto(i):
                return i
        return next((i for i in APP_RX if aberto(i)), None)

    def _escolhe_outro(self, pag):
        """Dividir com Casa / Cameras / Links na tela: a outra metade nao e mais o YT Music na marra - abre a
        escolha de apps (como no lancador da metade livre) e o escolhido vai para a metade de cima."""
        if not hasattr(self, "esc_win"):
            w = self._janela_overlay("escolha-metade", "casa-janela")
            sobre = Gtk.Overlay()
            fundo = Gtk.Box(hexpand=True, vexpand=True)
            fundo.add_css_class("fundo-pin")
            g = Gtk.GestureClick()
            g.connect("released", lambda *_: self._esconde_suave(self.esc_win))
            fundo.add_controller(g)
            sobre.set_child(fundo)
            p = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, valign=Gtk.Align.START, margin_top=40,
                        margin_start=12, margin_end=12)
            p.add_css_class("rp-painel")
            if not RETRATO:  # deitada: painel centrado, da largura da grade (nao a tela toda)
                p.set_halign(Gtk.Align.CENTER)
                p.set_size_request(780, -1)
                p.set_margin_top(70)
            p.add_controller(Gtk.GestureClick())
            cab = Gtk.Box(spacing=10)
            self.esc_tit = Gtk.Label(xalign=0, hexpand=True, wrap=True)
            self.esc_tit.add_css_class("data")
            cab.append(self.esc_tit)
            cab.append(botao_redondo("close", lambda: self._esconde_suave(self.esc_win), "pequeno"))
            p.append(cab)

            class Escolha:  # a grade chama abrir(): aqui abrir = escolher o app da outra metade
                def __init__(s_):
                    s_.c = self

                def abrir(s_, ident):
                    self._outro_escolhido(ident)

                def __getattr__(s_, n):
                    return getattr(self, n)
            self.esc_g = apps_central.GradeApps(Escolha(), self.cat, cols=3 if RETRATO else 4, linhas=2, largura=672 if RETRATO else 750,
                                                filtro=lambda a: a.redim and not a.pagina and bool(a.cmd or a.id in APP_RX))
            self.grades.append(self.esc_g)
            p.append(self.esc_g.raiz)
            sobre.add_overlay(p)
            w.set_child(sobre)
            self.esc_win = w
        self._esc_pag = pag
        nomes = {"casa": "Casa", "cameras": "Câmeras", "links": "Links"}
        self.esc_tit.set_text(f"Escolha o app que fica junto com {nomes.get(pag, pag)}")
        self.esc_g.monta()
        self._mostra_suave(self.esc_win)

    def _outro_escolhido(self, ident):
        if hasattr(self, "esc_win"):  # (arrastado direto para a metade: a escolha nem chegou a abrir)
            self._esconde_suave(self.esc_win)
        pag = self._esc_pag
        rx = APP_RX.get(ident)
        if rx and any(rx_casa(rx, a) for a in app_ids_abertos()):
            self._dividir_pagina(pag, ident)
            return
        # ainda fechado: abre em segundo plano e divide quando a janela existir
        app = self.cat.apps.get(ident)
        interno = next((a for a in APPS if a[0] == ident), None)
        cmd = interno[4] if interno else (app.cmd if app else None)
        if not cmd or not shutil.which(cmd[0]):
            self._aviso(f"{self._nome_app(ident)} não está instalado", 2.5, "download")
            return
        self._aviso(f"Abrindo {self._nome_app(ident)}…", 3, "hourglass_top")
        log = open(f"/var/log/multimidia/app-{ident}.log", "ab")
        env = {k: v for k, v in os.environ.items() if k != "LD_PRELOAD"}
        subprocess.Popen(cmd, stdout=log, stderr=log, start_new_session=True, env=env)
        t0 = time.time()

        def espera():
            if any(rx_casa(APP_RX.get(ident, "^$"), a) for a in app_ids_abertos()):
                sway("workspace", "inicio")
                GLib.timeout_add(400, lambda: (self._dividir_pagina(pag, ident), False)[1])
                return False
            return time.time() - t0 < 15
        GLib.timeout_add(300, espera)

    def _dividir_com(self, atual, novo, lado):
        """App em tela cheia + outro app (menu do app na barra > Metade de cima / de baixo): a foto da tela encolhe
        para a metade do que ja estava ali e o novo entra pelo outro lado. Uma transicao so."""
        if self.dividido or getattr(self, "_trans", None) or atual == novo:
            return False
        interno = next((a for a in APPS if a[0] == novo), None)
        app = self.cat.apps.get(novo)
        cmd = interno[4] if interno else (app.cmd if app else None)
        if not cmd or not shutil.which(cmd[0]):
            return False
        rx = APP_RX.get(novo)
        frio = not any(rx_casa(rx or "^$", a) for a in app_ids_abertos())
        if frio:  # ainda fechado: abre por tras (a capa segura ate a janela dele aparecer)
            log = open(f"/var/log/multimidia/app-{novo}.log", "ab")
            env = {k: v for k, v in os.environ.items() if k != "LD_PRELOAD"}
            subprocess.Popen(cmd, stdout=log, stderr=log, start_new_session=True, env=env)
        outro = "baixo" if lado == "cima" else "cima"
        u = self._util()
        self.dividido, self._div = True, 0.5
        self.metades = {lado: novo, outro: atual}
        auto = LS is not None
        self._util_fixo = TELA_H if auto else None
        y_c, h_c = self._geo("cima")
        y_b, h_b = self._geo("baixo")
        alvos = self._alvos_divisao()
        self._util_fixo = None
        k = u / (TELA_H if auto else u)

        def muda():
            if auto:
                self._barra_auto_liga(True)
                self._barra_doca_esconde()
            self._livre = None
            self._foco_metade = novo
            self._poe_na_metade(novo, lado)  # monta assim que a janela do novo existir
            self._mostra_divisor(True)
            self._atualiza_bt_dividir()
        yn, hn = (y_c, h_c) if lado == "cima" else (y_b, h_b)
        ya, ha = (y_b, h_b) if lado == "cima" else (y_c, h_c)
        entra = self._ret_borda(False, u) if lado == "cima" else self._ret_borda(True, u)
        self._transicao([(self._cheia(u), self._cheia(u)), (None, entra)],
                        [(self._cheia(u), self._ret_k(ya, ha, k)), (None, self._ret_k(yn, hn, k))],
                        muda, alvos, limite=12 if frio else 0.5)
        return True

    def grupo_valido(self):
        """O grupo da barra (ultima tela dividida com dois apps), se os dois ainda estao abertos."""
        g = getattr(self, "_grupo", None)
        if not g:
            return None
        abertos = app_ids_abertos()
        vivo = lambda i: any(rx_casa(APP_RX.get(i) or (self.cat.apps[i].rx if i in self.cat.apps else None) or "^$", a)
                             for a in abertos)
        if not (vivo(g["cima"]) and vivo(g["baixo"])):
            return None
        return g

    def abre_grupo(self):
        """Tocar no grupo da barra: volta a mesma tela dividida (mesma ordem e posicao da barrinha)."""
        g = self.grupo_valido()
        if not g or getattr(self, "_trans", None):
            return
        if self.dividido and {self.metades.get("cima"), self.metades.get("baixo")} == {g["cima"], g["baixo"]}:
            return
        self.fechar_flutuante()
        rapida_ui.fecha_tudo(self)
        if hasattr(self, "drawer") and self.drawer.aberto():
            self.drawer.fecha()
        if self.dividido or any(self.metades.values()):
            self._recoloca_apps()
        self._casa_volta()
        self._app_cheio = None
        u = self._util()
        self.dividido, self._div = True, g.get("div", 0.5)
        self.metades = {"cima": g["cima"], "baixo": g["baixo"]}
        auto = LS is not None
        self._util_fixo = TELA_H if auto else None
        y_c, h_c = self._geo("cima")
        y_b, h_b = self._geo("baixo")
        alvos = self._alvos_divisao()
        self._util_fixo = None
        k = u / (TELA_H if auto else u)

        def muda():
            if auto:
                self._barra_auto_liga(True)
                self._barra_doca_esconde()
            self._livre = None
            self._foco_metade = g["cima"]
            self._monta_divisao()
            self._mostra_divisor(True)
            self._atualiza_bt_dividir()
            GLib.idle_add(self._atualiza_barra)
        self._transicao([(None, self._ret_borda(False, u)), (None, self._ret_borda(True, u))],
                        [(None, self._ret_k(y_c, h_c, k)), (None, self._ret_k(y_b, h_b, k))],
                        muda, alvos)

    def separa_grupo(self):
        self._grupo = None
        self._atualiza_barra()

    def _dividir_pagina(self, pag, outro=None, foto_app=False):
        """Barra, com Casa / Cameras / Links em tela cheia: a pagina desce para a metade de baixo (no modelo de
        metade) e o app escolhido sobe para a de cima."""
        if outro is None:
            self._escolhe_outro(pag)
            return
        if self.dividido or getattr(self, "_trans", None):
            return
        # lado da pagina: embaixo (padrao) ou o que o menu do app pediu ("Metade de cima")
        lp = getattr(self, "_lado_pag", None) or "baixo"
        self._lado_pag = None
        la = "cima" if lp == "baixo" else "baixo"
        u = self._util()
        self.dividido, self._div = True, 0.5
        self.metades = {la: outro, lp: None}
        auto = LS is not None
        self._util_fixo = TELA_H if auto else None
        y_c, h_c = self._geo("cima")
        y_b, h_b = self._geo("baixo")
        alvos = self._alvos_divisao()
        self._util_fixo = None
        k = u / (TELA_H if auto else u)

        def muda():
            if pag == "casa" and self.casa_cheia:
                self._casa_para_flutuante()  # (ela mostra a barra: antes de a barra se esconder na tela dividida)
            if auto:
                self._barra_auto_liga(True)
                self._barra_doca_esconde()  # por baixo da capa: a doca do inicio sai de vista
            if pag == "casa":
                self._casa_na_metade(lp)
            else:
                self._pagina_na_metade(pag, lp)
            self._monta_divisao()
            self._mostra_divisor(True)
            self._atualiza_bt_dividir()
        # a foto da pagina vai para a metade dela; o app entra pelo outro lado
        # (foto_app: quem estava na tela era o APP - a foto vai para a metade dele e a pagina entra)
        ya, ha = (y_c, h_c) if la == "cima" else (y_b, h_b)
        yp, hp = (y_b, h_b) if la == "cima" else (y_c, h_c)
        if foto_app:
            entra = self._ret_borda(False, u) if lp == "cima" else self._ret_borda(True, u)
            self._transicao([(self._cheia(u), self._cheia(u)), (None, entra)],
                            [(self._cheia(u), self._ret_k(ya, ha, k)), (None, self._ret_k(yp, hp, k))],
                            muda, alvos)
            return
        entra = self._ret_borda(False, u) if la == "cima" else self._ret_borda(True, u)
        self._transicao([(None, entra), (self._cheia(u), self._cheia(u))],
                        [(None, self._ret_k(ya, ha, k)), (self._cheia(u), self._ret_k(yp, hp, k))],
                        muda, alvos)

    def bt_dividir_clicado(self):
        if not self.dividido:
            pag = self._pagina_divisivel()
            if pag and not self._app_cheio:
                self._dividir_pagina(pag)
                return
            self.dividir()
            return
        app = self.metades.get("cima") or self.metades.get("baixo")  # o de cima; se ali for o relogio, o outro
        if getattr(self, "_trans", None):
            return
        self.sair_divisao(app) if app else self.inicio()

    # ---- barrinha entre os apps (pilula: arrastar = redimensionar, tocar = menu) + bordas redondas
    def _divisor(self):
        import cairo
        R, VAO = self.RAIO, self.VAO
        self.div_alt = VAO + 2 * R
        self.div_win = self._janela_overlay("divisor", "casa-janela")
        if LS:  # em pe: faixa deitada (ancorada no alto, desce pela margem); deitada: faixa em pe (anda pela esquerda)
            LS.set_layer(self.div_win, LS.Layer.TOP)
            for borda, sim in ((LS.Edge.TOP, True), (LS.Edge.BOTTOM, not RETRATO), (LS.Edge.LEFT, True),
                               (LS.Edge.RIGHT, RETRATO)):
                LS.set_anchor(self.div_win, borda, sim)
        area = (Gtk.DrawingArea(content_height=self.div_alt, hexpand=True) if RETRATO else
                Gtk.DrawingArea(content_width=self.div_alt, vexpand=True))

        def desenha(_a, cr, W, H):
            cr.set_source_rgb(0, 0, 0)
            if not RETRATO:  # deitada: vao em pe, cantos da direita do app da esquerda e da esquerda do outro
                cr.rectangle(R, 0, VAO, H)
                cr.fill()
                for x, y, cx, cy in ((0, 0, 0, R), (0, H - R, 0, H - R), (W - R, 0, W, R), (W - R, H - R, W, H - R)):
                    mascara_canto(cr, x, y, cx, cy, R)
                cr.set_source_rgba(1, 1, 1, 0.85)
                x, y, w, h = R + VAO / 2 - 3, H / 2 - 34, 6, 68
                cr.new_sub_path()
                cr.arc(x + 3, y + 3, 3, math.pi, 2 * math.pi)
                cr.arc(x + 3, y + h - 3, 3, 0, math.pi)
                cr.close_path()
                cr.fill()
                return
            cr.rectangle(0, R, W, VAO)  # o vao entre os apps
            cr.fill()
            for x, y, cx, cy in ((0, 0, R, 0), (W - R, 0, W - R, 0),            # cantos de baixo do app de cima
                                 (0, H - R, R, H), (W - R, H - R, W - R, H)):  # cantos de cima do app de baixo
                mascara_canto(cr, x, y, cx, cy, R)
            cr.set_source_rgba(1, 1, 1, 0.85)  # pilula
            x, y, w, h = W / 2 - 34, R + VAO / 2 - 3, 68, 6
            cr.new_sub_path()
            cr.arc(x + 3, y + 3, 3, math.pi / 2, 3 * math.pi / 2)
            cr.arc(x + w - 3, y + 3, 3, -math.pi / 2, math.pi / 2)
            cr.close_path()
            cr.fill()
        area.set_draw_func(desenha)
        g = Gtk.GestureDrag()
        estado = {}

        def comeca(_g, x, y):
            estado.update(y0=y if RETRATO else x, movido=False)

        def mexe(_g, dx, dy):
            if not RETRATO:
                dy = dx  # deitada: a barrinha anda na horizontal
            if abs(dy) > 6 and not estado.get("movido"):
                estado["movido"] = True
                self._captura()
                estado["antes"] = {m: self._geo(m) for m in ("cima", "baixo")}
            if not estado.get("movido"):
                return
            self._arrastando = True
            yd = self._div_topo + estado["y0"] + dy  # posicao absoluta do dedo = centro da barrinha
            u = self._eixo()
            em_cima = self._min_metade("cima") + self.VAO // 2
            em_baixo = self._min_metade("baixo") + self.VAO // 2
            yd = max(em_cima, min(u - em_baixo, yd))  # nenhum app espremido alem do minimo dele
            self._div = yd / u
            self._previa_metades(estado["antes"])
            self._previa_mostra()

        def termina(_g, _dx, _dy):
            self._arrastando = False
            if estado.get("movido"):
                self._reposiciona()
                # a foto esticada so sai quando os apps ja redesenharam no tamanho novo
                self._trans = {"fase": "espera", "fim": None}
                self._trans_espera(self._trans, self._alvos_divisao(), 1.6)
            else:
                self._menu_divisor(area)
        g.connect("drag-begin", comeca)
        g.connect("drag-update", mexe)
        g.connect("drag-end", termina)
        area.add_controller(g)
        self.div_win.set_child(area)
        self.div_area = area

        # bordas redondas de fora: no alto da tela (app de cima) e em cima da barra (app de baixo)
        self.cantos_win = []
        for borda in ("topo", "base"):
            w = self._janela_overlay("cantos", "casa-janela")
            if LS:
                LS.set_layer(w, LS.Layer.TOP)
                LS.set_anchor(w, LS.Edge.TOP if borda == "topo" else LS.Edge.BOTTOM, True)
                LS.set_anchor(w, LS.Edge.BOTTOM if borda == "topo" else LS.Edge.TOP, False)
            a = Gtk.DrawingArea(content_height=R, hexpand=True)

            def cantos(_a, cr, W, H, borda=borda):
                cy = R if borda == "topo" else 0
                for x, cx in ((0, R), (W - R, W - R)):
                    mascara_canto(cr, x, 0, cx, cy, R)
            a.set_draw_func(cantos)
            w.set_child(a)
            self.cantos_win.append(w)

    def _previa(self):
        """Por cima de tudo durante dividir/redimensionar/maximizar: a foto desfocada da tela, esticada
        para o tamanho novo de cada metade. Esconde as trocas do sway (nada de fundo aparecendo)."""
        import cairo
        self.prev_win = self._janela_overlay("previa", "casa-janela")
        if LS:  # a capa ocupa SEMPRE a tela toda (antes encolhia com a barra, atrasada: sobrava faixa preta)
            LS.set_exclusive_zone(self.prev_win, -1)
        a = Gtk.DrawingArea(hexpand=True, vexpand=True)
        self._quadros = []  # [(origem (x,y,w,h) na foto | None, destino (x,y,w,h))]

        def desenha(_a, cr, W, H):
            # altura livre AGORA (o resto e a barra fixa, que continua aparecendo por baixo da capa)
            hu = min(H, self._util())
            foto = getattr(self, "_foto", None)
            corte = getattr(self, "_capa_corte", False)
            if getattr(self, "_fundo", True) and corte:
                # mostrar/ocultar barra: fundo da central embaixo de tudo (nada de faixa preta ou pedaco velho da
                # foto) e, se a barra vai aparecer, a faixa dela ja no lugar
                tema.pinta_fundo(cr)
                hb = getattr(self, "_capa_barra", 0)
                if hb:
                    cr.set_source_rgba(*tema.cor("#040d2b"), 0.94)  # a cor da barra no tema atual
                    cr.rectangle(0, H - hb, W, hb)
                    cr.fill()
            elif getattr(self, "_fundo", True):  # capa da tela toda; so numa metade, o resto fica transparente
                cr.set_source_rgb(0, 0, 0)
                cr.paint()
                if hu < H and foto is not None:
                    # faixa da barra: a barra da FOTO (antes ficava transparente; se a barra sumia no meio da troca,
                    # aparecia o que estava por baixo dela - a tela inicial)
                    if getattr(self, "_foto_sup", None) is None:
                        sup = cairo.ImageSurface(cairo.FORMAT_RGB24, foto.get_width(), foto.get_height())
                        c2 = cairo.Context(sup)
                        Gdk.cairo_set_source_pixbuf(c2, foto, 0, 0)
                        c2.paint()
                        self._foto_sup = sup
                    cr.save()
                    cr.rectangle(0, hu, W, H - hu)
                    cr.clip()
                    s = W / foto.get_width()
                    cr.scale(s, s)
                    cr.set_source_surface(self._foto_sup, 0, 0)
                    cr.get_source().set_filter(cairo.FILTER_BILINEAR)
                    cr.paint()
                    cr.restore()
            foto = getattr(self, "_foto", None)
            if foto is not None and getattr(self, "_foto_sup", None) is None:
                sup = cairo.ImageSurface(cairo.FORMAT_RGB24, foto.get_width(), foto.get_height())
                c2 = cairo.Context(sup)
                Gdk.cairo_set_source_pixbuf(c2, foto, 0, 0)
                c2.paint()
                self._foto_sup = sup
            esc = TELA_W / foto.get_width() if foto else 1
            r = self.RAIO
            # os quadros foram calculados para a altura livre do comeco da transicao; se a barra mudou de altura
            # no meio (ex.: a linha da faixa some ao dividir), estica para a altura real - nada de faixa preta
            u0 = getattr(self, "_quadros_u", None) or hu
            k = 1 if getattr(self, "_capa_abs", False) else (hu / u0 if u0 else 1)
            for q in self._quadros:
                origem, (x, y, w, h) = q[0], q[1]
                y, h = y * k, h * k
                texto = q[2] if len(q) > 2 else None
                if w < 2 or h < 2:
                    continue
                r = min(self.RAIO, w / 2, h / 2)
                cr.save()
                cr.new_sub_path()
                cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
                cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
                cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
                cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
                cr.close_path()
                cr.clip()
                if foto and origem and corte:  # sem esticar: a foto so desliza e e recortada no tamanho novo
                    ox, oy, ow, oh = (v / esc for v in origem)
                    cr.translate(x, y)
                    cr.scale(esc, esc)
                    # so a metade antiga (nada da outra metade / da barra); se a metade cresce, a borda dela se
                    # estende (EXTEND_PAD: o fundo do app continua, sem mostrar o que estava em volta)
                    sub = self._foto_sup.create_for_rectangle(ox, oy, max(1, ow), max(1, oh))
                    cr.set_source_surface(sub, 0, 0)
                    cr.get_source().set_extend(cairo.EXTEND_PAD)
                    cr.get_source().set_filter(cairo.FILTER_GOOD)
                    cr.paint()
                elif foto and origem:
                    ox, oy, ow, oh = (v / esc for v in origem)
                    cr.translate(x, y)
                    cr.scale(w / max(1, ow), h / max(1, oh))
                    cr.set_source_surface(self._foto_sup, -ox, -oy)
                    cr.get_source().set_filter(cairo.FILTER_BILINEAR)  # foto pequena ampliada = desfoque
                    cr.paint()
                else:
                    tema.pinta_fundo(cr)  # o fundo da central (papel de parede / noturno), nao mais sempre azul
                cr.restore()
                if texto:  # ex.: "Abrindo Chromium…" na metade onde o app vai aparecer
                    cr.save()
                    cr.select_font_face("Noto Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                    cr.set_font_size(26)
                    ext = cr.text_extents(texto)
                    cr.move_to(x + (w - ext.width) / 2 - ext.x_bearing, y + h / 2 - ext.height / 2 - ext.y_bearing)
                    cr.set_source_rgba(1, 1, 1, 0.92)
                    cr.show_text(texto)
                    cr.restore()
        a.set_draw_func(desenha)
        self.prev_win.set_child(a)
        self.prev_area = a
        self.prev_win.set_opacity(0)

    def _captura(self, desfoque=True):
        """Foto da tela (grim, ~30 ms) com desfoque gaussiano suave (Pillow), sem blocos. desfoque=False: foto
        nitida (crossfade ao abrir/fechar app, como no macOS)."""
        if not desfoque:
            try:
                arq = f"{os.environ.get('XDG_RUNTIME_DIR', '/tmp')}/previa.png"
                subprocess.run(["grim", "-s", "0.5", "-l", "0", arq], timeout=2, check=True)
                self._foto_sup = None
                self._foto = GdkPixbuf.Pixbuf.new_from_file(arq)
            except Exception as e:
                print("previa:", e, flush=True)
                self._foto = None
            return
        try:
            from PIL import Image, ImageFilter
            arq = f"{os.environ.get('XDG_RUNTIME_DIR', '/tmp')}/previa.ppm"
            # a foto ja sai em 1/3 do tamanho (240 x 427): menos para copiar e desfocar, a capa entra antes
            subprocess.run(["grim", "-s", "0.3334", "-t", "ppm", arq], timeout=2, check=True)
            im = Image.open(arq).convert("RGB")
            im = im.filter(ImageFilter.GaussianBlur(9)).point(lambda v: v * 88 // 100)  # levemente escura
            dados = GLib.Bytes.new(im.tobytes())
            self._foto_sup = None
            self._foto = GdkPixbuf.Pixbuf.new_from_bytes(dados, GdkPixbuf.Colorspace.RGB, False, 8,
                                                         im.width, im.height, im.width * 3)
        except Exception as e:
            print("previa:", e, flush=True)
            self._foto = None

    def _previa_metades(self, antes):
        """Cada metade: a foto do lugar antigo esticada para o lugar novo."""
        self._quadros = [(self._ret(*antes[m]), self._ret(*self._geo(m))) for m in ("cima", "baixo")]

    # ---- transicoes. Antes: passos com temporizador fixo (travavam enquanto o sway/GTK trabalhavam, ~3 fps) e
    #      a capa saia num tempo fixo, antes do app terminar de redimensionar (as coisas apareciam fora do lugar
    #      e depois se ajeitavam). Agora: a capa entra, a mudanca acontece por baixo dela, a animacao anda pelo
    #      relogio de quadros do GTK (pula quadro em vez de ficar lenta) e a capa so sai quando o sway confirma
    #      que cada app ja esta no lugar E ja redesenhou no tamanho novo.
    DUR_ANIM, DUR_FADE = 0.18, 0.1  # curto: o usuario quer tudo imediato

    def _transicao(self, antes, depois, mudanca=None, alvos=None, limite=0.5, regiao=None, foto=True, nitida=False,
                   espera=0.14):
        """antes/depois: listas de quadros (origem na foto | None, destino (x,y,w,h)[, texto]) com o mesmo
        tamanho; alvos: {app: (x,y,w,h)} que precisam estar prontos antes da capa sair; regiao (x,y,w,h): a capa
        so cobre esse pedaco (o resto da tela continua vivo e tocavel)."""
        if getattr(self, "_trans", None):
            self._trans_termina(self._trans)  # uma de cada vez: a anterior acaba na hora
        if foto:
            self._captura(desfoque=not nitida)
        t = {"antes": antes, "depois": depois, "mudanca": mudanca, "fase": "entra", "quadros": 0, "espera": espera}
        self._trans = t
        self._capa_abs = False  # quadros na escala da altura livre (ver desenha); mostrar/ocultar barra: absolutos
        self._capa_corte = False
        self._quadros = list(antes)
        self._quadros_u = self._util()  # altura para a qual os quadros foram calculados (ver desenha)
        self._fundo = regiao is None
        self.prev_win.set_opacity(1)
        t["pronta"] = time.time()
        if not self.prev_win.get_visible():
            self.prev_win.present()
            # a capa acabou de mapear: o sway so a mostra uns quadros depois. Sem esperar, a troca por baixo
            # aparecia antes dela (papel de parede / app esticado na metade ao jogar um app da gaveta)
            t["pronta"] = time.time() + 0.12
        sup = self.prev_win.get_surface()
        if sup:  # durante a troca os toques nao vao para o que esta por baixo da capa
            import cairo
            x, y, w, h = (int(v) for v in (regiao or (0, 0, 4000, 4000)))
            sup.set_input_region(cairo.Region(cairo.RectangleInt(x, y, w, h)))
        self.prev_area.queue_draw()

        def entrou(_w, _clock):  # 2 quadros desenhados: a capa ja cobre a tela, pode mexer por baixo
            t["quadros"] += 1
            if t["quadros"] < 2 or time.time() < t["pronta"] or t.get("fase") != "entra":
                return t.get("fase") == "entra"
            self._trans_muda(t, alvos, limite)
            return False
        self.prev_area.add_tick_callback(entrou)
        GLib.timeout_add(500, lambda: (self._trans_muda(t, alvos, limite), False)[1])  # se o quadro nao vier

    def _trans_muda(self, t, alvos, limite):
        if t.get("fase") != "entra" or self._trans is not t:
            return
        t["fase"] = "anima"
        try:
            if t["mudanca"]:
                t["mudanca"]()
        except Exception as e:
            import traceback
            traceback.print_exc()
            print("transicao:", e, flush=True)
        antes, depois = t["antes"], t["depois"]
        if [q[1] for q in antes] == [q[1] for q in depois]:  # capa parada (nada se move): sem os 0,2 s de animacao
            self._trans_espera(t, alvos, limite)
            return
        t0 = {}

        def interp(a, b, e):
            return tuple(int(round(p + (q - p) * e)) for p, q in zip(a, b))

        def acaba():  # o fim da animacao, uma vez so (pelo quadro ou pelo relogio de seguranca)
            if self._trans is not t or t.get("anim_fim"):
                return False
            t["anim_fim"] = True
            self._quadros = [(qd[0] or qa[0], qd[1]) + tuple(qd[2:]) for qa, qd in zip(antes, depois)]
            self.prev_area.queue_draw()
            self._trans_espera(t, alvos, limite)
            return False
        # se o compositor parar de mandar quadros (app grande se redimensionando), a animacao nao fica presa:
        # termina no tempo dela de qualquer jeito
        GLib.timeout_add(int((self.DUR_ANIM + 0.06) * 1000), acaba)

        def anima(_w, clock):
            if self._trans is not t or t.get("anim_fim"):
                return False
            agora = clock.get_frame_time() / 1e6
            t0.setdefault("t", agora)
            p = min(1.0, (agora - t0["t"]) / self.DUR_ANIM)
            e = 1 - (1 - p) ** 3  # rapido no comeco, desacelera no fim
            self._quadros = [(qd[0] or qa[0], interp(qa[1], qd[1], e)) + tuple(qd[2:])
                             for qa, qd in zip(antes, depois)]
            self.prev_area.queue_draw()
            if p >= 1:
                acaba()
                return False
            return True
        self.prev_area.add_tick_callback(anima)

    def _trans_espera(self, t, alvos, limite):
        """Espera os apps ficarem prontos (lugar certo + desenhados no tamanho novo), depois o fade."""
        t["fase"] = "espera"
        fim = time.time() + limite
        if self.dividido and any(self.metades.values()):
            # cutucao de foco (o Chromium so se ajeita ao ser ativado de novo) ja agora, embaixo da capa
            self._cutuca_apps()
            t["cutuca"] = time.time()
        visto = {}  # estado de cada app entre uma conferida e outra

        def confere():
            if self._trans is not t:
                return False
            # depois do cutucao de foco o app ja se ajeitou (o Chromium nunca informa o tamanho certo: esperava o
            # limite inteiro a toa)
            cutucado = t.get("cutuca") and time.time() - t["cutuca"] > 0.35
            if alvos and time.time() < fim and not cutucado and not self._apps_prontos(alvos, visto):
                return True
            # um quadro do app ja na tela; sem apps para conferir, o tempo do sway/GTK redesenharem (~0,19 s no total)
            atraso = 70 if alvos else int(t.get("espera", 0.14) * 1000)
            if t.get("cutuca"):  # a capa so sai com o app ja ajeitado pelo cutucao (devolve o foco em 0,12 s)
                atraso = max(atraso, int((t["cutuca"] + 0.32 - time.time()) * 1000))
            GLib.timeout_add(atraso, lambda: (self._trans_sai(t), False)[1])
            return False
        GLib.timeout_add(50, confere)

    def _trans_sai(self, t):
        if self._trans is not t:
            return
        t["fase"] = "sai"
        t0 = {}

        def fade(_w, clock):
            if self._trans is not t:
                return False
            agora = clock.get_frame_time() / 1e6
            t0.setdefault("t", agora)
            p = min(1.0, (agora - t0["t"]) / self.DUR_FADE)
            self.prev_win.set_opacity(1 - p)
            if p >= 1:
                self._trans_termina(t)
                return False
            return True
        self.prev_area.add_tick_callback(fade)

    def _trans_termina(self, t):
        if t.get("fase") == "entra":  # a mudanca ainda nao tinha rodado: roda agora
            self._trans_muda(t, None, 0)
        t["fase"] = "fim"
        if self._trans is t:
            self._trans = None
        self.prev_win.set_visible(False)
        self.prev_win.set_opacity(1)

    SEM_AVISO = 0.3  # (gravacao: com 0,15 s o YT ainda aparecia escuro ~3 quadros depois de redimensionar) app que nunca informa o tamanho novo (Electron: YT Music): espera so isso depois de no lugar

    def _apps_prontos(self, alvos, visto=None):
        """Cada app no retangulo pedido e com a superficie dele (geometry) ja no tamanho novo. Apps GTK/Chromium
        atualizam o geometry quando redesenham; o Electron deixa o valor antigo para sempre -> se o geometry nao
        mudou nada desde que a janela chegou no lugar, espera SEM_AVISO e segue."""
        visto = {} if visto is None else visto
        try:
            arvore = json.loads(sway("-t", "get_tree") or "{}")
        except ValueError:
            return False
        nos = []

        def andar(n):
            if n.get("app_id") or (n.get("window_properties") or {}).get("class"):
                nos.append(n)
            for f in n.get("nodes", []) + n.get("floating_nodes", []):
                andar(f)
        andar(arvore)
        for ident, (x, y, w, h) in alvos.items():
            rx = APP_RX.get(ident)
            if not rx:
                continue
            esc = getattr(self, "_con_escolhido", {}).get(ident)  # app com varias janelas: a que esta na metade
            n = next((n for n in nos if n.get("id") == esc), None) or                 next((n for n in nos if rx_casa(rx, n.get("app_id") or
                                                (n.get("window_properties") or {}).get("class") or "")), None)
            if not n:
                return False
            r, g = n.get("rect") or {}, n.get("geometry") or {}
            if (abs(r.get("x", -99) - x) > 3 or abs(r.get("y", -99) - y) > 3 or abs(r.get("width", 0) - w) > 3
                    or abs(r.get("height", 0) - h) > 3):
                visto.pop(ident, None)
                return False
            gwh = (g.get("width", 0), g.get("height", 0))
            if abs(gwh[0] - w) <= 4 and abs(gwh[1] - h) <= 4:
                continue  # ja redesenhou no tamanho novo
            v = visto.setdefault(ident, {"geo": gwh, "desde": time.time()})
            if v["geo"] != gwh or time.time() - v["desde"] < self.SEM_AVISO:
                if v["geo"] != gwh:  # esta mudando: o app informa o tamanho, espera chegar no certo
                    v["geo"], v["desde"] = gwh, time.time() + 99
                return False
        return True

    def _previa_mostra(self, fade=True):
        """Arrastando a barrinha: a foto esticada acompanha o dedo (os toques continuam na barrinha)."""
        self._fundo = True
        self._capa_abs = False
        self._capa_corte = False
        self._quadros_u = self._util()
        if not self.prev_win.get_visible():
            self.prev_win.set_opacity(1)
            self.prev_win.present()
            self._sem_toque(self.prev_win)
        self.prev_area.queue_draw()

    def _sem_toque(self, janela, x=None, w=None):
        """Toques atravessam a janela (fora da pilula). Deitada, x/w sao a posicao/tamanho da pilula na vertical."""
        import cairo
        sup = janela.get_surface()
        if not sup:
            return
        if x is None:
            reg = cairo.Region()
        elif RETRATO:
            reg = cairo.Region(cairo.RectangleInt(int(x), 0, int(w), self.div_alt))
        else:
            reg = cairo.Region(cairo.RectangleInt(0, int(x), self.div_alt, int(w)))
        sup.set_input_region(reg)

    def _cantos_sempre(self):
        """Cantos redondos da tela (os mesmos da tela dividida) em tudo: inicio, apps e paginas."""
        for w in getattr(self, "cantos_win", []):
            w.present()
            self._sem_toque(w)
            w.queue_draw()
        return False

    def _mostra_divisor(self, sim):
        if not hasattr(self, "div_win"):
            return
        if not sim:
            self.div_win.set_visible(False)
            # as bordas redondas de fora (alto da tela e em cima da barra) ficam sempre: o sistema todo arredondado
            return
        u = self._eixo()
        self._div_topo = int(u * self._div) - self.div_alt // 2
        if LS:
            LS.set_margin(self.div_win, LS.Edge.TOP if RETRATO else LS.Edge.LEFT, self._div_topo)
        self.div_win.present()
        meio = (TELA_W if RETRATO else self._util()) / 2
        self._sem_toque(self.div_win, meio - 110, 220)  # so a pilula recebe toque
        for w in self.cantos_win:
            w.present()
            self._sem_toque(w)
        self.div_area.queue_draw()

    def _menu_divisor(self, area):
        """Tocar na pilula: inverter os apps, maximizar ou fechar cada um. Menu estreito (o mesmo da barra /
        gaveta), logo abaixo da pilula - antes um Gtk.Popover que piscava e abria com o ultimo "Fechar" aceso."""
        itens = [("swap_vert" if RETRATO else "swap_horiz", "Inverter apps", self.inverter)]
        if LS:
            if not getattr(self, "_barra_div_fixa", False):
                itens.append(("keyboard_arrow_up", "Mostrar barra", self._alterna_barra_div, False))
            else:
                itens.append(("keyboard_arrow_down", "Ocultar barra", self._alterna_barra_div, False))
        itens[0] = itens[0] + (False,)
        nomes = {i: a.nome for i, a in self.cat.apps.items()}
        idents = [(m, self._ident_metade(m)) for m in ("cima", "baixo")]
        maxi = [("fullscreen", f"Maximizar {nomes.get(i, i)}", (lambda i=i: self.sair_divisao(i)), False)
                for m, i in idents if i and i != "relogio"]
        fecha = []
        for m, ident in idents:
            if not ident:
                continue
            if self.metades.get(m):
                fecha.append(("close", f"Fechar {nomes.get(ident, ident)}", lambda i=ident: self._tira_da_metade(i), True))
            else:
                fecha.append(("close", f"Fechar {nomes.get(ident, ident)}", self._fecha_pagina_metade, True))
        todos = itens + ([None] + maxi if maxi else []) + ([None] + fecha if fecha else [])
        if RETRATO:
            y = self._div_topo + self.div_alt
            appinfo_ui.menu_simples(self, todos, 360, y_abaixo=y + 4, y_acima=self._div_topo - 4)
        else:  # deitada: o menu abre logo abaixo da pilula (no meio da altura), centrado na barrinha
            meio = self._util() // 2
            appinfo_ui.menu_simples(self, todos, self._div_topo + self.div_alt // 2, y_abaixo=meio + 44,
                                    y_acima=meio - 44)

    VAO, RAIO = 10, 18  # vao entre os apps e raio das bordas (como no Android)
    FAIXA = 26  # faixa livre na metade da central, do lado da barrinha

    def _ajusta_pagina(self, h):
        """Links / Casa numa metade: linhas (e paginas) pelo espaco que sobrou."""
        p = getattr(self, "_pag_metade", None)
        if p == "links":
            self.pag_apps["links"].ajusta(h)
        elif p == "casa" and getattr(self, "casa", None) and self._casa_metade:
            self.casa.modo_dividida(h)

    # ---- Casa numa metade (como Cameras / Links)
    def _casa_na_metade(self, metade):
        c = self.casa
        c.fecha_popup()
        if self.casa_win.get_visible():
            self.casa_win.set_visible(False)
        pai = c.raiz.get_parent()
        if pai is not None:
            pai.remove(c.raiz)
        limpa(self.lanc_pag)
        c.raiz.set_hexpand(True)
        c.raiz.set_vexpand(True)
        self.lanc_pag.append(c.raiz)
        self._casa_metade = True
        self._pag_metade = "casa"
        self._mostra_metade(metade, "pagina")

    def _casa_volta(self):
        """O Casa sai da metade e volta para o painel flutuante (com a grade dele)."""
        c = getattr(self, "casa", None)
        if not c or not getattr(self, "_casa_metade", False):
            return
        self._casa_metade = False
        if self._pag_metade == "casa":
            self._pag_metade = None
        pai = c.raiz.get_parent()
        if pai is not None:
            pai.remove(c.raiz)
        self.casa_caixa.append(c.raiz)
        c.modo_dividida(None)

    def _util(self):
        """Altura livre acima da barra. A barra muda de altura (com ou sem a linha da faixa): usa a altura real
        dela (antes era no minimo 100 px e, com a barra compacta de 66 px, a capa deixava uma faixa preta)."""
        if not self.barra.get_visible() or getattr(self, "_barra_auto", False) or getattr(self, "_util_fixo", None):
            return getattr(self, "_util_fixo", None) or TELA_H  # barra escondida / por cima: a tela toda
        return self._util_normal()

    def _util_normal(self):
        """Altura livre com a barra fixa (fora da tela dividida)."""
        ws = getattr(self, "_ws_h", None)
        if ws and self.dividido and self.barra.get_visible():
            return ws  # o que o sway diz que sobra acima da barra (a altura da janela da barra chega atrasada)
        alts = self.__dict__.setdefault("_barra_alts", {})  # altura real vista de cada janela (barra, faixa)

        def alt(nome, w, conta):
            if not conta or w is None:
                return 0
            h = w.get_height() if w.get_mapped() else 0
            if h > 0:
                alts[nome] = h
                return h
            h = alts.get(nome, 0)  # escondida/ainda nao mapeada: a ultima altura de verdade
            if h <= 0:
                ch = w.get_child()
                h = ch.measure(Gtk.Orientation.VERTICAL, TELA_W)[0] if ch else 0
            return h
        h = alt("barra", self.barra, True)
        fw = getattr(self, "faixa_w", None)
        # _prever_faixa: mostrar a barra na tela dividida - a linha da faixa ainda nao apareceu, mas vai aparecer
        h += alt("faixa", fw, fw is not None and (self.barra_l1.get_visible() or getattr(self, "_prever_faixa", False)))
        return TELA_H - (h if h > 0 else 140)

    def _alt_metade(self):
        return self._util() // 2

    def _eixo(self):
        """Comprimento livre no eixo da divisao: em pe a altura acima da barra; deitada a largura da tela."""
        return self._util() if RETRATO else TELA_W

    def _ret(self, p, t):
        """(x, y, w, h) da metade que comeca em p e tem t no eixo da divisao (em pe: y/altura; deitada: x/largura)."""
        return (0, p, TELA_W, t) if RETRATO else (p, 0, t, self._util())

    def _ret_k(self, p, t, k):
        """_ret com a altura na escala k (quadros calculados para a tela toda, desenhados na altura de agora)."""
        return (0, p * k, TELA_W, t * k) if RETRATO else (p, 0, t, self._util())

    def _cheia(self, u=None):
        return (0, 0, TELA_W, self._util() if u is None else u)

    def _ret_borda(self, fim, u):
        """Metade de tamanho zero na borda (onde a metade nova entra): fim = embaixo / a direita."""
        if RETRATO:
            return (0, u if fim else 0, TELA_W, 0)
        return (TELA_W if fim else 0, 0, 0, u)

    def _geo(self, metade):
        """(posicao, tamanho) de cada metade no eixo da divisao, pela posicao da barrinha (self._div = fracao)."""
        u = self._eixo()
        yd = int(u * self._div)
        if metade == "cima":
            return 0, yd - self.VAO // 2
        y = yd + self.VAO // 2
        return y, u - y

    def _poe_na_metade(self, ident, metade, tentativas=120):
        """Espera a janela do app existir e monta a divisao com ele na metade dele."""
        if self.metades.get(metade) != ident:
            return False  # enquanto abria, o usuario foi para outro lugar
        rx = APP_RX.get(ident)
        if not rx or not any(rx_casa(rx, a) for a in app_ids_abertos()):
            if tentativas > 0:  # o app ainda esta abrindo: confere de novo logo (a capa esconde a espera)
                GLib.timeout_add(150, lambda: (self._poe_na_metade(ident, metade, tentativas - 1), False)[1])
            else:  # nunca abriu: a metade volta a oferecer os apps
                self._metade_vazia(ident)
            return False
        self._foco_metade = ident
        self._monta_divisao()
        return False

    def _tira_da_metade(self, ident):
        """Menu da barrinha > Fechar: o app sai da metade (continua tocando no espaco dele) e ela volta a
        oferecer os apps."""
        self._metade_vazia(ident)

    def _metade_vazia(self, ident):
        """O app de uma metade fechou, morreu ou foi tirado: a tela continua dividida e aquela metade volta
        para "Escolha um app para esta metade" (se a outra metade tambem estiver vazia, volta ao inicio)."""
        m = next((m for m, i in self.metades.items() if i == ident), None)
        if not m or not self.dividido:
            return False
        outra = self.metades["baixo" if m == "cima" else "cima"]
        if outra is None:
            self.inicio()
            return False
        self.metades[m] = None
        self.sair_divisao(outra)  # o que sobrou estica sozinho para a tela toda
        return False

    def _relogio_na_metade(self, m):
        """O relogio (app do drawer) entra no lugar do app daquela metade."""
        if not self.dividido or not self.metades.get(m):
            return
        self.metades[m] = None
        y, h = self._geo(m)
        meia = self._ret(y, h)

        def muda():
            self._mostra_metade(m, "relogio")  # a metade que ficou livre mostra o relogio
            self._monta_divisao()
            self._mostra_divisor(True)
        # sem foto (a janela ja sumiu): a metade fica azul (a mesma cor do lancador que vai aparecer ali) so o tempo
        # do sway remontar (~0,2 s); nao espera a outra metade, que nem saiu do lugar - antes o azul ficava ate 1 s
        self._transicao([(None, meia)], [(None, meia)], muda, None, regiao=meia, foto=False)
        return False

    def _regista_rx(self):
        for a in self.cat.apps.values():
            if a.rx:
                APP_RX[a.id] = a.rx

    def reconstroi_grades(self, exceto=None):
        self._regista_rx()
        for g in self.grades:
            if g is not exceto:
                g.monta()

    def _nome_app(self, ident):
        a = self.cat.apps.get(ident)
        return a.nome if a else ident

    def _linhas_apps(self, por_linha=3):
        """Atalhos em linhas centralizadas (a ultima linha, incompleta, tambem fica no meio)."""
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=26, halign=Gtk.Align.CENTER)
        for i in range(0, len(APPS), por_linha):
            linha = Gtk.Box(spacing=40, halign=Gtk.Align.CENTER)
            for ident, nome, ic, cor, _cmd, _aid in APPS[i:i + por_linha]:
                linha.append(self._tile(ident, nome, ic, cor))
            col.append(linha)
        return col

    def _mostra_metade(self, metade, vista="relogio"):
        """Metade livre da tela dividida: o relogio; tocando nela, os atalhos (o escolhido abre ali)."""
        self._livre = metade
        if vista in ("pagina", "relogio"):
            self._garante_min(metade, vista)
        _x, _y, w_m, h = self._tile_metade(metade)
        if not RETRATO:  # deitada: o relogio/atalhos da metade seguem a largura dela (a altura e sempre a toda)
            h = int(min(h, w_m) * 0.62)  # card em pe (relogio em cima do player): cabe nos 720
        self._alvo = metade if vista == "apps" else None
        # a propria janela da central e a metade (tiled no sway): o conteudo ocupa a janela toda
        self.lanc_espaco.set_size_request(-1, 0)
        self.lanc_conteudo.set_size_request(-1, -1)
        self.lanc_conteudo.set_vexpand(True)
        # faixa livre do lado da barrinha (alca + cantos redondos): nada da metade fica embaixo dela
        cam = vista == "pagina" and getattr(self, "_pag_metade", None) == "cameras"
        if not RETRATO:  # deitada: a faixa livre fica do lado da barrinha (direita da esquerda, esquerda da direita)
            self.lanc_conteudo.set_margin_top(0)
            self.lanc_conteudo.set_margin_bottom(0)
            self.lanc_conteudo.set_margin_end(self.FAIXA if metade == "cima" else 0)
            self.lanc_conteudo.set_margin_start(self.FAIXA if metade == "baixo" else 0)
        elif cam:  # Cameras: borda de cima maior nas duas metades (em cima, a de baixo ficava maior que a de cima)
            self.lanc_conteudo.set_margin_top(self.FAIXA)
            self.lanc_conteudo.set_margin_bottom(6 if metade == "cima" else 0)
        else:
            self.lanc_conteudo.set_margin_top(self.FAIXA if metade == "baixo" else 0)
            self.lanc_conteudo.set_margin_bottom(self.FAIXA if metade == "cima" else 0)
        if vista != "pagina":
            self._casa_volta()
            self._pag_metade = None
        self._escala_metade(h)
        if vista == "pagina" and self.lanc_pag_med._h:  # mesma altura de antes: o Medidor nao avisa de novo
            self._ajusta_pagina(self.lanc_pag_med._h)
        self.lanc_pilha.set_visible_child_name(vista)
        cam = vista == "pagina" and getattr(self, "_pag_metade", None) == "cameras"
        (self.lanc_raiz.add_css_class if cam else self.lanc_raiz.remove_css_class)("com-cam")
        self.pilha.set_visible_child_name("lancador")
        GLib.idle_add(self._atualiza_barra)

    def _nao_redimensiona(self):
        self.lanc_titulo.set_text("Esse app não suporta redimensionamento")
        GLib.timeout_add(2500, lambda: (self.lanc_titulo.set_text("Escolha um app para esta metade"), False)[1])

    def _escala_metade(self, h):
        """Relogio e atalhos da metade livre acompanham o tamanho dela (ao arrastar a barrinha)."""
        f = max(0.35, min(1.0, h / 570))
        if getattr(self, "_escala_f", None) == round(f, 2):
            return
        self._escala_f = round(f, 2)
        css = (f".lanc .relogio {{ font-size: {int(104 * f)}px; }}"  # coluna de ~330 px ao lado do player
               f".lanc .data {{ font-size: {max(13, int(24 * f))}px; }}"
               f".lanc .rel-card-hora {{ font-size: {max(56, min(112, int(116 * f)))}px; }}"  # cresce com a metade
               f".lanc .rel-card-data {{ font-size: {max(15, int(22 * f))}px; }}"
               f".lanc .circulo {{ min-width: {int(112 * f)}px; min-height: {int(112 * f)}px; }}"
               f".lanc .circulo .icone {{ font-size: {int(58 * f)}px; }}"
               f".lanc .tile-nome {{ font-size: {max(12, int(22 * f))}px; margin-top: {int(12 * f)}px; }}"
               f".lanc .tile {{ padding: {int(10 * f)}px {int(14 * f)}px; }}")
        if not hasattr(self, "_escala_prov"):
            self._escala_prov = Gtk.CssProvider()
            Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self._escala_prov,
                                                      Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 3)
        self._escala_prov.load_from_data(css.encode())
        if hasattr(self, "rel_card_hora"):  # relogio do card: tamanho direto no texto (o CSS nao vencia)
            for lbl, px in ((self.rel_card_hora, max(56, min(112, int(116 * f)))),
                            (self.rel_card_data, max(15, int(22 * f)))):
                at = Pango.AttrList()
                at.insert(Pango.attr_size_new_absolute(px * Pango.SCALE))
                lbl.set_attributes(at)
        self.lanc_dica.set_visible(False)  # a dica saiu (sem escolha de apps na metade)
        if hasattr(self, "lanc_g"):
            self.lanc_g.espaco(f)
        if hasattr(self, "lanc_player"):  # capa do player encolhe junto (botoes e tempo sempre inteiros)
            cw = max(160, int(300 * f))
            self.lanc_player.capa.tamanho(cw, cw * 9 // 16)

    def _pagina_lancador(self):
        raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        raiz.add_css_class("lanc-raiz")
        raiz.add_css_class("pagina-vidro")  # relogio da tela dividida: fundo solido do tema, sem o papel
        self.lanc_raiz = raiz
        self.lanc_espaco = Gtk.Box()
        raiz.append(self.lanc_espaco)
        self.lanc_conteudo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.lanc_conteudo.add_css_class("lanc")
        # vhomogeneous=False: a metade tem a altura da vista na tela - antes o relogio (mais alto) deixava a janela
        # maior que a metade e o sway cortava o rodape das Cameras
        self.lanc_pilha = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=150,
                                    vhomogeneous=False,
                                    vexpand=True)
        # "Relogio" da tela dividida: duas colunas - relogio/data (tocar = escolher outro app) | player com
        # anterior/tocar/proxima e barra de tempo
        # a pagina ocupa a metade inteira (o toque em qualquer espaco vazio abre os apps)
        # a altura REAL da metade (depois do sway redimensionar) manda no tamanho do relogio / capa
        rel = Medidor(lambda h: self._escala_metade(h + self.FAIXA if RETRATO else int(min(h, rel._w) * 0.62)),
                      orientation=Gtk.Orientation.VERTICAL, vexpand=True, hexpand=True)  # a borda tambem recebe o toque
        self.rel_topo = Gtk.Box(spacing=8, halign=Gtk.Align.END, margin_top=8, margin_end=14)
        rel.append(self.rel_topo)
        rel_meio = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, vexpand=True)
        rel.append(rel_meio)
        # card ligado: relogio (hora e data centralizadas) | linha | carrossel player/cameras
        self.rel_card = Gtk.Box(spacing=20, margin_start=22, margin_end=22)
        self.rel_card.add_css_class("tocando-cartao")
        self.rel_card.add_css_class("rel-card")
        esq_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        self.rel_bts_card = Gtk.Box(halign=Gtk.Align.START)  # rolagem + olho, no canto do card
        esq_card.append(self.rel_bts_card)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.CENTER,
                      halign=Gtk.Align.CENTER, vexpand=True)
        self.rel_card_hora = Gtk.Label(xalign=0.5)
        self.rel_card_hora.add_css_class("rel-card-hora")
        self.rel_card_data = Gtk.Label(xalign=0.5, wrap=True, justify=Gtk.Justification.CENTER, max_width_chars=16)
        self.rel_card_data.add_css_class("rel-card-data")
        col.append(self.rel_card_hora)
        col.append(self.rel_card_data)
        esq_card.append(col)
        esq_card.append(Gtk.Box(height_request=42))  # contrapeso dos botoes: o relogio fica no meio do card
        self.rel_card.append(esq_card)
        sep = Gtk.Box()
        sep.add_css_class("rel-sep")
        self.rel_card.append(sep)
        if not RETRATO:  # deitada a metade e alta e estreita: relogio em cima, player / cameras embaixo
            self.rel_card.set_orientation(Gtk.Orientation.VERTICAL)
            self.rel_card.add_css_class("em-pe")
        rel_meio.append(self.rel_card)
        # card desligado: so o relogio grande no meio
        esq = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
        self.rel_so = esq
        self.lanc_relogio = Gtk.Label()
        self.lanc_relogio.add_css_class("relogio")
        self.lanc_relogio.add_css_class("retrato")
        self.lanc_data = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
        self.lanc_data.add_css_class("data")
        dica = Gtk.Label(label="Toque para abrir outro app aqui", margin_top=14, wrap=True,
                         justify=Gtk.Justification.CENTER)
        dica.add_css_class("linha-sub")
        self.lanc_dica = dica
        dica.set_visible(False)  # "toque para abrir outro app aqui" saiu (a escolha de apps da metade saiu)
        for w in (self.lanc_relogio, self.lanc_data):
            esq.append(w)
        rel_meio.append(esq)
        dica.set_halign(Gtk.Align.CENTER)
        rel_meio.append(dica)
        self.lanc_player = CartaoPlayer(self, "coluna")
        self.cartoes.append(self.lanc_player)
        self.paineis.append(self.lanc_player)  # o volume dele acompanha os outros
        # o lugar do player e um carrossel: player -> cameras marcadas "No inicio"
        self.lanc_carrossel = frigate_cam.Carrossel(self, self.lanc_player.raiz)
        self.lanc_carrossel.raiz.set_valign(Gtk.Align.CENTER)
        self.lanc_carrossel.raiz.set_hexpand(False)
        self.rel_card.append(self.lanc_carrossel.raiz)

        ini = {}

        def aperta(_g, _n, x, y):
            ini.update(x=x, y=y, t=time.time())

        def toque(_g, _n, x, y):  # tocar em qualquer espaco sem informacao abre a escolha de apps
            # so um TOQUE curto e parado (deslizar o card / rolar nao abre a escolha de apps)
            if not ini or abs(x - ini["x"]) > 12 or abs(y - ini["y"]) > 12 or time.time() - ini["t"] > 0.5:
                return
            w = rel.pick(x, y, Gtk.PickFlags.DEFAULT)
            while w is not None and w is not rel:
                if w is self.rel_card:  # dentro do card nunca (ele tem os controles e o deslizar)
                    return
                if isinstance(w, (Gtk.Button, Gtk.Scale, CapaFixa, frigate_cam.AoVivo)) or \
                        any(w.has_css_class(c) for c in ("tocando-faixa", "tocando-artista", "tocando-tempo",
                                                          "cam-dot")):
                    return
                w = w.get_parent()
            return  # a escolha de apps da metade saiu: a gaveta da barra ja faz isso
        g = Gtk.GestureClick()
        g.connect("pressed", aperta)
        g.connect("released", toque)
        rel.add_controller(g)
        # olho no canto: esconde / mostra o card (player e cameras); escondido, o relogio fica sozinho no meio
        sobre_rel = Gtk.Overlay()
        sobre_rel.set_child(rel)
        cantos = Gtk.Box(spacing=8)
        self.rel_bts = cantos
        self.bt_auto = botao_redondo("autorenew", self._alterna_auto_relogio, "pequeno", "olho")
        self.bt_olho = botao_redondo("visibility", self._alterna_card_relogio, "pequeno", "olho")
        cantos.append(self.bt_auto)
        cantos.append(self.bt_olho)
        self._card_rel_visivel, self._auto_rel = True, False
        try:
            conf = json.load(open(RELOGIO_CONF))
            self._card_rel_visivel = conf.get("card", True)
            self._auto_rel = conf.get("auto", False)
        except (OSError, ValueError):
            pass
        self._aplica_auto_relogio()
        self._aplica_card_relogio()
        self.lanc_pilha.add_named(sobre_rel, "relogio")
        # Cameras / Links / Casa numa metade: o Medidor ve a altura real; o Encolhe diminui o app inteiro quando
        # nem com menos linhas ele cabe (antes ficava cortado embaixo)
        self.lanc_pag = Gtk.Box(hexpand=True, vexpand=True)
        self.lanc_pag_med = Encolhe(self.lanc_pag, self._ajusta_pagina)
        self.lanc_pilha.add_named(self.lanc_pag_med, "pagina")
        apps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22, valign=Gtk.Align.CENTER)
        t = Gtk.Label(label="Escolha um app para esta metade")
        t.add_css_class("data")
        self.lanc_titulo = t
        apps.append(t)
        self.lanc_g = apps_central.GradeApps(self, self.cat, cols=3, linhas=2, filtro=lambda a: a.redim,
                                             largura=720 if RETRATO else 620)
        self.grades.append(self.lanc_g)
        apps.append(self.lanc_g.raiz)
        self.lanc_pilha.add_named(apps, "apps")
        self.lanc_abrindo = Gtk.Label(label="Abrindo…", valign=Gtk.Align.CENTER)
        self.lanc_abrindo.add_css_class("data")
        self.lanc_pilha.add_named(self.lanc_abrindo, "abrindo")
        self.lanc_conteudo.append(self.lanc_pilha)
        raiz.append(self.lanc_conteudo)
        return raiz

    def _salva_relogio(self):
        try:
            with open(RELOGIO_CONF, "w") as f:
                json.dump({"card": self._card_rel_visivel, "auto": self._auto_rel}, f)
        except OSError as e:
            print("relogio:", e, flush=True)

    def _alterna_card_relogio(self):
        self._card_rel_visivel = not self._card_rel_visivel
        self._salva_relogio()
        self._aplica_card_relogio()

    def _alterna_auto_relogio(self):
        self._auto_rel = not self._auto_rel
        self._salva_relogio()
        self._aplica_auto_relogio()
        self._aviso("Rolagem automática ligada" if self._auto_rel else "Rolagem automática desligada", 1.5)

    def _aplica_auto_relogio(self):
        self.lanc_carrossel.auto = self._auto_rel
        if self._auto_rel:
            self.bt_auto.add_css_class("ativo")
        else:
            self.bt_auto.remove_css_class("ativo")
        self.bt_auto.set_tooltip_text("Rolagem automática: ligada (troca a cada 8 s)" if self._auto_rel
                                      else "Rolagem automática: desligada")

    def _aplica_card_relogio(self):
        vis = self._card_rel_visivel
        self.rel_card.set_visible(vis)
        self.rel_so.set_visible(not vis)
        # botoes: dentro do card; com o card desligado, no alto da metade
        destino = self.rel_bts_card if vis else self.rel_topo
        if self.rel_bts.get_parent() is not destino:
            if self.rel_bts.get_parent() is not None:
                self.rel_bts.get_parent().remove(self.rel_bts)
            destino.append(self.rel_bts)
        self.rel_topo.set_visible(not vis)
        self.lanc_dica.set_visible(False)  # a dica saiu (sem escolha de apps na metade)
        self.bt_olho.get_child().set_text("visibility" if vis else "visibility_off")
        self.bt_olho.set_tooltip_text("Ocultar o player" if vis else "Mostrar o player")
        GLib.idle_add(self._atualiza_barra)  # sem o player na tela, a linha do player da barra volta

    def _toque_central(self, gesto, _n, _x, y):
        """(Antes: qualquer toque na metade do relogio abria os atalhos. Agora a metade tem o player ao lado do
        relogio - so a coluna do relogio abre os atalhos, com o gesto dela.)"""
        return

    def _pede_pin_app(self, ident):
        """App bloqueado (Ajustes > Seguranca) que ainda nao foi liberado: liberado vale ate o app fechar ou a
        caixinha entrar no descanso. Ja na tela: nunca pede."""
        import ajustes_ui
        if not ajustes_ui.app_bloqueado(ident):
            return False
        lib = self.__dict__.setdefault("_liberados", set())
        rx = APP_RX.get(ident) or getattr(self.cat.apps.get(ident), "rx", None)
        if rx:
            aberto = any(rx_casa(rx, a) for a in app_ids_abertos())
        else:  # pagina da central (Cameras, Casa...): "aberta" = na tela
            aberto = self.pilha.get_visible_child_name() == ident
        if ident in lib and aberto:
            return False
        lib.discard(ident)  # fechou desde que foi liberado: pede de novo
        return True

    def _app_fechou(self, aid):
        """Janela fechada no sway (ex.: o X do proprio app). Se era o app em tela cheia e nao sobrou janela dele:
        traz o ultimo app usado que ainda esta aberto ou, sem nenhum, volta para o inicio (antes a tela ficava
        so com o papel de parede e sem barra)."""
        ident = getattr(self, "_app_cheio", None)
        if not ident or getattr(self, "dividido", False):
            return False
        rx = APP_RX.get(ident)
        if not rx or not rx_casa(rx, aid):
            return False

        def confere():
            if self._app_cheio != ident or getattr(self, "dividido", False):
                return False
            abertos = app_ids_abertos()
            if any(rx_casa(APP_RX[ident], a) for a in abertos):
                return False  # ainda tem outra janela dele (ex.: so fechou um dialogo)
            usado = getattr(self, "_usado_em", {})
            outros = [i for i, r in APP_RX.items() if i != ident and r and any(rx_casa(r, a) for a in abertos)]
            outros.sort(key=lambda i: usado.get(i, 0), reverse=True)
            print(f"app fechou: {ident} -> {outros[0] if outros else 'inicio'}", flush=True)
            self._app_cheio = None
            if outros:
                self.abrir(outros[0], mostrar=True)
            else:
                self.inicio()
            GLib.idle_add(self._atualiza_barra)
            return False
        GLib.timeout_add(400, confere)  # o sway ja tirou a janela da arvore
        return False

    def _vigia_tela_cheia(self):
        """App numa metade que pede tela cheia (botao do proprio app): volta para a metade dele."""
        def laco():
            while True:
                try:
                    p = subprocess.Popen(["swaymsg", "-t", "subscribe", "-m", '["window"]'],
                                         stdout=subprocess.PIPE, text=True)
                    for linha in p.stdout:
                        try:
                            ev = json.loads(linha)
                        except ValueError:
                            continue
                        c = ev.get("container") or {}
                        mud = ev.get("change")
                        aid = c.get("app_id") or (c.get("window_properties") or {}).get("class") or ""
                        if mud == "close":  # o app de uma metade fechou/morreu: a metade volta para os atalhos
                            for ident in list(self.metades.values()):
                                if ident and rx_casa(APP_RX[ident], aid) and not any(
                                        rx_casa(APP_RX[ident], a) for a in app_ids_abertos()):
                                    GLib.idle_add(self._metade_vazia, ident)
                            GLib.idle_add(self._app_fechou, aid)
                            continue
                        if mud != "fullscreen_mode" or c.get("fullscreen_mode") != 1:
                            continue
                        for metade, ident in list(self.metades.items()):
                            if ident and rx_casa(APP_RX[ident], aid):
                                # tela cheia do app (ex.: video do YouTube) fica DENTRO da metade: o pedido e
                                # desfeito na hora, aqui mesmo (~2 ms), so naquela janela - antes a divisao inteira
                                # era remontada depois e o YouTube piscava
                                subprocess.run(["swaymsg", f"[con_id={c.get('id')}] fullscreen disable"],
                                               capture_output=True, timeout=3)
                except Exception as e:
                    print("vigia tela cheia:", e, flush=True)
                time.sleep(3)
        threading.Thread(target=laco, daemon=True).start()

    # -------------------------------------------------- ajustes
    def _pagina_ajustes(self):
        """Ajustes no estilo Android (ajustes_ui): o mesmo widget vai e volta entre a pagina e o painel flutuante."""
        import ajustes_ui
        import notificacoes
        self.api_cmd = api_cmd
        self.ajustes = ajustes_ui.Ajustes(self)
        self.notificacoes = notificacoes.Notificacoes(self)
        self._liga_kronos()
        return self.ajustes.raiz

    def reinicia_interface(self):
        """A central sai e o multimidia-ui sobe ela de novo em ~1 s (musica e apps continuam)."""
        self._aviso("Recarregando a tela…", 2, "refresh")
        try:
            self.ajustes.efeitos.para()
        except Exception:
            pass
        GLib.timeout_add(500, lambda: os._exit(0))

    def volta_de_sub(self):
        """Voltar de Bluetooth / Papel de parede / Sistema / Conexoes: para os Ajustes se veio de la."""
        if getattr(self, "_de_ajustes", False):
            self._de_ajustes = False
            self.abrir("ajustes")
        else:
            self.inicio()

    def _chave(self, cmd, v):
        if not getattr(self, "_sincronizando", False):
            api_cmd(cmd, "ON" if v else "OFF")
        return False

    def _tocar(self, *_):
        txt = self.entrada.get_text().strip()
        if txt:
            api_cmd("tocar", txt)
            self.entrada.set_text("")

    # -------------------------------------------------- janela de PIN
    def _janela_pin(self):
        fundo = Gtk.Box(halign=Gtk.Align.FILL, valign=Gtk.Align.FILL)
        fundo.add_css_class("fundo-pin")
        j = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, halign=Gtk.Align.CENTER,
                    valign=Gtk.Align.CENTER, hexpand=True)
        j.add_css_class("janela-pin")
        self.pin_icone = icone("bluetooth_searching", "topo-icone")
        j.append(self.pin_icone)
        self.pin_txt = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER, max_width_chars=34)
        self.pin_txt.add_css_class("pin-texto")
        self.pin_cod = Gtk.Label()
        self.pin_cod.add_css_class("pin-codigo")
        j.append(self.pin_txt)
        j.append(self.pin_cod)
        self.pin_botoes = Gtk.Box(spacing=18, halign=Gtk.Align.CENTER, margin_top=8)
        r = Gtk.Button(label="Recusar")
        r.add_css_class("botao")
        r.add_css_class("vermelho")
        r.connect("clicked", lambda *_: (api_cmd("pin", "recusar"), self.pin_box.set_visible(False)))
        a = Gtk.Button(label="Parear")
        a.add_css_class("botao")
        a.add_css_class("azul")
        a.connect("clicked", lambda *_: (api_cmd("pin", "aceitar"), self.pin_box.set_visible(False)))
        self.pin_botoes.append(r)
        self.pin_botoes.append(a)
        j.append(self.pin_botoes)
        fundo.append(j)
        fundo.set_visible(False)
        return fundo

    # -------------------------------------------------- barra de baixo
    def _barra(self):
        self.barra = Gtk.Window(application=self, title="barra")
        self.barra.add_css_class("barra")
        if LS:
            LS.init_for_window(self.barra)
            LS.set_layer(self.barra, LS.Layer.TOP)
            for borda in (LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
                LS.set_anchor(self.barra, borda, True)
            LS.auto_exclusive_zone_enable(self.barra)
            LS.set_namespace(self.barra, "barra")
            borda_mouse.libera(self.barra)  # cobre a faixa do Lan Mouse (camada OVERLAY com app aberto)
        self._barra_auto, self._barra_fora, self._barra_dentro = False, False, False
        # barra que se esconde sozinha: ponteiro em cima segura; saiu ou tocou, conta o tempo de novo
        m = Gtk.EventControllerMotion()

        def toque(c):  # dedo na tela: o GTK avisa que "entrou" na barra e nunca que "saiu" - nao conta
            d = c.get_current_event_device()
            return d is not None and d.get_source() == Gdk.InputSource.TOUCHSCREEN

        def entra(c, *_):
            if toque(c) or getattr(self, "_estacionado", False):
                return
            self._barra_dentro = True
            self._barra_cancela_some()

        def sai(c, *_):
            self._barra_dentro = False
            if self._barra_auto:
                self._barra_agenda_some()
        m.connect("enter", entra)
        m.connect("leave", sai)
        self.barra.add_controller(m)
        tq = Gtk.GestureClick()
        tq.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        tq.connect("pressed", lambda *_: self._barra_auto and GLib.idle_add(
            lambda: (setattr(self, "_barra_dentro", False), self._barra_agenda_some(), False)[2]))
        self.barra.add_controller(tq)
        if True:  # barra nova (doca) nas duas orientacoes
            return self._barra_retrato()
        caixa = Gtk.Box(spacing=14, margin_start=16, margin_end=16, margin_top=7, margin_bottom=7)
        caixa.add_css_class("barra")
        home = Gtk.Button(label="HOME")
        home.add_css_class("barra-home")
        home.connect("clicked", lambda *_: self.inicio())
        caixa.append(home)
        caixa.append(botao_redondo("volume_down", lambda: self._vol_passo(-5)))
        self.barra_vol = Gtk.Label(label="--%")
        self.barra_vol.add_css_class("barra-vol")
        caixa.append(self.barra_vol)
        caixa.append(botao_redondo("volume_up", lambda: self._vol_passo(5)))

        meio = Gtk.Box(spacing=10, hexpand=True, halign=Gtk.Align.CENTER)
        meio.append(botao_redondo("skip_previous", lambda: self.mpris.chama("Previous")))
        self.barra_play = botao_redondo("play_arrow", lambda: self.mpris.chama("PlayPause"))
        meio.append(self.barra_play)
        meio.append(botao_redondo("skip_next", lambda: self.mpris.chama("Next")))
        self.barra_faixa = Gtk.Label(ellipsize=Pango.EllipsizeMode.END, max_width_chars=40, margin_start=8)
        self.barra_faixa.add_css_class("barra-faixa")
        self._clique_tocando(self.barra_faixa)
        meio.append(self.barra_faixa)
        caixa.append(meio)
        caixa.append(botao_redondo("search", self.abre_busca))

        self.barra_bt = botao_redondo("bluetooth", self.alternar_flutuante)
        caixa.append(botao_redondo("home", self.casa_alterna_flutuante))  # painel Casa (HA) flutuante
        caixa.append(self.barra_bt)
        caixa.append(botao_redondo("settings", lambda: self.abrir("ajustes", flutuante=True)))
        self.barra_relogio = Gtk.Label(margin_start=6)
        self.barra_relogio.add_css_class("barra-relogio")
        caixa.append(self.barra_relogio)
        self.barra.set_child(caixa)
        self.barra.present()

    def _barra_retrato(self):
        """Barra em 2 linhas (tela de 720 px de largura): faixa + controles / HOME, volume, atalhos, hora."""
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_start=14, margin_end=14,
                        margin_top=8, margin_bottom=8)
        caixa.add_css_class("barra")
        l1 = Gtk.Box(spacing=10)
        self.barra_faixa = Gtk.Label(ellipsize=Pango.EllipsizeMode.END, xalign=0, hexpand=True, margin_start=6)
        self.barra_faixa.add_css_class("barra-faixa")
        self._clique_tocando(self.barra_faixa)
        l1.append(self.barra_faixa)
        l1.append(botao_redondo("search", self.abre_busca))
        l1.append(botao_redondo("skip_previous", lambda: self.mpris.chama("Previous")))
        self.barra_play = botao_redondo("play_arrow", lambda: self.mpris.chama("PlayPause"))
        l1.append(self.barra_play)
        l1.append(botao_redondo("skip_next", lambda: self.mpris.chama("Next")))
        # a 1a linha mora numa janela PROPRIA (layer-shell) empilhada em cima da barra: ela so aparece/some,
        # nenhuma janela muda de altura (mudar a altura de uma janela layer-shell mostrava o quadro velho
        # esticado na barra - em toda troca de app). Ver _faixa_sincroniza.
        fw = Gtk.Window(application=self, title="barra-faixa")
        fw.add_css_class("barra")
        if LS:
            LS.init_for_window(fw)
            LS.set_layer(fw, LS.Layer.TOP)
            for borda in (LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
                LS.set_anchor(fw, borda, True)
            LS.auto_exclusive_zone_enable(fw)
            LS.set_namespace(fw, "barra-faixa")
        fcx = Gtk.Box(margin_start=14, margin_end=14, margin_top=8, margin_bottom=6)
        fcx.add_css_class("barra-faixa-linha")
        fcx.append(l1)
        l1.set_hexpand(True)
        fw.set_child(fcx)
        self.faixa_w = fw
        self.barra_l1 = l1  # some quando o player ja esta na tela (_atualiza_barra)

        l2 = Gtk.Box(spacing=10)
        l2.add_css_class("nb")
        # barra nova (uma linha, como a do ChromeOS): os botoes antigos continuam existindo (escondidos) porque o
        # resto da central ainda mexe neles (volume, dividir, Bluetooth aceso)
        self.barra_vol = Gtk.Label(label="--%")
        self.barra_bt = botao_redondo("bluetooth", self.alternar_flutuante)
        self.bt_dividir = botao_redondo("view_agenda", self.bt_dividir_clicado)
        self.bt_dividir.set_visible(False)
        self.barra_nova = rapida_ui.Barra(self, l2)
        caixa.append(l2)
        self.barra_l2 = l2
        self.barra.set_child(caixa)
        self.barra.present()
        # a faixa mapeia DEPOIS da barra: o sway empilha a zona exclusiva dela em cima da barra
        GLib.timeout_add(300, lambda: (self._faixa_sincroniza(), False)[1])

    # -------------------------------------------------- orientacao da tela
    def trocar_escala(self, pct):
        """Ajustes > Tela > Escala: 100% / 90% / 80% (menor = mais coisa na tela). Reabre a interface."""
        try:
            with open("/var/lib/multimidia/tela-escala", "w") as f:
                f.write(f"{int(pct)}\n")
        except OSError as e:
            print("escala:", e, flush=True)
            return
        self._aviso("Trocando a escala…", 3, "zoom_out_map")
        try:
            subprocess.run(["/usr/local/bin/multimidia-orientacao", "aplicar"], timeout=6)
        except Exception as e:
            print("escala:", e, flush=True)
        subprocess.Popen(["/usr/local/bin/multimidia-sunshine"], start_new_session=True)
        GLib.timeout_add(600, lambda: os.execv(sys.executable, [sys.executable] + sys.argv))

    def aplica_inicio_widgets(self):
        """Ajustes > Tela > "So widgets no inicio": some a grade de apps; ficam relogio, player e cameras."""
        import ajustes_ui
        so = bool(ajustes_ui.prefs().get("inicio_widgets"))
        if not hasattr(self, "grade_inicio"):
            return
        if RETRATO:
            self.grade_inicio.raiz.set_visible(not so)
            return
        # deitada: sem os apps, o relogio fica sozinho a esquerda (maior) e player + cameras a direita
        esq, dir_ = self.ini_esq, self.ini_dir
        for w in (self.ini_player.raiz, self.card_pilha):
            pai = w.get_parent()
            alvo = dir_ if so else esq
            if pai is not alvo:
                pai.remove(w)
                alvo.append(w)
        self.grade_inicio.raiz.set_visible(not so)
        dir_.set_spacing(18)
        esq.set_valign(Gtk.Align.CENTER if so else Gtk.Align.START)
        (self.relogio.add_css_class if so else self.relogio.remove_css_class)("grande")

    def trocar_orientacao(self, modo):
        if (modo == "retrato") == RETRATO:
            return
        w, h = MODOS[modo]
        try:  # vale no proximo boot (incluido pelo sway.conf)
            tmp = TELA_CONF + ".tmp"
            with open(tmp, "w") as f:
                f.write(f"# escolhido em Ajustes > Tela ({modo})\noutput {SAIDA} mode {w}x{h}@60Hz\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, TELA_CONF)
        except OSError as e:
            print("tela:", e, flush=True)
        self._aviso("Trocando a tela…", 3, "screen_rotation")
        try:  # tela virtual: modo WxH; HDMI da NVIDIA: giro + escala (ver /usr/local/bin/multimidia-orientacao)
            subprocess.run(["/usr/local/bin/multimidia-orientacao", "aplicar"], timeout=6)
        except Exception:
            sway("output", SAIDA, "mode", f"{w}x{h}@60Hz")
        # o Sunshine captura no tamanho antigo: reinicia (o Moonlight reconecta)
        subprocess.Popen(["/usr/local/bin/multimidia-sunshine"], start_new_session=True)
        # a interface e montada para uma orientacao: reabre o proprio programa ja no modo novo
        GLib.timeout_add(600, lambda: os.execv(sys.executable, [sys.executable] + sys.argv))

    # -------------------------------------------------- navegacao
    def inicio(self):
        if (getattr(self, "dividido", False) or any(getattr(self, "metades", {}).values())) \
                and hasattr(self, "prev_win"):
            u = self._util()  # saindo da tela dividida: os apps somem por baixo da capa, sem pulos
            self._transicao([(self._cheia(u), self._cheia(u))], [(self._cheia(u), self._cheia(u))],
                            self._inicio_agora)
            return
        self._inicio_agora()  # saindo de um app: imediato

    def _inicio_agora(self):
        self.fechar_flutuante()
        rapida_ui.fecha_tudo(self)
        if hasattr(self, "busca_win"):
            self.fecha_busca()
        if getattr(self, "casa", None):
            self.casa.fecha_popup()
            if self.casa_cheia:  # saindo da tela cheia do Casa: a barra volta
                self._casa_para_flutuante()
            self._esconde_suave(self.casa_win)
        self._casa_volta()
        if getattr(self, "dividido", False) or any(getattr(self, "metades", {}).values()):
            cima, baixo = self.metades.get("cima"), self.metades.get("baixo")
            if getattr(self, "dividido", False) and cima and baixo and cima != baixo:
                # dois apps divididos: viram um grupo na barra (tocar nele volta a mesma divisao)
                self._grupo = {"cima": cima, "baixo": baixo, "div": self._div}
            self._recoloca_apps()  # HOME: a tela dividida fecha (os apps continuam tocando)
        self._app_cheio = None
        self._atualiza_bt_dividir()
        self.pilha.set_visible_child_name("inicio")
        sway("workspace", "inicio")
        self._atualiza_barra()

    def abrir(self, ident, mostrar=False, externo_ok=False, flutuante=False):
        """mostrar=True: so trazer o app para a tela (nunca esconder a meia tela).
        flutuante=True: aberto pela barra - o Ajustes abre no painel flutuante (de resto, em tela cheia)."""
        if self._passa_limite(ident, lambda: self.abrir(ident, mostrar, externo_ok, flutuante)):
            return
        self.__dict__.setdefault("_usado_em", {})[ident] = time.time()  # o ultimo usado volta quando outro fecha
        if not getattr(self, "_pin_livre", False) and hasattr(self, "ajustes") and self._pede_pin_app(ident):
            def ok():  # Ajustes > Seguranca > Apps bloqueados: liberado ate fechar ou entrar no descanso
                self.__dict__.setdefault("_liberados", set()).add(ident)
                self._pin_livre = True
                try:
                    self.abrir(ident, mostrar, externo_ok, flutuante)
                finally:
                    self._pin_livre = False
            nome = getattr(self.cat.apps.get(ident), "nome", ident)
            self.ajustes.pede_pin(ok, f"PIN para abrir {nome}")
            return
        if ident == "conexoes" and not getattr(self, "_pin_livre", False) and hasattr(self, "ajustes") \
                and self.pilha.get_visible_child_name() != "conexoes":
            import ajustes_ui
            if ajustes_ui.pin_conexoes():  # Ajustes > Seguranca: Conexoes aberto como app tambem pede o PIN
                def ok():
                    self._pin_livre = True
                    try:
                        self.abrir(ident, mostrar, externo_ok, flutuante)
                    finally:
                        self._pin_livre = False
                self.ajustes.pede_pin(ok, "PIN para abrir Conexões")
                return
        if ident not in ("bluetooth", "papel", "sistema", "conexoes"):
            self._de_ajustes = False
        if ident in ("conexoes", "papel", "sistema", "appinfo") and hasattr(self, "ajustes"):
            if hasattr(self, "ajustes_flut") and self.ajustes_flut.win.get_visible():
                self.ajustes_flut.fecha_ja()
            self.ajustes.devolve()  # a pagina estava emprestada aos Ajustes: volta para o lugar dela
        if ident == "ajustes" and hasattr(self, "ajustes") and not flutuante and not mostrar:
            self.ajustes.modo(False)
            self.ajustes.reinicia("lista")
        g = getattr(self, "_grupo", None)
        if g and ident in (g["cima"], g["baixo"]) and not getattr(self, "dividido", False) \
                and not getattr(self, "_na_metade", False):
            self._grupo = None  # um app do grupo aberto sozinho em tela cheia: o grupo sai da barra
        if ident in EXTERNOS and not externo_ok and not self._externo_aberto(ident):
            self._abre_externo(ident, mostrar)  # pergunta ao container (sem travar a tela); so entao abre
            return
        self.fechar_flutuante()
        if ident == "ajustes" and flutuante and not mostrar and hasattr(self, "ajustes_flut"):
            self.ajustes_flut.abre()  # pela barra: flutuante (o botao ⤢ leva para a tela cheia)
            return
        if ident == "ajustes" and hasattr(self, "ajustes_flut"):
            self.ajustes_flut.garante_pagina()
        rapida_ui.fecha_tudo(self)
        if hasattr(self, "drawer") and self.drawer.aberto():
            self.drawer.fecha()
        GLib.timeout_add(450, self._alca_lembra)  # o risco da alca aparece uns segundos com o app novo
        if not mostrar and not getattr(self, "dividido", False) and not getattr(self, "_na_metade", False):
            como = (appinfo_ui.conf().get("como_abrir") or {}).get(ident)
            if como in ("cima", "baixo") and self.pode_dividir(ident):  # Informacoes do app > Como abrir
                self.abrir_na_metade(ident, como)
                return
        self.fecha_busca() if hasattr(self, "busca_win") else None
        if ident == "relogio":  # app do drawer: junto do app aberto (dividido) ou, sem nada aberto, o modo descanso
            if getattr(self, "dividido", False):
                if self._livre:
                    self._mostra_metade(self._livre, "relogio")
            elif self._app_cheio and self.pode_dividir(self._app_cheio):
                self.dividir("cima")  # o app sobe, o relogio fica embaixo
            else:
                self.descanso.abre()
            return
        app = self.cat.apps.get(ident)
        if app and app.atalho:  # atalho do inicio: botao do Casa (liga/desliga) ou link (Chromium)
            a = app.atalho
            if a.get("tipo") == "ha" and self.casa:  # o estado aparece na cor do botao (sem aviso)
                self.casa.toca({"entity_id": a["alvo"]})
                GLib.timeout_add(80, lambda: (apps_central.pinta_atalhos_ha({a["alvo"]}), False)[1])
            elif a.get("tipo") == "link":
                self.abre_link(a["alvo"])
            return
        if ident == "casa" and getattr(self, "dividido", False) and self._alvo is not None and self.casa:
            self._casa_na_metade(self._alvo)
            return
        if ident in PAGINAS_DIV and getattr(self, "dividido", False) and self._alvo is not None:
            self._pagina_na_metade(ident, self._alvo)  # Cameras / Links numa metade
            return
        if ident in PAGINAS and getattr(self, "dividido", False) and self._alvo is not None:
            self._nao_redimensiona()
            return
        if ident == "casa":
            if any(getattr(self, "metades", {}).values()):
                self._recoloca_apps()
            self.casa_abre()
            return
        if getattr(self, "casa", None):
            self.casa.fecha_popup()
            if self.casa_cheia:  # saindo da tela cheia do Casa: a barra volta
                self._casa_para_flutuante()
            self._esconde_suave(self.casa_win)
        if ident in PAGINAS:
            if any(getattr(self, "metades", {}).values()) or getattr(self, "dividido", False):
                self._recoloca_apps()
            if ident in PAGINAS_DIV:  # a pagina volta para a tela toda (pode estar numa metade)
                self._pagina_cheia(ident)
            self._app_cheio = None
            self._atualiza_bt_dividir()
            self.pilha.set_visible_child_name(ident)
            sway("workspace", "inicio")
            self._atualiza_barra()
            return
        interno = next((a for a in APPS if a[0] == ident), None)
        cat = self.cat.apps.get(ident)
        if interno:
            cmd, aid = interno[4], interno[5]
        elif cat and cat.cmd:
            cmd, aid = cat.cmd, cat.rx
        else:
            return
        nome = self._nome_app(ident)
        if not cmd or not shutil.which(cmd[0]):
            self._aviso(f"{nome} ainda não está instalado", 2.5, "download")
            return
        onde = next((m for m, i in self.metades.items() if i == ident), None)
        if self.dividido and not self.pode_dividir(ident):
            self._recoloca_apps()  # app que nunca divide: a divisao acaba e ele abre na tela toda
        if self.dividido and onde and self._alvo is None:
            return  # ja esta numa metade
        if self.dividido and self._alvo is None:
            self._recoloca_apps()  # abrir outro app fora do lancador: a divisao acaba
        dividida = self.dividido
        if dividida:
            metade = self._alvo or next((m for m in ("cima", "baixo") if not self.metades[m]), "cima")
            # quem ocupa a metade agora (outro app ou a central): sai so quando o novo ja estiver pronto, por baixo
            # da capa (_monta_divisao manda cada app que sobrou de volta para o espaco dele, continua tocando)
            dono_antes = self.metades.get(metade)
            dois_apps = bool(dono_antes) and bool(self.metades.get("baixo" if metade == "cima" else "cima"))
            for m in self.metades:
                if self.metades[m] == ident:
                    self.metades[m] = None
            self.metades[metade] = ident
            self._alvo = None
        abertos = app_ids_abertos()
        rx = APP_RX.get(ident)
        ja_aberto = any((rx_casa(rx, a) if rx else aid.lower() in a.lower()) for a in abertos)

        def lanca():
            if not ja_aberto:
                log = open(f"/var/log/multimidia/app-{ident}.log", "ab")
                env = {k: v for k, v in os.environ.items() if k != "LD_PRELOAD"}  # gtk4-layer-shell e so da barra
                subprocess.Popen(cmd, stdout=log, stderr=log, start_new_session=True, env=env)
        if not dividida:
            def troca():
                # a barra muda de altura (no inicio e compacta) ANTES de o app aparecer: ele ja surge no tamanho certo
                self._app_cheio = ident
                self._ult_app = ident
                self._atualiza_bt_dividir()
                self._atualiza_barra()
                sway_lote(f'[app_id="{APP_RX.get(ident, aid)}"] floating disable',
                          f'[app_id="{APP_RX.get(ident, aid)}"] move to workspace {ident}', f"workspace {ident}")
                lanca()
            # app ja aberto: crossfade nitido (como no macOS). Sem ele o app mostrava 1-2 quadros antigos (de quando
            # estava escondido) antes de redesenhar. Abrindo do zero ou dentro de outra transicao: troca direta.
            # abrir app e IMEDIATO (o usuario prefere rapidez a esconder 1-2 quadros antigos do app)
            troca()
            return

        def muda():  # por baixo da capa: a janela nova nunca aparece solta / no tamanho errado
            livre = next((m for m in ("cima", "baixo") if not self.metades[m]), None)
            if livre:
                self._mostra_metade(livre, "relogio")
            elif self.pilha.get_visible_child_name() == "lancador" and not (ja_aberto and dois_apps):
                # (troca entre dois apps ja abertos: nada de "Abrindo" - a central aparecia 1 quadro na OUTRA metade)
                self.lanc_abrindo.set_text(f"Abrindo {nome}…")
                self._mostra_metade(metade, "abrindo")
            if not ja_aberto:
                self._prepara_lancamento(dono_antes)  # a janela nova nasce dentro desta metade
            elif dois_apps:  # o sway remonta as duas metades: a central nao pode aparecer no caminho
                sway(f"{CENTRAL} move container to workspace central")
            lanca()
            self._poe_na_metade(ident, metade)
            self._mostra_divisor(True)
        y, h = self._geo(metade)
        meia = self._ret(y, h)
        # o desfoque fica so na metade onde o app vai abrir; a outra metade continua viva
        quadros = [(meia, meia) + ((f"Abrindo {nome}…",) if not ja_aberto else ())]
        if dois_apps:  # app no lugar de app: a outra metade tambem fica sob a capa (o sway remonta as duas)
            outra = "baixo" if metade == "cima" else "cima"
            yo, ho = self._geo(outra)
            quadros.append((self._ret(yo, ho), self._ret(yo, ho)))
        self._transicao(quadros, quadros, muda, {i: self._tile_metade(m) for m, i in self.metades.items() if i},
                        limite=1.2 if ja_aberto else 10, regiao=None if dois_apps else meia)

    def _externo_aberto(self, ident):
        rx = APP_RX.get(ident) or (self.cat.apps[ident].rx if ident in self.cat.apps else None)
        return bool(rx) and any(rx_casa(rx, a) for a in app_ids_abertos())

    def _abre_externo(self, ident, mostrar):
        """App de outro container (KDE do CT 113): manda "abrir" ao gatilho dele. Container desligado / sem
        resposta: aviso e nada abre (a tela nao vai para um espaco vazio)."""
        if getattr(self, "_externo_pedindo", None) == ident:
            return
        self._externo_pedindo = ident
        ip, porta, onde = EXTERNOS[ident]
        nome = self._nome_app(ident)

        def pede():
            ok = False
            try:
                with socket.create_connection((ip, porta), timeout=2) as s:
                    s.sendall(b"abrir\n")
                    s.settimeout(4)
                    ok = s.recv(16).startswith(b"ok")
            except OSError:
                ok = False

            def fim():
                self._externo_pedindo = None
                if ok:
                    self.abrir(ident, mostrar, externo_ok=True)
                else:
                    self._aviso(f"{nome} indisponível: {onde} desligado", 3, "power_off")
                return False
            GLib.idle_add(fim)
        threading.Thread(target=pede, daemon=True).start()

    def _aviso(self, texto, segundos=2, icone_nome="info", ao_tocar=None):
        """Aviso curto: pilula discreta acima da barra, com fade, sem escurecer a tela. (Antes usava a janela do
        pareamento Bluetooth - icone de Bluetooth e caixa enorme para qualquer aviso.)"""
        if not hasattr(self, "toast"):
            w = Gtk.Window(application=self, title="aviso")
            w.add_css_class("casa-janela")
            if LS:
                LS.init_for_window(w)
                LS.set_layer(w, LS.Layer.OVERLAY)
                LS.set_anchor(w, LS.Edge.BOTTOM, True)
                LS.set_namespace(w, "aviso")
            cx = Gtk.Box(spacing=12)
            cx.add_css_class("toast")
            self.toast_ic = icone(icone_nome)
            self.toast_txt = Gtk.Label(ellipsize=Pango.EllipsizeMode.END, max_width_chars=40)
            cx.append(self.toast_ic)
            cx.append(self.toast_txt)
            w.set_child(cx)
            self.toast = w
            g = Gtk.GestureClick()

            def tocou(*_):  # aviso com acao (ex.: Frigate -> abre a camera): toque leva ate ela
                cb, self._toast_cb = getattr(self, "_toast_cb", None), None
                if cb:
                    if getattr(self, "_toast_job", None):
                        GLib.source_remove(self._toast_job)
                        self._toast_job = None
                    self._esconde_suave(self.toast)
                    cb()
            g.connect("released", tocou)
            cx.add_controller(g)
        if LS:
            barra_fora = getattr(self, "_barra_auto", False) and getattr(self, "_barra_fora", False)
            LS.set_margin(self.toast, LS.Edge.BOTTOM, 16 + (0 if barra_fora else max(0, self.barra.get_height())
                  + (self.faixa_w.get_height() if getattr(self, "faixa_w", None) and self.faixa_w.get_visible() else 0)))
            if getattr(self, "_kronos_alt", 0):  # Kronos aberto: o aviso fica acima dele
                LS.set_margin(self.toast, LS.Edge.BOTTOM, self._kronos_alt + 12)
        if self.toast.get_visible() and self.toast_txt.get_text() != texto:
            # outro aviso com a pilula na tela: tira a antiga na hora e a nova entra com o tamanho dela
            # (trocar o texto com a janela aberta deixava as duas pilulas uma sobre a outra por um instante)
            self._esconde_ja(self.toast)
        self.toast_ic.set_text(icone_nome)
        self.toast_txt.set_text(texto)
        if getattr(self, "_toast_job", None):
            GLib.source_remove(self._toast_job)
        if not self.toast.get_visible() or self.toast.get_opacity() < 1:
            self._mostra_suave(self.toast)
        self._toast_cb = ao_tocar
        sup = self.toast.get_surface()
        if sup:  # sem acao nao rouba toques; com acao, a pilula recebe o toque
            import cairo
            sup.set_input_region(cairo.Region(cairo.RectangleInt(0, 0, 4000, 4000)) if ao_tocar else cairo.Region())

        def some():
            self._toast_job = None
            self._esconde_suave(self.toast)
            return False
        self._toast_job = GLib.timeout_add(int(segundos * 1000), some)

    # -------------------------------------------------- volume
    def _vol_passo(self, d):
        v = (self.estado.get("volume") or 0) + d
        v = max(0, min(100, v))
        self.estado["volume"] = v
        self.barra_vol.set_text(f"{v}%")
        self._mexendo_vol = True
        for pa in self.paineis:
            pa.vol.set_value(v)
        self._mexendo_vol = False
        api_cmd("volume", v)

    def _vol_mexeu(self, scale):
        if getattr(self, "_mexendo_vol", False):
            return
        v = int(scale.get_value())
        aj = getattr(self, "ajustes", None)
        lim = aj.efeitos.limite_volume() if aj else 100  # Nao perturbe / volume maximo valem em todas as barras
        if v > lim:
            scale.set_value(lim)
            return
        self.estado["volume"] = v
        self.barra_vol.set_text(f"{v}%")
        self._mexendo_vol = True
        for pa in self.paineis:
            if pa.vol is not scale:
                pa.vol.set_value(v)
        self._mexendo_vol = False
        if getattr(self, "_vol_timer", None):
            GLib.source_remove(self._vol_timer)
        self._vol_timer = GLib.timeout_add(150, lambda: (api_cmd("volume", v), setattr(self, "_vol_timer", None), False)[2])

    # -------------------------------------------------- atualizacoes
    def _tique(self):
        agora = time.localtime()
        self.relogio.set_text(time.strftime("%H:%M", agora))
        self.data.set_text(f"{DIAS[agora.tm_wday]}, {agora.tm_mday} de {MESES[agora.tm_mon - 1]}")
        self.barra_relogio.set_text(time.strftime("%H:%M", agora))
        if hasattr(self, "barra_nova"):
            self.barra_nova.tique()
            if agora.tm_sec % 2 == 0:
                self.barra_nova.atualiza()
        if hasattr(self, "lanc_relogio"):
            self.lanc_relogio.set_text(time.strftime("%H:%M", agora))
            self.lanc_data.set_text(self.data.get_text())
            self.rel_card_hora.set_text(time.strftime("%H:%M", agora))
            self.rel_card_data.set_text(self.data.get_text())
        return True

    def _sonda(self):
        while True:
            e = api_get()
            if e is not None:
                GLib.idle_add(self._aplica, e)
            time.sleep(1.2)

    def _mudou(self, chave, valor):
        s = json.dumps(valor, sort_keys=True)
        if self.assinaturas.get(chave) == s:
            return False
        self.assinaturas[chave] = s
        return True

    def _aplica(self, e):
        self.estado = e
        if e.get("volume") is not None and self._mudou("vol", e["volume"]) and not getattr(self, "_vol_timer", None):
            self.barra_vol.set_text(f"{e['volume']}%")
        if self._mudou("bt", e.get("conectado")):
            ligado = bool(e.get("conectado"))
            self.topo_bt.set_text("bluetooth_connected" if ligado else "bluetooth_disabled")
            (self.barra_bt.add_css_class if ligado else self.barra_bt.remove_css_class)("ativo")
        for pa in self.paineis:
            pa.aplica(e)
        if hasattr(self, "barra_nova"):
            self.barra_nova.aplica(e)
        if e.get("tem_tocando") is False:  # caixinha_bt reiniciou: reenvia faixa e capa
            self.assinaturas.pop("tocando", None)
            self.assinaturas.pop("capa_enviada", None)
            self._mostra_player()
        # PIN
        if self._mudou("pin", e.get("pin")):
            p = e.get("pin")
            if p:
                for f in ("rapida", "calendario", "ajustes_flut"):  # paineis flutuantes ficavam por cima
                    try:
                        getattr(self, f).fecha()
                    except Exception:  # noqa: BLE001 - ja fechado
                        pass
                self.pin_icone.set_text("home" if p.get("tipo") == "ha" else "bluetooth_searching")
                self.pin_botoes.set_visible(p.get("tipo") == "confirmar")
                if p.get("tipo") == "ha":  # integracao Caixinha do Home Assistant pedindo para parear
                    self.pin_txt.set_text("O Home Assistant quer configurar esta caixinha.\n"
                                          "Digite este código lá (vale 3 minutos):")
                    self.pin_cod.set_text(p["codigo"])
                elif p.get("codigo"):
                    self.pin_txt.set_text(f"Parear com “{p['aparelho']}”?\nConfira se o código é o mesmo no aparelho.")
                    self.pin_cod.set_text(p["codigo"])
                else:
                    self.pin_txt.set_text(f"“{p['aparelho']}” quer se conectar à caixinha.")
                    self.pin_cod.set_text("")
                self.pin_box.set_visible(True)
                sway("workspace", "inicio")
            else:
                self.pin_box.set_visible(False)
        # configurada pela integracao do HA: o caixinha_bt reinicia com o MQTT novo; a tela recarrega (painel Casa)
        if e.get("ha_ok") and self._mudou("ha_ok", e.get("ha_ok")) and getattr(self, "_ha_ok_visto", None) is not None:
            self.pin_botoes.set_visible(False)
            self.pin_txt.set_text("Pronto! Caixinha ligada ao Home Assistant.\nA tela recarrega em instantes.")
            self.pin_cod.set_text("")
            self.pin_box.set_visible(True)
            GLib.timeout_add_seconds(4, lambda: (self.reinicia_interface(), False)[1])
        self._ha_ok_visto = e.get("ha_ok")
        if e.get("nome") and e.get("nome") != getattr(self, "nome_caixinha", None):
            self.nome_caixinha = e["nome"]
        self.ajustes.atualiza_estado()
        return False

    def renomear(self, nome):
        """Nome da caixinha: central de acoes, Home Assistant (MQTT + mDNS), Bluetooth e Moonlight (Sunshine)."""
        nome = " ".join((nome or "").split())[:40]
        if not nome:
            return
        self.nome_caixinha = nome
        api_cmd("renomear", nome)
        if hasattr(self, "rapida"):
            self.rapida.lbl_nome.set_text(nome)
        # o Sunshine le o nome ao iniciar (multimidia-sunshine): reinicia depois do caixinha_bt gravar
        GLib.timeout_add_seconds(2, lambda: (subprocess.Popen(["/usr/local/bin/multimidia-sunshine"],
                                                              start_new_session=True), False)[1])

    def escolher_player(self, nome):
        self.mpris.escolhido = nome
        self._mostra_player()

    def _mostra_player(self):
        m = self.mpris
        for pa in self.paineis:
            pa.mostra_player(m)
        atual = m.players.get(m.atual() or "", {})
        self.barra_play.get_child().set_text("pause" if atual.get("estado") == "Playing" else "play_arrow")
        self.barra_faixa.set_text(" — ".join(x for x in (atual.get("titulo"), atual.get("artista")) if x))
        for c in self.cartoes:  # cartao do inicio e o player ao lado do relogio (tela dividida)
            c.atualiza(atual)
        self._atualiza_barra()
        self._envia_tocando(atual)
        return False

    def _tique_tempo(self):
        """A cada segundo: a barra de tempo dos players anda (a posicao nao tem aviso no MPRIS)."""
        if self.cartoes:
            self.mpris.posicao(lambda pos, dur, pode: (self._confere_posicao(pos, dur),
                                                       [c.tempo_atual(pos, dur, pode) for c in self.cartoes]))
        return True

    def _ident_tocando(self):
        """O app que e o reprodutor atual (para esconder a faixa repetida na barra)."""
        nome = self.mpris.players.get(self.mpris.atual() or "", {}).get("nome", "")
        return {"YT Music": "ytmusic", "Rádio": "radio"}.get(nome)

    def _atualiza_barra(self):
        """1a linha da barra (faixa + anterior/play/proxima) so aparece quando o player nao esta na tela:
        some no inicio (o cartao ja tem tudo), com o app que esta tocando em tela cheia e na tela dividida com o
        relogio+player ou com o app que esta tocando numa das metades."""
        if hasattr(self, "barra_nova"):
            self.barra_nova.atualiza()
        self._barra_modo_confere()
        if not hasattr(self, "barra_l1") or not OCULTAR_FAIXA:
            return False
        # some sempre que o player ja aparece na tela: no inicio, com o app que esta tocando em tela cheia e na tela
        # dividida com o Relogio (que tem o player) ou com o app que esta tocando numa das metades
        tocando = self._ident_tocando()
        if getattr(self, "casa_cheia", False):
            some = False
        elif self.dividido:
            rel = any(v is None for v in self.metades.values()) and \
                self.lanc_pilha.get_visible_child_name() == "relogio" and getattr(self, "_card_rel_visivel", True)
            some = rel or (tocando is not None and tocando in self.metades.values())
        elif self._app_cheio:
            some = self._app_cheio == tocando
        else:
            some = self.pilha.get_visible_child_name() == "inicio"
        self._faixa_some = some
        self._faixa_sincroniza()
        return False

    def _faixa_sincroniza(self):
        """Janela da 1a linha: aparece fora da tela dividida automatica, quando o player nao esta na tela.
        So mapeia/desmapeia (nunca muda de tamanho)."""
        fw = getattr(self, "faixa_w", None)
        if fw is None:
            return
        mostra = False  # a faixa de player acima da barra saiu do sistema (o player fica no inicio e na central rapida)
        self.barra_l1.set_visible(mostra)  # quem le barra_l1.get_visible() continua certo
        if mostra != fw.get_visible():
            fw.set_visible(mostra)
            if mostra:
                fw.present()

    # -------------------------------------------------- barra que se esconde sozinha (tela dividida, como no Windows)
    BARRA_SOME = 4  # s parado ate a doca descer

    def _barra_deve_fixar(self):
        """Tela inicial: a doca fica sempre a mostra (nunca desce). Com app / pagina na tela ela desce e volta
        pela alca."""
        return (not self.dividido and not getattr(self, "_app_cheio", None) and not getattr(self, "casa_cheia", False)
                and self.pilha.get_visible_child_name() == "inicio")

    def _barra_modo_confere(self):
        """A barra e SEMPRE a doca flutuante (nunca reserva espaco: mudar a zona exclusiva fazia o sway
        redimensionar a central e a tela pulava). Inicio: doca a mostra, presa. Resto: desce e mostra a alca."""
        if not LS or not hasattr(self, "barra"):
            return
        if not self._barra_auto:
            self._barra_auto_liga(True)
        casa = self._barra_deve_fixar()
        if casa == getattr(self, "_barra_casa", None):
            return
        self._barra_casa = casa
        if casa:
            self._barra_cancela_some()
            self._pegador_mostra(False)
            self._alca_mostra(False)
            if self._barra_fora or not self.barra.get_visible():
                self._barra_desliza(True)
            self._alca_mostra(False)
        else:
            if not getattr(self, "_barra_div_fixa", False):
                self._barra_desliza(False)  # desce deslizando (nada some de repente)

    def _alca(self):
        """Alca discreta embaixo, no meio: tocar faz a doca subir."""
        if hasattr(self, "_alca_w"):
            return self._alca_w
        w = Gtk.Window(application=self, title="alca")
        w.add_css_class("casa-janela")
        LS.init_for_window(w)
        LS.set_layer(w, LS.Layer.OVERLAY)
        LS.set_anchor(w, LS.Edge.BOTTOM, True)
        LS.set_exclusive_zone(w, 0)
        LS.set_namespace(w, "alca")
        area = Gtk.Box(width_request=220, height_request=30)
        area.add_css_class("alca-area")
        risco = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.END, hexpand=True, margin_bottom=9)
        risco.add_css_class("alca")
        self._alca_risco = risco
        area.append(risco)
        w.set_child(area)
        t = Gtk.GestureClick()
        t.connect("pressed", lambda *_: self._barra_sobe())
        area.add_controller(t)
        arr = Gtk.GestureDrag()  # deslizar para cima tambem
        arr.connect("drag-update", lambda _g, dx, dy: self._barra_sobe() if dy < -12 else None)
        area.add_controller(arr)
        self._alca_gestos = (t, arr)
        self._alca_w = w
        GLib.timeout_add_seconds(2, self._alca_vigia)
        return w

    def _alca_vigia(self):
        """Rede de seguranca (a alca ja "travou": doca embaixo e tocar na alca nao fazia nada):
        - doca escondida com app na tela, mas a janela da alca nao esta la -> mostra de novo;
        - gesto preso (o touch cai junto com o hub USB da tela no meio de um toque e o "soltou" nunca chega; o
          gesto fica ativo para sempre e ignora os toques seguintes) -> zera o gesto."""
        try:
            if self._barra_auto and self._barra_fora and not getattr(self, "_barra_casa", False)                     and not self._alca_w.get_visible():
                print("alca: estava sumida com a doca embaixo - mostrando", flush=True)
                self._alca_mostra(True)
            agora = time.time()
            for g in self._alca_gestos:
                if g.is_active():
                    ini = getattr(g, "_ativo_desde", None) or agora
                    g._ativo_desde = ini
                    if agora - ini > 4:
                        print("alca: gesto preso - zerando", flush=True)
                        g.reset()
                        g._ativo_desde = None
                else:
                    g._ativo_desde = None
        except Exception as e:
            print("alca vigia:", e, flush=True)
        return True

    ALCA_APAGA = 3.5  # s que o risco da alca fica a vista (a area de toque continua la)

    def _alca_mostra(self, sim):
        if not LS:
            return
        w = self._alca()
        if getattr(self, "_alca_job", None):
            GLib.source_remove(self._alca_job)
            self._alca_job = None
        if sim and getattr(self, "_barra_casa", False):
            sim = False  # no inicio a doca nao desce: sem alca
        if sim:
            self._alca_risco.remove_css_class("apagada")
            w.set_opacity(1)
            w.present()

            def apaga():
                self._alca_job = None
                self._alca_risco.add_css_class("apagada")
                return False
            self._alca_job = GLib.timeout_add(int(self.ALCA_APAGA * 1000), apaga)
        else:
            w.set_visible(False)

    def _alca_lembra(self):
        """Um app abriu: o risco da alca reaparece por uns segundos (se a doca estiver escondida)."""
        if LS and self._barra_auto and self._barra_fora and not getattr(self, "_barra_casa", False):
            self._alca_mostra(True)
        return False

    # ---- "pegador": janela transparente por baixo da doca (e dos paineis abertos por ela). Tocar / rolar fora
    # da doca cai nele e fecha tudo (doca + central rapida / calendario / ajustes / menus)
    def _pegador(self):
        if hasattr(self, "_peg_w"):
            return self._peg_w
        w = Gtk.Window(application=self, title="pegador")
        w.add_css_class("casa-janela")
        LS.init_for_window(w)
        LS.set_layer(w, LS.Layer.OVERLAY)
        for borda in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
            LS.set_anchor(w, borda, True)
        LS.set_exclusive_zone(w, 0)
        LS.set_namespace(w, "pegador")
        borda_mouse.libera(w)  # cobre a faixa do Lan Mouse (camada OVERLAY com app aberto)
        area = Gtk.Box(hexpand=True, vexpand=True)
        area.add_css_class("pegador")
        w.set_child(area)
        t = Gtk.GestureClick()
        t.connect("pressed", lambda *_: GLib.idle_add(self._doca_fecha_fora))
        area.add_controller(t)
        r = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.BOTH_AXES)
        r.connect("scroll", lambda *_: (GLib.idle_add(self._doca_fecha_fora), True)[1])
        area.add_controller(r)
        self._peg_w = w
        return w

    def _barra_doca_esconde(self):
        """Saindo do inicio por baixo de uma capa (transicao): a doca some na hora, sem deslizar."""
        if LS and self._barra_auto:
            self._barra_casa = False
            self._barra_desliza(False, instante=True)

    def _pegador_mostra(self, sim):
        """True se o pegador acabou de ser mapeado agora (fica por cima de quem ja estava)."""
        if not LS:
            return False
        if sim:
            novo = not self._pegador().get_visible()
            self._peg_w.present()
            return novo
        if hasattr(self, "_peg_w"):
            self._peg_w.set_visible(False)
        return False

    def liga_fora(self, fundo, fechar):
        """Fundo (fora do painel) de um painel / menu: tocar ou rolar ali fecha o painel - e a doca, se ele foi
        aberto por ela."""
        def fecha(*_):
            fechar()
            GLib.idle_add(self._doca_fecha_fora)
        g = Gtk.GestureClick()
        g.connect("released", fecha)
        fundo.add_controller(g)
        r = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.BOTH_AXES)
        r.connect("scroll", lambda *a: (fecha(), True)[1])
        fundo.add_controller(r)

    def _doca_fecha_fora(self):
        """Toque / rolagem fora da doca: fecha os paineis dela e a doca desce."""
        self._pegador_mostra(False)
        try:
            rapida_ui.fecha_tudo(self)
        except Exception as e:
            print("doca: fecha paineis:", e, flush=True)
        if hasattr(self, "_menu_app_win") and self._menu_app_win.get_visible():
            self._menu_app_win.set_visible(False)
        if self.flut.get_visible():
            self.fechar_flutuante()
        if hasattr(self, "drawer") and self.drawer.aberto():
            return False  # fechou so o menu de um app da gaveta: a gaveta continua, e a doca junto
        if hasattr(self, "barra_nova") and self.barra_nova.mais_aberto():
            return False  # idem para o painel do "+N" da barra
        if self._barra_auto and not getattr(self, "_barra_casa", False) and not getattr(self, "_barra_div_fixa", False):
            self._barra_dentro = False
            self._barra_cancela_some()
            self._barra_desliza(False)
        return False

    def _barra_auto_liga(self, sim):
        """Na tela dividida os apps usam a tela toda e a barra fica escondida; encostar / tocar na borda de baixo a
        faz subir por cima dos apps, e ela desce sozinha depois de BARRA_SOME s sem uso."""
        if not LS or sim == self._barra_auto:
            return
        self._barra_auto = sim
        self._ws_h = None  # a barra entrou/saiu: a altura livre do sway muda (ver _confere_divisao)
        self._faixa_sincroniza()
        if sim:
            LS.set_exclusive_zone(self.barra, 0)
            self._barra_camada()
            self._barra_div_fixa = False
            self.barra.add_css_class("flutua")  # doca: cantos redondos, solta das bordas
            self._barra_desliza(False, instante=True)
            self._barra_casa = None  # _barra_modo_confere decide (inicio: sobe de volta)
            self._alca_mostra(True)
            self._borda_mostra(True)
            # o sway so libera o espaco da barra no proximo quadro: as metades sao remontadas com a tela toda
            GLib.timeout_add(90, lambda: (self.dividido and self._monta_divisao(), False)[1])
        else:
            self._barra_fixa()

    def _barra_camada(self):
        """Doca por cima dos apps; com o Kronos aberto ela desce uma camada, para nunca disputar a frente com ele
        (as duas na mesma camada: a barra piscava por cima do painel). Com o descanso na tela tambem: voltar para a
        camada da frente poria a doca por cima dele."""
        if LS and self._barra_auto:
            d = getattr(self, "descanso", None)
            atras = getattr(self, "_kronos_alt", 0) or (d is not None and d.win.get_visible())
            LS.set_layer(self.barra, LS.Layer.TOP if atras else LS.Layer.OVERLAY)

    def _barra_fixa(self):
        """Barra normal (fora da tela dividida): fixa, visivel, reservando espaco. Cancela qualquer animacao
        pendente (uma animacao de "descer" em andamento escondia a barra para sempre)."""
        self._barra_auto = False
        self._barra_div_fixa = False
        self._barra_anim = getattr(self, "_barra_anim", 0) + 1
        self.barra.remove_css_class("flutua")
        self._alca_mostra(False)
        if self.barra.get_child():
            self.barra.get_child().remove_css_class("fora")
        if hasattr(self, "_borda"):
            self._borda.set_visible(False)
        self._barra_cancela_some()
        self.barra._fade = getattr(self.barra, "_fade", 0) + 1  # cancela um fade de "sumir" em andamento
        LS.set_layer(self.barra, LS.Layer.TOP)
        LS.set_margin(self.barra, LS.Edge.BOTTOM, 0)
        LS.auto_exclusive_zone_enable(self.barra)
        self.barra.set_opacity(1)
        self.barra.present()
        self._barra_fora = False
        self._barra_dentro = False
        self._faixa_sincroniza()

    def _confere_divisao(self):
        """Tela dividida: a cada 0,3 s confere com o sway se as janelas estao onde a pilula diz. A barra muda de
        altura (com / sem a linha da faixa) e o sway da o espaco que sobrou so para o app de baixo - ele subia por
        cima da pilula. Qualquer desencontro: remonta na hora."""
        if not self.dividido:
            self._conf_id = None
            return False
        if getattr(self, "_trans", None) or getattr(self, "_arrastando", False) or                 time.time() - getattr(self, "_conf_ult", 0) < 0.8:
            return True
        try:
            arv = json.loads(sway("-t", "get_tree") or "{}")
        except ValueError:
            return True
        ws = None
        pilha = [arv]
        while pilha:
            n = pilha.pop()
            if n.get("type") == "workspace" and n.get("name") == "inicio":
                ws = n
                break
            pilha += n.get("nodes", [])
        if not ws or len(ws.get("nodes", [])) < 2:
            return True  # montando agora
        if len(ws["nodes"]) > 2:  # uma janela nova (ex.: o Chromium abriu outra) caiu no meio da divisao
            if getattr(self, "_conf_n", 0) < 3:
                self._conf_n = getattr(self, "_conf_n", 0) + 1
                print(f"divisao: {len(ws['nodes'])} janelas no espaco - remontando", flush=True)
                self._conf_ult = time.time()
                self._reposiciona()
            return True
        h_ws = ws["rect"]["height"]
        if not self._barra_auto:
            self._ws_h = h_ws
        h_cima = ws["nodes"][0]["rect"]["height"]
        esperado = self._tile_metade("cima")[3]
        if abs(h_cima - esperado) <= 3 and abs(h_ws - self._util()) <= 3:
            self._conf_n = 0
        elif getattr(self, "_conf_n", 0) < 3:  # nao fica remontando sem parar se o sway nao obedecer
            self._conf_n = getattr(self, "_conf_n", 0) + 1
            print(f"divisao: desencontro (sway {h_cima}/{h_ws}, esperado {esperado}/{self._util()}) - remontando",
                  flush=True)
            self._conf_ult = time.time()
            self._reposiciona()
        return True

    def _barra_layout(self, _sup, _w, h):
        if h == getattr(self, "_barra_alt", h):
            return
        self._barra_alt = h
        if self.dividido and not self._barra_auto:
            def vai():
                if self.dividido and not self._barra_auto and not getattr(self, "_trans", None):
                    self._reposiciona()
                return False
            GLib.timeout_add(60, vai)

    def _vigia_barra(self):
        """A cada segundo: fora da tela dividida a barra TEM que estar fixa e visivel (rede de seguranca)."""
        sup = self.barra.get_surface()
        if sup is not None and getattr(self, "_barra_sup", None) is not sup:
            self._barra_sup = sup
            self._barra_alt = sup.get_height()
            sup.connect("layout", self._barra_layout)
        if LS:
            self._barra_modo_confere()
            if self._barra_deve_fixar() and (self._barra_fora or not self.barra.get_visible()
                                              or self.barra.get_opacity() < 1):
                print("barra: estava escondida no inicio - voltou", flush=True)
                self._barra_desliza(True)
            h = sup.get_height() if sup is not None else 0
            if h > 20 and hasattr(self, "ini_espaco") and self.ini_espaco.get_size_request()[1] != h:
                self.ini_espaco.set_size_request(-1, h)
        return True

    def _borda_mostra(self, sim):
        # (a faixa de baixo que levantava a barra saiu: pelo Moonlight o toque chega como mouse e a barra subia
        # ao rolar / deslizar. Agora a barra aparece pelo menu da pilula - "Mostrar barra")
        sim = False
        if not hasattr(self, "_borda"):
            return
            w = Gtk.Window(application=self, title="borda")
            w.add_css_class("casa-janela")
            LS.init_for_window(w)
            LS.set_layer(w, LS.Layer.OVERLAY)
            for b in (LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
                LS.set_anchor(w, b, True)
            LS.set_exclusive_zone(w, 0)
            LS.set_namespace(w, "borda")
            # 14 px: pelo Moonlight (tela escalada, mouse rapido) 6 px era facil de "pular" sem cair dentro
            faixa = Gtk.Box(height_request=14, hexpand=True)
            faixa.add_css_class("borda-quente")  # fundo quase transparente: a area recebe toque/ponteiro
            w.set_child(faixa)
            m = Gtk.EventControllerMotion()

            def ponteiro(c, *_):
                # so o MOUSE encostando conta: dedo arrastando (deslizar o card, rolar) nao faz a barra subir;
                # nem o mouse com botao apertado (arrastando alguma coisa)
                d = c.get_current_event_device()
                if d is not None and d.get_source() == Gdk.InputSource.TOUCHSCREEN:
                    return
                if c.get_current_event_state() & (Gdk.ModifierType.BUTTON1_MASK | Gdk.ModifierType.BUTTON3_MASK):
                    return
                self._borda_tocada("mouse")
            m.connect("enter", ponteiro)
            m.connect("motion", ponteiro)  # qualquer movimento ali (nao so a entrada)
            faixa.add_controller(m)
            t = Gtk.GestureClick()  # toque / clique que COMECA na borda: sobe
            t.connect("pressed", lambda *_: (print("barra: subiu (toque na borda)", flush=True), self._barra_sobe()))
            faixa.add_controller(t)
            self._borda = w
        if sim:
            self._borda.present()
        else:
            self._borda.set_visible(False)

    def _borda_tocada(self, fonte=""):
        # o cursor "estacionado" pelo vigia de ociosidade (canto de baixo) nao conta como encostar
        if time.time() - getattr(self, "_estacionou_em", 0) < 0.8 or getattr(self, "_estacionado", False):
            return
        if getattr(self, "_botao_apertado", False) or time.time() - getattr(self, "_botao_em", 0) < 0.8:
            return  # arrastando (deslizar / rolar) ou acabou de soltar o dedo: nao e "encostar" o mouse
        if self._barra_fora:
            print(f"barra: subiu ({fonte} na borda)", flush=True)
            self._barra_sobe()

    def _barra_sobe(self):
        if not self._barra_auto:
            return
        if self._barra_fora:
            self._barra_desliza(True)
        self._barra_agenda_some()

    def _barra_cancela_some(self):
        if getattr(self, "_barra_job", None):
            GLib.source_remove(self._barra_job)
            self._barra_job = None

    def _barra_agenda_some(self):
        self._barra_cancela_some()
        if getattr(self, "_barra_div_fixa", False) or getattr(self, "_barra_casa", False):
            return  # mostrada pelo menu ("Ocultar barra") / tela inicial: nao desce sozinha
        if getattr(self, "_barra_dentro", False):
            return  # o ponteiro esta em cima da barra: espera ele sair

        def some():
            self._barra_job = None
            painel = any(getattr(getattr(self, n, None), "win", None) is not None and getattr(self, n).win.get_visible()
                         for n in ("rapida", "calendario", "ajustes_flut", "drawer")) or self.flut.get_visible() or \
                (hasattr(self, "_menu_app_win") and self._menu_app_win.get_visible()) or \
                (hasattr(self, "barra_nova") and self.barra_nova.mais_aberto())  # painel do "+N" (demais apps)
            if painel:  # um painel / menu aberto pela doca: ela espera ele fechar
                self._barra_agenda_some()
                return False
            if self._barra_auto and not getattr(self, "_barra_dentro", False) and \
                    not getattr(self, "_barra_casa", False):
                self._barra_desliza(False)
            return False
        self._barra_job = GLib.timeout_add(int(self.BARRA_SOME * 1000), some)

    def _barra_desliza(self, aparece, instante=False):
        """Tela dividida: a barra (doca flutuante) sobe / desce deslizando. A janela fica parada; quem anda e o
        conteudo, por transform no CSS (transicao do proprio GTK, quadro a quadro) - nada muda de tamanho e o
        compositor nao precisa redimensionar nada. (Empurrar a janela para fora da tela pela margem fazia o
        compositor parar de mandar quadros e a barra sumia de vez.)"""
        self._barra_fora = not aparece
        self._barra_anim = getattr(self, "_barra_anim", 0) + 1
        meu = self._barra_anim
        if hasattr(self, "_borda") and self._barra_auto:  # barra a mostra: a faixa nao rouba toques dela
            self._borda_mostra(not aparece)
        cx = self.barra.get_child()
        self.barra._fade = getattr(self.barra, "_fade", 0) + 1  # cancela fade antigo
        if self._barra_auto:
            if aparece or instante:
                self._alca_mostra(not aparece)
            else:  # descendo: a alca aparece quando a doca ja saiu de vista
                GLib.timeout_add(self.BARRA_DESLIZE_MS + 60,
                                 lambda: (self._barra_anim == meu and self._barra_fora and self._alca_mostra(True), False)[1])
            # pegador por baixo da doca: so quando ela sobe por cima de um app (nao no inicio nem presa pelo menu)
            novo = self._pegador_mostra(aparece and not getattr(self, "_barra_casa", False)
                                        and not getattr(self, "_barra_div_fixa", False))
            if aparece and novo and self.barra.get_visible():
                self.barra.set_visible(False)  # remapeia por cima do pegador
                cx and cx.add_css_class("fora")
        self.barra.set_opacity(1)
        if aparece:
            if instante or cx is None:
                cx and cx.remove_css_class("fora")
                self.barra.present()
                return
            if not self.barra.get_visible():
                cx.add_css_class("fora")  # comeca embaixo, fora da vista
                self.barra.present()

            def sobe(*_a):
                if self._barra_anim == meu:
                    cx.remove_css_class("fora")  # a transicao do CSS leva ate o lugar
                return False
            # dois quadros depois de aparecer: o GTK precisa ter desenhado a posicao "fora" para animar a partir dela
            GLib.timeout_add(40, sobe)
            return
        if instante or cx is None or not self.barra.get_visible():
            self.barra.set_visible(False)
            cx and cx.add_css_class("fora")
            return
        cx.add_css_class("fora")

        def esconde():
            if self._barra_anim == meu and self._barra_fora:
                self.barra.set_visible(False)
            return False
        GLib.timeout_add(self.BARRA_DESLIZE_MS + 40, esconde)

    BARRA_DESLIZE_MS = 360

    # -------------------------------------------------- faixa/capa para o HA e telas externas (via caixinha_bt)
    def _envia_tocando(self, atual):
        t = {"player": atual.get("nome", ""), "estado": atual.get("estado", "Stopped") if atual else "Stopped",
             "titulo": atual.get("titulo", ""), "artista": atual.get("artista", "")}
        if self._mudou("tocando", t):
            self._manda_tocando(t)
        url = atual.get("capa", "")
        if self._mudou("capa_enviada", url):
            threading.Thread(target=self._envia_capa, args=(url,), daemon=True).start()

    def _manda_tocando(self, t):
        """Faixa + posicao (a telinha conta o tempo sozinha a partir daqui)."""
        def vai(pos=0, dur=0, _pode=False):
            self._pos_enviada = (time.time(), pos, t)
            api_cmd("tocando", {**t, "pos": pos, "dur": dur})
        vai() if t["estado"] == "Stopped" else self.mpris.posicao(vai)

    def _confere_posicao(self, pos, dur):
        """Alguem arrastou a barra da musica: avisa a telinha (so quando o tempo nao bate)."""
        em, antes, t = getattr(self, "_pos_enviada", (0, 0, None))
        if t and abs(pos - antes - ((time.time() - em) if t["estado"] == "Playing" else 0)) > 3:
            self._pos_enviada = (time.time(), pos, t)
            api_cmd("tocando", {**t, "pos": pos, "dur": dur})

    def _envia_capa(self, url):
        import base64
        jpeg = b""
        try:
            if url:
                if url.startswith("file://"):
                    with open(urllib.request.url2pathname(url[7:]), "rb") as f:
                        dados = f.read()
                else:
                    with urllib.request.urlopen(url, timeout=8) as r:
                        dados = r.read()
                jpeg = capa_jpeg(dados)
        except Exception as e:
            print("capa:", e, flush=True)
        if self.assinaturas.get("capa_enviada") == json.dumps(url, sort_keys=True):  # ainda e a faixa atual
            api_cmd("capa", {"url": url, "jpeg": base64.b64encode(jpeg).decode()})

    def _ouve_midia(self):
        """Comandos de midia do HA/telinha (MQTT) chegam pelo caixinha_bt em long-poll."""
        while True:
            try:
                with urllib.request.urlopen(API + "/midia?espera=25", timeout=35) as r:
                    for m in json.loads(r.read()).get("comandos", []):
                        GLib.idle_add(lambda m=m: (self.mpris.chama(m), False)[1])
            except Exception:
                time.sleep(3)


if __name__ == "__main__":
    Central().run(None)
