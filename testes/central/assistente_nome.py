"""O nome do assistente: igual a palavra que chama, ou escrito pela pessoa; no app e na faixa da voz. Voz e servico de mentira.
uso: PROXMOX=... testes/central/leva.sh pasta-das-fotos assistente_nome.py [1280x720]"""
import json, sys, threading, time

exec(compile(open(sys.argv[1].replace("_nome", ""), encoding="utf8").read(), "assistente.py", "exec"))
from partes import voz as faixa

F = {}
faixa.estado = lambda: {"estado": "parado", "fala": "", "resposta": "", "em": 0, "i": -1, "etapa": "", "aviso": {}, "cartao": {}, "nome": "Quíron", **F}
N, J, H = "Built-in - MWW - Okay Nabu", "Built-in - MWW - Hey Jarvis", "Custom - OWW - Hey Quíron"


class Guarda(Servico):
    """Tambem guarda o que a tela manda, como o de verdade."""
    recusa = False

    def aceita(s):
        while True:
            try: c, _ = s.s.accept()
            except OSError: return
            s.l.append(c); s.manda(c); threading.Thread(target=s.le, args=(c,), daemon=True).start()

    def manda(s, c): c.sendall((json.dumps({"estado": ESTADO}) + "\n").encode())

    def le(s, c):
        for l in c.makefile(encoding="utf8"):
            d = json.loads(l)
            if d.get("faz") == "quem":
                if not s.recusa: ESTADO["quem"] = {**ESTADO["quem"], **d["quem"]}
                ESTADO["guardou"] = [ESTADO.get("guardou", [0])[0] + 1, not s.recusa]; s.manda(c)


def passos(r):
    app, raiz, s, c, onde, certo, volta = partes(r); voz(); yield 1
    sv = Guarda(); yield 4.5
    topo = lambda n: r.v("topo: " + n, any(x.startswith(n + " · ") for x in r.textos()), r.textos()[:6])
    campo = lambda: next((x for x in r.vistos() if x.property("dica") == "Escreva o nome"), None)
    linha = lambda t: r.v("linha do nome: " + t, t in r.textos(), r.textos())
    r.toca("Quem é"); yield 1; topo("Quíron"); linha("Quíron · Igual à ativação")
    # trocou a palavra, o nome troca junto; vale a primeira; sem palavra, Quiron
    for k, n in (({"p1": N}, "Nabu"), ({"p1": N, "p2": J}, "Nabu"), ({"p1": J, "p2": N}, "Jarvis"), ({"p1": "no_wake_word", "p2": N}, "Nabu"), ({"p1": "no_wake_word"}, "Quíron"), ({"p1": N}, "Nabu")):
        voz(**k); yield .6; topo(n); linha(n + " · Igual à ativação")
    r.foto("quem-nabu"); r.toca("Conversa"); yield .8; r.toca("Quem é"); yield .8
    r.toca("Nabu · Igual à ativação"); yield .8
    r.tem("Nabu, de “Okay Nabu”. Muda junto com a palavra."); r.tem("Para chamar, diga “Okay Nabu”"); r.v("sem campo no automatico", campo() is None); r.foto("nome-igual")
    # personalizado
    r.toca("Personalizado"); yield 1; r.v("campo aberto", campo() is not None); r.tem("Não muda a palavra de chamar"); r.foto("nome-teclado")
    campo().setProperty("texto", "Luna"); yield .3; r.toca("Salvar"); yield 1
    r.v("guardou o nome", ESTADO["quem"]["nome"] == "Luna", ESTADO["quem"]); topo("Luna"); linha("Luna · Personalizado"); r.foto("quem-luna")
    voz(p1=J); yield .6; topo("Luna")
    r.toca("Luna · Personalizado"); yield .8; r.v("abre com o nome escrito", campo() is not None and campo().property("texto") == "Luna"); r.tem("Para chamar, diga “Hey Jarvis”"); r.foto("nome-meu")
    # nao deu para guardar: a folha fica, com o que foi escrito
    sv.recusa = True; campo().setProperty("texto", "Bia"); r.toca("Salvar"); yield 1; r.v("nao salvou: continua aberta", campo() is not None and campo().property("texto") == "Bia" and ESTADO["quem"]["nome"] == "Luna"); sv.recusa = False
    campo().setProperty("texto", "  "); yield .2; r.toca("Salvar"); yield 1; r.v("vazio volta para a palavra", ESTADO["quem"]["nome"] == "", ESTADO["quem"]); topo("Jarvis")
    # os outros campos seguem com a folha de texto
    r.toca("Jeito"); yield .8; r.tem("0 de 300"); r.clica(next(x for x in r.vistos() if x.property("text") == "close")); yield .6
    r.toca("Ajustes"); yield 1; r.tem("Diga “Hey Jarvis”"); r.toca("Palavra e voz"); yield 1; linha("Jarvis · Igual à ativação"); r.foto("palavra-e-voz"); volta(); yield .6
    voz(p1="no_wake_word"); yield .5; r.tem("Não acorda pelo nome"); r.toca("Quem é"); yield .8; r.toca("Quíron · Igual à ativação"); yield .8; r.tem("Ele não acorda pelo nome"); r.foto("nome-sem-palavra"); r.toca("Cancelar"); yield .6
    # a faixa da voz
    k = next(x for x in r.todos(raiz) if all(x.property(p) is not None for p in ("cartao", "procura", "leu", "fica")))
    for n in ("Nabu", "Luna", "Quíron"):
        F.update(estado="respondendo", fala="que horas são?", resposta="Agora são três e meia da tarde.", nome=n, em=time.time(), i=2); yield 1.2
        r.v("faixa: " + n, k.property("titulo") == n, k.property("titulo")); n == "Nabu" and r.foto("faixa-nabu")
    F.update(estado="parado")
