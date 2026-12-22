"""Aparelhos do Home Assistant para os widgets e atalhos. A conexao e a mesma da interface antiga (casa_ha.HA)."""
import threading
import time

import casa_ha as ch
from partes.arquivos import grava, le

SERVE = ("light", "switch", "fan", "input_boolean", "cover", "lock", "scene", "script", "climate", "media_player",
         "button", "input_button", "humidifier", "valve", "siren", "vacuum")
PERGUNTA = ("cover", "lock", "valve", "siren")  # portao e fechadura: confirma antes


class Casa:
    def __init__(self, avisa):
        """avisa(): chamado (em outra linha) quando algo mudou."""
        self.erro, self.areas = "", {}
        self.nomes = le("casa_nomes.json", {})       # nomes dados aqui; o Home Assistant nao fica sabendo
        self.ha = ch.HA(lambda _e: avisa(), lambda t: (setattr(self, "erro", t or ""), avisa()))
        self._avisa = avisa
        threading.Thread(target=self._le_areas, daemon=True).start()

    def _le_areas(self):
        """Em que comodo fica cada aparelho; confere de novo a cada 10 min."""
        while True:
            try:
                ar, dev, ent = (self.ha._manda({"type": "config/" + t}, esperar=True) if self.ha.ok else None
                                for t in ("area_registry/list", "device_registry/list", "entity_registry/list_for_display"))
            except Exception as e:
                print("comodos:", type(e).__name__, flush=True)
                ar = dev = ent = None
            if ar is not None and dev is not None and ent:
                nome, onde = {a["area_id"]: a["name"] for a in ar}, {d["id"]: d.get("area_id") for d in dev}
                n = {e["ei"]: nome.get(e.get("ai") or onde.get(e.get("di")), "") for e in ent.get("entities", [])}
                if n != self.areas:
                    self.areas = n
                    self._avisa()
                time.sleep(600)
            time.sleep(4)

    def _um(self, eid, st):
        dom, a, on = eid.split(".")[0], st.get("attributes", {}), ch.ligado(st)
        txt = ch.texto_estado(st)
        if dom == "light":
            txt = "Acesa" if on else "Apagada" if st["state"] == "off" else txt
        b = a.get("brightness")
        modos = set(a.get("supported_color_modes") or [])
        nome = self.ha.nomes_curtos.get(eid) or a.get("friendly_name") or eid
        return {"id": eid, "nome": self.nomes.get(eid) or str(nome), "nomeHa": str(nome), "estado": txt, "on": on, "ic": ch.mdi(ch.ha_icone(st)), "dom": dom,
                "brilho": round(b / 2.55) if b else 0, "regula": dom == "light" and bool(modos - {"onoff", "unknown"}),
                "pergunta": dom in PERGUNTA, "area": self.areas.get(eid, ""), **self._cores(dom, a, modos), "fora": st.get("state") == "unavailable"}

    @staticmethod
    def _cores(dom, a, modos):
        if dom != "light":
            return {}
        ini, fim = a.get("min_color_temp_kelvin") or 2000, a.get("max_color_temp_kelvin") or 6500
        k = a.get("color_temp_kelvin")
        return {"quente": "color_temp" in modos, "colorida": bool(modos & {"hs", "rgb", "xy", "rgbw", "rgbww"}),
                "tom": max(0, min(1, (k - ini) / max(1, fim - ini))) if k else .5}

    def tom(self, eid, v):
        a = (self.ha.estados.get(eid) or {}).get("attributes", {})
        ini, fim = a.get("min_color_temp_kelvin") or 2000, a.get("max_color_temp_kelvin") or 6500
        self.ha.servico("light/turn_on", {"entity_id": eid, "color_temp_kelvin": round(ini + (fim - ini) * max(0, min(1, v)))})

    def cor(self, eid, c):
        self.ha.servico("light/turn_on", {"entity_id": eid, "rgb_color": [int(c[i:i + 2], 16) for i in (1, 3, 5)]})

    def renomeia(self, eid, novo):
        """Vazio, ou igual ao do Home Assistant, volta ao original."""
        novo, st = " ".join(str(novo).split())[:40], self.ha.estados.get(eid)
        self.nomes = {k: v for k, v in le("casa_nomes.json", {}).items() if k != eid}
        if novo and novo != (self._um(eid, st)["nomeHa"] if st else None):
            self.nomes[eid] = novo
        grava("casa_nomes.json", self.nomes)

    def tudo(self):
        return {e: self._um(e, s) for e, s in list(self.ha.estados.items()) if e.split(".")[0] in SERVE}

    def toca(self, eid):
        st = self.ha.estados.get(eid)
        if not st:
            return
        antes, dom = st["state"], eid.split(".")[0]
        if dom in ch.LIGAVEIS and dom not in ("cover", "lock", "media_player", "climate", "valve"):
            self.ha.otimista(eid, state="off" if antes == "on" else "on")
        svc = {"scene": "scene/turn_on", "script": "script/turn_on", "button": "button/press", "input_button": "input_button/press",
               "lock": "lock/unlock" if antes == "locked" else "lock/lock", "cover": "cover/toggle", "valve": "valve/toggle",
               "media_player": "media_player/media_play_pause",
               "vacuum": "vacuum/return_to_base" if antes == "cleaning" else "vacuum/start"}.get(dom, "homeassistant/toggle")
        self.ha.servico(svc, {"entity_id": eid})

    def liga(self, eid, on):
        """So luz, tomada e ventilador: o que nao tem perigo fazer sem perguntar."""
        if eid.split(".")[0] not in ("light", "switch", "fan", "input_boolean"):
            return "esse aparelho precisa de confirmacao na tela"
        self.ha.otimista(eid, state="on" if on else "off")
        self.ha.servico("homeassistant/turn_" + ("on" if on else "off"), {"entity_id": eid})

    def brilho(self, eid, pct):
        pct = max(1, min(100, int(pct)))
        self.ha.otimista(eid, state="on", attributes={"brightness": round(pct * 2.55)})
        self.ha.servico("light/turn_on", {"entity_id": eid, "brightness_pct": pct})
