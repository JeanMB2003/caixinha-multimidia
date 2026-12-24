"""Links da pagina: os da caixinha (links.json, que aqui so se le) mais o que a pessoa muda por aqui, guardado na pasta da Caixinha Web.

Um link da caixinha sem mudanca acompanha o de la. Mudar, esconder ou por em ordem vale so nesta pagina.
"""
import json
import os
import re
import threading
import uuid

GLIFOS = ("", "public", "smart_display", "dns", "home", "videocam", "storage", "router", "dashboard", "forum", "group", "code", "cloud", "shopping_cart", "mail", "settings", "star")
CORES = ("", "#E62117", "#F4511E", "#D96A00", "#388E3C", "#00897B", "#0288D1", "#1E88E5", "#3B5998", "#7B3FE4", "#B2387E", "#455A64")
MAX = 200


def endereco(t):
    """O que a pessoa escreveu vira um endereco, ou "" se nao serve."""
    t = t.strip() if isinstance(t, str) else ""
    if t and "://" not in t:
        t = "https://" + t
    m = re.fullmatch(r"https?://([\w-]+(?:\.[\w-]+)+|localhost|\[[0-9a-f:]+\])(:\d{1,5})?([/?#]\S*)?", t, re.I)
    return t if m and len(t) <= 2000 else ""


def curto(t, n):
    return " ".join(t.split())[:n] if isinstance(t, str) else ""


class Links:
    def __init__(self, pasta, da_caixinha):
        self.arq, self.da_caixinha, self.trava = f"{pasta}/links.json", da_caixinha, threading.Lock()
        self.d = {"meus": {}, "mudou": {}, "some": [], "ordem": []}
        try:
            with open(self.arq, encoding="utf8") as f:
                g = json.load(f)
            self.d.update({k: g[k] for k, v in self.d.items() if isinstance(g.get(k), type(v))})
        except (OSError, ValueError, AttributeError):
            pass

    def _la(self):
        return {str(s.get("id") or s["url"]): {"nome": curto(s.get("nome"), 40) or s["url"], "url": s["url"], "glifo": s.get("glifo") or "", "cor": s.get("cor") or "", "grupo": s.get("grupo") or ""}
                for p in self.da_caixinha().get("paginas", []) for s in p or [] if s and str(s.get("url", "")).lower().startswith(("http://", "https://"))}

    def lista(self):
        la, d = self._la(), self.d
        l = [{"id": i, **s, **d["mudou"].get(i, {}), "la": True} for i, s in la.items() if i not in d["some"]] + [{"id": i, **s, "la": False} for i, s in d["meus"].items()]
        vez = {i: n for n, i in enumerate(d["ordem"])}
        return sorted(l, key=lambda s: vez.get(s["id"], len(vez)))

    def escondidos(self):
        la = self._la()
        return sum(i in la for i in self.d["some"])

    def faz(self, p):
        """None se deu certo, ou (codigo, texto)."""
        op, i = p.get("op"), p.get("id")
        if i is not None and not isinstance(i, str):
            return 400, "Pedido inválido"
        with self.trava:
            d, la = json.loads(json.dumps(self.d)), self._la()
            if op == "salvar":
                url = endereco(p.get("url"))
                if not url:
                    return 400, "Esse endereço não serve"
                if p.get("glifo", "") not in GLIFOS or p.get("cor", "") not in CORES:
                    return 400, "Pedido inválido"
                s = {"nome": curto(p.get("nome"), 40) or re.sub(r"^https?://(www\.)?", "", url, flags=re.I).split("/")[0], "url": url, "glifo": p.get("glifo", ""), "cor": p.get("cor", ""), "grupo": curto(p.get("grupo"), 24)}
                if not i:
                    if len(d["meus"]) >= MAX:
                        return 409, "Já tem links demais"
                    d["meus"][uuid.uuid4().hex[:10]] = s
                elif i in d["meus"]:
                    d["meus"][i] = s
                elif i in la:      # guarda so o que ficou diferente: o resto continua acompanhando a caixinha
                    d["mudou"][i] = {k: v for k, v in s.items() if v != la[i][k]}
                else:
                    return 400, "Esse link não existe mais"
            elif op == "tirar" and (i in d["meus"] or i in la):
                if i in d["meus"]:
                    del d["meus"][i]
                elif i not in d["some"]:
                    d["some"].append(i)
                    d["mudou"].pop(i, None)
            elif op == "ordem" and isinstance(p.get("ids"), list) and len(p["ids"]) <= 2 * MAX and all(isinstance(x, str) and len(x) <= 2000 for x in p["ids"]):
                d["ordem"] = [x for x in dict.fromkeys(p["ids"]) if x in la or x in d["meus"]]
            elif op == "volta":
                d["some"] = []
            else:
                return 400, "Pedido inválido"
            with open(self.arq + ".tmp", "w", encoding="utf8") as f:
                json.dump(d, f, ensure_ascii=False)
            os.replace(self.arq + ".tmp", self.arq)
            self.d = d
        return None
