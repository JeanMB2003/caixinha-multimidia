"""PC com acesso so a Casa e as cameras: todas as rotas de hoje, corpo a mais em /pc/casa, codigo na tela, PC antigo e volta de versao.
Servidor de verdade; motor, aparelhos e pasta de mentira. So a Casa chega ao codigo das rotas: o resto e contado e nao faz nada.
Com antes_pc.py (o pc.py de antes) ao lado de ct/, prova tambem que a versao antiga recusa a chave limitada."""
import hashlib, http.client, importlib.util, json, os, re, shutil, socket, ssl, subprocess, sys, threading, time
C, T = sys.argv[1], "/tmp/casa-prova"; O, ruim = C + "/ct/opt", 0
shutil.rmtree(T, ignore_errors=True)
for d in ("var/telinha", "run", "etc", "disp", "pc"): os.makedirs(f"{T}/{d}")
S, ARQ = T + "/motor.sock", T + "/pc/aparelhos.json"
os.environ.update(CX_VAR=T + "/var", DISP_SOQUETE=S, DISP_DADOS=T + "/disp", TUYA_CLIENTE="x", CAIXINHA_PC_PASTA=T + "/pc", QUIRON_SOQUETE=T + "/q.sock", VOZ_URL="ws://127.0.0.1:9/", QUIRON_VOZ_AJUSTES=T + "/nada.sock")
sys.path[:0] = [C + "/motor", O + "/caixinha-bt", O + "/multimidia"]
subprocess.run([sys.executable, "-B", C + "/motor/casa.py", T + "/disp/aparelhos.json"], check=True)
VELHO = "chave-de-antes"; rs = lambda c: hashlib.sha256(c.encode()).hexdigest()      # noqa: E731
json.dump({rs(VELHO): {"nome": "PC antigo", "desde": 1}}, open(ARQ, "w"))
open(T + "/etc/frigate.env", "w").write("FRIGATE_URL=http://frigate.teste:5000\n")


def v(n, ok, x=""):
    global ruim
    ruim += not ok; print("ok    " if ok else "FALHOU", n, "" if ok else x, flush=True)


def ate(f, s=8):
    fim = time.time() + s
    while time.time() < fim:
        try:
            if f(): return True
        except Exception: pass
        time.sleep(.05)
    return False


m = subprocess.Popen([sys.executable, "-B", C + "/motor/falso.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
import casa_pc, conexoes_dados, pc, pc_mais, tela_pc
conexoes_dados.PCS = ARQ
feitos, pins = [], []


class Cx:
    def info(s): return {"id": "t", "nome": "Teste", "versao": "0"}
    def estado(s): return {"tocando": {"titulo": "segredo"}, "pareados": [1], "agora": 1}
    def capa(s): feitos.append("capa"); return b"x"
    def comando(s, *a): feitos.append(("comando", a))
    def acao(s, *a): feitos.append(("acao", a)); return True
    def tem_pin(s): return bool(pins and pins[-1])
    def pin(s, p): pins.append(p)


# fora da Casa ninguem chega a fazer nada: so se conta quem chegou
def conta(nome, antes):
    def f(self, h, rota, x):
        feitos.append((nome, rota))
        return antes(self, h, rota, x) if rota == "/pc/casa" else h._resp(200, {"chegou": rota})
    return f


pc_mais.Mais.get, pc_mais.Mais.post = conta("get", pc_mais.Mais.get), conta("post", pc_mais.Mais.post)
pc_mais.sobe = lambda h, *a: (feitos.append("sobe"), h._resp(200, {}))
pc_mais.ssh_pc.vigia = lambda: None
for n in ("mostra", "recebe"): setattr(tela_pc, n, lambda h, n=n: (feitos.append(n), h._resp(200, {"chegou": n})))


def pede(porta, met, rota, chave="", d=None, cru=None, cab=None):
    c = http.client.HTTPSConnection("127.0.0.1", porta, timeout=12, context=ssl._create_unverified_context())
    try:
        c.request(met, rota, cru if cru is not None else json.dumps(d) if d is not None else None, {**({"Authorization": "Bearer " + chave} if chave else {}), **(cab or {})})
        r = c.getresponse(); b = r.read()
        try: return r.status, json.loads(b)
        except ValueError: return r.status, b
    finally: c.close()


srv = pc.inicia(Cx(), 37098); P = 37098
def codigo(**k):
    srv_par["pedido"] = 0; s, r = pede(P, "POST", "/pc/codigo", d={"nome": "Sala", **k}); return pins[-1] if s == 200 else (s, r)
srv_par = next(c.cell_contents for c in srv.RequestHandlerClass.do_GET.__closure__ if isinstance(c.cell_contents, pc.Conector)).par

# -- parear
v("modo desconhecido: 400", all(pede(P, "POST", r, d={"nome": "x", "codigo": "1", "modo": x})[0] == 400 for r in ("/pc/codigo", "/pc/parear") for x in ("tudo", "", None, 1, ["casa"], "Casa")) and not pins)
p = codigo(modo="casa"); v("a tela sabe que e so a Casa", p.get("modo") == "casa", p)
s, r = pede(P, "POST", "/pc/parear", d={"codigo": p["codigo"], "nome": "Sala"}); v("codigo so da Casa nao da acesso inteiro", s == 403 and "chave" not in r, r)
s, r = pede(P, "POST", "/pc/parear", d={"codigo": p["codigo"], "nome": "Sala", "modo": "casa"}); v("pareia so a Casa", s == 200 and r["modo"] == "casa" and r["id"] == "t", r); K = r["chave"]
v("codigo usado morre", pede(P, "POST", "/pc/parear", d={"codigo": p["codigo"], "nome": "x"})[0] == 403)
p = codigo(); v("codigo de sempre: sem modo na tela", "modo" not in p, p); s, r = pede(P, "POST", "/pc/parear", d={"codigo": p["codigo"], "nome": "Sala 2", "modo": "casa"}); v("codigo de sempre tambem da o limitado", s == 200 and r["modo"] == "casa"); K2 = r["chave"]
p = codigo(); s, r = pede(P, "POST", "/pc/parear", d={"codigo": p["codigo"], "nome": "Inteiro"}); v("sem modo: inteiro, resposta de sempre", s == 200 and "modo" not in r, r); N = r["chave"]
g = json.load(open(ARQ)); v("guardado sem a chave, e marcado", K not in str(g) and "casa:" + rs(K) in g and rs(K) not in g and rs(N) in g and rs(VELHO) in g, list(g))

# -- todas as rotas de hoje
rotas = sorted(set(re.findall(r"/pc/[a-z0-9-]+(?:/[a-z0-9-]+)*", "".join(open(f"{O}/caixinha-bt/{f}.py", encoding="utf8").read() for f in ("pc", "pc_mais", "tela_pc", "casa_pc", "aparelhos_pc", "arquivos_pc", "papel_pc", "sistema_pc", "ftp_pc", "ssh_pc", "ajustes_pc")))))
rotas += ["/pc/casa/", "/pc/Casa", "/pc//casa", "/pc/casa/../links", "/pc/%63asa", "/pc/nada", "/"]
LIVRE = {"/pc/info", "/pc/codigo", "/pc/parear"}; v("achou as rotas", len(rotas) > 35 and {"/pc/links", "/pc/entrada", "/pc/tela", "/pc/aparelhos", "/pc/ssh"} <= set(rotas), rotas)
del feitos[:]; erra = []
for r in rotas:
    if r not in LIVRE:
        for met in ("GET", "POST", "PUT"):
            if met == "PUT" or (met, r) not in pc.PODE:
                s, x = pede(P, met, r + "?p=/x", K, cru=b"{}")
                if s != 403 or x != pc.NAO_PODE[1]: erra.append((met, r, s))
v(f"so a Casa passa ({len(rotas)} rotas, 3 jeitos)", not erra, erra); v("e nada foi feito", not feitos, feitos)
for met in ("DELETE", "PATCH", "HEAD", "OPTIONS"): v(met + " nao existe", pede(P, met, "/pc/casa", K)[0] == 501)
s, x = pede(P, "PUT", "/pc/arquivo?p=/x", K, cru=b"", cab={"Content-Length": "999999999"}); v("arquivo enorme: recusa sem ler", s == 403, x)

# -- o que pode
s, e = pede(P, "GET", "/pc/estado", K); v("estado: so o modo, a hora e a marca", s == 200 and set(e) == {"modo", "agora", "conexoes"} and e["modo"] == "casa", e)
s, x = pede(P, "GET", "/pc/conexoes", K); v("endereco do Frigate", s == 200 and x["frigate"] == "http://frigate.teste:5000", x)
le = lambda: pede(P, "GET", "/pc/casa", K)[1]      # noqa: E731
v("le a Casa", ate(lambda: any(not i["fora"] for i in le()["itens"].values()), 15), le()); c = le()
i = next(i for i in c["itens"].values() if i["colorida"] and not i["fora"]); faz = lambda k=K, **d: pede(P, "POST", "/pc/casa", k, d=d); it = lambda: le()["itens"][i["id"]]      # noqa: E731
v("liga e desliga", faz(id=i["id"], on=True)[0] == 200 and ate(lambda: it()["on"]) and faz(id=i["id"], faz="toca")[0] == 200 and ate(lambda: not it()["on"]))
v("brilho e cor", faz(id=i["id"], brilho=40)[0] == 200 and ate(lambda: abs(it()["brilho"] - 40) < 3) and faz(id=i["id"], cor="#ff0000")[0] == 200 and ate(lambda: it()["cor"]))
# camera e cortina: o pedido chega inteiro a casa_pc, sem camera nem motor de verdade
class Finge:
    pedidos = []
    def camera(s, e, d): s.pedidos.append((e, d)); return ""
    def cortina(s, e, q, certeza=False): s.pedidos.append((e, q, certeza)); return casa_pc.cl.CONFIRME if q != "para" and certeza is not True else ""
real, casa_pc._casa = casa_pc._casa, lambda: Finge
Finge.camera, Finge.cortina = (lambda e, d, f=Finge.camera: f(Finge, e, d)), (lambda e, q, z=False, f=Finge.cortina: f(Finge, e, q, z))
v("controles da camera", all(faz(id="camera.r1", **d)[0] == 200 for d in ({"olha": True}, {"gira": "1"}, {"gira": ""}, {"posicao": "p1"}, {"dp": "138", "v": True})) and len(Finge.pedidos) == 5)
s, x = faz(id="cover.r2", faz="abre"); v("portao sem certeza: 409 e confirma", s == 409 and x.get("confirma") is True, x)
v("parar direto, e abrir com certeza", faz(id="cover.r2", faz="para")[0] == 200 and faz(id="cover.r2", faz="abre", certeza=True)[0] == 200)
casa_pc._casa = real; nome = it()["nome"]; del feitos[:]
v("trocar o nome: 403, mesmo junto de outra coisa", all(faz(**d)[0] == 403 for d in ({"id": i["id"], "nome": "Hacker"}, {"id": i["id"], "on": True, "nome": "Hacker"}, {"id": "camera.r1", "gira": "1", "nome": None}, {"id": i["id"], "novidade": 1})) and not feitos and it()["nome"] == nome)

# -- quem ja tinha acesso inteiro
del feitos[:]
for k, n in ((VELHO, "PC antigo"), (N, "PC novo inteiro")):
    s, e = pede(P, "GET", "/pc/estado", k); v(n + ": estado de sempre", s == 200 and "tocando" in e and "modo" not in e, e)
    v(n + ": o resto continua", pede(P, "GET", "/pc/links", k)[1] == {"chegou": "/pc/links"} and pede(P, "GET", "/pc/tela", k)[1] == {"chegou": "mostra"} and pede(P, "POST", "/pc/entrada", k, d={})[1] == {"chegou": "recebe"}
      and pede(P, "POST", "/pc/comando", k, d={"comando": "volume", "valor": 1})[0] == 200 and pede(P, "PUT", "/pc/arquivo?p=/x", k, cru=b"a")[0] == 200 and pede(P, "POST", "/pc/aparelhos", k, d={})[1] == {"chegou": "/pc/aparelhos"})
v("sem chave e chave errada: 401", all(pede(P, "GET", r, k)[0] == 401 for r in ("/pc/casa", "/pc/links") for k in ("", "x", "casa:" + rs(K), rs(K))))

# -- a lista na tela, sair e voltar de versao
v("a tela mostra quem e so da Casa", {n for _h, n, *_ in conexoes_dados.pcs()} == {"PC antigo", "Inteiro", "Sala (só Casa)", "Sala 2 (só Casa)"}, conexoes_dados.pcs())
v("e quem esta ligado", os.path.exists(T + "/run/pc-" + ("casa:" + rs(K))[:16]) and next(x for x in conexoes_dados.pcs() if x[1] == "Sala (só Casa)")[3])
if os.path.exists(C + "/antes_pc.py"):
    sp = importlib.util.spec_from_file_location("antes_pc", C + "/antes_pc.py"); a = importlib.util.module_from_spec(sp); sp.loader.exec_module(a); a.inicia(Cx(), 37099)
    v("versao de antes: recusa a limitada em tudo", all(pede(37099, "GET", r, K)[0] == 401 for r in ("/pc/estado", "/pc/casa", "/pc/links", "/pc/tela")) and pede(37099, "POST", "/pc/comando", K, d={"comando": "volume"})[0] == 401)
    srv_a = pede(37099, "GET", "/pc/estado", VELHO)[0]; pede(37099, "POST", "/pc/sair", N, d={}); g = json.load(open(ARQ)); v("e atende os outros, sem perder a marca de ninguem", srv_a == 200 and "casa:" + rs(K) in g and rs(K) not in g and rs(N) not in g, list(g))
else: print("pulado  volta de versao: falta antes_pc.py")
conexoes_dados.tira_pc("casa:" + rs(K2)); time.sleep(.05); v("tirar pela tela vale na hora", pede(P, "GET", "/pc/casa", K2)[0] == 401)
v("sair", pede(P, "POST", "/pc/sair", K, d={})[0] == 200 and pede(P, "GET", "/pc/casa", K)[0] == 401 and pede(P, "GET", "/pc/estado", VELHO)[0] == 200)
print("erradas:", ruim, flush=True); m.kill(); os._exit(bool(ruim))
