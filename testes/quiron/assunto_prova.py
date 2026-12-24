""""pesquise a idade dela": de quem se falava. App, voz e Alexa, IA e busca de mentira, nada aciona. python testes/quiron/assunto_prova.py"""
import time

import web
import assunto
import busca
import modelo
import pedido

certo, buscas = web.certo, web.buscas
QUEM = "quem é ellen pompeo e quantos anos ela tem?"
fala = {"t": "Ellen Pompeo é uma atriz americana muito famosa."}
modelo._pede = lambda m, k, corpo=None, prazo=20: {"models": [{"name": "falso"}]} if k == "/api/ps" else {"message": {"content": "Ela tem 57 anos." if "Resultados da busca" in corpo["messages"][-1]["content"] else fala["t"]}}
web.pagina["r"] = [{"title": "Ellen Pompeo", "content": "Ellen Pompeo, atriz de 57 anos."}]


def diz(c, q, origem, ensaio=True, conversa=""):
    p = {"texto": q, "ensaio": ensaio, "voz": "nao", "origem": origem, **({"conversa": conversa} if conversa else {})}
    busca._lembra.clear(); buscas.clear(); web.mexeu.clear(); c.atende(p)
    return p


def saiu(x):
    """O que foi pesquisado: na tela (em casa) ou falando (de fora)."""
    na_tela = [f["args"]["valor"] for f in x["feito"] if f["args"].get("o_que") == "pesquisar"]
    return na_tela + buscas


for origem in ("", "app", "microfone", "alexa"):
    casa = origem != "alexa"
    n = (origem or "sem origem") + ": "
    for q, quer in (("pesquise a idade dela", "a idade da ellen pompeo"), ("Pesquise a idade dela.", "a idade da ellen pompeo"), ("pesquisa quantos anos ela tem", "quantos anos ellen pompeo tem"),
                    ("pesquise sobre ela", "ellen pompeo"), ("pesquisa os filmes dessa atriz", "os filmes da atriz ellen pompeo"), ("pesquise mais sobre isso", "ellen pompeo")):
        c = web.nova(); diz(c, QUEM, origem); x = diz(c, q, origem)
        certo(n + q, len(saiu(x)) == 1 and quer in saiu(x)[0].lower() and not x["pergunta"], (saiu(x), x["resposta"]))
    # de verdade (sem ensaio) o assunto e o mesmo
    c = web.nova(); diz(c, QUEM, origem, False); p = diz(c, "pesquise a idade dela", origem); certo(n + "vale depois de fala de verdade", saiu(p) and "ellen pompeo" in saiu(p)[0], saiu(p))
    c = web.nova(); diz(c, QUEM, origem, True); p = diz(c, "pesquise a idade dela", origem, False); certo(n + "o ensaio nao vaza para a conversa de verdade", p["pergunta"] and not saiu(p), (saiu(p), p["resposta"]))
    # o assunto tambem vem de uma pesquisa que so abriu na tela, e segue por varias perguntas
    c = web.nova(); diz(c, "pesquise ellen pompeo", origem); x = diz(c, "pesquise a idade dela", origem); certo(n + "assunto de uma pesquisa", saiu(x) == ["a idade de ellen pompeo"] or saiu(x) == ["a idade da ellen pompeo"], saiu(x))
    x = diz(c, "pesquise o marido dela", origem); certo(n + "e segue na outra", saiu(x) and "marido da ellen pompeo" in saiu(x)[0], saiu(x))
    # nome proprio novo nao herda; e o assunto passa a ser ele
    c = web.nova(); diz(c, QUEM, origem)
    for q in ("pesquise a idade do Brad Pitt", "pesquise Brad Pitt e a idade dele", "pesquise quem é Brad Pitt e quantos anos ele tem"):
        x = diz(c, q, origem); certo(n + "nao herda: " + q, len(saiu(x)) == 1 and "Brad Pitt" in saiu(x)[0] and "ellen" not in saiu(x)[0].lower(), saiu(x))
    x = diz(c, "pesquise a altura dele", origem); certo(n + "agora e o Brad Pitt", saiu(x) and "Brad Pitt" in saiu(x)[0] and "ellen" not in saiu(x)[0].lower(), saiu(x))
    for q in ("pesquise bolo de cenoura", "pesquise a capital da França"):
        c = web.nova(); diz(c, QUEM, origem); x = diz(c, q, origem); certo(n + "sem pronome, igual: " + q, len(saiu(x)) == 1 and "ellen" not in saiu(x)[0].lower(), saiu(x))
    # sem assunto: pergunta de quem, e a resposta completa
    c = web.nova(); x = diz(c, "pesquise a idade dela", origem); certo(n + "sem assunto pergunta", x["resposta"] == "De quem?" and x["pergunta"] and not saiu(x), x)
    x = diz(c, "sim", origem); certo(n + "sim nao e nome", x["resposta"] == "De quem?" and not saiu(x), x["resposta"])
    x = diz(c, "da Ellen Pompeo", origem); certo(n + "a resposta completa", saiu(x) == ["a idade da Ellen Pompeo"], saiu(x))
    c = web.nova(); diz(c, "pesquise a idade dela", origem); x = diz(c, "deixa pra lá", origem); certo(n + "desistiu", x["resposta"] == "Certo." and not saiu(x), x["resposta"])
    c = web.nova(); diz(c, "pesquise a idade dela", origem); x = diz(c, "que horas são", origem); certo(n + "mudou de assunto", x["resposta"].startswith("São ") and not saiu(x), x["resposta"])
    c = web.nova(); diz(c, "pesquise a idade dela", origem); x = diz(c, "acende a cozinha", origem); certo(n + "pedido de luz nao vira nome", not saiu(x) and any(f["nome"] == "luz" for f in x["feito"]), x)
    c = web.nova(); x = diz(c, "pesquise mais sobre isso", origem); certo(n + "isso, sem assunto", x["pergunta"] and not saiu(x), x["resposta"])
    # coisa nao tem idade; familia nunca sai; assunto velho nao vale
    c = web.nova(); diz(c, "o que é um buraco negro?", origem); x = diz(c, "pesquise a idade dela", origem); certo(n + "coisa nao e gente", x["pergunta"] and not saiu(x), saiu(x))
    c = web.nova(); diz(c, QUEM, origem); diz(c, "minha filha nasceu ontem", origem); x = diz(c, "pesquise a idade dela", origem); certo(n + "familia nao sai", x["resposta"] == "De quem?" and not saiu(x), saiu(x))
    c = web.nova(); diz(c, QUEM, origem); agora = time.time; time.time = lambda: agora() + pedido.LEMBRA + 5
    x = diz(c, "pesquise a idade dela", origem); time.time = agora; certo(n + "depois de 5 minutos pergunta", x["resposta"] == "De quem?" and not saiu(x), (saiu(x), x["resposta"]))
    c = web.nova(); diz(c, QUEM, origem); diz(c, "esquece o que eu falei", origem, False); certo(n + "esqueceu", not c.ditas, c.ditas)
    c = web.nova(); diz(c, "minha senha é 123456", origem, False); certo(n + "senha nao fica", not c.ditas, c.ditas)
# uma origem nao usa o assunto da outra
c = web.nova(); diz(c, QUEM, "app"); x = diz(c, "pesquise a idade dela", "alexa"); certo("a Alexa nao ouve o assunto do app", x["pergunta"] and not saiu(x), saiu(x))
x = diz(c, "pesquise a idade dela", "microfone"); certo("app e voz sao a mesma conversa da casa", saiu(x) == ["a idade da ellen pompeo"], saiu(x))
for q in ("pesquisa isso", "procura essa música", "pesquise os lançamentos desse ano", "quantos anos ela tem?", "acende a luz dela"):
    certo("nao mexe em: " + q, not assunto.falta(q))
print(web.certas, "certas,", web.erros, "erradas", flush=True); __import__("os")._exit(web.erros > 0)
