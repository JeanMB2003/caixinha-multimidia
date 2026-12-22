"""Ponte para a telinha (ESP32 de mesa): papel de parede, cores, voz, ajustes e foto da camera, tudo por MQTT.

A placa tem pouca memoria, entao o trabalho pesado fica aqui: as imagens vao prontas (256 cores, tamanho certo) e em
blocos de 4 KB, um por vez, que ela grava direto na flash. Topicos em caixinha/<node>/telinha/:
  tema (retido)   cores + identificacao das imagens       bloco/pedir "papel|minis <id> <n>" -> bloco (binario)
  agora (retido)  tempo la fora, despertador e ultima camera (telinha_agora.py)
  voz (retido)    {"estado","fala","resposta"}            voz/lidas  quantas letras ja foram faladas
  ajustes (retido)                                        set        {"chave": valor} (comandos da telinha)
  camera          JPEG 320x180, so enquanto ela mostra
"""
import base64
import io
import json
import os
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.request

import telinha_agora

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = "/var/lib/multimidia/telinha"
CONF = PASTA + "/conf.json"
TEMA, MEUS = "/var/lib/multimidia/tema.json", "/var/lib/multimidia/papeis"
AJUSTES, VOZCONF = "/var/lib/multimidia/ajustes.json", "/var/lib/multimidia/voz.json"
ESTADO, POSICAO = "/run/voz/estado.json", "/run/voz/posicao.json"
BLOCO = 4096
MAX_JPEG = 14 * 1024            # a mensagem inteira tem de caber nos 16 KB da telinha
E = {"mic": "number.caixinha_voz_mic_volume", "p1": "select.caixinha_voz_wake_word",
     "p2": "select.caixinha_voz_wake_word_2"}
NADA = "no_wake_word"
CAMERA_S, CAMERA_MAX_S = 2.0, 120       # uma foto a cada 2 s; para sozinha se a telinha esquecer aberta
FONTE = "/usr/share/fonts/truetype/noto/NotoSans-Medium.ttf"
ICONES = "/usr/share/fonts/truetype/material-design-icons-iconfont/MaterialIcons-Regular.ttf"


def _json(arq, padrao=None):
    try:
        with open(arq) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {} if padrao is None else padrao


def _grava(arq, d):
    with open(arq + ".tmp", "w") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(arq + ".tmp", arq)


def _env(arq):
    out = {}
    try:
        for l in open(arq):
            k, s, v = l.strip().partition("=")
            if s and not k.startswith("#"):
                out[k.strip()] = v.strip().strip("\"'")
    except OSError:
        pass
    return out


def letras_lidas(palavras, tempos, agora):
    """Quantas letras da resposta ja foram faladas (tempos = fim de cada palavra, em segundos)."""
    n = sum(1 for t in tempos if t <= agora)
    return len(" ".join(palavras[:n + 1])) if palavras else 0


class Telinha:
    def __init__(self, client, base):
        self.cli, self.base = client, base + "/telinha"
        self.tema = None
        self.dados = {}             # {"papel": bytes, "minis": bytes}
        self.refaz = threading.Event()
        self.ult = {}
        self.cam = None             # (camera, texto, icone)
        self.cam_ate = self.aviso_em = 0
        self.aviso_txt = None       # (texto, quando) do ultimo aviso de camera
        self.cam_ev = threading.Event()
        self.ha_est = {}
        os.makedirs(PASTA, exist_ok=True)
        client.message_callback_add(self.base + "/bloco/pedir", self._bloco)
        client.message_callback_add(self.base + "/set", self._set)

    def inicia(self):
        for f in (self._laco_tema, self._laco_voz, self._laco_ajustes, self._laco_camera, self._laco_agora):
            threading.Thread(target=self._sempre, args=(f,), daemon=True).start()

    @staticmethod
    def _sempre(f):
        while True:
            try:
                f()
            except Exception as e:
                print(f"[telinha] {f.__name__}: {e}", flush=True)
                time.sleep(5)

    def conectou(self):
        self.cli.subscribe([(self.base + "/bloco/pedir", 0), (self.base + "/set", 0)])
        self.ult.clear()

    def pub(self, sub, v, retido=True, repete=False):
        if not isinstance(v, (bytes, str)):
            v = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
        if not self.cli.is_connected() or (not repete and self.ult.get(sub) == v):
            return
        self.ult[sub] = v
        self.cli.publish(f"{self.base}/{sub}", v, retain=retido)

    # ---------------------------------------------------------------- papel de parede e cores
    def escolha(self):
        return {"igual": True, "papel": None, "matiz": None, "so_cor": False, **_json(CONF)}

    def _marca(self):
        """Muda quando o tema precisa ser refeito."""
        def m(p):
            try:
                return os.stat(p).st_mtime_ns
            except OSError:
                return 0
        modo = _json(TEMA).get("modo")
        return m(TEMA), m(MEUS), m(CONF), time.localtime().tm_hour if modo == "auto" else modo

    def _laco_tema(self):
        visto = None
        while True:
            agora = self._marca()
            if agora != visto:
                time.sleep(.4)      # a pessoa pode estar passando pelos papeis
                agora = self._marca()
                r = subprocess.run([sys.executable, AQUI + "/telinha_tema.py", PASTA, json.dumps(self.escolha())],
                                   capture_output=True, text=True, timeout=90)
                if r.returncode:
                    raise RuntimeError(r.stderr.strip()[-300:])
                t = json.loads(r.stdout.strip().splitlines()[-1])
                for n in ("papel", "minis"):
                    self.dados[n] = open(f"{PASTA}/{n}.bin", "rb").read() if t.get(n) else b""
                self.tema, visto = t, agora
            if self.tema:
                e = self.escolha()
                self.pub("tema", {**{k: v for k, v in self.tema.items() if k != "papeis"},
                                  "np": len(self.tema["papeis"]), "igual": e["igual"], "so_cor": e["so_cor"],
                                  "matiz": e["matiz"], "vivo": _json(TEMA).get("vivo") is not False})
            self.refaz.wait(2)
            self.refaz.clear()

    def _bloco(self, _c, _u, m):
        try:
            nome, quem, n = m.payload.decode().split()
            t, n = (self.tema or {}).get(nome), int(n)
            if not t or str(t["id"]) != quem:
                return              # o papel mudou no meio: a telinha recebe o tema novo e recomeca
            d = self.dados[nome][n * BLOCO:(n + 1) * BLOCO]
            if n >= 0 and d:
                self.pub("bloco", struct.pack("<BBHI", "papel minis".split().index(nome), 0, n, t["id"]) + d, False, True)
        except (ValueError, KeyError) as e:
            print("[telinha] bloco:", e, flush=True)

    def _laco_agora(self):
        telinha_agora.laco(self)

    # ---------------------------------------------------------------- voz
    def _laco_voz(self):
        while True:
            d = _json(ESTADO)
            e = d.get("estado") or "parado"
            txt = (d.get("resposta") or "") if e == "respondendo" else ""
            self.pub("voz", {"estado": e, "fala": (d.get("fala") or "")[:160] if e != "parado" else "",
                             "resposta": txt[:900]})
            if e == "respondendo" and txt:
                p = _json(POSICAO)
                if "/tts_proxy/" in p.get("url", "") and p["url"] != d.get("antiga"):
                    agora = p.get("pos", 0) + min(1.0, time.monotonic() - p.get("em", 0))
                    self.pub("voz/lidas", str(min(900, letras_lidas(txt.split(" "), d.get("tempos") or [], agora))), False)
            else:
                self.ult.pop("voz/lidas", None)
            time.sleep(.2 if e != "parado" else .35)

    def _voz_cmd(self, cmd):
        """Uma mensagem para o programa de voz (WebSocket local, na mao: o Python do sistema nao tem a biblioteca)."""
        d = json.dumps({"command": cmd}).encode()
        with socket.create_connection(("127.0.0.1", 6055), 4) as s:
            s.sendall((b"GET / HTTP/1.1\r\nHost: 127.0.0.1:6055\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                       b"Sec-WebSocket-Key: " + base64.b64encode(os.urandom(16)) + b"\r\nSec-WebSocket-Version: 13\r\n\r\n"))
            if b" 101 " not in s.recv(1024):
                raise OSError("o programa de voz nao respondeu")
            mask = os.urandom(4)
            s.sendall(bytes([0x81, 0x80 | len(d)]) + mask + bytes(x ^ mask[i % 4] for i, x in enumerate(d)))
            time.sleep(.3)
            s.sendall(b"\x88\x80" + mask)

    # ---------------------------------------------------------------- ajustes
    def _ha(self, caminho, corpo=None):
        e = _env("/etc/multimidia/ha.env")
        r = urllib.request.Request(e["HA_URL"].rstrip("/") + caminho, json.dumps(corpo).encode() if corpo else None,
                                   {"Authorization": "Bearer " + e["HA_TOKEN"], "Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=6) as f:
            return json.load(f)

    def _laco_ajustes(self):
        n = 0
        while True:
            if n % 10 == 0:
                for k, eid in E.items():
                    try:
                        self.ha_est[k] = self._ha("/api/states/" + eid)["state"]
                    except Exception:
                        self.ha_est[k] = None
            n += 1
            p1, p2 = self.ha_est.get("p1"), self.ha_est.get("p2")
            ativas = [x for x in (p1, p2) if x and x not in (NADA, "unknown", "unavailable")]
            v = _json(VOZCONF)
            nomes = ativas or [x for x in (v.get("palavra"), v.get("palavra2")) if x and x != NADA]
            try:
                mic = int(float(self.ha_est.get("mic")))
            except (TypeError, ValueError):
                mic = -1
            self.pub("ajustes", {"vol_max": int(_json(AJUSTES).get("vol_max", 100)), "mic": mic,
                                 "chamar": bool(ativas), "voz_ok": p1 not in (None, "unknown", "unavailable"),
                                 "palavra": " ou ".join(x.replace(" (OWW)", "") for x in nomes)})
            time.sleep(3)

    def _chamar(self, liga):
        """O mesmo que Ajustes > Voz > Chamar pelo nome: guarda as palavras, tira, e devolve depois."""
        est = {k: self._ha("/api/states/" + E[k])["state"] for k in ("p1", "p2")}
        v = _json(VOZCONF)

        def poe(k, o):
            self._ha("/api/services/select/select_option", {"entity_id": E[k], "option": o})
        if liga:
            poe("p1", v.get("palavra") or "Hey Quíron (OWW)")
            if v.get("palavra2"):
                poe("p2", v["palavra2"])
        else:
            if est["p1"] != NADA:
                v["palavra"] = est["p1"]
            v["palavra2"] = est["p2"] if est["p2"] != NADA else ""
            _grava(VOZCONF, v)
            poe("p1", NADA)
            if v["palavra2"]:
                poe("p2", NADA)

    def _set(self, _c, _u, m):
        try:
            d = json.loads(m.payload)
        except ValueError:
            return
        threading.Thread(target=self._aplica, args=(d,), daemon=True).start()

    def _aplica(self, d):
        try:
            for k, v in d.items():
                print(f"[telinha] {k} = {v}", flush=True)
                if k == "falar":
                    self._voz_cmd("start_listening")
                elif k == "calar":
                    self._voz_cmd("stop_pipeline")
                elif k == "camera":
                    self.abre_camera(None, "", "") if v else self.fecha_camera()
                elif k == "chamar":
                    self._chamar(bool(v))
                    for x in E:
                        self.ha_est[x] = self._ha("/api/states/" + E[x])["state"]
                elif k == "mic":
                    v = max(0, min(100, int(v)))
                    self._ha("/api/services/number/set_value", {"entity_id": E["mic"], "value": v})
                    self.ha_est["mic"] = v
                elif k == "vol_max" and int(v) in (50, 70, 80, 100):
                    _grava(AJUSTES, {**_json(AJUSTES), "vol_max": int(v)})
                elif k in ("igual", "papel", "matiz", "so_cor"):
                    e = self.escolha()
                    if k == "igual":
                        e["igual"] = bool(v)
                        if not v and self.tema and self.tema["atual"] >= 0:    # parte do papel que esta na tela agora
                            e["papel"] = self.tema["papeis"][self.tema["atual"]]
                    elif k == "papel":
                        e.update(igual=False, so_cor=False, papel=self.tema["papeis"][int(v)])
                    elif k == "so_cor":
                        e.update(igual=False, so_cor=bool(v))
                        e["papel"] = e["papel"] or _json(TEMA).get("papel")
                    else:
                        e.update(igual=False, matiz=None if v is None else int(v) % 360)
                        e["papel"] = e["papel"] or _json(TEMA).get("papel")
                    _grava(CONF, e)
                    self.refaz.set()
        except Exception as e:
            print("[telinha] comando:", e, flush=True)

    # ---------------------------------------------------------------- camera
    def aviso_camera(self, cam, texto, icone):
        """Da central: o Frigate viu algo (ja passou pelos filtros de Ajustes > Notificacoes)."""
        self.pub("camera/aviso", {"cam": cam, "texto": texto}, False, True)     # a telinha decide se abre
        self.cam, self.aviso_em = (cam, texto, icone), time.time()
        if texto:
            self.aviso_txt = (texto, time.time())

    def abre_camera(self, cam, texto, icone):
        if cam:
            self.cam = (cam, texto, icone)
        elif not self.cam or time.time() - self.aviso_em > 60:      # aberta pela pessoa: sem o texto do aviso
            self.cam = (self.cam[0] if self.cam else self._camera_padrao(), "", "")
        self.cam_ate = time.time() + CAMERA_MAX_S
        self.cam_ev.set()

    def fecha_camera(self):
        self.cam_ate = 0

    @staticmethod
    def _camera_padrao():
        return (_json("/var/lib/multimidia/cameras.json").get("inicio") or [""])[0]

    def _foto(self):
        from PIL import Image, ImageDraw, ImageFont
        cam, texto, icone = self.cam
        u = _env("/etc/multimidia/frigate.env").get("FRIGATE_URL", "").rstrip("/")
        with urllib.request.urlopen(f"{u}/api/{cam}/latest.jpg?h=360", timeout=5) as r:
            im = Image.open(io.BytesIO(r.read())).convert("RGB").resize((320, 180), Image.LANCZOS)
        if texto:
            f = ImageFont.truetype(FONTE, 12)
            w = int(f.getlength(texto)) + 34
            sel = Image.new("L", (w * 4, 88), 0)
            ImageDraw.Draw(sel).rounded_rectangle((0, 0, w * 4 - 1, 87), 44, fill=165)
            im.paste((0, 0, 0), (8, 8), sel.resize((w, 22), Image.LANCZOS))
            d = ImageDraw.Draw(im)
            try:
                d.text((15, 19), chr({"directions_car": 0xE531, "motorcycle": 0xE91B, "person": 0xE7FD,
                                      "two_wheeler": 0xE91B, "directions_walk": 0xE536}.get(icone, 0xE04B)),
                       font=ImageFont.truetype(ICONES, 14), fill="white", anchor="lm")
            except OSError:
                pass
            d.text((32, 19), texto, font=f, fill="white", anchor="lm")
        for q in (80, 68, 55, 40, 25):
            b = io.BytesIO()
            im.save(b, "JPEG", quality=q)       # comum (nao progressivo): e o que a telinha sabe ler
            if b.tell() <= MAX_JPEG:
                break
        return b.getvalue()

    def _laco_camera(self):
        while True:
            self.cam_ev.wait()
            while time.time() < self.cam_ate:
                t = time.time()
                try:
                    self.pub("camera", self._foto(), False, True)
                except Exception as e:
                    print("[telinha] camera:", e, flush=True)
                time.sleep(max(.3, CAMERA_S - (time.time() - t)))
            self.cam_ev.clear()
