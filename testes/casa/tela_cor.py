"""Na tela virtual: a pagina de uma luz de cores mostra a cor de agora, e o toque na faixa e nas bolinhas chega a lampada de mentira."""
import json, os, socket, sys, time
V = sys.argv[1]; R = os.environ["XDG_RUNTIME_DIR"]; assert R == "/run/som/tkcasa"; ruim = 0
def tela(m):
    s = socket.socket(socket.AF_UNIX); s.settimeout(15); s.connect(R + "/caixinha2.sock"); s.sendall(m.encode()); return s.recv(1 << 20).decode().strip()
def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)
def dps(**k):
    c = socket.create_connection(("127.0.0.1", 37700)); c.sendall(json.dumps({"ap": "id-lampada-001", "o": "x", **k}).encode()); r = json.loads(c.recv(9999)); c.close(); return r[1]
def motor(**k):
    s = socket.socket(socket.AF_UNIX); s.connect(R + "/motor.sock"); s.makefile().readline(); s.sendall((json.dumps(k) + "\n").encode()); time.sleep(1.2)
def foto(n): return tela(f"foto {V}/fotos/{n}.png")
def toca(x, y):
    with open(V + "/toque.novo", "w") as f: f.write(f"{x} {y}")
    os.rename(V + "/toque.novo", V + "/toque"); time.sleep(2)
matiz = lambda: int(dps()["24"][:4], 16)
s = socket.socket(socket.AF_UNIX); s.connect(R + "/motor.sock"); q = next(a["ref"] for a in json.loads(s.makefile().readline())["estado"]["meus"] if any(l["nome"] == "Quarto" for l in a["luzes"])); s.close()
motor(faz="manda", ref=q, dp="24", v=60)
v("abre a luz de cores", tela("faz abrir casa") == "ok"); time.sleep(3); foto("cor-1-azul")
Y = int(os.environ.get("CX_Y", 0))      # altura da faixa na tela de prova
if Y:
    toca(360, Y); v("tocar no meio da faixa da ciano", dps()["21"] == "colour" and 165 <= matiz() <= 195, dps()); foto("cor-2-faixa")
    toca(46, Y + 60); v("bolinha vermelha", matiz() in range(0, 8) or matiz() > 352, dps()); foto("cor-3-vermelho")
    toca(674, Y + 60); v("bolinha branca vira luz branca", dps()["21"] == "white" and dps()["23"] == 600, dps()); foto("cor-4-branco")
v("interface viva no fim", bool(tela("acoes"))); sys.exit(bool(ruim))
