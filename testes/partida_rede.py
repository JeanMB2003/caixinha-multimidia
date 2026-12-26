"""A camera e as imagens da rede, na partida, nao podem travar uma a outra (libproxy e GLib pedem o monitor de rede em ordens contrarias).
Roda na caixinha: python3 testes/partida_rede.py [vezes]. Repete o encontro em processos novos, do jeito antigo e com o preparo do cx_registra."""
import ctypes
import subprocess
import sys
import threading
import time


def encontro(preparo):
    gio, px = ctypes.CDLL("libgio-2.0.so.0"), ctypes.CDLL("libproxy.so.1")
    if preparo:
        t = time.time()
        gio.g_network_monitor_get_default()
        gio.g_proxy_resolver_get_default()
        print(int((time.time() - t) * 1000))
    junto = threading.Barrier(2)

    def vai(f):
        junto.wait()
        f()
    f = [threading.Thread(target=vai, args=(x,), daemon=True) for x in (gio.g_proxy_resolver_get_default, px.px_proxy_factory_new)]
    for x in f:
        x.start()
    for x in f:
        x.join(4)
    import os
    os._exit(any(x.is_alive() for x in f))


if sys.argv[1:2] == ["um"]:
    encontro(sys.argv[2] == "novo")
n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
r = {}
for modo in ("antigo", "novo"):
    trava, ms = 0, [0]
    for i in range(0, n, 4):
        ps = [subprocess.Popen([sys.executable, __file__, "um", modo], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for _ in range(min(4, n - i))]
        for p in ps:
            o = p.communicate()[0].split()
            trava += p.returncode != 0
            ms += [int(x) for x in o]
    r[modo] = trava
    print(f"{modo}: travou {trava} de {n}" + (f", preparo leva ate {max(ms)} ms" if modo == "novo" else ""), flush=True)
sys.exit(r["novo"] != 0)
