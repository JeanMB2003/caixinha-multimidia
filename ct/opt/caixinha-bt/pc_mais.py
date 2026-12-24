"""
pc_mais - o que o app do Windows enxerga e muda na caixinha alem do som: ajustes da tela, links, servicos,
arquivos e FTP. As rotas chegam pelo pc.py, ja com o PC pareado conferido.

Senhas e tokens nunca saem por aqui: o PC so sabe se existem e pode gravar outros por cima.
"""
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tarfile
import threading
import time
import urllib.parse
import uuid

if "/opt/multimidia" not in sys.path:
    sys.path.append("/opt/multimidia")

import ajustes_pc
import arquivos_pc
import casa_pc
import papel_pc
import sistema_pc
import ssh_pc
from sistema_pc import Falha  # mensagem pronta para a tela do PC

VAR = "/var/lib/multimidia"
RUN = "/run/som"
OTA = "/usr/local/sbin/multimidia-ota"
GRUPOS = {"frigate": "casa", "mqtt": "casa", "musica": "som", "ytm": "som", "sunshine": "tela",
          "ponte": "tela", "proxmox": "servidor"}
SEGREDO = re.compile(r"TOKEN|SENHA|PASS|CHAVE")


def _json(p, padrao):
    try:
        with open(p, encoding="utf8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def _grava(p, dados):
    with open(p + ".tmp", "w", encoding="utf8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(p + ".tmp", p)


def _texto(p):
    try:
        with open(p, encoding="utf8") as f:
            return f.read().strip()
    except OSError:
        return ""


# ---------------------------------------------------------------- ajustes da tela
class Ajustes:
    def __init__(self, cx):
        self.cx = cx

    def _pc(self, k, v=""):
        if not self.cx.acao("pc", f"{k}={v}"):
            raise Falha("A tela da caixinha não respondeu")

    def le(self):
        p, t = _json(VAR + "/ajustes.json", {}), _json(VAR + "/tema.json", {})
        ret, giro = "720x1280" in _texto(VAR + "/tela.conf"), int(_texto(VAR + "/tela-giro") or 90)
        inv = giro != int(_texto(VAR + "/tela-giro-normal") or 90)
        if os.path.isdir("/opt/caixinha2"):
            lado = p.get("tela_lado") or "pe"
            ret, inv = lado.startswith("pe"), lado.endswith("_inv")
        b = _texto(RUN + "/brilho")
        return {"brilho": int(b) if b.isdigit() else None, "gira": True,
                "retrato": ret, "giro": giro,
                "orientacao": ("retrato-inverso" if inv else "retrato") if ret else ("paisagem-inversa" if inv else "paisagem"),
                "noturno": t.get("modo", "colorido"), "papel": t.get("papel", ""), "nao_perturbe": bool(p.get("dnd_agora")),
                "versao": _texto("/opt/multimidia/VERSAO").split("\n")[0], "ligada_ha": int(float(_texto("/proc/uptime").split()[0] or 0))}

    def muda(self, k, v):
        if k == "brilho":
            self._pc("brilho", max(0, min(100, int(v))))
        elif k == "nao_perturbe":
            self._pc("ajuste", json.dumps({"dnd_agora": bool(v)}))
        elif k == "noturno" and v in ("colorido", "noturno", "auto"):
            self.cx.acao("tema", "modo=" + v)
        elif k == "orientacao" and v in ("retrato", "retrato-inverso", "paisagem", "paisagem-inversa"):
            self._orienta(v)
        elif k == "descansar":
            self._pc("descanso", 1 if v else 0)
        elif k == "reiniciar":
            self._pc("reiniciar")
        elif k == "camera":
            if v and not re.fullmatch(r"[\w-]{1,64}", str(v)):
                raise Falha("Câmera desconhecida")
            self._pc("camera", v or "")
        elif k == "reiniciar_voz":
            reinicia_voz()
        elif k == "backup":
            self._backup()
        elif k == "procurar_versao":
            return self._versao()
        elif k == "instalar_versao":
            subprocess.Popen(["sudo", "-n", OTA, "aplicar"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        else:
            raise Falha("Ajuste desconhecido")
        return {"ok": True}

    def _orienta(self, v):
        """O giro que esta no arquivo e o "de pe" atual; o inverso e o outro (90 <-> 270)."""
        if os.path.isdir("/opt/caixinha2"):      # a 2.0 gira sozinha
            if not self.cx.acao("faz", "tela_lado " + v):
                raise Falha("A tela da caixinha não respondeu")
            return
        at = self.le()
        ret, inv = v.startswith("retrato"), v.endswith(("inverso", "inversa"))
        base = int(_texto(VAR + "/tela-giro-normal") or 90)
        novo = base if not inv else 360 - base
        if at["giro"] != novo:
            with open(VAR + "/tela-giro", "w") as f:
                f.write(f"{novo}\n")
        if ret != at["retrato"]:
            self.cx.acao("tela", "retrato" if ret else "paisagem")
        elif at["giro"] != novo:
            subprocess.run(["/usr/local/bin/multimidia-orientacao", "aplicar"], timeout=8, stdout=subprocess.DEVNULL,
                           env={**os.environ, "XDG_RUNTIME_DIR": RUN, "SWAYSOCK": self._sway()})

    @staticmethod
    def _sway():
        import glob
        return max(glob.glob(RUN + "/sway-ipc.*.sock"), key=os.path.getmtime, default="")

    @staticmethod
    def _backup():
        base = [f"{VAR}/{f}.json" for f in ("barra", "drawer", "inicio", "atalhos", "cameras", "casa", "descanso", "links",
                                            "relogio", "tema", "ajustes", "grade")]
        base += [f"{VAR}/apps.modo", f"{VAR}/tela-resolucao", "/etc/caixinha/mqtt.env"]
        base += [f"/etc/multimidia/{f}.env" for f in ("frigate", "proxmox", "conexoes")]
        d = VAR + "/backups"
        os.makedirs(d, exist_ok=True)
        with tarfile.open(os.path.join(d, time.strftime("backup-%Y-%m-%d_%H-%M.tar.gz")), "w:gz") as t:
            for a in base:
                if os.path.isfile(a) and os.access(a, os.R_OK):
                    t.add(a)
        velhos = sorted((f for f in os.listdir(d) if f.startswith("backup-") and f.endswith(".tar.gz")), reverse=True)[20:]
        for f in velhos:
            os.remove(os.path.join(d, f))

    @staticmethod
    def _versao():
        r = subprocess.run(["sudo", "-n", OTA, "verificar"], capture_output=True, text=True, timeout=30)
        if r.returncode:
            raise Falha(r.stderr.strip()[:120] or "Não deu para procurar")
        l = r.stdout.splitlines()

        def tupla(v):
            return tuple(int(x) for x in re.findall(r"\d+", v))
        atual, nova = l[0].split(" ")[-1], (l[1].split(" ")[-1] if len(l) > 1 else "")
        return {"ok": True, "atual": atual, "nova": nova if nova and tupla(nova) > tupla(atual) else "",
                "novidades": [x for x in l[2:] if x.strip()][:8]}


# ---------------------------------------------------------------- links (os mesmos do app Links da caixinha)
_trava_links = threading.Lock()


def links(d=None, avisa=None):
    arq = VAR + "/links.json"
    with _trava_links:
        dados = _json(arq, None) or {"paginas": [[None] * 24], "trava": True}
        if d:
            op, pgs = d.get("op"), dados["paginas"]
            if op == "salvar":
                url = str(d.get("url") or "").strip()[:2000]
                if "://" not in url:
                    url = "https://" + url
                if not re.fullmatch(r"https?://([\w.-]+|\[[0-9a-f:]+\])(:\d{1,5})?([/?#]\S*)?", url, re.I):
                    raise Falha("Endereço inválido")
                nome = " ".join(str(d.get("nome") or "").split())[:40] or url.split("://", 1)[1].split("/")[0]
                velho = next((x for pg in pgs for x in pg if x and x["id"] == d.get("id")), None)
                if velho:
                    velho.update(nome=nome, url=url)
                else:
                    novo = {"id": uuid.uuid4().hex[:10], "nome": nome, "url": url, "glifo": "public"}
                    vaga = next(((pg, i) for pg in pgs for i, x in enumerate(pg) if x is None), None)
                    if vaga:
                        vaga[0][vaga[1]] = novo
                    else:
                        pgs.append([novo] + [None] * (len(pgs[0]) - 1 if pgs else 23))
            elif op == "tirar":
                for pg in pgs:
                    for i, x in enumerate(pg):
                        if x and x["id"] == d.get("id"):
                            pg[i] = None
            else:
                raise Falha("Pedido inválido")
            _grava(arq, dados)
    if d and avisa:
        avisa("pc", "links=1")
    return {"links": [{k: x.get(k, "") for k in ("id", "nome", "url")} for pg in dados["paginas"] for x in pg if x]}


# ---------------------------------------------------------------- servicos
def _servico(cid):
    import conexoes_dados as c
    x = next((x for x in c.CONEXOES + c.IA_PARTES if x[0] == cid), None)
    if not x:
        raise Falha("Serviço desconhecido")
    return x


def servicos():
    import conexoes_dados as c
    r = []
    for cid, nome, _g, cor, arq, campos, _t in c.CONEXOES:
        if cid == "pcs":  # e o proprio app
            continue
        v = c.le_valores(cid, arq, campos)
        r.append({"id": cid, "nome": nome, "cor": cor, "grupo": GRUPOS.get(cid, "ia" if cid.startswith("ia") else "servidor"),
                  "dica": c.DICA.get(cid, ""),
                  "campos": [{"k": k, "rotulo": rot, "segredo": bool(SEGREDO.search(k)), "tem": bool(v.get(k)),
                              "valor": "" if SEGREDO.search(k) else v.get(k, "")} for k, rot, _p in campos]})
    return {"servicos": r}


def testa_servicos(ids):
    import conexoes_dados as c
    res = {}

    def um(x):
        try:
            ok, txt = c.testa(x[6], c.le_valores(x[0], x[4], x[5]))
        except Exception as e:
            ok, txt = False, str(e)[:80]
        res[x[0]] = {"ok": bool(ok), "texto": txt}
    ts = [threading.Thread(target=um, args=(_servico(i),), daemon=True) for i in ids[:30]]
    for t in ts:
        t.start()
    for t in ts:
        t.join(12)
    return {"resultados": res}


def salva_servico(cid, valores, avisa):
    import conexoes_dados as c
    if cid.startswith("ia_"):
        raise Falha("Esse endereço agora vem do IA Local")
    _i, _n, _g, _c, arq, campos, teste = _servico(cid)
    v = c.le_valores(cid, arq, campos)
    for k, _r, _p in campos:
        n = valores.get(k)
        if isinstance(n, str) and not (SEGREDO.search(k) and not n):  # segredo em branco = fica o que ja tinha
            if "\n" in n or "\r" in n or '"' in n or len(n) > 2000:
                raise Falha("Valor inválido")
            v[k] = n.strip()
    ok, txt = c.testa(teste, v)
    if not ok and not valores.get("_forcar"):
        raise Falha("Não salvei: " + txt)
    try:
        c.grava_valores(cid, arq, v)
    except OSError:
        raise Falha("Não consegui salvar na caixinha") from None
    if cid != "ia":
        avisa("pc", "reiniciar=")
        if cid in ("mqtt", "musica"):  # quem usa e este proprio servico: o systemd sobe de novo
            threading.Timer(1.5, lambda: os.kill(os.getpid(), signal.SIGTERM)).start()
    return {"ok": True, "texto": txt}


# ---------------------------------------------------------------- arquivos: so as pastas compartilhadas
BASE = VAR + "/compartilhado"
CASA = os.path.expanduser("~")
# as mesmas pastas do app Arquivos da caixinha
PASTAS = {"Músicas": CASA + "/Músicas", "Papéis de parede": VAR + "/papeis", "Vídeos": CASA + "/Vídeos", "Documentos": CASA + "/Documentos",
          "Imagens": CASA + "/Imagens", "Downloads": CASA + "/Downloads"}
SOBRA = 300 * 1024 * 1024  # o disco da caixinha e pequeno: nunca enche ate o fim


def prepara_pastas():
    os.makedirs(BASE, exist_ok=True)
    for nome, alvo in PASTAS.items():
        p = os.path.join(BASE, nome)
        os.makedirs(alvo, exist_ok=True)
        if os.path.realpath(p) == os.path.realpath(alvo):
            continue
        # antes estas pastas moravam aqui dentro (ou no mpd): leva o que tinha, sem passar por cima de nada, e deixa um atalho
        velha = os.path.realpath(p)
        if os.path.isdir(velha):
            for n in os.listdir(velha):
                if not os.path.lexists(os.path.join(alvo, n)):
                    shutil.move(os.path.join(velha, n), os.path.join(alvo, n))
            if os.listdir(velha):
                continue
        if os.path.islink(p):
            os.unlink(p)
        elif os.path.isdir(p):
            os.rmdir(p)
        os.symlink(alvo, p)


def caminho(rel, criar=False):
    """Caminho de verdade dentro de uma pasta compartilhada. Atalho que aponta para fora e recusado."""
    partes = [x for x in str(rel or "").replace("\\", "/").split("/") if x]
    if any(x in (".", "..") or "\0" in x or len(x.encode()) > 240 for x in partes):
        raise Falha("Caminho inválido")
    if not partes:
        return BASE
    if partes[0] not in PASTAS:
        raise Falha("Essa pasta não é compartilhada")
    raiz = os.path.realpath(os.path.join(BASE, partes[0]))
    p = os.path.realpath(os.path.join(raiz, *partes[1:]))
    if p != raiz and not p.startswith(raiz + "/"):
        raise Falha("Caminho inválido")
    if len(partes) == 1 and criar:
        raise Falha("Escolha uma pasta primeiro")
    return p


def lista(rel):
    prepara_pastas()
    if str(rel or "").startswith(":"):
        return arquivos_pc.lista(rel, PASTAS)
    p = caminho(rel)
    itens = []
    try:
        with os.scandir(p) as d:
            for e in d:
                if e.name.startswith(".") or e.name.endswith(".parte") or (p == BASE and e.name not in PASTAS):
                    continue
                try:
                    s = e.stat()
                    itens.append({"nome": e.name, "pasta": e.is_dir(), "tam": 0 if e.is_dir() else s.st_size, "quando": int(s.st_mtime)})
                except OSError:
                    pass
    except (FileNotFoundError, NotADirectoryError):
        raise Falha("Essa pasta não existe mais") from None
    itens.sort(key=lambda x: (not x["pasta"], x["nome"].lower()))
    u = shutil.disk_usage(VAR)
    return {"itens": itens[:3000], "livre": u.free, "total": u.total}


def mexe(d):
    if d.get("op") in ("voltar", "esvaziar"):
        return arquivos_pc.mexe(d)
    op, p = d.get("op"), caminho(d.get("p"), criar=True)
    if op == "pasta":
        try:
            os.mkdir(p)
        except FileExistsError:
            raise Falha("Já existe uma com esse nome") from None
    elif op == "apagar":
        if arquivos_pc.joga(p):
            return {"ok": True, "lixeira": True}
        if os.path.isdir(p):
            try:
                os.rmdir(p)
            except OSError:
                raise Falha("A pasta não está vazia") from None
        else:
            os.remove(p)
    elif op == "renomear":
        n = caminho(d.get("para"), criar=True)
        if os.path.exists(n):
            raise Falha("Já existe um com esse nome")
        os.rename(p, n)
    else:
        raise Falha("Pedido inválido")
    return {"ok": True}


def baixa(h, rel):
    p = caminho(rel, criar=True)
    if not os.path.isfile(p):
        return h._resp(404, {"erro": "Esse arquivo não existe mais"})
    with open(p, "rb") as f:
        tam = os.fstat(f.fileno()).st_size
        h.send_response(200)
        h.send_header("Content-Type", "application/octet-stream")
        h.send_header("Content-Length", str(tam))
        h.end_headers()
        while tam > 0:
            b = f.read(min(tam, 1 << 18))
            if not b:
                h.close_connection = True
                return
            h.wfile.write(b)
            tam -= len(b)


def sobe(h, rel, tam):
    """Recebe um arquivo. Vai para .parte e so vira o arquivo quando chegou inteiro."""
    try:
        p = caminho(rel, criar=True)
        if not os.path.isdir(os.path.dirname(p)):
            raise Falha("Essa pasta não existe mais")
        if os.path.isdir(p):
            raise Falha("Já existe uma pasta com esse nome")
        if tam > shutil.disk_usage(os.path.dirname(p)).free - SOBRA:
            raise Falha("Não cabe na caixinha")
    except Falha as e:
        h.close_connection = True  # o corpo nao foi lido
        return h._resp(409, {"erro": str(e)})
    parte = f"{p}.{secrets.token_hex(4)}.parte"
    falta = tam
    try:
        with open(parte, "wb") as f:
            while falta > 0:
                b = h.rfile.read(min(falta, 1 << 18))
                if not b:
                    raise OSError("caiu")
                f.write(b)
                falta -= len(b)
        os.chmod(parte, 0o644)
        os.replace(parte, p)
    except OSError:
        h.close_connection = True
        try:
            os.remove(parte)
        except OSError:
            pass
        if falta == 0:
            h._resp(500, {"erro": "Não consegui gravar"})
        return None
    if os.path.dirname(p) == os.path.realpath("/var/lib/mpd/music"):
        subprocess.Popen(["mpc", "-q", "update"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return h._resp(200, {"ok": True})


# ---------------------------------------------------------------- FTP (processo proprio, so quando ligado)
class Ftp:
    ARQ = VAR + "/pc/ftp.json"
    PADRAO = {"ligado": False, "usuario": "casa", "senha": "", "sal": "", "seguro": True, "so_casa": True, "dorme": True,
              "pastas": {n: "rw" for n in PASTAS if n not in ("Imagens", "Downloads")}}

    def __init__(self):
        self.p, self.estado, self.erro = None, {"quem": [], "em": 0}, ""
        self.trava = threading.Lock()
        self.d = {**self.PADRAO, **_json(self.ARQ, {})}
        if self.d["ligado"]:
            self.liga()

    def _salva(self):
        _grava(self.ARQ, self.d)
        os.chmod(self.ARQ, 0o600)

    def vivo(self):
        return bool(self.p and self.p.poll() is None)

    def le(self):
        tem = shutil.which("python3") and os.path.isdir("/usr/lib/python3/dist-packages/pyftpdlib")
        return {**{k: self.d[k] for k in ("usuario", "seguro", "so_casa", "dorme", "pastas")}, "ligado": self.vivo(), "tem_senha": bool(self.d["senha"]),
                "porta": 2121, "quem": self.estado["quem"] if self.vivo() else [], "erro": self.erro if not self.vivo() else "", "instalado": bool(tem)}

    def muda(self, d):
        with self.trava:
            nova = None
            if d.get("nova_senha") or not self.d["senha"]:
                s = str(d.get("senha") or "").strip()
                if s and len(s) < 8:
                    raise Falha("Use pelo menos 8 caracteres")
                nova = None if s else "-".join(secrets.choice(["sol", "mar", "lua", "rio", "som", "luz", "paz", "cor", "ceu", "flor"]) + str(secrets.randbelow(900) + 100) for _ in range(3))
                sal = secrets.token_hex(16)
                self.d.update(sal=sal, senha=hashlib.scrypt((s or nova).encode(), salt=bytes.fromhex(sal), n=16384, r=8, p=1).hex())
            for k in ("seguro", "so_casa", "dorme"):
                if k in d:
                    self.d[k] = bool(d[k])
            if d.get("usuario"):
                u = str(d["usuario"]).strip()
                if not re.fullmatch(r"[A-Za-z0-9._-]{2,24}", u):
                    raise Falha("Use só letras e números no usuário")
                self.d["usuario"] = u
            if isinstance(d.get("pastas"), dict):
                self.d["pastas"] = {n: (d["pastas"].get(n) if d["pastas"].get(n) in ("rw", "r", "") else self.d["pastas"].get(n, "")) for n in PASTAS}
            if "ligado" in d:
                self.d["ligado"] = bool(d["ligado"])
            self._salva()
            self.para()
            if self.d["ligado"]:
                self.liga()
                time.sleep(0.8)
        return {**self.le(), **({"senha": nova} if nova else {})}

    def liga(self):
        prepara_pastas()
        self.erro, self.estado = "", {"quem": [], "em": time.time()}
        env = {**os.environ, "FTP_CONF": self.ARQ}
        self.p = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ftp_pc.py")], env=env, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        threading.Thread(target=self._ouve, args=(self.p,), daemon=True).start()

    def _ouve(self, p):
        for l in p.stdout:
            try:
                m = json.loads(l)
            except ValueError:
                continue
            if "quem" in m:
                self.estado["quem"] = m["quem"]
            if m.get("dormiu"):
                self.d["ligado"] = False
                self._salva()
        err = p.stderr.read().strip().splitlines()
        if p is self.p and p.wait() not in (0, -15) and err:
            self.erro = "O FTP parou: " + err[-1][:120]
            print("[ftp]", err[-1][:200], flush=True)

    def para(self):
        p, self.p = self.p, None
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(3)
            except subprocess.TimeoutExpired:
                p.kill()


class PortaFtp:
    """A propria caixinha (app Arquivos) fala com o FTP por aqui: soquete que so o usuario som abre. Uma linha JSON vai, outra volta."""

    def __init__(self, ftp, arq="/run/som/ftp.sock"):
        self.ftp = ftp
        try:
            if os.path.lexists(arq):
                os.unlink(arq)
            self.s = socket.socket(socket.AF_UNIX)
            self.s.bind(arq)
            os.chmod(arq, 0o600)
            self.s.listen(4)
        except OSError as e:
            print("[ftp] soquete:", type(e).__name__, flush=True)
            return
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        while True:
            c, _ = self.s.accept()
            threading.Thread(target=self._um, args=(c,), daemon=True).start()

    def _um(self, c):
        with c:
            try:
                c.settimeout(12)
                d = json.loads(c.makefile("rb").readline(65536) or b"{}")
                r = self.ftp.muda(d) if d else self.ftp.le()
            except Falha as e:
                r = {"erro_pedido": str(e)}
            except (OSError, ValueError, TypeError, AttributeError):
                r = {"erro_pedido": "Pedido inválido"}
            try:
                c.sendall(json.dumps(r).encode() + b"\n")
            except OSError:
                pass


# ---------------------------------------------------------------- pessoas da voz e rede
def pessoas(d=None):
    """Quem esta cadastrado; d = {separar|bloquear: bool} muda, {tirar: id} descadastra."""
    import urllib.request
    import conexoes_dados as c
    chave = _texto("/etc/multimidia/filtro-voz.chave")
    if not chave:
        raise Falha("O cadastro de vozes não está configurado")
    try:
        base = c.ia_endereco("IA_CADASTRO").rstrip("/")
        if d:
            op = {k: bool(d[k]) for k in ("separar", "bloquear") if k in d}
            if d.get("tirar"):
                rota, corpo = "/descadastrar?" + urllib.parse.urlencode({"nome": str(d["tirar"])}), b""
            elif op:
                rota, corpo = "/opcoes", json.dumps(op).encode()
            else:
                raise Falha("Pedido inválido")
            urllib.request.urlopen(urllib.request.Request(base + rota, data=corpo, headers={"X-Chave": chave}), timeout=15).close()
        r = urllib.request.Request(base + "/estado", headers={"X-Chave": chave})
        with urllib.request.urlopen(r, timeout=6) as f:
            d = json.load(f)
    except (OSError, ValueError):
        raise Falha("O cadastro de vozes não respondeu") from None
    return {"estado": d}


def reinicia_voz():
    """Os servicos da voz rodam com este mesmo usuario e tem Restart=always: encerrar faz o systemd subir de novo."""
    n = 0
    # este servico usa outro D-Bus (o do Bluetooth), onde o systemd nao esta
    amb = {k: v for k, v in os.environ.items() if k != "DBUS_SYSTEM_BUS_ADDRESS"}
    for s in ("voz-assistente", "voz-ponte", "voz-tela"):
        r = subprocess.run(["systemctl", "show", "-p", "MainPID", "--value", s + ".service"], capture_output=True, text=True, timeout=5, env=amb)
        pid = int(r.stdout.strip() or 0)
        if pid > 1:
            os.kill(pid, signal.SIGTERM)
            n += 1
    if not n:
        raise Falha("A voz não está ligada nesta caixinha")


class Baixa:
    """Baixa um modelo no Ollama da casa. Continua mesmo se o PC desligar; so um de cada vez."""

    def __init__(self):
        self.d, self.trava = {"modelo": "", "pct": 0, "fase": "", "erro": "", "rodando": False}, threading.Lock()

    def le(self):
        return dict(self.d)

    def comeca(self, nome):
        nome = str(nome or "").strip()
        if not re.fullmatch(r"[\w.-]+(/[\w.-]+){0,2}(:[\w.-]+)?", nome) or len(nome) > 120:
            raise Falha("Escreva o nome como aparece em ollama.com, por exemplo qwen3.5:4b")
        with self.trava:
            if self.d["rodando"]:
                raise Falha("Já estou baixando " + self.d["modelo"])
            self.d = {"modelo": nome, "pct": 0, "fase": "Começando", "erro": "", "rodando": True}
        threading.Thread(target=self._vai, args=(nome,), daemon=True).start()
        return self.le()

    def _vai(self, nome):
        import urllib.error
        import urllib.request
        import conexoes_dados as c
        try:
            r = urllib.request.Request(c.ia_endereco("IA_OLLAMA").rstrip("/") + "/api/pull",
                                       data=json.dumps({"model": nome}).encode(), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(r, timeout=120) as f:
                for li in f:
                    x = json.loads(li)
                    if x.get("error"):
                        raise ValueError(x["error"])
                    if x.get("total"):
                        self.d.update(pct=round(100 * x.get("completed", 0) / x["total"]), fase="Baixando")
                    elif x.get("status") == "success":
                        self.d.update(pct=100, fase="Pronto")
            if self.d["fase"] != "Pronto":
                raise ValueError("parou no meio")
        except urllib.error.HTTPError:
            self.d["erro"] = "O Ollama não achou esse modelo"
        except (OSError, ValueError) as e:
            self.d["erro"] = "Não encontrei esse modelo" if "not exist" in str(e) else f"O download parou: {str(e)[:80]}"
        self.d["rodando"] = False


def ponte():
    """Para o app preparar a extensao do navegador: a chave da ponte e quem ja falou com ela."""
    v = _json(RUN + "/extensao.json", {})
    return {"chave": _texto("/var/lib/multimidia/ponte.chave"), "vistos": sorted(v.values(), key=lambda x: -x.get("t", 0))}


def rede():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))
        ip = s.getsockname()[0]
    except OSError:
        ip = ""
    finally:
        s.close()
    t = time.time()
    try:
        socket.create_connection(("one.one.one.one", 443), 3).close()
        net = round((time.time() - t) * 1000)
    except OSError:
        net = None
    return {"ip": ip, "internet_ms": net}


def copia_texto(t, acao):
    """O texto do PC fica na area de transferencia da caixinha; um aviso na tela conta que chegou."""
    import tela_pc
    if not isinstance(t, str) or not t.strip():
        raise Falha("Não há texto para copiar")
    r = subprocess.run(["wl-copy", "--type", "text/plain;charset=utf-8"], input=t[:5000].encode(), env=tela_pc.AMB, timeout=5,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if r.returncode:
        raise Falha("A tela da caixinha não aceitou o texto")
    acao("pc", "texto=1")
    return {"ok": True}


def nome_aparelho(d, acao):
    """Nome dado a um aparelho no app do PC: vale na Casa da caixinha tambem. Vazio volta ao original."""
    e, n = str(d.get("id") or ""), " ".join(str(d.get("nome") or "").split())[:40]
    if not re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", e):
        raise Falha("Aparelho inválido")
    return casa_pc.faz({"id": e, "nome": n})


# ---------------------------------------------------------------- rotas
class Mais:
    def __init__(self, cx):
        self.cx, self.aj, self.ftp, self.baixa = cx, Ajustes(cx), Ftp(), Baixa()
        self.porta = PortaFtp(self.ftp)
        ssh_pc.vigia()

    @staticmethod
    def eu(h):
        """Quem esta pedindo: o mesmo resumo da chave que o pc.py guarda."""
        return hashlib.sha256((h.headers.get("Authorization") or "").partition(" ")[2].encode()).hexdigest()

    def get(self, h, rota, q):
        p = urllib.parse.parse_qs(q).get("p", [""])[0]
        if rota in ("/pc/arquivo", "/pc/arquivo/mini", "/pc/papel/imagem"):
            try:
                if rota == "/pc/arquivo":
                    return baixa(h, p)
                b = arquivos_pc.mini(caminho(p, criar=True)) if rota == "/pc/arquivo/mini" else papel_pc.imagem(p)
                h.send_response(200)
                h.send_header("Content-Type", "image/jpeg")
                h.send_header("Content-Length", str(len(b)))
                h.end_headers()
                h.wfile.write(b)
                return None
            except Falha as e:
                return h._resp(409, {"erro": str(e)})
        f = {"/pc/ajustes": self.aj.le, "/pc/preferencias": lambda: ajustes_pc.rota(None, self.cx.acao), "/pc/links": links, "/pc/servicos": servicos, "/pc/arquivos": lambda: lista(p),
             "/pc/ssh": lambda: ssh_pc.le(self.eu(h)), "/pc/ftp": self.ftp.le, "/pc/pessoas": pessoas, "/pc/rede": rede, "/pc/ponte": ponte, "/pc/modelo/baixar": self.baixa.le,
             "/pc/tem": lambda: {"wifi": bool(sistema_pc.placa()), "proxmox": sistema_pc.configurado(), "arquivos2": arquivos_pc.tem(), "ssh": os.path.exists(ssh_pc.PRONTO), "papel": papel_pc.resumo(), "nomes": _json(VAR + "/casa_nomes.json", {})},
             "/pc/papel": papel_pc.le, "/pc/casa": lambda: self._casa(q), "/pc/voz": casa_pc.voz,
             "/pc/sistema": sistema_pc.sistema, "/pc/wifi": lambda: sistema_pc.wifi(p == "procura")}.get(rota)
        return self._faz(h, f)

    def post(self, h, rota, d):
        f = {"/pc/ajustes": lambda: self.aj.muda(d.get("chave"), d.get("valor")),
             "/pc/preferencias": lambda: ajustes_pc.rota(d, self.cx.acao),
             "/pc/links": lambda: links(d, self.cx.acao),
             "/pc/servicos/testar": lambda: testa_servicos([str(x) for x in d.get("ids") or []]),
             "/pc/servicos": lambda: salva_servico(str(d.get("id")), d.get("valores") or {}, self.cx.acao),
             "/pc/papel": lambda: papel_pc.muda(d, self.cx.acao), "/pc/texto": lambda: copia_texto(d.get("texto"), self.cx.acao),
             "/pc/nome": lambda: nome_aparelho(d, self.cx.acao),
             "/pc/casa": lambda: casa_pc.faz(d), "/pc/voz": lambda: casa_pc.voz(d), "/pc/conversa": lambda: casa_pc.conversa(d.get("texto")),
             "/pc/sistema": lambda: sistema_pc.mexe(d), "/pc/wifi": lambda: sistema_pc.muda_wifi(d),
             "/pc/pessoas": lambda: pessoas(d), "/pc/modelo/baixar": lambda: self.baixa.comeca(d.get("modelo")),
             "/pc/arquivos": lambda: mexe(d), "/pc/ssh": lambda: ssh_pc.muda(d, self.eu(h)), "/pc/ftp": lambda: self.ftp.muda(d)}.get(rota)
        return self._faz(h, f)

    @staticmethod
    def _casa(q):
        p = urllib.parse.parse_qs(q)
        return casa_pc.le(p.get("v", [None])[0], int(p.get("espera", ["0"])[0]))

    @staticmethod
    def _faz(h, f):
        if not f:
            return h._resp(404, {"erro": "?"})
        try:
            return h._resp(200, f())
        except Falha as e:
            return h._resp(409, {"erro": str(e)})
        except (ValueError, TypeError, KeyError):
            return h._resp(400, {"erro": "Pedido inválido"})
        except FileNotFoundError:
            return h._resp(404, {"erro": "Não existe mais"})
        except (OSError, subprocess.SubprocessError) as e:
            print(f"[pc] {e!r}", flush=True)
            return h._resp(500, {"erro": "A caixinha não conseguiu fazer isso"})
