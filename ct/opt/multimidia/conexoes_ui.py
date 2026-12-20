"""
App Conexoes: tudo de fora que a caixinha usa (Home Assistant, Frigate, MQTT, Proxmox, Music Assistant / MPD,
YouTube Music, lan-mouse, Sunshine, extensao "Tocar na Caixinha"). Lista com o estado de cada uma; tocando, os
dados dela (enderecos, tokens e senhas - visiveis), Testar e Salvar.

Cada conexao mora no arquivo dela (KEY=valor), que os modulos da central leem ao abrir: salvar grava o arquivo e
"Aplicar" reinicia a central (o multimidia-ui sobe de novo em 1 s). lan-mouse: config.toml + reinicia o servico.
"""
import json
import os
import re
import socket
import ssl
import subprocess
import threading
import urllib.request

from gi.repository import GLib, Gtk, Pango

import rapida_ui
import tema

CONEXOES_ENV = "/etc/multimidia/conexoes.env"
LANMOUSE = "/home/som/.config/lan-mouse/config.toml"

# id, nome, glifo, cor, arquivo, campos [(chave, rotulo, padrao)], teste
CONEXOES = [
    ("ha", "Home Assistant", "home", "#13a37a", "/etc/multimidia/ha.env",
     [("HA_URL", "Endereço", ""), ("HA_TOKEN", "Token de acesso", "")], "ha"),
    ("frigate", "Frigate", "videocam", "#534AB7", "/etc/multimidia/frigate.env",
     [("FRIGATE_URL", "Endereço", "http://192.168.3.98:5000"),
      ("FRIGATE_RTSP", "Vídeo (RTSP)", "rtsp://192.168.3.98:8554")], "frigate"),
    ("mqtt", "MQTT (Mosquitto)", "sensors", "#0F6E56", "/etc/caixinha/mqtt.env",
     [("MQTT_HOST", "Servidor", "192.168.3.101"), ("MQTT_PORT", "Porta", "1883"),
      ("MQTT_USER", "Usuário", ""), ("MQTT_PASS", "Senha", "")], "mqtt"),
    ("proxmox", "Proxmox (Sistema)", "dns", "#5F5E5A", "/etc/multimidia/proxmox.env",
     [("PVE_URL", "Endereço", ""), ("PVE_NODE", "Nó", "housebueno"), ("PVE_TOKEN", "Token da API", "")], "proxmox"),
    ("musica", "Serviço de som / MPD", "music_note", "#7F77DD", CONEXOES_ENV,
     [("MA_URL", "Serviço de som (caixinha-bt)", "http://127.0.0.1:8095"), ("MPD_HOST", "MPD", "127.0.0.1"),
      ("MPD_PORT", "Porta do MPD", "6600")], "musica"),
    ("ytm", "YouTube Music (app)", "smart_display", "#e62117", CONEXOES_ENV,
     [("YTM_URL", "Endereço da API", "http://127.0.0.1:26538")], "ytm"),
    ("lanmouse", "lan-mouse", "mouse", "#185FA5", LANMOUSE,
     [("PC_IP", "IP do PC", ""), ("PORTA", "Porta", "4242")], "lanmouse"),
    ("sunshine", "Sunshine", "cast", "#BA7517", "/etc/multimidia/sunshine.creds",
     [("SUNSHINE_USUARIO", "Usuário", ""), ("SUNSHINE_SENHA", "Senha", "")], "sunshine"),
    ("ponte", "Extensão “Tocar na Caixinha”", "extension", "#D4537E", "/var/lib/multimidia/ponte.chave",
     [("CHAVE", "Chave", "")], "ponte"),
    # ---- servidor ia-local (CT 107): tudo que o Kronos usa de la
    ("ia_whisper", "Whisper (entende a fala)", "mic", "#1d9e75", CONEXOES_ENV,
     [("IA_WHISPER", "Endereço", "tcp://192.168.3.107:10300")], "wyoming"),
    ("ia_filtro", "Filtro de voz", "shield", "#0F6E56", CONEXOES_ENV,
     [("IA_FILTRO", "Endereço", "tcp://192.168.3.107:10350")], "wyoming"),
    ("ia_cadastro", "Cadastro de pessoas", "person", "#7F77DD", CONEXOES_ENV,
     [("IA_CADASTRO", "Endereço", "http://192.168.3.107:10351")], "cadastro"),
    ("ia_palavra", "Palavra de ativação", "graphic_eq", "#D85A30", CONEXOES_ENV,
     [("IA_PALAVRA", "Endereço", "tcp://192.168.3.107:10400")], "wyoming"),
    ("ia_ollama", "Ollama (pensa a resposta)", "smart_toy", "#534AB7", CONEXOES_ENV,
     [("IA_OLLAMA", "Endereço", "http://192.168.3.107:11434")], "ollama"),
    ("ia_ponte", "Filtro do Ollama (usado pelo HA)", "filter_alt", "#185FA5", CONEXOES_ENV,
     [("IA_PONTE", "Endereço", "http://192.168.3.107:11435")], "ollama"),
    ("ia_busca", "Busca na web (SearXNG)", "search", "#BA7517", CONEXOES_ENV,
     [("IA_BUSCA", "Endereço", "http://192.168.3.107:8888")], "searx"),
    ("ia_app", "Serviço IA local", "dns", "#5F5E5A", CONEXOES_ENV,
     [("IA_APP", "Endereço", "http://192.168.3.107:9000")], "porta"),
]
IA_DIRETO = {"ia_whisper", "ia_cadastro", "ia_palavra"}  # a propria caixinha usa; os outros, so o Home Assistant
_POR_HA = ("Quem usa este serviço é o Home Assistant. Mudar aqui muda só o que a caixinha testa: "
           "para trocar de verdade, mude também na integração do Home Assistant.")
DICA = {"ia_filtro": _POR_HA, "ia_ollama": _POR_HA, "ia_ponte": _POR_HA, "ia_busca": _POR_HA, "ia_app": _POR_HA,
        "ia_whisper": "A caixinha usa para conferir se foi mesmo “Kronos”. Para transcrever os pedidos, quem usa é o "
                      "Home Assistant (o endereço de lá muda na integração dele).",
        "ia_palavra": "A caixinha usa para conferir o nome antes de acordar.",
        "ia_cadastro": "Usado em Ajustes › Voz › Pessoas.",
        "lanmouse": "Porta onde a caixinha espera o PC · aplicar reinicia o lan-mouse",
        "ponte": f"Endereço {__import__('local').ip()} · porta 8097",
        "sunshine": "Login do painel do Sunshine (porta 47990)"}

CSS = """
.cx-raiz { padding: 22px 22px 18px 22px; }
.cx-titulo { font-size: 26px; font-weight: 600; color: white; }
.cx-grupo { background: alpha(white, 0.08); border-radius: 24px; }
button.cx-item, .cx-item { background: none; border: none; box-shadow: none; border-radius: 0; padding: 12px 18px;
                 color: white; border-bottom: 1px solid alpha(white, 0.07); }
button.cx-item:hover { background: alpha(white, 0.05); }
button.cx-item.ultimo, .cx-grupo > :last-child { border-bottom: none; }
.cx-ic { min-width: 44px; min-height: 44px; border-radius: 999px; }
.cx-ic .icone { font-size: 24px; color: white; }
.cx-nome { font-size: 17px; font-weight: 600; }
.cx-sub { font-size: 13px; color: alpha(white, 0.62); }
.cx-dot { min-width: 10px; min-height: 10px; border-radius: 999px; background: alpha(white, 0.25); }
.cx-dot.ok { background: #5DCAA5; }
.cx-dot.erro { background: #E24B4A; }
.cx-rot { font-size: 13px; color: alpha(white, 0.7); margin: 0 4px; }
entry.cx-campo { background: alpha(white, 0.08); color: white; border-radius: 14px; min-height: 46px;
                 border: 1px solid alpha(white, 0.10); font-size: 15px; padding: 0 14px; }
entry.cx-campo:focus-within { border-color: #6CCBFF; }
entry.cx-campo.mono { font-family: monospace; font-size: 13px; }
button.cx-bt { border-radius: 999px; min-height: 46px; padding: 0 24px; border: none; box-shadow: none;
               background: alpha(white, 0.10); color: white; font-size: 15px; font-weight: 600; }
button.cx-bt.forte { background: #6CCBFF; color: #0A2A4D; }
.cx-res { font-size: 14px; color: alpha(white, 0.8); }
.cx-res.ok { color: #5DCAA5; }
.cx-res.erro { color: #F09595; }
"""


# ---------------------------------------------------------------- arquivos
def le_env(caminho):
    out = {}
    try:
        for linha in open(caminho, encoding="utf8"):
            k, _, v = linha.strip().partition("=")
            if k and not k.startswith("#"):
                out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


def grava_env(caminho, valores):
    """Troca so as chaves dadas, mantendo comentarios e o resto do arquivo (grava no lugar: o diretorio e do root,
    o arquivo e do grupo som)."""
    try:
        linhas = open(caminho, encoding="utf8").read().splitlines()
    except OSError:
        linhas = []
    feitas = set()
    for n, l in enumerate(linhas):
        k = l.partition("=")[0].strip()
        if k in valores and not l.lstrip().startswith("#"):
            linhas[n] = f"{k}={valores[k]}"
            feitas.add(k)
    linhas += [f"{k}={v}" for k, v in valores.items() if k not in feitas]
    with open(caminho, "w", encoding="utf8") as f:
        f.write("\n".join(linhas) + "\n")


def le_valores(cid, arquivo, campos):
    if cid == "lanmouse":
        try:
            t = open(arquivo, encoding="utf8").read()
        except OSError:
            t = ""
        ip = re.search(r'ips\s*=\s*\["([^"]*)"', t)
        porta = re.search(r'^\s*port\s*=\s*(\d+)', t, re.M)
        return {"PC_IP": ip.group(1) if ip else "", "PORTA": porta.group(1) if porta else "4242"}
    if cid == "ponte":
        try:
            return {"CHAVE": open(arquivo, encoding="utf8").read().strip()}
        except OSError:
            return {"CHAVE": ""}
    e = le_env(arquivo)
    return {k: e.get(k, pad) for k, _r, pad in campos}


def grava_valores(cid, arquivo, v):
    if cid == "lanmouse":
        t = open(arquivo, encoding="utf8").read()
        t = re.sub(r'(ips\s*=\s*\[)"[^"]*"', lambda m: f'{m.group(1)}"{v["PC_IP"]}"', t, count=1)
        t = re.sub(r'^(\s*port\s*=\s*)\d+', lambda m: f'{m.group(1)}{v["PORTA"]}', t, count=1, flags=re.M)
        with open(arquivo, "w", encoding="utf8") as f:
            f.write(t)
        return
    if cid == "ponte":
        with open(arquivo, "w", encoding="utf8") as f:
            f.write(v["CHAVE"].strip() + "\n")
        return
    grava_env(arquivo, v)


def ia_endereco(chave):
    """Endereco salvo de um servico do ia-local (ou o padrao). Lido na hora: mudar em Conexoes ja vale."""
    pad = next(p for c in CONEXOES for k, _r, p in c[5] if k == chave)
    return le_env(CONEXOES_ENV).get(chave) or pad


# ---------------------------------------------------------------- testes (em thread)
def _wyoming(url):
    """Pergunta ao servico Wyoming quem ele e: prova que responde de verdade, nao so que a porta abre."""
    h, p = _host_porta(url, 0)
    with socket.create_connection((h, p), timeout=4) as s:
        s.settimeout(4)
        s.sendall(b'{"type": "describe"}\n')
        with s.makefile("rb") as f:
            while True:
                d = json.loads(f.readline() or b"null")
                if d is None:
                    raise OSError("fechou sem responder")
                n = f.read(d["data_length"]) if d.get("data_length") else b"{}"
                if d.get("payload_length"):
                    f.read(d["payload_length"])
                if d.get("type") == "info":
                    return {**(d.get("data") or {}), **json.loads(n)}


def _http(url, headers=None, timeout=4):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        return r.status


def _tcp(host, porta, timeout=3):
    with socket.create_connection((host, int(porta)), timeout=timeout):
        return True


def _host_porta(url, padrao):
    m = re.match(r"^\w+://([^/:]+)(?::(\d+))?", url or "")
    return (m.group(1), int(m.group(2) or padrao)) if m else (None, padrao)


def testa(teste, v):
    """(ok, texto)."""
    try:
        if teste == "ha":
            if not v["HA_URL"] or not v["HA_TOKEN"]:
                return False, "Falta o endereço ou o token"
            _http(v["HA_URL"].rstrip("/") + "/api/", {"Authorization": "Bearer " + v["HA_TOKEN"]})
            return True, "Conectado (token aceito)"
        if teste == "frigate":
            _http(v["FRIGATE_URL"].rstrip("/") + "/api/version")
            return True, "Conectado"
        if teste == "mqtt":
            _tcp(v["MQTT_HOST"], v["MQTT_PORT"] or 1883)
            return True, "Servidor respondendo"
        if teste == "proxmox":
            if not v["PVE_URL"] or not v["PVE_TOKEN"]:
                return False, "Falta o endereço ou o token"
            _http(v["PVE_URL"].rstrip("/") + "/api2/json/version", {"Authorization": "PVEAPIToken=" + v["PVE_TOKEN"]})
            return True, "Conectado (token aceito)"
        if teste == "musica":
            h, p = _host_porta(v["MA_URL"], 8095)
            _tcp(h, p)
            _tcp(v["MPD_HOST"], v["MPD_PORT"] or 6600)
            return True, "Serviço de som e MPD respondendo"
        if teste == "ytm":
            h, p = _host_porta(v["YTM_URL"], 26538)
            _tcp(h, p)
            return True, "App respondendo"
        if teste == "lanmouse":
            ativo = any(open(f"/proc/{d}/comm").read().strip() == "lan-mouse"
                        for d in os.listdir("/proc") if d.isdigit() and os.path.exists(f"/proc/{d}/comm"))
            return ativo, "Serviço rodando" if ativo else "Serviço parado"
        if teste == "sunshine":
            _tcp("127.0.0.1", 47990)
            return True, "Sunshine respondendo"
        v1 = next(iter(v.values()), "").rstrip("/")
        if teste == "wyoming":
            i = _wyoming(v1)
            nomes = [m.get("name", "") for k in ("asr", "wake") for x in i.get(k) or [] for m in x.get("models") or []]
            return True, "Respondendo" + (f" · {nomes[0]}" if nomes and nomes[0] else "")
        if teste == "ollama":
            with urllib.request.urlopen(v1 + "/api/version", timeout=4) as r:
                return True, f"Respondendo · versão {json.load(r).get('version', '?')}"
        if teste == "searx":
            _http(v1 + "/healthz")
            return True, "Respondendo"
        if teste == "porta":
            _tcp(*_host_porta(v1, 9000))
            return True, "Respondendo"
        if teste == "cadastro":
            chave = open("/etc/multimidia/filtro-voz.chave").read().strip()
            _http(v1 + "/estado", {"X-Chave": chave})
            return True, "Conectado (chave aceita)"
        if teste == "ponte":
            _tcp("127.0.0.1", 8097)
            return (True, "Ponte ouvindo na porta 8097") if v["CHAVE"] else (False, "Sem chave")
    except Exception as e:
        msg = str(getattr(e, "reason", "") or e)
        if "401" in msg or "403" in msg:
            return False, "Recusou o token / senha"
        return False, "Sem resposta (" + msg[:60] + ")"
    return False, "?"


# ---------------------------------------------------------------- pagina
class PaginaConexoes:
    def __init__(self, c):
        self.c = c
        tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        self.raiz = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=180,
                              hexpand=True, vexpand=True)
        self.dots, self.subs = {}, {}
        self.raiz.add_named(self._lista(), "lista")
        self.det = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.det.add_css_class("cx-raiz")
        self.raiz.add_named(self.det, "detalhe")
        self.atual = None
        self.raiz.connect("map", lambda *_: self.testa_todos())

    def _cab(self, titulo, volta):
        cab = Gtk.Box(spacing=14, margin_bottom=6)
        cab.append(rapida_ui.bt_redondo("arrow_back", volta, "pequeno"))
        cab.append(rapida_ui.rotulo(titulo, "cx-titulo", xalign=0, hexpand=True,
                                    ellipsize=Pango.EllipsizeMode.END))
        return cab

    def _icone(self, glifo, cor):
        b = Gtk.Box(valign=Gtk.Align.CENTER, halign=Gtk.Align.START)
        b.add_css_class("cx-ic")
        rapida_ui.cor_box(b, cor)
        i = rapida_ui.icone(glifo)
        i.set_hexpand(True)
        b.append(i)
        b.set_hexpand(False)
        return b

    def _resumo(self, cid, v):
        if cid == "ha":
            return v.get("HA_URL") or "sem endereço"
        if cid == "frigate":
            return v.get("FRIGATE_URL", "")
        if cid == "mqtt":
            return f'{v.get("MQTT_HOST")}:{v.get("MQTT_PORT")}'
        if cid == "proxmox":
            return v.get("PVE_URL") or "sem endereço"
        if cid == "musica":
            return f'{v.get("MA_URL")} · MPD {v.get("MPD_HOST")}:{v.get("MPD_PORT")}'
        if cid == "ytm":
            return v.get("YTM_URL", "")
        if cid == "lanmouse":
            return f'PC {v.get("PC_IP")} · porta {v.get("PORTA")}'
        if cid == "sunshine":
            return f'usuário {v.get("SUNSHINE_USUARIO")}'
        if cid.startswith("ia_"):
            return re.sub(r"^\w+://", "", next(iter(v.values()), ""))
        if cid == "ponte":
            return "chave " + (v.get("CHAVE") or "—")
        return ""

    def _lista(self):
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        cx.add_css_class("cx-raiz")
        self.cab_lista = self._cab("Conexões", lambda: self.c.volta_de_sub())
        cx.append(self.cab_lista)
        g = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        g.add_css_class("cx-grupo")
        for n, (cid, nome, glifo, cor, arq, campos, _t) in enumerate(CONEXOES):
            if cid == "ia_whisper":  # daqui para baixo, o servidor ia-local num grupo so dele
                cx.append(g)
                cx.append(rapida_ui.rotulo("ia-local", "cx-rot", xalign=0, margin_top=6))
                g = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                g.add_css_class("cx-grupo")
            b = Gtk.Button()
            b.add_css_class("cx-item")
            if n == len(CONEXOES) - 1 or CONEXOES[n + 1][0] == "ia_whisper":
                b.add_css_class("ultimo")
            h = Gtk.Box(spacing=16)
            h.append(self._icone(glifo, cor))
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
            v.append(rapida_ui.rotulo(nome, "cx-nome", xalign=0, ellipsize=Pango.EllipsizeMode.END))
            s = rapida_ui.rotulo(self._resumo(cid, le_valores(cid, arq, campos)), "cx-sub", xalign=0,
                                 ellipsize=Pango.EllipsizeMode.END)
            v.append(s)
            h.append(v)
            d = Gtk.Box(valign=Gtk.Align.CENTER)
            d.add_css_class("cx-dot")
            h.append(d)
            b.set_child(h)
            b.connect("clicked", lambda _b, i=cid: self.abre(i))
            g.append(b)
            self.dots[cid], self.subs[cid] = d, s
        cx.append(g)
        return cx

    def _marca(self, cid, ok):
        d = self.dots.get(cid)
        if d is None:
            return
        d.remove_css_class("ok")
        d.remove_css_class("erro")
        if ok is not None:
            d.add_css_class("ok" if ok else "erro")

    def testa_todos(self):
        for cid, _n, _g, _c, arq, campos, teste in CONEXOES:
            self._marca(cid, None)
            self.subs[cid].set_text(self._resumo(cid, le_valores(cid, arq, campos)))
            v = le_valores(cid, arq, campos)

            def roda(cid=cid, teste=teste, v=v):
                ok, _txt = testa(teste, v)
                GLib.idle_add(lambda: (self._marca(cid, ok), False)[1])
            threading.Thread(target=roda, daemon=True).start()

    # -- detalhe: campos editaveis, Testar, Salvar
    def abre(self, cid):
        con = next(c for c in CONEXOES if c[0] == cid)
        self.atual = con
        _cid, nome, glifo, cor, arq, campos, teste = con
        M = rapida_ui.M
        M.limpa(self.det)
        self.cab_det = self._cab(nome, self.fecha_detalhe)
        self.cab_det.set_visible(not self.embutido)
        self.det.append(self.cab_det)
        v = le_valores(cid, arq, campos)
        self.entradas = {}
        for k, rot, _pad in campos:
            self.det.append(rapida_ui.rotulo(rot, "cx-rot", xalign=0))
            e = Gtk.Entry(text=v.get(k, ""), hexpand=True)
            e.add_css_class("cx-campo")
            if "TOKEN" in k or k == "CHAVE":
                e.add_css_class("mono")
            self.det.append(e)
            self.entradas[k] = e
        if cid in DICA:
            self.det.append(rapida_ui.rotulo(DICA[cid], "cx-sub", xalign=0, wrap=True))
        self.det.append(rapida_ui.rotulo("Arquivo: " + arq, "cx-sub", xalign=0, ellipsize=Pango.EllipsizeMode.MIDDLE))
        bts = Gtk.Box(spacing=12, margin_top=8)
        t = Gtk.Button(label="Testar")
        t.add_css_class("cx-bt")
        t.connect("clicked", lambda *_: self._testa())
        bts.append(t)
        s = Gtk.Button(label="Salvar")
        s.add_css_class("cx-bt")
        s.add_css_class("forte")
        s.connect("clicked", lambda *_: self._salva())
        bts.append(s)
        self.bt_aplica = Gtk.Button(label="Aplicar agora", visible=False)
        self.bt_aplica.add_css_class("cx-bt")
        self.bt_aplica.connect("clicked", lambda *_: self._aplica())
        bts.append(self.bt_aplica)
        self.det.append(bts)
        self.res = rapida_ui.rotulo("", "cx-res", xalign=0, wrap=True)
        self.det.append(self.res)
        self.raiz.set_visible_child_name("detalhe")
        self._nav_avisa()
        self._testa()

    # -- dentro dos Ajustes (o cabecalho deles faz o voltar e mostra o titulo)
    embutido = False

    def nav_embutido(self, sim):
        self.embutido = sim
        self.cab_lista.set_visible(not sim)
        if getattr(self, "cab_det", None) is not None:
            self.cab_det.set_visible(not sim)
        if not sim and self.raiz.get_visible_child_name() == "detalhe":
            self.raiz.set_visible_child_name("lista")

    def nav_voltar(self):
        if self.raiz.get_visible_child_name() == "detalhe":
            self.fecha_detalhe()
            return True
        return False

    def nav_titulo(self):
        return self.atual[1] if self.raiz.get_visible_child_name() == "detalhe" and self.atual else "Conexões"

    def _nav_avisa(self):
        aj = getattr(self.c, "ajustes", None)
        if self.embutido and aj:
            aj._cabecalho()

    def fecha_detalhe(self):
        self.raiz.set_visible_child_name("lista")
        self._nav_avisa()
        self.testa_todos()

    def _valores(self):
        return {k: e.get_text().strip() for k, e in self.entradas.items()}

    def _mostra(self, ok, txt):
        self.res.set_text(txt)
        for c in ("ok", "erro"):
            self.res.remove_css_class(c)
        if ok is not None:
            self.res.add_css_class("ok" if ok else "erro")
        return False

    def _testa(self):
        cid, teste, v = self.atual[0], self.atual[6], self._valores()
        self._mostra(None, "Testando…")

        def roda():
            ok, txt = testa(teste, v)
            GLib.idle_add(lambda: (self._mostra(ok, txt), self._marca(cid, ok), False)[2])
        threading.Thread(target=roda, daemon=True).start()

    def _salva(self):
        cid, arq = self.atual[0], self.atual[4]
        try:
            grava_valores(cid, arq, self._valores())
        except OSError as e:
            self._mostra(False, f"Não consegui salvar: {e}")
            return
        self.subs[cid].set_text(self._resumo(cid, self._valores()))
        if cid.startswith("ia_"):  # lidos na hora do uso: nada para reiniciar
            self._mostra(True, "Salvo. A caixinha já usa o endereço novo." if cid in IA_DIRETO else
                         "Salvo aqui. Falta mudar também no Home Assistant.")
            return
        self._mostra(True, "Salvo. Toque em “Aplicar agora” para a caixinha usar os dados novos.")
        self.bt_aplica.set_visible(True)

    def _aplica(self):
        cid = self.atual[0]
        if cid == "lanmouse":
            r = subprocess.run(["sudo", "-n", "/bin/systemctl", "restart", "lan-mouse-caixinha.service"],
                               capture_output=True, text=True)
            self._mostra(r.returncode == 0, "lan-mouse reiniciado" if r.returncode == 0 else
                         "Não consegui reiniciar o lan-mouse: " + (r.stderr.strip()[:80] or "?"))
            return
        # o resto e lido pela central ao abrir: ela reinicia (o multimidia-ui sobe de novo em 1 s)
        self._mostra(None, "Reiniciando a caixinha…")
        GLib.timeout_add(400, lambda: os._exit(0))
