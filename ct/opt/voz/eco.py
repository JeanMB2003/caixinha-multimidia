"""Cancelamento de eco da caixinha: tira do microfone o que a propria caixa esta tocando (voz da Kronos e musica).

Usa o SpeexDSP, que so subtrai o eco e deixa a voz de quem fala inteira. A referencia e o monitor da saida de som.
VOZ_ECO_REF=<nome do monitor> liga; VOZ_GANHO_DB compensa o ganho menor do microfone (para ele nao estourar).
"""
import contextlib, ctypes, logging, os, subprocess, threading, time
import numpy as np

log = logging.getLogger("eco")
QUADRO, FILTRO, TAXA = 256, 4096, 16000


CORTE_FALANDO = float(os.environ.get("VOZ_CORTE_FALANDO", "0.3"))
_fala = {"maior": 0.0, "ativa": False}


@contextlib.contextmanager
def notas_da_fala(palavras, falando, eco):
    """Anota a maior nota da palavra de ativacao durante cada fala e registra no fim (so numeros, nenhum audio)."""
    if _fala["ativa"] and not falando:
        a, d = eco.medida()
        log.info("durante a fala: maior nota %.2f (corte %.2f), eco %d dB -> %d dB", _fala["maior"], CORTE_FALANDO, a, d)
    if falando and not _fala["ativa"]:
        _fala["maior"] = 0.0; eco.medida()
    _fala["ativa"] = falando
    if not falando:
        yield
        return
    originais = []
    for p in palavras:
        m, f = p.model, p.model.process_streaming_prob if hasattr(p.model, "process_streaming_prob") else None
        if f is None:
            continue

        def ouve(x, f=f):
            r = f(x)
            if r is not None and r > _fala["maior"]:
                _fala["maior"] = float(r)
            return r
        m.process_streaming_prob = ouve
        originais.append(m)
    try:
        yield
    finally:
        for m in originais:
            del m.process_streaming_prob


class Cancelador:
    def __init__(self):
        self._l = ctypes.CDLL("libspeexdsp.so.1")
        self._l.speex_echo_state_init.restype = ctypes.c_void_p
        self._e = ctypes.c_void_p(self._l.speex_echo_state_init(QUADRO, FILTRO))
        self._l.speex_echo_ctl(self._e, 24, ctypes.byref(ctypes.c_int(TAXA)))

    def processa(self, mic, ref):
        sai = np.zeros_like(mic)
        for i in range(0, len(mic) - QUADRO + 1, QUADRO):
            a, b, o = mic[i:i + QUADRO].copy(), ref[i:i + QUADRO].copy(), np.zeros(QUADRO, np.int16)
            self._l.speex_echo_cancellation(self._e, *(x.ctypes.data_as(ctypes.c_void_p) for x in (a, b, o)))
            sai[i:i + QUADRO] = o
        return sai


def _i16(x):
    return (np.clip(x, -1, 1) * 32767).astype("<i2")


class Eco:
    """Devolve (audio para o HA, audio sem eco para a palavra de ativacao), os dois em PCM 16 bits.

    O alinhamento entre o que toca e o que o microfone ouve e medido no proprio som (correlacao), uma vez por segundo:
    o filtro so funciona se a referencia vier um pouco ANTES do eco.
    """
    GUARDA, JANELA, ADIANTE = 4 * TAXA, 2 * TAXA, 400

    def __init__(self, bloco):
        self.ganho = 10 ** (float(os.environ.get("VOZ_GANHO_DB", "0")) / 20)
        self.ref = os.environ.get("VOZ_ECO_REF", "")
        self.bloco, self.c = bloco, None
        self.r, self.nr = np.zeros(self.GUARDA, np.int16), 0      # referencia: ultimos 4 s e total recebido
        self.m, self.nm = np.zeros(self.JANELA, np.int16), 0
        self.desl = self.visto = None
        self.chegou = threading.Condition()
        self.e_antes = self.e_depois = 0.0; self.e_n = 0          # medida do eco, para o registro
        if self.ref and bloco % QUADRO == 0:
            try:
                self.c = Cancelador()
                self.fonte = self.ref
                threading.Thread(target=self._grava, daemon=True).start()
                threading.Thread(target=self._segue, daemon=True).start()
                log.info("cancelamento de eco ligado (%s)", self.ref)
            except Exception:
                log.exception("sem cancelamento de eco")

    def _segue(self):
        """Com o som saindo pelo monitor (caixinha_hdmi_*, do monitor_som.py), a referencia e a saida dele."""
        while True:
            try:
                s = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True, timeout=3).stdout.strip()
                nova = s + ".monitor" if s.startswith("caixinha_hdmi_") else self.ref
                if s and nova != self.fonte:
                    self.fonte = nova
                    log.info("referencia do eco: %s", nova)
            except (OSError, subprocess.TimeoutExpired):
                pass
            time.sleep(3)

    def _grava(self):
        import soundcard as sc
        while True:
            try:
                fonte = self.fonte
                m = sc.get_microphone(fonte, include_loopback=True)
                with m.recorder(samplerate=TAXA, channels=1, blocksize=self.bloco) as r:
                    while fonte == self.fonte:
                        b = _i16(r.record(self.bloco).reshape(-1))
                        with self.chegou:
                            self.r = np.concatenate([self.r[len(b):], b]); self.nr += len(b)
                            self.chegou.notify()
            except Exception as e:
                log.warning("referencia do eco: %s", e)
                time.sleep(3)

    def _trecho(self, ini, n):
        """n amostras da referencia a partir da posicao absoluta ini (zeros onde nao ha)."""
        a = ini - (self.nr - self.GUARDA)
        if a < 0 or a + n > self.GUARDA:
            return np.zeros(n, np.int16)
        return self.r[a:a + n]

    def _alinha(self):
        ref = self._trecho(self.nm - self.JANELA + self.desl, self.JANELA).astype(np.float32)
        if ref.std() < 150:
            return
        mic = self.m.astype(np.float32); N = 2 * self.JANELA
        if mic.std() < 30:
            return
        X = np.fft.rfft(mic - mic.mean(), N) * np.conj(np.fft.rfft(ref, N)); f = np.fft.rfftfreq(N, 1 / TAXA)
        X /= np.abs(X) + 1e-6; X[(f < 200) | (f > 6000)] = 0
        c = np.abs(np.fft.irfft(X, N)); k = int(np.argmax(c)); atraso = k - N if k > N // 2 else k
        antes, self.visto = self.visto, atraso if c[k] > 12 * c.mean() else None
        if self.visto is None or antes is None or abs(antes - atraso) > 16 or 40 <= atraso <= 1800:
            return      # so com duas medidas seguidas iguais: fala de gente nao desalinha
        self.visto = None
        self.desl += self.ADIANTE - atraso
        log.info("eco realinhado: estava em %d ms", atraso * 1000 // TAXA)

    def medida(self):
        """dB do eco antes e depois desde a ultima chamada."""
        n = max(1, self.e_n); d = [round(10 * np.log10(x / n / 32768 ** 2 + 1e-9)) for x in (self.e_antes, self.e_depois)]
        self.e_antes = self.e_depois = 0.0; self.e_n = 0
        return d

    def __call__(self, bruto):
        ha = _i16(bruto * self.ganho)
        if self.c is None:
            return ha.tobytes(), ha.tobytes()
        mic, n = _i16(bruto), len(bruto)
        self.m = np.concatenate([self.m[n:], mic]); self.nm += n
        with self.chegou:
            if self.desl is None or self.nm + self.desl < self.nr - self.GUARDA + self.JANELA:
                if self.nr:
                    self.desl = self.nr - self.nm       # ponto de partida: o mais recente dos dois
            if self.desl is None:
                ref = np.zeros(n, np.int16)
            else:
                fim = self.nm + self.desl
                self.chegou.wait_for(lambda: self.nr >= fim, .12)
                if fim - self.nr > TAXA:                # a referencia parou: recomeca
                    self.desl = None
                    ref = np.zeros(n, np.int16)
                else:
                    ref = self._trecho(fim - n, n).copy()
                    if self.nm // TAXA != (self.nm - n) // TAXA:
                        self._alinha()
        limpo = self.c.processa(mic, ref).astype(np.float32)
        a = mic.astype(np.float32); self.e_antes += float(((a - a.mean()) ** 2).mean()); self.e_depois += float((limpo ** 2).mean()); self.e_n += 1
        return ha.tobytes(), _i16(limpo / 32767 * self.ganho).tobytes()
