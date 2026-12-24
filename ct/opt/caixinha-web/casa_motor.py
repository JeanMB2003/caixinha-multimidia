"""A casa direto pelo motor de dispositivos (/opt/dispositivos), sem o Home Assistant.

Le o que o motor conta em "luzes" e devolve a mesma lista que a pagina ja conhece; o id e o num da luz, que nao muda ao renomear ou substituir.
O estado do motor tem QR, historico e modelo dos aparelhos: daqui so saem os campos montados em _uma().
"""
import collections
import json
import os
import re
import socket
import sys
import threading
import time
import unicodedata

sys.path.append(os.environ.get("CXWEB_MULTI", "/opt/multimidia"))
import casa_local  # noqa: E402  so as contas de brilho, tom e cor: as mesmas da tela da caixinha e do app do Windows

SOQUETE = os.environ.get("CXWEB_MOTOR", "/run/dispositivos/motor.sock")
FALTA = [{"nome": "Portões", "icone": "garage"}, {"nome": "Energia", "icone": "bolt"}, {"nome": "Sensores", "icone": "sensors"}]      # o motor ainda nao tem

LADOS = {"cima": "1", "direita": "3", "baixo": "5", "esquerda": "7"}
# o que incomoda ou deixa a casa sem vigia so vai com o sim da pessoa. As mesmas do Quiron (quiron/opcoes.py). Desligar a sirene vai sempre direto
ANTES = {("159", True): "A sirene faz barulho alto. Para parar, é só desligar aqui mesmo.", ("105", True): "No modo privado a imagem da câmera some, nas gravações também.",
         ("134", False): "Sem perceber movimento, a câmera para de vigiar.", ("139", False): "Sem perceber som, a câmera para de avisar barulhos."}
DORME = "Toque para ver"      # o que o motor diz da camera que ninguem esta olhando (fio.py)


def abre():
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(5)
    s.connect(SOQUETE)
    return s


def plano(t):
    return unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()


def _uma(a, l, vivo):
    """Uma luz ou tomada. Fora do ar vai como apagada e "fora": o ultimo valor visto nao e o de agora."""
    fora = not (vivo and l.get("ligado") and l.get("dp") and isinstance(l.get("v"), bool))
    fs = _funcoes(a)
    b, tom = fs.get("brilho"), fs.get("tom")
    gasto = casa_local.Local._gasto(a) if a.get("tipo") == "tom" and l.get("v") is True and not fora and len(a["luzes"]) == 1 else ""
    return {"id": l["num"], "consumo": gasto, "nome": str(l.get("nome") or "Sem nome"), "puro": str(l.get("nome") or ""), "area": str(l.get("area") or ""), "on": not fora and l["v"], "fora": fora, "tm": l.get("uso") == "tomada", "fixa": False,
            "regula": bool(b) and not fora, "brilho": max(1, b["v"]) if b and isinstance(b.get("v"), int) else 0, "quente": bool(tom), "colorida": "cor" in fs,
            "tom": tom["v"] / 100 if tom and isinstance(tom.get("v"), int) else None, "cor": "" if fora or "cor" not in fs else casa_local.cor(casa_local.Local._um("light.", l, fs)["attributes"])}


def _funcoes(a):
    return {f["k"]: f for f in a.get("funcoes") or []} if a.get("tipo") == "lam" else {}


def ajuste(fs, d):
    """O pedido da pagina -> (o que muda, valor no motor), ou None se ele nao serve. Cor clara vira luz branca (casa_local)."""
    b, tom, cor = d.get("brilho"), d.get("tom"), d.get("cor")
    if type(b) is int:
        k, v = casa_local.Local._ajuste(fs, {"brightness_pct": b})
    elif type(tom) in (int, float) and 0 <= tom <= 1:
        k, v = casa_local.Local._ajuste(fs, {"color_temp_kelvin": casa_local.QUENTE + (casa_local.FRIO - casa_local.QUENTE) * tom})
    elif isinstance(cor, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", cor) and "cor" in fs:
        k, v = casa_local.Local._ajuste(fs, {"rgb_color": [int(cor[i:i + 2], 16) for i in (1, 3, 5)]})
    else:
        return None
    return (k, v) if k in fs else None


def chegou(fs, k, v):
    """O motor ja conta esse valor? Ele arredonda ao ler, dai a folga de 1; a cor da a volta."""
    f = fs.get(k) or {}
    n = abs(f.get("v", -9) - v)
    return bool(f.get("ativo", True)) and min(n, 100 - n if k == "cor" else n) <= 1


def cameras(estado, vivo=True):
    """As cameras da Casa, so para comandar: nada de imagem. sit: ligada, dorme (acorda quando alguem abre) ou fora."""
    return [{"id": a["ref"], "nome": str(a.get("nome") or "Câmera"), "area": str(a.get("area") or ""), "sit": "fora" if not vivo else "ligada" if a.get("ligado") else "dorme" if a.get("texto") in (DORME, "") else "fora",
             "gira": bool(a.get("gira")), "posicoes": [{"id": p["id"], "nome": str(p["nome"])} for p in a.get("posicoes") or [] if p.get("n")],
             "opcoes": [{**{k: o[k] for k in ("dp", "nome", "k", "v", "opcoes")}, "antes": [ANTES.get((o["dp"], v), "") for v in (False, True)] if o["k"] == "liga" else []} for o in a.get("camera") or []]}
            for a in (estado or {}).get("meus") or [] if a.get("tipo") == "cam" and a.get("ref")]


def outros(estado, vivo=True):
    """Cortinas (cor) e medidores (out): aparecem na Casa e abrem a pagina deles. pergunta: e um portao, confirme antes."""
    r = []
    for a in (estado or {}).get("meus") or []:
        if a.get("ref") and (a["tipo"] == "cor" or a["tipo"] == "out" and not a.get("luzes")):
            f = next((f for f in a.get("funcoes") or [] if f["k"] == "cortina"), {})
            x = casa_local.Local._outro(a)
            x.pop("ref")
            r.append({"medidas": [], **x, "id": a["ref"], "ligado": vivo and bool(a.get("ligado")), "fora": not vivo or casa_local.Local._fora(a),
                      "v": f.get("v") or "", "pergunta": casa_local.pergunta(a)})
    return sorted(r, key=lambda x: plano(x["nome"]))


def lista(estado, uso, vivo=True):
    out = [_uma(a, l, vivo) for a in (estado or {}).get("meus") or [] for l in a.get("luzes") or [] if l.get("num") and (l.get("uso") or "luz") == uso]
    vezes = collections.Counter(plano(x["nome"]) for x in out)
    for x in out:      # duas com o mesmo nome: o comodo separa
        area = x["area"]
        if vezes[plano(x["nome"])] > 1 and area and plano(area) not in plano(x["nome"]):
            x["nome"] += f" ({area})"
    return sorted(out, key=lambda x: plano(x["nome"]))


class Motor:
    """Fica ligado ao motor, que avisa a cada mudanca. Tem o mesmo jeito de uma Fonte (dados.py): nome, valor, erro e pega()."""
    nome = "luzes"

    def __init__(self):
        self._estado, self._s, self._novo, self._vez = None, None, threading.Condition(), {}
        self.ao_estado = lambda e: None      # estado inteiro a cada mudanca, ou None sem o motor: e de onde o cadastro (aparelhos_pc) le
        threading.Thread(target=self._laco, daemon=True).start()

    # ---- ler
    @property
    def valor(self):
        with self._novo:
            return None if self._estado is None else lista(self._estado, "luz", bool(self._s))

    def pega(self, ja=False):
        return self.valor

    @property
    def erro(self):
        return "" if self._s else "fora"

    def extra(self):
        """As tomadas (so ligar e desligar), as cameras (so os controles) e o que o motor ainda nao tem."""
        with self._novo:
            return {"tomadas": lista(self._estado, "tomada", bool(self._s)), "cameras": cameras(self._estado, bool(self._s)), "outros": outros(self._estado, bool(self._s)), "falta": FALTA}

    # ---- o que aparelhos_pc.Aparelhos usa, com os mesmos nomes de casa_local.Local
    @property
    def ok(self):
        return bool(self._s)

    @property
    def _motor(self):
        return self._estado

    @property
    def _luz(self):
        """{id da luz na pagina: (ref, num)}. Aqui o id e o proprio num."""
        with self._novo:
            return {l["num"]: (a["ref"], l["num"]) for a in (self._estado or {}).get("meus") or [] for l in a.get("luzes") or [] if l.get("num")}

    def pede(self, **m):
        """Um pedido para o motor. Devolve "" ou o motivo de nao dar. Quem chama confere antes o que pode."""
        with self._novo:
            try:
                if not self._s:
                    raise OSError
                self._pede(**m)
            except OSError:
                return "O controle dos aparelhos não está respondendo"
        return ""

    def _laco(self):
        disse = False
        while True:
            try:
                with abre() as s:
                    s.settimeout(None)
                    with s.makefile(encoding="utf8") as f:
                        for l in f:
                            e = json.loads(l).get("estado")
                            if isinstance(e, dict):
                                with self._novo:
                                    self._estado, self._s, disse = e, s, False
                                    self._novo.notify_all()
                                self.ao_estado(e)      # fora da trava: quem ouve tem a dele
            except (OSError, ValueError, AttributeError) as e:
                if not disse:
                    print(f"[motor] {type(e).__name__}", flush=True)
                    disse = True
            with self._novo:
                tinha, self._s = self._s, None
                self._novo.notify_all()
            if tinha:
                self.ao_estado(None)
            time.sleep(3)

    # ---- mandar
    def _acha(self, num):
        """Onde a luz ou tomada esta agora: (como ela aparece na pagina, ref do aparelho, funcoes da lampada)."""
        for a in (self._estado or {}).get("meus") or []:
            for l in a.get("luzes") or []:
                if l.get("num") == num and (l.get("uso") or "luz") in ("luz", "tomada"):
                    return _uma(a, l, bool(self._s)), a.get("ref"), _funcoes(a)
        return None, "", {}

    def luz(self, num, d, prazo=3):
        """d: {"on": bool} ou um de brilho (1 a 100), tom (0 quente a 1 frio), cor ("#rrggbb"), que tambem acendem.
        Manda e espera o aparelho confirmar. -> None se deu certo, ou (codigo, texto)."""
        with self._novo:
            l, ref, fs = self._acha(num)
            on = d.get("on", True)
            quer = [k for k in ("brilho", "tom", "cor") if k in d]
            if not l:
                return 400, "Essa luz não existe"
            if type(on) is not bool or len(quer) > 1 or (quer and not on) or not (quer or "on" in d):
                return 400, "Pedido inválido"
            if l["fora"]:
                return 409, f"{l['nome']} está fora do ar"
            c = ajuste(fs, d) if quer else None
            if quer and not c:
                return 400, f"{l['nome']} não faz isso"
            if not c and l["on"] == on:
                return None

            def feito():
                x, _, agora = self._acha(num)
                return bool(x) and not x["fora"] and x["on"] == on and (not c or chegou(agora, *c))
            # liga e desliga vai pelo num; o motor so aceita brilho, tom e cor por aparelho + dp, achados neste instante
            m = {"faz": "manda", "ref": ref, "dp": fs[c[0]]["dp"], "v": c[1]} if c else {"faz": "manda", "num": num, "v": on}
            vez = self._vez[num] = self._vez.get(num, 0) + 1
            self._s.sendall((json.dumps(m) + "\n").encode())
            # outro pedido para a mesma luz depois deste: quem confere e ele
            if self._novo.wait_for(lambda: self._vez[num] != vez or feito(), prazo):
                return None
            return 409, f"{l['nome']} não respondeu"

    def cortina(self, d):
        """d: {id, faz: abre, para ou fecha}, e "sim" se for um portao. Parar vai sempre direto. -> None se deu certo, ou (codigo, texto)."""
        with self._novo:
            c = next((c for c in outros(self._estado, bool(self._s)) if c["id"] == d.get("id") and c["tipo"] == "cor"), None)
            v = {"abre": "open", "para": "stop", "fecha": "close"}.get(d.get("faz")) if isinstance(d.get("faz"), str) else None
            if not c or not v:
                return 400, "Essa cortina não está na Casa" if v else "Pedido inválido"
            f = next((f for a in self._estado["meus"] if a["ref"] == c["id"] for f in a.get("funcoes") or [] if f["k"] == "cortina"), None)
            if not c["ligado"] or not f:
                return 409, c["nome"] + ": não respondeu"
            if c["pergunta"] and v != "stop" and d.get("sim") is not True:
                return 409, "Confirme antes"
            self._pede(faz="manda", ref=c["id"], dp=f["dp"], v=v)
            return None

    # ---- camera: so o que esta na lista que o motor conta, com o valor conferido. Nada de comando livre
    def _cam(self, ident):
        return next((c for c in cameras(self._estado, bool(self._s)) if c["id"] == ident), None)

    def _pede(self, **m):
        self._s.sendall((json.dumps(m) + "\n").encode())

    def _acorda(self, ident, prazo):
        """Ela so fica ligada enquanto alguem olha. Pede e espera, ja com a trava na mao. -> a camera, ou None."""
        self._pede(faz="olha", ref=ident)
        self._novo.wait_for(lambda: (self._cam(ident) or {}).get("sit") != "dorme" and (self._cam(ident) or {}).get("opcoes") or not self._s, prazo)
        c = self._cam(ident)
        return c if c and c["sit"] == "ligada" else None

    def camera(self, d, prazo=4, sono=11):
        """d: {id, faz}. olha: acorda e mantem acordada. muda: {dp, v}, e "sim" no que pergunta antes. vai: {posicao}. -> None se deu certo, ou (codigo, texto)."""
        with self._novo:
            i, faz = d.get("id"), d.get("faz")
            c = self._cam(i) if isinstance(i, str) else None
            if not c:
                return 400, "Essa câmera não existe"
            if faz not in ("olha", "muda", "vai"):
                return 400, "Pedido inválido"
            if faz == "vai" and d.get("posicao") not in [p["id"] for p in c["posicoes"]]:
                return 400, "Essa posição não existe"
            if not self._s:
                return 409, "O controle dos aparelhos não está respondendo"
            if faz == "olha":
                self._pede(faz="olha", ref=i)
                return None
            c = self._acorda(i, sono)
            if not c:
                return 409, "A câmera não respondeu"
            if faz == "vai":
                self._pede(faz="ponto", quer="vai", ref=i, id=d["posicao"])
                return None
            dp, v = d.get("dp"), d.get("v")
            acha = lambda: next((o for o in (self._cam(i) or {}).get("opcoes") or [] if o["dp"] == dp), None)      # noqa: E731
            o = acha()
            if not o:
                return 400, "Essa câmera não faz isso"
            if not (type(v) is bool if o["k"] == "liga" else type(v) is int and 1 <= v <= 100 if o["k"] == "nivel" else o["k"] == "escolhe" and isinstance(v, str) and v in [x[0] for x in o["opcoes"]]):
                return 400, "Pedido inválido"
            if o["k"] == "liga" and o["antes"][v] and not o["v"] == v and d.get("sim") is not True:
                return 409, "Confirme antes"
            self._pede(faz="manda", ref=i, dp=dp, v=v)
            # outro valor pedido logo depois deste: quem confere e ele
            vez = self._vez[i, dp] = self._vez.get((i, dp), 0) + 1
            if self._novo.wait_for(lambda: self._vez[i, dp] != vez or (acha() or {}).get("v") == v, prazo):
                return None
            return 409, f"{c['nome']} não confirmou"

    def gira(self, ident, para):
        """Vira enquanto a pagina renova o pedido; sem renovar, o motor para sozinho em 2 s. -> None, (codigo, texto), ou False se a camera nao e daqui."""
        with self._novo:
            c = self._cam(ident) if isinstance(ident, str) else None
            if not c:
                return False
            if para != "para" and (not isinstance(para, str) or para not in LADOS or c["sit"] == "ligada" and not c["gira"]):
                return 400, "Essa câmera não faz isso"
            if not self._s or c["sit"] != "ligada" and para != "para":
                return 409, "Sem contato com a câmera"
            self._pede(faz="gira", ref=ident, lado=LADOS.get(para, ""))
            return None

    def renomeia(self, num, novo, prazo=3):
        """Outro nome, gravado no motor: vale na casa toda (as mesmas regras de casa_local.Local.nome). -> None se deu certo, ou (codigo, texto).
        A luz que usa o nome do aparelho troca o do aparelho; a tecla de um interruptor de varias troca so o dela."""
        novo = " ".join(novo.split()) if isinstance(novo, str) else ""
        if not novo or len(novo) > 40:
            return 400, "O nome tem de 1 a 40 letras"
        if re.fullmatch(r"Ligar|Tecla \d+", novo):      # o motor le estes como "sem nome"
            return 400, "Escolha outro nome"
        with self._novo:
            acha = lambda: next(((a, l) for a in (self._estado or {}).get("meus") or [] for l in a.get("luzes") or [] if l.get("num") == num and (l.get("uso") or "luz") == "luz"), (None, None))      # noqa: E731
            a, l = acha()
            if not a:
                return 400, "Essa luz não existe"
            if not self._s:
                return 409, "O controle dos aparelhos não está respondendo"
            if not l["dp"]:
                return 409, "Escolha primeiro a tecla dessa luz na Casa da caixinha"
            if l["nome"] == novo:
                return None
            m = {"faz": "configura", "ref": a["ref"], "teclas": {l["dp"]: {"nome": novo}}}
            if a["tipo"] == "lam" or len(a["luzes"]) == 1 and l["nome"] == a["nome"]:
                m.update(nome=novo, teclas={l["dp"]: {"nome": ""}})
            self._s.sendall((json.dumps(m) + "\n").encode())
            if self._novo.wait_for(lambda: (acha()[1] or {}).get("nome") == novo, prazo):
                return None
            return 409, "A caixinha não confirmou o nome novo"
