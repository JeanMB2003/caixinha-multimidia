"""Na tela virtual: o app Casa mostra as luzes do motor com os botoes de antes, comanda, segue nome novo e volta ao Home Assistant pela chave."""
import json, os, socket, sys, time
V = sys.argv[1]; R = os.environ["XDG_RUNTIME_DIR"]; assert R == "/run/som/tkcasa"; ruim = 0
def tela(m):
    s = socket.socket(socket.AF_UNIX); s.settimeout(15); s.connect(R + "/caixinha2.sock"); s.sendall(m.encode()); return s.recv(1 << 20).decode().strip()
def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)
def dps(a="id-interruptor-1", **k):
    c = socket.create_connection(("127.0.0.1", 37700)); c.sendall(json.dumps({"ap": a, "o": "x", **k}).encode()); r = json.loads(c.recv(9999)); c.close(); return r[1]
def motor(**k):
    s = socket.socket(socket.AF_UNIX); s.connect(R + "/motor.sock"); e = json.loads(s.makefile().readline())["estado"]
    if k: s.sendall((json.dumps(k) + "\n").encode()); time.sleep(.3)
    return e
def foto(n): return tela(f"foto {V}/fotos/{n}.png")
foto("1-inicio"); v("abre o app Casa", tela("faz abrir casa") == "ok"); time.sleep(3); foto("2-casa")
r = tela("faz acende light.spot"); time.sleep(1.2); v("a tela acende pelo motor", dps()["2"] is True, r); foto("3-spot-aceso")
r = tela("faz acende light.lampada_banheiro"); time.sleep(.5); v("fora do ar: diz o motivo", "respondeu" in r, r); foto("4-fora")
ref = next(a["ref"] for a in motor()["meus"] if a["nome"] == "Interruptor"); motor(faz="configura", ref=ref, teclas={"1": {"nome": "Pia nova", "area": "Lavabo"}}); time.sleep(1); foto("5-nome-novo")
r = tela("faz flutuante deck"); time.sleep(2); foto("6-deck"); v("abre o deck", r == "ok", r)
d = json.load(open(V + "/var/casa_local.json")); json.dump({**d, "fonte": "ha"}, open(V + "/var/casa_local.json", "w")); time.sleep(6); foto("7-chave-no-ha")
r = tela("faz apaga light.spot"); time.sleep(1); v("com a chave no Home Assistant, o motor nao recebe nada", dps()["2"] is True, r)
v("interface viva no fim", bool(tela("acoes"))); sys.exit(bool(ruim))
