"""Pecas de mentira para provar o Quiron: motor de lampadas, tela da caixinha e YT Music. Nada aqui toca em aparelho, som ou tela."""
import http.server
import json
import os
import socket
import threading
import time

CASA = [  # ref, nome, area, no ar, teclas (dp, nome, area, uso)
    ("r1", "Interruptor da frente", "", True, [("1", "Garagem", "Garagem", "luz"), ("2", "Teto", "Cozinha", "luz"), ("3", "Bancada", "Cozinha", "luz"), ("4", "Bomba", "Quintal", "tomada")]),
    ("r2", "Lâmpada do quarto", "Quarto", True, [("20", "Ligar", "", "luz")]),
    ("r3", "Spot da sala", "Sala", True, [("20", "Ligar", "", "luz")]),
    ("r4", "Luz do quintal", "", False, [("1", "Ligar", "", "luz")])]


def meus():
    r = []
    for ref, nome, area, no_ar, ts in CASA:
        fs = [{"dp": dp, "k": "liga", "nome": n, "v": False, "tecla": True, "uso": u, "area": a} for dp, n, a, u in ts]
        if ref in ("r2", "r3"):
            fs.append({"dp": "22", "k": "brilho", "nome": "Brilho", "v": 50, "uso": "luz", "area": ""})
        r.append({"ref": ref, "nome": nome, "area": area, "ligado": no_ar, "funcoes": fs})
    return r


def liga_unix(caminho, atende):
    try:
        os.unlink(caminho)
    except OSError:
        pass
    p = socket.socket(socket.AF_UNIX); p.bind(caminho); p.listen(8)

    def f():
        while True:
            try:
                c = p.accept()[0]
            except OSError:
                return
            threading.Thread(target=atende, args=(c,), daemon=True).start()
    threading.Thread(target=f, daemon=True).start()
    return p


class MotorFalso:
    """Mesma conversa do /opt/dispositivos/motor.py; confirma depois de um instante, como o aparelho. "surdo" nao confirma."""
    def __init__(self, caminho):
        self.meus, self.ordens, self.cs, self.surdo, self.trava = meus(), [], [], False, threading.Lock()
        self.p = liga_unix(caminho, self._atende)

    def _linha(self):
        return (json.dumps({"estado": {"meus": self.meus, "erro": getattr(self, "erro", "")}}) + "\n").encode()

    def _atende(self, c):
        c.sendall(self._linha()); self.cs.append(c)
        for l in c.makefile():
            m = json.loads(l); self.ordens.append(m)
            if m.get("faz") == "ponto":
                threading.Thread(target=self._ponto, args=(m,), daemon=True).start()
                continue
            if self.surdo:
                continue
            time.sleep(.05)
            with self.trava:
                if m.get("num"):      # como o motor: pelo numero, sem ligar para ref e dp
                    m = {**m, **next(({"ref": a["ref"], "dp": f["dp"]} for a in self.meus for f in a["funcoes"] if f.get("num") == m["num"]), {"ref": "", "dp": ""})}
                for a in self.meus:
                    for f in a["funcoes"]:
                        if (a["ref"], f["dp"]) == (m["ref"], m["dp"]) and a["ligado"]:
                            f["v"] = m["v"]
                self._conta()

    def poe_camera(self, acorda=.3):
        """acorda: segundos ate ela ligar; None = nunca responde."""
        self.acorda, self.erro = acorda, ""
        self.meus = [a for a in self.meus if a["ref"] != "cam"] + [{"ref": "cam", "nome": "Câmera da frente", "tipo": "cam", "area": "", "ligado": False, "funcoes": [], "luzes": [], "posicoes": [{"id": "p1", "n": "1", "nome": "Garagem", "apelidos": [], "confere": False}, {"id": "p2", "n": "2", "nome": "Portão da rua", "apelidos": ["portão"], "confere": True}]}]
        self._conta()

    def _ponto(self, m):
        self.erro = ""; self._conta()
        time.sleep(.6 if self.acorda is None else self.acorda)
        if self.acorda is None:
            self.erro = "A câmera não respondeu"
        else:
            next(a for a in self.meus if a["ref"] == "cam")["ligado"] = True
        self._conta()

    def _conta(self):
        for x in list(self.cs):
            try:
                x.sendall(self._linha())
            except OSError:
                self.cs.remove(x)

    def numera(self):
        """Cada luz com numero proprio, e um aparelho que esta fora do ar desde que o motor ligou."""
        for a in self.meus:
            for f in a["funcoes"]:
                if f["k"] == "liga":
                    f["num"] = f"n{a['ref']}{f['dp']}"
        self.meus.append({"ref": "r6", "nome": "Relé", "area": "", "ligado": False, "funcoes": [], "luzes": [{"num": "n6", "nome": "Escritório", "area": "", "apelidos": ["mesa"], "dp": "1"}, {"num": "n7", "nome": "Bomba da piscina", "area": "", "apelidos": [], "dp": "2", "uso": "tomada"}]})
        self._conta()

    def como_antes(self):
        self.meus = meus(); self._conta()

    def troca_tecla(self):
        """"Substituir aparelho": a luz do quarto passa para outra tecla, e a tecla antiga vira outra coisa."""
        q = next(f for a in self.meus if a["ref"] == "r2" for f in a["funcoes"] if f["k"] == "liga")
        self.meus.append({"ref": "r9", "nome": "Lâmpada do quarto", "area": "Quarto", "ligado": True, "funcoes": [{**q, "dp": "3"}]})
        q.update(num="novo", nome="Aquário", area="", v=True)
        self._conta()

    def aceso(self, ref, dp):
        return next(f["v"] for a in self.meus if a["ref"] == ref for f in a["funcoes"] if f["dp"] == dp)

    def cai(self):
        self.p.close()
        for c in self.cs:
            c.shutdown(2)


class TelaFalsa:
    APPS = {"devquiron", "ytmusic", "yt music", "youtube music", "cameras", "relogio", "radio", "ajustes", "fotos", "arquivos", "zapzap"}

    def __init__(self, caminho):
        self.ordens, self.velha = [], False
        self.p = liga_unix(caminho, self._atende)

    def _atende(self, c):
        m = c.recv(4096).decode()
        if m == "acoes":
            r = "abrir pausar volume"
        else:
            self.ordens.append(m[4:])
            from texto import plano
            n = plano(m[10:])
            r = f"nao achei {m[10:]}" if m.startswith("faz abrir ") and n not in self.APPS else "opcoes: Azul, Berry, Misty, Sua foto" if m == "faz papel_parede ?" else "acao desconhecida" if m == "faz avisos_diz" and self.velha else "Você tem 1 aviso. Telegram: Ana." if m == "faz avisos_diz" else "nada tocando" if m in ("faz parar_alarme", "faz adiar_alarme") else "ok"
        c.sendall((r + "\n").encode()); c.close()


class SomFalso:
    """O bluez e o servico caixinha-bt: uma soundbar e um PC pareados. "longe" = a conexao falha."""
    MAC = "AA:BB"

    def __init__(self):
        self.ligado, self.conectado, self.longe, self.morto, self.saida, self.volume, self.ordens = True, False, False, False, "caixinha_local", 40, []

    def aparelhos(self):
        from aparelhos import Aparelhos
        return Aparelhos(self.bus, self.servico)

    def bus(self, *a, prazo=5):
        if self.morto:
            raise OSError("fora do ar")
        if a[-1] == "GetManagedObjects":
            d = lambda n, m, i, c: {"org.bluez.Device1": {k: {"data": v} for k, v in {"Alias": n, "Address": m, "Icon": i, "Paired": True, "Connected": c}.items()}}
            return json.dumps({"data": [{"/a": {"org.bluez.Adapter1": {"Powered": {"data": self.ligado}}}, "/a/d1": d("HT-S400", self.MAC, "audio-card", self.conectado), "/a/d2": d("optiplex", "CC:DD", "computer", False)}]})
        assert a[0] == "/a/d1" and a[2] in ("Connect", "Disconnect")
        self.ordens.append(a[2])
        if a[2] == "Connect" and (self.longe or not self.ligado):
            raise OSError("br-connection-page-timeout")
        self.conectado = a[2] == "Connect"
        return ""

    def servico(self, comando=None, valor=""):
        if self.morto:
            raise OSError("fora do ar")
        if comando:
            self.ordens.append(f"{comando} {valor}")
            if comando == "bt_ligado":
                self.ligado = valor == "on"
            elif comando == "saida":
                self.saida = valor
            elif comando == "conectar" and self.conectado:
                self.saida = "bluez_output.AA_BB.1"
            return {}
        return {"volume": self.volume, "saida_atual": self.saida, "saidas": [{"id": "caixinha_local", "nome": "Caixas de som"}] + ([{"id": "bluez_output.AA_BB.1", "nome": "HT-S400"}] if self.conectado else [])}


class YTFalso:
    """A API Server do YT Music, com quatro musicas."""
    MUSICAS = [("ev1", "Evidências", "Música • Chitãozinho & Xororó • 4:39"), ("ev2", "Evidências (Ao Vivo)", "Música • Chitãozinho & Xororó • 5:01"),
               ("dj1", "Sina", "Música • Djavan • 5:15"), ("pa1", "Portão Azul", "Música • Banda Teste • 3:00")]

    def __init__(self, porta=0):
        self.tocou, self.buscas, fila = [], [], [["x0", True]]
        eu = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _diz(self, o):
                b = json.dumps(o).encode()
                self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

            def do_GET(self):
                if self.path.endswith("/song"):
                    return self._diz({"title": "Sina", "artist": "Djavan", "isPaused": self.server.dono.parado})
                self._diz({"items": [{"playlistPanelVideoRenderer": {"videoId": v, "selected": s}} for v, s in fila]})

            def do_POST(self):
                d = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                if "/auth/" in self.path:
                    return self._diz({"accessToken": "falso"})
                if self.path.endswith("/search"):
                    eu.buscas.append(d["query"])
                    return self._diz({"r": [{"musicResponsiveListItemRenderer": {"playlistItemData": {"videoId": i}, "flexColumns": [
                        {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": [{"text": t}]}}} for t in (n, a)]}} for i, n, a in eu.MUSICAS]})
                if self.path.endswith("/queue"):
                    fila.insert([s for _, s in fila].index(True) + 1, [d["videoId"], False])
                self._diz({})

            def do_PATCH(self):
                k = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["index"]
                for i, x in enumerate(fila):
                    x[1] = i == k
                eu.tocou.append(fila[k][0]); self._diz({})
        self.s = http.server.ThreadingHTTPServer(("127.0.0.1", porta), H)
        self.s.dono, self.parado = self, False
        self.url = f"http://127.0.0.1:{self.s.server_port}"
        threading.Thread(target=self.s.serve_forever, daemon=True).start()

    def cai(self):
        self.s.shutdown(); self.s.server_close()


__all__ = ["MotorFalso", "SomFalso", "TelaFalsa", "YTFalso", "meus"]
