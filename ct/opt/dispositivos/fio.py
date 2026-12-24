"""A ligacao com um aparelho: fica aberta, recebe cada mudanca na hora e volta sozinha quando cai."""
import select
import socket
import threading
import time

import tinytuya

BATE, MUDO, VELHO, PERGUNTA = 9, 32, 4, 3      # segundos: sinal de vida; silencio que derruba; comando que ja nao vale; de quanto em quanto pergunta a camera como ela esta


class Fio:
    def __init__(self, a, acha, avisa, porta=6668):
        """acha(): onde ele esta agora na rede, ou None. avisa(fio, quais): mudou o estado ou estes numeros."""
        self.a, self.acha, self.avisa, self.porta = a, acha, avisa, porta
        self.vals, self.ligado, self.texto, self.desde = {}, False, "Ligando…", time.monotonic()
        self.olhado = 0.0      # "outro" sem nada em uso so fica ligado enquanto alguem olha
        self._fila, self._trava, self._fim = {}, threading.Lock(), False
        self._pedi = {}      # numero: (valor, quando). Pedidos que ele ainda nao contou se cumpriu
        self._a, self._b = socket.socketpair()
        threading.Thread(target=self._laco, daemon=True).start()

    # -- de fora
    def manda(self, dps):
        with self._trava:
            t = time.monotonic()
            self._fila = {"dps": {**(self._fila.get("dps") or {}), **dps}, "quando": t}
            self._pedi.update({k: (v, t) for k, v in dps.items()})
        self.acorda()

    def agora(self):
        """O estado contando com o que acabou de ser pedido: sem isto, o brilho logo depois de "branco" ainda iria para a cor."""
        with self._trava:
            t = time.monotonic()
            return {**self.vals, **{k: v for k, (v, q) in self._pedi.items() if t - q < VELHO}}

    def acorda(self):
        try:
            self._b.send(b"x")
        except OSError:
            pass

    def fecha(self):
        self._fim = True; self.acorda()

    def precisa(self):
        return self.a["tipo"] not in ("out", "cam") or any(t.get("uso", "nao") != "nao" for t in (self.a.get("teclas") or {}).values()) or time.monotonic() - self.olhado < 60

    # -- por dentro
    def _diz(self, ligado, texto):
        if (ligado, texto) != (self.ligado, self.texto):
            self.ligado, self.texto, self.desde = ligado, texto, time.monotonic()
            self.avisa(self, ())

    def _dorme(self, s):
        if select.select([self._a], [], [], s)[0]:
            self._a.recv(64)

    def _tira(self):
        with self._trava:
            f, self._fila = self._fila, {}
        return f["dps"] if f and time.monotonic() - f["quando"] < VELHO else None

    def _junta(self, r):
        n = {str(k): v for k, v in (r.get("dps") or {}).items()}
        quais = [k for k, v in n.items() if self.vals.get(k) != v]
        self.vals = {**self.vals, **n}
        with self._trava:      # so a confirmacao encerra o pedido: um aviso atrasado ainda traz o valor velho
            self._pedi = {k: p for k, p in self._pedi.items() if k not in n or n[k] != p[0]}
        if quais:
            self.avisa(self, quais)

    def _laco(self):
        espera = 1
        while not self._fim:
            if not self.precisa():
                self._diz(False, "Toque para ver"); self._dorme(30); continue
            v = self.acha()
            if not v:
                self._diz(False, "Fora da rede"); self._dorme(5); continue
            d = None
            try:
                d = tinytuya.Device(self.a["id"], v["ip"], self.a["chave"], version=v["versao"], persist=True, connection_timeout=4, connection_retry_limit=1, connection_retry_delay=1, port=self.porta)
                r = d.status() or {}
                if not r.get("dps"):
                    e = str(r.get("Err", ""))
                    self._diz(False, "A chave não serve. Entre de novo com o QR" if e in ("914", "904", "900") else "Não respondeu"); espera = min(60, espera * 2)
                else:
                    self._junta(r); self._diz(True, "Ligado direto"); espera = 1
                    self._ouve(d)
            except Exception as e:      # rede que some no meio aparece de muitos jeitos
                print("fio", type(e).__name__, flush=True)
            finally:
                if d:
                    d.close()
            if self._fim:
                break
            if self.ligado:
                self._diz(False, "Religando…")
            self._dorme(espera)

    def _ouve(self, d):
        # a resposta ao sinal de vida vem vazia: sem isto a biblioteca espera outra ate o tempo acabar, e os comandos esperam junto
        d.set_retry(False); d.set_socketTimeout(1)
        bateu = ouviu = pediu = time.monotonic(); cam = self.a["tipo"] == "cam"
        while not self._fim and self.precisa() and d.socket:
            c = self._tira()
            if c:
                r = d.set_multiple_values(c, nowait=True)
                if r and "Err" in r:
                    return
            pronto = select.select([d.socket, self._a], [], [], max(.1, min(BATE - (time.monotonic() - bateu), PERGUNTA if cam else BATE)))[0]
            if self._a in pronto:
                self._a.recv(64)
            if d.socket in pronto:
                r = d.receive()
                if r and "Err" in r and str(r["Err"]) != "900":      # 900: resposta que nao e estado
                    return
                ouviu = time.monotonic()
                if r:
                    self._junta(r if "dps" in r else r.get("data") if isinstance(r.get("data"), dict) else {})
            if cam and time.monotonic() - pediu >= PERGUNTA:      # camera nem sempre avisa o que mudou pelo app da Tuya
                d.status(nowait=True); pediu = time.monotonic()
            if time.monotonic() - bateu >= BATE:
                d.heartbeat(nowait=True); bateu = time.monotonic()
            if time.monotonic() - ouviu > MUDO:
                return
