"""Servidor da extensao do navegador e do envio de foto (porta 8097)."""
import json
import os
import threading
import time

from gi.repository import GLib

from . import ponte_musica
from .ytmusic import ytm, ytm_ir_para, ytm_tocar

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
    """central: quem desenha. Usa so abre_link(url), _aviso(texto, segundos, icone), papel e nome_caixinha."""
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
                    corpo = PAGINA_ENVIO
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
            nav, ver = str(d.get("nav") or "")[:20], str(d.get("versao") or "")[:12]
            if nav:  # quem tem a extensao instalada: o app do PC mostra
                try:
                    p = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/som"), "extensao.json")
                    try:
                        v = json.load(open(p))
                    except (OSError, ValueError):
                        v = {}
                    v[f"{nav}|{self.client_address[0]}"] = {"nav": nav, "versao": ver, "ip": self.client_address[0], "t": int(time.time())}
                    with open(p + ".tmp", "w") as f:
                        json.dump(dict(list(v.items())[-20:]), f)
                    os.replace(p + ".tmp", p)
                except OSError:
                    pass
            if self.path.startswith("/oi"):
                return self._resp(200, {"ok": True})
            if self.path.startswith("/link"):  # qualquer pagina: abre no navegador padrao da caixinha
                u = str(d.get("url") or "")
                if not re.match(r"https?://[^\s/]+", u, re.I) or len(u) > 2000:
                    return self._resp(400, {"ok": False, "erro": "Esse endereço não abre na caixinha"})
                GLib.idle_add(lambda: (central.abre_link(u), False)[1])
                return self._resp(200, {"ok": True})
            if self.path.startswith("/tocar"):
                vid = str(d.get("video") or "")
                if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
                    return self._resp(400, {"ok": False, "erro": "video"})
                try:
                    t = float(d.get("t") or 0)
                except ValueError:
                    t = 0

                def toca():
                    atual = ytm("GET", "/api/v1/song") or {}
                    if atual.get("videoId") == vid:  # ja esta tocando essa: so vai para o ponto (fila intacta)
                        ytm("POST", "/api/v1/seek-to", {"seconds": int(t)})
                        if atual.get("isPaused"):
                            ytm("POST", "/api/v1/play")
                    else:
                        ytm_tocar(vid, True)
                        ytm_ir_para(t, vid)
                    ponte_musica.acompanha(d)
                try:
                    if ponte_musica.abre_e(central, toca, troca=True):
                        return self._resp(200, {"ok": True, "abrindo": True})
                    toca()
                except Exception as e:
                    return self._resp(502, {"ok": False, "erro": f"YT Music da caixinha: {e}"})
                GLib.idle_add(central._aviso, f"Do PC: {d.get('titulo') or 'YouTube'}"[:80], 3, "cast")
                return self._resp(200, {"ok": True})
            f = {"/estado": lambda: ponte_musica.estado(central), "/controle": lambda: ponte_musica.controla(central, d),
                 "/busca": lambda: ponte_musica.busca(d), "/fila": lambda: ponte_musica.fila(central, d)}.get(self.path)
            if f:
                try:
                    return self._resp(200, f())
                except ponte_musica.Recusa as e:
                    return self._resp(409, {"ok": False, "erro": str(e)})
                except (ValueError, TypeError):
                    return self._resp(400, {"ok": False, "erro": "Pedido inválido"})
            self._resp(404, {"ok": False})

        def log_message(self, *a):
            pass
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", PONTE_PORTA), H)
    except OSError as e:
        print("ponte: porta", PONTE_PORTA, e, flush=True)
        return
    threading.Thread(target=srv.serve_forever, daemon=True).start()


PAGINA_ENVIO = """<!doctype html><html lang="pt-br"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Papel de parede da Caixinha</title>
<style>
body{margin:0;font-family:system-ui,sans-serif;background:#0b1d5c;color:#fff;display:flex;justify-content:center}
main{max-width:520px;width:100%;padding:28px 20px}
h1{font-weight:500;font-size:24px;margin:0 0 6px}
p{opacity:.75;margin:0 0 20px}
label.btn,button{display:block;width:100%;box-sizing:border-box;text-align:center;border:0;border-radius:999px;
padding:15px;font-size:17px;font-weight:600;margin:12px 0;cursor:pointer}
label.btn{background:rgba(255,255,255,.14);color:#fff}
button{background:#6ccbff;color:#0a2a4d}
button:disabled{opacity:.4}
#prev{width:100%;aspect-ratio:9/16;max-height:60vh;object-fit:cover;border-radius:18px;background:rgba(255,255,255,.06);
display:block;margin-top:10px}
#msg{text-align:center;min-height:24px;margin-top:8px}
input{display:none}
</style></head><body><main>
<h1>Papel de parede da Caixinha</h1>
<p>Escolha uma foto: ela é ajustada para a tela e aparece na caixinha na hora.</p>
<label class="btn" for="f">Escolher foto</label>
<input id="f" type="file" accept="image/*">
<img id="prev" alt="">
<button id="env" disabled>Usar na caixinha</button>
<div id="msg"></div>
</main><script>
const f=document.getElementById('f'),prev=document.getElementById('prev'),env=document.getElementById('env'),
msg=document.getElementById('msg');let blob=null;
f.onchange=()=>{const a=f.files[0];if(!a)return;const img=new Image();img.onload=()=>{
const m=2560,k=Math.min(1,m/Math.max(img.width,img.height));const c=document.createElement('canvas');
c.width=Math.round(img.width*k);c.height=Math.round(img.height*k);c.getContext('2d').drawImage(img,0,0,c.width,c.height);
c.toBlob(b=>{blob=b;prev.src=URL.createObjectURL(b);env.disabled=false;msg.textContent='';},'image/jpeg',0.9);};
img.onerror=()=>{msg.textContent='Não consegui abrir essa imagem.';};img.src=URL.createObjectURL(a);};
env.onclick=async()=>{if(!blob)return;env.disabled=true;msg.textContent='Enviando…';
try{const r=await fetch(location.href,{method:'POST',headers:{'Content-Type':'image/jpeg'},body:blob});
const j=await r.json();msg.textContent=j.ok?'Pronto! Já está na caixinha.':(j.erro||'Não deu certo');}
catch(e){msg.textContent='Erro ao enviar: '+e;}env.disabled=false;};
</script></body></html>"""
