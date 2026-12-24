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

ARQ = os.path.join(os.environ.get("CX_VAR", "/var/lib/multimidia"), "casa_local.json")
SOQUETE = os.environ.get("DISP_SOQUETE", "/run/dispositivos/motor.sock")
FRIO, QUENTE = 6500, 2700
CONFERE = 3      # segundos para a luz confirmar; depois a tela volta ao que o motor diz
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


def cor(a):
    """A cor de agora em #rrggbb; "" com a luz branca ou apagada."""
    return "#%02x%02x%02x" % tuple(a["rgb_color"][:3]) if a.get("rgb_color") and a.get("color_mode") in ("hs", "xy", "rgb", "rgbw", "rgbww") else ""


class Local:
    """ao_mudar(ids | None) e ao_status(texto | None) como em casa_ha.HA; ao_falhar(texto) quando uma luz nao confirma."""

    def __init__(self, ao_mudar, ao_status=lambda t: None, ao_falhar=lambda t: None):
        self.ao_mudar, self.ao_status, self.ao_falhar = ao_mudar, ao_status, ao_falhar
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
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as x:
                print("casa local:", type(x).__name__, flush=True)
            with self._trava:
                self._ws, self.ok = None, False
                for a in (self._motor or {}).get("meus") or []:      # sem o motor nada responde: nao mostrar como se estivesse vivo
                    for l in a.get("luzes") or []:
                        l["ligado"] = False
                self._ot = {}
            self.ao_status("O Tuya Local não está respondendo")
            self._monta(True)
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

    # -- comandos
    def servico(self, servico, dados):
        """Os mesmos pedidos que iam ao Home Assistant. Devolve "" ou o motivo de nao dar, para mostrar."""
        e, svc = dados.get("entity_id"), servico.partition("/")[2]
        with self._trava:
            l, st = self._luz.get(e), self.estados.get(e)
            if not l:
                return "Esse aparelho não está no Tuya Local"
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
                return "O Tuya Local não está respondendo"
            self._supoe(e, state="on" if on else "off")
            vez = self._vez[e] = self._vez.get(e, 0) + 1
        self.ao_mudar({e})
        t = threading.Timer(CONFERE + .1, self._confere, (e, "on" if on else "off", vez)); t.daemon = True; t.start()
        return ""

    def nome(self, e, novo):
        """Outro nome, gravado no proprio motor: vale no Tuya Local, na tela, no PC, na web e na voz. Devolve "" ou o motivo de nao dar.
        A luz que usa o nome do aparelho troca o do aparelho; a tecla de um interruptor de varias troca so o dela."""
        novo = " ".join(str(novo).split())[:40]
        if not novo:
            return "Escreva um nome"
        if re.fullmatch(r"Ligar|Tecla \d+", novo):      # o motor le estes como "sem nome"
            return "Escolha outro nome"
        with self._trava:
            a, l = next(((a, l) for a in (self._motor or {}).get("meus") or [] for l in a.get("luzes") or [] if l["num"] == (self._luz.get(e) or (0, 0))[1]), (None, None))
            if not a:
                return "Esse aparelho não está no Tuya Local"
            if not l["dp"]:
                return "Escolha primeiro a tecla dessa luz no Tuya Local"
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
                return "O Tuya Local não está respondendo"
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
