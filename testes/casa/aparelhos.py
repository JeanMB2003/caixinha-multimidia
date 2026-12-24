"""O app do Windows cadastra e arruma aparelhos (/pc/aparelhos): motor de verdade, aparelhos e conta de mentira, dois PCs e a caixinha disputando."""
import json, os, shutil, socket, ssl, subprocess, sys, threading, time, urllib.error, urllib.request
C, T = sys.argv[1], "/tmp/casa-prova"; O = C + "/ct/opt"; M = C + "/motor"; ruim = 0
shutil.rmtree(T, ignore_errors=True)
for d in ("var/telinha", "run", "etc", "disp", "pc"): os.makedirs(f"{T}/{d}")
for f in ("novos", "escaneou", "morre"):
    if os.path.exists(f"{M}/{f}"): os.remove(f"{M}/{f}")
S = T + "/motor.sock"
os.environ.update(CX_VAR=T + "/var", DISP_SOQUETE=S, DISP_DADOS=T + "/disp", TUYA_CLIENTE="x", CAIXINHA_PC_PASTA=T + "/pc", CAIXINHA_MQTT="0", QUIRON_SOQUETE=T + "/q.sock", VOZ_URL="ws://127.0.0.1:9/", QUIRON_VOZ_AJUSTES=T + "/nada.sock")
sys.path[:0] = [M, O + "/caixinha-bt", O + "/multimidia"]
import casa  # noqa: E402  (testes/integracao/casa.py)
K, ap_ = casa.K, casa.ap
casa.CASA["b2"]["produto"] = "keytg5kq8gvkv9dh"
casa.CASA.update(d4=ap_("id-camera-0001", "Câmera da rua", "sp", "cam", area="Rua", pontos=[{"id": "p1", "n": "1", "nome": "Portão", "apelidos": []}]), e5=ap_("id-tomada-0001", "Cafeteira", "cz", "tom", area="Cozinha"),
                 f6=ap_("id-cortina-001", "Cortina da sala", "cl", "cor", area="Sala"), h8=dict(ap_("id-sensor-0001", "Sensor da caixa", "yy", "out", area="Quintal"), pronto=False))
casa.CASA["a1"]["teclas"]["4"] = {}      # sem nome
json.dump(casa.CASA, open(T + "/disp/aparelhos.json", "w"))
def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else str(x)[:900], flush=True)
def ate(f, t=8):
    fim = time.time() + t
    while time.time() < fim:
        try:
            if f(): return True
        except (KeyError, TypeError, StopIteration, IndexError): pass
        time.sleep(.05)
    return False
def ap(o, a, **k):
    with socket.create_connection(("127.0.0.1", 37700)) as c: c.sendall(json.dumps(dict(ap=a, o=o, **k)).encode()); return json.loads(c.recv(1 << 16))
def motor(**k):      # a tela da caixinha
    with socket.socket(socket.AF_UNIX) as s:
        s.connect(S); f = s.makefile(); e = json.loads(f.readline())["estado"]
        if k: s.sendall((json.dumps(k) + "\n").encode()); time.sleep(.3)
        return e
m = subprocess.Popen([sys.executable, "-B", M + "/falso_mais.py"], stdout=open(T + "/motor.txt", "a"), stderr=subprocess.STDOUT)
for _ in range(60):
    if os.path.exists(S): break
    time.sleep(.2)
import pc, aparelhos_pc  # noqa: E402
aparelhos_pc.SEM_NOTICIA = 9
class Cx:
    p = None
    info = lambda s: {"id": "t", "nome": "Teste", "versao": "0"}; estado = lambda s: {}; capa = lambda s: b""; comando = lambda s, *a: None; acao = lambda s, *a: True; tem_pin = lambda s: False
    def pin(s, p): s.p = p or s.p
cx = Cx(); pc.inicia(cx, 37098); ctx = ssl._create_unverified_context(); tudo = []
def pede(chave, d=None, q="", rota="/pc/aparelhos"):
    r = urllib.request.Request("https://127.0.0.1:37098" + rota + q, json.dumps(d).encode() if d is not None else None, {"Authorization": "Bearer " + chave})
    try:
        with urllib.request.urlopen(r, timeout=30, context=ctx) as f: b, s = f.read(), f.status
    except urllib.error.HTTPError as e: b, s = e.read(), e.code
    tudo.append(b.decode()); return s, json.loads(b)
def pareia(n):
    pede("", {"nome": n}, rota="/pc/codigo"); return pede("", {"codigo": cx.p["codigo"], "nome": n}, rota="/pc/parear")[1]["chave"]
A = pareia("PC 1"); time.sleep(5.2); B = pareia("PC 2")
le = lambda k=A: pede(k)[1]; um = lambda n, k=A: next(a for a in le(k)["aparelhos"] if a["nome"] == n); cad = lambda k=A: le(k)["cadastro"]
F = lambda faz, k=A, **d: pede(k, dict(d, faz=faz))
v("sem parear nao ve nem pede", pede("x")[0] == 401 and pede("x", {"faz": "olha"})[0] == 401)
v("motor pronto", ate(lambda: um("Interruptor")["ligado"] and um("Cafeteira")["ligado"] and um("Cortina da sala")["ligado"] and um("Quarto")["ligado"], 15), le())
# -- ler
i = um("Interruptor"); t = {x["dp"]: x for x in i["teclas"]}
v("teclas com nome, comodo e o codigo da luz", t["2"]["nome"] == "Spot" and t["2"]["area"] == "Sala" and t["2"]["apelidos"] == ["balcão"] and t["2"]["id"].startswith("light.") and t["1"]["v"] is True, t)
v("tecla sem nome", t["4"]["sem_nome"] and t["4"]["nome"] == "Tecla 4" and not t["1"]["sem_nome"], t["4"]); v("luz de fundo", i["fundo"] == {"dp": "16", "v": True}, i["fundo"])
pede(A, {"faz": "olha", "ref": "h8"}); v("consumo e medidas", um("Cafeteira")["medidas"] == [["842 W", "Consumo"]] and ate(lambda: any(x[0] == "25" for x in um("Sensor da caixa")["medidas"]), 35), um("Sensor da caixa"))      # o medidor descansa ate alguem olhar
v("fora do ar", ate(lambda: um("Varanda")["fora"] and um("Varanda")["estado"] in ("Fora do ar", "Sem resposta")), um("Varanda")); v("tecla unica leva o nome do aparelho", um("Cafeteira")["teclas"][0]["nome"] == "Cafeteira" and not um("Cafeteira")["teclas"][0]["sem_nome"], um("Cafeteira"))
v("comodos", le()["comodos"] == sorted(["Cozinha", "Sala", "Quarto", "Rua", "Quintal"]), le()["comodos"]); v("posicoes da camera", um("Câmera da rua")["posicoes"][0]["nome"] == "Portão")
s, c = pede(A, rota="/pc/casa"); o = {x["nome"]: (k, x) for k, x in c["outros"].items()}
v("casa: cortina, medidor e consumo", o["Cortina da sala"][0].startswith("cover.") and o["Sensor da caixa"][1]["tipo"] == "out" and next(x for x in c["itens"].values() if x["nome"] == "Cafeteira")["consumo"] == "842 W", (o, c["itens"].keys()))
v("casa: ref leva ao aparelho", next(x for x in c["itens"].values() if x["nome"] == "Spot")["ref"] == i["ref"])
cid = o["Cortina da sala"][0]
s, r = pede(A, {"id": cid, "faz": "abre"}, rota="/pc/casa"); v("cortina abre", s == 200 and ate(lambda: ap("x", "id-cortina-001")[1]["1"] == "open"), r); v("cortina com pedido torto", pede(A, {"id": cid, "faz": "toca"}, rota="/pc/casa")[0] == 400)
c0 = um("Cortina da sala"); f0 = "id-cortina-001"
v("cortina comum nao pergunta", c0["pergunta"] is False and o["Cortina da sala"][1]["pergunta"] is False)
F("configura", ref=c0["ref"], nome="Portão da garagem"); v("portao pergunta, na Casa e nos ajustes", ate(lambda: um("Portão da garagem")["pergunta"] is True and pede(A, rota="/pc/casa")[1]["outros"][cid]["pergunta"] is True))
n0 = len(ap("x", f0)[0]); casa_ = lambda **k: pede(A, dict(id=cid, **k), rota="/pc/casa")
v("portao sem certeza: recusa os dois", all((lambda s, r: s == 409 and r.get("confirma") is True)(*casa_(faz=q)) for q in ("abre", "fecha")) and casa_(faz="abre", certeza="sim")[0] == 409)
v("testar o portao tambem", all((lambda s, r: s == 409 and r.get("confirma") is True)(*F("testa", ref=c0["ref"], dp="1", v=q)) for q in ("open", "close"))); time.sleep(.4); v("e nada saiu para ele", len(ap("x", f0)[0]) == n0, ap("x", f0)[0][n0:])
v("parar vai direto", casa_(faz="para")[0] == 200 and ate(lambda: ap("x", f0)[1]["1"] == "stop") and F("testa", ref=c0["ref"], dp="1", v="stop")[0] == 200); s, r = casa_(faz="fecha", certeza=True); v("com certeza vai", s == 200 and ate(lambda: ap("x", f0)[1]["1"] == "close"), r)
v("testar com certeza vai", F("testa", ref=c0["ref"], dp="1", v="open", certeza=True)[0] == 200 and ate(lambda: ap("x", f0)[1]["1"] == "open")); F("configura", ref=c0["ref"], nome="Cortina da sala"); ate(lambda: um("Cortina da sala")["pergunta"] is False)
# -- espera
x = le()["v"]; t0 = time.time(); threading.Timer(.6, ap, ("mexe", "id-interruptor-1"), dict(m={"3": True})).start(); r = pede(A, q=f"?v={x}&espera=10")[1]
v("a espera responde quando alguem mexe", r["v"] != x and time.time() - t0 < 3); v("diz a tecla apertada", ate(lambda: um("Interruptor")["apertou"]["dp"] == "3"), um("Interruptor"))
# -- configura
s, r = F("configura", ref=i["ref"], nome="Interruptor do fundo", teclas={"4": {"nome": "Teto", "area": "Copa", "apelidos": "lustre, teto grande", "uso": "luz"}}); t = {x["dp"]: x for x in um("Interruptor do fundo")["teclas"]}
v("nome do interruptor e da tecla", s == 200 and t["4"]["nome"] == "Teto" and t["4"]["area"] == "Copa" and t["4"]["apelidos"] == ["lustre", "teto grande"] and t["2"]["nome"] == "Spot", (r, t))
v("so muda o que foi pedido", t["1"]["area"] == "Cozinha"); v("nome vazio, tipo que nao ha, tecla que nao ha", [F("configura", ref=i["ref"], nome=" ")[0], F("configura", ref=i["ref"], tipo="x")[0], F("configura", ref=i["ref"], teclas={"9": {"nome": "a"}})[0], F("configura", ref=i["ref"])[0]] == [409, 400, 400, 400])
co = um("Cortina da sala"); s, r = F("configura", ref=co["ref"], inverte=True, pronto=True); v("inverte a cortina", s == 200 and um("Cortina da sala")["inverte"], r); pede(A, {"id": cid, "faz": "abre"}, rota="/pc/casa"); v("invertida, abrir manda o contrario", ate(lambda: ap("x", "id-cortina-001")[1]["1"] == "close"))
v("testa: liga, e recusa a camera", F("testa", ref=um("Cafeteira")["ref"], dp="1", v=False)[0] == 200 and ate(lambda: ap("x", "id-tomada-0001")[1]["1"] is False) and F("testa", ref=um("Câmera da rua")["ref"], dp="159", v=True)[0] == 400)
s, r = F("testa", ref=um("Varanda")["ref"], dp="1", v=True); v("testa fora do ar", s in (400, 409), r)
# -- um cadastro por vez
v("a mao: so na caixinha", F("amao", id="x" * 20, chave="y" * 16) == (409, {"erro": "Adicionar à mão é só na tela da caixinha"})); v("pedido que nao existe", F("nada")[0] == 400 and F("_manda")[0] == 400)
s, r = F("comeca", codigo="a!"); v("codigo torto", s == 409 and "letras" in r["erro"], r); v("recusado, nao fica preso", cad() == {"ativo": False, "meu": False, "onde": ""}, cad())
s, r = F("comeca", codigo="errado1"); v("codigo que a Tuya nao aceita: motivo", ate(lambda: "não aceitou" in cad().get("erro", "")) or "não aceitou" in r.get("erro", ""), (s, r, cad()))
s, r = F("comeca", codigo="certo123"); v("comeca", s == 200 and ate(lambda: cad().get("fase") == "qr" and cad()["qr"].startswith("tuyaSmart")), (r, cad()))
v("o outro PC so sabe que ha um", cad(B) == {"ativo": True, "meu": False, "onde": "computador"}, cad(B))
s, r = F("comeca", B, codigo="certo123"); v("segundo PC: recusado, e o primeiro continua", s == 409 and r["ocupado"] == "computador" and cad()["fase"] == "qr", (r, cad())); v("quem nao comecou nao cancela nem guarda", F("cancela", B)[0] == 200 and cad()["fase"] == "qr" and F("guarda", B, refs=["x"])[1].get("acabou") is True)
s, r = F("comeca", B, codigo="certo123", mesmo_assim=True); v("mesmo assim: o segundo assume e o primeiro sabe", s == 200 and ate(lambda: cad(B).get("fase") == "qr") and not cad()["meu"] and cad().get("erro"), (r, cad()))
F("cancela", B); v("cancelou: livre", cad(B)["ativo"] is False, cad(B))
motor(faz="qr", codigo="certo123"); s, r = F("comeca", codigo="certo123"); v("na caixinha: recusado, e ela continua", s == 409 and r["ocupado"] == "caixinha" and cad()["onde"] == "caixinha" and motor()["fase"] in ("pede", "qr"), r); motor(faz="cancela")
F("comeca", codigo="certo123"); t0 = time.time(); time.sleep(11); motor_livre = ate(lambda: motor()["fase"] == "", 8); v("PC sumiu: libera sozinho", motor_livre, motor()["fase"])
F("comeca", codigo="certo123")
for _ in range(6): time.sleep(2); cad()
v("quem continua perguntando nao perde", cad()["meu"], cad())
# -- adicionar
for n in ("novos",): open(f"{M}/{n}", "w").close()
for d in ("id-lampada-002", "id-lampada-bra", "id-inter-tres1"): ap("aparece", d)
open(M + "/escaneou", "w").close(); v("achados", ate(lambda: cad().get("fase") == "achados", 10), cad()); a = {x["nome"]: x for x in cad()["achados"]}
v("novo, guardado e o que nao da", a["Lâmpada nova"]["pode"] and not a["Lâmpada nova"]["guardado"] and a["Câmera da rua"]["guardado"] and not a["Sensor de porta"]["pode"], a)
v("guardar sem marcar", F("guarda", refs=[])[0] == 409 and cad()["fase"] == "achados"); s, r = F("guarda", refs=[a["Lâmpada nova"]["ref"], a["Interruptor novo"]["ref"]]); v("guarda e diz quem entrou", s == 200 and len(r["novos"]) == 2 and not cad()["ativo"], (r, cad()))
nv = next(x for x in le()["aparelhos"] if x["ref"] in r["novos"] and x["tipo"] == "lam"); v("novo fica por conferir", nv["pronto"] is False and ate(lambda: um("Lâmpada nova")["ligado"]))
s, r = F("configura", ref=nv["ref"], nome="Abajur", area="Sala", teclas={"20": {"nome": "", "area": "", "apelidos": "luz de canto"}}, pronto=True); y = um("Abajur"); v("da nome, comodo e apelido", s == 200 and y["pronto"] and y["area"] == "Sala" and y["teclas"][0]["nome"] == "Abajur" and y["teclas"][0]["apelidos"] == ["luz de canto"], (r, y))
s, r = pede(A, rota="/pc/casa"); v("e ja esta na Casa", any(x["nome"] == "Abajur" and x["area"] == "Sala" for x in r["itens"].values()))
# -- substituir
q = um("Quarto"); luz = q["teclas"][0]["id"]; s, r = F("comeca", codigo="certo123", lugar=q["ref"]); v("substituir: escolher", s == 200 and ate(lambda: cad().get("fase") == "achados" and cad()["lugar"] == q["ref"], 10), cad())
a = {x["nome"]: x for x in cad()["achados"]}; v("serve e nao serve", a["Lâmpada branca"]["motivo"] == "" and a["Câmera da rua"]["motivo"], a); v("escolher um que nao serve", F("escolhe", novo=a["Câmera da rua"]["ref"])[0] == 409)
s, r = F("escolhe", novo=a["Lâmpada branca"]["ref"]); v("confere", s == 200 and ate(lambda: cad()["troca"]["ligado"] and cad()["troca"]["mapa"]), cad()["troca"]); tr = cad()["troca"]; v("diz o que o novo nao tem", "cor" in tr["falta"] and tr["luzes"][0]["nome"] == "Quarto" and tr["teclas"] == ["20"], tr)
v("prova o novo", F("prova", dp="20", v=True)[0] == 200 and ate(lambda: ap("x", "id-lampada-bra")[1]["20"] is True)); s, r = F("troca", mapa=tr["mapa"]); v("trocar pede confirmacao", s == 409 and r["confirma"] is True and cad()["fase"] == "confere", r)
s, r = F("troca", mapa=tr["mapa"], certeza=True); v("troca", s == 200 and cad()["fase"] == "trocado" and um("Quarto")["trocado"] and um("Quarto")["ref"] == q["ref"] and um("Quarto")["teclas"][0]["id"] == luz, (r, um("Quarto")))
v("na tela de pronto nao prende os outros", F("comeca", B, codigo="certo123")[0] in (200, 409)); F("cancela", B); F("cancela"); s, r = F("desfaz", ref=q["ref"]); v("desfazer pede confirmacao", s == 409 and r["confirma"], r)
motor(faz="qr", codigo="certo123"); os.remove(M + "/escaneou"); s, r = F("desfaz", ref=q["ref"], certeza=True); motor(faz="cancela"); s2, r2 = F("desfaz", ref=q["ref"], certeza=True); v("desfaz, sem atropelar um cadastro", s == 409 and r.get("ocupado") == "caixinha" and s2 == 200 and not um("Quarto")["trocado"], (s, r, s2, r2))
# -- camera
cm = um("Câmera da rua")["ref"]; F("olha", ref=cm); v("olhar acorda a camera", ate(lambda: um("Câmera da rua")["ligado"] and um("Câmera da rua")["pontos"]), um("Câmera da rua"))
s, r = F("posicao", ref=cm, quer="guarda", v="3", nome="Jardim", apelidos="grama"); v("da nome a um numero da camera", s == 200 and any(p["nome"] == "Jardim" and p["n"] == "3" for p in um("Câmera da rua")["posicoes"]), (r, um("Câmera da rua")["posicoes"])); j = next(p for p in um("Câmera da rua")["posicoes"] if p["nome"] == "Jardim")["id"]
s, r = F("posicao", ref=cm, quer="guarda", v="3", nome="Outro"); v("numero repetido: motivo na hora", s == 409 and "já é" in r["erro"], r); s, r = F("posicao", ref=cm, quer="apaga", id=j); v("apagar pede confirmacao", s == 409 and r["confirma"])
s, r = F("posicao", ref=cm, quer="esquece", id=j, certeza=True); v("tira so da lista", s == 200 and ate(lambda: len(um("Câmera da rua")["posicoes"]) == 1)); v("gaveta torta", F("posicao", ref=cm, quer="x")[0] == 400 and F("posicao", ref=um("Quarto")["ref"], quer="salva")[0] == 409)
ap("resp", "id-camera-0001", m={"error": 0, "num": 1, "sum": 1, "mpId": "5"}); s, r = F("posicao", ref=cm, quer="salva", nome="Carro"); v("salva o lugar de agora", s == 200 and ate(lambda: any(p["nome"] == "Carro" for p in um("Câmera da rua")["posicoes"]), 14), (r, um("Câmera da rua")))
# -- tirar
r0 = um("Abajur")["ref"]; s, r = F("tira", ref=r0); v("tirar pede confirmacao", s == 409 and r["confirma"] and um("Abajur")); s, r = F("tira", ref=r0, certeza=True); v("tira", s == 200 and all(x["ref"] != r0 for x in le()["aparelhos"]), r); v("tirar de novo: motivo", F("tira", ref=r0, certeza=True)[0] == 409)
v("NENHUMA CHAVE saiu em resposta nenhuma", not any(K in x or "senhasecreta" in x or '"chave"' in x and "/pc" not in x and "codigo" not in x and json.loads(x).keys() - {"chave", "id", "nome", "versao"} for x in tudo), "chave!")
F("comeca", codigo="certo123"); m.kill(); m.wait(); v("motor caiu: diz, e o cadastro acaba", ate(lambda: not le()["ok"] and not cad()["ativo"] and "contato" in cad()["erro"] and all(x["fora"] for x in le()["aparelhos"])), cad()); v("pedido sem motor: motivo", F("olha", ref=q["ref"])[0] == 409)
print("erradas:", ruim, flush=True); os._exit(bool(ruim))
