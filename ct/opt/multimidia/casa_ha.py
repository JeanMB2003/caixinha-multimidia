"""
casa_ha - conversa com o Home Assistant para o painel "Casa" da central (mesma logica do app Casa do PC
e da telinha), mas por WebSocket: o estado chega na hora em que muda, sem ficar perguntando.

 - get_states + subscribe_events(state_changed): self.estados fica sempre igual ao HA
 - config/entity_registry/list_for_display: nomes curtos ("Lampada Cozinha" em vez de
   "Interruptor Cozinha Lampada Cozinha"), a cada 10 min
 - call_service pela mesma conexao
 - capa do media player (entity_picture) baixada com o token

Configuracao: /etc/multimidia/ha.env (HA_URL=..., HA_TOKEN=...).
Botoes: /var/lib/multimidia/casa.json, no mesmo formato do app Casa do PC:
  {"deck": [[slot|null x COLS*ROWS], ...], "player": {"entity_id": ...}|null, "deck_lock": bool}
  slot = {"entity_id": "...", "name": "opcional", "tam": [largura, altura] (so quando nao e 1x1)}
"""
import json
import os
import re
import threading
import time
import unicodedata
import urllib.request
from datetime import datetime

ENV = "/etc/multimidia/ha.env"
CFG = "/var/lib/multimidia/casa.json"
COLS, ROWS = 4, 5
N = COLS * ROWS


def define_linhas(linhas):
    """Retrato tem altura para mais linhas (7); paisagem fica com 5, como o app Casa do PC."""
    global ROWS, N
    ROWS, N = linhas, COLS * linhas


# tamanho da grade escolhido no painel (botao "Grade", destravado). Limites: tudo numa tela so, sem rolagem, e
# botao grande o bastante para icone + nome + estado nao se sobreporem.
# Cada orientacao tem duas grades: painel flutuante e tela cheia (chave "retrato-cheia", "paisagem-flutuante"...)
GRADE_PADRAO = {"retrato": (4, 7), "paisagem": (4, 5),
                # deitada: grade larga - a camera (ex.: 4x3) fica de um lado e os botoes continuam a vista do outro
                "paisagem-flutuante": (4, 4), "paisagem-cheia": (8, 5)}
GRADE_MAX = {"retrato-cheia": (5, 8), "retrato-flutuante": (5, 7),
             "paisagem-cheia": (8, 5), "paisagem-flutuante": (8, 4)}
GRADE_MIN = (2, 2)


def define_grade(cols, linhas):
    global COLS, ROWS, N
    COLS, ROWS, N = cols, linhas, cols * linhas


def grade_max(orient, modo):
    return GRADE_MAX[f"{orient}-{modo}"]


def grade_salva(orient, modo="flutuante"):
    """(colunas, linhas) salvas para a orientacao e o modo (flutuante | cheia), dentro dos limites."""
    try:
        with open(CFG, encoding="utf8") as f:
            g = json.load(f).get("grade") or {}
    except (OSError, ValueError):
        g = {}
    c, l = g.get(f"{orient}-{modo}") or g.get(orient) or GRADE_PADRAO.get(f"{orient}-{modo}") or GRADE_PADRAO[orient]
    mx = grade_max(orient, modo)
    return max(GRADE_MIN[0], min(mx[0], int(c))), max(GRADE_MIN[1], min(mx[1], int(l)))

# ------------------------------------------------------------------ icones (os mesmos do app Casa / telinha)
MDI_DOMINIO = {"light": "lightbulb", "switch": "toggle-switch-variant", "fan": "fan", "climate": "thermostat",
               "media_player": "cast", "cover": "window-shutter", "lock": "lock", "scene": "palette",
               "script": "script-text", "automation": "robot", "input_boolean": "toggle-switch-outline",
               "button": "gesture-tap-button", "camera": "cctv", "vacuum": "robot-vacuum", "sensor": "eye",
               "binary_sensor": "checkbox-blank-circle-outline", "person": "account", "sun": "white-balance-sunny",
               "weather": "weather-partly-cloudy", "select": "format-list-bulleted", "number": "ray-vertex",
               "alarm_control_panel": "shield-home", "siren": "bullhorn", "update": "package-up",
               "device_tracker": "map-marker", "zone": "map-marker-radius", "input_number": "ray-vertex",
               "input_select": "format-list-bulleted", "water_heater": "thermometer", "humidifier": "air-humidifier",
               "remote": "remote", "valve": "valve", "lawn_mower": "robot-mower", "timer": "timer-outline",
               "counter": "counter", "event": "eye-check", "todo": "clipboard-list", "image": "image",
               "text": "form-textbox", "input_text": "form-textbox", "calendar": "calendar",
               "group": "google-circles-communities", "input_button": "gesture-tap-button"}
MDI_CLASSE = {"temperature": "thermometer", "humidity": "water-percent", "power": "flash", "energy": "lightning-bolt",
              "battery": "battery", "illuminance": "brightness-5", "motion": "motion-sensor", "door": "door",
              "window": "window-closed", "occupancy": "home-account", "presence": "home-account",
              "voltage": "sine-wave", "current": "current-ac", "moisture": "water", "smoke": "smoke-detector",
              "connectivity": "wifi", "plug": "power-plug", "outlet": "power-socket-de", "tv": "television",
              "speaker": "speaker", "receiver": "audio-video", "garage": "garage", "garage_door": "garage",
              "gate": "gate", "shutter": "window-shutter", "blind": "blinds", "curtain": "curtains",
              "pressure": "gauge", "co2": "molecule-co2", "pm25": "air-filter", "gas": "meter-gas",
              "signal_strength": "wifi", "timestamp": "clock", "duration": "progress-clock"}
LIGAVEIS = ("light", "switch", "fan", "input_boolean", "automation", "siren", "humidifier", "climate",
            "media_player", "cover", "lock", "group", "valve")
MODOS_COR = {"hs", "rgb", "xy", "rgbw", "rgbww"}
FORA_DA_BUSCA = ("zone", "sun", "conversation", "tts", "stt", "update", "event", "todo", "tag", "image",
                 "persistent_notification", "wake_word", "assist_satellite")

_MDI = {}


def mdi(nome):
    """Caractere do icone MDI (fonte "Material Design Icons")."""
    if not _MDI:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mdi.json"), encoding="utf8") as f:
                _MDI.update(json.load(f))
        except (OSError, ValueError):
            _MDI["_"] = 0
    cp = _MDI.get(nome) or _MDI.get("help-circle-outline")
    return chr(cp) if cp else "?"


def tem_icone(nome):
    mdi("x")
    return nome in _MDI


def ha_icone(st):
    a = st.get("attributes", {}) if st else {}
    ic = (a.get("icon") or "").replace("mdi:", "")
    if ic and tem_icone(ic):
        return ic
    dom = st["entity_id"].split(".")[0] if st else ""
    cls = a.get("device_class")
    if cls in MDI_CLASSE:
        ic = MDI_CLASSE[cls]
        if cls in ("door", "window", "garage_door", "garage") and st.get("state") == "on":
            ic = {"door": "door-open", "window": "window-open"}.get(cls, ic + "-open")
        return ic if tem_icone(ic) else MDI_CLASSE[cls]
    if dom == "light" and st.get("state") == "off":
        return "lightbulb-outline"
    if dom == "lock" and st.get("state") == "unlocked":
        return "lock-open-variant"
    if dom == "switch" and st.get("state") == "off":
        return "toggle-switch-variant-off"
    return MDI_DOMINIO.get(dom, "help-circle-outline")


def texto_estado(st):
    if not st:
        return "Não encontrado"
    s, a = st["state"], st["attributes"]
    dom = st["entity_id"].split(".")[0]
    if dom in ("scene", "script", "button", "input_button"):
        return {"scene": "Cena", "script": "Script", "button": "Botão", "input_button": "Botão"}[dom]
    if dom == "light" and s == "on" and a.get("brightness"):
        return f"Ligado · {round(a['brightness'] / 2.55)}%"
    if dom == "climate":
        atual = a.get("current_temperature")
        return ("Desligado" if s == "off" else s.replace("_", " ").capitalize()) + (f" · {atual}°" if atual is not None else "")
    if dom == "media_player" and s == "playing" and a.get("media_title"):
        return a["media_title"]
    nomes = {"on": "Ligado", "off": "Desligado", "playing": "Tocando", "paused": "Pausado", "idle": "Ocioso",
             "standby": "Em espera", "unavailable": "Indisponível", "unknown": "—", "open": "Aberto",
             "closed": "Fechado", "opening": "Abrindo", "closing": "Fechando", "locked": "Trancado",
             "unlocked": "Destrancado", "home": "Em casa", "not_home": "Fora", "buffering": "Carregando"}
    if s in nomes:
        return nomes[s]
    if a.get("device_class") == "timestamp" or re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d", s):
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone()
            return dt.strftime("%H:%M" if dt.date() == datetime.now().date() else "%d/%m %H:%M")
        except ValueError:
            pass
    return f"{s} {a.get('unit_of_measurement', '')}".strip()


def ligado(st):
    return bool(st) and st["state"] in ("on", "playing", "open", "unlocked", "home", "heat", "cool", "auto",
                                        "heat_cool", "dry", "fan_only", "opening")


def cor_led(st):
    """Cor do LED (so lampada ligada em modo colorido)."""
    if not st or st["state"] != "on":
        return None
    a = st["attributes"]
    if a.get("color_mode") in MODOS_COR and a.get("rgb_color"):
        return tuple(int(v) for v in a["rgb_color"][:3])
    return None


def tem_popup(st):
    if not st:
        return False
    if st["entity_id"].startswith("light."):
        modos = set(st["attributes"].get("supported_color_modes") or [])
        return bool(modos & (MODOS_COR | {"color_temp", "brightness"}))
    return False


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", (s or "").lower()) if unicodedata.category(c) != "Mn")


def busca_pontua(texto, nome, eid):
    """Mesma busca do app Casa: nome, comeco de palavras, iniciais ou entity_id."""
    q = sem_acento(texto).strip()
    if not q:
        return 1
    n, e = sem_acento(nome), sem_acento(eid)
    palavras = [p for p in n.replace("_", " ").replace("-", " ").split() if p]
    iniciais = "".join(p[0] for p in palavras)
    if n.startswith(q):
        return 100
    if any(p.startswith(q) for p in palavras):
        return 80
    if iniciais.startswith(q.replace(" ", "")):
        return 70
    if all(any(p.startswith(t) for p in palavras) for t in q.split()):
        return 60
    if q in n:
        return 50
    if q in e:
        return 30
    return 0


# ------------------------------------------------------------------ grade (mesmas regras do app Casa)
TAMANHOS = ((1, 1), (2, 1), (2, 2))
TAMANHOS_MP = ((2, 1), (4, 1))


def e_mp(slot):
    return bool(slot) and slot["entity_id"].startswith("media_player.")


TAMANHOS_CAM = ((4, 3), (2, 2), (4, 2))  # camera do Frigate: 4 colunas x 3 linhas por padrao


def e_cam(slot):
    """Botao de camera do Frigate (entity_id "frigate.<camera>", nao vem do HA)."""
    return bool(slot) and slot["entity_id"].startswith("frigate.")


def tamanhos(slot):
    t = TAMANHOS_CAM if e_cam(slot) else (TAMANHOS_MP if e_mp(slot) else TAMANHOS)
    cabem = tuple(x for x in t if x[0] <= COLS and x[1] <= ROWS)  # grade pequena: so os que cabem
    return cabem or ((1, 1),)


CAM_MAX = None  # (larg, alt) maxima da camera na grade atual (Casa flutuante deitado: pequena; None = livre)


def tam(slot):
    t = (slot or {}).get("tam") or (1, 1)
    w, h = int(t[0]), int(t[1])
    if CAM_MAX and e_cam(slot):  # so na tela: o tamanho salvo continua o mesmo para as outras grades
        w, h = min(w, CAM_MAX[0]), min(h, CAM_MAX[1])
    return w, h


def poe_tam(slot, wh):
    if tuple(wh) == (1, 1):
        slot.pop("tam", None)
    else:
        slot["tam"] = list(wh)


class Deck:
    """Paginas de botoes. Cada botao fica na celula do canto superior esquerdo; as outras celulas que ele
    cobre ficam None. Com o player fixado, todas as paginas perdem uma linha."""

    def __init__(self):
        self.cfg = {"deck": [[None] * N], "player": None, "deck_lock": False}
        try:
            with open(CFG, encoding="utf8") as f:
                c = json.load(f)
            if c.get("deck"):
                self.cfg.update(c)
        except (OSError, ValueError):
            pass
        if int(self.cfg.get("cols") or COLS) != COLS:  # grade com outro numero de colunas: os botoes sao
            self.reflui()                                # recolocados na mesma ordem (nada se perde)
        sobra = []
        for p in self.cfg["deck"]:
            sobra += [x for x in p[N:] if x]  # pagina maior (outra orientacao): o que nao cabe muda de pagina
            p.extend([None] * (N - len(p)))
            del p[N:]
        for x in sobra:
            self.coloca(x, 0)
        self.overflow()

    def reflui(self):
        """Grade mudou de tamanho: recoloca todos os botoes, na mesma ordem, pagina por pagina."""
        botoes = [s for p in self.cfg["deck"] for s in p if s]
        self.cfg["deck"] = [[None] * N]
        self.cfg["cols"] = COLS
        p = 0
        for s in botoes:
            if CAM_MAX and e_cam(s):  # camera encolhida so na tela (Casa flutuante deitado): o tamanho salvo fica
                p = self.coloca(s, p)
                continue
            if tam(s) not in tamanhos(s):
                poe_tam(s, tamanhos(s)[0])
            p = self.coloca(s, p)

    def salva(self):
        self.cfg["cols"] = COLS
        try:
            os.makedirs(os.path.dirname(CFG), exist_ok=True)
            tmp = CFG + ".tmp"
            with open(tmp, "w", encoding="utf8") as f:
                json.dump(self.cfg, f, ensure_ascii=False, indent=1)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, CFG)
        except OSError as e:
            print("casa: salvar:", e, flush=True)

    @property
    def paginas(self):
        return self.cfg["deck"]

    def rows(self):
        return ROWS - (1 if self.cfg.get("player") else 0)

    def cobertura(self, p):
        pag, rows = self.paginas[p], self.rows()
        cob = {}
        for i, s in enumerate(pag):
            if not s:
                continue
            w, h = tam(s)
            r, c = divmod(i, COLS)
            for yy in range(r, min(rows, r + h)):
                for xx in range(c, min(COLS, c + w)):
                    cob.setdefault(yy * COLS + xx, i)
        return cob

    def layout(self, p):
        """(indice, botao, largura, altura) de cada botao e de cada espaco vazio (botao None)."""
        pag, rows = self.paginas[p], self.rows()
        cob = self.cobertura(p)
        out = []
        for i in range(rows * COLS):
            if pag[i]:
                out.append((i, pag[i]) + tam(pag[i]))
            elif i not in cob:
                out.append((i, None, 1, 1))
        return out

    def livre(self, p, w, h):
        rows, cob = self.rows(), self.cobertura(p)
        for a in range(rows * COLS):
            r, c = divmod(a, COLS)
            if c + w <= COLS and r + h <= rows and all(
                    (r + y) * COLS + c + x not in cob for y in range(h) for x in range(w)):
                return a
        return None

    def coloca(self, slot, pagina):
        while True:
            if pagina >= len(self.paginas):
                self.paginas.append([None] * N)
            a = self.livre(pagina, *tam(slot))
            if a is not None:
                self.paginas[pagina][a] = slot
                return pagina
            pagina += 1

    def arrumar(self, p, fixos=()):
        """Como a tela inicial de um celular: os "fixos" ficam onde foram postos, os outros andam para
        frente; o que nao couber vai para a proxima pagina."""
        pag, rows = self.paginas[p], self.rows()
        n = rows * COLS
        ocup = [False] * n
        novo = [None] * N

        def cabe(a, w, h):
            r, c = divmod(a, COLS)
            if a < 0 or c + w > COLS or r + h > rows:
                return False
            return not any(ocup[(r + y) * COLS + c + x] for y in range(h) for x in range(w))

        def poe(a, s):
            w, h = tam(s)
            r, c = divmod(a, COLS)
            for y in range(h):
                for x in range(w):
                    ocup[(r + y) * COLS + c + x] = True
            novo[a] = s

        def procura(a0, w, h):
            for a in list(range(max(0, a0), n)) + list(range(0, min(a0, n))):
                if cabe(a, w, h):
                    return a
            return None

        ja, sobra = set(), []
        for s, a in fixos:
            ja.add(id(s))
            w, h = tam(s)
            r, c = divmod(max(0, min(a, n - 1)), COLS)
            a = min(r, rows - h) * COLS + min(c, COLS - w)
            a = a if cabe(a, w, h) else procura(a, w, h)
            if a is None:
                sobra.append(s)
            else:
                poe(a, s)
        for i, s in enumerate(pag):
            if not s or id(s) in ja:
                continue
            w, h = tam(s)
            a = i if cabe(i, w, h) else procura(i, w, h)
            if a is None:
                sobra.append(s)
            else:
                poe(a, s)
        mudou = novo != pag or bool(sobra)
        pag[:] = novo
        for s in sobra:
            self.coloca(s, p + 1)
        return mudou

    def overflow(self):
        mudou = False
        for pag in self.paginas:
            for s in pag:
                if s and tam(s) not in tamanhos(s) and not (CAM_MAX and e_cam(s)):
                    poe_tam(s, tamanhos(s)[0])
                    mudou = True
        p = 0
        while p < len(self.paginas):
            mudou = self.arrumar(p) or mudou
            p += 1
        if mudou:
            self.salva()

    def indice(self, p, slot):
        return next((i for i, s in enumerate(self.paginas[p]) if s is slot), None)


# ------------------------------------------------------------------ conexao com o HA
def le_env():
    cfg = {}
    try:
        with open(ENV, encoding="utf8") as f:
            for linha in f:
                k, _, v = linha.strip().partition("=")
                if k and not k.startswith("#"):
                    cfg[k.strip()] = v.strip().strip('"')
    except OSError:
        pass
    return cfg.get("HA_URL", "").rstrip("/"), cfg.get("HA_TOKEN", "")


class HA:
    """Uma conexao WebSocket com o HA, numa thread. ao_mudar(eids|None) e chamado (na thread) quando
    estados mudam (None = tudo). ao_status(texto|None) com erros de conexao."""

    def __init__(self, ao_mudar, ao_status):
        self.url, self.token = le_env()
        self.estados = {}
        self.nomes_curtos = {}
        self.ao_mudar, self.ao_status = ao_mudar, ao_status
        self.ok = False
        self._ws = None
        self._id = 0
        self._trava = threading.Lock()
        self._espera = {}  # id -> (evento, [resposta])
        if self.url and self.token:
            threading.Thread(target=self._laco, daemon=True).start()
        else:
            ao_status("Falta o token do Home Assistant em " + ENV)

    # -- envio
    def _manda(self, msg, esperar=False, timeout=10):
        with self._trava:
            if not self._ws:
                return None
            self._id += 1
            msg = dict(msg, id=self._id)
            ev = None
            if esperar:
                ev = (threading.Event(), [None])
                self._espera[self._id] = ev
            try:
                self._ws.send(json.dumps(msg))
            except Exception:
                return None
        if not esperar:
            return None
        ev[0].wait(timeout)
        self._espera.pop(msg["id"], None)
        return ev[1][0]

    def servico(self, servico, dados):
        """light/turn_on etc. (nao espera a resposta)."""
        dominio, _, svc = servico.partition("/")
        dados = dict(dados)
        alvo = {"entity_id": dados.pop("entity_id")} if "entity_id" in dados else None
        msg = {"type": "call_service", "domain": dominio, "service": svc, "service_data": dados}
        if alvo:
            msg["target"] = alvo
        threading.Thread(target=self._manda, args=(msg,), daemon=True).start()

    def otimista(self, eid, **mudancas):
        """Muda o estado local na hora (o real chega pelo WebSocket logo depois)."""
        st = self.estados.get(eid)
        if not st:
            return
        novo = json.loads(json.dumps(st))
        attrs = mudancas.pop("attributes", None)
        novo.update(mudancas)
        if attrs:
            novo["attributes"].update(attrs)
        self.estados[eid] = novo

    # -- recebimento
    def _laco(self):
        import websocket  # python3-websocket
        url = re.sub(r"^http", "ws", self.url) + "/api/websocket"
        espera = 2
        while True:
            try:
                ws = websocket.create_connection(url, timeout=15)
                json.loads(ws.recv())  # auth_required
                ws.send(json.dumps({"type": "auth", "access_token": self.token}))
                r = json.loads(ws.recv())
                if r.get("type") != "auth_ok":
                    self.ok = False
                    self.ao_status("Home Assistant recusou o token")
                    ws.close()
                    time.sleep(60)
                    continue
                ws.settimeout(None)
                with self._trava:
                    self._ws, self._id = ws, 0
                threading.Thread(target=self._inicio, daemon=True).start()
                espera = 2
                while True:
                    m = json.loads(ws.recv())
                    if m.get("type") == "event":
                        d = m["event"].get("data", {})
                        eid, novo = d.get("entity_id"), d.get("new_state")
                        if eid:
                            if novo:
                                self.estados[eid] = novo
                            else:
                                self.estados.pop(eid, None)
                            self.ao_mudar({eid})
                    elif m.get("type") == "result":
                        ev = self._espera.get(m.get("id"))
                        if ev:
                            ev[1][0] = m.get("result") if m.get("success") else None
                            ev[0].set()
            except Exception as e:
                self.ok = False
                with self._trava:
                    self._ws = None
                self.ao_status(f"Sem conexão com o Home Assistant ({e.__class__.__name__})")
                time.sleep(espera)
                espera = min(espera * 2, 30)

    def _inicio(self):
        self._manda({"type": "subscribe_events", "event_type": "state_changed"})
        r = self._manda({"type": "get_states"}, esperar=True)
        if r is not None:
            self.estados = {s["entity_id"]: s for s in r}
            self.ok = True
            self.ao_status(None)
            self.ao_mudar(None)
        ultima = 0
        while self._ws:
            if time.time() - ultima > 600:  # nomes curtos (sem o nome do aparelho): a cada 10 min
                r = self._manda({"type": "config/entity_registry/list_for_display"}, esperar=True)
                if r:
                    self.nomes_curtos = {e["ei"]: e["en"] for e in r.get("entities", []) if e.get("en")}
                    self.ao_mudar(None)
                ultima = time.time()
            time.sleep(5)

    # -- capa do media player (entity_picture, com o token)
    def baixa(self, caminho):
        url = caminho if caminho.startswith("http") else self.url + caminho
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.token}"})
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.read()
