"""
conexoes_dados - as conexoes da caixinha (enderecos, tokens, arquivos) e o teste de cada uma, sem nada de tela.

Usado por conexoes_ui.py (app Conexoes) e por caixinha-bt/pc_mais.py (Servicos no app do Windows).
"""
import json
import os
import re
import socket
import ssl
import urllib.request

CONEXOES_ENV = "/etc/multimidia/conexoes.env"
PCS = "/var/lib/multimidia/pc/aparelhos.json"  # PCs pareados com o app (quem escreve e o caixinha-bt/pc.py)

# id, nome, glifo, cor, arquivo, campos [(chave, rotulo, padrao)], teste
CONEXOES = [
    ("ha", "Home Assistant", "home", "#13a37a", "/etc/multimidia/ha.env",
     [("HA_URL", "Endereço", ""), ("HA_TOKEN", "Token de acesso", "")], "ha"),
    ("ha_admin", "Home Assistant (administrador)", "admin_panel_settings", "#0F6E56", "/etc/multimidia/ha-admin.env",
     [("HA_TOKEN", "Token de administrador", "")], "ha_admin"),
    ("frigate", "Frigate", "videocam", "#534AB7", "/etc/multimidia/frigate.env",
     [("FRIGATE_URL", "Endereço", ""),
      ("FRIGATE_RTSP", "Vídeo (RTSP)", "")], "frigate"),
    ("mqtt", "MQTT (Mosquitto)", "sensors", "#0F6E56", "/etc/caixinha/mqtt.env",
     [("MQTT_HOST", "Servidor", ""), ("MQTT_PORT", "Porta", "1883"),
      ("MQTT_USER", "Usuário", ""), ("MQTT_PASS", "Senha", "")], "mqtt"),
    ("proxmox", "Proxmox (Sistema)", "dns", "#5F5E5A", "/etc/multimidia/proxmox.env",
     [("PVE_URL", "Endereço", ""), ("PVE_NODE", "Nó", ""), ("PVE_TOKEN", "Token da API", "")], "proxmox"),
    ("musica", "Serviço de som / MPD", "music_note", "#7F77DD", CONEXOES_ENV,
     [("MA_URL", "Serviço de som (caixinha-bt)", "http://127.0.0.1:8095"), ("MPD_HOST", "MPD", "127.0.0.1"),
      ("MPD_PORT", "Porta do MPD", "6600")], "musica"),
    ("ytm", "YouTube Music (app)", "smart_display", "#e62117", CONEXOES_ENV,
     [("YTM_URL", "Endereço da API", "http://127.0.0.1:26538")], "ytm"),
    ("pcs", "App do PC", "computer", "#185FA5", PCS, [], "pcs"),
    ("sunshine", "Sunshine", "cast", "#BA7517", "/etc/multimidia/sunshine.creds",
     [("SUNSHINE_USUARIO", "Usuário", ""), ("SUNSHINE_SENHA", "Senha", "")], "sunshine"),
    ("ponte", "Extensão “Tocar na Caixinha”", "extension", "#D4537E", "/var/lib/multimidia/ponte.chave",
     [("CHAVE", "Chave", "")], "ponte"),
    # ---- servidor ia-local: um endereco so. O hub da voz (ia-local/hub.py) junta ouvir, falar e palavra de ativacao
    ("ia", "IA Local", "smart_toy", "#534AB7", CONEXOES_ENV, [("IA_LOCAL", "Endereço", "")], "ia"),
]
# o que existe naquele servidor: (id, nome, icone, cor, arquivo, campos, teste). O endereco sai de IA_LOCAL
IA_PORTAS = {"IA_WHISPER": "tcp://%s:10700", "IA_VOZ": "tcp://%s:10700", "IA_PALAVRA": "tcp://%s:10700", "IA_FILTRO": "tcp://%s:10350",
             "IA_CADASTRO": "http://%s:10351", "IA_OLLAMA": "http://%s:11434", "IA_PONTE": "http://%s:11435", "IA_BUSCA": "http://%s:8888"}
IA_PARTES = [(i, n, g, c, CONEXOES_ENV, [(k, "Endereço", "")], t) for i, n, g, c, k, t in (
    ("ia_whisper", "Ouvir", "mic", "#1d9e75", "IA_WHISPER", "wy_asr"), ("ia_voz", "Falar", "record_voice_over", "#C2571A", "IA_VOZ", "wy_tts"),
    ("ia_palavra", "Palavra de ativação", "graphic_eq", "#D85A30", "IA_PALAVRA", "wy_wake"), ("ia_filtro", "Filtro de voz", "shield", "#0F6E56", "IA_FILTRO", "wyoming"),
    ("ia_cadastro", "Pessoas", "person", "#7F77DD", "IA_CADASTRO", "cadastro"), ("ia_ollama", "Ollama", "smart_toy", "#534AB7", "IA_OLLAMA", "ollama"),
    ("ia_ponte", "Filtro do Ollama", "filter_alt", "#185FA5", "IA_PONTE", "ollama"), ("ia_busca", "Busca na web", "search", "#BA7517", "IA_BUSCA", "searx"))]
IA_DIRETO = {"ia"}  # lido na hora do uso: nada para reiniciar
DICA = {"ha_admin": "Usado só para trocar a voz e o modelo da IA. Sem ele, o resto continua funcionando.",
        "ia": "O computador que ouve, fala e pensa. Basta o endereço dele: a caixinha acha o resto.",
        "ponte": f"Endereço {__import__('local').ip()} · porta 8097",
        "sunshine": "Login do painel do Sunshine (porta 47990)"}

# ---------------------------------------------------------------- PCs pareados
def pcs():
    """[(id, nome, desde, conectado agora)]. O conector toca em /run/som/pc-<id> a cada pedido do PC."""
    import time
    try:
        with open(PCS, encoding="utf8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return []
    r = []
    for h, x in d.items():
        try:
            visto = os.stat(f"/run/som/pc-{h[:16]}").st_mtime
        except OSError:
            visto = 0
        r.append((h, x.get("nome") or "Computador", x.get("desde") or 0, time.time() - visto < 60))
    return sorted(r, key=lambda x: (not x[3], x[1]))


def tira_pc(h):
    """Esquece um PC; o conector percebe a mudanca no arquivo e passa a recusar a chave dele."""
    with open(PCS, encoding="utf8") as f:
        d = json.load(f)
    d.pop(h, None)
    with open(PCS + ".tela", "w", encoding="utf8") as f:
        os.fchmod(f.fileno(), 0o600)
        json.dump(d, f, ensure_ascii=False)
    os.replace(PCS + ".tela", PCS)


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
    if cid == "ponte":
        try:
            return {"CHAVE": open(arquivo, encoding="utf8").read().strip()}
        except OSError:
            return {"CHAVE": ""}
    if cid.startswith("ia_"):
        return {k: ia_endereco(k) for k, _r, _p in campos}
    e = le_env(arquivo)
    return {k: e.get(k, pad) for k, _r, pad in campos}


def grava_valores(cid, arquivo, v):
    if cid == "ponte":
        with open(arquivo, "w", encoding="utf8") as f:
            f.write(v["CHAVE"].strip() + "\n")
        return
    grava_env(arquivo, v)


def ia_endereco(chave):
    """Endereco de uma parte do ia-local, a partir do endereco dele. Uma linha com a propria chave no arquivo vale mais.
    Lido na hora: mudar em Conexoes ja vale."""
    e = le_env(CONEXOES_ENV)
    h = re.sub(r"^\w+://|[:/].*$", "", e.get("IA_LOCAL", "").strip())
    return e.get(chave) or (IA_PORTAS[chave] % h if h else "")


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
        if teste == "ha_admin":
            u = le_env("/etc/multimidia/ha.env").get("HA_URL", "")
            if not u or not v["HA_TOKEN"]:
                return None, "Falta o token de administrador"
            _http(u.rstrip("/") + "/api/", {"Authorization": "Bearer " + v["HA_TOKEN"]})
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
        if teste == "pcs":
            l = pcs()
            n = sum(x[3] for x in l)
            return (True, "Conectado agora") if n else (None, "Pareado, desligado agora" if l else "Nenhum PC pareado")
        if teste == "sunshine":
            _tcp("127.0.0.1", 47990)
            return True, "Sunshine respondendo"
        v1 = next(iter(v.values()), "").rstrip("/")
        if teste == "ia":
            if not v1:
                return None, "Falta o endereço"
            import concurrent.futures as cf
            h = re.sub(r"^\w+://|[:/].*$", "", v1)
            with cf.ThreadPoolExecutor(8) as x:
                r = list(x.map(lambda p: testa(p[6], {"v": IA_PORTAS[p[5][0][0]] % h}), IA_PARTES))
            ruins = [p[1] for p, q in zip(IA_PARTES, r) if not q[0]]
            return (True, "Tudo respondendo") if not ruins else (False, "Sem resposta" if len(ruins) == len(r) else "Fora do ar: " + ", ".join(ruins))
        if teste.startswith("wy_"):
            i = _wyoming(v1).get(teste[3:])
            return (True, "Respondendo") if i else (False, "Não está na lista do hub")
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
