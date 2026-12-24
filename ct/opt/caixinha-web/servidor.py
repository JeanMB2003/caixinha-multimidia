"""Caixinha Web: a tela inicial da caixinha numa pagina, so para a rede da casa (porta 8090).

  GET  /                      a pagina (web/)
  POST /api/entrar {pin} ou {codigo}   |   POST /api/codigo -> mostra um codigo na tela da caixinha
Com a sessao (cookie):
  GET  /api/estado            tudo que a pagina mostra (dados.py)
  GET  /api/papel, /api/capa, /api/camera/<id>.jpg?h=, /api/alerta/<id>.jpg|.mp4
  GET  /api/dia?cam=&dia=AAAA-MM-DD, /api/eventos?antes=&tipo=, /api/momento/<cam>.png?t=, /api/gravacao/<cam>.mp4?de=&ate=[&baixa=1]
  GET  /api/achados?q=        resposta da busca de musica (pedida por /api/buscamus)
  GET  /api/aparelhos?v=&espera=   cadastro, ajustes e avisos dos aparelhos; espera ate 20 s por novidade
  POST /api/musica|volume|saida|luz|nome|abrir|arrumacao|grade|deck|link|maquina|gira|camera|cortina|buscamus|tocamus|filamus, /api/sair {todos}
  POST /api/aparelhos {faz}        os pedidos de caixinha-bt/aparelhos_pc.py, no nome da sessao. Trocar, desfazer, tirar e apagar so com "certeza"

Conteiner: ligar, desligar, reiniciar e forcar a parada (maquinas_web.py). Nada que desligue o servidor, nada de apagar, e nem fechadura. Portao so abre com "sim".
"""
import ipaddress
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cores
import dados
import entrada

PORTA = int(os.environ.get("CXWEB_PORTA", "8090"))
AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
PASTA = os.environ.get("STATE_DIRECTORY", "/var/lib/caixinha-web").split(os.pathsep)[0]
TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".woff2": "font/woff2",
         ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}
COOKIE = "cxweb"
REGRAS = {"Content-Security-Policy": "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
          "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer", "Cross-Origin-Resource-Policy": "same-origin"}
NOMES = re.compile(r"(localhost|[a-z0-9-]+(\.(local|lan|home|internal|home\.arpa))?)", re.I)
MIDIA, CLIPE, BAIXA = threading.BoundedSemaphore(12), threading.Lock(), threading.BoundedSemaphore(2)      # fotos ao mesmo tempo; clipe, um por vez; downloads
FOTO_MAX, CLIPE_MAX, CLIPES = 12 * 1024 ** 2, 80 * 1024 ** 2, 3


def da_casa(ip):
    try:
        i = ipaddress.ip_address(ip)
        return i.is_loopback or i.is_private or i.is_link_local
    except ValueError:
        return False


def host_ok(h):
    """O nome digitado no navegador tem de ser o da casa: um site de fora apontado para ca (DNS trocado) nao entra."""
    n = re.sub(r":\d+$", "", h or "").strip("[]")
    return bool(NOMES.fullmatch(n)) or da_casa(n)


def aparelho(agente):
    a = agente or ""
    so = next((n for k, n in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"), ("Mac OS", "Mac"), ("Linux", "Linux")) if k in a), "Aparelho")
    nav = next((n for k, n in (("Edg", "Edge"), ("Firefox", "Firefox"), ("Chrome", "Chrome"), ("Safari", "Safari")) if k in a), "")
    return f"{so} · {nav}" if nav else so


def para_iphone(arq):
    """O H.265 do Frigate sai marcado "hev1", que o iPhone recusa; o mesmo video marcado "hvc1" abre. Troca so essas 4 letras."""
    with open(arq, "r+b") as f:
        tam, p = os.fstat(f.fileno()).st_size, 0
        while p + 8 <= tam:      # as caixas do MP4, ate a do indice (moov)
            f.seek(p)
            c = f.read(16)
            n = int.from_bytes(c[:4], "big")
            n = int.from_bytes(c[8:16], "big") if n == 1 else n or tam - p
            if c[4:8] == b"moov":
                f.seek(p)
                b = f.read(min(n, 8 * 1024 ** 2))
                i = b.find(b"stsd")
                while i >= 0:
                    if b[i + 16:i + 20] == b"hev1":      # stsd: versao (4), quantos (4), tamanho (4), nome
                        f.seek(p + i + 16)
                        f.write(b"hvc1")
                    i = b.find(b"stsd", i + 4)
                return
            if n < 8:
                return
            p += n


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True
    timeout = 40
    server_version, sys_version = "CaixinhaWeb", ""
    casa = porta = None
    clipes = {}        # endereco -> arquivo dos ultimos videos guardados

    def log_message(self, *a):
        pass

    # ---- respostas
    def _cabeca(self, code, tipo, tam, extra=None):
        self.send_response(code)
        for k, v in {**REGRAS, "Content-Type": tipo, "Content-Length": str(tam), "Cache-Control": "no-store", **(extra or {})}.items():
            self.send_header(k, v)
        self.end_headers()

    def _manda(self, code, obj, tipo="application/json", extra=None):
        b = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
        self._cabeca(code, tipo, len(b), extra)
        if self.command != "HEAD":
            self.wfile.write(b)

    def _nao(self, code, texto):
        self.close_connection = True
        self._manda(code, {"erro": texto})

    def _fora(self):
        """Recusa quem nao e da rede de casa e enderecos que nao sao os da caixinha."""
        if not da_casa(self.client_address[0]) or not host_ok(self.headers.get("Host")):
            self._nao(403, "Só na rede da casa")
            return True
        return False

    def _chave(self):
        try:
            c = SimpleCookie(self.headers.get("Cookie") or "").get(COOKIE)
            return c.value if c else ""
        except CookieError:
            return ""

    # ---- ler
    def do_GET(self):
        if self._fora():
            return
        rota, _, q = self.path.partition("?")
        rota, q = urllib.parse.unquote(rota), urllib.parse.parse_qs(q)
        if not rota.startswith("/api/"):
            return self._arquivo(rota)
        dono = self.porta.dono(self._chave())
        if rota == "/api/eu":
            return self._manda(200, {"dentro": bool(dono)})
        if not dono:
            return self._manda(401, {"erro": "Entre primeiro"})
        if rota == "/api/estado":
            return self._manda(200, self.casa.estado())
        if rota == "/api/aparelhos":
            r = self.casa.aparelhos(dono, {k: v[0] for k, v in q.items()})
            return self._manda(200, r) if self.porta.dono(self._chave()) else self._manda(401, {"erro": "Entre primeiro"})      # saiu enquanto esperava
        if rota == "/api/capa":
            b = self.casa.musica.capa
            return self._manda(200, b, "image/jpeg", {"Cache-Control": "private, max-age=86400"}) if b else self._manda(404, {"erro": "Sem capa"})
        if rota == "/api/papel":
            p = cores.arquivo(str(cores.json_de("tema.json", {}).get("papel", "azul")))
            if not p:
                return self._manda(404, {"erro": "Sem papel"})
            with open(p, "rb") as f:
                b = f.read()
            return self._manda(200, b, "image/png" if b[:4] == b"\x89PNG" else "image/webp" if b[8:12] == b"WEBP" else "image/jpeg", {"Cache-Control": "private, max-age=604800"})
        m = re.fullmatch(r"/api/camera/([\w-]+)\.jpg", rota)
        if m:
            h = q.get("h", ["360"])[0]
            return self._passa(self.casa.cam.foto(m[1], int(h) if h.isdigit() else 360))
        if rota in ("/api/dia", "/api/eventos", "/api/achados") or rota.startswith(("/api/momento/", "/api/gravacao/")):
            return self._historico(rota, {k: v[0] for k, v in q.items()})
        m = re.fullmatch(r"/api/alerta/([\w.-]+)\.(jpg|mp4)", rota)
        if m:
            return self._clipe(self.casa.cam.do_evento(m[1], True)) if m[2] == "mp4" else self._passa(self.casa.cam.do_evento(m[1], False))
        self._manda(404, {"erro": "Não existe"})

    do_HEAD = do_GET

    def _historico(self, rota, q):
        cam = self.casa.cam
        try:
            if rota == "/api/achados":
                return self._manda(200, self.casa.musica.resposta(self.casa.pergunta(q.get("q", ""))))
            if rota == "/api/dia":
                return self._manda(200, cam.dia(q["cam"], q["dia"])) if cam.tem(q["cam"]) else self._manda(404, {"erro": "Essa câmera não existe"})
            if rota == "/api/eventos":
                t = float(q["antes"])
                return self._manda(200, cam.eventos(t, q.get("tipo", ""))) if 0 < t < 1e11 and cam.base() else self._manda(404, {"erro": "Não existe"})
            m = re.fullmatch(r"/api/(momento|gravacao)/([\w-]+)\.(png|mp4)", rota)
            if m and m[1] == "momento" and m[3] == "png":
                return self._passa(cam.momento(m[2], float(q["t"])), "image/png")
            if m and m[1] == "gravacao" and m[3] == "mp4":
                de, ate, baixa = float(q["de"]), float(q["ate"]), q.get("baixa") == "1"
                url = cam.trecho(m[2], de, ate, baixa)
                return self._baixa(url, f"{m[2]}-{time.strftime('%Y-%m-%d_%H-%M-%S', time.localtime(de))}.mp4") if baixa and url else self._clipe(url)
        except (KeyError, ValueError):
            return self._manda(400, {"erro": "Pedido inválido"})
        except (urllib.error.URLError, OSError):
            return self._manda(502, {"erro": "O Frigate não respondeu"})
        self._manda(404, {"erro": "Não existe"})

    def _baixa(self, url, nome):
        """Video para guardar no aparelho: passa direto, sem ficar no disco da caixinha."""
        if not BAIXA.acquire(blocking=False):
            return self._manda(503, {"erro": "Já tem vídeos sendo baixados. Espere um pouco"})
        try:
            with urllib.request.urlopen(url, timeout=60) as f:
                b = f.read(65536)
                if not b:
                    return self._nao(502, "Não há gravação nesse horário")
                self.close_connection = True      # sem tamanho: o fim da conexao e o fim do video
                self.send_response(200)
                for k, v in {**REGRAS, "Content-Type": "video/mp4", "Cache-Control": "no-store", "Content-Disposition": f'attachment; filename="{nome}"', "Connection": "close"}.items():
                    self.send_header(k, v)
                self.end_headers()
                try:
                    while b and self.command != "HEAD":
                        self.wfile.write(b)
                        b = f.read(65536)
                except OSError:      # o cabecalho ja foi: so resta fechar
                    pass
        except urllib.error.HTTPError:
            self._nao(502, "Não há gravação nesse horário")
        finally:
            BAIXA.release()

    def _arquivo(self, rota):
        p = os.path.join(AQUI, "index.html" if rota == "/" else rota.lstrip("/"))
        tipo = TIPOS.get(os.path.splitext(p)[1])
        if not re.fullmatch(r"/|/[\w-]+\.\w+", rota) or not tipo or not os.path.isfile(p):
            return self._manda(404, {"erro": "Não existe"})
        s = os.stat(p)
        marca = f'"{s.st_mtime_ns:x}-{s.st_size:x}"'
        extra = {"ETag": marca, "Cache-Control": "no-cache"}
        if self.headers.get("If-None-Match") == marca:
            return self._cabeca(304, tipo, 0, extra)
        with open(p, "rb") as f:
            self._manda(200, f.read(), tipo, extra)

    def _passa(self, url, tipo="image/jpeg"):
        """Foto do Frigate, repassada."""
        if not url:
            return self._manda(404, {"erro": "Não existe"})
        if not MIDIA.acquire(timeout=5):
            return self._manda(503, {"erro": "Muitas imagens ao mesmo tempo"})
        try:
            with urllib.request.urlopen(url, timeout=6) as f:
                b = f.read(FOTO_MAX)
        except (urllib.error.URLError, OSError, ValueError):
            return self._manda(502, {"erro": "O Frigate não respondeu"})
        finally:
            MIDIA.release()
        self._manda(200, b, tipo)

    def _clipe(self, url):
        """Video de um evento ou horario. O Frigate monta na hora e nao aceita pedacos, que o iPhone exige: guarda os ultimos e serve deles."""
        if not url:
            return self._manda(404, {"erro": "Não existe"})
        try:
            with CLIPE:
                arq = H.clipes.pop(url, None)
                if not arq:
                    livres = {os.path.join(PASTA, f"clipe{i}.mp4") for i in range(CLIPES)} - set(H.clipes.values())
                    arq, n = min(livres) if livres else H.clipes.pop(next(iter(H.clipes))), 0
                    with urllib.request.urlopen(url, timeout=30) as f, open(arq + ".tmp", "wb") as g:
                        while b := f.read(65536):
                            n += g.write(b)
                            if n > CLIPE_MAX:
                                return self._nao(413, "Esse vídeo é grande demais")
                    para_iphone(arq + ".tmp")
                    os.replace(arq + ".tmp", arq)
                g = open(arq, "rb")
                H.clipes[url] = arq      # o mais novo fica no fim
        except urllib.error.HTTPError:
            return self._nao(404, "Não há gravação nesse horário")
        except (urllib.error.URLError, OSError, ValueError):
            return self._nao(502, "O Frigate não respondeu")
        with g:
            tam = os.fstat(g.fileno()).st_size
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
            ini, fim = 0, tam - 1
            if m and (m[1] or m[2]):
                ini, fim = (int(m[1]), min(int(m[2] or fim), fim)) if m[1] else (max(0, tam - int(m[2])), fim)
                if ini > fim:
                    return self._cabeca(416, "video/mp4", 0, {"Content-Range": f"bytes */{tam}"})
            falta = fim - ini + 1
            self._cabeca(206 if m else 200, "video/mp4", falta, {"Accept-Ranges": "bytes", **({"Content-Range": f"bytes {ini}-{fim}/{tam}"} if m else {})})
            if self.command == "HEAD":
                return
            g.seek(ini)
            while falta > 0 and (b := g.read(min(65536, falta))):
                self.wfile.write(b)
                falta -= len(b)

    # ---- mandar
    def do_POST(self):
        if self._fora():
            return
        # pedido de outro site: o navegador diz de onde veio, e so esta pagina sabe mandar o X-Caixinha
        origem = urllib.parse.urlsplit(self.headers.get("Origin") or "")
        if origem.netloc != (self.headers.get("Host") or "-") or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin" or self.headers.get("X-Caixinha") != "1" \
                or self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self._nao(403, "Pedido de outro site")
        try:
            n = int(self.headers.get("Content-Length", ""))
            if not 0 <= n <= 16384:
                return self._nao(413, "Pedido grande demais")
            d = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(d, dict):
                raise ValueError
        except ValueError:
            return self._nao(400, "Pedido inválido")
        rota, ip = self.path.removeprefix("/api/"), self.client_address[0]
        if rota == "entrar":
            s, r, chave = self.porta.entra(d, ip, aparelho(self.headers.get("User-Agent")))
            return self._manda(s, r, extra=self._cookie(chave, entrada.DIAS * 86400) if chave else None)
        if rota == "codigo":
            return self._manda(*self.porta.pede_codigo(ip))
        dono = self.porta.dono(self._chave())
        if not dono:
            return self._manda(401, {"erro": "Entre primeiro"})
        if rota == "sair":
            self.porta.sai(dono, d.get("todos") is True)
            self.casa.saiu(dono)
            return self._manda(200, {"ok": True}, extra=self._cookie("", 0))
        try:
            self._manda(*self.casa.faz(rota, d, dono))
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            print(f"[comando] {rota}: {type(e).__name__}", flush=True)
            self._manda(502, {"erro": "Não deu certo, tente de novo"})

    @staticmethod
    def _cookie(v, vale):
        return {"Set-Cookie": f"{COOKIE}={v}; Path=/; Max-Age={vale}; HttpOnly; SameSite=Strict"}


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32

    def handle_error(self, *a):      # navegador que foi embora no meio: nao enche o registro
        e = sys.exc_info()[1]
        if not isinstance(e, (ConnectionError, TimeoutError)):
            print("[web]", type(e).__name__, flush=True)


def main():
    try:
        with open(f"{dados.SEGREDOS}/pin", encoding="utf8") as f:
            pin = f.read().strip()
    except OSError:
        pin = ""
    if len(pin) < 6:
        print("[entrada] sem PIN (6 numeros ou mais em /etc/caixinha-web/pin): so entra com o codigo da tela", flush=True)
        pin = ""
    os.makedirs(PASTA, exist_ok=True)
    H.porta, H.casa = entrada.Entrada(pin, PASTA), dados.Casa(PASTA)
    s = Servidor(("0.0.0.0", PORTA), H)
    print(f"[web] na porta {PORTA}", flush=True)
    s.serve_forever()


if __name__ == "__main__":
    main()
