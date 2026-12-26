"""Na tela virtual: volume e brilho pedidos pelo app do Windows (D-Bus, como o caixinha-bt faz) mexem a barra na hora; com a central aberta, a barra dela. O som e o monitor de verdade nao sao tocados."""
import glob, os, socket, subprocess, sys, time
V = sys.argv[1]; R = os.environ["XDG_RUNTIME_DIR"]; assert R == "/run/som/tkcasa"; ruim = 0
def tela(m):
    s = socket.socket(socket.AF_UNIX); s.settimeout(15); s.connect(R + "/caixinha2.sock"); s.sendall(m.encode()); return s.recv(1 << 20).decode().strip()
def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)
def bus():
    for p in glob.glob("/proc/[0-9]*"):
        try:
            if b"painel" in open(p + "/cmdline", "rb").read():
                e = dict(x.split("=", 1) for x in open(p + "/environ").read().split("\0") if "=" in x)
                if e.get("XDG_RUNTIME_DIR") == R: return e["DBUS_SESSION_BUS_ADDRESS"]
        except OSError: pass
B = bus()
def pc(x): return subprocess.run(["gdbus", "call", "--session", "--dest", "br.casa.multimidia", "--object-path", "/br/casa/multimidia", "--method", "org.gtk.Actions.Activate", "pc", f'[<"{x}">]', "{}"], env={**os.environ, "DBUS_SESSION_BUS_ADDRESS": B}, capture_output=True, text=True).returncode
def foto(n): tela(f"foto {V}/fotos/{n}.png")
v("endereco so da tela virtual", bool(B)); foto("barra-0")
t = time.time(); v("volume chega", not any(pc(f"volume={x}") for x in range(30, 71, 5))); print("9 passos em %.2f s" % (time.time() - t)); time.sleep(.5); foto("barra-1-volume")
time.sleep(3.2); foto("barra-2-sumiu"); v("brilho chega", not any(pc(f"brilho={x}") for x in (50, 40, 30))); time.sleep(.5); foto("barra-3-brilho"); time.sleep(3)
v("abre a central", tela("faz central") == "ok"); time.sleep(1.5); pc("volume=20"); pc("brilho=85"); time.sleep(.6); foto("barra-4-central"); sys.exit(bool(ruim))
