"""ajustes.json: as mesmas chaves da interface antiga (telinha e app do PC leem o arquivo), mais as da 2.0."""
import time

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from partes.arquivos import grava, le

PADRAO = {
    "not_brilho": True, "not_brilho_pct": 30, "not_quente": True, "not_quente_nivel": 2, "not_dnd": False, "cor_balanco": 0,
    "dnd_agora": False, "dnd_prog": False, "dnd_ini": 23, "dnd_fim": 7, "dnd_dias": [0, 1, 2, 3, 4, 5, 6],
    "dnd_limitar": True, "dnd_limite": 30, "dnd_cam_urgente": True, "dnd_relogio": True,
    "vol_max": 100, "escala": 1.0,
    "notif_pessoa": True, "notif_carro": True, "notif_moto": True, "notif_outros": False, "notif_ha": True, "notif_pip": True,
    "notif_segundos": 12, "notif_tam": "m", "notif_lugar": "bd", "notif_monitor": "prin", "notif_repete": True, "notif_apps": {}, "notif_descanso": "urgentes", "notif_descanso_tam": "", "notif_privado": True, "notif_luz": {},
    "pin": "", "pin_descanso": False, "pin_conexoes": False, "pin_apps": [],
    "teclado_virtual": True, "teclado_com_fisico": False, "teclado_tam": 1.25,
    "trackpad_vel": .5, "navegador": "", "min_par": "juntos", "mini_barra": True, "tela_lado": "pe", "cantos_retos": [], "cantos_tela": ["caixinha"], "tela_escala": {"pe": 100, "deitada": 80}, "rede_grafico": True, "seg_app": "cartoes", "pip_tam": "m", "pip_larg": 0, "pip_lugar": [], "casa_fixos": None, "casa_dobrados": [], "deck": None, "flut_fixo": True, "roda": 1.0,
    "ef_ini": "cresce", "ef_bar": "vira", "ef_gav": "vira", "ef_fundo": "tema",   # como os apps abrem (qml/abrir)
    "central": {"largos": ["wifi", "bt", "som", "casa"], "redondos": ["dnd", "noite", "descanso", "kronos"], "camera": False},
}
DESCANSO = {"ativo": True, "minutos": 5, "escurecer": True, "escuro_min": 5, "antiburn": True, "dois_toques": True, "musica_sai": True, "player": True,
            "brilho_noite": True, "relogio": True}


def na_faixa(h, ini, fim):
    if ini == fim:
        return False
    return (h >= ini or h < fim) if ini > fim else (ini <= h < fim)


class Prefs(QObject):
    mudou = Signal()

    def __init__(self, cx):
        super().__init__(cx)
        self.p = self.d = {}
        self._dnd = False
        self._rele()
        t = QTimer(self); t.timeout.connect(self._rele); t.start(3000)   # o app do PC e a telinha tambem gravam

    def _rele(self):
        p, d = {**PADRAO, **le("ajustes.json", {})}, {**DESCANSO, **le("descanso.json", {})}
        dnd = self._calcula(p)
        if (p, d, dnd) != (self.p, self.d, self._dnd):
            self.p, self.d, self._dnd = p, d, dnd
            self.mudou.emit()

    def poe(self, **k):
        grava("ajustes.json", {**le("ajustes.json", {}), **k})
        self._rele()

    @Slot(str, "QVariant")
    def muda(self, chave, valor):
        """Chamado pela tela. "d.x" e do descanso. O PIN so muda por trocaPin."""
        v = valor.toVariant() if hasattr(valor, "toVariant") else valor
        if isinstance(v, float) and v.is_integer() and chave not in ("escala", "teclado_tam", "roda"):
            v = int(v)
        if chave.startswith("d.") and chave[2:] in DESCANSO:
            grava("descanso.json", {**le("descanso.json", {}), chave[2:]: v})
            self._rele()
        elif chave in PADRAO and chave != "pin":
            self.poe(**{chave: v})

    @staticmethod
    def _calcula(p):
        if p["dnd_agora"]:
            return True
        if not p["dnd_prog"]:
            return False
        t = time.localtime()   # a faixa que passa da meia-noite conta pelo dia em que comecou
        dia = t.tm_wday if t.tm_hour >= p["dnd_ini"] or p["dnd_ini"] <= p["dnd_fim"] else (t.tm_wday - 1) % 7
        return dia in p["dnd_dias"] and na_faixa(t.tm_hour, int(p["dnd_ini"]), int(p["dnd_fim"]))

    def dnd(self):
        return self._dnd

    def teto_volume(self):
        t = int(self.p["vol_max"])
        return min(t, int(self.p["dnd_limite"])) if self.p["dnd_limitar"] and self._dnd else t

    # -- PIN: a tela nunca le o numero, so pergunta se esta certo
    @Slot(str, result=bool)
    def confere(self, pin):
        return bool(self.p["pin"]) and pin == str(self.p["pin"])

    @Slot(str, result=bool)
    def trocaPin(self, novo):
        if novo and not (novo.isdigit() and len(novo) == 4):
            return False
        self.poe(pin=novo)
        return True

    v = Property("QVariantMap", lambda s: {**{k: x for k, x in s.p.items() if k != "pin"}, "d": s.d}, notify=mudou)
    temPin = Property(bool, lambda s: bool(s.p["pin"]), notify=mudou)
    calado = Property(bool, lambda s: s._dnd, notify=mudou)
