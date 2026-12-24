"""Procura no YT Music da caixinha e toca. Usa a busca que ja existe (nucleo/ytmusic); aqui so se escolhe o melhor resultado."""
import math
import re
import sys
import time

from texto import VAZIAS, palavras, parece, plano

FORA = VAZIAS | {"the", "of", "and", "musica", "musicas"}

# pedido de estilo ou clima: o titulo nao costuma ter essas palavras, entao vale a ordem do proprio YouTube
ESTILO = set("samba pagode forro sertanejo rock pop funk mpb bossa jazz blues reggae rap trap eletronica classica gospel axe frevo choro piseiro lofi antigo antiga antigas antigos animada animado calma calmo relaxar dormir treinar festa romantica romantico triste infantil natal".split())


_DE = r"\s+(?:de|do|da|dos|das|com|por|pelo|pela|cantad[ao] (?:por|pelo|pela))\s+(?:(?:o|a|os|as)\s+)?"
_NAO_E = ("episodio", "podcast", "album", "playlist", "artista", "perfil", "ep ")


def _perto(a, b):
    """0 a 1: o quanto duas frases soam iguais, sem ligar para onde o Whisper separou as palavras: "sem arrependimento uma taca" ~ "se arrependimento matasse"."""
    x, y = palavras(a), palavras(b)
    if not x or not y:
        return 0
    inteiro = parece("".join(x), "".join(y))
    q = [w for w in x if w not in FORA] or x
    n = [max((parece(w, z) for z in y), default=0) for w in q]
    cobre = sum(len(w) * (k if k >= .7 else 0) for w, k in zip(q, n)) / sum(map(len, q))
    return max(inteiro, .92 * cobre)


def _titulos(t):
    """O titulo, sem "(Ao Vivo)", e cada pedaco de um "A / B" ou "Fulano - A"."""
    limpo = re.sub(r"\s*[(\[].*?[)\]]", "", t).strip() or t
    return [t, limpo, *(x for x in re.split(r"\s+[/|-]\s+", limpo) if len(x) > 2)]


def cortes(busca):
    """Os jeitos de separar o pedido em (titulo, artista, disse "de"?). O ultimo e tudo titulo."""
    r = [(busca[:m.start()], busca[m.end():], True) for m in re.finditer(_DE, busca, re.I) if m.start() and busca[m.end():].strip()]
    ws = busca.split()
    r += [(" ".join(ws[:-n]), " ".join(ws[-n:]), False) for n in (1, 2, 3) if len(ws) > n]
    return r + [(busca, "", False)]


def _vezes(a):
    """"16 mi de visualizacoes" -> 16000000."""
    m = re.search(r"([\d.,]+)\s*(mil|mi|bi)?\s+(?:de )?visualiza", plano(a.replace("\xa0", " ")))
    return float(m[1].replace(".", "").replace(",", ".")) * {"mil": 1e3, "mi": 1e6, "bi": 1e9}.get(m[2], 1) if m else 0


def nota(busca, it, i):
    """0 a 1 e pouco: titulo pesa mais que artista. Desempata pela mais ouvida e pela ordem do YouTube."""
    dono = it["a"].split(" • ")[0]
    donos = [dono, *re.split(r"\s*(?:,|&| e | com | part\.? | feat\.? )\s*", dono)]
    melhor = 0
    for t, a, disse in cortes(busca):
        nt = max(_perto(t, x) for x in _titulos(it["t"]))
        if not a:
            n = nt
        else:
            na = max(_perto(a, x) for x in donos)
            n = .65 * nt + .35 * na if nt >= .55 else .5 * nt
            if disse and nt >= .9:      # titulo certo, artista irreconhecivel: ainda e a musica
                n = max(n, .78 + .1 * na)
        melhor = max(melhor, n)
    na = max(_perto(busca, x) for x in donos)
    if na >= .8:      # so o nome do artista
        melhor = max(melhor, .9 * na)
    x = palavras(it["t"] + " " + it["a"])
    pediu = palavras(busca)
    menos = sum(k for w, k in (("vivo", .02), ("live", .02), ("cover", .1), ("karaoke", .15), ("instrumental", .1), ("playback", .15), ("remix", .06), ("reagindo", .2), ("react", .2)) if w in x and w not in pediu)
    if plano(it["a"]).startswith(_NAO_E):
        menos += .3
    return melhor - menos + min(.12, .015 * math.log10(1 + _vezes(it["a"]))) + (.05 if it.get("m") else 0) - .004 * i


def segunda(busca, itens):
    """O titulo saiu torto, mas o YouTube achou o certo so com outro artista: devolve "titulo certo + artista falado" para procurar de novo."""
    for t, a, disse in cortes(busca):
        if disse and itens:
            n, it = max(((max(_perto(t, x) for x in _titulos(y["t"])), y) for y in itens), key=lambda x: x[0])
            if n >= .55 and not any(_perto(a, y["a"].split(" • ")[0]) >= .7 and max(_perto(t, x) for x in _titulos(y["t"])) >= .55 for y in itens):
                return f"{_titulos(it['t'])[1]} {a}"
    return ""


def escolhe(busca, itens):
    """-> (melhor, certeza). Sem certeza nao toca sozinho: pergunta."""
    if not itens:
        return None, False
    n, it = max(((nota(busca, x, i), x) for i, x in enumerate(itens)), key=lambda x: x[0])
    if ESTILO & set(palavras(busca)) and n < .9:
        return itens[0], True
    return it, n >= .74


class Fechado(OSError):
    pass


class YTMusic:
    def __init__(self, abre=None, espera=25):
        """abre() pede para a caixinha abrir o app, se ele estiver fechado."""
        if "/opt/multimidia" not in sys.path:
            sys.path.append("/opt/multimidia")
        from nucleo import ytmusic
        self.y, self.abre, self.espera = ytmusic, abre, espera

    def vivo(self):
        import socket
        from urllib.parse import urlsplit
        u = urlsplit(self.y.YTM)
        try:
            socket.create_connection((u.hostname, u.port), 1).close()
            return True
        except OSError:
            return False

    def abre_e_espera(self):
        if self.vivo():
            return
        if not self.abre:
            raise Fechado("o YT Music esta fechado")
        self.abre()
        fim = time.monotonic() + self.espera
        while time.monotonic() < fim:
            time.sleep(.5)
            if self.vivo():
                return time.sleep(1.5)      # a porta responde antes de o tocador estar pronto
        raise Fechado("o YT Music nao abriu")

    def procura(self, busca):
        self.abre_e_espera()
        l = self._busca(busca)
        if ESTILO & set(palavras(busca)):
            return l
        # um nome de artista ouvido errado atrapalha a busca do YouTube: procura tambem so pelo titulo
        for t in dict.fromkeys(t for t, _, disse in cortes(busca) if disse and len(plano(t)) > 5):
            l += [x for x in self._busca(t) if x["id"] not in {y["id"] for y in l}]
        q = segunda(busca, l)
        if q:
            l += [x for x in self._busca(q) if x["id"] not in {y["id"] for y in l}]
        return l

    def _busca(self, q):
        return self.y.ytm_itens(self.y.ytm("POST", "/api/v1/search", {"query": q}), 12)

    def agora(self):
        """-> "Nome, de Fulano", ou "" se nada estiver tocando."""
        if not self.vivo():
            return ""
        s = self.y.ytm("GET", "/api/v1/song") or {}
        return s["title"] + (f", de {s['artist']}" if s.get("artist") else "") if s.get("title") and not s.get("isPaused") else ""

    def toca(self, i):
        self.y.ytm_tocar(i, True)
