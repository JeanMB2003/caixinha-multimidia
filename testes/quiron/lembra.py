"""A memoria entre uma chamada e outra. python testes/quiron/lembra.py       IA de mentira
                                        python3 testes/quiron/lembra.py ia    IA de verdade. Luzes de mentira nos dois"""
import json
import os
import sys
import tempfile
import time

IA = "ia" in sys.argv[1:]
D = os.environ["STATE_DIRECTORY"] = tempfile.mkdtemp(prefix="quiron-lembra-")
os.environ.setdefault("QUIRON_BUSCA", "127.0.0.1:9")
sys.argv[1:] = ["real"] if IA else []
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "../../ct/opt/quiron")]
sys.dont_write_bytecode = True
import web  # noqa: E402  (as pecas de mentira)
import agir  # noqa: E402
import memoria  # noqa: E402
import modelo  # noqa: E402
import pedido  # noqa: E402

certo, ARQ, veio = web.certo, D + "/memoria.json", []


class Motor(web.Motor):
    def __init__(self):
        self.on = set()

    def lista(self):
        return [{**l, "acesa": l["ref"] in self.on} for l in super().lista()]

    def manda(self, ls, ligar):
        for l in ls:
            (self.on.add if ligar else self.on.discard)(l["ref"])
        return []


motor = Motor()


def liga():
    """O Quiron acabou de iniciar: so sabe o que esta no arquivo."""
    c = web.nova(); c.agir.motor = motor; c.agir.memoria = memoria.Memoria(ARQ)
    return c


n = 0


def diz(c, frase, origem="alexa"):
    global n
    n += 1; p = {"texto": frase, "ensaio": False, "voz": "nao", "origem": origem, "conversa": f"sessao{n}" if origem == "alexa" else ""}
    c.atende(p); return p


def passa(horas):
    d = json.load(open(ARQ, encoding="utf8"))
    for k in ("luzes", "feitos"):
        d[k] = [[x[0] - horas * 3600, *x[1:]] for x in d[k]]
    d["papo"] = {k: [[x[0] - horas * 3600, *x[1:]] for x in v] for k, v in d["papo"].items()}
    json.dump(d, open(ARQ, "w", encoding="utf8"))


def zera():
    motor.on.clear()
    if os.path.exists(ARQ):
        os.remove(ARQ)
    return liga()


if not IA:
    fala_ia = {"t": "Certo."}

    def _pede(metodo, caminho, corpo=None, prazo=20):
        if caminho == "/api/ps":
            return {"models": [{"name": "falso"}]}
        veio.append(corpo); return {"message": {"content": fala_ia["t"], "tool_calls": []}}
    modelo._pede = _pede
    for origem in ("alexa", "microfone"):
        for q in ("agora desligue as duas que eu acendi anteriormente", "apaga as duas que você acendeu", "desliga as que eu liguei antes", "Desligue as duas luzes que eu pedi para você acender.", "apaga essas duas", "apaga as mesmas", "desliga as duas", "apaga aquelas duas de antes", "desliga elas", "apague as luzes que eu mandei ligar", "agora apaga as últimas duas"):
            c = zera(); diz(c, "acende a garagem", origem); diz(c, "acenda a lâmpada da cozinha e a lâmpada spot", origem); motor.on.add("Quarto"); x = diz(c, "quem é você", origem)
            c = liga(); passa(3); c = liga(); x = diz(c, q, origem); todas = "duas" not in q and "mesm" not in q and "elas" not in q
            certo(f"{origem}, 3 h depois e reiniciado: {q}", motor.on == ({"Quarto"} if todas else {"Quarto", "Garagem"}), (motor.on, x["resposta"]))
    c = zera(); motor.on |= {"Cozinha", "Spot", "Quarto"}; diz(c, "apaga a cozinha e o spot"); x = diz(liga(), "acende de novo as duas que eu apaguei"); certo("acende as que apagou", motor.on == {"Cozinha", "Spot", "Quarto"}, (motor.on, x))
    diz(c, "apaga a cozinha e o spot"); x = diz(liga(), "agora desligue as duas que eu acendi anteriormente"); certo("ja estavam apagadas: diz isso", "já estavam apagadas" in x["resposta"], x)
    c = zera(); diz(c, "acende a cozinha"); diz(c, "acende o banheiro"); x = diz(c, "apaga a última que eu acendi"); certo("a ultima", motor.on == {"Cozinha"}, (motor.on, x))
    c = zera(); diz(c, "acende a cozinha"); diz(c, "acende o banheiro"); x = diz(c, "apaga as duas que eu acendi"); certo("duas, em dois pedidos", not motor.on, (motor.on, x))
    c = zera(); diz(c, "acende a cozinha, o quarto e o banheiro"); x = diz(c, "apaga as duas que eu acendi"); certo("tres e pediu duas: pergunta", x["pergunta"] and len(motor.on) == 3, x)
    c = zera(); diz(c, "acende a cozinha e o banheiro"); x = diz(c, "apaga a do banheiro que eu acendi"); certo("cita uma delas", motor.on == {"Cozinha"}, (motor.on, x))
    c = zera(); diz(c, "acende a cozinha"); passa(25); motor.on = {"Cozinha"}; x = diz(liga(), "apaga as que eu acendi"); certo("depois de um dia esquece", motor.on == {"Cozinha"} and "Não lembro" in x["resposta"], x)
    for q in ("apaga as luzes", "acende as duas da garagem", "apaga tudo", "a música que eu liguei ontem era boa", "toca aquela música que eu ouvi", "o que eu falei sobre o Djavan estava certo?"):
        x = web.pedido.regras._lembradas(web.pedido.plano(q), motor.lista(), {"feitas": [(["x"], True)], "acesas": ["x"], "mexidas": ["x"]}) if q.startswith(("apaga", "acende")) else None
        certo("nao e lembranca: " + q, x is None, x)
    # o que ele responde sobre a memoria
    c = zera(); x = diz(c, "o que eu pedi antes?"); certo("nada ainda", "Não lembro" in x["resposta"], x)
    diz(c, "acende a cozinha e o banheiro"); c = liga()
    for q in ("o que eu pedi antes?", "você lembra o que eu falei?", "qual foi a última coisa que eu pedi?", "o que você fez agora há pouco?", "o que foi que eu te disse antes?", "qual foi meu último pedido?", "o que eu te perguntei anteriormente?", "qual foi minha última pergunta?"):
        x = diz(c, q); certo("sabe: " + q, "acende a cozinha e o banheiro" in x["resposta"] and "Acendi" in x["resposta"], x)
    for q in ("quais luzes eu acendi?", "quais foram as luzes que você acendeu antes?", "que lâmpadas eu liguei hoje?"):
        x = diz(c, q); certo("quais: " + q, "cozinha" in x["resposta"].lower() and "banheiro" in x["resposta"].lower() and len(motor.on) == 2, x)
    # conversa: a fala de horas atras vai para a passada de conversa, nunca para a das ferramentas
    c = zera(); diz(c, "meu time é o Flamengo"); passa(5); c = liga(); veio.clear(); diz(c, "qual é o meu time?")
    certo("conversa lembra", "tools" in veio[0] and "Flamengo" not in json.dumps(veio[0]) and "tools" not in veio[1] and "Flamengo" in json.dumps(veio[1]), veio)
    veio.clear(); diz(c, "qual é o meu time?", "microfone"); certo("a Alexa e a caixinha nao misturam a conversa", "Flamengo" not in json.dumps(veio), veio)
    for i in range(40):
        diz(c, f"frase comprida número {i} " + "bla " * 60)
    certo("nao cresce sem fim", len(c.agir.memoria.papo["alexa"]) == memoria.FALAS and len(c.agir.memoria.feitos) == memoria.FEITOS and sum(len(m["content"]) for m in veio[-1]["messages"][1:]) < 3700)
    c = zera(); [diz(c, f) for f in ("minha senha é girassol azul", "o código do portão é 4 5 9 8 1 2", "meu CPF é 123.456.789-00", "meu time é o Palmeiras em 2026")]; t = open(ARQ, encoding="utf8").read()
    certo("senha, codigo e documento nao vao para o disco; o resto vai", not any(x in t for x in ("girassol", "9 8", "123.456")) and "Palmeiras" in t, t)
    passa(25); c = liga(); c.agir.memoria.vence(); certo("o que venceu sai do disco sozinho", "Palmeiras" not in open(ARQ, encoding="utf8").read())
    c = zera(); diz(c, "acende a cozinha")
    x = diz(c, "esquece o que eu falei"); certo("esquece quando pedem", not liga().agir.memoria.papo and not liga().agir.memoria.feitos and "esqueci" in x["resposta"], x)
    open(ARQ, "w").write('{"papo": 3'); certo("arquivo estragado nao derruba", liga().agir.memoria.papo == {})
else:
    c = zera()
    for q in ("Acenda a lâmpada da cozinha e a lâmpada spot.", "Agora desligue as duas que eu acendi anteriormente."):
        x = diz(liga(), q); print(f"  {q!r} -> {x['resposta']}", flush=True)
    certo("as duas", not motor.on, motor.on)
    for q, quer in (("meu time é o Palmeiras", ""), ("minha filha se chama Bia e faz aniversário em maio", ""), ("qual é a capital da França?", ""), ("qual é o meu time?", "palmeiras"), ("como se chama a minha filha?", "bia"), ("em que mês é o aniversário dela?", "maio"), ("hoje eu vou fazer lasanha no jantar", ""), ("quem escreveu Dom Casmurro?", "machado"), ("o que eu vou fazer no jantar?", "lasanha"), ("para que time eu torço?", "palmeiras"), ("qual é o nome do meu cachorro?", "")):
        x = diz(liga(), q); passa(1); print(f"  {q!r} -> {x['resposta']}", flush=True); certo(q, quer in x["resposta"].lower() and not x["feito"], x)
    # a conversa de ontem nao se mistura com a de agora
    zera()
    for q in ("meu time é o Palmeiras", "quem é a atriz Ellen Pompeo?"):
        print(f"  ontem {q!r} -> {diz(liga(), q)['resposta']}", flush=True)
    passa(1); c = liga(); diz(c, "quem é a Xuxa?"); x = diz(c, "o que eu te perguntei antes?"); print("  antes ->", x["resposta"], flush=True); certo("a pergunta de antes e a de agora", "xuxa" in x["resposta"].lower() and "pompeo" not in x["resposta"].lower(), x)
    x = diz(c, "para que time eu torço?"); print("  time ->", x["resposta"], flush=True); certo("o que contou ontem continua valendo", "palmeiras" in x["resposta"].lower(), x)
print(web.certas, "certas,", web.erros, "erradas"); sys.stdout.flush(); os._exit(bool(web.erros))
