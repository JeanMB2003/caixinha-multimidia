"""
pc - conector do app do Windows (porta 8098, HTTPS com certificado proprio da caixinha).

  GET  /pc/info                    -> id, nome, versao (sem segredo)
  POST /pc/codigo {nome, modo}     -> mostra um codigo de 6 digitos na tela (vale 3 min). Com modo "casa" a tela avisa, e o codigo so da esse acesso
  POST /pc/parear {codigo, nome, modo} -> {chave}: o PC guarda; aqui fica so o resumo (sha256). modo "casa": chave que so ve e mexe na Casa e nas cameras
                                      (PODE); o resto e 403. Sem modo: acesso inteiro
  O link da Casa (Ajustes > Aparelhos, na tela) e so um codigo desses ja pronto: IP:8098/casa/CODIGO, uma vez so, por LINK_VALE. A chave nunca vai nele
Com "Authorization: Bearer <chave>":
  GET  /pc/estado | /pc/capa | /pc/apps | /pc/modelo
  GET  /pc/conexoes                -> endereco do Frigate
  GET  /pc/casa | POST /pc/casa     -> luzes da casa (casa_pc.py); /pc/aparelhos cadastra e arruma (aparelhos_pc.py); voz, conversa e fala do PC tambem estao la
  GET  /pc/tela                    -> a tela em video (tela_pc.py)
  POST /pc/entrada                 -> teclado e mouse do PC, conexao aberta (tela_pc.py)
  ajustes, links, servicos, arquivos, ftp, pessoas, rede -> pc_mais.py; tem, sistema, wifi -> sistema_pc.py;
  papel -> papel_pc.py; texto (area de transferencia) -> pc_mais.py
  POST /pc/comando {comando, valor} | /pc/modelo {modelo} | /pc/sair

O PC guarda o certificado ao parear e so fala com ele depois disso.
"""
import hashlib
import hmac
import json
import os
import secrets
import ssl
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

if "/opt/multimidia" not in sys.path:
    sys.path.append("/opt/multimidia")

PORTA = 8098
PASTA = os.environ.get("CAIXINHA_PC_PASTA", "/var/lib/multimidia/pc")
APPS = "/var/lib/multimidia/apps.json"
VOZ_MAX = 16000 * 2 * 20      # vinte segundos de microfone do PC
CONEXOES = {"frigate": "/etc/multimidia/frigate.env"}
VALE = 180
LINK_VALE = 600
# A chave so da Casa fica em aparelhos.json como "casa:<resumo>": a versao de antes procura so pelo resumo, nao acha e recusa. Nunca vira inteira.
CASA = "casa:"
PODE = {("GET", "/pc/estado"), ("GET", "/pc/casa"), ("POST", "/pc/casa"), ("GET", "/pc/conexoes"), ("POST", "/pc/sair")}      # rota nova nasce fechada para ela
# em POST /pc/casa: ligar, brilho, cor, cortina e controles da camera. Trocar o nome fica de fora, e o que vier de novo tambem
PODE_CASA = {"id", "on", "faz", "brilho", "tom", "cor", "certeza", "olha", "gira", "posicao", "dp", "v"}
NAO_PODE = 403, {"erro": "Este PC só tem acesso à Casa e às câmeras"}


def modo_ruim(d):
    return "modo" in d and d["modo"] != "casa"


# o que o PC pode mandar; "link" e "abrir" vao para a tela, o resto e o comando() de sempre
COMANDOS = {"midia", "saida", "volume", "procurar", "parear", "conectar", "desconectar", "esquecer", "visivel",
            "bt_ligado", "pin", "abrir", "link"}


class Conector:
    """caixinha = objeto com: info(), estado(), capa(), comando(nome, valor), acao(acao, valor), pin(dict|None),
    tem_pin()."""

    def __init__(self, caixinha):
        self.cx = caixinha
        self.trava = threading.Lock()
        self.par = {"codigo": None, "ate": 0, "erros": 0, "pedido": 0, "modo": ""}
        self.link = {"codigo": None, "ate": 0, "erros": 0}      # o codigo do link da Casa: vale ao lado do outro, e um nao derruba o outro
        os.makedirs(PASTA, mode=0o700, exist_ok=True)
        self.arq, self.arq_em, self.vistos = os.path.join(PASTA, "aparelhos.json"), 0, {}
        try:
            with open(self.arq, encoding="utf8") as f:
                self.pcs = json.load(f)
        except (OSError, ValueError):
            self.pcs = {}

    def _salva(self):
        with open(self.arq + ".tmp", "w", encoding="utf8") as f:
            os.fchmod(f.fileno(), 0o600)
            json.dump(self.pcs, f, ensure_ascii=False)
        os.replace(self.arq + ".tmp", self.arq)

    # ---- pareamento
    def pede_codigo(self, nome, modo=""):
        nome = " ".join(str(nome or "").split())[:40] or "Um computador"
        with self.trava:
            agora = time.time()
            if agora - self.par["pedido"] < 5 or (self.cx.tem_pin() and not self.par["codigo"]):
                return 429, {"erro": "Espere alguns segundos e tente de novo"}
            cod = f"{secrets.randbelow(10 ** 6):06d}"
            self.par.update(codigo=cod, ate=agora + VALE, erros=0, pedido=agora, modo=modo)
            self.cx.pin({"aparelho": nome, "codigo": cod, "tipo": "pc", **({"modo": modo} if modo else {})})
        t = threading.Timer(VALE + 1, self._vence)
        t.daemon = True
        t.start()
        return 200, {"ok": True, "vale": VALE}

    def cria_link(self, ip):
        """Link novo da Casa na tela; o anterior deixa de valer."""
        with self.trava:
            if not ip or (self.cx.tem_pin() and not self.link["codigo"]):
                return ""
            cod = f"{secrets.randbelow(10 ** 6):06d}"
            self.link = {"codigo": cod, "ate": time.time() + LINK_VALE, "erros": 0}
            url = f"{ip}:{PORTA}/casa/{cod}"
            self.cx.pin({"aparelho": "", "codigo": cod, "tipo": "pc", "modo": "casa", "link": url})
        t = threading.Timer(LINK_VALE + 1, self.tira_link, (cod,))
        t.daemon = True
        t.start()
        return url

    def tira_link(self, cod=None):
        """O link deixa de valer. Com cod: so se ainda for aquele."""
        with self.trava:
            if self.link["codigo"] and cod in (None, self.link["codigo"]):
                self._gasta_link()

    def _gasta_link(self):
        self.link["codigo"] = None
        if not self.par["codigo"]:      # com um PC pedindo codigo agora, a tela mostra o dele
            self.cx.pin(None)

    def _do_link(self, codigo):
        return bool(self.link["codigo"]) and time.time() < self.link["ate"] and hmac.compare_digest(str(codigo or "").encode(), self.link["codigo"].encode())

    def _vence(self):
        with self.trava:
            if self.par["codigo"] and time.time() >= self.par["ate"]:
                self._esquece()

    def _esquece(self):
        self.par["codigo"] = None
        self.cx.pin(None)

    def pareia(self, codigo, nome, modo=""):
        with self.trava:
            certo = self.par["codigo"] and time.time() < self.par["ate"] and \
                hmac.compare_digest(str(codigo or "").encode(), self.par["codigo"].encode())
            link = not certo and self._do_link(codigo)
            if link and not modo:
                return 403, {"erro": "Este código só vale para Casa e câmeras"}
            if not certo and not link:
                self.link["erros"] += 1
                if self.link["erros"] >= 5 and self.link["codigo"]:
                    self._gasta_link()
                self.par["erros"] += 1
                if self.par["erros"] >= 5 and self.par["codigo"]:  # chute: o codigo morre, tem que pedir outro
                    self._esquece()
                return 403, {"erro": "Código errado ou vencido"}
            if certo and self.par["modo"] and not modo:      # a tela disse que era so a Casa
                return 403, {"erro": "Este código só vale para Casa e câmeras"}
            if link:
                self._gasta_link()
            else:
                self._esquece()
            chave = secrets.token_urlsafe(32)
            self.pcs[(CASA if modo else "") + hashlib.sha256(chave.encode()).hexdigest()] = {
                "nome": " ".join(str(nome or "").split())[:40] or "Computador", "desde": int(time.time())}
            self._salva()
        print(f"[pc] pareado: {nome}{' (so Casa)' if modo else ''}", flush=True)
        return 200, {"chave": chave, **({"modo": modo} if modo else {}), **self.cx.info()}

    def dono(self, cabecalho):
        """A linha do PC em aparelhos.json, ou None. Comeca com CASA: so a Casa e as cameras."""
        t, _, chave = (cabecalho or "").partition(" ")
        h = hashlib.sha256(chave.encode()).hexdigest()
        self._rele()
        if h not in self.pcs:
            h = CASA + h
        if t != "Bearer" or h not in self.pcs:
            return None
        if time.time() - self.vistos.get(h, 0) > 15:  # a tela mostra quem esta conectado agora
            self.vistos[h] = time.time()
            try:
                with open(f"/run/som/pc-{h[:16]}", "w"):
                    pass
            except OSError:
                pass
        return h

    def _rele(self):
        """A tela da caixinha tambem remove PCs (Conexoes > App do PC): vale o que esta no arquivo."""
        try:
            m = os.stat(self.arq).st_mtime_ns
            if m == self.arq_em:
                return
            with self.trava, open(self.arq, encoding="utf8") as f:
                self.pcs, self.arq_em = json.load(f), m
        except (OSError, ValueError):
            pass

    def sai(self, h):
        with self.trava:
            self.pcs.pop(h, None)
            self._salva()

    # ---- comandos
    def comando(self, nome, valor):
        if nome not in COMANDOS:
            return 400, {"erro": "Comando desconhecido"}
        if nome in ("abrir", "link"):
            valor = str(valor or "")[:2000]
            if nome == "link" and not valor.lower().startswith(("http://", "https://")):
                return 400, {"erro": "Link inválido"}
            return (200, {"ok": True}) if self.cx.acao(nome, valor) else (503, {"erro": "A tela não respondeu"})
        self.cx.comando(nome, valor)
        return 200, {"ok": True}

    @staticmethod
    def marca_conexoes():
        """Muda quando alguem edita as conexoes na caixinha: o PC sabe que tem que buscar de novo."""
        m = []
        for p in CONEXOES.values():
            try:
                m.append(str(os.stat(p).st_mtime_ns))
            except OSError:
                m.append("0")
        return "-".join(m) + "-tuya"

    def conexoes(self):
        def env(p):
            try:
                with open(p, encoding="utf8") as f:
                    pares = (x.strip().partition("=") for x in f if "=" in x and not x.lstrip().startswith("#"))
                    return {k.strip(): v.strip().strip("\"'") for k, _, v in pares}
            except OSError:
                return {}

        def url(v):
            v = (v or "").rstrip("/")
            return v if v.startswith(("http://", "https://")) else ""
        # "ha" vazio: o app do Windows de antes ainda procura por ele
        return 200, {"marca": self.marca_conexoes(), "casa": "caixinha", "ha": None, "frigate": url(env(CONEXOES["frigate"]).get("FRIGATE_URL")) or None}

    @staticmethod
    def apps():
        try:
            with open(APPS, encoding="utf8") as f:
                return 200, {"apps": [{"id": a["id"], "nome": a["nome"], "glifo": a.get("glifo", ""), "cor": a.get("cor", ""),
                                       "icone": bool(a.get("arq"))} for a in json.load(f)]}
        except (OSError, ValueError, KeyError):
            return 200, {"apps": []}

    @staticmethod
    def app_icone(ident):
        """(imagem, tipo) do icone; o caminho sai so da lista que a central escreveu, nunca do pedido."""
        try:
            with open(APPS, encoding="utf8") as f:
                p = next((a.get("arq") for a in json.load(f) if a.get("id") == ident), "") or ""
            tipo = {".png": "image/png", ".svg": "image/svg+xml"}.get(os.path.splitext(p)[1].lower())
            if tipo and os.path.getsize(p) <= 2_000_000:
                with open(p, "rb") as f:
                    return f.read(), tipo
        except (OSError, ValueError):
            pass
        return None, ""

    @staticmethod
    def modelo(novo=None):
        """Era a escolha do modelo no Home Assistant. O Quiron usa o que estiver na placa: lista vazia para o app de antes."""
        return (400, {"erro": "O Quíron usa o modelo que já está carregado no IA Local"}) if novo else (200, {"modelos": [], "atual": ""})


def _certificado():
    crt, key = os.path.join(PASTA, "cert.pem"), os.path.join(PASTA, "chave.pem")
    if not (os.path.exists(crt) and os.path.exists(key)):
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
                        "-nodes", "-days", "7300", "-subj", "/CN=caixinha", "-keyout", key, "-out", crt],
                       check=True, capture_output=True, umask=0o077)
    return crt, key


def inicia(caixinha, porta=PORTA):
    con = Conector(caixinha)
    from pc_mais import Mais
    mais = Mais(caixinha)

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        disable_nagle_algorithm = True
        timeout = 40  # conexao parada (ou aperto de mao que nao termina) nao prende a thread

        def log_message(self, *a):
            pass

        def _resp(self, code, obj, tipo="application/json"):
            b = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            rota = self.path.split("?")[0]
            if rota == "/pc/info":
                return self._resp(200, con.cx.info())
            dono = con.dono(self.headers.get("Authorization"))
            if not dono:
                return self._resp(401, {"erro": "Este PC não está pareado"})
            if dono.startswith(CASA):
                if ("GET", rota) not in PODE:
                    return self._resp(*NAO_PODE)
                if rota == "/pc/estado":
                    return self._resp(200, {"modo": "casa", "agora": time.time(), "conexoes": con.marca_conexoes()})
            if rota == "/pc/estado":
                return self._resp(200, {**con.cx.estado(), "conexoes": con.marca_conexoes()})
            if rota == "/pc/capa":
                return self._resp(200, con.cx.capa() or b"", "image/jpeg")
            if rota == "/pc/conexoes":
                return self._resp(*con.conexoes())
            if rota == "/pc/apps":
                return self._resp(*con.apps())
            if rota == "/pc/app-icone":
                b, tipo = con.app_icone(urllib.parse.parse_qs(self.path.partition("?")[2]).get("p", [""])[0])
                return self._resp(200, b, tipo) if b else self._resp(404, {"erro": "Sem ícone"})
            if rota == "/pc/modelo":
                return self._resp(*con.modelo())
            if rota == "/pc/tela":
                import tela_pc
                return tela_pc.mostra(self)
            return mais.get(self, rota, self.path.partition("?")[2])

        def do_PUT(self):  # arquivo vindo do PC: nao passa pela memoria
            rota, _, q = self.path.partition("?")
            tam = self.headers.get("Content-Length", "")
            dono = con.dono(self.headers.get("Authorization"))
            if dono and dono.startswith(CASA):
                self.close_connection = True      # sem ler o que vinha
                return self._resp(*NAO_PODE)
            if not dono or rota not in ("/pc/arquivo", "/pc/papel", "/pc/fala") or not tam.isdigit():
                self.close_connection = True
                return self._resp(401 if tam.isdigit() else 411, {"erro": "Este PC não está pareado"})
            import pc_mais
            if rota == "/pc/fala":  # o microfone do PC
                if not 0 < int(tam) <= VOZ_MAX:
                    self.close_connection = True
                    return self._resp(413, {"erro": "Fale um pedido mais curto"})
                b = self.rfile.read(int(tam))
                return mais._faz(self, lambda: pc_mais.casa_pc.fala(b))
            if rota == "/pc/papel":  # foto para o papel de parede
                if not 0 < int(tam) <= pc_mais.papel_pc.FOTO_MAX:
                    self.close_connection = True
                    return self._resp(413, {"erro": "Essa foto é grande demais"})
                b = self.rfile.read(int(tam))
                return mais._faz(self, lambda: pc_mais.papel_pc.foto(b, mais.cx.acao))
            return pc_mais.sobe(self, urllib.parse.parse_qs(q).get("p", [""])[0], int(tam))

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 <= n <= 16384:
                    self.close_connection = True
                    return self._resp(413, {"erro": "Pedido grande demais"})
                d = json.loads(self.rfile.read(n) or b"{}")
                if not isinstance(d, dict):
                    raise ValueError
            except (ValueError, OSError):
                self.close_connection = True
                return self._resp(400, {"erro": "Pedido inválido"})
            rota = self.path.split("?")[0]
            if rota in ("/pc/codigo", "/pc/parear") and modo_ruim(d):
                return self._resp(400, {"erro": "Modo desconhecido"})
            if rota == "/pc/codigo":
                return self._resp(*con.pede_codigo(d.get("nome"), d.get("modo", "")))
            if rota == "/pc/parear":
                return self._resp(*con.pareia(d.get("codigo"), d.get("nome"), d.get("modo", "")))
            dono = con.dono(self.headers.get("Authorization"))
            if not dono:
                return self._resp(401, {"erro": "Este PC não está pareado"})
            if dono.startswith(CASA) and (("POST", rota) not in PODE or rota == "/pc/casa" and d.keys() - PODE_CASA):
                return self._resp(*NAO_PODE)
            if rota == "/pc/entrada":
                import tela_pc
                return tela_pc.recebe(self)
            if rota == "/pc/comando":
                return self._resp(*con.comando(d.get("comando"), d.get("valor", "")))
            if rota == "/pc/modelo" and d.get("modelo"):
                return self._resp(*con.modelo(str(d["modelo"])))
            if rota == "/pc/sair":
                con.sai(dono)
                return self._resp(200, {"ok": True})
            return mais.post(self, rota, d)

    class Servidor(ThreadingHTTPServer):
        daemon_threads = True

        def handle_error(self, *a):  # rede caiu / aperto de mao recusado: nao enche o registro
            pass

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(*_certificado())
    srv = Servidor(("0.0.0.0", porta), H)
    # aperto de mao na thread de cada conexao: um cliente mudo nao trava os outros
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"[pc] conector na porta {porta}", flush=True)
    srv.con = con
    return srv
