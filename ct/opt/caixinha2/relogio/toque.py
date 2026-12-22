"""O som do alarme e do temporizador: feito aqui mesmo (sem arquivo de fora), comeca baixo e vai subindo."""
import math
import os
import struct
import subprocess
import threading
import wave

from partes.arquivos import RUN

ARQ = f"{RUN}/alarme.wav"
NOTAS = ((880, 0.0), (1108, .18), (1318, .36), (1760, .54))      # la, do#, mi, la: um acorde subindo


def _faz():
    taxa, dur = 44100, 1.6
    am = [0.0] * int(taxa * dur)
    for f, t0 in NOTAS:
        for i in range(int(t0 * taxa), len(am)):
            t = i / taxa - t0
            am[i] += math.sin(2 * math.pi * f * t) * math.exp(-5 * t) * min(1, t * 200) * .3
    with wave.open(ARQ, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(taxa)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x)) * 32000)) for x in am))


class Toque:
    def __init__(self):
        self._para = None

    def comeca(self):
        self.para()
        fim = self._para = threading.Event()

        def corre():
            if not os.path.exists(ARQ):
                _faz()
            n = 0
            while not fim.is_set():
                v = int(65536 * min(1, .35 + n * .08)); n += 1
                try:
                    p = subprocess.Popen(["paplay", f"--volume={v}", ARQ], stderr=subprocess.DEVNULL)
                except OSError:
                    return
                while p.poll() is None:
                    if fim.wait(.05):
                        p.kill()
                p.wait()
                fim.wait(.5)
        threading.Thread(target=corre, daemon=True).start()

    def para(self):
        if self._para:
            self._para.set()
            self._para = None
