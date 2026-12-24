"""De onde vem cada coisa que a pagina mostra. Tokens e enderecos ficam aqui: o navegador so recebe o resultado.

  musica, capa   MQTT da caixinha, os mesmos topicos da telinha (faixa e capa)
  som, comandos  API local da caixinha (127.0.0.1:8095)
  servidor       caixinha-bt/sistema_pc.py, o mesmo do app do Windows (Proxmox)
  cameras        Frigate (cameras_web.py)     luzes   motor de dispositivos da caixinha (casa_motor.py)
  aparelhos      adicionar, ajustar, substituir e tirar: as regras do app do Windows (caixinha-bt/aparelhos_pc.py) sobre a nossa conversa com o motor
  maquinas       ligar e desligar pelo Proxmox (maquinas_web.py)     links   a lista da caixinha (links_web.py)
Cada leitura so acontece quando alguem esta com a pagina aberta, fora do pedido, e vale por alguns segundos.
"""
import http.client
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.request

import avisos_web
import cameras_web
import casa_motor
import cores
import links_web
import maquinas_web
from cores import json_de

SEGREDOS = os.environ.get("CREDENTIALS_DIRECTORY", "")
CX = os.environ.get("CXWEB_CX", "http://127.0.0.1:8095")
sys.path.insert(0, os.environ.get("CXWEB_BT", "/opt/caixinha-bt"))
import aparelhos_pc  # noqa: E402  so as regras. A rota /pc/aparelhos continua so do PC pareado

MUSICA = ("PlayPause", "Next", "Previous")
TIPOS = ("relogio", "musica", "busca", "camera", "grupo", "luzes", "alertas", "uso", "discos", "maquinas", "icones", "links")      # os widgets do inicio
COLUNAS = {"pe": 8, "deitada": 24}
APPS = {"ytmusic": "YT Music", "radio": "Rádio", "chromium": "Chromium"}      # os que a pagina pode abrir na tela da caixinha


def env(nome):
    out = {}
    try:
        with open(f"{SEGREDOS}/{nome}", encoding="utf8") as f:
            for l in f:
                k, tem, v = l.strip().partition("=")
                if tem and not k.startswith("#"):
                    out[k.strip()] = v.strip().strip("\"'")
    except OSError:
        pass
    return out


def pede(url, corpo=None, cab=None, prazo=6):
    r = urllib.request.Request(url, json.dumps(corpo).encode() if corpo is not None else None, {"Content-Type": "application/json", **(cab or {})})
    with urllib.request.urlopen(r, timeout=prazo) as f:
        return json.loads(f.read() or b"null")


def links_cx(corpo=None):
    """A rota de links da caixinha, so dentro da maquina. So vai o corpo ja conferido: nenhum cabecalho do navegador passa daqui."""
    try:
        return 200, pede(CX + "/links", corpo)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.load(e)
        except ValueError:
            return e.code, {}
    except (OSError, ValueError, http.client.HTTPException):
        return 0, {}


class Fonte:
    """Le em segundo plano quando alguem pede e o que tem ja envelheceu."""

    def __init__(self, nome, le, idade):
        self.nome, self._le, self.idade = nome, le, idade
        self.valor, self.erro, self._em, self._lendo, self._trava = None, "", float("-inf"), False, threading.Lock()      # nunca lido: com 0, a maquina recem-ligada esperava a idade inteira

    def pega(self, ja=False):
        with self._trava:
            if not self._lendo and (ja or time.monotonic() - self._em > self.idade):
                self._lendo = True
                threading.Thread(target=self._corre, daemon=True).start()
        return self.valor

    def _corre(self):
        try:
            v, e = self._le(), ""
        except Exception as x:      # nunca o texto do erro: pode ter endereco
            v, e = None, type(x).__name__
            if e != self.erro:
                print(f"[dados] {self.nome}: {e}", flush=True)
        with self._trava:
            if v is not None:
                self.valor = v
            self.erro, self._em, self._lendo = e, time.monotonic(), False


# ---------------------------------------------------------------- musica (MQTT)
class Musica:
    def __init__(self):
        self.faixa, self.em, self.capa, self.marca, self.ligado = None, 0, b"", "", False
        self.olha = lambda _b: None      # o que a camera viu (avisos_web)
        self.achados, self.pedida = {}, ("", 0)      # busca: {pergunta: (quando, resposta)}
        e, no = env("mqtt.env"), json_de("identidade.json", {}).get("node") or "caixinha_bt"
        if not e.get("MQTT_HOST"):
            return
        import paho.mqtt.client as mqtt
        self.base = f"caixinha/{no}"
        c = self.cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="caixinha-web-" + os.urandom(3).hex())
        if e.get("MQTT_USER"):
            c.username_pw_set(e["MQTT_USER"], e.get("MQTT_PASS"))
        c.on_connect, c.on_message, c.on_disconnect = self._conectou, self._chegou, self._caiu
        c.reconnect_delay_set(2, 60)
        c.connect_async(e["MQTT_HOST"], int(e.get("MQTT_PORT") or 1883), keepalive=40)
        c.loop_start()

    def _conectou(self, c, _u, _f, rc, _p=None):
        self.ligado = not rc.is_failure
        if self.ligado:
            c.subscribe([(self.base + "/faixa", 0), (self.base + "/capa", 0), (self.base + "/ytmusic/resultados", 0), ("frigate/events", 0)])
        else:
            print("[musica] o MQTT recusou a entrada", flush=True)

    def _caiu(self, *_a):
        self.ligado = False

    def _chegou(self, _c, _u, m):
        if m.topic == "frigate/events":
            self.olha(m.payload)
            return
        if m.topic.endswith("/capa"):
            b = bytes(m.payload) if m.payload[:2] == b"\xff\xd8" else b""
            self.capa, self.marca = b, f"{len(b)}-{hash(b) & 0xffffffff:x}" if b else ""
            return
        if m.topic.endswith("/ytmusic/resultados"):
            return self._achou(m.payload)
        try:
            f = json.loads(m.payload)
            self.faixa, self.em = {k: f.get(k) for k in ("player", "estado", "titulo", "artista", "pos", "dur")}, time.time()
        except (ValueError, AttributeError):
            pass

    # ---- busca no YT Music: a mesma da telinha. A resposta traz a pergunta de volta e serve para quem perguntou
    def _achou(self, b):
        try:
            r = json.loads(b)
            q, l = str(r["q"]), [{"id": str(x["id"]), "t": str(x["t"]), "a": str(x.get("a") or "")} for x in r.get("itens") or []]
        except (ValueError, KeyError, TypeError, AttributeError):
            return
        self.achados.pop(q, None)
        self.achados[q] = (time.monotonic(), {"itens": l, "abrindo": bool(r.get("abrindo")), "erro": str(r.get("erro") or "")})
        while len(self.achados) > 20:
            self.achados.pop(next(iter(self.achados)))

    def busca(self, q):
        """Pede a busca, se ja nao tiver a resposta de ha pouco."""
        em, r = self.achados.get(q, (0, {}))
        if r.get("itens") and time.monotonic() - em < 600 or self.pedida[0] == q and time.monotonic() - self.pedida[1] < 4:
            return
        self.achados.pop(q, None)
        self.pedida = (q, time.monotonic())
        comando("ytbuscar", q)

    def resposta(self, q):
        return self.achados.get(q, (0, {"espera": True}))[1]

    def conhece(self, ident):
        return any(x["id"] == ident for _, r in list(self.achados.values()) for x in r["itens"])

    def publica(self, topico, valor):
        return self.ligado and self.cli.publish(topico, valor).rc == 0

    def agora(self):
        if not self.ligado or self.faixa is None:
            return None
        f, toca = self.faixa, self.faixa["estado"] == "Playing"
        dur = f["dur"] or 0
        pos = (f["pos"] or 0) + (time.time() - self.em if toca else 0)
        return {"titulo": f["titulo"] or "", "artista": f["artista"] or f["player"] or "", "tocando": toca, "pos": round(min(pos, dur) if dur else pos, 1), "dur": dur, "capa": self.marca}


# ---------------------------------------------------------------- som da caixinha
def som():
    s = pede(CX + "/estado", prazo=5)
    return {"volume": s.get("volume"), "maximo": int(json_de("ajustes.json", {}).get("vol_max", 100)), "saidas": s.get("saidas") or [], "saida": s.get("saida_atual")}


def comando(nome, valor):
    pede(CX + "/comando", {"comando": nome, "valor": valor})


# ---------------------------------------------------------------- servidor
def gb(b):
    n = b / 1024 ** 3
    return (f"{n:.0f}" if n >= 100 else f"{n:.1f}").replace(".", ",").removesuffix(",0")


def dura(s):
    d, h, m = s // 86400, s % 86400 // 3600, s % 3600 // 60
    return f"{d} d {h} h" if d else f"{h} h {m} min" if h else f"{m} min"


def proxmox():
    import sistema_pc
    sistema_pc.ENV = f"{SEGREDOS}/proxmox.env"
    return sistema_pc


def servidor(maq):      # maq so diz qual delas e a caixinha
    s = proxmox().sistema()
    if not s.get("configurado"):
        return {"falta": True}
    r, g = s["ram"], s["gpu"]
    itens = [{"n": "CPU", "v": round(s["cpu"]), "a": f"{s['temp']} °C" if s["temp"] else "", "b": f"carga {s['carga']}".replace(".", ","), "cor": "#4FA3E8"},
             {"n": "RAM", "v": round(100 * r["usado"] / (r["total"] or 1)), "a": f"{gb(r['usado'])} de {r['total'] / 1024 ** 3:.0f} GB", "b": f"{gb(r['total'] - r['usado'])} GB livres", "cor": "#E8961E"}]
    if g:
        itens.append({"n": "GPU", "v": round(g["uso"] or 0), "a": f"{g['temp'] or 0:.0f} °C", "b": f"{g['watts'] or 0:.0f} W", "cor": "#35C27E"})
    l = sorted(s["maquinas"], key=lambda m: (not m["ligada"], m["id"]))
    return {"itens": itens, "hist": [x[1:3] for x in s["hist"]], "ligado": dura(s["ligado"]), "modelo": s["modelo"], "disco": s["disco"], "gpu": g,
            "maquinas": [{"id": m["id"], "eu": maq.eu(m), "nome": m["nome"], "selo": "VM" if m["tipo"] == "qemu" else "CT", "on": m["ligada"], "cpu": round(m["cpu"]), "v": round(100 * m["mem"] / (m["max"] or 1)),
                          "mem": f"{gb(m['mem'])} de {gb(m['max'])} GB"} for m in l]}


# ---------------------------------------------------------------- cameras
def frigate():
    return env("frigate.env").get("FRIGATE_URL", "").rstrip("/")


def gravacoes():
    """Espaco das gravacoes: o Frigate conta em MB."""
    if not frigate():
        return {}
    a = ((pede(frigate() + "/api/stats").get("service") or {}).get("storage") or {}).get("/media/frigate/recordings") or {}
    return {"usado": a.get("used", 0) * 1024 ** 2, "total": a.get("total", 0) * 1024 ** 2}


def discos(serv, grav):
    d = shutil.disk_usage("/")
    l = [("Servidor", serv["disco"] if serv and serv.get("disco") else {}, "#4FA3E8"), ("Caixinha", {"usado": d.used, "total": d.total}, "#9A7BE8"), ("Câmeras", grav or {}, "#35C27E")]
    out = [{"n": n, "v": round(100 * x["usado"] / x["total"]), "t": f"{gb(x['usado'])} de {gb(x['total'])} GB", "cor": c} for n, x, c in l if x.get("total")]
    g = serv and serv.get("gpu")
    if g and g.get("vram_total"):
        out.append({"n": "Memória da GPU", "v": round(100 * (g["vram"] or 0) / g["vram_total"]), "t": f"{g['vram'] / 1024:.1f} de {g['vram_total'] / 1024:.0f} GB".replace(".", ","), "cor": "#E8961E"})
    return out


# ---------------------------------------------------------------- tudo junto
class Casa:
    def __init__(self, pasta):
        self.musica, self.arq, self.trava = Musica(), f"{pasta}/arrumacao.json", threading.Lock()
        self.cam = cameras_web.Frigate(frigate, pede, self.musica.publica)
        self.avisos = avisos_web.Avisos(lambda: self.f["alertas"].pega(True))
        self.maq = maquinas_web.Maquinas(proxmox(), lambda: self.f["servidor"].pega(True))
        self.f = {f.nome: f for f in (Fonte("som", som, 3), Fonte("servidor", lambda: servidor(self.maq), 4), Fonte("cameras", self.cam.lista, 120), Fonte("alertas", self.cam.alertas, 8),
                                      casa_motor.Motor(), Fonte("gravacoes", gravacoes, 60), Fonte("tema", cores.tema, 3))}
        self.ap, self.esperas = aparelhos_pc.Aparelhos(self.f["luzes"]), threading.BoundedSemaphore(20)
        self.musica.olha = self.avisos.viu      # so agora: antes disto faltava o self.f
        try:
            with open(self.arq, encoding="utf8") as g:
                a = json.load(g)
        except (OSError, ValueError):
            a = {}
        self.icones = a.get("icones")      # nunca mexida: acompanha a ordem da caixinha
        self.deck = a.get("deck")      # "Meu deck" da pagina Casa; nunca mexido: acompanha o da caixinha
        self.grade = {k: v for k, v in (a.get("grade") or {}).items() if k in COLUNAS}      # onde fica cada widget; sem nada, o arranjo de fabrica da pagina
        self.links = links_web.Links(pasta, lambda: json_de("links.json", {}), links_cx, self._links_novos)

    def _links_novos(self, ids):
        """Os icones do inicio seguem o link que ganhou outro numero ao entrar na caixinha."""
        with self.trava:
            if self.icones is not None:
                self.icones = list(dict.fromkeys("link:" + ids.get(i[5:], i[5:]) if i.startswith("link:") else i for i in self.icones))
                self._salva()

    def estado(self):
        v = {n: f.pega() for n, f in self.f.items()}
        serv = v.pop("servidor")
        v["discos"] = discos(serv, v.pop("gravacoes"))
        v["servidor"] = serv and {k: x for k, x in serv.items() if k not in ("disco", "gpu")}
        if serv and serv.get("maquinas"):      # o que esta sendo feito e de agora, nao da ultima leitura
            v["servidor"]["maquinas"] = [{**m, **self.maq.conta(m["id"])} for m in serv["maquinas"]]
        return {**v, "avisos": self.avisos.lista(), "links": self.links.lista(), "grade": self.grade, "deck": self.deck, "fixos": self.fixos(), "casa": self.f["luzes"].extra(), "musica": self.musica.agora(), "icones": self.icones if self.icones is not None else self.da_caixinha(), "mexida": self.icones is not None,
                "barra": json_de("barra.json", {}).get("fixados") or [], "erros": [n for n, f in self.f.items() if f.erro] + ([] if self.musica.ligado else ["musica"])}

    def da_caixinha(self):
        """Os icones da primeira pagina, na ordem em que estao na tela da caixinha."""
        d = json_de("inicio2.json", {})
        l = sorted((i for i in d.get("pe") or [] if i.get("pid") == d.get("casa")), key=lambda i: (i.get("lin", 0), i.get("col", 0)))
        return [i["cfg"].get("app") for i in l if i.get("tipo") == "app"] + [f"link:{x['id']}" for i in l if i.get("tipo") == "link" for x in self.links.lista() if x["url"] == i["cfg"].get("url")]

    @staticmethod
    def fixos():
        """As luzes do deck da caixinha (sem ele, as fixadas), pelo num do motor: a tela ainda guarda algumas com o nome antigo."""
        a, nums = json_de("ajustes.json", {}), json_de("casa_local.json", {}).get("luzes") or {}
        l = [i.get("k") for i in a.get("deck") or [] if i.get("t") == "ha"] or a.get("casa_fixos") or []
        return ["luz:" + (nums.get(e) or e.split(".", 1)[-1]) for e in l if isinstance(e, str)][:12]

    # ---- aparelhos: quem comeca um cadastro e dono dele, pela sessao. A chave do aparelho nao passa por aqui
    def aparelhos(self, eu, q):
        """Espera ate 20 s por novidade. Com paginas demais esperando, responde na hora."""
        espera = q.get("espera", "")
        if not espera.isdigit() or not self.esperas.acquire(blocking=False):
            return self.ap.le(eu)
        try:
            return self.ap.le(eu, q.get("v"), min(int(espera), 20))
        finally:
            self.esperas.release()

    def _aparelhos(self, eu, d):
        if d.get("faz") == "testa" and not isinstance(d.get("v"), bool):      # cortina e portao vao por /api/cortina, que pergunta antes
            return 400, {"erro": "Pedido inválido"}
        try:
            return 200, self.ap.faz(eu, d)
        except aparelhos_pc.Falha as e:
            return 409, {"erro": str(e), **getattr(e, "mais", {})}
        except (ValueError, KeyError, TypeError, AttributeError):
            return 400, {"erro": "Pedido inválido"}

    def saiu(self, eu):
        """Saiu da pagina: o cadastro que essa sessao tinha comecado acaba."""
        self._aparelhos(eu, {"faz": "cancela"})

    # ---- comandos: cada um aceita so o que conhece
    def faz(self, rota, d, eu=""):
        if rota == "musica" and d.get("acao") in MUSICA:
            comando("midia", d["acao"])
        elif rota == "volume" and type(d.get("v")) is int and 0 <= d["v"] <= 100:
            comando("volume", min(d["v"], int(json_de("ajustes.json", {}).get("vol_max", 100))))
            self.f["som"].pega(True)
        elif rota == "saida" and d.get("id") in [s["id"] for s in (self.f["som"].valor or {}).get("saidas", [])]:
            comando("saida", d["id"])
            self.f["som"].pega(True)
        elif rota == "abrir" and d.get("app") in APPS:
            comando("abrir", d["app"])
        elif rota == "maquina":
            return self._diz(self.maq.faz(d.get("id"), d.get("acao")))
        elif rota == "gira":
            r = self.f["luzes"].gira(d.get("cam"), d.get("para"))      # as da Casa pelo motor; as outras, pelo Frigate
            return self._diz(self.cam.gira(d.get("cam"), d.get("para")) if r is False else r)
        elif rota == "camera":
            return self._diz(self.f["luzes"].camera(d))
        elif rota == "aparelhos" and eu:
            return self._aparelhos(eu, d)
        elif rota == "cortina":
            return self._diz(self.f["luzes"].cortina(d))
        elif rota == "link":
            return self._diz(self.links.faz(d))
        elif rota == "buscamus" and isinstance(d.get("q"), str) and d["q"].strip():
            self.musica.busca(self.pergunta(d["q"]))
        elif rota in ("tocamus", "filamus") and isinstance(d.get("id"), str) and self.musica.conhece(d["id"]):      # so o que uma busca trouxe
            comando("yttocar" if rota == "tocamus" else "ytfila", d["id"])
        elif rota == "luz":
            return self._luz(d)
        elif rota == "nome":
            return self._diz(self.f["luzes"].renomeia(d.get("id"), d.get("nome")))
        elif rota == "arrumacao":
            return self._arruma(d.get("icones"))
        elif rota == "deck":
            return self._deck(d.get("itens"))
        elif rota == "grade":
            return self._grade(d.get("modo"), d.get("itens"))
        else:
            return 400, {"erro": "Pedido inválido"}
        return 200, {"ok": True}

    @staticmethod
    def _diz(e):
        return (e[0], {"erro": e[1]}) if e else (200, {"ok": True})

    @staticmethod
    def pergunta(q):
        return " ".join(q.split())[:80]

    def _luz(self, d):
        l = next((x for x in (self.f["luzes"].valor or []) + self.f["luzes"].extra()["tomadas"] if x["id"] == d.get("id")), None)      # so luz e tomada da lista; portao e fechadura nem entram nela
        if not l:
            return 400, {"erro": "Essa luz não existe"}
        return self._diz(self.f["luzes"].luz(l["id"], {k: d[k] for k in ("on", "brilho", "tom", "cor") if k in d}))

    def _arruma(self, l):
        if l is not None and not (isinstance(l, list) and len(l) <= 60 and all(isinstance(i, str) and re.fullmatch(r"[\w.:/-]{1,120}", i) for i in l)):
            return 400, {"erro": "Pedido inválido"}
        with self.trava:
            self.icones = None if l is None else list(dict.fromkeys(l))
            self._salva()
        return 200, {"ok": True}

    def _deck(self, l):
        if l is not None and not (isinstance(l, list) and len(l) <= 60 and all(isinstance(i, str) and re.fullmatch(r"musica|(cam|luz|ap):[\w.-]{1,80}", i) for i in l)):
            return 400, {"erro": "Pedido inválido"}
        with self.trava:
            self.deck = None if l is None else list(dict.fromkeys(l))
            self._salva()
        return 200, {"ok": True}

    def _grade(self, modo, l):
        """Os widgets de uma das duas arrumacoes (celular em pe, tela larga); None volta ao arranjo de fabrica. t tipo, c coluna, l linha, w e h em casas."""
        cols = COLUNAS.get(modo) if isinstance(modo, str) else None
        serve = lambda i: isinstance(i, dict) and set(i) == set("tclwh") and i["t"] in TIPOS and all(type(i[k]) is int for k in "clwh") and 0 <= i["c"] and 1 <= i["w"] <= cols - i["c"] and 0 <= i["l"] <= 200 and 1 <= i["h"] <= 40      # noqa: E731
        if not cols or l is not None and not (isinstance(l, list) and len(l) <= len(TIPOS) and all(map(serve, l)) and len({i["t"] for i in l}) == len(l)):
            return 400, {"erro": "Pedido inválido"}
        with self.trava:
            self.grade = {k: v for k, v in {**self.grade, modo: l}.items() if v is not None}
            self._salva()
        return 200, {"ok": True}

    def _salva(self):
        with open(self.arq + ".tmp", "w", encoding="utf8") as f:
            json.dump({"icones": self.icones, "grade": self.grade, "deck": self.deck}, f)
        os.replace(self.arq + ".tmp", self.arq)
