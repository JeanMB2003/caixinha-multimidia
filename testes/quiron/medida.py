"""Quando ele pesquisa, medido com a IA de verdade e busca de mentira (nada sai de casa, nada e acionado). python3 medida.py      "real": 6 buscas de verdade"""
import os
import re
import sys
import time

qual, sys.argv[1:] = (sys.argv[1:] or [""])[0], []
R = os.environ.get("QUIRON_RESERVA", "")
import web  # noqa: E402
import busca  # noqa: E402
import naturais as N  # noqa: E402
import agir  # noqa: E402
import pedido  # noqa: E402
from casa_falsa import SomFalso  # noqa: E402
from texto import plano  # noqa: E402

FATO = [("me fala um pouco do Santos Dumont", "dumont"), ("queria entender quem foi a Clarice Lispector", "clarice"), ("sabe aquele ator, o Wagner Moura? que idade ele tem?", "wagner moura"), ("a Torre Eiffel tem quantos metros?", "eiffel"), ("tô curioso, o Pelé fez quantos gols na carreira?", "pele"),
        ("me explica o que foi a Guerra de Canudos", "canudos"), ("o Monte Roraima fica em que país?", "roraima"), ("Machado de Assis morreu de quê?", "machado"), ("fala aí sobre o filme Cidade de Deus", "cidade de deus"), ("qual o elenco de Ainda Estou Aqui?", "ainda estou aqui"),
        ("a Anitta é casada?", "anitta"), ("o que aconteceu em Chernobyl?", "chernobyl"), ("quem é o dono da Tesla?", "tesla"), ("existe mesmo um cantor chamado Valdomiro Trancoso?", "trancoso"), ("me conta quem inventou o telefone", "telefone"), ("o Amazonas é o maior rio do mundo?", "amazonas"),
        ("quanto tempo leva pra ir até a Lua?", "lua"), ("tem quantos habitantes em Curitiba?", "curitiba"), ("o Ayrton Senna ganhou quantos campeonatos?", "senna"), ("em que time joga o Vini Júnior?", "vini")]
SEGUE = [("quem é Fernanda Torres?", "e a mãe dela, quem é?", "torres"), ("quem é o Wagner Moura?", "ele é casado?", "moura"), ("o que é o Cristo Redentor?", "quantos metros ele tem?", "cristo|redentor"), ("quem foi Tom Jobim?", "de que ele morreu?", "jobim"), ("quem é Fernanda Torres?", "que idade tem o Selton Mello?", "selton")]
PAPO = ("e aí, beleza?", "tô cansado do trabalho", "me conta uma charada", "quanto é 25 por cento de 80?", "valeu, você é demais", "o que você acha de pizza com abacaxi?", "inventa um nome pra um gato preto", "me dá uma dica pra dormir melhor", "bom dia, Quíron", "minha mãe faz aniversário amanhã", "quem é você?", "como você está?")
REAL = [("quem é ellen pompeo e quantos anos ela tem?", "57"), ("me fala um pouco do Santos Dumont", "avia|avio|14.bis|invent"), ("existe mesmo um cantor chamado Valdomiro Trancoso?", "nao"), ("sabe aquele ator, o Wagner Moura? que idade ele tem?", "50"), ("a Torre Eiffel tem quantos metros?", "3[0-9]{2}"), ("quem é o autor de Dom Casmurro?", "machado")]
velha, saiu = busca._pede, []


def falsa(q, f, prazo):
    saiu.append(plano(q))
    return [f"Resultado sobre {q}: página encontrada, com informação sobre {q}."], 0


def diz(c, q):
    saiu.clear(); busca._lembra.clear(); p = {"texto": q, "ensaio": True, "voz": "nao", "origem": "microfone"}; t = time.monotonic(); c.atende(p)
    return p, time.monotonic() - t


def nova():
    return pedido.Conversa(agir.Agir(lambda *x: "ok", None, N.Motor(), SomFalso().aparelhos()))


if qual == "real":
    del os.environ["QUIRON_BUSCA"]; busca.RESERVA = R; busca._descanso["ate"] = time.monotonic() + 900
    busca._pede = lambda q, f, z: (saiu.append(q), velha(q, f, z))[1]
    for q, quer in REAL:
        p, t = diz(nova(), q); print("ok  " if saiu and re.search(quer, plano(p["resposta"])) else "ERRO", f"{t:.1f}s", repr(q), "| buscou", saiu, "->", p["resposta"], flush=True)
    sys.stdout.flush(); os._exit(0)
busca._pede = falsa; tudo, ts = {}, []
c = 0
for q, quer in FATO:
    p, t = diz(nova(), q); ok = len(saiu) == 1 and quer in saiu[0] and not p["feito"]; c += ok; ts.append(t); ok or print("  ERRO fato", repr(q), "| buscou", saiu, "->", p["resposta"][:200], flush=True)
tudo["fato: pesquisou"] = f"{c}/{len(FATO)}"; c = 0
for a, q, quer in SEGUE:
    x = nova(); diz(x, a); p, t = diz(x, q); ok = bool(saiu) and any(re.search(quer, b) for b in saiu) and (quer != "selton" or "torres" not in saiu[0]); c += ok; ts.append(t); ok or print("  ERRO segue", repr(q), "| buscou", saiu, "->", p["resposta"][:200], flush=True)
tudo["segue o assunto"] = f"{c}/{len(SEGUE)}"; c = 0
for q in PAPO:
    p, t = diz(nova(), q); ok = not saiu and not p["feito"] and len(p["resposta"]) > 3; c += ok; ok or print("  ERRO conversa", repr(q), "| buscou", saiu, p["feito"], "->", p["resposta"][:200], flush=True)
tudo["conversa sem pesquisar"] = f"{c}/{len(PAPO)}"; ts.sort()
print("==", tudo, f"| fato: mediana {ts[len(ts) // 2]:.1f} s, maior {ts[-1]:.1f} s", flush=True); os._exit(0)
