"""Tempo de cada palavra da fala: casa a pontuacao do texto com as pausas reais do audio e divide o resto pelo tamanho."""
import os, re, unicodedata, wave
import numpy as np

FORTE, FRACA = re.compile(r"[.!?…]+[\"')]*$"), re.compile(r"[,;:]+[\"')]*$|^[-–—]$")


def limpa(t):
    return " ".join(re.sub(r"[*#`_]+", "", t).split())


def peso(p):
    """Tamanho falado. A voz le os emojis pelo nome ("rosto sorridente..."), entao eles tambem contam."""
    n = 0.0
    for c in p:
        k = unicodedata.category(c)
        if c.isalpha():
            n += 1
        elif c.isdigit():
            n += 4
        elif k in ("So", "Sc") or c == "%":
            n += max(5, 1.1 * sum(x.isalpha() for x in unicodedata.name(c, "")))
    return n + 1.5 if n else 0.0


def estimado(palavras, taxa=.062):
    t, r = .15, []
    for p in palavras:
        r.append(round(t, 3)); t += peso(p) * taxa + (.35 if FORTE.search(p) else .12 if FRACA.search(p) else 0)
    return r


def decodifica(url, tmp):
    import mpv
    m = mpv.MPV(ao="pcm", ao_pcm_file=tmp, audio_samplerate=16000, audio_channels="mono", audio_format="s16", video=False)
    try:
        m.play(url); m.wait_for_playback()
    finally:
        m.terminate()
    try:
        with wave.open(tmp) as w:
            return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32)
    finally:
        os.path.exists(tmp) and os.unlink(tmp)


def pausas(x, q=160):
    e = np.sqrt(np.array([np.mean(x[i:i + q] ** 2) for i in range(0, len(x) - q, q)]) + 1)
    baixo = e < np.percentile(e, 90) * .035
    r, ini = [], None
    for i, b in enumerate(np.append(baixo, False)):
        if b and ini is None:
            ini = i
        elif not b and ini is not None:
            r.append((ini / 100, i / 100)); ini = None
    fim = len(e) / 100
    comeco = r[0][1] if r and r[0][0] < .03 else 0.0
    final = r[-1][0] if r and r[-1][1] > fim - .05 else fim
    return comeco, final, [(a, b) for a, b in r if b - a >= .09 and a > comeco + .05 and b < final - .05]


def tempos(palavras, x):
    ini, fim, ps = pausas(x)
    w = np.array([peso(p) for p in palavras]); cum = np.concatenate([[0], np.cumsum(w)])
    if cum[-1] == 0 or fim <= ini:
        return estimado(palavras)
    sinais = [(i + 1, 1.2 if FORTE.search(p) else .5) for i, p in enumerate(palavras[:-1])
              if (FORTE.search(p) or FRACA.search(p)) and cum[i + 1] < cum[-1]]
    S = [(0, 0.0)] + sinais + [(len(palavras), 0.0)]
    P = [(ini, ini)] + ps + [(fim, fim)]
    voz = np.cumsum([0] + [P[k + 1][0] - P[k][1] for k in range(len(P) - 1)])   # so o tempo falado
    taxa = voz[-1] / cum[-1]
    INF = 1e9; D = np.full((len(S), len(P)), INF); V = {}; D[0, 0] = 0
    for a in range(1, len(S)):
        for b in range(1, len(P)):
            if (a == len(S) - 1) != (b == len(P) - 1):
                continue
            for c in range(a - 1, max(-1, a - 7), -1):
                for d in range(b - 1, max(-1, b - 9), -1):
                    if D[c, d] >= INF:
                        continue
                    esp, real = (cum[S[a][0]] - cum[S[c][0]]) * taxa, voz[b] - voz[d]
                    custo = D[c, d] + abs(real - esp) / (.12 * esp + .15) + sum(S[k][1] for k in range(c + 1, a)) \
                        + sum(min(1.5, (P[k][1] - P[k][0]) * 3) for k in range(d + 1, b))
                    if custo < D[a, b]:
                        D[a, b] = custo; V[a, b] = (c, d)
    a, b = len(S) - 1, len(P) - 1
    anc = []
    if D[a, b] < INF:
        while (a, b) != (0, 0):
            anc.append((a, b)); a, b = V[a, b]
    else:
        anc = [(a, b)]
    anc = [(0, 0)] + anc[::-1]
    r = []
    for (c, d), (a, b) in zip(anc, anc[1:]):
        p0, p1 = S[c][0], S[a][0]; tot = cum[p1] - cum[p0] or 1
        for i in range(p0, p1):
            v = voz[d] + (cum[i] - cum[p0]) / tot * (voz[b] - voz[d])      # tempo falado -> tempo do audio
            k = min(len(P) - 2, max(d, int(np.searchsorted(voz[d:b + 1], v + 1e-6, "right")) - 1 + d))
            r.append(round(float(P[k][1] + v - voz[k]), 3))
    return r
