"""Pesquisar e responder na conversa, no app, na voz e na Alexa; sozinho quando nao sabe; e a idade certa. IA e busca de mentira. python testes/quiron/resposta_prova.py"""
import os
import time

import web
import busca
import idade
import modelo

certo, buscas = web.certo, web.buscas
QUEM = "quem é ellen pompeo e quantos anos ela tem?"
WIKI = ["Ellen Pompeo – Wikipédia: Aos 39 anos, Ellen deu à luz sua primeira filha, Stella Luna, que nasceu em 15 de Setembro de 2009.", "Ellen Pompeo - IMDb: Ellen Pompeo nasceu o 10 de novembro de 1969 em Massachusetts, EUA.", "Ellen Pompeo - Wikipedia: Ellen Kathleen Pompeo (born November 10, 1969) is an American actress."]
fala, lidas = {"t": ""}, []


def _pede(m, k, corpo=None, prazo=20):
    if k == "/api/ps":
        return {"models": [{"name": "falso"}]}
    u = corpo["messages"][-1]["content"]
    if "Resultados da busca" in u:
        lidas.append(u)
    return {"message": {"content": "Achei: 57 anos." if "Resultados da busca" in u else fala["t"]}}


modelo._pede = _pede
web.pagina["r"] = [dict(zip(("title", "content"), x.split(": ", 1))) for x in WIKI]


def diz(c, q, origem):
    p = {"texto": q, "ensaio": True, "voz": "nao", "origem": origem}
    busca._lembra.clear(); buscas.clear(); lidas.clear(); web.mexeu.clear(); c.atende(p)
    return p


for o in ("", "app", "microfone", "alexa"):
    n = (o or "sem origem") + ": "
    for q, sai in (("pesquise a idade da Ellen Pompeo", "a idade da Ellen Pompeo"), ("pesquisa bolo de cenoura", "bolo de cenoura"), ("procura a altura do Everest na internet", "a altura do Everest"), ("pesquisa na internet quem é Ellen Pompeo", "quem é Ellen Pompeo")):
        x = diz(web.nova(), q, o); certo(n + "responde: " + q, buscas == [sai] and x["resposta"] == "Achei: 57 anos." and x["pesquisou"] and not x["feito"], (buscas, x["resposta"], x["feito"]))
    # o caso da tela, 22:00
    for nega in ("Ellen Pompeo é uma atriz americana muito famosa. Não tenho a idade dela.", "É atriz. Não sei a idade dela.", "É uma atriz, mas não encontrei a data de nascimento."):
        fala["t"] = nega; web.pagina["demora"] = 0; c = web.nova(); x = diz(c, QUEM, o); certo(n + "pesquisa sozinho: " + nega, x["resposta"] == "Achei: 57 anos." and len(buscas) == 1, (buscas, x["resposta"]))
        x = diz(c, "pesquise a idade dela", o); certo(n + "e a idade dela sai respondida", buscas == ["a idade da ellen pompeo"] and x["resposta"] == "Achei: 57 anos." and not x["feito"], (buscas, x["resposta"]))
    fala["t"] = "É atriz. Não tenho a idade dela."; web.pagina["demora"] = 2.3; x = diz(web.nova(), QUEM, o); web.pagina["demora"] = 0; certo(n + "busca devagar: espera em vez de dizer que nao tem", x["resposta"] == "Achei: 57 anos.", x["resposta"])
    fala["t"] = "Não sei."; web.pagina["cai"] = True; x = diz(web.nova(), "pesquise a idade da Ellen Pompeo", o); web.pagina["cai"] = False; busca._descanso.update(ate=0.0, vazias=0, seguidas=0)
    certo(n + "busca caida: diz que nao respondeu", x["resposta"] == modelo.NAO_PESQUISEI, x["resposta"])
for q, v in (("pesquisa bolo de cenoura no google", "bolo de cenoura"), ("pesquisa gatos no youtube", "youtube gatos"), ("pesquisa bolo de cenoura na tela", "bolo de cenoura"), ("pesquisa fotos de gatos", "fotos de gatos")):
    x = diz(web.nova(), q, "app"); certo("abre na tela: " + q, not buscas and [f["args"] for f in x["feito"]] == [{"o_que": "pesquisar", "valor": v}], (buscas, x["feito"]))
# a conta da idade
h = time.strptime("2026-12-23", "%Y-%m-%d")
certo("57, e nao 39", "hoje tem 57 anos" in idade.ajuda(QUEM, WIKI, h), idade.ajuda(QUEM, WIKI, h))
h26 = time.strptime("24/12/2026", "%d/%m/%Y")
XU = ["Xuxa celebra aniversário com viagem: 27 de mar. de 2026 ... A Rainha dos Baixinhos, Xuxa Meneghel, completa 63 anos de vida", "Xuxa – Wikipédia: Xuxa Meneghel começou a carreira como modelo em 1979"]
AOS = ["GQ: 27 de nov. de 2026 ... Aos 63 anos, Xuxa fala de saúde", "Leo Dias: 15 de out. de 2025 ... Aos 62 anos, Xuxa faz show"]
for nome_, x, quer in (("completa 63 anos", XU, "use esta: 63 anos"), ("aos 63 anos, a mais nova vale", AOS, "use esta: 63 anos"), ("pagina velha nao serve", [y.replace("2026", "2019") for y in XU], "Cuidado"), ("anos de carreira nao e idade", ["27 de mar. de 2026 ... Xuxa completa 40 anos de carreira"], "Cuidado"), ("outra pessoa", ["27 de mar. de 2026 ... Sasha completa 28 anos"], "Cuidado")):
    certo("sem data: " + nome_, quer in idade.ajuda("Qual a idade da Xuxa?", x, h26), idade.ajuda("Qual a idade da Xuxa?", x, h26))
certo("garante a noticia", idade.garante(idade.ajuda("Qual a idade da Xuxa?", XU, h26), "Poxa, não achei a idade exata.") == "Tem 63 anos.")
FEITA = idade.ajuda("Qual a idade da Xuxa?", ["Xuxa: Maria da Graça Xuxa Meneghel nasceu em 27 de março de 1963"], h26)
for r, quer in (("Poxa, não achei a idade exata da Xuxa nos resultados.", "Tem 63 anos. Nasceu em 27 de março de 1963."), ("A Xuxa tem 25 anos.", "Tem 63 anos. Nasceu em 27 de março de 1963."), ("A Xuxa tem 63 anos.", "A Xuxa tem 63 anos."), ("Ela nasceu em Santa Rosa.", "Ela nasceu em Santa Rosa.")):
    certo("garante: " + r, idade.garante(FEITA, r) == quer, idade.garante(FEITA, r))
certo("sem conta nao mexe", idade.garante(idade.AVISO, "Não achei.") == "Não achei.")
certo("antes do aniversario: 56", "hoje tem 56 anos" in idade.ajuda(QUEM, WIKI, time.strptime("2026-11-09", "%Y-%m-%d")))
certo("so a data da filha: avisa", idade.ajuda(QUEM, WIKI[:1], h) == idade.AVISO)
certo("a data de outra pessoa nao vale", idade.ajuda("idade do neymar", ["Futebol: Davi Lucca nasceu em 24 de agosto de 2011"], h) == idade.AVISO)
certo("quem ja morreu: sem conta", idade.ajuda("idade do ayrton senna", ["Ayrton Senna: Ayrton Senna nasceu em 21 de março de 1960 e morreu em 1994"], h) == idade.AVISO)
certo("data impossivel", idade.ajuda("idade da ellen", ["Ellen: Ellen nasceu em 40/15/1969"], h) == idade.AVISO)
XUXA = ["Xuxa - Idade | Famous Birthdays: Xuxa é uma atriz de televisão e modelo brasileira que nasceu em 27 de março de 1963 em Santa Rosa. Ela tem 61 anos de idade."]
certo("pagina velha diz 61: a conta da 63", "hoje tem 63 anos" in idade.ajuda("quantos anos tem a Xuxa", XUXA, h), idade.ajuda("quantos anos tem a Xuxa", XUXA, h))
certo("que nasceu, de outra pessoa", idade.ajuda("idade da xuxa", ["Xuxa: Xuxa foi à festa com Bruna, que nasceu em 3 de maio de 1990"], h) == idade.AVISO)
TONY = "qual a idade do tony ramos"
certo("titulo com dois pontos no meio, e a data da pagina: 78, e nao 0", "hoje tem 78 anos" in idade.ajuda(TONY, ["Idade de Tony Ramos: quantos anos ele tem hoje | idade.net: Nascido em 25 de agosto de 1948 ... Idade exata hoje (21 de dezembro de 2026): 78 anos"], h26))
certo("so a data da pagina: avisa", idade.ajuda(TONY, ["Tony Ramos: Idade exata hoje (21 de dezembro de 2026)"], h26) == idade.AVISO)
certo("Aniversario Maio 27, 1972", "hoje tem 54 anos" in idade.ajuda("quantos anos tem fulano beltrano", ["Fulano Beltrano | Famous Birthdays: Aniversário Maio 27, 1972"], h26))
certo("nao perguntou a idade", idade.ajuda("quem é ellen pompeo", WIKI, h) == "")
diz(web.nova(), "pesquise a idade da Ellen Pompeo", "app"); certo("a conta chega na IA", "hoje tem" in lidas[-1], lidas)
# buscadores principais mudos: com a reserva, cada vez espera o dobro
velha, pedidos = busca._pede, []
busca._pede = lambda q, f, z: (pedidos.append("engines" in f) or ((["a: b"], 0) if "engines" in f else ([], 2))); busca.RESERVA = "x"; busca._descanso.update(ate=0.0, vazias=0, seguidas=0); esperas = []
for i in range(6):
    busca._lembra.clear(); busca._descanso["ate"] = 0.0; busca.procura(f"a{i}"); esperas.append(round((busca._descanso["ate"] - time.monotonic()) / 60))
certo("espera cresce ate 1 hora", esperas == [5, 10, 20, 40, 60, 60], esperas)
busca._pede, busca.RESERVA = velha, ""
print(web.certas, "certas,", web.erros, "erradas", flush=True); os._exit(web.erros > 0)
