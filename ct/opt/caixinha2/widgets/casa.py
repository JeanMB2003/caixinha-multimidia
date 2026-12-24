"""Aparelhos da casa para os widgets e atalhos, do motor Tuya (casa_local). voz: mudo e ajustes do microfone, direto no programa de voz."""
import casa_ha as ch
import casa_local as cl
from voz_local import VozLocal

SERVE = ("light", "switch", "fan", "input_boolean", "cover", "lock", "scene", "script", "climate", "media_player",
         "button", "input_button", "humidifier", "valve", "siren", "vacuum")
PERGUNTA = ("cover", "lock", "valve", "siren")  # portao e fechadura: confirma antes


class Casa:
    def __init__(self, avisa, falhou=lambda t: None):
        """avisa(): chamado (em outra linha) quando algo mudou. falhou(texto): uma luz nao respondeu."""
        self.de = cl.Local(lambda _e: avisa(), lambda _t: avisa(), falhou)
        self.voz = VozLocal(lambda _e: avisa(), falhou)

    def _um(self, eid, st):
        dom, a, on = eid.split(".")[0], st.get("attributes", {}), ch.ligado(st)
        txt = ch.texto_estado(st)
        if dom == "light":
            txt = "Acesa" if on else "Apagada" if st["state"] == "off" else txt
        elif dom == "switch":
            txt = "Ligada" if on else "Desligada" if st["state"] == "off" else txt
        if st["state"] == "unavailable":
            txt = "Fora do ar"
        b = a.get("brightness")
        modos = set(a.get("supported_color_modes") or [])
        nome = self.de.nomes_curtos.get(eid) or a.get("friendly_name") or eid
        return {"id": eid, "nome": str(nome), "estado": txt, "on": on, "ic": ch.mdi(ch.ha_icone(st)), "dom": dom,
                "brilho": round(b / 2.55) if b else 0, "regula": dom == "light" and bool(modos - {"onoff", "unknown"}),
                "pergunta": dom in PERGUNTA, **self.de.de_quem(eid), "area": self.de.areas.get(eid, ""), **self._cores(dom, a, modos), "fora": st.get("state") == "unavailable"}

    @staticmethod
    def _cores(dom, a, modos):
        if dom != "light":
            return {}
        ini, fim = a.get("min_color_temp_kelvin") or 2000, a.get("max_color_temp_kelvin") or 6500
        k = a.get("color_temp_kelvin")
        return {"quente": "color_temp" in modos, "colorida": bool(modos & {"hs", "rgb", "xy", "rgbw", "rgbww"}),
                "tom": max(0, min(1, (k - ini) / max(1, fim - ini))) if k else .5, "cor": cl.cor(a)}

    def tom(self, eid, v):
        a = (self.de.estados.get(eid) or {}).get("attributes", {})
        ini, fim = a.get("min_color_temp_kelvin") or 2000, a.get("max_color_temp_kelvin") or 6500
        return self.de.servico("light/turn_on", {"entity_id": eid, "color_temp_kelvin": round(ini + (fim - ini) * max(0, min(1, v)))})

    def cor(self, eid, c):
        return self.de.servico("light/turn_on", {"entity_id": eid, "rgb_color": [int(c[i:i + 2], 16) for i in (1, 3, 5)]})

    def renomeia(self, eid, novo):
        """Troca o nome de verdade, para todos. -> "" ou o motivo de nao dar"""
        return self.de.nome(eid, novo)

    def tudo(self):
        return {e: self._um(e, s) for e, s in list(self.de.estados.items()) if e.split(".")[0] in SERVE}

    def toca(self, eid):
        st = self.de.estados.get(eid)
        if not st:
            return ""
        antes, dom = st["state"], eid.split(".")[0]
        if dom in ch.LIGAVEIS and dom not in ("cover", "lock", "media_player", "climate", "valve"):
            self.de.otimista(eid, state="off" if antes == "on" else "on")
        svc = {"scene": "scene/turn_on", "script": "script/turn_on", "button": "button/press", "input_button": "input_button/press",
               "lock": "lock/unlock" if antes == "locked" else "lock/lock", "cover": "cover/toggle", "valve": "valve/toggle",
               "media_player": "media_player/media_play_pause",
               "vacuum": "vacuum/return_to_base" if antes == "cleaning" else "vacuum/start"}.get(dom, "homeassistant/toggle")
        return self.de.servico(svc, {"entity_id": eid})

    def liga(self, eid, on):
        """So luz, tomada e ventilador: o que nao tem perigo fazer sem perguntar."""
        if eid.split(".")[0] not in ("light", "switch", "fan", "input_boolean"):
            return "esse aparelho precisa de confirmacao na tela"
        self.de.otimista(eid, state="on" if on else "off")
        return self.de.servico("homeassistant/turn_" + ("on" if on else "off"), {"entity_id": eid})

    def brilho(self, eid, pct):
        pct = max(1, min(100, int(pct)))
        self.de.otimista(eid, state="on", attributes={"brightness": round(pct * 2.55)})
        return self.de.servico("light/turn_on", {"entity_id": eid, "brightness_pct": pct})
