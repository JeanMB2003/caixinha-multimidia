#!/usr/bin/env python3
"""Motor de dispositivos: conversa com os aparelhos da casa e guarda as chaves. Roda separado da tela.
Quem quiser usar liga no soquete e troca linhas de JSON: manda {"faz": ...} e recebe {"estado": {...}} a cada mudanca.
As chaves nunca saem por ali: cada aparelho e conhecido por uma referencia."""
import hashlib
import json
import os
import re
import socket
import sys
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(AQUI, "libs")]
import camera  # noqa: E402
import catalogo  # noqa: E402
import conta  # noqa: E402
import fio  # noqa: E402
import funcoes  # noqa: E402
import rede  # noqa: E402
import troca  # noqa: E402

DADOS = os.environ.get("DISP_DADOS", "/var/lib/dispositivos")
SOQUETE = os.environ.get("DISP_SOQUETE", "/run/dispositivos/motor.sock")
TROCA_QR, DESISTE = 100, 600      # o QR vence: troca antes disso, por ate dez minutos
SUMIDO = 600                      # segundos fora da rede ate sugerir um parecido que apareceu
CERTOS = {1: (0,), 2: (0, 1)}      # respostas que valem "feito". Ao apagar, a camera alterna entre 0 e 1 (documentacao da Tuya)
ACORDA = 10                       # segundos: quanto esperar a camera ligar ou responder
GIRO, TOQUE = 2, .3               # segundos: para sozinha se ninguem renovar; giro mais curto, para a ordem de parar nao sair junto com a de girar
ESQUECE = 1800                    # chaves de aparelhos nao escolhidos: so na memoria, e por pouco tempo


def ref(i):
    """Como um aparelho da conta e chamado antes de ser guardado. Depois de guardado, o numero e dele e nao muda, mesmo que o ID mude."""
    return hashlib.sha256(i.encode()).hexdigest()[:12]


def corta(s):
    try:
        s.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


class Motor:
    def __init__(self):
        self.trava, self.ouvintes, self._vez = threading.RLock(), [], 0
        self.fase, self.erro, self.qr, self.achados, self.fios, self.mexeu = "", "", "", [], {}, {}
        self.troca, self.prova = {}, None      # substituir: {"ref", "novo", "mapa", "mesma"} e a ligacao de teste com o novo
        self.giro, self.ida, self.salvando = {}, {}, set()      # camera: girando {"lado", "ini", "fim"}, o ultimo "vai" pedido, e quem esta salvando posicao
        os.makedirs(DADOS, mode=0o700, exist_ok=True)
        self.arq = os.path.join(DADOS, "aparelhos.json")
        self.meus = {}
        try:
            with open(self.arq, encoding="utf8") as f:
                self.meus = json.load(f)
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as e:      # nao grava por cima de um arquivo que nao entendeu
            os.replace(self.arq, self.arq + ".ruim"); print("aparelhos.json", type(e).__name__, flush=True)
        if troca.migra(self.meus):
            self.grava()
        self.rede = rede.Escuta(self._andou)
        threading.Thread(target=self._sugere, daemon=True).start()
        with self.trava:
            for r in self.meus:
                self._fia(r)

    def grava(self):
        p = self.arq + ".tmp"
        with open(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf8") as f:
            json.dump(self.meus, f, ensure_ascii=False); f.flush(); os.fsync(f.fileno())
        os.replace(p, self.arq)

    # -- ligacoes
    def _fia(self, r):
        """Abre (ou refaz) a ligacao de um aparelho guardado."""
        if r in self.fios:
            self.fios.pop(r).fecha()
        a = self.meus[r]
        self.fios[r] = fio.Fio(a, lambda: self.rede.vistos.get(a["id"]), lambda f, quais: self._chegou(r, f, quais))

    def _chegou(self, r, f, quais):
        with self.trava:
            if self.fios.get(r) is not f:
                return
            if f.ligado and troca.numera(self.meus[r], f.vals):
                self.grava()
            if len(quais) == 1:      # um so numero mudou: foi alguem mexendo, e a tela mostra qual
                self.mexeu[r] = {"dp": quais[0], "vez": self.mexeu.get(r, {}).get("vez", 0) + 1}
            self.avisa()

    def _andou(self):
        with self.trava:
            for f in self.fios.values():
                if not f.ligado:
                    f.acorda()
        self.avisa()

    # -- o que os outros veem
    def _dono(self, i):
        """O numero de quem usa este ID agora, ou None."""
        return next((r for r, a in self.meus.items() if a["id"] == i), None)

    def _publico(self, a, r=None):
        r, v = r or ref(a["id"]), self.rede.vistos.get(a["id"])
        return {"ref": r, "nome": a["nome"], "tipo": a["tipo"], "modelo": a.get("modelo", ""), "rede": bool(v), "guardado": self._dono(a["id"]) is not None, "conhecido": (a.get("produto") or (v or {}).get("produto")) in catalogo.MODELOS,
                "pode": bool(a["chave"]) and not a.get("central") and (a.get("local", True) or bool(v)), "central": bool(a.get("central"))}

    def _meu(self, r, a):
        f = self.fios.get(r)
        return {**self._publico(a, r), "luzes": troca.luzes(a, f.vals if f else {}, bool(f and f.ligado)), "trocado": "antes" in a, "sugere": bool(self._parecido(r)), "pronto": bool(a.get("pronto")), "area": a.get("area", ""), "inverte": bool(a.get("inverte")), "ligado": bool(f and f.ligado), "texto": f.texto if f else "", "mexeu": self.mexeu.get(r) or {},
                "funcoes": funcoes.lista(a, f.vals) if f else [],
                **({"camera": camera.lista(f.vals if f else {}), "gira": bool(f and camera.giro(f.vals, "1")), "pontos": bool(f and "178" in f.vals), "salvando": r in self.salvando,
                    "posicoes": [{"id": p["id"], "n": p["n"], "nome": p["nome"], "apelidos": p["apelidos"], "confere": bool(p.get("confere"))} for p in a.get("pontos") or []]} if a["tipo"] == "cam" else {})}

    def estado(self):
        with self.trava:
            ids = {a["id"] for a in self.achados} | {a["id"] for a in self.meus.values()}
            return {"fase": self.fase, "erro": self.erro, "qr": self.qr, "achados": [self._achado(a) for a in self.achados], "troca": self._troca(), "meus": [self._meu(r, a) for r, a in sorted(self.meus.items(), key=lambda x: x[1]["nome"].lower())],
                    "outros": sum(i not in ids for i in list(self.rede.vistos))}

    def avisa(self):
        with self.trava:
            m = (json.dumps({"estado": self.estado()}, ensure_ascii=False) + "\n").encode()
            for s in list(self.ouvintes):
                try:
                    s.sendall(m)
                except OSError:      # surdo ou lento: desliga, e ele liga de novo
                    self.ouvintes.remove(s); corta(s)

    def _poe(self, **k):
        with self.trava:
            for n, v in k.items():
                setattr(self, n, v)
            self.avisa()

    # -- pedidos
    def faz(self, m):
        f = getattr(self, "p_" + str(m.pop("faz", "")), None)
        if f:
            f(**m)

    def p_qr(self, codigo="", lugar=""):
        codigo = str(codigo).strip()
        if not re.fullmatch(r"[A-Za-z0-9]{4,20}", codigo):
            return self._poe(erro="O código tem só letras e números")
        with self.trava:
            self.p_cancela(); vez = self._vez
            self.troca = {"ref": lugar} if lugar in self.meus else {}
            self._poe(fase="pede", erro="", qr="", achados=[])
        threading.Thread(target=self._entra, args=(codigo, vez), daemon=True).start()

    def _minha(self, vez, **k):
        """Muda o estado so se ninguem cancelou ou recomecou no meio."""
        with self.trava:
            if vez == self._vez:
                self._poe(**k)
            return vez == self._vez

    def _entra(self, codigo, vez):
        try:
            fichas, ini, troca = [], time.monotonic(), 0
            while time.monotonic() - ini < DESISTE:
                if time.monotonic() >= troca:
                    fichas = fichas[-1:] + [conta.pede_qr(codigo)]      # a anterior ainda vale por instantes: pode ter sido escaneada agora
                    troca = time.monotonic() + TROCA_QR
                    if not self._minha(vez, fase="qr", qr="tuyaSmart--qrLogin?token=" + fichas[-1]):
                        return
                for q in fichas:
                    r = conta.escaneou(q, codigo)
                    if r:
                        if not self._minha(vez, fase="busca", qr=""):
                            return
                        l = [{**a, "tipo": catalogo.tipo(a["produto"], a["categoria"])} for a in conta.aparelhos(r, codigo)]
                        if self._era_ela(vez, l):
                            return
                        if self._minha(vez, fase="achados", achados=sorted(l, key=lambda a: a["nome"].lower())):
                            self._renova(l)
                            self._acaba(vez, ESQUECE)
                        return
                time.sleep(2)
                if vez != self._vez:
                    return
            self._minha(vez, fase="", qr="", erro="O QR venceu. Peça outro")
        except conta.Falha as e:
            self._minha(vez, fase="", qr="", erro=str(e))
        except Exception as e:
            print("entrar", type(e).__name__, flush=True)
            self._minha(vez, fase="", qr="", erro="Algo deu errado ao falar com a Tuya")

    def _renova(self, l):
        """Aparelho ja guardado que foi pareado de novo: a chave mudou, o nome dado aqui fica."""
        with self.trava:
            novos = {a["id"]: a["chave"] for a in l if a["chave"]}
            for a in self.meus.values():
                if "antes" in a and a["antes"]["id"] in novos:
                    a["antes"]["chave"] = novos[a["antes"]["id"]]
            mudou = [r for r, a in self.meus.items() if a["id"] in novos and novos[a["id"]] != a["chave"]]
            for r in mudou:
                self.meus[r]["chave"] = novos[self.meus[r]["id"]]; self._fia(r)
            if mudou:
                self.grava(); self.avisa()

    def p_cancela(self):
        with self.trava:
            self._larga(); self.troca = {}
            self._vez += 1; self._poe(fase="", erro="", qr="", achados=[])

    def p_guarda(self, refs=()):
        with self.trava:
            novos = {ref(a["id"]): a for a in self.achados if ref(a["id"]) in refs and self._publico(a)["pode"]}
            novos = [a for a in novos.values() if self._dono(a["id"]) is None]
            rs = []
            for a in novos:
                rs.append(self._numero(a["id"])); self.meus[rs[-1]] = a
            self.grava()
            for r in rs:
                self._fia(r)
            self.p_cancela()

    def p_amao(self, nome="", id="", chave=""):
        i, c = str(id).strip(), str(chave).strip()
        if not re.fullmatch(r"[A-Za-z0-9]{16,32}", i) or not re.fullmatch(r"[!-~]{16}", c):
            return self._poe(erro="O ID tem de 16 a 32 letras e números, e a chave tem 16 caracteres")
        with self.trava:
            v = self.rede.vistos.get(i) or {}
            r = self._dono(i)
            if r:      # ja guardado: so a chave muda
                self.meus[r]["chave"] = c; self.grava(); self._fia(r); return self.p_cancela()
            r = self._numero(i)
            self.meus[r] = {"id": i, "chave": c, "nome": str(nome).strip()[:60] or "Aparelho", "categoria": "", "produto": v.get("produto", ""), "modelo": "", "local": True, "central": False, "tipo": catalogo.tipo(v.get("produto", ""))}
            self.grava(); self._fia(r); self.p_cancela()

    def p_tira(self, ref=""):
        with self.trava:
            if self.troca.get("ref") == ref:
                self.p_cancela()
            if self.meus.pop(ref, None):
                self.fios.pop(ref).fecha(); self.mexeu.pop(ref, None); self.grava(); self.avisa()

    def p_olha(self, ref=""):
        f = self.fios.get(ref)
        if f:
            f.olhado = time.monotonic()
            if not f.ligado:
                f.acorda()

    def p_manda(self, ref="", dp="", v=None, num=""):
        with self.trava:
            if num:      # pela luz, sem saber em que aparelho ou tecla ela esta hoje
                ref, dp = next(((r, l["dp"]) for r, a in self.meus.items() for l in troca.luzes(a) if l["num"] == num and l["dp"]), ("", ""))
            f = self.fios.get(ref)
            if not f or not f.ligado:      # nao guarda para depois: luz que acende sozinha minutos depois e pior que nao acender
                return
            c = funcoes.comando(self.meus[ref], f.agora(), str(dp), v)
            if c:
                f.manda(c)

    def p_gira(self, ref="", lado=""):
        """Gira enquanto a tela renova o pedido; lado vazio para. Sem renovar, para sozinha."""
        with self.trava:
            f, g, t = self.fios.get(ref), self.giro.get(ref), time.monotonic()
            if self.meus.get(ref, {}).get("tipo") != "cam" or not f:
                return
            if not lado:
                if g:
                    g["fim"] = min(g["fim"], max(t, g["ini"] + TOQUE)); g["mexeu"].set()
                return
            c = camera.giro(f.vals, str(lado)) if f.ligado else None
            if not c:
                return
            if g and g["lado"] == lado:
                g["fim"] = t + GIRO
                return
            if g:      # mudou de lado sem soltar
                g["morto"] = True; g["mexeu"].set()
            g = self.giro[ref] = {"lado": lado, "ini": t, "fim": t + GIRO, "mexeu": threading.Event()}
            f.manda(c)
        threading.Thread(target=self._para, args=(ref, g), daemon=True).start()

    def _para(self, ref, g):
        while True:
            g["mexeu"].wait(max(0, g["fim"] - time.monotonic())); g["mexeu"].clear()
            with self.trava:
                if g.get("morto"):
                    return
                if time.monotonic() >= g["fim"]:
                    self.giro.pop(ref, None)
                    if ref in self.fios:
                        self.fios[ref].manda({"116": True})
                    return

    # -- posicoes da camera
    def p_ponto(self, ref="", quer="", id="", v="", nome="", apelidos=""):
        """vai (id, ou v = numero na camera), salva (o lugar de agora), guarda (nome para um numero que ja existe, ou muda uma posicao),
        troca (mesmo nome, lugar de agora), certo (a pessoa viu que o numero e aquele), apaga (na camera e daqui; id ou v), esquece (so daqui)."""
        with self.trava:
            if id and not ref:
                ref = next((r for r, a in self.meus.items() if a["tipo"] == "cam" and any(p["id"] == id for p in a.get("pontos") or [])), "")
            a = self.meus.get(ref)
            if not a or a["tipo"] != "cam":
                return
            ps = a.get("pontos") or []; p = next((p for p in ps if p["id"] == id), None)
            if id and not p:
                return
            if quer == "vai":
                n = p["n"] if p else str(v)
                if camera.numero(n):
                    self.ida[ref] = vez = object(); self._poe(erro="")
                    threading.Thread(target=self._vai, args=(ref, n, vez), daemon=True).start()
            elif quer == "apaga":
                n = p["n"] if p else str(v)
                if camera.numero(n) and ref not in self.salvando:
                    self.salvando.add(ref); self._poe(erro="")
                    threading.Thread(target=self._pede, args=(ref, 2, n, lambda a, _: self._apagou(a, n), "A câmera não aceitou apagar"), daemon=True).start()
            elif quer == "troca" and p:
                if ref not in self.salvando:
                    self.salvando.add(ref); self._poe(erro="")
                    threading.Thread(target=self._troca_lugar, args=(ref, id), daemon=True).start()
            elif quer == "certo" and p:
                p.pop("confere", None); self.grava(); self.avisa()
            elif quer == "esquece" and p:
                a["pontos"] = [x for x in ps if x is not p]; self.grava(); self.avisa()
            elif quer in ("salva", "guarda"):
                r = camera.posicao(ps, id, nome, apelidos)
                if isinstance(r, str):
                    return self._poe(erro=r)
                if quer == "guarda":
                    d = next((x["nome"] for x in ps if x is not p and x["n"] and x["n"] == str(v)), None)
                    if d:
                        return self._poe(erro=f"O número {v} já é da posição {d}")
                    if not camera.numero(str(v)) and not (p and not p["n"] and not v):      # sem lugar tambem pode mudar de nome
                        return self._poe(erro="Escolha o número da posição na câmera")
                    novo = {"id": id or troca.numero(), "n": str(v), "nome": r[0], "apelidos": r[1], **({"confere": True} if p and p.get("confere") and p["n"] == str(v) else {})}
                    a["pontos"] = [novo if x is p else x for x in ps] if p else ps + [novo]
                    self.grava(); self._poe(erro="")
                elif ref not in self.salvando:
                    self.salvando.add(ref); self._poe(erro="")
                    threading.Thread(target=self._pede, args=(ref, 1, r[0], lambda a, n: self._salvou(a, n, *r), "A câmera não aceitou salvar a posição"), daemon=True).start()

    def _pronta(self, ref):
        """A camera so fica ligada enquanto alguem olha: acorda e espera. -> a ligacao, ou None."""
        self.p_olha(ref); fim = time.monotonic() + ACORDA
        while time.monotonic() < fim:
            f = self.fios.get(ref)
            if not f or f.ligado and "178" in f.vals:
                return f
            time.sleep(.1)
        return None

    def _vai(self, ref, n, vez):
        f = self._pronta(ref)
        with self.trava:
            if self.ida.get(ref) is not vez:      # pediram outro lugar enquanto ela acordava
                return
            c = camera.ponto(f.vals, 3, n) if f else None
            if c:
                f.manda(c)
            else:
                self._poe(erro="A câmera não respondeu")

    def _ordem(self, ref, tipo, v):
        """Manda salvar ou apagar e espera a camera responder. -> (pedido, erro, numero), ou None se ela nao disse nada."""
        r, f = None, self._pronta(ref)
        c = camera.ponto(f.vals, tipo, v) if f else None
        if c:
            f.vals = {**f.vals, "178": "{}"}      # duas respostas iguais seguidas: sem isto a segunda pareceria velha
            f.manda(c); fim = time.monotonic() + ACORDA
            while time.monotonic() < fim and not (r and r[0] == tipo):
                time.sleep(.1); r = camera.lido(f.vals.get("178"))
        return r if r and r[0] == tipo else None

    def _pede(self, ref, tipo, v, feito, nao):
        """Salvar ou apagar: so muda a lista daqui depois que a camera confirmar."""
        r = None
        try:
            r = self._ordem(ref, tipo, v)
        finally:
            with self.trava:
                a = self.meus.get(ref); certo = bool(a and r and r[1] in CERTOS[tipo])
                if certo:
                    feito(a, r[2]); self.grava()
                self.salvando.discard(ref); self._poe(erro="" if certo else nao if r else "A câmera não confirmou. Confira antes de tentar de novo")

    def _troca_lugar(self, ref, i):
        """O nome fica e o lugar muda. Ela nao grava por cima: apaga a antiga e salva outra, que costuma ocupar o numero que vagou."""
        erro = "A câmera não confirmou. Toque no nome e veja se ela ainda vai até lá"
        try:
            p = self._posicao(ref, i)
            if p and p["n"]:
                r = self._ordem(ref, 2, p["n"])
                if not r or r[1] not in CERTOS[2]:
                    erro = "A câmera não aceitou trocar. Nada mudou" if r else erro
                    return
                with self.trava:
                    p = self._posicao(ref, i); a = self.meus.get(ref)
                    if a and p:      # daqui em diante o nome esta sem lugar, ate ela confirmar o novo
                        a["livres"] = sorted({*(a.get("livres") or []), p["n"]}, key=int)
                        for x in a["pontos"]:
                            if x["n"] == p["n"]:
                                x["n"] = ""; x.pop("confere", None)
                        self.grava(); self.avisa()
            if p:
                erro = "A câmera não confirmou o lugar novo. O nome ficou guardado: tente salvar de novo"
                r = self._ordem(ref, 1, p["nome"])
                with self.trava:
                    p = self._posicao(ref, i); a = self.meus.get(ref)
                    if a and p and r and r[1] in CERTOS[1]:
                        p["n"] = self._palpite(a, r[2]); p["confere"] = True; self.grava(); erro = ""
            else:
                erro = ""
        finally:
            with self.trava:
                self.salvando.discard(ref); self._poe(erro=erro)

    def _posicao(self, ref, i):
        return next((p for p in (self.meus.get(ref) or {}).get("pontos") or [] if p["id"] == i), None)

    def _palpite(self, a, n):
        """Ela nem sempre diz que numero deu: o palpite e o menor que ficou livre, ou o seguinte ao maior conhecido, e a tela pede para conferir."""
        livres = a.get("livres") or []
        n = n or min(livres, key=int, default="") or str(min(99, max([int(p["n"]) for p in a.get("pontos") or [] if p["n"]], default=0) + 1))
        a["livres"] = [x for x in livres if x != n]
        return n

    def _salvou(self, a, n, nome, apelidos):
        n = self._palpite(a, n)
        a["pontos"] = (a.get("pontos") or []) + [{"id": troca.numero(), "n": n, "nome": nome, "apelidos": apelidos, "confere": True}]

    def _apagou(self, a, n):
        ps = a.get("pontos") or []
        if any(p["n"] == n for p in ps):      # sem nome, pode ser um numero que nunca existiu
            a["livres"] = sorted({*(a.get("livres") or []), n}, key=int)
        a["pontos"] = [p for p in ps if p["n"] != n]

    def p_configura(self, ref="", tipo=None, nome=None, area=None, teclas=None, inverte=None, pronto=None):
        with self.trava:
            a = self.meus.get(ref)
            if not a:
                return
            if tipo in ("int", "lam", "tom", "cor", "cam", "out") and tipo != a["tipo"]:
                a.update(tipo=tipo, teclas={d: {k: c[k] for k in ("num", "apelidos") if k in c} for d, c in (a.get("teclas") or {}).items() if c.get("num")})      # a luz continua a mesma
            if nome is not None and str(nome).strip():
                a["nome"] = str(nome).strip()[:60]
            if area is not None:
                a["area"] = str(area).strip()[:40]
            if inverte is not None:
                a["inverte"] = bool(inverte)
            for dp, x in (teclas or {}).items():
                if not str(dp).isdigit() or not isinstance(x, dict):
                    continue
                c = a.setdefault("teclas", {}).setdefault(str(dp), {})
                c.update({k: str(x[k]).strip()[:60] for k in ("nome", "area") if k in x})
                if "apelidos" in x:
                    c["apelidos"] = funcoes.apelidos(x["apelidos"])
                if x.get("uso") in funcoes.USOS:
                    c["uso"] = x["uso"]
            if pronto is not None:
                a["pronto"] = bool(pronto)
            troca.numera(a, self.fios[ref].vals); self.grava(); self.fios[ref].acorda(); self.avisa()

    # -- substituir: outro aparelho Tuya no lugar deste, com a mesma luz
    def _numero(self, i):
        return ref(i) if ref(i) not in self.meus else troca.numero(self.meus)

    def _achado(self, x):
        p, a = self._publico(x), self.meus.get(self.troca.get("ref"))
        if a:
            d = self._dono(x["id"])
            p["motivo"] = "É o aparelho antigo" if d == self.troca["ref"] else "Já está em uso aqui" if d else "Fica atrás de uma central" if p["central"] else "Não aceita ligação direta" if not p["pode"] else \
                "É outro tipo de aparelho" if not troca.serve(a, x) else "Fora da rede agora" if not p["rede"] else ""
            p["igual"] = "modelo" if x.get("produto") and x["produto"] == a.get("produto") else "tipo" if x["tipo"] == a["tipo"] else ""
        return p

    def _troca(self):
        t, a = self.troca, self.meus.get(self.troca.get("ref"))
        if not a:
            return {}
        r = {"ref": t["ref"], "mesma": bool(t.get("mesma"))}
        n, f = t.get("novo"), self.prova
        if n and f:
            dps = troca.teclas(n, f.vals)
            r.update(nome=n["nome"], tipo=n["tipo"], ligado=f.ligado, texto=f.texto, teclas=dps, mapa=t.get("mapa") or {}, tem=[troca.SABE[k] for k in troca.sabe(n, f.vals)],
                     falta=troca.falta(a, n, f.vals) if f.ligado else [], acesas=[d for d in dps if f.vals.get(d) is True])
        return r

    def _parecido(self, r):
        """Sumiu faz tempo e apareceu na rede um do mesmo modelo, sem dono?"""
        a, f = self.meus[r], self.fios.get(r)
        if a["tipo"] not in troca.COM_TECLA or not a.get("produto") or not f or f.ligado or a["id"] in self.rede.vistos or time.monotonic() - f.desde < SUMIDO:
            return False
        donos = {x["id"] for x in self.meus.values()} | {x["antes"]["id"] for x in self.meus.values() if "antes" in x}
        return any(v.get("produto") == a["produto"] and i not in donos for i, v in list(self.rede.vistos.items()))

    def _sugere(self):
        antes = set()
        while True:
            time.sleep(min(60, SUMIDO))
            with self.trava:
                agora = {r for r in self.meus if self._parecido(r)}
                if agora != antes:
                    antes = agora; self.avisa()

    def _era_ela(self, vez, l):
        """Pareada de novo com o mesmo ID: so a chave mudou, e ja se resolve sem escolher nada."""
        with self.trava:
            a = self.meus.get(self.troca.get("ref"))
            if vez != self._vez or not a or not any(x["id"] == a["id"] and x["chave"] and x["chave"] != a["chave"] for x in l):
                return False
            self._renova(l); self._feito(mesma=True)
        return True

    def _acaba(self, vez, s):
        def fim():
            with self.trava:
                if vez == self._vez:
                    self.p_cancela()
        t = threading.Timer(s, fim); t.daemon = True; t.start()

    def _larga(self):
        if self.prova:
            self.prova.fecha(); self.prova = None

    def _feito(self, mesma=False):
        self._larga(); self.troca = {"ref": self.troca["ref"], "mesma": mesma}
        self._vez += 1; self._poe(fase="trocado", erro="", qr="", achados=[]); self._acaba(self._vez, 600)

    def _provou(self, f):
        with self.trava:
            if self.prova is f:
                if f.ligado and not self.troca.get("mapa"):
                    self.troca["mapa"] = troca.mapa(self.meus[self.troca["ref"]], troca.teclas(self.troca["novo"], f.vals))
                self.avisa()

    def _muda(self, r, novo):
        """Grava o aparelho trocado; se o disco falhar, fica tudo como estava."""
        velho = self.meus[r]; self.meus[r] = novo
        try:
            self.grava()
        except OSError as e:
            self.meus[r] = velho; print("troca", type(e).__name__, flush=True)
            self._poe(erro="Não consegui gravar a troca. Nada mudou"); return False
        self.mexeu.pop(r, None)
        self._fia(r)
        return True

    def p_escolhe(self, novo=""):
        with self.trava:
            if self.fase not in ("achados", "confere") or self.troca.get("ref") not in self.meus:
                return
            self._larga(); self.troca = {"ref": self.troca["ref"]}
            x = next((x for x in self.achados if ref(x["id"]) == novo and not self._achado(x)["motivo"]), None)
            if x:
                self.troca["novo"] = x
                self.prova = fio.Fio(x, lambda: self.rede.vistos.get(x["id"]), lambda f, quais: self._provou(f))
                self.prova.olhado = time.monotonic() + ESQUECE
            self._poe(fase="confere" if x else "achados", erro="")

    def p_prova(self, dp="", v=None):
        """Acende o novo antes de trocar, para a pessoa ver se e o certo. So liga e desliga."""
        with self.trava:
            f, n = self.prova, self.troca.get("novo")
            if f and f.ligado and dp in troca.teclas(n, f.vals) and isinstance(v, bool):
                f.manda(funcoes.comando(n, f.vals, dp, v))

    def p_troca(self, mapa=None):
        with self.trava:
            f, n, r = self.prova, self.troca.get("novo"), self.troca.get("ref")
            if not f or r not in self.meus:
                return
            if not f.ligado or self._dono(n["id"]):
                return self._poe(erro="O aparelho novo não está respondendo")
            a, dps = self.meus[r], troca.teclas(n, f.vals)
            m = {str(k): str(d) for k, d in (mapa if isinstance(mapa, dict) else troca.mapa(a, dps)).items()}
            if not troca.certo(a, dps, m):
                return self._poe(erro="Escolha uma tecla diferente para cada luz")
            if self._muda(r, troca.aplica(a, n, f.vals, m)):
                self._feito()

    def p_desfaz(self, ref=""):
        with self.trava:
            a = self.meus.get(ref)
            if not a or "antes" not in a:
                return
            if self._dono(a["antes"]["id"]) not in (None, ref):
                return self._poe(erro="O aparelho antigo já está em uso em outro lugar daqui")
            if self._muda(ref, troca.desfaz(a)):
                self.p_cancela()

    def p_esquece(self, ref="", num=""):
        """Tira uma luz que ficou sem tecla e nao vai voltar."""
        with self.trava:
            a = self.meus.get(ref)
            if a and any(c.get("num") == num for c in a.get("espera") or []):
                a["espera"] = [c for c in a["espera"] if c.get("num") != num]; self.grava(); self.avisa()


def atende(m, s):
    with m.trava:
        s.settimeout(5)
        try:
            s.sendall((json.dumps({"estado": m.estado()}, ensure_ascii=False) + "\n").encode())
        except OSError:
            return
        m.ouvintes.append(s)
    b = b""
    while True:
        try:
            d = s.recv(4096)
        except TimeoutError:
            continue
        except OSError:
            break
        b += d
        if not d or len(b) > 65536:
            break
        *ls, b = b.split(b"\n")
        for x in ls:
            try:
                m.faz(json.loads(x))
            except Exception as e:      # pedido torto nao derruba o motor
                print("pedido", type(e).__name__, flush=True)
    with m.trava:
        if s in m.ouvintes:
            m.ouvintes.remove(s)
    s.close()


def main():
    os.umask(0o007)
    m = Motor()
    try:
        os.unlink(SOQUETE)
    except FileNotFoundError:
        pass
    p = socket.socket(socket.AF_UNIX); p.bind(SOQUETE); os.chmod(SOQUETE, 0o660); p.listen(8)
    print("motor pronto,", len(m.meus), "aparelhos", flush=True)
    while True:
        threading.Thread(target=atende, args=(m, p.accept()[0]), daemon=True).start()


if __name__ == "__main__":
    main()
