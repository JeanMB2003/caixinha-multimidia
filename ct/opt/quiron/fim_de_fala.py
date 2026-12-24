"""Percebe quando a pessoa comecou e quando parou de falar (hoje quem faz isso e o Home Assistant).
Conta pelo tempo do audio, nao pelo relogio: o programa de voz entrega de uma vez o que foi dito durante a conferencia da palavra."""
import array
import collections
import math

QUADRO = 320                        # 10 ms de 16 kHz, 16 bits, um canal
COMECA, JANELA = 18, 30             # 180 ms de voz dentro de 300 ms = comecou
SILENCIO, ESPERA, MAXIMO = 80, 600, 2000      # 0,8 s calada = acabou; 6 s sem ninguem falar; 20 s no total
CURTA = 120                         # menos de 1,2 s de voz pode ser so o fim do "Hey Quiron"
ANTES = 50                          # guarda 0,5 s de antes do comeco, para nao cortar a primeira silaba


def voz_webrtc():
    from webrtc_noise_gain import AudioProcessor      # ja vem com o programa de voz
    p = AudioProcessor(0, 0)
    return lambda q: p.Process10ms(q).is_speech


def forca(q):
    a = array.array("h", q)
    return math.sqrt(sum(x * x for x in a) / len(a))


class FimDeFala:
    def __init__(self, voz=None):
        self.voz = voz or voz_webrtc()
        self.resto, self.quadros, self.n = b"", [], 0
        self.forcas, self.ult = collections.deque(maxlen=300), collections.deque(maxlen=JANELA)
        self.comecou, self.calada, self.pico, self.ini, self.vozes, self.desde = False, 0, 0.0, 0, 0, 0

    def _tem_voz(self, q):
        f = forca(q)
        self.forcas.append(f)
        fundo = sorted(self.forcas)[len(self.forcas) // 10]      # ventilador, TV baixa: o que nunca some
        # o decimo mais baixo so e fundo depois de ouvir um pouco; no comeco a pessoa pode ja estar falando
        corte = max(60.0, 1.8 * fundo if len(self.forcas) >= 100 else 0, .1 * self.pico)
        v = f > corte and bool(self.voz(q))
        if v:
            self.pico = max(self.pico * .998, f)
        return v

    def ouve(self, pcm):
        """-> "comecou", "acabou", "nada" (ninguem falou) ou None."""
        self.resto += pcm
        diz = None
        while len(self.resto) >= QUADRO:
            q, self.resto = self.resto[:QUADRO], self.resto[QUADRO:]
            self.quadros.append(q); self.n += 1
            v = self._tem_voz(q)
            self.ult.append(v)
            if not self.comecou:
                if sum(self.ult) >= COMECA:
                    self.vozes, self.desde = sum(self.ult), max(0, self.n - JANELA)
                    self.comecou, self.ini, diz = True, max(0, self.n - JANELA - ANTES), "comecou"
                elif self.n >= ESPERA:
                    return "nada"
                continue
            self.vozes += v
            self.calada = 0 if sum(list(self.ult)[-5:]) >= 3 else self.calada + 1      # um estalo sozinho nao conta como fala
            if self.calada >= SILENCIO or self.n - self.ini >= MAXIMO:
                return "acabou"
        return diz

    def curta(self):
        return self.vozes < CURTA

    def continua(self):
        """Esquece o que ouviu e espera outra fala; o que ja aprendeu do ruido fica."""
        self.quadros, self.n, self.comecou, self.calada, self.ini, self.vozes = [], 0, False, 0, 0, 0
        self.ult.clear()

    def audio(self):
        """O que foi dito, sem a espera do comeco. O silencio do fim vai junto: com chiado, a ultima silaba parece silencio."""
        return b"".join(self.quadros[self.ini:])
