"""A pesquisa como ferramenta da IA: ela pede, e aqui se confere antes de qualquer coisa sair de casa.
So vale para pergunta sobre o mundo. Pedido da casa, assunto da pessoa ou da familia e segredo nunca viram pesquisa."""
import re

import assunto
import busca
from memoria import SEGREDO
from texto import arruma, plano

FERRAMENTA = {"type": "function", "function": {
    "name": "pesquisar", "description": "Pesquisa na internet. Use para qualquer pergunta sobre pessoas, lugares, datas, números, notícias, preços ou fatos, mesmo que você ache que sabe",
    "parameters": {"type": "object", "properties": {"texto": {"type": "string", "description": "O que pesquisar, completo, com o nome da pessoa ou da coisa"}}, "required": ["texto"]}}}


LIGA = {"sobre", "para", "pelo", "pela", "qual", "quais", "quem", "quando", "onde", "quantos", "quantas", "quanto", "quanta", "como", "esta", "esse", "essa", "este", "foram", "tinha", "mesmo", "agora", "entao", "dele", "dela", "deles", "delas", "nele", "nela", "eles", "elas", "isso", "nesse", "nessa", "desse", "dessa", "disso", "tambem", "mais", "tudo", "que", "tem", "com", "uma", "uns", "dos", "das", "nos", "nas", "por", "foi", "era", "sao", "meu", "ele", "ela", "pra", "ainda"}


def raizes(t):
    """O comeco das palavras que dizem alguma coisa: "lançado" e "lançamento" contam como a mesma. Le o texto todo: arruma() corta em 400 letras, e a conversa passa disso."""
    return {w[:4] for w in re.findall(r"\w+", plano(t)) if len(w) > 2 and w not in LIGA}


def _pessoal(p):
    p = re.sub(busca.CHAMA, "", p)
    return bool(busca.DAQUI.search(p) or assunto.FAMILIA.search(p) or SEGREDO.search(p))


def separa(chamadas, dito, antes=()):
    """-> (o que pesquisar ou "", as outras chamadas). dito: a frase; antes: as mensagens que a IA viu.
    A IA ve a conversa inteira, entao palavra que so apareceu numa fala pessoal nao pode ir junto."""
    resto = [c for c in chamadas if c[0] != "pesquisar"]
    pedidas = [a["texto"] for n, a in chamadas if n == "pesquisar" and isinstance(a, dict) and isinstance(a.get("texto"), str)]
    q = arruma(pedidas[0])[:120] if pedidas else ""
    if not q or resto or _pessoal(plano(dito)):
        return "", resto
    d = re.sub(busca.JA, "", plano(dito))
    if not raizes(q) & raizes(dito) and "?" not in dito and not busca.PERGUNTA.search(re.sub(busca.CHAMA, "", d)) and not assunto.PRONOME.search(d):      # "obrigado": a IA repetia a pesquisa de antes
        return "", resto
    if assunto.PRONOME.search(plano(q)):      # "idade dela": a IA esqueceu o nome
        a = assunto.recente([m["content"] for m in antes if m.get("role") == "user" and m.get("content")], q)
        if not a:
            return "", resto
        q = assunto.completa(q, a)[:120]
    if _pessoal(plano(q)):
        return "", resto
    dela, livres, minha = set(), set(plano(arruma(dito)).split()), False
    for m in antes:
        p = plano(arruma(m.get("content") or ""))
        if m.get("role") == "user":
            minha = _pessoal(p)
        (dela if minha else livres).update(p.split())
    return ("" if any(len(w) > 2 and w in dela and w not in livres for w in plano(q).split() if w not in ("quem", "qual", "que", "para", "com", "uma", "tem", "dos", "das")) else q), resto


def pergunta(dito):
    """A IA disse que nao sabe e nao pediu a pesquisa: "existe mesmo um cantor chamado Fulano?" -> o que pesquisar, ou ""."""
    p = plano(arruma(dito))
    return arruma(dito)[:120] if "?" in dito and len(p.split()) > 3 and not _pessoal(p) and not busca.solta(p) else ""
