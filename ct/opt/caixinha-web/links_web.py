"""Links: uma lista so para a caixinha, esta pagina e o app do Windows.

A lista se le do links.json da caixinha. Quem grava e ela: aqui so se pede, em 127.0.0.1:8095/links (o contrato de /pc/links).
Caixinha antiga (404 ou sem "v": 2) ou muda: a lista aparece e a mudanca e recusada, sem fingir que salvou.
"""
import json
import os
import re
import threading
import time

GLIFOS = ("", "public", "smart_display", "dns", "home", "videocam", "storage", "router", "dashboard", "forum", "group", "code", "cloud", "shopping_cart", "mail", "settings", "star")
CORES = ("", "#E62117", "#F4511E", "#D96A00", "#388E3C", "#00897B", "#0288D1", "#1E88E5", "#3B5998", "#7B3FE4", "#B2387E", "#455A64")
MAX = 200
VELHA = "A caixinha ainda não deixa mudar os links por aqui. Nada foi salvo"
MUDA = "A caixinha não respondeu. Nada foi salvo"


def endereco(t):
    """O que a pessoa escreveu vira um endereco, ou "" se nao serve."""
    t = t.strip() if isinstance(t, str) else ""
    if t and "://" not in t:
        t = "https://" + t
    m = re.fullmatch(r"https?://([\w-]+(?:\.[\w-]+)+|localhost|\[[0-9a-f:]+\])(:\d{1,5})?([/?#]\S*)?", t, re.I)
    return t if m and len(t) <= 2000 else ""


def curto(t, n):
    return " ".join(t.split())[:n] if isinstance(t, str) else ""


def igual(u):
    """O mesmo endereco escrito de outro jeito: maiuscula no nome do site e barra no fim nao contam."""
    m = re.fullmatch(r"(https?://[^/?#]*)(.*)", u, re.I | re.S)
    return (m[1].lower() + m[2]).rstrip("/") if m else u


class Links:
    """manda(corpo): (situacao, resposta) da caixinha; None le a lista; situacao 0 e sem resposta. trocou({velho: novo}): ids que mudaram ao juntar."""

    def __init__(self, pasta, da_caixinha, manda, trocou=lambda ids: None):
        self.arq, self.da_caixinha, self.manda, self.trocou, self.trava = f"{pasta}/links.json", da_caixinha, manda, trocou, threading.Lock()
        self.meus = {}      # os que so existiam nesta pagina: entram na caixinha uma vez e o arquivo deixa de valer
        try:
            with open(self.arq, encoding="utf8") as f:
                g = json.load(f).get("meus")
            self.meus = {str(i): {"nome": curto(s.get("nome"), 40), "url": s["url"], "glifo": s.get("glifo") or "", "cor": s.get("cor") or "", "grupo": s.get("grupo") or ""} for i, s in g.items() if endereco(s.get("url"))}
        except (OSError, ValueError, AttributeError, KeyError):
            pass
        if self.meus:
            threading.Thread(target=self._insiste, daemon=True).start()

    def _insiste(self):
        espera = 5
        while self.meus:
            with self.trava:
                self._junta()
            if self.meus:
                time.sleep(espera)
                espera = min(600, espera * 2)

    def _la(self):
        return [{"id": str(s.get("id") or s["url"]), "nome": curto(s.get("nome"), 40) or s["url"], "url": s["url"], "glifo": s.get("glifo") or "", "cor": s.get("cor") or "", "grupo": s.get("grupo") or ""}
                for p in self.da_caixinha().get("paginas", []) for s in p or [] if s and str(s.get("url", "")).lower().startswith(("http://", "https://"))]

    def lista(self):
        la = self._la()
        tem = {igual(s["url"]) for s in la}
        return la + [{"id": i, **s} for i, s in list(self.meus.items()) if igual(s["url"]) not in tem]

    def _pede(self, corpo=None):
        """None se a caixinha fez, ou (codigo, texto). A lista nova fica em self.veio."""
        s, r = self.manda(corpo)
        r = r if isinstance(r, dict) else {}
        if s == 200 and r.get("v") == 2 and isinstance(r.get("links"), list):
            self.veio = [x for x in r["links"] if isinstance(x, dict)]
            return None
        if s in (200, 404):
            return 409, VELHA
        if s in (400, 409, 413):
            return 409, curto(r.get("erro"), 120) or "A caixinha não aceitou. Nada foi salvo"
        return 502, MUDA if corpo is None or s else "A caixinha não confirmou. Confira a lista antes de tentar de novo"

    def _junta(self):
        """Uma vez so: depois disto o arquivo daqui nao vale mais, e um link apagado nao volta por ele."""
        if not self.meus:
            return None
        e = self._pede() or self._pede({"op": "juntar", "links": [{k: v for k, v in s.items() if v} for s in self.meus.values()]})
        if e:
            return e
        por = {igual(str(x.get("url"))): str(x.get("id")) for x in self.veio}
        ids = {i: por[igual(s["url"])] for i, s in self.meus.items() if igual(s["url"]) in por}
        if len(ids) < len(self.meus):      # nao entrou tudo: nao da para largar o que ficou de fora
            return 502, "A caixinha não juntou todos os links"
        self.trocou(ids)
        os.replace(self.arq, self.arq + ".antes")
        self.meus, self.ids = {}, ids
        print(f"[links] {len(ids)} da pagina entraram na lista da caixinha", flush=True)
        return None

    ids = {}

    def faz(self, p):
        """None se deu certo, ou (codigo, texto)."""
        op, i = p.get("op"), p.get("id")
        if i is not None and not isinstance(i, str) or op not in ("salvar", "tirar", "ordem"):
            return 400, "Pedido inválido"
        if op == "salvar":
            url = endereco(p.get("url"))
            if not url:
                return 400, "Esse endereço não serve"
            if p.get("glifo", "") not in GLIFOS or p.get("cor", "") not in CORES:
                return 400, "Pedido inválido"
            corpo = {"op": op, "url": url, "nome": curto(p.get("nome"), 40) or re.sub(r"^https?://(www\.)?", "", url, flags=re.I).split("/")[0], **{k: p[k] for k in ("glifo", "cor") if k in p}, **({"grupo": curto(p["grupo"], 24)} if "grupo" in p else {})}
        elif op == "tirar":
            if p.get("sim") is not True:      # some da caixinha, daqui e do computador
                return 409, "Confirme antes"
            corpo = {"op": op}
        else:
            l = p.get("ids")
            if not (isinstance(l, list) and len(l) <= 2 * MAX and all(isinstance(x, str) and len(x) <= 2000 for x in l)):
                return 400, "Pedido inválido"
        with self.trava:
            e = self._junta() or self._pede()      # antes de mudar: a caixinha antiga perderia cor, icone e grupo
            if e:
                return e
            tem = {str(x.get("id")) for x in self.veio}
            if op == "ordem":
                corpo = {"op": op, "ids": [x for x in dict.fromkeys(self.ids.get(x, x) for x in l) if x in tem]}
            elif i:
                corpo["id"] = self.ids.get(i, i)
                if corpo["id"] not in tem:
                    return 400, "Esse link não existe mais"
            elif op == "tirar":
                return 400, "Pedido inválido"
            elif len(tem) >= MAX and igual(url) not in {igual(str(x.get("url"))) for x in self.veio}:
                return 409, "Já tem links demais"
            return self._pede(corpo)
