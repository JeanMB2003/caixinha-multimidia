"""Prova da linha da telinha: um servidor de mentira que emudece de varios jeitos, contra o codigo antigo e o novo.
uso: prova.py <pasta do PubSubClient/src> <pasta telinha/src>. Precisa de g++. Nada sai deste computador."""
import json, os, re, socket, subprocess, sys, tempfile, threading, time
AQUI = os.path.dirname(os.path.abspath(__file__)); PUB, SRC = sys.argv[1:3]; T = tempfile.mkdtemp()
def tam(n):
    b = b""
    while True:
        b += bytes([n % 128 | (128 if n > 127 else 0)]); n //= 128
        if not n: return b
def msg(t, c): return b"\x30" + tam(2 + len(t) + len(c)) + len(t).to_bytes(2, "big") + t + c
FOTO, CURTA = msg(b"foto", bytes(i * 7 % 256 for i in range(12000))), msg(b"curta", b"oi")
def atende(s, caso, vez):
    para = threading.Event()
    def le():
        try:
            while not para.is_set():
                b = s.recv(4096)
                if not b: break
                if b == b"\xc0\x00" and caso != "mudo": s.sendall(b"\xd0\x00")
        except OSError: pass
        para.set()
    try:
        s.recv(4096); s.sendall(b"\x20\x02\x00\x00")
        if vez == 0 and caso == "envio":            # para de ler: a rede emudeceu
            time.sleep(70); return
        threading.Thread(target=le, daemon=True).start()
        time.sleep(.5)
        if vez == 0 and caso == "cortada":          # a foto para no meio e a rede so volta 16 s depois
            s.sendall(FOTO[:4000]); time.sleep(16)
        if vez == 0 and caso == "mudo": time.sleep(70); return
        while not para.is_set():
            if caso == "lenta":                     # rede ruim, mas andando: nao pode derrubar
                for i in range(0, len(FOTO), 3000): s.sendall(FOTO[i:i + 3000]); time.sleep(1.2)
            elif caso == "normal": s.sendall(FOTO)
            s.sendall(CURTA); time.sleep(.5)
    except OSError: pass
def servidor(caso):
    l = socket.socket(); l.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096); l.bind(("127.0.0.1", 0)); l.listen(5)
    def aceita():
        n = 0
        while True:
            s, _ = l.accept(); threading.Thread(target=atende, args=(s, caso, n), daemon=True).start(); n += 1
    threading.Thread(target=aceita, daemon=True).start(); return l.getsockname()[1]
for nome, d in (("antes", ["-DANTES"]), ("agora", [])):
    subprocess.run(["g++", "-std=c++17", "-O1", "-w", "-DESP32", *d, "-I" + AQUI, "-I" + PUB, "-I" + SRC, AQUI + "/prova.cpp", PUB + "/PubSubClient.cpp", "-o", f"{T}/{nome}"], check=True)
S = {"envio": 48, "cortada": 40, "mudo": 48, "normal": 12, "lenta": 22}; R = {}
def roda(q, c):
    r = subprocess.run([f"{T}/{q}", str(servidor(c)), c, str(S[c])], capture_output=True, text=True).stdout
    m = re.search(r"RESULTADO (.*)", r); R[q, c] = json.loads(m[1]) if m else {}; R[q, c]["quedas"] = r.count("[linha]")
ts = [threading.Thread(target=roda, args=(q, c)) for q in ("antes", "agora") for c in S]
[t.start() for t in ts]; [t.join() for t in ts]
for k in sorted(R): print(*k, R[k])
ruim = 0
def v(nome, ok):
    global ruim; ruim += not ok; print("certo " if ok else "ERRADO", nome)
A, N = (lambda c: R["antes", c]), (lambda c: R["agora", c])
v("antes: envio parado prendia a placa por mais de 40 s (o vigia reinicia)", A("envio")["volta_ms"] > 40000)
v("agora: solta em ate 5 s e religa", N("envio")["volta_ms"] < 5000 and N("envio")["ligou"] == 2 and N("envio")["curtas"] > 20)
v("antes: mensagem cortada prendia 15 s ou mais", A("cortada")["volta_ms"] > 14000)
v("agora: solta em ate 5 s, religa e volta a receber", N("cortada")["volta_ms"] < 5000 and N("cortada")["ligou"] == 2 and N("cortada")["curtas"] > 20)
v("servidor mudo: religa em ate 35 s", N("mudo")["ligou"] == 2 and N("mudo")["curtas"] > 5)
v("rede normal: nenhuma queda, fotos inteiras", N("normal")["quedas"] == 0 and N("normal")["ligou"] == 1 and N("normal")["fotos"] > 15)
v("rede lenta: nenhuma queda, fotos inteiras", N("lenta")["quedas"] == 0 and N("lenta")["ligou"] == 1 and N("lenta")["fotos"] >= 3)
print(ruim, "erradas"); sys.exit(ruim > 0)
