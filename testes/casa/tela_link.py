"""Na tela virtual: Ajustes > Aparelhos mostra o Link da Casa, o toque em Gerar abre a janela com o link, e Fechar cancela. O caixinha-bt aqui e de mentira."""
import json, os, socket, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
V = sys.argv[1]; R = os.environ["XDG_RUNTIME_DIR"]; assert R == "/run/som/tkcasa"; ruim = 0; pediu = []; pin = {}; leu = set()
class H(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def manda(s, d): b = json.dumps(d).encode(); s.send_response(200); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s): leu.add(s.path); s.manda({"pin": pin, "tem_tocando": True} if s.path == "/estado" else {})
    def do_POST(s):
        d = json.loads(s.rfile.read(int(s.headers["Content-Length"])) or b"{}")
        if d.get("comando") == "casa_link":
            pediu.append(d.get("valor")); pin.clear()
            if d.get("valor") != "fim": pin.update(aparelho="", codigo="123456", tipo="pc", modo="casa", link="192.168.100.100:8098/casa/123456")
        s.manda({"ok": True})
threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", 37795), H).serve_forever, daemon=True).start()
def tela(m):
    s = socket.socket(socket.AF_UNIX); s.settimeout(15); s.connect(R + "/caixinha2.sock"); s.sendall(m.encode()); return s.recv(1 << 20).decode().strip()
def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)
def toca(p):
    with open(V + "/toque.novo", "w") as f: f.write(p.replace(",", " "))
    os.rename(V + "/toque.novo", V + "/toque"); time.sleep(4)
r = tela("faz ajustes aparelhos"); v("abre os Ajustes", r == "ok", r); time.sleep(4); v("a tela le o servico de mentira", "/estado" in leu, leu); tela(f"foto {V}/fotos/link-1-ajustes.png")
if os.environ.get("GERAR"):
    toca(os.environ["GERAR"]); tela(f"foto {V}/fotos/link-2-janela.png"); v("Gerar pede o link", pediu == [""], pediu)
if os.environ.get("FECHAR"):
    toca(os.environ["FECHAR"]); tela(f"foto {V}/fotos/link-3-fechou.png"); v("Fechar cancela", pediu == ["", "fim"], pediu)
sys.exit(bool(ruim))
