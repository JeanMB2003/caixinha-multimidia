"""As lampadas do motor de dispositivos (/opt/dispositivos): quais existem, qual a pessoa quis dizer, e acender ou apagar."""
import json
import re
import socket
import threading
import time

import lugares
from texto import chave, parece, plano


def quem(l):
    """A luz, nao a tecla: o numero dela continua o mesmo quando o aparelho e substituido. Sem numero, aparelho + tecla."""
    return ("num", l["num"]) if l.get("num") else (l["ref"], l["dp"])


def _luz(a, f, nome, area, acesa, ligado):
    return {"ref": a["ref"], "dp": f["dp"], "num": f.get("num") or "", "nome": nome, "area": area, "apelidos": [x for x in f.get("apelidos") or [] if isinstance(x, str) and chave(x)],
            "rotulo": nome if not area or chave(area) in chave(nome) else f"{nome} ({area})", "acesa": acesa, "ligado": ligado}


def das(estado):
    """Lista de lampadas a partir do estado do motor. So liga/desliga de coisa marcada como luz.
    "funcoes" vem vazio se o aparelho esta fora do ar desde que o motor ligou; "luzes" lembra quais ele tem."""
    r = []
    for a in (estado or {}).get("meus") or []:
        fs = [f for f in a.get("funcoes") or [] if f.get("k") == "liga" and f.get("uso") == "luz" and isinstance(f.get("v"), bool)]
        for f in fs:
            generico = not f.get("nome") or re.fullmatch(r"Ligar|Tecla \d+", f["nome"])
            nome = f["nome"] if not generico else a["nome"] if len(fs) == 1 else f"{a['nome']} {f['nome'].lower()}"
            area = f.get("area") or a.get("area") or ""
            r.append(_luz(a, f, nome, area, f["v"], bool(a.get("ligado"))))
        vistas = {f.get("num") for f in a.get("funcoes") or [] if f.get("k") == "liga"}
        for f in a.get("luzes") or []:
            if f.get("num") and f.get("nome") and f["num"] not in vistas and (f.get("uso") or "luz") == "luz":
                r.append(_luz(a, {**f, "dp": f.get("dp") or ""}, f["nome"], f.get("area") or a.get("area") or "", False, False))
    return r


def pontos(estado):
    """As posicoes guardadas das cameras: para onde cada uma sabe virar."""
    return [{"id": p["id"], "nome": p["nome"], "apelidos": [x for x in p.get("apelidos") or [] if isinstance(x, str) and chave(x)], "area": "", "camera": a["nome"], "ref": a["ref"], "sem_lugar": p.get("n") == ""}
            for a in (estado or {}).get("meus") or [] if a.get("tipo") == "cam" for p in a.get("posicoes") or [] if p.get("id") and p.get("nome")]


def ditos(l):
    """Tudo que vale como nome desta luz: o nome e os apelidos."""
    return [chave(n) for n in (l["nome"], *(l.get("apelidos") or []))]


def acha(alvo, luzes):
    """-> (lampadas, duvida). alvo como foi dito: "luz da cozinha", "todas as luzes", "luzes da sala". Vazio = nao disse qual."""
    p = plano(alvo)
    todas = bool(re.search(r"\b(tod[ao]s?|tudo)\b", p))
    muitas = todas or bool(re.search(r"\b(luzes|lampadas)\b", p))
    k = chave(re.sub(r"\b(tod[ao]s?|tudo|casa)\b", " ", p))
    if not k:
        return (luzes, False) if muitas or len(luzes) == 1 else ([], bool(luzes))
    nome, area = [l for l in luzes if k in ditos(l)], [l for l in luzes if chave(l["area"]) == k]
    if muitas:
        r = area + [l for l in nome if l not in area]
        if r:
            return r, False
    elif nome or area:
        r = nome or area
        return (r, False) if len(r) == 1 else (r, True)
    ks = set(k.split())
    parte = [l for l in luzes if any(ks <= set((n + " " + chave(l["area"])).split()) for n in ditos(l))]
    if not parte:      # o Whisper erra uma letra ou outra
        notas = [(max(parece(k, n) for n in (*ditos(l), chave(l["area"]))), l) for l in luzes]
        topo = max((n for n, _ in notas), default=0)
        parte = [l for n, l in notas if n >= .8 and n > topo - .05]
        notas = [(max([n] + [parece(k, w) for n2 in ditos(l) for w in n2.split() if len(k) > 3 < len(w)]), l) for n, l in notas]
        topo = max((n for n, _ in notas), default=0)
        so = [l for n, l in notas if n > topo - .2]
        varias = sum(bool(chave(x)) for x in re.split(r"\s+e\s+", p)) > 1 or separa(alvo, luzes)      # "lampada cozinha e lampada spot" sao duas, nao um nome ouvido errado
        if not parte and not varias and topo >= .7 and len(so) == 1 and re.search(r"\b(luz|lampada)\b", p):      # "lampada e pote" = spot: vale se disse lampada e nenhuma outra chega perto
            parte = so
    return parte, len(parte) > 1 and not muitas


def lista(nomes):
    """["a", "b", "c"] -> "a, b e c"."""
    return ", ".join(nomes[:-1]) + " e " + nomes[-1] if len(nomes) > 1 else "".join(nomes)


def fala(ls, todas=()):
    """As lampadas do jeito que se fala: "a luz da cozinha", "as luzes do banheiro e do spot"."""
    def um(l):
        n = l["nome"] if sum(plano(x["nome"]) == plano(l["nome"]) for x in todas or ls) < 2 else l["rotulo"].replace(" (", ", ").rstrip(")")
        c = plano(n).split()[0]
        d = "da" if re.search(r"(a|gem|cao|dade)$", c) else "do"
        return (d, n[0].lower() + n[1:] if n[1:2].islower() else n)
    x = [um(l) for l in ls]
    if len(x) == 1:
        d, n = x[0]
        return f"a {n}" if re.match(r"(luz|lampada|luminaria|fita)\b", plano(n)) else f"o {n}" if re.match(r"(abajur|lustre|refletor|pendente|led)\b", plano(n)) else f"a luz {d} {n}"
    return "as luzes " + lista([f"{d} {n}" for d, n in x])


def citada(l, dito):
    """O nome, um apelido ou o comodo desta lampada aparece no que foi dito, mesmo com letra errada?"""
    ws = dito.split()
    ws += [a + b for a, b in zip(ws, ws[1:])]
    return any(w == n or len(n) > 3 < len(w) and parece(w, n) >= .75 for t in (*ditos(l), chave(l["area"])) for n in t.split() for w in ws)


def separa(alvo, luzes):
    """Nomes ditos um atras do outro, sem "e" nem virgula: "cozinha sala banheiro". [] se sobrar palavra que nao e nome de lampada."""
    ws, r, i = chave(alvo).split(), [], 0
    nomes = {n for l in luzes for n in (*ditos(l), chave(l["area"]))} - {""}
    while i < len(ws):
        for j in range(len(ws), i, -1):
            t = " ".join(ws[i:j])
            if t in nomes or len(t) > 3 and any(parece(t, n) >= .8 for n in nomes):
                r.append(t); i = j
                break
        else:
            return []
    return r if len(r) > 1 else []


class Motor:
    """Ligado ao motor o tempo todo; guarda o ultimo estado. Nunca manda sem o motor confirmar que o aparelho esta ligado."""
    def __init__(self, mudou=lambda: None):
        self.estado, self.vivo, self.mudou, self._s, self.falhas = {}, False, mudou, None, 0
        self.novo = threading.Condition()

    def comeca(self):
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        while True:
            try:
                with socket.socket(socket.AF_UNIX) as s:
                    s.settimeout(5); s.connect(lugares.DISPOSITIVOS); s.settimeout(None)
                    with s.makefile(encoding="utf8") as f:
                        for l in f:
                            e = json.loads(l).get("estado")
                            if isinstance(e, dict):
                                self._chega(e, s)
            except (OSError, ValueError):
                pass
            self._chega({}, None)
            time.sleep(3)

    def _chega(self, e, s):
        with self.novo:
            muda = self.vivo != bool(s) or das(self.estado) != das(e)
            if e.get("erro") and e["erro"] != self.estado.get("erro"):
                self.falhas += 1
            self.estado, self._s, self.vivo = e, s, bool(s)
            self.novo.notify_all()
        if muda:
            self.mudou()

    def lista(self):
        with self.novo:
            return das(self.estado)

    def pontos(self):
        with self.novo:
            return pontos(self.estado)

    def aparelhos(self):
        with self.novo:
            return self.estado.get("meus") or []

    def _pede(self, **k):
        if not self._s:
            raise OSError("o motor de dispositivos nao esta rodando")
        self._s.sendall((json.dumps(k) + "\n").encode())

    def olha(self, ref, prazo=11):
        """Acorda a camera e espera ela contar as opcoes. -> (aparelho, "") ou (None, o motivo)."""
        with self.novo:
            fim, pediu = time.monotonic() + prazo, False
            while True:
                a = next((a for a in self.estado.get("meus") or [] if a["ref"] == ref), None)
                if not self._s:
                    raise OSError("o motor de dispositivos nao esta rodando")
                if not a:
                    return None, "Essa câmera não está mais na lista."
                if not pediu:      # mesmo acordada: assim ela nao dorme no meio
                    pediu = True; self._pede(faz="olha", ref=ref)
                if a.get("ligado") and a.get("camera"):
                    return a, ""
                if time.monotonic() >= fim:
                    return None, "A câmera não respondeu."
                self.novo.wait(.2)

    def muda(self, ref, dp, v, certo, prazo=4):
        """Uma opcao de um aparelho. -> True quando o aparelho confirma (certo(aparelho))."""
        with self.novo:
            self._pede(faz="manda", ref=ref, dp=dp, v=v)
            fim = time.monotonic() + prazo
            while True:
                a = next((a for a in self.estado.get("meus") or [] if a["ref"] == ref), None)
                if a and certo(a):
                    return True
                if time.monotonic() >= fim or not self._s:
                    return False
                self.novo.wait(.1)

    def gira(self, ref, lado, tempo):
        """Se o Quiron parar no meio, o motor para a camera sozinho em 2 s."""
        fim = time.monotonic() + tempo
        try:
            while (falta := fim - time.monotonic()) > 0:
                with self.novo:
                    self._pede(faz="gira", ref=ref, lado=lado)
                time.sleep(min(.7, falta))
        finally:
            with self.novo:
                self._pede(faz="gira", ref=ref, lado="")

    def vai(self, i, prazo=11):
        """Vira a camera para a posicao i. Ela pode estar dormindo: o motor espera ate 10 s por ela. -> "" se o pedido saiu, ou o erro."""
        with self.novo:
            p = next((p for p in pontos(self.estado) if p["id"] == i), None)
            if not self._s:
                raise OSError("o motor de dispositivos nao esta rodando")
            if not p:
                return "Essa posição não existe mais."
            if p["sem_lugar"]:      # so o nome ficou guardado: o motor nao teria para onde mandar
                return f"A posição {p['nome']} está sem lugar. Salve o lugar dela na página da câmera."
            antes, ini = self.falhas, time.monotonic()
            self._s.sendall((json.dumps({"faz": "ponto", "quer": "vai", "id": i}) + "\n").encode())
            while time.monotonic() < ini + prazo:
                self.novo.wait(.1)
                if not self._s or self.falhas != antes:
                    return self.estado.get("erro") or "O motor dos aparelhos parou."
                if time.monotonic() > ini + .4 and any(a["ref"] == p["ref"] and a.get("ligado") for a in self.estado.get("meus") or []):
                    return ""
            return "A câmera não respondeu"

    def manda(self, alvos, ligar, prazo=3):
        """Manda para todas de uma vez e espera cada uma confirmar. -> as que nao confirmaram."""
        with self.novo:
            if not self._s:
                raise OSError("o motor de dispositivos nao esta rodando")
            quer = {quem(l) for l in alvos}
            vai = [l for l in das(self.estado) if quem(l) in quer and l["ligado"] and l["acesa"] != ligar]
            for l in vai:
                self._s.sendall((json.dumps({"faz": "manda", "ref": l["ref"], "dp": l["dp"], "v": ligar, **({"num": l["num"]} if l["num"] else {})}) + "\n").encode())
            fim = time.monotonic() + prazo
            while True:
                tem = {quem(l) for l in das(self.estado) if l["ligado"] and l["acesa"] == ligar}
                falta = fim - time.monotonic()
                if quer <= tem or falta <= 0 or not vai:
                    return [l for l in alvos if quem(l) not in tem]
                self.novo.wait(falta)
