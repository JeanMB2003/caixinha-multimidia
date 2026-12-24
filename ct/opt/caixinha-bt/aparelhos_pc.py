"""Cadastro e ajustes dos aparelhos pelo app do Windows (/pc/aparelhos): adicionar por QR, nome, comodo e tipo, substituir e tirar.
So para PC pareado; a chave do aparelho nunca sai do motor, e adicionar a mao so existe na tela da caixinha.

  GET  aparelhos?v=<versao>&espera=<s>  -> {"ok", "erro", "v", "comodos", "cadastro", "aparelhos"}: cadastro inteiro so para o PC que comecou
  POST aparelhos {"faz": comeca | cancela | guarda | escolhe | prova | troca | desfaz | configura | tira | esquece | testa | olha | posicao, ...}
       {"erro", "ocupado": "caixinha" | "computador"}  ja ha um cadastro em outro lugar, e ele continua. So "mesmo_assim": true toma o lugar
       {"erro", "confirma": true}  faltou "certeza": true: trocar, desfazer, tirar, apagar e mexer no portao so depois de a pessoa confirmar
       {"erro", "acabou": true}    o cadastro venceu ou foi cancelado
"""
import re
import threading
import time

import casa_local as cl
from sistema_pc import Falha

SEM_NOTICIA = 90      # segundos sem o dono perguntar: cancela, para nao prender o cadastro dos outros
TIPOS = ("int", "lam", "tom", "cor", "cam", "out")
FALTA = {"brilho": "brilho", "tom": "tom de branco", "cor": "cor", "consumo": "medidor de consumo"}
FABRICA = r"(Tecla|Função) \d+|Ligar"


class Recusa(Falha):
    """Falha com um campo a mais, para a tela do PC saber o que mostrar."""
    def __init__(self, texto, **mais):
        super().__init__(texto)
        self.mais = mais


def fora(a):
    return not a.get("ligado") and bool(re.match("Fora da rede|A chave|Não respondeu", a.get("texto") or ""))


def estado(a):
    t = a.get("texto") or ""
    if a.get("ligado"):
        return "Respondendo"
    return next((s for p, s in (("Fora da rede", "Fora do ar"), ("A chave", "Precisa parear de novo"), ("Não respondeu", "Sem resposta"), ("Toque para ver", "Em repouso")) if t.startswith(p)), "Procurando…")


def teclas(a, ids):
    fs, ls = [f for f in a.get("funcoes") or [] if f.get("tecla")], {l["dp"]: l for l in a.get("luzes") or [] if l["dp"]}
    r, uma = [], len(fs or ls) == 1 and a["tipo"] != "out"
    for f in fs or ls.values():      # fora do ar o motor nao manda as funcoes: valem as luzes guardadas
        l = ls.get(f["dp"]) or {}
        n = f["nome"] if fs else re.sub(r"^(tecla|função) (\d+)$", lambda m: f"{m[1].capitalize()} {m[2]}", f["nome"].removeprefix(a["nome"] + " "))
        r.append({"dp": f["dp"], "id": ids.get(l.get("num"), ""), "nome": l.get("nome") or a["nome"] if uma else n, "sem_nome": not uma and f.get("uso") != "nao" and bool(re.fullmatch(FABRICA, n)),
                  "area": f.get("area") or l.get("area") or "", "apelidos": f.get("apelidos") or [], "uso": f.get("uso") or "luz", "v": f["v"] if isinstance(f.get("v"), bool) else None})
    return r


def medidas(a):
    return [[str(f["v"])[:1].upper() + str(f["v"])[1:], f["nome"]] for f in a.get("funcoes") or [] if f["k"] == "le"]


def um(a, ids, aviso):
    f = next((f for f in a.get("funcoes") or [] if f["dp"] == "16" and f["k"] == "liga" and not f.get("tecla")), None)
    r = {"ref": a["ref"], "nome": a["nome"], "area": a.get("area") or "", "tipo": a["tipo"], "ligado": bool(a.get("ligado")), "fora": fora(a), "estado": estado(a),
         **{k: bool(a.get(k)) for k in ("pronto", "conhecido", "inverte", "trocado", "sugere")}, "pergunta": cl.pergunta(a), "teclas": teclas(a, ids),
         "esperando": [{"num": l["num"], "nome": l["nome"]} for l in a.get("luzes") or [] if not l["dp"]], "fundo": {"dp": "16", "v": f["v"]} if f else None,
         "medidas": medidas(a), "apertou": a.get("mexeu") or None, "posicoes": a.get("posicoes") or []}
    if a["tipo"] == "cam":
        r.update(pontos=bool(a.get("pontos")), salvando=bool(a.get("salvando")), aviso=aviso)
    return r


class Aparelhos:
    def __init__(self, casa):
        """casa: casa_local.Local, com pede() e ao_estado."""
        self.casa, self.cond, self.v, self.e = casa, threading.Condition(threading.RLock()), int(time.time() * 1000), {}
        self.c, self.erros, self.pos = None, {}, ""      # c = {"dono", "visto", "andou"}: cadastro comecado por um PC; erros {dono: texto}; pos = camera do ultimo pedido de posicao
        casa.ao_estado = self._chegou
        self._chegou(casa._motor if casa.ok else None)
        threading.Thread(target=self._vigia, daemon=True).start()

    def _chegou(self, e):
        with self.cond:
            if e is None:
                if self.c:
                    self.erros[self.c["dono"]], self.c = "A caixinha perdeu contato com os aparelhos", None
                self.e = {**self.e, "fase": "", "qr": "", "achados": [], "troca": {}, "meus": [{**a, "ligado": False, "texto": "Não respondeu"} for a in self.e.get("meus") or []]}
            else:
                self.e = e
                if self.c:
                    if e.get("fase"):
                        self.c["andou"] = True
                    elif self.c["andou"]:      # guardou, venceu, ou cancelaram em outro lugar
                        self.erros[self.c["dono"]], self.c = e.get("erro") or "", None
            self.v += 1
            self.cond.notify_all()

    def _vigia(self):
        while True:
            time.sleep(5)
            with self.cond:
                if self.c and time.monotonic() - self.c["visto"] > SEM_NOTICIA:
                    self.casa.pede(faz="cancela"); self.erros.pop(self.c["dono"], None); self.c = None

    # -- ler
    def _visto(self, eu):
        if self.c and self.c["dono"] == eu:
            self.c["visto"] = time.monotonic()

    def _ocupado(self, eu):
        """Onde ja estao adicionando, se nao for este PC. "trocado" e so a tela de pronto: nao prende ninguem."""
        if self.c:
            return "" if self.c["dono"] == eu else "computador"
        return "caixinha" if self.e.get("fase") not in ("", None, "trocado") else ""

    def le(self, eu, v=None, espera=0):
        fim = time.monotonic() + min(espera, 25)
        with self.cond:
            self._visto(eu)
            while str(self.v) == str(v) and time.monotonic() < fim:
                self.cond.wait(max(.01, fim - time.monotonic()))
            self._visto(eu)
            ids, ms = {l[1]: e for e, l in list(self.casa._luz.items())}, self.e.get("meus") or []
            erro = self.e.get("erro") or ""
            return {"ok": self.casa.ok, "erro": "" if self.casa.ok else "A caixinha perdeu contato com os aparelhos", "v": self.v,
                    "comodos": sorted({x for a in ms for x in [a.get("area"), *(l.get("area") for l in a.get("luzes") or [])] if x}), "cadastro": self._cadastro(eu),
                    "aparelhos": [um(a, ids, erro if a["ref"] == self.pos else "") for a in ms]}

    def _cadastro(self, eu):
        e, meu = self.e, bool(self.c and self.c["dono"] == eu)
        if not meu:
            o = self._ocupado(eu)
            return {"ativo": bool(o), "meu": False, "onde": o, **({"erro": self.erros[eu]} if self.erros.get(eu) else {})}
        t = e.get("troca") or {}
        a = next((a for a in e.get("meus") or [] if a["ref"] == t.get("ref")), None)
        r = {"ativo": True, "meu": True, "onde": "computador", "fase": e.get("fase") or "pede", "erro": (e.get("erro") or "") if self.c["andou"] else "", "lugar": t.get("ref") or "", "qr": e.get("qr") or "",
             "achados": [{**{k: x.get(k) for k in ("ref", "nome", "tipo")}, **{k: bool(x.get(k)) for k in ("rede", "pode", "guardado", "central")}, "motivo": x.get("motivo") or "", "igual": x.get("igual") or ""} for x in e.get("achados") or []], "troca": None}
        if a:
            r["troca"] = {"ref": t["ref"], "mesma": bool(t.get("mesma")), "nome": t.get("nome") or "", "tipo": t.get("tipo") or "", "ligado": bool(t.get("ligado")), "estado": estado(t) if t.get("nome") else "", "teclas": t.get("teclas") or [], "mapa": t.get("mapa") or {},
                          "luzes": [{k: l[k] for k in ("num", "nome", "area")} for l in a.get("luzes") or []], "tem": t.get("tem") or [], "falta": [FALTA.get(k, k) for k in t.get("falta") or []], "acesas": t.get("acesas") or []}
        return r

    # -- pedir
    def _manda(self, **m):
        erro = self.casa.pede(**m)
        if erro:
            raise Falha(erro)

    def _espera(self, certo, s=4, nao="A caixinha não confirmou. Confira antes de tentar de novo"):
        """Espera o motor contar que fez. certo(estado): verdadeiro quando feito; pode levantar Falha."""
        fim, ini = time.monotonic() + s, self.v
        while not (self.v > ini and certo(self.e)):
            r = fim - time.monotonic()
            if r <= 0:
                raise Falha(nao)
            self.cond.wait(r)

    def _meu(self, ref, tipo=None):
        a = next((a for a in self.e.get("meus") or [] if a["ref"] == ref), None)
        if not a or tipo and a["tipo"] != tipo:
            raise Falha("Esse aparelho não está mais na Casa")
        return a

    def _certeza(self, d):
        if d.get("certeza") is not True:
            raise Recusa("Confirme antes", confirma=True)

    def _dono(self, eu, *fases):
        if not self.c or self.c["dono"] != eu or self.e.get("fase") not in fases:
            raise Recusa("Esse cadastro acabou. Comece de novo", acabou=True)

    def _livre(self, eu):
        o = self._ocupado(eu)
        if o:
            raise Recusa("Já estão adicionando em outro lugar", ocupado=o)

    def faz(self, eu, d):
        f = {k[2:]: getattr(self, k) for k in dir(self) if k.startswith("p_")}.get(d.get("faz"))
        if d.get("faz") == "amao":
            raise Falha("Adicionar à mão é só na tela da caixinha")
        if not f:
            raise ValueError
        with self.cond:
            self._visto(eu)
            return {"ok": True, **(f(eu, d) or {})}

    def p_comeca(self, eu, d):
        codigo, lugar = str(d.get("codigo") or "").strip(), str(d.get("lugar") or "")
        if not re.fullmatch(r"[A-Za-z0-9]{4,20}", codigo):
            raise Falha("O código tem só letras e números")
        if lugar:
            self._meu(lugar)
        if d.get("mesmo_assim") is not True:
            self._livre(eu)
        self._manda(faz="cancela")      # tambem limpa o erro de antes
        if self.c and self.c["dono"] != eu:
            self.erros[self.c["dono"]] = "Começaram outro cadastro em outro lugar"
        self.erros.pop(eu, None); self.pos = ""
        self.c = {"dono": eu, "visto": time.monotonic(), "andou": False}
        try:
            self._manda(faz="qr", codigo=codigo, lugar=lugar)
            self._espera(lambda e: e.get("fase") and self.c or self._recusou(e))
        except Falha:
            self.c = None
            raise

    def p_cancela(self, eu, d):
        self.erros.pop(eu, None)
        if self.c and self.c["dono"] == eu:
            self.c = None      # antes de mandar: o fim nao e um erro
            self._manda(faz="cancela")
            self._espera(lambda e: not e.get("fase"))

    def p_guarda(self, eu, d):
        self._dono(eu, "achados")
        refs, antes = [str(r) for r in d["refs"]], {a["ref"] for a in self.e["meus"]}
        if not {x["ref"] for x in self.e["achados"] if x["pode"] and not x["guardado"]} & set(refs):
            raise Falha("Marque um aparelho")
        self._manda(faz="guarda", refs=refs)
        self._espera(lambda e: not e.get("fase"))
        return {"novos": [a["ref"] for a in self.e["meus"] if a["ref"] not in antes]}

    def p_escolhe(self, eu, d):
        self._dono(eu, "achados", "confere")
        novo = str(d.get("novo") or "")
        self._manda(faz="escolhe", novo=novo)
        self._espera(lambda e: e.get("fase") == ("confere" if novo else "achados"), nao="Esse aparelho não serve no lugar do outro")

    def p_prova(self, eu, d):
        self._dono(eu, "confere")
        if not isinstance(d.get("v"), bool):
            raise ValueError
        self._manda(faz="prova", dp=str(d.get("dp")), v=d["v"])

    def p_troca(self, eu, d):
        self._dono(eu, "confere"); self._certeza(d)
        m = d.get("mapa")
        if m is not None and not isinstance(m, dict):
            raise ValueError
        self._manda(faz="troca", mapa=m)
        self._espera(lambda e: e.get("fase") == "trocado" or self._recusou(e))

    @staticmethod
    def _recusou(e):
        if e.get("erro"):
            raise Falha(e["erro"])

    def p_desfaz(self, eu, d):
        a = self._meu(d.get("ref"))
        if not a.get("trocado"):
            raise Falha("Não há troca para desfazer")
        self._certeza(d); self._livre(eu)      # no motor, desfazer cancela o cadastro em andamento
        self._manda(faz="desfaz", ref=a["ref"])
        self._espera(lambda e: not self._meu(a["ref"]).get("trocado") or self._recusou(e))

    def p_configura(self, eu, d):
        a = self._meu(d.get("ref"))
        m = {"ref": a["ref"], **{k: " ".join(d[k].split())[:n] for k, n in (("nome", 60), ("area", 40)) if k in d}, **{k: d[k] for k in ("inverte", "pronto") if isinstance(d.get(k), bool)}}
        if m.get("nome") == "":
            raise Falha("Escreva um nome")
        if "tipo" in d:
            if d["tipo"] not in TIPOS:
                raise ValueError
            m["tipo"] = d["tipo"]
        if d.get("teclas"):
            tem, m["teclas"] = {f["dp"] for f in (a.get("funcoes") or []) if f.get("tecla")} | {l["dp"] for l in a.get("luzes") or [] if l["dp"]}, {}
            for dp, x in d["teclas"].items():
                if dp not in tem or "uso" in x and x["uso"] not in ("luz", "tomada", "nao"):
                    raise ValueError
                m["teclas"][dp] = {k: x[k] if k in ("uso", "apelidos") else " ".join(x[k].split())[:60] for k in ("nome", "area", "apelidos", "uso") if k in x}
        if len(m) < 2:
            raise ValueError
        self._manda(faz="configura", **m)
        self._espera(lambda e: self._ficou(self._meu(a["ref"]), m))

    @staticmethod
    def _ficou(a, m):
        ls = {**{l["dp"]: l for l in a.get("luzes") or []}, **{f["dp"]: f for f in a.get("funcoes") or [] if f.get("tecla")}}
        return all(a.get(k) == m[k] for k in ("nome", "area", "tipo", "inverte", "pronto") if k in m) and all(
            dp not in ls or ("uso" not in x or ls[dp].get("uso", x["uso"]) == x["uso"]) and (not x.get("nome") or ls[dp]["nome"] == x["nome"]) for dp, x in (m.get("teclas") or {}).items())

    def p_tira(self, eu, d):
        a = self._meu(d.get("ref"))
        self._certeza(d)
        if (self.e.get("troca") or {}).get("ref") == a["ref"]:
            self._livre(eu)      # estao trocando justo este
        self._manda(faz="tira", ref=a["ref"])
        self._espera(lambda e: all(x["ref"] != a["ref"] for x in e["meus"]))

    def p_esquece(self, eu, d):
        a, num = self._meu(d.get("ref")), d.get("num")
        if num not in [l["num"] for l in a.get("luzes") or [] if not l["dp"]]:
            raise Falha("Essa luz não está mais esperando")
        self._certeza(d)
        self._manda(faz="esquece", ref=a["ref"], num=num)
        self._espera(lambda e: all(l["num"] != num for l in self._meu(a["ref"])["luzes"]))

    def p_testa(self, eu, d):
        a, v = self._meu(d.get("ref")), d.get("v")
        f = next((f for f in a.get("funcoes") or [] if f["dp"] == str(d.get("dp"))), None)
        if a["tipo"] == "cam" or not (f and (f["k"] == "liga" and isinstance(v, bool) or f["k"] == "cortina" and v in ("open", "stop", "close"))):
            raise ValueError
        if not a.get("ligado"):
            raise Falha(a["nome"] + ": não respondeu")
        if f["k"] == "cortina" and v != "stop" and cl.pergunta(a):
            self._certeza(d)
        self._manda(faz="manda", ref=a["ref"], dp=f["dp"], v=v)

    def p_olha(self, eu, d):
        self._manda(faz="olha", ref=self._meu(d.get("ref"))["ref"])

    def p_posicao(self, eu, d):
        a, quer = self._meu(d.get("ref"), "cam"), d.get("quer")
        if quer not in ("salva", "guarda", "troca", "certo", "apaga", "esquece", "vai"):
            raise ValueError
        m = {"ref": a["ref"], "quer": quer, **{k: str(d[k]) for k in ("id", "v", "nome") if d.get(k) is not None}, **({"apelidos": d["apelidos"]} if d.get("apelidos") else {})}
        if m.get("id") and m["id"] not in [p["id"] for p in a.get("posicoes") or []]:
            raise Falha("Essa posição não existe mais")
        if quer in ("troca", "certo", "esquece") and not m.get("id") or quer in ("apaga", "vai") and not (m.get("id") or m.get("v")):
            raise ValueError
        if quer in ("troca", "apaga", "esquece"):
            self._certeza(d)
        if a.get("salvando") and quer != "vai":
            raise Falha("Um instante: a câmera ainda está salvando")
        self.pos = a["ref"]
        self._manda(faz="ponto", **m)
        if quer in ("salva", "guarda"):      # nome repetido ou numero ja usado: o motor diz na hora
            self._espera(lambda e: self._meu(a["ref"]).get("salvando") or self._recusou(e) or True)
