"""Os passos na tela virtual: abre os dois apps, comanda uma luz de mentira pelo Quiron e confere se todos mostram o mesmo."""
import json, os, socket, sys, time
V, P = sys.argv[1], int(sys.argv[2]); R = os.environ["XDG_RUNTIME_DIR"]; assert R == "/run/som/tkint"; ruim = 0
def un(q, m, ate=lambda e: True, t=15):
    s = socket.socket(socket.AF_UNIX); s.settimeout(t); s.connect(f"{R}/{q}"); s.sendall(m.encode()); b, fim = b"", time.time() + t
    while time.time() < fim:
        d = s.recv(1 << 20); b += d
        *l, b = b.split(b"\n")
        for x in l:
            if ate(x): return x.decode()
        if not d: break
    return b.decode()
def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)
tela = lambda c: un("caixinha2.sock", c)
def dps(a="id-interruptor-1"):
    c = socket.create_connection(("127.0.0.1", P)); c.sendall(json.dumps(dict(ap=a, o="x")).encode()); r = json.loads(c.recv(9999)); c.close(); return r[1]
def diz(t, marca, **k):
    r = un("quiron.sock", json.dumps({"faz": "pede", "texto": t, "ensaio": False, "marca": marca, **k}) + "\n", lambda x: any(p.get("marca") == marca and p["fase"] == "pronto" for p in json.loads(x)["estado"]["pedidos"]))
    return next(p for p in json.loads(r)["estado"]["pedidos"] if p.get("marca") == marca)["resposta"]
def foto(n): return tela(f"foto {V}/fotos/{n}.png")
foto("1-inicio"); v("Tuya Local abre a Casa", tela("faz abrir tuya local") == "ok"); time.sleep(4); foto("2-tuya")
r = diz("acende o corredor", "m1"); v("Quiron acende, motor confirma", dps()["3"] is True, r); time.sleep(1); foto("3-tuya-aceso")
r = diz("abre o Quíron", "m0"); v("abre o app Quiron por voz", r == "Abrindo o assistente de voz.", r); time.sleep(4); foto("4-quiron")
r = diz("abre a gaveta", "m2"); time.sleep(2); foto("5-gaveta"); v("Quiron manda na tela", "Gaveta" in r, r)
r = diz("tem algum aviso", "m3"); v("le os avisos pela tela", bool(r) and "não aceitou" not in r and "Abri os avisos" not in r, r)
r = diz("quais luzes estão acesas", "m4"); v("mesmo estado no Quiron", "Corredor" in r, r)
v("interface viva no fim", bool(tela("acoes"))); sys.exit(bool(ruim))
