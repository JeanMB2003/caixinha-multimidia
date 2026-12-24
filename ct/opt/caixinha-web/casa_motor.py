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
    return {"id": l["num"], "nome": str(l.get("nome") or "Sem nome"), "puro": str(l.get("nome") or ""), "area": str(l.get("area") or ""), "on": not fora and l["v"], "fora": fora, "fixa": False,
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
        """As tomadas (aqui so para ver) e o que o motor ainda nao tem."""
        with self._novo:
            return {"tomadas": lista(self._estado, "tomada", bool(self._s)), "falta": FALTA}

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
            except (OSError, ValueError, AttributeError) as e:
                if not disse:
                    print(f"[motor] {type(e).__name__}", flush=True)
                    disse = True
            with self._novo:
                self._s = None
                self._novo.notify_all()
            time.sleep(3)

    # ---- mandar
    def _acha(self, num):
        """Onde a luz esta agora: (como ela aparece na pagina, ref do aparelho, funcoes da lampada)."""
        for a in (self._estado or {}).get("meus") or []:
            for l in a.get("luzes") or []:
                if l.get("num") == num and (l.get("uso") or "luz") == "luz":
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
                return 409, f"{l['nome']} está sem resposta"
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
                return 409, "O Tuya Local não está respondendo"
            if not l["dp"]:
                return 409, "Escolha primeiro a tecla dessa luz no Tuya Local"
            if l["nome"] == novo:
                return None
            m = {"faz": "configura", "ref": a["ref"], "teclas": {l["dp"]: {"nome": novo}}}
            if a["tipo"] == "lam" or len(a["luzes"]) == 1 and l["nome"] == a["nome"]:
                m.update(nome=novo, teclas={l["dp"]: {"nome": ""}})
            self._s.sendall((json.dumps(m) + "\n").encode())
            if self._novo.wait_for(lambda: (acha()[1] or {}).get("nome") == novo, prazo):
                return None
            return 409, "O Tuya Local não confirmou o nome novo"
