"""Bluetooth e saida de som. Quem troca a saida e o servico caixinha-bt, como nos botoes da tela; a conexao e pedida aqui direto ao bluez,
porque so assim se sabe na hora se ela falhou. So mexe com aparelho ja pareado: nada de parear, esquecer ou procurar."""
import json
import re
import subprocess
import time
import urllib.request

import lugares
from luzes import lista
from texto import numeros, parece, plano

CONECTA, APARECE, LIGA = 20, 10, 5      # segundos: conectar, virar saida, ligar o bluetooth. Somados cabem no limite da conversa
LOCAL = r"(?:caixas?(?: (?:d[eoa] )?(?:som|sons|sol|sono|sao))?|alto falantes?|som (?:local|normal|da caixinha)|caixinha|aqui|saida (?:local|normal)|cabo|com fio)"
BARRA = r"(?:sound ?bar|saund ?bar|barra(?: de som)?|home theater|caixa bluetooth|caixa de som bluetooth|bluetooth|fones?(?: de ouvido)?)"
_CEM = dict(zip("cem duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos".split(), range(100, 1000, 100)))


def junta(t):
    """"HT S quatrocentos" e "HT-S400" -> "hts400"."""
    t = re.sub(r"\b(" + "|".join(_CEM) + r")\b", lambda m: str(_CEM[m[1]]), plano(t))
    return re.sub(r"[^a-z0-9]", "", numeros(t))


def parece_som(t):
    """O nome dito e de um aparelho de som? Para "liga a HT-S400" nao virar pedido de lampada."""
    t = plano(t).strip()
    return bool(re.fullmatch(rf"(?:(?:a|o|as|os|na|no) )?(?:{BARRA}|caixas? de som)", t) or re.search(r"\bht\b|\bhts", t) or re.search(r"[a-z].*[1-9]\d{2}$", junta(t)))


def bus(*args, prazo=5):
    """Conversa com o bluez. Devolve o texto, ou levanta OSError com o motivo."""
    try:
        r = subprocess.run(["busctl", "--address=" + lugares.BLUETOOTH, "--json=short", f"--timeout={prazo}", "call", "org.bluez", *args],
                           capture_output=True, text=True, timeout=prazo + 3, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as e:
        raise OSError("sem resposta") from e
    if r.returncode:
        raise OSError(r.stderr.strip()[-160:])
    return r.stdout


def _servico(comando=None, valor=""):
    d = None if comando is None else json.dumps({"comando": comando, "valor": valor}).encode()
    q = urllib.request.Request(lugares.SAIDAS + ("/estado" if d is None else "/comando"), data=d, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(q, timeout=6) as r:
        return json.load(r)


def _espera(f, prazo):
    fim = time.monotonic() + prazo
    while True:
        v = f()
        if v or time.monotonic() > fim:
            return v
        time.sleep(.4)


class Aparelhos:
    def __init__(self, bus=bus, servico=_servico):
        self.bus, self.servico = bus, servico

    def _bluez(self):
        """-> (ligado, [{"nome", "mac", "som", "conectado", "caminho"}]) so com os pareados."""
        o = json.loads(self.bus("/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects"))["data"][0]
        liga, l = False, []
        for caminho, i in o.items():
            liga = liga or bool((i.get("org.bluez.Adapter1") or {}).get("Powered", {}).get("data"))
            d = {k: v.get("data") for k, v in (i.get("org.bluez.Device1") or {}).items()}
            if d.get("Paired"):
                l.append({"nome": d.get("Alias") or d["Address"], "mac": d["Address"], "som": str(d.get("Icon", "")).startswith("audio"), "conectado": bool(d.get("Connected")), "caminho": caminho})
        return liga, l

    @staticmethod
    def acha(dito, saidas, pareados):
        """-> saida ({"id"}) ou pareado ({"mac"}) que a pessoa quis dizer, ou None."""
        p, j = re.sub(r"^(?:(?:a|o|as|os|na|no|em|para|pra|meu|minha)\s+)+", "", plano(dito).strip()), junta(dito)
        locais = [s for s in saidas if "bluez" not in s["id"]]
        if re.fullmatch(LOCAL, p) and locais:
            return next((s for s in locais if s["id"] == "caixinha_local"), locais[0])
        tudo = [s for s in locais] + pareados
        num = re.search(r"\d{3,}", j)
        c = [x for x in tudo if num and num[0] in junta(x["nome"])]
        if len(c) == 1:
            return c[0]
        notas = sorted(((parece(j, junta(x["nome"])) + (.3 if len(j) > 2 and (j in junta(x["nome"]) or junta(x["nome"]) in j) else 0), i) for i, x in enumerate(tudo)), reverse=True)
        if notas and notas[0][0] >= .7 and (len(notas) == 1 or notas[0][0] - notas[1][0] > .1):
            return tudo[notas[0][1]]
        de_som = [x for x in pareados if x["som"]]
        if re.fullmatch(BARRA, p) and len(de_som) == 1:
            return de_som[0]
        return next((s for s in locais if "hdmi" in s["id"].lower()), None) if re.fullmatch(r"tv|hdmi|televisao|lg|(?:outr[oa] |segund[oa] )?(?:monitor|tela)", p) else None

    def _na(self, mac):
        return mac.replace(":", "_") in str(self.servico().get("saida_atual"))

    def usa(self, dito, ensaio=False):
        """Conecta se precisar e poe o som la. -> (deu certo, texto, pergunta ou None)"""
        e = self.servico()
        try:
            ligado, pares = self._bluez()
        except (OSError, ValueError, KeyError):
            ligado, pares = None, []
        nomes = [s["nome"] for s in e["saidas"] if "bluez" not in s["id"]] + [x["nome"] for x in pares]
        if not dito:
            t = f"Para qual? {', '.join(nomes[:-1])} ou {nomes[-1]}?" if len(nomes) > 1 else f"Só tenho {nomes[0]}." if nomes else "Não achei nenhuma saída de som."
            return False, t, {"pergunta": t, "aparelho": True} if len(nomes) > 1 else None
        a = self.acha(dito, e["saidas"], pares)
        if not a:
            return False, "O Bluetooth não respondeu." if ligado is None else f"Não achei {dito}. Já pareados: {lista([x['nome'] for x in pares])}." if pares else f"Não achei {dito}. Nenhum aparelho está pareado.", None
        nome = a["nome"]
        if "id" in a:
            if e.get("saida_atual") == a["id"]:
                return True, f"O som já está em {nome}.", None
            if ensaio:
                return True, f"Mudaria a saída para {nome}.", None
            self.servico("saida", a["id"])
            ok = _espera(lambda: self.servico().get("saida_atual") == a["id"], 5)
            return bool(ok), f"Saída alterada para {nome}." if ok else f"Não consegui mudar a saída para {nome}.", None
        if self._na(a["mac"]):
            return True, f"O som já está em {nome}.", None
        if ensaio:
            return True, f"Conectaria e mudaria a saída para {nome}.", None
        if not ligado:
            self.servico("bt_ligado", "on")
            _espera(lambda: self._bluez()[0], LIGA)
        if not a["conectado"]:
            try:
                self.bus(a["caminho"], "org.bluez.Device1", "Connect", prazo=CONECTA)
            except OSError as x:
                print("bluetooth:", str(x)[-90:], flush=True)
                if not any(y["mac"] == a["mac"] and y["conectado"] for y in self._bluez()[1]):
                    return False, f"Não consegui parear com {nome}. Veja se está ligado e por perto.", None
        self.servico("conectar", a["mac"])      # ja conectado: o servico so espera a saida nascer e passa o som para ela
        ok = _espera(lambda: self._na(a["mac"]), APARECE)
        return bool(ok), f"Saída alterada para {nome}." if ok else f"Conectei em {nome}, mas o som não passou para lá.", None

    def solta(self, dito="", ensaio=False):
        pares = [x for x in self._bluez()[1] if x["conectado"]]
        a = self.acha(dito, [], pares) if dito else pares[0] if len(pares) == 1 else None
        if not a:
            return not pares, "Nenhum aparelho Bluetooth está conectado." if not pares else f"Conectados: {lista([x['nome'] for x in pares])}. Diga qual desconectar.", None
        if ensaio:
            return True, f"Desconectaria {a['nome']}.", None
        era = self._na(a["mac"])
        self.bus(a["caminho"], "org.bluez.Device1", "Disconnect", prazo=8)
        if era:
            self.servico("saida", "caixinha_local")
        return True, f"Desconectei {a['nome']}." + (" O som voltou para as caixas de som." if era else ""), None

    def conta(self, quais):
        """Responde "em que saida esta" e "quais aparelhos tem"."""
        if quais == "saida":
            e = self.servico()
            return True, "O som está em " + next((s["nome"] for s in e["saidas"] if s["id"] == e.get("saida_atual")), "nenhuma saída que eu conheça") + ".", None
        l = self._bluez()[1]
        return True, f"Pareados: {lista([x['nome'] + (' (conectado)' if x['conectado'] else '') for x in l])}." if l else "Nenhum aparelho está pareado.", None


# -- o que a pessoa diz
_PARA = r"(?:para|pra|pro|na|no|em|pela|pelo|de volta (?:para|pra)|(?:para|pra) (?:a|o|as|os))"
_MUDA = r"(?:mud[ae]r?|troc[ae]r?|troque|pass[ae]r?|coloc[ae]r?|coloque|poe|bota|jog[ae]r?|jogue|mand[ae]r?|volt[ae]r?|deix[ae]r?|alter[ae]r?|quero|us[ae]r?|sai[ar]?)"
_VOL = r"(?:o |a )?(?:maximo|minimo|metade|talo|mudo|cem|\d+(?: por cento| ?%)?)(?: por cento)?"


def _f(quer, nome=""):
    return [{"faz": ("saida_de_som", {"quer": quer, "aparelho": " ".join(nome.split())[:60]})}]


def entende(o, p):
    m = re.search(rf"\bd[aeo]s? (?P<de>(?:{BARRA}|{LOCAL}|\S*ht\S*(?: \w+){{0,2}}?|\w+ \w*\d{{3}}|\w*\d{{3}})) (?:para|pra) (?=\S)", p)
    if m and re.search(r"\b(saida|som|audio|troc\w*|mud\w*|pass\w*|toc\w*)\b", p[:m.start()]):      # "da HT-S400 para a caixa de som": vale o destino
        o = o[:m.start()] + o[m.end("de") + 1:]
        p = plano(o)
    def corta(m):
        x = o[m.start("x"):m.end("x")].strip()
        z = re.match(r"(?:(?:a|o|as|os|na|no|ao|em|com|meu|minha|aparelho|dispositivo|blu\w*(?= \w))\s+)*", plano(x))
        return x[z.end():]
    if re.fullmatch(r"(?:qual|onde|em que|em qual|por onde)\b.*\b(?:saida|som|audio)\b.*", p) and re.search(r"\bsaida\b|\bsaindo\b|\bonde\b", p):
        return _f("saida")
    if re.fullmatch(r"(?:quais|que|mostra|lista|diz)\b.*\b(?:pareados?|bluetooths?|conectados?)\b.*", p) and re.search(r"aparelh|dispositiv|pareado|conectado|quais", p):
        return _f("lista")
    m = re.fullmatch(r"(?:des(?:conect|parei|emparelh)\w*|desliga\w*(?= (?:a |o )?(?:sound|barra|ht\b|hts)))\b(?P<x>.*)", p)
    if m:
        x = corta(m)
        return _f("desconectar", "" if re.fullmatch(r"(?:tudo|bluetooth|isso|ele|ela|som)?", plano(x)) else x)
    m = re.fullmatch(r"(?:conect[ae]r?|conecte|reconect[ae]r?|parei[ae]r?|parear|emparelh[ae]r?|se conect[ae]r?)\b(?P<x>.*)", p)
    if m:
        x = corta(m)
        return None if re.search(r"\b(wi ?fi|rede|internet)\b", plano(x)) else _f("usar", re.sub(r"\s+(?:no|pelo|via|por) bluetooth$", "", x, flags=re.I))
    m = re.fullmatch(rf"(?:{_MUDA}\s+)?(?:a |o |minha )?saida(?: d[eo] (?:som|audio)| do sistema)?(?P<x>.*)", p)
    if m and (m["x"].strip() or re.match(_MUDA, p)):
        x = re.sub(rf"^(?:{_PARA}\s+)+", "", plano(m["x"]).strip())
        x = o[len(p) - len(x):] if x else ""
        return _f("usar", "" if plano(x) in ("outra", "outro", "proxima") else re.sub(r"^(?:(?:a|o|as|os|outra)\s+)+", "", x, flags=re.I))
    m = re.fullmatch(rf"(?:{_MUDA}\s+)?(?:o |a )?(?:som|audio|musica)(?: (?:sair|tocar|saindo|tocando))?\s+{_PARA}\s+(?P<x>.*)", p)
    if m and not re.fullmatch(_VOL, m["x"]) and (re.fullmatch(LOCAL + "|" + BARRA, re.sub(r"^(?:a|o|as|os) ", "", m["x"])) or parece_som(m["x"]) or not re.search(r"\bmusica\b", p) and re.match(r"(?:tv|hdmi|televisao|optiplex)$", m["x"])):
        return _f("usar", corta(m))
    m = re.fullmatch(rf"(?:quero )?(?:ouvir|escutar|toc[ae]r?)(?: (?:o som|a musica|isso|tudo))? {_PARA} (?P<x>.*?)(?: da sala)?", p)
    if m and parece_som(m["x"]):
        return _f("usar", corta(m))
    m = re.fullmatch(r"(?:us[ae]r?|toc[ae]r? (?:na|no)|lig(?:a|ar|ue)|ativ[ae]r?|troc[ae]r? (?:para|pra)|mud[ae]r? (?:para|pra)|volt[ae]r? (?:para|pra))\s+(?P<x>.*)", p)
    if m and parece_som(m["x"]) and not re.fullmatch(r"(?:o )?bluetooth", m["x"]):
        return _f("usar", corta(m))
    return None
