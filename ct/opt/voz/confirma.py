"""Segunda checagem da palavra de ativacao, antes de acordar.

Os ultimos 2,5 s vao para o detector do 107 (rapido); se ele nao reconhecer, o Whisper diz se foi mesmo "Kronos".
O "Hey Quiron" vai direto para o Whisper; se ele nao entender nada ou nao responder, so vale um sinal forte do modelo.
No meio da resposta a conferencia tambem vale: sem ela, a propria voz da caixinha soava como a palavra e se interrompia.
Com duas notas fortes o sinal sai na hora (adiantado): o som do microfone fica retido aqui ate a checagem; se ela negar, apaga calado.
Se os dois estiverem fora do ar, vale so a primeira deteccao. O audio nao e gravado, a nao ser que VOZ_GUARDA_DIAS=<dias>
peca para guardar as ativacoes do "Hey Quiron" (em GUARDA, apagadas sozinhas), para melhorar o modelo depois.
"""
import collections, json, logging, os, re, socket, threading, time, unicodedata, wave

try:
    from .encerra import repete_dicas
except ImportError:
    from encerra import repete_dicas

log = logging.getLogger("confirma")
DESCARTE = os.environ.get("VOZ_DESCARTE", "/run/voz/descarte.json")      # a ponte le e mostra por que a tela abriu e fechou
SERVIDOR = os.environ.get("VOZ_CONFIRMA", "127.0.0.1")
FORMATO = {"rate": 16000, "width": 2, "channels": 1}
JANELA = int(2.5 * 32000)
GUARDA, GUARDA_DIAS = "/var/lib/voz/ativacoes", float(os.environ.get("VOZ_GUARDA_DIAS", "0"))
PALAVRA = re.compile(r"\b[ck]r[ao]n(os?|us|oz)\b")
QUIRON = re.compile(r"\b(h?e[iy]|rei|e ai)[\s,.!]*(k[iey]+[rdtl]|qui+r[ou])|\b(he|re)[iy]?k[iy]+r[ou]")
FORTE = .9995            # nas 276 ativacoes de 20 a 23/12/2026: 2 ou mais notas assim em 78 das 87 aceitas e em 11 das 189 barradas, varias delas o proprio nome mal transcrito
TORTO = re.compile(r"\W*(?:[hp]?e[iy]|rei|e ai)\W+(?:[kt]i\w+|ke\w*t\w+|guido)\W*")      # "E ai, Tito", "Rei Guido": so o nome, escrito errado
INVENTA = re.compile(r"obrigad|thank|inscrev|legenda|tchau|video|musica|comandos|palavras")      # o que o Whisper escreve quando nao ha fala clara
NAO_ENTENDEU = re.compile(r"^\W*$|^\W*palavras\b|comandos de voz da caixinha|despausar musica")   # sem fala clara, o Whisper repete a frase de dica


HUB = 10700     # ia-local: um endereco so para ouvir, falar e palavra


def _onde(chave, porta):
    """(servidor, porta) de Ajustes > Conexoes > IA Local. Uma linha com a propria chave no arquivo vale mais."""
    try:
        with open("/etc/multimidia/conexoes.env", encoding="utf8") as f:
            t = f.read()
        m = re.search(rf"^{chave}=\w+://([^/:\s]+):(\d+)", t, re.M)
        if m:
            return m.group(1), int(m.group(2))
        m = re.search(r"^IA_LOCAL=(?:\w+://)?([^/:\s]+)", t, re.M)
        if m:
            return m.group(1), HUB
    except OSError:
        pass
    return SERVIDOR, porta


def _limpa(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def e_kronos(texto):
    return bool(PALAVRA.search(_limpa(texto)))


def e_quiron(texto):
    t = _limpa(texto)
    return True if QUIRON.search(t) else None if NAO_ENTENDEU.search(t) or repete_dicas(texto) else False     # None: em duvida


def decide(texto, notas):
    """Junta o que o Whisper escreveu com a certeza do detector. None: em duvida."""
    r, t = e_quiron(texto), _limpa(texto)
    fortes = sum(n >= FORTE for n in notas)
    if r is not True and fortes >= 5 and not INVENTA.search(re.sub(r"\b(musicas?|palavras)\b", "", t) if r is None else t):
        return True      # em 271 ativacoes, tanta certeza assim so apareceu em chamado de verdade: havia gente falando por cima do nome
    if r is False and (fortes >= 4 or fortes == 3 and len(notas) >= 5) and len(re.findall(r"\w+", t)) <= 3 and not INVENTA.search(t):
        return True      # "Ei, Guido!", "Rikirum": o detector tem certeza e so o nome foi dito
    if r is False and len(notas) >= 3 and TORTO.fullmatch(t):
        return True
    return r


def _pergunta(porta, inicio, dados, pcm, prazo):
    onde = _onde({10400: "IA_PALAVRA", 10300: "IA_WHISPER"}.get(porta, "?"), porta)
    if onde[1] == HUB and inicio == "transcribe":     # sem o filtro de voz: aqui so interessa a palavra
        dados = {**dados, "name": "direto"}
    with socket.create_connection(onde, 1) as s:
        s.settimeout(prazo); f = s.makefile("rb")
        for tipo, d, p in ((inicio, dados, b""), ("audio-start", FORMATO, b""), ("audio-chunk", FORMATO, pcm), ("audio-stop", {}, b"")):
            b = json.dumps(d).encode()
            s.sendall(json.dumps({"type": tipo, "version": "1.5.4", "data_length": len(b), "payload_length": len(p)}).encode() + b"\n" + b + p)
        while True:
            h = json.loads(f.readline()); d = h.get("data") or {}
            if h.get("data_length"):
                d.update(json.loads(f.read(h["data_length"])))
            if h.get("payload_length"):
                f.read(h["payload_length"])
            if h["type"] in ("detection", "not-detected", "transcript"):
                return h["type"], d


def _guarda(pcm, dados):
    """Salva o trecho da ativacao com a nota e a decisao, e apaga o que passou do prazo. Nunca atrapalha a conversa."""
    try:
        os.makedirs(GUARDA, 0o700, exist_ok=True)
        velho = time.time() - GUARDA_DIAS * 86400
        for a in os.scandir(GUARDA):
            if a.stat().st_mtime < velho:
                os.unlink(a.path)
        nome = os.path.join(GUARDA, time.strftime("%Y%m%d-%H%M%S-") + ("acordou" if dados["acordou"] else "barrada"))
        with wave.open(nome + ".wav", "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(pcm)
        with open(nome + ".json", "w", encoding="utf8") as f:
            json.dump(dados, f, ensure_ascii=False)
    except OSError as e:
        log.warning("nao guardou a ativacao: %s", e)


class Confirma:
    def __init__(self):
        self.som, self.tam = collections.deque(), 0
        self.espera = None      # (palavra, deteccao) em conferencia
        self.rabo = []          # o que veio logo depois da deteccao, para guardar a palavra inteira
        self.depois, self.veredito = [], None
        self.notas, self.desde, self.dado, self.falando = [], 0.0, 0.0, False
        self.adiantado = False      # ja deu o sinal, falta a checagem: quem chama nao entrega som e continua procurando a palavra

    def ouve(self, limpo, a, b):
        """Guarda os ultimos segundos e, durante a conferencia, o que a pessoa continuou falando."""
        self.som.append(limpo); self.tam += len(limpo)
        while self.tam - len(self.som[0]) >= JANELA:
            self.tam -= len(self.som.popleft())
        if self.espera:
            self.depois.append((a, b)); self.rabo.append(limpo)
            if time.monotonic() - self.desde > 8 or (self.veredito is not None and time.monotonic() - self.dado > 1):
                if self.adiantado:
                    self.veredito, self.dado = False, time.monotonic()
                else:
                    self.espera, self.depois, self.veredito = None, [], None      # passou da hora: nao acorda atrasado

    def pede(self, palavra, deteccao, falando=False):
        nota = getattr(deteccao, "score", 0) or 0
        if self.espera:
            if self.espera[0] is palavra:
                self.notas.append(nota)
            return
        self.notas, self.desde, self.falando, self.rabo = [nota], time.monotonic(), falando, []
        self.espera, self.depois, self.veredito = (palavra, deteccao), [], None
        nome = getattr(deteccao, "wake_word_id", "Kronos")
        nome = "quiron" if "quiron" in _limpa(nome) else nome
        if nome != "quiron" and "kronos" not in nome.lower():    # a segunda checagem so conhece essas duas: as outras acordam direto
            log.info("ativacao sem segunda checagem (%s, nota %.2f)", nome, getattr(deteccao, "score", 0) or 0)
            self.veredito, self.dado = True, time.monotonic()
            return
        threading.Thread(target=self._confere, args=(b"".join(self.som), getattr(deteccao, "score", 0), nome == "quiron"), daemon=True).start()

    def _confere(self, pcm, nota, quiron=False):
        t, ok, quem, texto, rabo = time.time(), None, "ninguem respondeu", None, self.rabo
        try:
            if not quiron and _pergunta(10400, "detect", {"names": ["kronos"]}, bytes(32000) + pcm + bytes(8000), 1)[0] == "detection":
                ok, quem = True, "detector"
        except (OSError, ValueError) as e:
            log.warning("detector: %s", e)
        if ok is None:
            try:
                texto = _pergunta(10300, "transcribe", {"language": "pt"}, pcm, 3)[1].get("text", "")
                ok, quem = decide(texto, self.notas) if quiron else e_kronos(texto), "whisper"
            except (OSError, ValueError) as e:
                log.warning("whisper: %s", e)
        if ok is None and (quiron or self.falando):
            time.sleep(max(0, t + .7 - time.time()))       # espera o resto da palavra passar pelo modelo
            ok = len(self.notas) >= 3 and max(self.notas) >= (.995 if quiron else .85); quem += ", em duvida"
        ok = True if ok is None else ok
        log.info("ativacao %s%s (%s, nota %.2f, maior %.3f em %d, %.2f s)", "confirmada" if ok else "descartada",
                 " durante a fala" if self.falando else "", quem, nota or 0, max(self.notas), len(self.notas), time.time() - t)
        notas, falando = list(self.notas), self.falando
        self.dado, self.veredito = time.monotonic(), ok
        if quiron and GUARDA_DIAS > 0:
            _guarda(pcm + b"".join(list(rabo)), {"acordou": ok, "whisper": texto, "quem": quem, "notas": [round(float(n), 4) for n in notas],
                                                 "na_fala": falando, "quando": time.strftime("%Y-%m-%d %H:%M:%S")})

    def resolve(self, pipeline):
        """Chamado a cada bloco de audio: acorda se a palavra foi confirmada e entrega o que foi dito no meio-tempo."""
        if not self.espera:
            return
        if self.veredito is None:
            if not (self.adiantado or self.falando or pipeline.active) and hasattr(pipeline, "desiste") and sum(n >= FORTE for n in self.notas) >= 2:
                self.adiantado = True
                log.info("sinal adiantado (%.2f s depois da primeira nota)", time.monotonic() - self.desde)
                pipeline.wakeup(*self.espera)
            return
        (palavra, deteccao), ok, resto = self.espera, self.veredito, self.depois
        self.espera, self.depois, self.veredito = None, [], None
        if self.adiantado:
            self.adiantado = False
            if pipeline.active and not ok:
                try:
                    with open(DESCARTE, "w") as f:
                        json.dump({"em": time.time()}, f)
                except OSError:
                    pass
                pipeline.desiste()
            elif pipeline.active:
                for a, b in resto:
                    pipeline.handle_audio(a, b)
            return
        if ok and pipeline.falando:
            pipeline.interrompe()
        elif pipeline.active:
            ok = False
        if ok:
            pipeline.wakeup(palavra, deteccao)
            for a, b in resto:
                pipeline.handle_audio(a, b)
