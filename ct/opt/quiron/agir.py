"""Executa as chamadas ja conferidas. Cada peca (tela, musica, lampadas) e trocavel: os testes usam pecas de mentira."""
import json
import random
import re
import socket
import time

import ajustes
import lugares
import opcoes
from aparelhos import Aparelhos
from ferramentas import MUSICA, valida
from memoria import Memoria
from luzes import fala, quem
from musica import escolhe
from tempo import dita
from texto import parece, plano

APELIDOS = {"whatsapp": "ZapZap", "whats": "ZapZap", "zap zap": "ZapZap", "whats app": "ZapZap", "telegrama": "Telegram", "caixinhas": "câmeras"}
TELA = {"pausar": "pausar", "continuar": "tocar", "proxima": "proxima", "anterior": "anterior"}


def caixinha(acao, valor=""):
    """Uma acao da lista da caixinha. Daqui so saem os nomes escritos neste arquivo, nunca um nome vindo da fala."""
    assert acao in {*TELA.values(), "volume", "abrir", "abrir_minimizado", "temporizador", "apaga_temporizador", "alarme", "apaga_alarme", "parar_alarme"} | ajustes.ACOES
    v = " ".join(str(valor).split())[:120]
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(5); s.connect(lugares.CAIXINHA)
        s.sendall(f"faz {acao} {v}".strip().encode())
        r = b""
        while not r.endswith(b"\n") and (d := s.recv(4096)):
            r += d
    return r.decode(errors="replace").strip()


class Agir:
    def __init__(self, tela, musica, motor, aparelhos=None):
        self.tela, self.musica, self.motor, self.aparelhos = tela, musica, motor, aparelhos or Aparelhos()
        self.gravando = ""
        self.memoria = Memoria()      # lampadas que ele mesmo mexeu, para "apaga as que voce acendeu"

    def _feito(self, nome, args, ok, texto, **k):
        return {"nome": nome, "args": args, "ok": ok, "texto": texto, **k}

    def luzes(self, ids, ligar, ensaio):
        ls = [l for l in self.motor.lista() if quem(l) in ids]
        nomes, todas = [l["rotulo"] for l in ls], self.motor.lista()
        args, v = {"nome": ", ".join(nomes), "ligar": ligar}, "acesa" if ligar else "apagada"
        if not ls:
            return self._feito("luz", args, False, "Essa luz não está mais na lista.")
        if all(l["ligado"] and l["acesa"] == ligar for l in ls):
            return self._feito("luz", args, True, (lambda t: t[0].upper() + t[1:])(fala(ls, todas)) + (f" já estava {v}." if len(ls) == 1 else f" já estavam {v}s.") if len(ls) <= 5 else f"As luzes já estavam {v}s.", nada=True)
        if ensaio:
            return self._feito("luz", args, True, ("Acenderia " if ligar else "Apagaria ") + fala(ls, todas) + ".", ensaio=True)
        falhou = self.motor.manda(ls, ligar)
        foi = [quem(l) for l in ls if l not in falhou]
        self.memoria.mexeu(foi, ligar)
        if falhou:
            f, certas = fala(falhou, todas), [l for l in ls if l not in falhou]
            return self._feito("luz", args, False, (f"{'Acendi' if ligar else 'Apaguei'} {fala(certas, todas)}, mas {f}" if certas else f[0].upper() + f[1:]) + (" não respondeu." if len(falhou) == 1 else " não responderam."))
        return self._feito("luz", args, True, ("Acendi" if ligar else "Apaguei") + (f" {fala(ls, todas)}." if len(ls) <= 5 else f" {len(ls)} luzes."))

    def faz(self, nome, args, ensaio=False):
        """-> {"nome", "args", "ok", "texto"} e, se ficou duvida, "pergunta" com o que perguntar."""
        nome, args = valida(nome, args)
        try:
            return getattr(self, "_" + nome)(args, ensaio)
        except (OSError, ValueError, KeyError, TypeError) as e:
            print("acao", nome, type(e).__name__, flush=True)
            quem = {"tocar_musica": "O YT Music", "controlar_musica": "O YT Music" if args.get("abre") else "A tela da caixinha", "luz": "O motor das lâmpadas", "mover_camera": "O motor da câmera", "opcao_camera": "O motor da câmera", "girar_camera": "O motor da câmera", "opcao_luz": "O motor das lâmpadas", "saida_de_som": "O Bluetooth"}.get(nome, "A tela da caixinha")
            return self._feito(nome, args, False, quem + " não respondeu.")

    def _diz(self, nome, args, ensaio, texto, acao, valor=""):
        if ensaio:
            return self._feito(nome, args, True, "Faria: " + acao + (" " + valor if valor else "") + ".", ensaio=True)
        r = self.tela(acao, valor)
        if r == "ok":
            return self._feito(nome, args, True, texto)
        return self._feito(nome, args, False, f"Não achei nada chamado {valor} para abrir." if r.startswith("nao achei") else "A caixinha não aceitou.")

    def _controlar_musica(self, a, e):
        if a.get("abre") and not e and not self.musica.vivo():      # "toca uma musica" com o app fechado
            self.musica.abre_e_espera()
            r = self._diz("controlar_musica", a, e, "Abri o YT Music e dei play.", "tocar")
            time.sleep(1)
            t = "Abri o YT Music. Que música eu toco?"
            return r if self.musica.agora() else {**r, "texto": t, "pergunta": {"pergunta": t, "busca": True}}
        return self._diz("controlar_musica", a, e, MUSICA[a["acao"]], TELA[a["acao"]])

    def _mudar_volume(self, a, e):
        v = a["valor"]
        t = f"Volume em {v}." if v[0] not in "+-" else "Aumentei o volume." if v[0] == "+" else "Diminuí o volume."
        return self._diz("mudar_volume", a, e, t, "volume", v)

    def _abrir_app(self, a, e):
        n = APELIDOS.get(plano(a["nome"]), a["nome"])
        if re.fullmatch(r"(?:dev\W*)?quiron|assistente(?: de voz)?", plano(n)):      # o proprio app, pelo codigo: vale com qualquer nome que ele tenha na tela
            return self._diz("abrir_app", a, e, "Abrindo o assistente de voz.", "abrir", "devquiron")
        return self._diz("abrir_app", a, e, f"Abrindo {n}.", "abrir", n)

    def _saida_de_som(self, a, e):
        q = a["quer"]
        ok, t, perg = self.aparelhos.usa(a["aparelho"], e) if q == "usar" else self.aparelhos.solta(a["aparelho"], e) if q == "desconectar" else self.aparelhos.conta(q)
        return {**self._feito("saida_de_som", a, ok, t, **({"ensaio": True} if e else {})), **({"pergunta": perg} if perg else {})}

    @staticmethod
    def _le(nome):
        with open(f"{lugares.DADOS}/{nome}", encoding="utf8") as f:
            return json.load(f)

    def _perguntar(self, a, e):
        k = a["o_que"]
        diz = lambda t: self._feito("perguntar", a, True, t)
        if k == "volume":
            return diz(f"O volume está em {self.aparelhos.servico()['volume']}.")
        if k == "musica":
            m = self.musica.agora()
            return diz(f"É {m}." if m else "Não vejo nenhuma música tocando no YT Music.")
        if k == "avisos":
            t = self.tela("avisos_diz", "")
            if t == "acao desconhecida":      # tela ainda sem essa acao: mostra em vez de ler
                return diz("Abri os avisos na tela.") if e or self.tela("avisos", "") == "ok" else self._feito("perguntar", a, False, "A caixinha não aceitou.")
            return diz(t)
        try:
            l = self._le("alarmes.json" if k == "alarmes" else "temporizadores.json")
        except FileNotFoundError:
            l = []
        if k == "alarmes":
            l = [f"{x['h']}:{x['m']:02}" + (f", {x['nome']}" if x["nome"] else "") for x in l if x["on"]]
            return diz("Nenhum alarme ligado." if not l else f"Alarme ligado para {l[0]}." if len(l) == 1 else f"{len(l)} alarmes ligados: {'; '.join(l[:4])}.")
        l = [(round(x["fim"] - time.time()) if x["fim"] else round(x["resta"]), x["nome"], not x["fim"]) for x in l]
        l = sorted(x for x in l if x[0] > 0)
        return diz(" ".join(f"Faltam {dita(s)}" + (f" para {n}" if n else "") + (", mas está pausado." if p else ".") for s, n, p in l[:3]) or "Não há temporizador ligado.")

    def _papel(self, dito):
        """Nome exato de um papel de parede: o mais parecido com o que foi dito, ou um sorteado diferente do atual."""
        ops = [x.strip() for x in self.tela("papel_parede", "?").partition(":")[2].split(",") if x.strip()]
        if dito:
            n, x = max(((parece(plano(dito), plano(x)), x) for x in ops), default=(0, ""))
            return x if n >= .6 else ""
        try:
            tem = str(self._le("tema.json").get("papel", ""))
        except (OSError, ValueError):
            tem = ""
        return random.choice([x for x in ops if plano(x) != plano("Sua foto" if tem.startswith("meu:") else tem)] or ops or [""])

    def _ajustar(self, a, e):
        k, v = a["o_que"], a["valor"]
        acao, vai, t = ajustes.FIXOS[k] if k in ajustes.FIXOS else (ajustes.VALORES[k][0], v, ajustes.VALORES[k][2].format(v))
        if e:
            return self._diz("ajustar", a, e, t, acao, vai or v)
        if acao == "papel_parede":
            vai = self._papel(v)
            if not vai:
                return self._feito("ajustar", a, False, f"Não achei o papel de parede {v}.")
            t = f"Papel de parede {vai}."
        if k == "brilho" and v[0] in "+-":
            t = "Aumentei o brilho." if v[0] == "+" else "Diminuí o brilho."
        if k == "pesquisar" and v.startswith("youtube "):
            t = f"Pesquisando {v[8:]} no YouTube."
        if k in ("mudo", "tirar_do_mudo"):      # a acao so alterna: olha antes como esta
            try:
                calado = self.aparelhos.servico().get("volume") == 0
            except (OSError, ValueError):
                calado = k == "tirar_do_mudo"
            if calado == (k == "mudo"):
                return self._feito("ajustar", a, True, "Já está no mudo." if calado else "O som já está ligado.")
        if k in ("gravar_camera", "parar_gravacao"):      # tambem alterna: so para o que ele mesmo comecou
            if k == "parar_gravacao" and not self.gravando:
                return self._feito("ajustar", a, False, "Não comecei nenhuma gravação.")
            if k == "gravar_camera" and self.gravando:
                return self._feito("ajustar", a, False, f"Já estou gravando a câmera {self.gravando}.")
            vai = self.gravando or v
        if k == "descanso_ligar":
            self.tela("descanso", "sair")      # a acao "descanso" sozinha alterna: se ja estivesse ligado, desligaria
        r = self.tela(acao, vai)
        if r == "ok":
            if acao == "camera_grava":
                self.gravando = v
            if k == "trocar_de_app":
                self.tela("trocafim", "")
            return self._feito("ajustar", a, True, t)
        n = plano(r)
        return self._feito("ajustar", a, False, "Nenhum alarme está tocando." if n.startswith("nada tocando") else "Esta tela não tem controle de brilho." if "brilho" in n else
                           f"Não achei {'a câmera ' if 'camera' in n else 'o link ' if 'link' in n else ''}{v}." if n.startswith("nao achei") else "A caixinha não aceitou.")

    def _temporizador(self, a, e):
        d = a["segundos"]
        return self._diz("temporizador", a, e, f"Temporizador de {dita(d)}" + (f" para {a['nome']}." if a["nome"] else "."), "temporizador", f"{d} segundos {a['nome']}".strip())

    def _alarme(self, a, e):
        h, m = map(int, a["hora"].split(":"))
        t = time.localtime()
        return self._diz("alarme", a, e, f"Alarme para {h}:{m:02}, {'hoje' if (h, m) > (t.tm_hour, t.tm_min) else 'amanhã'}.", "alarme", a["hora"])

    def _apagar_alarme(self, a, e):
        r = self._diz("apagar_alarme", a, e, f"Tirei o alarme das {a['hora']}.", "apaga_alarme", a["hora"])
        return r if r["ok"] else {**r, "texto": f"Não achei alarme para {a['hora']}."}

    def _parar_alarme(self, a, e):
        """Se esta tocando, para. Senao, tira o temporizador; alarme marcado so sai pela hora, para nao tirar o errado."""
        r = self._diz("parar_alarme", a, e, "Parei.", "parar_alarme")
        if r["ok"]:
            return r
        if a["qual"] == "alarme":
            return {**r, "texto": "Nenhum alarme está tocando. Para tirar um marcado, diga a hora dele."}
        r = self._diz("parar_alarme", a, e, "Temporizador cancelado.", "apaga_temporizador")
        return r if r["ok"] else {**r, "texto": "Não há temporizador ligado."}

    def _luz(self, a, e):
        """So chega aqui pelo modelo ou por um "sim"; a regra ja vem com as lampadas escolhidas."""
        import regras
        r = regras.luz(a["nome"], a["ligar"], self.motor.lista())[0]
        if "luzes" in r:
            return self.luzes(set(map(tuple, r["luzes"])), a["ligar"], e)
        return {**self._feito("luz", a, False, r.get("diz") or r["pergunta"]), **({"pergunta": r} if "pergunta" in r else {})}

    def _mover_camera(self, a, e):
        """A camera nao conta quando chegou: por isso "virando", e nao "virei"."""
        p = next((p for p in self.motor.pontos() if p["id"] == a["id"]), None)
        a = {"posicao": a["posicao"]}
        if not p:
            return self._feito("mover_camera", a, False, "Essa posição da câmera não existe mais.")
        if e and not p.get("sem_lugar"):
            return self._feito("mover_camera", a, True, f"Viraria a câmera: {p['nome']}.", ensaio=True)
        erro = self.motor.vai(p["id"])
        return self._feito("mover_camera", a, not erro, erro.rstrip(".") + "." if erro else f"Virando a câmera: {p['nome']}.")

    def _opcao_camera(self, a, e):
        ok, t, x = opcoes.faz_camera(self.motor, a, e)
        return self._feito("opcao_camera", {"opcao": opcoes.OPS[a["dp"]][0][2:] if a["dp"] else "opções", "valor": opcoes._como(a["dp"], a["valor"]) if isinstance(a["valor"], bool) else a["valor"]}, ok, t, **x)

    def _girar_camera(self, a, e):
        ok, t, x = opcoes.faz_gira(self.motor, a, e)
        return self._feito("girar_camera", {"lado": a["lado"]}, ok, t, **x)

    def _opcao_luz(self, a, e):
        ok, t, x = opcoes.faz_luz(self.motor, a, e)
        if "acendeu" in x:
            self.memoria.mexeu([x.pop("acendeu")], True)
        return self._feito("opcao_luz", {"o_que": a["o_que"], "valor": a["valor"]}, ok, t, **x)

    def _tocar_musica(self, a, e):
        if e:
            return self._feito("tocar_musica", a, True, f"Procuraria e tocaria: {a['busca']}.", ensaio=True)
        it, certeza = escolhe(a["busca"], self.musica.procura(a["busca"]))
        if not it:
            return self._feito("tocar_musica", a, False, f"Não achei {a['busca']}.")
        nome = it["t"] + (f", de {it['a'].split(' • ')[0]}" if it["a"] else "")
        if not certeza:
            t = f"Não achei {a['busca']}. O mais perto é {nome}. Toco essa?"
            return {**self._feito("tocar_musica", a, False, t), "pergunta": {"pergunta": t, "toca": it["id"], "nome": nome}}
        return self.toca(it["id"], nome, a)

    def toca(self, i, nome, args=None):
        self.musica.toca(i)
        return self._feito("tocar_musica", args or {"busca": nome}, True, f"Tocando {nome}.")
