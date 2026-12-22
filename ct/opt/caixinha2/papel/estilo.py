"""Papel de parede e estilo. Guarda em tema.json, com as chaves de sempre: a telinha e o app do Windows leem dali e acompanham.
"mix" (a combinacao inteira) e da 2.0; "matiz" continua sendo gravado para quem so entende uma cor."""
import glob
import json
import os
import secrets
import threading
import time

from PySide6.QtCore import Property, QObject, Qt, Signal, Slot

from papel import azul, mistura
from partes.arquivos import VAR, grava, le

DO_SISTEMA, MEUS, CACHE = "/opt/multimidia/papeis", f"{VAR}/papeis", f"{VAR}/papeis-cache"
MATIZ = {"Berry": 344, "Bubbly": 21, "Dreamy": 175, "Fizzy": 210, "Hazy": 229, "Misty": 196, "Mystery": 261, "Peachy": 18,
         "Shimmery": 162, "Spacey": 217, "Stormy": 227, "Swirly": 356}
PASTAS = ("/media", "/mnt", "/run/media", os.path.expanduser("~/Imagens"), os.path.expanduser("~/Pictures"), os.path.expanduser("~/Downloads"))
FOTOS = (".jpg", ".jpeg", ".png", ".webp")


def lista():
    out = [{"id": "azul", "nome": "Azul", "arq": azul.ARQ}]
    out += [{"id": n, "nome": n, "arq": f"{DO_SISTEMA}/{n}.jpg"} for n in MATIZ if os.path.exists(f"{DO_SISTEMA}/{n}.jpg")]
    fotos = sorted((p for p in glob.glob(MEUS + "/*") if p.lower().endswith(FOTOS)), key=os.path.getmtime, reverse=True)
    return out + [{"id": "meu:" + os.path.basename(p), "nome": "Sua foto" + (f" {i + 1}" if i else ""), "arq": p} for i, p in enumerate(fotos)]


def mini(p):
    """Miniatura em pe, feita uma vez."""
    d = f"{CACHE}/{p['id'].replace(':', '-')}-216x384.jpg"
    if not os.path.exists(d) or os.path.getmtime(d) < os.path.getmtime(p["arq"]):
        from PIL import Image, ImageOps
        os.makedirs(CACHE, exist_ok=True)
        im = Image.open(p["arq"]); im.draft("RGB", (432, 768))
        ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), (216, 384)).save(f"{d}.{threading.get_ident()}", "JPEG", quality=88)
        os.replace(f"{d}.{threading.get_ident()}", d)   # duas buscas ao mesmo tempo: ninguem le pela metade
    return d


class Estilo(QObject):
    mudou = Signal()
    _pronto = Signal(object)

    def __init__(self, cx):
        super().__init__(cx)
        self.cx, self._lista, self._mix, self._fotos, self._de = cx, [], [], [], None
        self._tok, self._link, self._qr = ("", 0), "", []
        self._pronto.connect(lambda f: f() is not False and self.mudou.emit(), Qt.QueuedConnection)
        cx.mudou.connect(self._confere)
        self.relista()

    def conf(self):
        return {"papel": "azul", "auto": True, "matiz": None, "modo": "colorido", "fonte_auto": True, "fonte_cor": "branca", "vivo": True, "vivo_vel": 1, "noite_ini": 18, "noite_fim": 6, **le("tema.json", {})}

    def _grava(self, **k):
        c = {**self.conf(), **k}
        if c.get("mix") is None:
            c.pop("mix", None)
        grava("tema.json", c)
        self.cx._tema()
        self.mudou.emit()

    # -- listas (fora da linha da tela: abrir imagem demora)
    def _fora(self, f):
        threading.Thread(target=f, daemon=True).start()

    @Slot()
    def relista(self):
        def f():
            l = []
            for p in lista():
                try:
                    l.append({"id": p["id"], "nome": p["nome"], "mini": mini(p), "meu": p["id"].startswith("meu:")})
                except Exception as e:
                    print("papel:", p["id"], type(e).__name__, flush=True)
            self._pronto.emit(lambda: l != self._lista and setattr(self, "_lista", l))
        self._fora(f)
        self._confere()

    def _confere(self):
        pid = self.conf()["papel"]
        if pid == self._de:
            return
        self._de = pid

        def f():
            p = next((x for x in lista() if x["id"] == pid), None)
            h = MATIZ.get(pid)
            base = {"b": h, "a": (h - 21) % 360, "bs": 42, "as": 90, "al": 79, "n": "A do papel", "auto": True} if h is not None else None
            try:
                m = mistura.misturas(mini(p), base) if p and pid != "azul" else [
                    {"b": 222, "a": 201, "bs": 60, "as": 90, "al": 71, "n": "Azul", "auto": True}, {"b": 222, "a": 222, "bs": 50, "as": 90, "al": 78, "n": "Azul-escuro"},
                    {"b": 222, "a": 201, "bs": 14, "as": 60, "al": 80, "n": "Azul suave"}, {"b": 222, "a": 201, "bs": 7, "as": 88, "al": 74, "n": "Azul em fundo neutro"},
                    {"b": 210, "a": 190, "bs": 55, "as": 85, "al": 72, "n": "Azul com ciano"}]
            except Exception as e:
                print("mistura:", type(e).__name__, e, flush=True)
                m = []
            m = [{**x, **{k: v for k, v in mistura.tons(x).items() if k in ("realce", "painel", "barra")}} for x in m]
            grava("misturas.json", {"papel": pid, "itens": m})       # o app do Windows mostra as mesmas
            self._pronto.emit(lambda: setattr(self, "_mix", m) if self._de == pid else None)
        self._fora(f)

    # -- mudar
    @Slot(str)
    def poePapel(self, pid):
        if any(p["id"] == pid for p in lista()):
            self._grava(papel=pid, auto=True, matiz=None, mix=None)

    @Slot(int)
    def poeMistura(self, i):
        if 0 <= i < len(self._mix):
            m = {k: self._mix[i].get(k) for k in ("b", "a", "bs", "as", "al", "n")}
            if self._mix[i].get("auto"):
                self._grava(auto=True, matiz=None, mix=None)
            else:
                self._grava(auto=False, matiz="cinza" if not m["as"] else m["b"], mix=m)

    @Slot(str, "QVariant")
    def poe(self, chave, valor):
        if chave == "modo" and valor in ("colorido", "noturno", "auto"):
            self._grava(modo=valor)
        elif chave in ("noite_ini", "noite_fim"):
            self._grava(**{chave: int(valor) % 24})
        elif chave == "vivo":
            self._grava(vivo=bool(valor))
        elif chave == "vivo_vel" and int(valor) in (0, 1, 2):
            self._grava(vivo_vel=int(valor))
        elif chave == "fonte_auto":
            self._grava(fonte_auto=bool(valor))
        elif chave == "letra" and valor in ("auto", "branca", "preta"):      # letras soltas em cima do papel
            self._grava(fonte_auto=valor == "auto", **({} if valor == "auto" else {"fonte_cor": valor}))

    def pede(self, k, val):
        """"chave=valor" que vem do app do Windows, da telinha ou do Home Assistant."""
        if k == "papel":
            self.relista(); self.poePapel(val)
        elif k == "modo":
            self.poe("modo", val)
        elif k == "matiz" and (val == "cinza" or val.isdigit()):
            self._grava(auto=False, matiz=val if val == "cinza" else int(val) % 360, mix=None)
        elif k == "auto":
            self._grava(auto=val == "1", mix=None)
        elif k == "mix" and val.isdigit():
            self.poeMistura(int(val))
        elif k == "letra":
            self.poe("letra", val)
        elif k == "vivo":
            self.poe("vivo", val == "1")
        elif k == "vivo_vel" and val in ("0", "1", "2"):
            self.poe("vivo_vel", int(val))
        elif k == "fonte":
            self._grava(fonte_auto=val == "1")
        elif k == "apaga":
            self.apaga(val)

    @Slot(str)
    def apaga(self, pid):
        p = next((x for x in lista() if x["id"] == pid and pid.startswith("meu:")), None)
        if p:
            os.remove(p["arq"])
            for c in glob.glob(glob.escape(f"{CACHE}/{pid.replace(':', '-')}") + "-*"):
                os.remove(c)
            if self.conf()["papel"] == pid:
                self.poePapel("azul")
            self.relista()

    # -- foto nova: do celular (pagina da porta 8097, ver nucleo/ponte.py) ou do pendrive
    def recebeu(self, dados, _tipo=""):
        import io
        from PIL import Image, ImageOps
        try:
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(dados))).convert("RGB")
        except Exception:
            raise ValueError("Esse arquivo não é uma foto") from None
        im.thumbnail((3000, 3000))
        os.makedirs(MEUS, exist_ok=True)
        n = time.strftime("foto-%Y%m%d-%H%M%S-") + secrets.token_hex(2) + ".jpg"
        im.save(f"{MEUS}/.{n}", "JPEG", quality=92)
        os.replace(f"{MEUS}/.{n}", f"{MEUS}/{n}")
        self._pronto.emit(lambda: (self._fecha(), self.relista(), self.poePapel("meu:" + n), self.cx.aviso.emit("Foto recebida")))

    def token_ok(self, t):
        return bool(self._tok[0]) and time.time() < self._tok[1] and secrets.compare_digest(t, self._tok[0])

    @Slot()
    def abreEnvio(self):
        import qrcode
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("192.0.2.1", 9)); ip = s.getsockname()[0]   # nao manda nada: so pergunta por onde sairia
        except OSError:
            ip = ""
        finally:
            s.close()
        self._tok = (secrets.token_hex(4), time.time() + 600)
        self._link = f"http://{ip}:8097/papel?t={self._tok[0]}" if ip else ""
        q = qrcode.QRCode(border=0)
        q.add_data(self._link); q.make()
        self._qr = ["".join("1" if x else "0" for x in l) for l in q.get_matrix()]
        self.mudou.emit()

    def _fecha(self):
        self._tok, self._link, self._qr = ("", 0), "", []

    @Slot()
    def fechaEnvio(self):
        self._fecha(); self.mudou.emit()

    @Slot()
    def procuraFotos(self):
        def f():
            l = []
            for raiz in PASTAS:
                for d, sub, arqs in os.walk(raiz):
                    sub[:] = [s for s in sub if not s.startswith(".")][:40] if d.count("/") < raiz.count("/") + 4 else []
                    l += [os.path.join(d, a) for a in arqs if a.lower().endswith(FOTOS) and not a.startswith(".")]
                    if len(l) > 60:
                        break
            self._pronto.emit(lambda: setattr(self, "_fotos", l[:60]))
        self._fora(f)

    @Slot(str)
    def usaFoto(self, arq):
        def f():
            try:
                if arq in self._fotos:
                    self.recebeu(open(arq, "rb").read())
            except (OSError, ValueError):
                self.cx.aviso.emit("Essa foto não abriu")
        self._fora(f)

    def _escolhida(self):
        c = self.conf()
        if c["auto"] or c["matiz"] is None:
            return next((i for i, m in enumerate(self._mix) if m.get("auto")), 0)
        n = (c.get("mix") or {}).get("n")
        return next((i for i, m in enumerate(self._mix) if m["n"] == n), -1)

    papeis = Property("QVariantList", lambda s: s._lista, notify=mudou)
    misturas = Property("QVariantList", lambda s: s._mix, notify=mudou)
    escolhida = Property(int, _escolhida, notify=mudou)
    c = Property("QVariantMap", conf, notify=mudou)
    fotos = Property("QVariantList", lambda s: s._fotos, notify=mudou)
    link = Property(str, lambda s: s._link, notify=mudou)
    qr = Property("QVariantList", lambda s: s._qr, notify=mudou)
