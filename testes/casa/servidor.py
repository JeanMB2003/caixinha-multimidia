"""Caixinha de mentira para o app do Windows de verdade: conector do PC na porta 37098, motor com aparelhos de mentira. Dura o tempo dado. Codigo de parear: /tmp/casa-pcs/codigo"""
import json, os, shutil, socket, subprocess, sys, threading, time
C, DURA, T = sys.argv[1], int(sys.argv[2]), "/tmp/casa-pcs"; O = C + "/ct/opt"
shutil.rmtree(T, ignore_errors=True); [os.makedirs(f"{T}/{d}") for d in ("var", "disp", "pc")]
os.environ.update(CX_VAR=T + "/var", DISP_SOQUETE=T + "/m.sock", DISP_DADOS=T + "/disp", TUYA_CLIENTE="x", CAIXINHA_PC_PASTA=T + "/pc")
sys.path[:0] = [O + "/caixinha-bt", O + "/multimidia"]
subprocess.run([sys.executable, "-B", C + "/motor/casa.py", T + "/disp/aparelhos.json"], check=True); m = subprocess.Popen([sys.executable, "-B", C + "/motor/falso.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
n = {}
while "Teto" not in n or "Quarto" not in n:
    time.sleep(.2)
    try:
        s = socket.socket(socket.AF_UNIX); s.connect(T + "/m.sock"); n = {l["nome"]: l["num"] for a in json.loads(s.makefile().readline())["estado"]["meus"] for l in a["luzes"]}
    except OSError: pass
json.dump({"fonte": "tuya", "luzes": {"light.lampada_cozinha": n["Cozinha"], "light.spot": n["Spot"], "light.lampada_quarto_2": n["Quarto"]}}, open(T + "/var/casa_local.json", "w"))
import pc
class Cx:
    info = lambda s: {"id": "t", "nome": "Teste", "versao": "0"}; capa = lambda s: b""; comando = lambda s, *a: None; acao = lambda s, *a: True; tem_pin = lambda s: False
    estado = lambda s: {"agora": time.time(), "capa": "", "tocando": {}, "volume": 10, "saidas": []}
    def pin(s, p):
        if p: open(T + "/codigo", "w").write(p["codigo"])
pc.inicia(Cx(), 37098); print("pronto", flush=True); time.sleep(DURA); m.kill(); os._exit(0)
