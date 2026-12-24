"""Prova da Casa pelo motor: lista, comandos, nomes, quedas, app do PC, web, telinha e a espera da midia."""
import colorsys, json, os, re, shutil, socket, ssl, subprocess, sys, threading, time, urllib.error, urllib.request
C, T = sys.argv[1], "/tmp/casa-prova"; O = C + "/ct/opt"; ruim = 0
shutil.rmtree(T, ignore_errors=True)
for d in ("var/telinha", "run", "etc", "disp", "pc"): os.makedirs(f"{T}/{d}")
S = T + "/motor.sock"
os.environ.update(CX_VAR=T + "/var", DISP_SOQUETE=S, DISP_DADOS=T + "/disp", TUYA_CLIENTE="x", CAIXINHA_PC_PASTA=T + "/pc", CAIXINHA_MQTT="0", QUIRON_SOQUETE=T + "/q.sock", VOZ_URL="ws://127.0.0.1:9/", QUIRON_VOZ_AJUSTES=T + "/nada.sock")      # nunca o microfone de verdade
sys.path[:0] = [C + "/motor", O + "/caixinha-bt", O + "/multimidia", O + "/caixinha2"]
subprocess.run([sys.executable, "-B", C + "/motor/casa.py", T + "/disp/aparelhos.json"], check=True)
def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)
cl_matiz = lambda c: colorsys.rgb_to_hsv(*[int(c[i:i + 2], 16) for i in (1, 3, 5)])[0]
def ate(f, t=8):
    fim = time.time() + t
    while time.time() < fim:
        try:
            if f(): return True
        except (KeyError, TypeError, StopIteration, OSError): pass
        time.sleep(.05)
    return False
def liga_motor(): return subprocess.Popen([sys.executable, "-B", C + "/motor/falso.py"], stdout=open(T + "/motor.txt", "a"), stderr=subprocess.STDOUT)
def ap(o, a="id-interruptor-1", **k):
    with socket.create_connection(("127.0.0.1", 37700)) as c: c.sendall(json.dumps(dict(ap=a, o=o, **k)).encode()); return json.loads(c.recv(9999))
def motor(**k):
    with socket.socket(socket.AF_UNIX) as s:
        s.connect(S); f = s.makefile(); e = json.loads(f.readline())["estado"]
        if k: s.sendall((json.dumps(k) + "\n").encode()); time.sleep(.3)
        return e
m = liga_motor(); assert ate(lambda: len(motor()["meus"]) == 3 and sum(l["ligado"] for a in motor()["meus"] for l in a["luzes"]) >= 5, 15)
num = {l["nome"]: l["num"] for a in motor()["meus"] for l in a["luzes"]}; ref = {a["nome"]: a["ref"] for a in motor()["meus"]}
import casa_local as cl, casa_ha as ch, casa_pc
pares = {"light.lampada_cozinha": num["Cozinha"], "light.spot": num["Spot"], "light.quarto": num["Quarto"]}
json.dump({"luzes": pares}, open(cl.ARQ, "w"))
# -- lista e comandos
r = casa_pc.le(); i = r["itens"]; K, SP, Q = "light.lampada_cozinha", "light.spot", "light.quarto"
v("lista com os codigos de antes e os nomes do motor", r["fonte"] == "tuya" and r["ok"] and i[K]["nome"] == "Cozinha" and i[SP]["area"] == "Sala" and "light." + num["Corredor"] in i and len(i) == 6, i.keys())
v("aparelho morto aparece fora do ar", i["light." + num["Varanda"]]["fora"], i)
v("lampada diz o que sabe fazer", i[Q]["regula"] and i[Q]["quente"] and i[Q]["colorida"] and not i[K]["regula"], i[Q])
casa_pc.faz({"id": SP, "on": True}); v("mostra na hora", casa_pc.le()["itens"][SP]["on"]); v("acendeu so a tecla certa", ate(lambda: ap("x")[1]["2"] is True) and ap("x")[0][-1] == {"2": True}, ap("x"))
casa_pc.faz({"id": SP, "faz": "toca"}); v("tocar inverte", ate(lambda: ap("x")[1]["2"] is False))
casa_pc.faz({"id": Q, "brilho": 40}); L = "id-lampada-001"; v("brilho", ate(lambda: ap("x", L)[1]["22"] == 400 and ap("x", L)[1]["20"]) and ate(lambda: abs(casa_pc.le()["itens"][Q]["brilho"] - 40) <= 1), ap("x", L))
casa_pc.faz({"id": Q, "tom": .25}); v("tom", ate(lambda: ap("x", L)[1]["23"] == 250) and ate(lambda: abs(casa_pc.le()["itens"][Q]["tom"] - .25) < .02), ap("x", L))
casa_pc.faz({"id": Q, "cor": "#448aff"}); v("cor", ate(lambda: ap("x", L)[1]["21"] == "colour") and ate(lambda: casa_pc.le()["itens"][Q]["a"].get("rgb_color", [9, 0, 0])[2] == 255), ap("x", L))
casa_pc.faz({"id": Q, "cor": "#ffffff"}); v("branco vira luz branca", ate(lambda: ap("x", L)[1]["21"] == "white" and ap("x", L)[1]["23"] == 600) and ate(lambda: casa_pc.le()["itens"][Q]["cor"] == ""), ap("x", L))
for c, t in (("#ffd9a8", 150), ("#cfe3ff", 1000)):
    casa_pc.faz({"id": Q, "cor": c}); v("cor clara vira branco " + ("quente" if t < 500 else "frio"), ate(lambda: ap("x", L)[1]["21"] == "white" and ap("x", L)[1]["23"] == t), ap("x", L))
for c in ("#ff0000", "#00ff00", "#0000ff", "#ff5fb3"):
    casa_pc.faz({"id": Q, "cor": c}); h = cl_matiz(c); v("cor " + c + " vai e volta", ate(lambda: ap("x", L)[1]["21"] == "colour") and ate(lambda: casa_pc.le()["itens"][Q]["cor"] and min(abs(cl_matiz(casa_pc.le()["itens"][Q]["cor"]) - h), 1 - abs(cl_matiz(casa_pc.le()["itens"][Q]["cor"]) - h)) < .02), casa_pc.le()["itens"][Q]["cor"])
def recusa(d):
    try: casa_pc.faz(d); return ""
    except casa_pc.Falha as e: return str(e)
    except ValueError: return "invalido"
v("fora do ar: diz e nao manda", "não respondeu" in recusa({"id": "light." + num["Varanda"], "on": True}))
v("interruptor nao aceita brilho", "não faz isso" in recusa({"id": K, "brilho": 50})); v("pedido torto e recusado", recusa({"id": K, "on": "sim"}) == recusa({"id": K, "brilho": 900}) == "invalido")
v("aparelho que nao existe", "não está" in recusa({"id": "light.nada", "on": True}))
# -- mudou fora daqui
x = casa_pc.le()["v"]; t0 = time.time(); threading.Timer(.6, ap, ("mexe",), dict(m={"3": True})).start(); r = casa_pc.le(x, 10)
v("a espera responde na hora em que alguem mexe", r["v"] != x and time.time() - t0 < 3 and ate(lambda: casa_pc.le()["itens"]["light." + num["Corredor"]]["on"]))
motor(faz="configura", ref=ref["Interruptor"], teclas={"2": {"nome": "Balcão", "area": "Copa"}}); v("nome e comodo novos aparecem sozinhos, mesmo codigo", ate(lambda: (casa_pc.le()["itens"][SP]["nome"], casa_pc.le()["itens"][SP]["area"]) == ("Balcão", "Copa")))
motor(faz="configura", ref=ref["Interruptor"], teclas={"2": {"nome": "Spot"}})
# -- luz que nao obedece: volta ao real e avisa
avisos = []; l2 = cl.Local(lambda e: None, ao_falhar=avisos.append); ate(lambda: l2.ok and l2.estados[K]["state"] == "on"); manda = l2._ws
class Surdo:
    def sendall(s, b): pass
l2._ws = Surdo(); l2.servico("homeassistant/turn_off", {"entity_id": K}); antes = l2.estados[K]["state"]; time.sleep(3.6)
v("pedido que nao pegou: a tela volta ao real e avisa", antes == "off" and l2.estados[K]["state"] == "on" and avisos == ["Cozinha: não respondeu"], (antes, l2.estados[K]["state"], avisos)); l2._ws = manda
# -- widgets/casa.py, o que a tela usa
from widgets import casa as wc
w = wc.Casa(lambda: None); v("a tela le do motor, sem Home Assistant", ate(lambda: w.tudo()[K]["nome"] == "Cozinha") and w.tudo()[K]["estado"] == "Acesa" and set(w.tudo()) == set(i), w.tudo().get(K))
w.toca(K); v("toque na tela apaga", ate(lambda: ap("x")[1]["1"] is False)); w.liga(K, True); v("alarme e voz acendem", ate(lambda: ap("x")[1]["1"] is True)); casa_pc.faz({"id": Q, "brilho": 30}); v("brilho no modo cor mantem a cor", ate(lambda: ap("x", L)[1]["24"][8:] == "012c") and ap("x", L)[1]["21"] == "colour", ap("x", L)); w.cor(Q, "#ffffff"); ate(lambda: ap("x", L)[1]["21"] == "white"); w.brilho(Q, 70); v("brilho pela tela", ate(lambda: ap("x", L)[1]["22"] == 700))
v("motivo volta para a tela avisar", "não respondeu" in (w.toca("light." + num["Varanda"]) or ""))
# -- app do PC, por HTTPS de verdade
import pc
class Cx:
    p = None
    info = lambda s: {"id": "t", "nome": "Teste", "versao": "0"}; estado = lambda s: {}; capa = lambda s: b""; comando = lambda s, *a: None; acao = lambda s, *a: True; tem_pin = lambda s: False
    def pin(s, p): s.p = p or s.p
os.makedirs(T + "/etc", exist_ok=True); open(T + "/etc/ha.env", "w").write("HA_URL=http://127.0.0.1:9\nHA_TOKEN=segredo-de-mentira\n")
cx = Cx(); pc.inicia(cx, 37098); ctx = ssl._create_unverified_context(); chave = ""
def pede(met, rota, d=None, porta="https://127.0.0.1:37098", cab=None):
    q = urllib.request.Request(porta + rota, d if isinstance(d, bytes) else json.dumps(d).encode() if d is not None else None, cab or {"Authorization": "Bearer " + chave}, method=met)
    try:
        with urllib.request.urlopen(q, timeout=30, context=ctx if porta.startswith("https") else None) as f: b = f.read(); s = f.status
    except urllib.error.HTTPError as e: b, s = e.read(), e.code
    try: return s, json.loads(b)
    except ValueError: return s, b.decode()
v("sem parear nao ve nem manda", pede("GET", "/pc/casa")[0] == 401 and pede("POST", "/pc/casa", {"id": K, "on": False})[0] == 401)
pede("POST", "/pc/codigo", {"nome": "PC"}); chave = pede("POST", "/pc/parear", {"codigo": cx.p["codigo"], "nome": "PC"})[1]["chave"]
s, c = pede("GET", "/pc/conexoes"); v("o PC nao recebe token nem endereco do Home Assistant", c["casa"] == "caixinha" and c["ha"] is None and "segredo" not in json.dumps(c), c)
s, r = pede("GET", "/pc/casa"); v("PC lista", s == 200 and r["itens"][K]["nome"] == "Cozinha"); s, r = pede("POST", "/pc/casa", {"id": SP, "on": True}); v("PC comanda", s == 200 and ate(lambda: ap("x")[1]["2"] is True), r)
s, r = pede("POST", "/pc/casa", {"id": "light." + num["Varanda"], "on": True}); v("PC recebe o motivo", s == 409 and "não respondeu" in r["erro"], r)
# Quiron de mentira para a conversa
def quiron():
    p = socket.socket(socket.AF_UNIX); p.bind(T + "/q.sock"); p.listen(4)
    while True:
        k = p.accept()[0]; q = json.loads(k.makefile().readline()); k.sendall((json.dumps({"estado": {"pedidos": [{"marca": q["marca"], "fase": "pronto", "resposta": f"{q['origem']}:{q['ensaio']}:{q['texto']}"}]}}) + "\n").encode()); k.close()
threading.Thread(target=quiron, daemon=True).start(); time.sleep(.2)
v("conversa escrita vai ao Quiron", pede("POST", "/pc/conversa", {"texto": "acende a cozinha"})[1].get("texto") == "app:False:acende a cozinha")
sys.path.append(O + "/quiron"); import wyoming; wyoming.transcreve = lambda b: "oi" if len(b) == 32000 else ""; wyoming.fala = lambda t: (22050, b"\0\0" * 100, 0)
s, r = pede("PUT", "/pc/fala", b"\1\0" * 16000); v("fala do PC volta com texto e som", s == 200 and r["ouvi"] == "oi" and r["som"], r); v("fala vazia diz o que houve", pede("PUT", "/pc/fala", b"\0\0")[0] == 409)
# -- web (8095) e telinha (8096), no servidor de verdade, sem subir o servico
import caixinha_bt as bt
from http.server import ThreadingHTTPServer
for p, cl_ in ((37095, bt.Api), (37096, bt.ApiHA)): threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", p), cl_).serve_forever, daemon=True).start()
W, TL = "http://127.0.0.1:37095", "http://127.0.0.1:37096"
v("web lista e comanda", pede("GET", "/casa", porta=W)[1]["itens"][SP]["on"] and pede("POST", "/casa", {"id": SP, "on": False}, W)[0] == 200 and ate(lambda: ap("x")[1]["2"] is False))
tpl = {"template": "{% set ns = 1 %}{% for e in ['light.spot','light.sumiu'] %}{% endfor %}"}
v("telinha sem chave criada: porta nao existe", pede("POST", "/api/template", tpl, TL)[0] == 404)
open(T + "/var/telinha/casa.chave", "w").write("k" * 32); A = {"Authorization": "Bearer " + "k" * 32}
v("telinha com chave errada: recusa", pede("POST", "/api/template", tpl, TL, {"Authorization": "Bearer x"})[0] == 401)
s, r = pede("POST", "/api/template", tpl, TL, A); v("telinha le os botoes", s == 200 and r[0]["n"] == "Spot" and r[0]["s"] == "off" and r[1]["s"] == "unavailable", r)
s, r = pede("POST", "/api/template", {"template": "{% set q = 'cozi' | slugify %}"}, TL, A); v("telinha busca", s == 200 and r == f"{K}\tCozinha\ton\n", r)
s, _ = pede("POST", "/api/services/homeassistant/toggle", {"entity_id": SP}, TL, A); v("telinha comanda", s == 200 and ate(lambda: ap("x")[1]["2"] is True)); v("telinha nao alcanca outro servico", pede("POST", "/api/services/hassio/host_reboot", {}, TL, A)[0] == 400)
# -- o nome e um so: mudou em qualquer lugar, muda no motor e em todos
nm = lambda: {l["num"]: (a["nome"], l["nome"]) for a in motor()["meus"] for l in a["luzes"]}; n = lambda e: casa_pc.le()["itens"][e]["nome"]
s, r = pede("POST", "/pc/casa", {"id": SP, "nome": "  Balcão   novo "}); v("nome pelo PC grava no motor", s == 200 and nm()[num["Spot"]] == ("Interruptor", "Balcão novo") and nm()[num["Cozinha"]][1] == "Cozinha", (s, r, nm()))
v("e ja esta na web e na tela", pede("GET", "/casa", porta=W)[1]["itens"][SP]["nome"] == "Balcão novo" and ate(lambda: w.tudo()[SP]["nome"] == "Balcão novo"))
s, r = pede("POST", "/pc/casa", {"id": Q, "nome": "Quarto do fundo"}); v("lampada troca o nome do aparelho tambem", s == 200 and nm()[num["Quarto"]] == ("Quarto do fundo",) * 2, nm())
v("nome pela tela chega ao PC", w.renomeia(SP, "Spot") == "" and ate(lambda: n(SP) == "Spot") and nm()[num["Spot"]][1] == "Spot"); w.renomeia(Q, "Quarto"); ate(lambda: n(Q) == "Quarto")
v("app antigo do PC (/pc/nome) tambem grava no motor", pede("POST", "/pc/nome", {"id": SP, "nome": "Bancada"})[0] == 200 and nm()[num["Spot"]][1] == "Bancada"); pede("POST", "/casa", {"id": SP, "nome": "Spot"}, W); v("a porta da web tambem", nm()[num["Spot"]][1] == "Spot")
tn = lambda e, x: pede("POST", "/api/services/casa/nome", {"entity_id": e, "nome": x}, TL, A)
v("nome pela telinha grava no motor", tn(SP, "Balcão")[0] == 200 and nm()[num["Spot"]][1] == "Balcão"); v("telinha recebe o motivo", tn(SP, " ") == (409, {"erro": "Escreva um nome"}), tn(SP, " ")); tn(SP, "Spot")
v("nome vazio, de fabrica ou de aparelho que nao ha: diz o motivo", [recusa({"id": SP, "nome": x}) for x in (" ", "Tecla 2")] == ["Escreva um nome", "Escolha outro nome"] and "não está" in recusa({"id": "light.nada", "nome": "x"}))
v("renomear nao aciona nada", ap("x")[1]["1"] is True and json.load(open(T + "/disp/aparelhos.json")))
s, r = pede("POST", "/pc/voz", {"k": "mudo", "v": True}); v("mudo sem confirmacao: o PC fica sabendo", s == 409 and "pode estar ligado" in r["erro"], (s, r)); v("voz fora do ar: tudo vazio", set(pede("GET", "/pc/voz")[1].values()) == {None})
v("pareamento com o Home Assistant nao existe mais", pede("POST", "/ha/codigo", {}, TL)[0] == 404 and pede("POST", "/ha/configurar", {"codigo": "1"}, TL)[0] == 404 and pede("GET", "/ha/info", porta=TL)[0] == 200)
# -- midia: quem desistiu nao leva o comando embora
k = socket.create_connection(("127.0.0.1", 37095)); k.sendall(b"GET /midia?espera=20 HTTP/1.0\r\nHost: localhost\r\n\r\n"); time.sleep(.4); k.close(); time.sleep(.2)
with bt.midia_cond: bt.midia_fila.append("Next"); bt.midia_cond.notify_all()
time.sleep(.3); v("comando de midia sobrevive a quem desistiu", pede("GET", "/midia?espera=1", porta=W)[1] == {"comandos": ["Next"]}); v("e sai uma vez so", pede("GET", "/midia?espera=0", porta=W)[1] == {"comandos": []})
# -- motor cai e volta
m.kill(); m.wait(); v("motor caiu: tudo fora do ar, sem fingir", ate(lambda: not casa_pc.le()["ok"] and all(x["fora"] for x in casa_pc.le()["itens"].values())) and casa_pc.le()["erro"])
v("e o pedido diz o motivo", bool(recusa({"id": K, "on": True}))); v("sem o motor, o nome nao muda e diz", "não está respondendo" in recusa({"id": SP, "nome": "Outro"}) and n(SP) == "Spot"); m = liga_motor(); v("motor voltou: volta sozinho", ate(lambda: casa_pc.le()["ok"] and not casa_pc.le()["itens"][K]["fora"], 25))
m.kill(); print("erradas:", ruim, flush=True); os._exit(bool(ruim))
