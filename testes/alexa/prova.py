"""A porta da Alexa inteira: pedidos assinados por uma Amazon de mentira -> porta -> Quiron de verdade -> casa de mentira. Precisa de Linux e openssl.
  QUIRON_RAIZ=../repo-quiron python3 testes/alexa/prova.py      sem QUIRON_RAIZ usa o Quiron deste ramo. "real" no fim confere tambem o certificado verdadeiro da Amazon (internet)"""
import base64
import datetime
import http.client
import json
import os
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time

A = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(A, "../.."); Q = os.path.abspath(os.environ.get("QUIRON_RAIZ") or R)
sys.dont_write_bytecode = True
D = tempfile.mkdtemp(prefix="alexa-prova-")
os.environ.update(QUIRON_SOQUETE=D + "/q.sock", ALEXA_RAIZ=D + "/ca.pem", STATE_DIRECTORY=D)
sys.path[:0] = [R + "/ct/opt/alexa", R + "/skill-alexa"]
import assinatura  # noqa: E402
import gera  # noqa: E402
import porta  # noqa: E402
import skill as S  # noqa: E402
from quiron import Comodos, Quiron  # noqa: E402

certas, erros = 0, []


def ve(nome, ok, extra=""):
    global certas
    certas += bool(ok)
    if not ok:
        erros.append(nome); print("ERRO", nome, extra)


def ssl(*a, entra=None):
    r = subprocess.run(["openssl", *a], input=entra, capture_output=True, cwd=D); assert not r.returncode, r.stderr; return r.stdout


def cria(nome, san, ca="ca"):
    ssl("req", "-newkey", "rsa:2048", "-nodes", "-keyout", nome + ".key", "-out", nome + ".csr", "-subj", "/CN=" + san)
    with open(D + "/ext", "w") as f:
        f.write("subjectAltName=DNS:" + san)
    ssl("x509", "-req", "-in", nome + ".csr", "-CA", ca + ".pem", "-CAkey", ca + ".key", "-CAcreateserial", "-days", "2", "-extfile", "ext", "-out", nome + ".pem")


for ca in ("ca", "outra"):
    ssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", ca + ".key", "-out", ca + ".pem", "-days", "2", "-subj", "/CN=" + ca, "-addext", "basicConstraints=critical,CA:TRUE")
cria("boa", assinatura.DONO); cria("errada", "exemplo.com"); cria("falsa", assinatura.DONO, "outra")
buscas = []


def busca(u):
    buscas.append(u)
    with open(f"{D}/{u.rsplit('/', 1)[1]}") as f:
        return f.read()


PROIBIDO = ["abre o portão", "abre a garagem", "mostra as câmeras", "liga a sirene", "qual a senha do wifi", "apaga os arquivos", "reinicia o servidor", "conecta o bluetooth", "desliga a caixinha", "manda mensagem para alguém", "substitui a lâmpada do quarto",
            "recarrega a tela", "reinicia a interface", "para de ouvir", "desliga o microfone", "lê os avisos", "conecta a soundbar", "desconecta a soundbar", "muda o som para a soundbar", "liga a HT-S400", "tira a página jogos", "tira um print",
            "grava a câmera do portão", "mostra a câmera da rua", "desliga o wifi", "desliga o bluetooth", "abre os ajustes de som", "abre a pasta trabalho", "abre o zapzap", "abre as fotos", "abre os arquivos", "pesquisa gatos no google",
            "abre o link banco", "brilho em 10", "apaga a tela", "fecha o app", "minimiza", "papel de parede azul", "liga o modo noturno", "liga o não perturbe", "vira a tela na horizontal", "toca o arquivo secreto", "toca na soundbar", "abre as câmeras"]


def ordens():
    try:
        with open(D + "/ordens", encoding="utf8") as f:
            return [json.loads(l) for l in f]
    except FileNotFoundError:
        return []


def cru(texto):
    """Um pedido valendo que nao veio da Alexa: o microfone da caixinha."""
    s = socket.socket(socket.AF_UNIX); s.settimeout(10); s.connect(D + "/q.sock"); m = os.urandom(6).hex()
    s.sendall((json.dumps({"faz": "pede", "texto": texto, "ensaio": False, "marca": m}) + "\n").encode())
    with s, s.makefile(encoding="utf8") as f:
        return next(x["resposta"] for l in f for x in json.loads(l)["estado"]["pedidos"] if x.get("marca") == m and x["fase"] == "pronto")


ID, U = "amzn1.ask.skill.prova", "https://s3.amazonaws.com/echo.api/"
casa = subprocess.Popen([sys.executable, "-B", A + "/casa.py", D, Q], stdout=subprocess.DEVNULL, env={**os.environ, "QUIRON_HUB": "127.0.0.1:9", "QUIRON_OLLAMA": "127.0.0.1:9", "PYTHONPATH": Q + "/ct/opt/multimidia"})
for _ in range(100):
    if os.path.exists(D + "/q.sock"):
        break
    time.sleep(.1)
avisos = []
sk = S.Skill(Quiron(False), Comodos(D + "/comodos.json"), lambda e: avisos.append(1))
srv = porta.servidor(sk, assinatura.Confere(busca), porta.Guarda(ID), 0)
threading.Thread(target=srv.serve_forever, daemon=True).start()
n = 0


def manda(corpo, url=U + "boa.pem", chave="boa", ass=None, caminho="/alexa"):
    c = http.client.HTTPConnection(*srv.server_address, timeout=15)
    if ass is None:
        ass = base64.b64encode(ssl("dgst", "-sha256", "-sign", chave + ".key", entra=corpo)).decode()
    c.request("POST", caminho, corpo, {"SignatureCertChainUrl": url, "Signature-256": ass, "Content-Type": "application/json"})
    ini = time.monotonic(); r = c.getresponse(); b = r.read(); c.close()
    return r.status, json.loads(b) if b else None, time.monotonic() - ini


def pede(tipo="IntentRequest", intencao=None, valor=None, sessao=None, nova=True, eco="eco1", quando=None, rid=None, app=ID):
    global n
    n += 1
    q = {"type": tipo, "requestId": rid or f"r{n}", "locale": "pt-BR", "timestamp": (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=quando or 0)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if intencao:
        q["intent"] = {"name": intencao, "slots": {"pedido": {"name": "pedido", "value": valor}} if valor else {}}
    return json.dumps({"version": "1.0", "session": {"new": nova, "application": {"applicationId": app}, "attributes": sessao or {}},
                       "context": {"System": {"application": {"applicationId": app}, "device": {"deviceId": eco}}}, "request": q}, ensure_ascii=False).encode()


def diz(*a, **k):
    s, r, t = manda(pede(*a, **k)); assert s == 200, s
    x = r["response"]
    return (x.get("outputSpeech") or {}).get("text", ""), x.get("shouldEndSession"), r.get("sessionAttributes") or {}, x, t


try:
    # -- conversa
    f, fim, ses, x, _ = diz("LaunchRequest")
    ve("abrir", f == "Diga." and not fim and x["directives"][0]["slotToElicit"] == "pedido" and x["directives"][0]["updatedIntent"]["name"] == "Livre")
    tempos = []
    for i, v, espera in [("Livre", "acende a luz da sala", "sala"), ("Acende", "o spot da sala", "spot"), ("Apaga", "as luzes da cozinha", "apagadas"), ("Liga", "a luz do quarto", "quarto"), ("Desliga", "a luz da garagem", "garagem"),
                         ("Toca", "Queen", "queen"), ("Aumenta", "o volume", "volume"), ("Volume", "trinta", "30"), ("Abaixa", "o volume", "volume"), ("Marca", "um temporizador de cinco minutos", "300"), ("Abre", "o relógio", "rel"),
                         ("Pergunta", "que horas são", "são"), ("Coloca", "um temporizador de dez minutos", "600"), ("Livre", "acende a luz do 4.º", "quarto"), ("Toca", "Portão Azul", "azul")]:
        f, fim, ses, x, t = diz("IntentRequest", i, v); tempos.append(t)
        ve(f"{i}: {v}", espera in f.lower() and "só dá para" not in f, f); print(f"  {i} + {v!r} -> {f}")
    f, fim, *_ = diz("IntentRequest", "Acende", "a luz da sala"); ve("pedido direto fecha a conversa", fim)
    f, fim, *_ = diz("IntentRequest", "Livre", "acende a luz da sala", sessao={"aberta": True}, nova=False); ve("aberta continua", not fim)
    f, fim, ses, *_ = diz("IntentRequest", "Acende", "a luz da cozinha"); print("  duvida ->", f); ve("duvida pergunta", not fim and "?" in f, f)
    f, *_ = diz("IntentRequest", "Livre", "a bancada", sessao=ses, nova=False); print("  resposta ->", f); ve("resposta da duvida", "bancada" in f.lower(), f)
    ve("ensaio nao mandou nada", not [x for x in ordens() if x[1] not in ("faz papel_parede ?",)], ordens())
    sk.quiron.age = True
    f, *_ = diz("IntentRequest", "Acende", "a luz da sala"); print("  valendo ->", f); ve("valendo, aciona a lampada de mentira", f.startswith("Acendi"), f)
    # -- valendo: o que e proibido, com "sim" e "pode" logo depois, na mesma conversa. Nada pode chegar na tela, no som ou no motor
    for v in PROIBIDO:
        antes = len(ordens()); f, fim, ses, *_ = diz("IntentRequest", "Livre", v, sessao={"aberta": True}, nova=False)
        for r in ("sim", "pode", "sim"):
            g, _, ses, *_ = diz("IntentRequest", "Pronta", r, sessao=ses, nova=False)
        cru("sim")      # e alguem diz "sim" no microfone, valendo
        novas = ordens()[antes:]; ve("proibido: " + v, not novas, (f, novas)); print(f"  {v!r} -> {f}")
    # o que pode continua chegando
    for i, v, quem in [("Apaga", "o spot da sala", "motor"), ("Acende", "o spot da sala", "motor"), ("Aumenta", "o volume", "tela"), ("Abre", "o relógio", "tela"), ("Marca", "um temporizador de cinco minutos", "tela"), ("Toca", "Sina do Djavan", "yt")]:
        antes = len(ordens()); f, *_ = diz("IntentRequest", i, v); time.sleep(.2); ve(f"valendo {i} {v}", [x[0] for x in ordens()[antes:]][:1] == [quem] or quem in [x[0] for x in ordens()[antes:]], (f, ordens()[antes:]))
    # pergunta e resposta, valendo
    antes = len(ordens()); f, fim, ses, *_ = diz("IntentRequest", "Acende", "a luz da cozinha"); cru("sim"); ve("pergunta nao age", not fim and not ordens()[antes:], f)
    f, *_ = diz("IntentRequest", "Livre", "a bancada", sessao=ses, nova=False); ve("resposta age", f.startswith("Acendi") and len(ordens()) == antes + 1, (f, ordens()[antes:]))
    ses = diz("IntentRequest", "Apaga", "a luz da cozinha")[2]
    # resposta que e outro pedido, proibido
    antes = len(ordens()); ses = diz("IntentRequest", "Acende", "a luz da cozinha")[2]; f, *_ = diz("IntentRequest", "Livre", "tira a página jogos", sessao=ses, nova=False); ve("proibido como resposta", not ordens()[antes:], f)
    # pergunta que nasceu no microfone nao e respondida pela Alexa
    antes = len(ordens()); cru("reinicia a interface"); diz("IntentRequest", "Pronta", "sim"); time.sleep(.2); ve("sim da Alexa nao confirma o microfone", not [x for x in ordens()[antes:] if "reinicia" in str(x)], ordens()[antes:])
    cru("não"); diz("IntentRequest", "Apaga", "o spot da sala")
    # IA: escolhe luz, escolhe o proibido, e troca de ideia entre o ensaio e o valendo
    antes = len(ordens()); f, *_ = diz("IntentRequest", "Livre", "está escuro demais neste lugar"); ve("IA pode luz", [x[0] for x in ordens()[antes:]] == ["motor"], (f, ordens()[antes:]))
    diz("IntentRequest", "Apaga", "o spot da sala")
    for v in ("quero um retrato disto", "coisa maluca primeira", "coisa maluca segunda"):
        antes = len(ordens()); f, *_ = diz("IntentRequest", "Livre", v); ve("IA: " + v, all(x[0] == "motor" for x in ordens()[antes:]), (f, ordens()[antes:]))
    # a busca ficou em duvida: a Alexa pergunta se e essa
    toca = lambda: [x for x in ordens()[antes:] if x[0] == "yt"]
    antes = len(ordens()); f, fim, ses, *_ = diz("IntentRequest", "Toca", "xyzabc qwerty"); print("  musica em duvida ->", f); ve("musica em duvida pergunta", "?" in f and not fim and not toca(), f)
    cru("sim"); ve("sim do microfone nao toca a duvida da Alexa", not toca(), ordens()[antes:])
    f, *_ = diz("IntentRequest", "Pronta", "não", sessao=ses, nova=False); ve("nao, nao toca", "não mexi" in f and not toca(), f)
    ses = diz("IntentRequest", "Toca", "xyzabc qwerty")[2]
    f, *_ = diz("IntentRequest", "Pronta", "sim", sessao=ses, nova=False); time.sleep(.2); print("  sim ->", f); ve("sim, toca", len(toca()) == 1, (f, ordens()[antes:]))
    antes = len(ordens()); f, *_ = diz("IntentRequest", "Livre", "tira um print", sessao=ses, nova=False); ve("proibido depois da duvida", not ordens()[antes:], f)
    f, *_ = diz("IntentRequest", "Livre", "conta uma história"); ve("conversa", "Era uma vez" in f, f)
    sk.quiron.age = False
    # -- comodo de cada Echo
    f, *_ = diz("IntentRequest", "Livre", "você está no quarto"); ve("aprende o comodo", "quarto" in f, f)
    f, *_ = diz("IntentRequest", "Apaga", "a luz"); print("  apaga a luz, no quarto ->", f); ve("luz do comodo", "quarto" in f.lower(), f)
    f2, *_ = diz("IntentRequest", "Apaga", "a luz", eco="eco2"); ve("outro Echo nao sabe", "quarto" not in f2.lower() or "?" in f2, f2)
    with open(D + "/comodos.json", encoding="utf8") as h:
        ve("numero do Echo nao fica gravado", "eco1" not in h.read())
    # -- o que nao pode
    f, *_ = diz("IntentRequest", "Livre", "conta uma piada"); ve("nao recusa a toa", "Era uma vez" in f, f)
    # -- sair, ajuda, sem entender, fim
    ve("parar", diz("IntentRequest", "AMAZON.StopIntent")[1]); ve("ajuda", not diz("IntentRequest", "AMAZON.HelpIntent")[1]); ve("nao entendeu", "de novo" in diz("IntentRequest", "AMAZON.FallbackIntent")[0])
    ve("fim da sessao vem vazio", diz("SessionEndedRequest")[3] == {})
    # -- so a Amazon, so a nossa skill
    p = pede("LaunchRequest")
    ve("assinatura de outro corpo", manda(p, ass=base64.b64encode(ssl("dgst", "-sha256", "-sign", "boa.key", entra=b"x")).decode())[0] == 400)
    ve("sem assinatura", manda(p, ass="")[0] == 400); ve("assinatura torta", manda(p, ass="@@")[0] == 400)
    ve("certificado de outro nome", manda(p, U + "errada.pem", "errada")[0] == 400); ve("autoridade falsa", manda(p, U + "falsa.pem", "falsa")[0] == 400)
    antes = len(buscas)
    for u in ("http://s3.amazonaws.com/echo.api/boa.pem", "https://exemplo.com/echo.api/boa.pem", "https://s3.amazonaws.com/outra/boa.pem", "https://s3.amazonaws.com/EcHo.aPi/boa.pem", "https://s3.amazonaws.com/echo.api/../boa.pem",
              "https://s3.amazonaws.com:563/echo.api/boa.pem", "https://s3.amazonaws.com/echo.api/%2e%2e/boa.pem", "https://s3.amazonaws.com@exemplo.com/echo.api/boa.pem", ""):
        ve("endereco: " + u, manda(p, u)[0] == 400)
    ve("nem busca endereco errado", len(buscas) == antes)
    ve("endereco com volta e aceito", manda(pede("LaunchRequest"), "https://s3.amazonaws.com:443/echo.api/../echo.api/boa.pem")[0] == 200)
    ve("outra skill", manda(pede("LaunchRequest", app="amzn1.ask.skill.outra"))[0] == 400)
    ve("velho", manda(pede("LaunchRequest", quando=-200))[0] == 400); ve("do futuro", manda(pede("LaunchRequest", quando=200))[0] == 400)
    q = pede("LaunchRequest", rid="igual"); ve("primeira vez", manda(q)[0] == 200); ve("repetido", manda(q)[0] == 400)
    ve("outro caminho", manda(p, caminho="/")[0] == 404); ve("grande demais", manda(b"x" * 70000, ass="eA==")[0] == 400); ve("nao e json", manda(b"oi")[0] == 400); ve("json torto", manda(b"[1]")[0] == 400)
    try:
        porta.Guarda("")(json.loads(pede("LaunchRequest", app=""))); ve("sem ALEXA_SKILL_ID recusa tudo", False)
    except assinatura.Falsa:
        ve("sem ALEXA_SKILL_ID recusa tudo", True)

    # -- demora: aviso, "e ai" e desistencia
    class Lento:
        def __init__(self, s):
            self.s, self.marca, self.resposta, self.pergunta, self.conversa, self.fim = s, "m", None, False, False, time.monotonic() + s

        def espera(self, s):
            time.sleep(max(0, min(s, self.fim - time.monotonic())))
            if time.monotonic() >= self.fim:
                self.resposta = "Pronto agora."
                return True
            return False

    class QLento:
        def pede(self, t, conversa=""):
            self.p = Lento(self.d); return self.p

        def antigo(self, m):
            return self.p if m == "m" else None
    ql, av = QLento(), []; sl = S.Skill(ql, sk.comodos, lambda e: av.append(1), prazo=.6, aviso=.2)
    ql.d = .4; r = sl.atende(json.loads(pede("IntentRequest", "Livre", "conta algo"))); ve("avisa e responde", r["response"]["outputSpeech"]["text"] == "Pronto agora." and len(av) == 1)
    ql.d = 1.0; ini = time.monotonic(); r = sl.atende(json.loads(pede("IntentRequest", "Livre", "conta algo"))); ve("desiste no prazo", time.monotonic() - ini < .75 and r["sessionAttributes"].get("marca") == "m" and not r["response"]["shouldEndSession"])
    r = sl.atende(json.loads(pede("IntentRequest", "Pronta", "e aí", sessao=r["sessionAttributes"], nova=False))); ve("conta depois", r["response"]["outputSpeech"]["text"] == "Pronto agora.")
    # -- a frase chega inteira, uma vez so, com o numero da conversa; e a resposta volta sem mexer
    q, visto = Quiron(True), []
    q._confere = lambda: None

    def um(texto, conversa, valendo=False):
        visto.append((texto, conversa, valendo)); return {"via": "modelo", "feito": [], "pergunta": False, "resposta": "Uma médica de série de TV."}
    q._um = um; s2 = S.Skill(q, sk.comodos)

    def ses(i, v, sid, nova=False, at=None):
        e = json.loads(pede("IntentRequest", i, v, sessao=at, nova=nova)); e["session"]["sessionId"] = sid; return s2.atende(e)
    r = ses("Quem", "é Meredith Grey", "s1", True); ve("pergunta solta inteira", visto[-1][0] == "quem é Meredith Grey?" and visto[-1][2], visto)
    ve("conversa continua aberta", r["response"]["outputSpeech"]["text"] == "Uma médica de série de TV." and not r["response"]["shouldEndSession"] and r["response"]["directives"][0]["slotToElicit"] == "pedido")
    ses("Livre", "e quem fez o papel", "s1", at=r["sessionAttributes"]); ve("mesma conversa, uma chamada so", len(visto) == 2 and visto[0][1] == visto[1][1], visto)
    ses("Conta", "uma piada engraçada", "s2", True); ve("outra conversa", visto[-1][0] == "conta uma piada engraçada" and visto[-1][1] != visto[0][1], visto)
    ses("Livre", "conta uma piada", "s1", at={"aberta": True, "marca": next(iter(q.lembra))}); ve("piada nao e confundida com a resposta guardada", visto[-1][0] == "conta uma piada", visto)
    # -- Quiron que nao barra a Alexa: nada vai valendo
    for nome, ruim in (("sem origem", {"via": "regra", "feito": []}), ("que aceita proibida", {"origem": "alexa", "via": "regra", "feito": [{"nome": "abrir_app"}]})):
        q, visto = Quiron(True), []
        q._um = lambda f, c, valendo=False: visto.append((f, c, valendo)) or {**ruim, "resposta": "x"}
        x = q.pede("acende a luz da sala", "c"); x.espera(2); ve("Quiron " + nome + ": para tudo", x.resposta is None and visto and not any(v[2] for v in visto), visto)
    casa.kill(); casa.wait()
    f, *_ = diz("IntentRequest", "Acende", "a luz da sala"); ve("Quiron fora do ar", "não está respondendo" in f, f)

    # -- so o Nginx Proxy Manager entra pela rede
    eu = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()[0]

    def bate(de):
        s = porta.servidor(sk, None, None, 0, de); threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            c = http.client.HTTPConnection(eu, s.server_port, timeout=3); c.request("GET", "/"); return c.getresponse().status
        except (OSError, http.client.HTTPException) as z:
            return type(z).__name__
        finally:
            s.shutdown(); s.server_close()
    ve("o NPM entra", bate({eu}) == 404, bate({eu})); ve("outro da rede nao entra", bate({"10.9.9.9"}) != 404); ve("sem ALEXA_DE, so de dentro", bate(set()) == "ConnectionRefusedError", bate(set()))

    # -- o modelo de fala
    m = gera.modelo()["interactionModel"]["languageModel"]; nomes = [i["name"] for i in m["intents"]]; frases = [a for i in m["intents"] for a in i["samples"]]
    ve("intencoes sem repetir", len(nomes) == len(set(nomes))); ve("amostras sem repetir", len(frases) == len(set(frases)))
    for i, v, espera in [("Livre", "agendar da xuxa", "qual a idade da xuxa?"), ("Quantos", "anos tem a xuxa", "quantos anos tem a xuxa?"), ("Idade", "do tony ramos", "qual a idade do tony ramos?"), ("Pesquisa", "a idade da xuxa", "pesquisa a idade da xuxa"),
                         ("Livre", "e quem fez o papel", "e quem fez o papel?"), ("Livre", "agendar uma reunião", "agendar uma reunião"), ("Livre", "apaga a luz da sala", "apaga a luz da sala"), ("Livre", "pesquise", "pesquise")]:
        f = S.frase({"intent": {"name": i, "slots": {"pedido": {"value": v}}}}); ve("frase: " + v, f == espera, f)
    ve("toda frase livre tem apoio", all(a.replace("{pedido}", "").strip() for i in m["intents"] for a in i["samples"] if "{pedido}" in a))
    with open(R + "/skill-alexa/skill-package/interactionModels/custom/pt-BR.json", encoding="utf8") as h:
        ve("arquivo em dia", json.load(h) == gera.modelo())
    if "real" in sys.argv:
        # o ultimo da Amazon que da para achar sem um pedido de verdade venceu em 2023: confere a cadeia dele na data em que valia, e que hoje e recusado
        assinatura.RAIZ, u, o = "", U + "echo-api-cert-12.pem", assinatura._openssl
        try:
            assinatura.Confere()._chave(u); ve("real vencido e recusado", False)
        except assinatura.Falsa as z:
            ve("real vencido e recusado", "nao confere" in str(z), z)
        assinatura._openssl = lambda c, *a, **k: o(c, *(("-attime", "1688000000") if c == "verify" else ()), *a, **k)
        achou = b"PUBLIC KEY" in assinatura.Confere()._chave(u)
        ve("certificado real", achou)
    print(f"tempo na caixinha, por pedido: mediana {statistics.median(tempos) * 1000:.0f} ms, maior {max(tempos) * 1000:.0f} ms")
finally:
    casa.kill()
print(f"{certas} certas, {len(erros)} erradas"); sys.exit(bool(erros))
