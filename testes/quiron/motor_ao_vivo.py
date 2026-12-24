"""Motor de verdade com aparelhos de mentira + Quiron no ar: o que a pessoa muda no app Tuya vale no pedido seguinte, sem refazer nada. Nada real e acionado.
Uso: python3 motor_ao_vivo.py PASTA PORTA   (PASTA = copia do motor com falso.py; quem monta e o leva.sh motor)"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

B, A = os.path.abspath(sys.argv[1]), os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [A, os.path.join(A, "../../ct/opt/quiron")]
sys.dont_write_bytecode = True
D = tempfile.mkdtemp(prefix="cxvivo-")
os.environ.update(QUIRON_SOQUETE=D + "/q.sock", QUIRON_CAIXINHA=D + "/tela.sock", DISP_SOQUETE=D + "/motor.sock", QUIRON_SAIDAS="http://127.0.0.1:9", QUIRON_BLUETOOTH="unix:path=/nao-existe", QUIRON_DADOS=D, QUIRON_HUB="127.0.0.1:9", QUIRON_OLLAMA="127.0.0.1:9")
import lugares  # noqa: E402
import musica  # noqa: E402
import servico  # noqa: E402
from casa_falsa import SomFalso, TelaFalsa  # noqa: E402

assert all(x.startswith(D) for x in (lugares.SOQUETE, lugares.CAIXINHA, lugares.DISPOSITIVOS))
ap = lambda i, n, c, t, **k: dict(id=i, chave="abcdefghij012345", nome=n, categoria=c, produto="", modelo="", local=True, central=False, tipo=t, pronto=True, **k)
json.dump({"a1": ap("id-interruptor-1", "Interruptor", "kg", "int", area="", teclas={"1": {"nome": "Pia", "area": "Cozinha"}, "2": {"nome": "Spot", "area": "Sala"}, "3": {"nome": "Corredor"}, "4": {"uso": "nao"}}),
           "b2": ap("id-lampada-001", "Abajur", "dj", "lam", area="Quarto")}, open(D + "/aparelhos.json", "w"))
for x in ("escaneou", "novos"):
    open(f"{B}/{x}", "w").close()
certas = ruins = 0


def certo(nome, ok, x=""):
    global certas, ruins
    certas += bool(ok); ruins += not ok
    if not ok:
        print("ERRO", nome, "->", x, flush=True)


def ate(f, t=10):
    fim = time.time() + t
    while time.time() < fim:
        if f():
            return True
        time.sleep(.05)
    return False


def dps(a, o="x", **k):
    with socket.create_connection(("127.0.0.1", int(sys.argv[2]))) as c:
        c.sendall(json.dumps(dict(ap=a, o=o, **k)).encode()); return json.loads(c.recv(9999))[1]


m = subprocess.Popen([sys.executable, "-B", B + "/falso.py"], env={**os.environ, "DISP_DADOS": D, "TUYA_CLIENTE": "x"}, stdout=subprocess.DEVNULL, stderr=open(D + "/err", "a"))
tela = TelaFalsa(D + "/tela.sock")
s = servico.Servico(musica=musica.YTMusic(lambda: None, espera=1), som=lambda *a: None, aparelhos=SomFalso().aparelhos()); s.comeca()


def diz(t):
    p = {"texto": t, "ensaio": False, "voz": "nao"}; s.conversa.atende(p); return p["resposta"]


def app(faz, **k):
    """O app Tuya: outra ligacao no mesmo motor."""
    c.sendall((json.dumps(dict(faz=faz, **k)) + "\n").encode())


estado = lambda: s.motor.estado
nomes = lambda: {l["nome"] for l in s.motor.lista()}
try:
    certo("ligou", ate(lambda: sum(l["ligado"] for l in s.motor.lista()) == 4), s.motor.lista())
    c = socket.socket(socket.AF_UNIX); c.connect(D + "/motor.sock")
    import threading
    threading.Thread(target=lambda: [None for _ in iter(lambda: c.recv(65536), b"")], daemon=True).start()
    diz("acende o corredor"); certo("antes: corredor", dps("id-interruptor-1")["3"] is True)
    # nome, comodo e apelido
    app("configura", ref="a1", teclas={"3": {"nome": "Escada", "area": "Varanda", "apelidos": ["degrau"]}}); certo("nome novo chegou", ate(lambda: "Escada" in nomes()), nomes())
    r = diz("apaga as que você acendeu"); certo("lembra da luz mesmo com outro nome", dps("id-interruptor-1")["3"] is False and "luz da escada" in r, r)
    r = diz("acende a escada"); certo("nome novo", dps("id-interruptor-1")["3"] is True, r)
    r = diz("apaga o degrau"); certo("apelido novo", dps("id-interruptor-1")["3"] is False, r)
    r = diz("acende a luz da varanda"); certo("comodo novo", dps("id-interruptor-1")["3"] is True, r)
    r = diz("apaga o corredor"); certo("nome velho nao vale mais", dps("id-interruptor-1")["3"] is True, r)
    # tecla que passa a ser luz
    app("configura", ref="a1", teclas={"4": {"nome": "Jardim", "uso": "luz"}}); ate(lambda: "Jardim" in nomes()); r = diz("acende o jardim"); certo("tecla que virou luz", dps("id-interruptor-1")["4"] is True, r)
    # aparelho novo
    dps("id-lampada-002", "aparece"); dps("id-lampada-bra", "aparece")
    app("qr", codigo="abc123"); certo("achados", ate(lambda: estado().get("fase") == "achados"), estado().get("fase"))
    app("guarda", refs=[x["ref"] for x in estado()["achados"] if x["nome"] == "Lâmpada nova"]); ate(lambda: any(l["ligado"] and l["nome"] == "Lâmpada nova" for l in s.motor.lista()))
    app("configura", ref=next(x["ref"] for x in estado()["meus"] if x["nome"] == "Lâmpada nova"), nome="Luminária", area="Escritório", pronto=True); ate(lambda: "Luminária" in nomes())
    r = diz("acende a luminária"); certo("aparelho novo", dps("id-lampada-002")["20"] is True, r)
    # aparelho substituido
    diz("acende o abajur"); certo("antes: abajur", dps("id-lampada-001")["20"] is True)
    app("qr", codigo="abc123", lugar="b2"); ate(lambda: estado().get("fase") == "achados")
    app("escolhe", novo=next(x["ref"] for x in estado()["achados"] if x["nome"] == "Lâmpada branca")); certo("novo responde", ate(lambda: estado().get("fase") == "confere" and estado()["troca"].get("ligado")), estado().get("troca"))
    app("troca"); certo("trocou", ate(lambda: any(a["ref"] == "b2" and a.get("trocado") and a["ligado"] for a in estado()["meus"])), estado().get("erro"))
    r = diz("acende o abajur"); certo("substituido: mesmo nome, aparelho novo", dps("id-lampada-bra")["20"] is True, r)
    v = dps("id-lampada-001")["20"]; r = diz("apaga as que você acendeu"); certo("substituido: ainda lembra", dps("id-lampada-bra")["20"] is False and dps("id-lampada-001")["20"] == v, r)
    # removido
    app("tira", ref="b2"); ate(lambda: "Abajur" not in nomes()); r = diz("acende o abajur"); certo("removido", dps("id-lampada-bra")["20"] is False and "Acendi" not in r, r)
finally:
    m.terminate(); m.wait()
print(f"{certas} certas, {ruins} erradas", flush=True)
shutil.rmtree(D, ignore_errors=True)
os._exit(bool(ruins))
