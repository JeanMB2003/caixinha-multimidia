"""O som pelo monitor, com placa de mentira e um PipeWire proprio (ver som_monitor.sh). Nenhum som sai de verdade."""
import json, os, subprocess, sys, time
B, COD, CONF = sys.argv[1:4]; sys.path.insert(0, COD); sys.dont_write_bytecode = True
os.environ.update(CX_SOM_PROC=B + "/proc", CX_SOM_DEV=B + "/snd", HOME=B)
import monitor_som as M
falhas = 0


def v(t, ok, extra=""):
    global falhas; falhas += not ok; print("ok    " if ok else "FALHOU", t, "" if ok else extra, flush=True)


def pa(*c): return subprocess.run(["pactl", *c], capture_output=True, text=True, timeout=8).stdout.strip()
def saidas(): return {s["name"]: s for s in json.loads(pa("-f", "json", "list", "sinks"))}
def vol(i): return int(next(iter(saidas()[i]["volume"].values()))["value_percent"][:-1])
def fluxo(): return next((s["sink"] for s in json.loads(pa("-f", "json", "list", "sink-inputs"))), None)


def monitores(d):
    """{pcm: nome}: o que a placa 0 ve. Escreve o ELD e o que o amixer (de mentira) responde."""
    t = ""
    for k in range(4):
        n = d.get([3, 7, 8, 9][k]); f = f"{B}/proc/card0/eld#0.{k}"
        open(f, "w").write(f"monitor_present\t\t{int(bool(n))}\neld_valid\t\t{int(bool(n))}\n" + (f"monitor_name\t\t{n}\n" if n else ""))
        b = [0x10, 0, 8, 0, 0x60 | len(n), 0x14] + [0] * 14 + list(n.encode()) + [9, 7, 7] if n else []
        t += f"numid={6 * (k + 1)},iface=PCM,name='ELD',device={[3, 7, 8, 9][k]}\n  ; type=BYTES,access=r--v----,values={len(b)}\n  : values={','.join(f'0x{x:02x}' for x in b)}\n"
    open(B + "/amixer.txt", "w").write(t)


def espera(f, s=6):
    fim = time.time() + s
    while time.time() < fim:
        if f(): return True
        time.sleep(.2)
    return bool(f())


LG = "caixinha_hdmi_lg_hdr_wfhd"
v("ELD de verdade do LG", M.nome_eld([0x10, 0, 8, 0, 0x6b, 0x14, 0, 1, 0, 0x40, 0, 0, 0, 0, 0, 0, 0x1e, 0x6d, 0x15, 0x77, *b"LG HDR WFHD", 9, 7, 7]) == "LG HDR WFHD")
v("monitor sem som nao conta", M.nome_eld([0x10, 0, 8, 0, 0x6b, 0x04] + [0] * 14 + list(b"LG HDR WFHD")) == "")
os.makedirs(B + "/proc/card0"); os.makedirs(B + "/snd"); monitores({})
v("a saida da Caixinha esta no ar", espera(lambda: "caixinha_local" in saidas(), 15), list(saidas()))
pa("set-default-sink", "caixinha_local"); pa("set-sink-volume", "caixinha_local", "43%")
toca = subprocess.Popen(["pw-cat", "-p", "--raw", "--format", "s16", "--rate", "48000", "--channels", "2", "-"], stdin=open("/dev/zero", "rb"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
v("um app tocando", espera(lambda: fluxo() == saidas()["caixinha_local"]["index"]), fluxo())
M.confere(); v("sem monitor, nada muda", list(saidas()) == ["caixinha_local"], list(saidas()))
monitores({3: "LG HDR WFHD"}); M.confere(); v("sem a placa no conteiner, nada muda", list(saidas()) == ["caixinha_local"], list(saidas()))
for n in ("controlC0", "pcmC0D3p", "pcmC0D7p"): open(f"{B}/snd/{n}", "w").close()
M.confere(); v("a placa chega com tudo ligado: o LG aparece", espera(lambda: LG in saidas()), (list(saidas()), pa("list", "short", "modules")[-300:]))
v("com o nome do monitor", saidas()[LG]["description"] == "LG HDR WFHD", saidas()[LG]["description"])
v("e o som continua na Caixinha", pa("get-default-sink") == "caixinha_local" and fluxo() == saidas()["caixinha_local"]["index"])
v("primeira vez em 30%", espera(lambda: vol(LG) == 30), vol(LG))
n = saidas()[LG]["index"]; M.confere(); v("conferir de novo nao mexe", saidas()[LG]["index"] == n)


def escolhe(i):        # o mesmo que o set_output do servico
    pa("set-default-sink", i)
    for l in pa("list", "short", "sink-inputs").splitlines(): pa("move-sink-input", l.split("\t")[0], i)


escolhe(LG); v("escolher o LG leva o app", espera(lambda: pa("get-default-sink") == LG and fluxo() == saidas()[LG]["index"]), (pa("get-default-sink"), fluxo()))
pa("set-sink-volume", "@DEFAULT_SINK@", "61%"); v("cada saida com o seu volume", vol(LG) == 61 and vol("caixinha_local") == 43, (vol(LG), vol("caixinha_local"))); time.sleep(2)
monitores({}); M.confere(); v("piscou: ainda nao tira", LG in saidas())
monitores({3: "LG HDR WFHD"}); M.confere(); v("voltou do pisca sem trocar", saidas()[LG]["index"] == n)
monitores({}); M.confere(); M.confere()
v("LG tirado: o som volta para a Caixinha", espera(lambda: LG not in saidas() and pa("get-default-sink") == "caixinha_local" and fluxo() == saidas()["caixinha_local"]["index"]), (pa("get-default-sink"), fluxo(), list(saidas())))
v("no volume dela", vol("caixinha_local") == 43 and toca.poll() is None, vol("caixinha_local"))
monitores({7: "LG HDR WFHD"}); M.confere()
v("LG de volta, noutro conector: volta a ser a saida", espera(lambda: LG in saidas() and pa("get-default-sink") == LG and fluxo() == saidas()[LG]["index"]), (pa("get-default-sink"), fluxo(), list(saidas())))
v("com o volume que tinha", espera(lambda: vol(LG) == 61), vol(LG))
escolhe("caixinha_local"); time.sleep(.5); monitores({}); M.confere(); M.confere(); monitores({3: "LG HDR WFHD"}); M.confere(); time.sleep(1)
v("escolheu a Caixinha: o LG volta sem tomar o som", LG in saidas() and pa("get-default-sink") == "caixinha_local" and fluxo() == saidas()["caixinha_local"]["index"], (pa("get-default-sink"), fluxo()))
json.dump(["LG HDR WFHD"], open(M.APAGADOS, "w")); escolhe(LG); M.confere(); M.confere()
v("desligado no botao: sai da lista e o som vai para a Caixinha", espera(lambda: LG not in saidas() and pa("get-default-sink") == "caixinha_local" and fluxo() == saidas()["caixinha_local"]["index"]) and toca.poll() is None, list(saidas()))
json.dump([], open(M.APAGADOS, "w")); M.confere(); v("ligou: volta para ele", espera(lambda: LG in saidas() and pa("get-default-sink") == LG), list(saidas()))
monitores({3: "LG HDR WFHD", 7: "LG HDR WFHD"}); M.confere(); v("dois iguais viram duas saidas", espera(lambda: LG + "_2" in saidas()), list(saidas()))
toca.kill(); print("falhas:", falhas)
