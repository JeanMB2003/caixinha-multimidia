"""As luzes da casa direto do motor Tuya, com a mesma cara de casa_ha.HA (estados, nomes_curtos, servico, otimista), sem o Home Assistant.

Quem mostra a casa (app Casa, app do Windows, pagina web, telinha) usa isto. Os botoes ja arrumados continuam com o codigo de antes
("light.spot"): /var/lib/multimidia/casa_local.json diz qual "num" do motor cada um e. Luz sem codigo antigo entra como "light.<num>".
  {"luzes": {"light.spot": "<num>"}}
O nome, o comodo e o aparelho sao sempre os do motor.
"""
import colorsys
import json
import os
import re
import socket
import threading
import time
import unicodedata

ARQ = os.path.join(os.environ.get("CX_VAR", "/var/lib/multimidia"), "casa_local.json")
SOQUETE = os.environ.get("DISP_SOQUETE", "/run/dispositivos/motor.sock")
FRIO, QUENTE = 6500, 2700
CONFERE = 3      # segundos para a luz confirmar; depois a tela volta ao que o motor diz
PORTAO = re.compile(r"\b(portao|portoes|porta|garagem|cancela)\b")      # o que da passagem para a rua
CONFIRME = "Confirme antes"
_lido = {"m": -1, "v": {}}


def config():
    """O arquivo, relido so quando muda. Estragado ou ausente: Home Assistant."""
    try:
        m = os.stat(ARQ).st_mtime_ns
        if m != _lido["m"]:
            with open(ARQ, encoding="utf8") as f:
                v = json.load(f)
            _lido.update(m=m, v=v if isinstance(v, dict) else {})
    except (OSError, ValueError):
        _lido.update(m=-1, v={})
    return _lido["v"]


def pergunta(a):
    """a: um aparelho do motor. Portao: abrir e fechar so com o sim da pessoa; parar vai sempre direto. A regra e esta em todo lugar (tela, PC e web)."""
    return a.get("tipo") == "cor" and bool(PORTAO.search(unicodedata.normalize("NFD", str(a.get("nome") or "")).encode("ascii", "ignore").decode().lower()))


def cor(a):
    """A cor de agora em #rrggbb; "" com a luz branca ou apagada."""
    return "#%02x%02x%02x" % tuple(a["rgb_color"][:3]) if a.get("rgb_color") and a.get("color_mode") in ("hs", "xy", "rgb", "rgbw", "rgbww") else ""


class Local:
    """ao_camera() quando muda algo em self.cameras {"camera.<ref>": {...}}, self.outros {"cover.<ref>" e "sensor.<ref>"} ou self.consumo: vao a parte, porque nao sao luz nem tomada.
    ao_mudar(ids | None) e ao_status(texto | None) como em casa_ha.HA; ao_falhar(texto) quando uma luz nao confirma."""

    def __init__(self, ao_mudar, ao_status=lambda t: None, ao_falhar=lambda t: None, ao_camera=lambda: None):
        self.ao_mudar, self.ao_status, self.ao_falhar, self.ao_camera, self.cameras = ao_mudar, ao_status, ao_falhar, ao_camera, {}
        self.outros, self.consumo, self.ao_estado = {}, {}, lambda e: None      # cortinas e medidores; {tomada: "842 W"}; ao_estado(estado inteiro do motor, ou None sem ele)
        self.estados, self.nomes_curtos, self.areas, self.ok, self.url, self.token = {}, {}, {}, False, "", ""
        self._trava, self._ws, self._motor, self._luz, self._ot, self._vez = threading.RLock(), None, None, {}, {}, {}
        threading.Thread(target=self._laco, daemon=True).start()

    # -- o que vem do motor
    def _laco(self):
        espera = 1
        while True:
            try:
                with socket.socket(socket.AF_UNIX) as s:
                    s.connect(SOQUETE)
                    with self._trava:
                        self._ws = s
                    with s.makefile("r", encoding="utf8") as f:
                        for x in f:
                            e = json.loads(x).get("estado")
                            if e is not None:
                                espera, novo = 1, not self.ok
                                self._motor, self.ok = e, True
                                if novo:
                                    self.ao_status(None)
                                self._monta(novo)
                                self.ao_estado(e)
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as x:
                print("casa local:", type(x).__name__, flush=True)
            with self._trava:
                self._ws, self.ok = None, False
                for a in (self._motor or {}).get("meus") or []:      # sem o motor nada responde: nao mostrar como se estivesse vivo
                    a.update(ligado=False, texto="Não respondeu")
                    for l in a.get("luzes") or []:
                        l["ligado"] = False
                self._ot = {}
            self.ao_status("O controle dos aparelhos não está respondendo")
            self._monta(True)
            self.ao_estado(None)
            time.sleep(espera)
            espera = min(espera * 2, 15)

    def _monta(self, tudo=False):
        with self._trava:
            ids, est, nomes, areas, luz = {n: e for e, n in (config().get("luzes") or {}).items()}, {}, {}, {}, {}
            for a in (self._motor or {}).get("meus") or []:
                for l in a.get("luzes") or []:
                    e = ids.get(l["num"]) or ("switch." if l["uso"] == "tomada" else "light.") + l["num"]
                    fs = {f["k"]: f for f in a.get("funcoes") or []} if a["tipo"] == "lam" else {}
                    st, luz[e], nomes[e], areas[e] = self._um(e, l, fs), (a["ref"], l["num"], fs), l["nome"], l.get("area") or ""
                    o = self._ot.get(e)
                    if o and (time.monotonic() > o[1] or st["state"] in (o[0]["state"], "unavailable")):
                        self._ot.pop(e); o = None
                    st = o[0] if o else st
                    v = self.estados.get(e)
                    st["lc"] = v["lc"] if v and v["state"] == st["state"] else time.time() if v else 0
                    est[e] = st
            mudou = {e for e in est.keys() | self.estados.keys() if est.get(e) != self.estados.get(e) or nomes.get(e) != self.nomes_curtos.get(e) or areas.get(e) != self.areas.get(e)}
            self.estados, self.nomes_curtos, self.areas, self._luz = est, nomes, areas, luz
            antes, ms = (self.cameras, self.outros, self.consumo), (self._motor or {}).get("meus") or []
            self.outros = {("cover." if a["tipo"] == "cor" else "sensor.") + a["ref"]: self._outro(a) for a in ms if a["tipo"] == "cor" or a["tipo"] == "out" and not a.get("luzes")}
            self.consumo = {e: v for e, (r, _n, _f) in luz.items() if e.startswith("switch.") and est[e]["state"] == "on" for a in ms if a["ref"] == r and a["tipo"] == "tom" and len(a["luzes"]) == 1 for v in [self._gasto(a)] if v}
            self.cameras = {"camera." + a["ref"]: self._camera(a) for a in ms if a["tipo"] == "cam"}
            virou = antes != (self.cameras, self.outros, self.consumo)
        if virou:
            self.ao_camera()
        if tudo or mudou:
            self.ao_mudar(None if tudo else mudou)

    @staticmethod
    def _um(e, l, fs):
        """A luz do motor no formato de estado que as telas ja leem."""
        at, on = {"friendly_name": l["nome"], "supported_color_modes": ["onoff"]}, l["v"] is True
        if e.startswith("switch."):
            at = {"friendly_name": l["nome"], "device_class": "outlet"}
        elif fs:
            m = [n for k, n in (("tom", "color_temp"), ("cor", "hs")) if k in fs] or (["brightness"] if "brilho" in fs else ["onoff"])
            at.update(supported_color_modes=m, color_mode=m[0], min_color_temp_kelvin=QUENTE, max_color_temp_kelvin=FRIO)
            if on and "brilho" in fs:
                at["brightness"] = max(3, round(fs["brilho"]["v"] * 2.55))
            if on and fs.get("cor", {}).get("ativo"):
                h = fs["cor"]["v"] / 100
                at.update(color_mode="hs", hs_color=[round(h * 360), 100], rgb_color=[round(x * 255) for x in colorsys.hsv_to_rgb(h, 1, 1)])
            elif on and "tom" in fs:
                at["color_temp_kelvin"] = round(QUENTE + (FRIO - QUENTE) * fs["tom"]["v"] / 100)
        return {"entity_id": e, "state": "unavailable" if not l["ligado"] or l["v"] is None else "on" if on else "off", "attributes": at}

    @staticmethod
    def _camera(a):
        """So controles: a imagem e com o Frigate. Em repouso ela nao esta fora do ar: acorda quando alguem abre os controles."""
        return {"ref": a["ref"], "nome": a["nome"], "area": a.get("area") or "", "ligado": bool(a.get("ligado")), "fora": Local._fora(a),
                "gira": bool(a.get("gira")), "opcoes": a.get("camera") or [], "posicoes": [{"id": p["id"], "nome": p["nome"]} for p in a.get("posicoes") or [] if p.get("n")]}

    def de_quem(self, e):
        """{"ref", "num"}: em que aparelho do motor esta luz ou tomada esta."""
        l = self._luz.get(e)
        return {"ref": l[0], "num": l[1]} if l else {"ref": "", "num": ""}

    @staticmethod
    def _fora(a):
        return not a.get("ligado") and bool(re.match("Fora da rede|A chave|Não respondeu", a.get("texto") or ""))

    @staticmethod
    def _gasto(a):
        v = next((f["v"] for f in a.get("funcoes") or [] if f["k"] == "le" and f["nome"] == "Consumo"), "")
        return "" if v == "0 W" else v

    @staticmethod
    def _outro(a):
        r = {"ref": a["ref"], "nome": a["nome"], "area": a.get("area") or "", "tipo": a["tipo"], "ligado": bool(a.get("ligado")), "fora": Local._fora(a)}
        return {**r, "pergunta": pergunta(a)} if a["tipo"] == "cor" else {**r, "medidas": [[str(f["v"])[:1].upper() + str(f["v"])[1:], f["nome"]] for f in a.get("funcoes") or [] if f["k"] == "le"]}

    # -- comandos
    def pede(self, **m):
        """Um pedido cru para o motor ({"faz": ...}). Devolve "" ou o motivo de nao dar. Quem chama confere antes o que pode."""
        with self._trava:
            try:
                if not self._ws:
                    raise OSError
                self._ws.sendall((json.dumps(m) + "\n").encode())
            except OSError:
                return "O controle dos aparelhos não está respondendo"
        return ""

    def cortina(self, e, quer, certeza=False):
        """quer: abre, para ou fecha. Portao sem certeza: devolve CONFIRME e nao manda nada."""
        c, a = self.outros.get(e), next((a for a in (self._motor or {}).get("meus") or [] if "cover." + a["ref"] == e), None)
        f = next((f for f in (a or {}).get("funcoes") or [] if f["k"] == "cortina"), None)
        if not c or not a:
            return "Essa cortina não está na Casa"
        if not c["ligado"] or not f:
            return c["nome"] + ": não respondeu"
        if quer != "para" and certeza is not True and pergunta(a):
            return CONFIRME
        return self.pede(faz="manda", ref=a["ref"], dp=f["dp"], v={"abre": "open", "para": "stop", "fecha": "close"}[quer])

    def camera(self, e, d):
        """Um pedido para a camera: {"olha": true} | {"gira": "1" cima, "3" direita, "5" baixo, "7" esquerda, "" para} | {"posicao": id} | {"dp", "v"}. Devolve "" ou o motivo de nao dar.
        Quem gira renova o pedido enquanto segura; sem renovar, o motor para a camera sozinho."""
        with self._trava:
            c = self.cameras.get(e)
            if not c:
                return "Essa câmera não está na Casa"
            m, o = {"ref": e.partition(".")[2]}, next((o for o in c["opcoes"] if o["dp"] == d.get("dp")), None)
            if d.get("olha") is True:
                m["faz"] = "olha"
            elif "posicao" in d:
                if d["posicao"] not in [p["id"] for p in c["posicoes"]]:
                    return "Essa posição não existe mais"
                m.update(faz="ponto", quer="vai", id=d["posicao"])
            elif d.get("gira") == "":      # parar vale sempre
                m.update(faz="gira", lado="")
            elif not c["ligado"]:
                return c["nome"] + ": não respondeu"
            elif c["gira"] and d.get("gira") in ("1", "3", "5", "7"):
                m.update(faz="gira", lado=d["gira"])
            elif o and self._cabe(o, d.get("v")):
                m.update(faz="manda", dp=o["dp"], v=d["v"])
            else:
                return c["nome"] + " não faz isso"
            try:
                if not self._ws:
                    raise OSError
                self._ws.sendall((json.dumps(m) + "\n").encode())
            except OSError:
                return "O controle dos aparelhos não está respondendo"
        return ""

    @staticmethod
    def _cabe(o, v):
        if o["k"] == "liga":
            return isinstance(v, bool)
        if o["k"] == "escolhe":
            return v in [x[0] for x in o["opcoes"]]
        return o["k"] == "nivel" and isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 100

    def servico(self, servico, dados):
        """Os mesmos pedidos que iam ao Home Assistant. Devolve "" ou o motivo de nao dar, para mostrar."""
        e, svc = dados.get("entity_id"), servico.partition("/")[2]
        with self._trava:
            l, st = self._luz.get(e), self.estados.get(e)
            if not l:
                return "Esse aparelho não está na Casa"
            if st["state"] == "unavailable" or not self._ws:
                return self.nomes_curtos[e] + ": não respondeu"
            ref, num, fs = l
            on = st["state"] != "on" if svc == "toggle" else svc == "turn_on"
            k, v = self._ajuste(fs, dados)
            if svc not in ("toggle", "turn_on", "turn_off") or (k and k not in fs):
                return self.nomes_curtos[e] + " não faz isso"
            m = {"faz": "manda", "ref": ref, "dp": fs[k]["dp"], "v": v} if k else {"faz": "manda", "num": num, "v": on}
            try:
                self._ws.sendall((json.dumps(m) + "\n").encode())
            except OSError:
                return "O controle dos aparelhos não está respondendo"
            self._supoe(e, state="on" if on else "off")
            vez = self._vez[e] = self._vez.get(e, 0) + 1
        self.ao_mudar({e})
        t = threading.Timer(CONFERE + .1, self._confere, (e, "on" if on else "off", vez)); t.daemon = True; t.start()
        return ""

    def nome(self, e, novo):
        """Outro nome, gravado no proprio motor: vale na tela, no PC, na web e na voz. Devolve "" ou o motivo de nao dar.
        A luz que usa o nome do aparelho troca o do aparelho; a tecla de um interruptor de varias troca so o dela."""
        novo = " ".join(str(novo).split())[:40]
        if not novo:
            return "Escreva um nome"
        if re.fullmatch(r"Ligar|Tecla \d+", novo):      # o motor le estes como "sem nome"
            return "Escolha outro nome"
        with self._trava:
            a, l = next(((a, l) for a in (self._motor or {}).get("meus") or [] for l in a.get("luzes") or [] if l["num"] == (self._luz.get(e) or (0, 0))[1]), (None, None))
            if not a:
                return "Esse aparelho não está na Casa"
            if not l["dp"]:
                return "Escolha primeiro a tecla dessa luz, nos ajustes do aparelho"
            m = {"faz": "configura", "ref": a["ref"]}
            if a["tipo"] == "lam" or len(a["luzes"]) == 1 and l["nome"] == a["nome"]:
                m.update(nome=novo, teclas={l["dp"]: {"nome": ""}})
            else:
                m["teclas"] = {l["dp"]: {"nome": novo}}
            try:
                if not self._ws:
                    raise OSError
                self._ws.sendall((json.dumps(m) + "\n").encode())
            except OSError:
                return "O controle dos aparelhos não está respondendo"
        return ""

    @staticmethod
    def _ajuste(fs, d):
        if "brightness_pct" in d:
            return "brilho", max(1, min(100, int(d["brightness_pct"])))
        if "color_temp_kelvin" in d:
            return "tom", max(0, min(100, round((d["color_temp_kelvin"] - QUENTE) * 100 / (FRIO - QUENTE))))
        if "hs_color" in d or "rgb_color" in d:
            h, s, _ = (d["hs_color"][0] / 360, d["hs_color"][1] / 100, 1) if "hs_color" in d else colorsys.rgb_to_hsv(*[x / 255 for x in d["rgb_color"]])
            if s > .4 or "tom" not in fs:
                return "cor", round(h * 100) % 100
            return "tom", 60 if s <= .12 else 15 if h < .2 or h > .9 else 100      # o motor so faz cor cheia: cor clara vira luz branca, neutra, quente ou fria
        return "", None

    def _supoe(self, eid, **m):
        st, ats = self.estados.get(eid), m.pop("attributes", None)
        if st and st["state"] != "unavailable":
            st = {**st, **m, "attributes": {**st["attributes"], **(ats or {})}, "lc": time.time()}
            self._ot[eid], self.estados[eid] = (st, time.monotonic() + CONFERE), st

    def otimista(self, eid, **m):
        """Nada a fazer: servico() ja mostra na hora, e so quando o pedido saiu mesmo."""

    def _confere(self, e, quer, vez):
        self._monta()
        st = self.estados.get(e)
        if st and st["state"] != quer and vez == self._vez[e]:
            self.ao_falhar(self.nomes_curtos.get(e, "A luz") + ": não respondeu")

    def _manda(self, *a, **k):
        return None

    def baixa(self, _caminho):
        raise OSError("sem Home Assistant")
