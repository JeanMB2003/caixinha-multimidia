"""Percebe quando a pessoa comecou e quando parou de falar (hoje quem faz isso e o Home Assistant).
Conta pelo tempo do audio, nao pelo relogio: o programa de voz entrega de uma vez o que foi dito durante a conferencia da palavra."""
import array
import collections
import math

QUADRO = 320                        # 10 ms de 16 kHz, 16 bits, um canal
COMECA, JANELA = 18, 30             # 180 ms de voz dentro de 300 ms = comecou
SILENCIO, ESPERA, MAXIMO = 80, 600, 2000      # 0,8 s calada = acabou; 6 s sem ninguem falar; 20 s no total
PAUSA = 35                          # 0,35 s calada: ja da para ir escrevendo o que foi dito
LONGA = 300                         # depois de 3 s de fala, som bem mais baixo que o da pessoa (TV, conversa ao fundo) conta como silencio
BAIXA = .15
COMPRIDA, MAIS = 400, 50             # quem ja falou 4 s faz pausas maiores entre uma parte e outra: espera mais 0,5 s
TRECHO, CAIU = 200, .34             # o nivel dos ultimos 2 s caiu para menos disto do nivel da pessoa: ela parou, e o que sobra e TV ou conversa ao fundo. Medido com varias vozes: quem termina a frase com 40% da forca nao e cortado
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
        self.nivel = 0.0
        self.espera = ESPERA
        self.mais = 0      # quadros a mais de silencio antes de dizer que acabou
        self.forcas, self.ult = collections.deque(maxlen=300), collections.deque(maxlen=JANELA)
        self.comecou, self.calada, self.pico, self.ini, self.vozes, self.desde = False, 0, 0.0, 0, 0, 0

    def _tem_voz(self, q):
        f = forca(q)
        self.forcas.append(f)
        fundo = sorted(self.forcas)[len(self.forcas) // 10]      # ventilador, TV baixa: o que nunca some
        # o decimo mais baixo so e fundo depois de ouvir um pouco; no comeco a pessoa pode ja estar falando
        corte = max(60.0, 1.8 * fundo if len(self.forcas) >= 100 else 0, (.1 if self.n - self.ini < LONGA or not self.comecou else BAIXA) * self.pico)
        v = f > corte and bool(self.voz(q))
        if v:
            self.pico = max(self.pico * .9995, f)
        return v

    def ouve(self, pcm):
        """-> "comecou", "pausa", "acabou", "nada" (ninguem falou) ou None."""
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
                elif self.n >= self.espera:
                    return "nada"
                continue
            self.vozes += v
            self.calada = 0 if sum(list(self.ult)[-5:]) >= 3 else self.calada + 1      # um estalo sozinho nao conta como fala
            if self.calada >= SILENCIO + self.mais + (MAIS if self.n - self.ini - self.calada > COMPRIDA else 0) or self.n - self.ini >= MAXIMO:
                return "acabou"
            if self.n % 10 == 0 and self.n - self.ini >= TRECHO + ANTES and self._so_fundo():
                return "acabou"
            if self.calada == PAUSA:
                diz = diz or "pausa"
        return diz

    def _so_fundo(self):
        agora = sorted(list(self.forcas)[-TRECHO:])[int(TRECHO * .9)]      # quase o mais alto: um estalo nao conta, e uma pausa curta nao derruba
        self.nivel = max(self.nivel, agora)
        return agora < CAIU * self.nivel

    def curta(self):
        return self.vozes < CURTA

    def continua(self):
        """Esquece o que ouviu e espera outra fala; o que ja aprendeu do ruido fica."""
        self.quadros, self.n, self.comecou, self.calada, self.ini, self.vozes = [], 0, False, 0, 0, 0
        self.nivel = 0.0
        self.ult.clear()

    def audio(self):
        """O que foi dito, sem a espera do comeco. O silencio do fim vai junto: com chiado, a ultima silaba parece silencio."""
        return b"".join(self.quadros[self.ini:])
