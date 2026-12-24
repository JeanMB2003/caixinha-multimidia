"""O arquivo dos links (links.json), um so para a tela da caixinha, o app do Windows e a Caixinha Web.

Dois programas gravam nele (a tela e o caixinha-bt). Por isso toda mudanca passa por muda(): trava, le de novo, muda e grava.
O formato e o da interface antiga: "paginas" de 24, com None nos lugares vazios. Campo que este modulo nao conhece fica como esta.
"""
import contextlib
import fcntl
import json
import os
import re
import time
import uuid
from urllib.parse import urlsplit

N, MAX = 24, 1000
CAMPOS = ("nome", "url", "glifo", "cor", "grupo")


class Erro(Exception):
    """Pedido que nao serve, com a frase pronta para a tela."""


@contextlib.contextmanager
def trava(arq, espera=3):
    with open(arq + ".trava", "a") as f:
        fim = time.monotonic() + espera
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > fim:
                    raise OSError("links.json ocupado") from None
                time.sleep(.02)
        yield


def _le(arq):
    try:
        with open(arq, encoding="utf8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except FileNotFoundError:
        return {}


def serve(url):
    """So endereco de site. O nome da maquina pode ser curto, como http://nas:8080."""
    try:
        u = urlsplit(url)
        u.port      # noqa: B018 - porta que nao e numero da erro aqui
        return u.scheme.lower() in ("http", "https") and bool(u.hostname) and not re.search(r"\s", url) and len(url) <= 2000
    except (ValueError, AttributeError, TypeError):
        return False


def mesmo(url):
    """https://X.com e https://x.com/ sao o mesmo lugar."""
    u = urlsplit(url)
    porta = u.port if u.port not in (None, {"http": 80, "https": 443}.get(u.scheme.lower())) else ""
    return (u.scheme.lower(), u.hostname, porta, u.path if u.path != "/" else "", u.query, u.fragment)


def nome_de(url):
    h = (urlsplit(url).hostname or "").removeprefix("www.")
    return h if h.replace(".", "").isdigit() else h.split(".")[0].capitalize()


def _plana(d):
    """Os links em fila, todos com id. O id inventado e sempre o mesmo para o mesmo link, mesmo antes de gravar."""
    l, ja = [], set()
    for s in (s for p in d.get("paginas") or [] for s in p or []):
        if not isinstance(s, dict) or not serve(s.get("url")):
            continue
        s, n = dict(s), 0
        i = str(s.get("id") or "")
        while not i or i in ja:
            i = uuid.uuid5(uuid.NAMESPACE_URL, f"{s['url']} {n}").hex[:10]
            n += 1
        s["id"] = i
        s["nome"] = s.get("nome") or nome_de(s["url"])
        ja.add(i)
        l.append(s)
    return l


def lista(arq):
    return _plana(_le(arq))


def muda(arq, f):
    """f(lista de agora) -> lista nova. Devolve a que ficou. Arquivo estragado da erro, em vez de virar uma lista vazia."""
    with trava(arq):
        d = _le(arq)
        antes = _plana(d)
        l = f([dict(s) for s in antes])
        if l != antes:
            pg = [l[i:i + N] for i in range(0, len(l), N)] or [[]]
            pg[-1] = pg[-1] + [None] * (N - len(pg[-1]))
            with open(arq + ".tmp", "w", encoding="utf8") as g:
                json.dump({**d, "paginas": pg}, g, ensure_ascii=False)
                g.flush()
                os.fsync(g.fileno())
            os.replace(arq + ".tmp", arq)
        return l


def junta3(base, meu, agora):
    """A tela mudou de "base" para "meu", e enquanto isso o arquivo virou "agora": aplica so o que a tela mudou."""
    b, a, m = ({s["id"]: s for s in l} for l in (base, agora, meu))
    r = []
    for s in meu:
        i = s["id"]
        if i in b and i not in a:
            if s == b[i]:
                continue      # apagaram la fora, e aqui ninguem mexeu nele
            r.append(s)
            continue
        velho, novo = b.get(i, {}), dict(a.get(i, {}))
        for k in {*velho, *s}:
            if s.get(k) != velho.get(k):
                if k in s:
                    novo[k] = s[k]
                else:
                    novo.pop(k, None)
        r.append(novo)
    r += [s for s in agora if s["id"] not in m and s["id"] not in b]
    if [i for i in m if i in b] == [i for i in b if i in m]:      # a tela nao trocou a ordem: vale a do arquivo
        vez = {s["id"]: n for n, s in enumerate(agora)}
        r.sort(key=lambda s: vez.get(s["id"], len(vez)))
    return r


# ---- os pedidos de fora (/pc/links)
def _texto(v, n):
    return " ".join(str(v or "").split())[:n]


def _limpa(d):
    """So os campos que vieram, conferidos."""
    r = {}
    if "url" in d:
        r["url"] = str(d.get("url") or "").strip()
        if r["url"] and "://" not in r["url"]:
            r["url"] = "https://" + r["url"]
        if not serve(r["url"]):
            raise Erro("Endereço inválido")
    if "nome" in d:
        r["nome"] = _texto(d["nome"], 40)
    if "grupo" in d:
        r["grupo"] = _texto(d["grupo"], 24)
    for k, forma in (("glifo", r"[a-z0-9_]{0,40}"), ("cor", r"(#[0-9A-Fa-f]{6})?")):
        if k in d:
            r[k] = str(d[k] or "")
            if not re.fullmatch(forma, r[k]):
                raise Erro("Pedido inválido")
    return r


def _poe(l, d, so_novo=False):
    x = _limpa(d)
    velho = next((s for s in l if d.get("id") and s["id"] == d["id"]), None)
    if not velho and x.get("url"):
        velho = next((s for s in l if mesmo(s["url"]) == mesmo(x["url"])), None)
        if velho:
            x.pop("url")
    if velho:
        if so_novo:
            return
        if x.get("nome") == "":
            x["nome"] = nome_de(x.get("url") or velho["url"])
        velho.update(x)
        for k in ("glifo", "cor", "grupo"):
            if velho.get(k) == "":
                del velho[k]
        return
    if not x.get("url"):
        raise Erro("Esse link não existe mais")
    if len(l) >= MAX:
        raise Erro("Já tem links demais")
    l.append({"id": uuid.uuid4().hex[:10], "nome": x.get("nome") or nome_de(x["url"]), "url": x["url"], "glifo": x.get("glifo") or "public", **{k: x[k] for k in ("cor", "grupo") if x.get(k)}})


def pedido(arq, d):
    op = d.get("op")

    def f(l):
        if op == "salvar":
            _poe(l, d)
        elif op == "tirar":
            l = [s for s in l if s["id"] != d.get("id")]
        elif op == "ordem" and isinstance(d.get("ids"), list):
            vez = {i: n for n, i in reversed(list(enumerate(d["ids"]))) if isinstance(i, str)}
            l.sort(key=lambda s: vez.get(s["id"], len(d["ids"])))
        elif op == "juntar" and isinstance(d.get("links"), list):
            for x in d["links"][:MAX]:
                try:
                    _poe(l, {**{k: x[k] for k in CAMPOS if k in x}, "url": x.get("url")}, so_novo=True)
                except (Erro, AttributeError, TypeError):      # um que nao serve nao derruba os outros
                    continue
        else:
            raise Erro("Pedido inválido")
        return l
    return muda(arq, f)


def para_fora(l):
    return {"links": [{k: s.get(k) or "" for k in ("id", *CAMPOS)} for s in l], "v": 2}
