"""
Ajustes > Microfone e Ajustes > Voz: tudo do Kronos num lugar so. As paginas vivem dentro de ajustes_ui.Ajustes, entao
valem na tela cheia e no painel flutuante.

Quem faz o que:
 - volume, ganho automatico, ruido, palavra, sensibilidade, mudo: entidades da "Caixinha Voz" no Home Assistant
 - qual entrada e o reforco da placa: amixer (guardado em VOZ; o servico do som reaplica com caixinha-mic-aplica)
 - voz da resposta: assistente do HA, so com token de administrador (/etc/multimidia/ha-admin.env, HA_TOKEN=...)
 - pessoas: filtro de voz no ia-local (endereco em Conexoes), com a chave de /etc/multimidia/filtro-voz.chave
"""
import array
import io
import json
import math
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import wave

from gi.repository import GLib, Gtk

import ajustes_ui as A
import conexoes_ui
import rapida_ui

VOZ = "/var/lib/multimidia/voz.json"
APLICA = "/usr/local/bin/caixinha-mic-aplica"
CHAVE = "/etc/multimidia/filtro-voz.chave"
ADMIN = "/etc/multimidia/ha-admin.env"
FONTE = "caixinha_mic"
E = {"volume": "number.caixinha_voz_mic_volume", "agc": "number.caixinha_voz_mic_auto_gain",
     "ruido": "select.caixinha_voz_mic_noise_suppression", "mudo": "switch.caixinha_voz_mute",
     "palavra1": "select.caixinha_voz_wake_word", "palavra2": "select.caixinha_voz_wake_word_2",
     "sens1": "number.caixinha_voz_wake_word_1_sensitivity", "fim": "select.caixinha_voz_deteccao_de_fim_de_fala",
     "pensa": "switch.caixinha_voz_thinking_sound", "tocador": "media_player.caixinha_voz_media_player"}
NADA = "no_wake_word"
ENTRADAS = [("traseiro", "Microfone principal", "Atrás do computador, entrada rosa"),
            ("frontal", "Microfone da frente", "Na frente do gabinete")]
FRASES = [
    "Kronos, acende a luz da garagem, por favor.", "Que horas são agora e que dia é hoje?",
    "Aumenta um pouco o volume da música da sala.", "Kronos, como vai ficar o tempo amanhã de manhã?",
    "Apaga todas as luzes da casa, eu vou dormir.", "Toca aquela música que eu ouvi ontem à noite.",
    "Me avisa quando alguém chegar no portão.", "Kronos, coloca um timer de quinze minutos.",
    "Abaixa o som que o telefone está tocando.", "Quem foi que passou na frente da câmera?",
    "Liga o ventilador do quarto no mínimo.", "Kronos, pausa a música e depois continua.",
    "Qual é a temperatura lá fora neste momento?", "Deixa a luz da cozinha mais fraca, por favor.",
    "Me acorda amanhã às sete e meia da manhã.", "Kronos, conta uma curiosidade bem interessante.",
    "Fecha o portão e confere se ficou trancado.", "Pula essa música e coloca a próxima da lista.",
    "Está muito quente aqui, liga o ar da sala.", "Kronos, o que você consegue fazer aqui em casa?",
    "Desliga a televisão daqui a meia hora.", "Mostra a câmera da garagem na tela grande.",
    "Quanto é dezoito vezes vinte e quatro?", "Kronos, coloca arroz e café na lista de compras.",
    "Acende só o abajur, sem a luz do teto.", "Tem alguma notificação nova para mim hoje?",
    "Aquele barulho lá fora foi o cachorro?", "Kronos, deixa a casa pronta para ver um filme.",
    "Boa noite, pode desligar tudo e trancar a porta.", "Muito obrigado, era só isso por enquanto."]
MOTIVO = {"baixo": "Ficou baixo demais. Chegue um pouco mais perto e repita",
          "estourou": "O som estourou. Afaste um pouco e repita", "curto": "Gravou pouco. Repita a frase",
          "poucas": "Faltam frases para cadastrar", "negado": "O ia-local recusou a caixinha"}

CSS = """
.vz-grande { font-size: 25px; font-weight: 600; color: white; }
button.vz-mic { min-width: 120px; min-height: 120px; border-radius: 999px; border: none; box-shadow: none;
                background: alpha(white, 0.12); color: white; }
button.vz-mic .icone { font-size: 52px; }
button.vz-mic.grava { background: #d6453d; }
.vz-pg .aj-linha { border-bottom: 1px solid alpha(white, 0.07); }
.vz-pg .aj-linha.com-controle { border-bottom: none; }
.vz-pg .aj-grupo > :last-child { border-bottom: none; }
scale.rp-escala trough, scale.rp-escala highlight { border: none; outline: none; box-shadow: none; }
progressbar.vz-barra trough { min-height: 8px; border-radius: 999px; background: alpha(white, 0.18); border: none; }
progressbar.vz-barra progress { min-height: 8px; border-radius: 999px; background: #6CCBFF; border: none; }
"""


def _le():
    try:
        d = json.load(open(VOZ))
    except (OSError, ValueError):
        d = {}
    return {"fonte": "traseiro", "boost": 1, "palavra": "Kronos", **d}


def _poe(**k):
    d = {**_le(), **k}
    try:
        with open(VOZ + ".tmp", "w") as f:
            json.dump(d, f, ensure_ascii=False)
        os.replace(VOZ + ".tmp", VOZ)
    except OSError as e:
        print("voz:", e, flush=True)


def _fundo(f, fim=None):
    """Roda f fora da tela; fim(resultado ou a excecao) volta na tela."""
    def r():
        try:
            x = f()
        except Exception as e:
            x = e
        if fim:
            GLib.idle_add(lambda: (fim(x), False)[1])
    threading.Thread(target=r, daemon=True).start()


def _filtro(rota, corpo=None, **q):
    """Pedido ao cadastro no ia-local; ValueError com o motivo quando ele recusa."""
    base = conexoes_ui.ia_endereco("IA_CADASTRO").rstrip("/")
    u = base + rota + ("?" + urllib.parse.urlencode(q) if q else "")
    if corpo is not None and not isinstance(corpo, bytes):
        corpo = json.dumps(corpo).encode()
    r = urllib.request.Request(u, data=corpo, headers={"X-Chave": open(CHAVE).read().strip()})
    try:
        with urllib.request.urlopen(r, timeout=40) as f:
            return json.load(f)
    except urllib.error.HTTPError as e:
        try:
            m = json.load(e).get("erro", "")
        except ValueError:
            m = ""
        raise ValueError(m or f"erro {e.code}") from None


def _ganho_digital():
    """O assistente soma VOZ_GANHO_DB antes de mandar para o HA: o medidor mostra o que chega la."""
    try:
        m = re.search(r"VOZ_GANHO_DB=([0-9.]+)", open("/etc/systemd/system/voz-assistente.service").read())
        return 10 ** (float(m.group(1)) / 20)
    except (OSError, AttributeError, ValueError):
        return 1.0


def _parec():
    return subprocess.Popen(["parec", "-d", FONTE, "--format=s16le", "--rate=16000", "--channels=1",
                             "--latency-msec=60"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def grava(seg, para=None):
    """PCM de ate seg segundos do microfone; para() = True corta antes."""
    p = _parec()
    b, t0 = b"", time.time()
    try:
        while len(b) < seg * 32000 and time.time() - t0 < seg + 4 and not (para and para()):
            x = p.stdout.read(1600)
            if not x:
                break
            b += x
    finally:
        p.kill()
        p.wait()
    return b[:len(b) // 2 * 2]


def _wav(pcm):
    s = io.BytesIO()
    with wave.open(s, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(pcm)
    return s.getvalue()


def _amplia(pcm, g):
    return array.array("h", (max(-32768, min(32767, int(v * g))) for v in array.array("h", pcm))).tobytes()


class Medidor(Gtk.DrawingArea):
    """24 blocos, de -48 dB a 0 dB: verde, amarelo perto do fim, vermelho estourando."""

    def __init__(self):
        super().__init__(hexpand=True, content_height=26)
        self.n = 0
        self.set_draw_func(self._desenha)

    def poe(self, n):
        if n != self.n:
            self.n = n
            self.queue_draw()

    def _desenha(self, _a, cr, w, h, *_):
        lg = (w - 23 * 5) / 24
        if lg < 8:
            return
        for i in range(24):
            c = ((.365, .792, .647) if i < 19 else (.937, .624, .153) if i < 22 else (.886, .294, .290)) \
                if i < self.n else None
            cr.set_source_rgba(*(c or (1, 1, 1)), 1 if c else .12)
            x = i * (lg + 5)
            for k, (cx, cy) in enumerate(((x + lg - 4, 4), (x + lg - 4, h - 4), (x + 4, h - 4), (x + 4, 4))):
                cr.arc(cx, cy, 4, math.pi / 2 * (k - 1), math.pi / 2 * k)
            cr.close_path()
            cr.fill()


class Voz:
    ESCUTA = ("microfone", "voz", "voz_grava")  # paginas com o medidor

    def __init__(self, aj):
        self.aj, self.c = aj, aj.c
        A.tema.provedor(CSS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 4)
        self.sinc, self.medidores, self.ctl = False, [], []
        self.nivel, self.ouvindo, self._temp = 0, False, {}
        self._mexido = 0.0           # ate quando nao atualizar os controles (a pessoa acabou de mexer)
        self.vozes, self.voz_atual, self.motor, self.filtro_ligado = None, None, None, None
        self._pediu_vozes = False
        self.ganho = _ganho_digital()
        self._vol, self._para, self._testando, self._cad = 1.0, False, False, None
        for f in ("microfone", "voz", "palavra", "pessoas", "novo", "grava"):
            getattr(self, "_p_" + f)()
        self.cx_p1 = self._pag("voz_palavra1", "Palavra de ativação")
        self.cx_p2 = self._pag("voz_palavra2", "Segunda palavra")
        self.cx_modelo = self._pag("voz_modelo", "Modelo da IA")
        for nome, f in (("microfone", self.mostra), ("voz", self.mostra), ("voz_palavra", self._abre_palavra),
                        ("voz_palavra1", lambda: self._lista_palavras(1)),
                        ("voz_palavra2", lambda: self._lista_palavras(2)),
                        ("voz_modelo", self._abre_modelo), ("voz_pessoas", self._abre_pessoas), ("voz_novo", lambda: self.e_pessoa.grab_focus())):
            setattr(aj, "_mostra_" + nome, f)
        GLib.timeout_add(70, self._tique)
        GLib.timeout_add(1000, self._segundo)
        GLib.timeout_add_seconds(8, self._sobrou_mudo)

    # ---------------------------------------------------------------- Home Assistant
    @property
    def ha(self):
        return getattr(getattr(self.c, "casa", None), "ha", None)

    def _ent(self, k):
        return (self.ha.estados.get(E[k]) if self.ha else None) or {}

    def st(self, k):
        s = self._ent(k).get("state")
        return None if s in (None, "unavailable", "unknown") else s

    def num(self, k, padrao=0.0):
        try:
            return float(self.st(k))
        except (TypeError, ValueError):
            return padrao

    def opcoes(self, k):
        return (self._ent(k).get("attributes") or {}).get("options") or []

    def manda(self, k, valor):
        """Muda a entidade no HA. Devolve False se nao deu (ou se e so a tela se atualizando)."""
        if self.sinc:
            return False
        if not self.ha or not self.ha.ok or self.st(k) is None:
            self.c._aviso("Sem conexão com a voz no Home Assistant", 4, "cloud_off")
            self._mexido = 0
            return False
        dom = E[k].split(".")[0]
        if dom == "number":
            self.ha.servico("number/set_value", {"entity_id": E[k], "value": valor})
        elif dom == "select":
            self.ha.servico("select/select_option", {"entity_id": E[k], "option": valor})
        else:
            self.ha.servico(f"{dom}/turn_{'on' if valor else 'off'}", {"entity_id": E[k]})
        self.ha.otimista(E[k], state=("on" if valor else "off") if dom == "switch" else str(valor))
        self._mexido = time.time() + 1.5
        return True

    def _depois(self, chave, ms, f):
        """So o ultimo valor do controle deslizante vai para o HA."""
        t = self._temp.pop(chave, None)
        if t:
            GLib.source_remove(t)

        def vai():
            self._temp.pop(chave, None)
            f()
            return False
        self._temp[chave] = GLib.timeout_add(ms, vai)

    # ---------------------------------------------------------------- pecas
    def _pag(self, nome, titulo):
        p = self.aj._pagina(nome, titulo)
        p.add_css_class("vz-pg")  # risco entre todas as opcoes, inclusive as que abrem outra pagina
        return p

    def _escala(self, g, nome, sub, mn, mx, k, cb):
        A.linha(g, nome, sub)
        cx = A._margem(Gtk.Box(spacing=12))
        s = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, mn, mx, 1)
        s.set_hexpand(True)
        s.set_draw_value(False)
        s.add_css_class("rp-escala")
        v = A.rotulo("", "aj-hora", xalign=1)

        def mexeu(w):
            v.set_text(f"{round(w.get_value())}%")
            if not self.sinc:
                self._mexido = time.time() + 2
                self._depois(k, 250, lambda: cb(round(w.get_value())))
        s.connect("value-changed", mexeu)
        cx.append(s)
        cx.append(v)
        g.append(cx)
        return s

    def _chips(self, g, nome, sub, ops, cb):
        A.linha(g, nome, sub)
        ch = A.chips(ops, None, cb)
        g.append(A._margem(ch))
        return ch

    def _medidor(self, p):
        p.append(A.rotulo("Nível agora", "aj-lbl", xalign=0))
        g = A.grupo(p)
        cx = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        cx.add_css_class("aj-linha")
        m = Medidor()
        self.medidores.append(m)
        cx.append(m)
        r = Gtk.Box(homogeneous=True)
        for t, x in (("baixo", 0), ("bom", .5), ("estourando", 1)):
            r.append(A.rotulo(t, "cx-sub", xalign=x))
        cx.append(r)
        g.append(cx)

    def _controles(self, p):
        """Os mesmos controles em Microfone e em Voz: mexeu num, o outro acompanha."""
        self._medidor(p)
        p.append(A.rotulo("Volume e sensibilidade", "aj-lbl", xalign=0))
        g = A.grupo(p)
        d = {"vol": self._escala(g, "Volume do microfone", "", 10, 100, "volume", lambda v: self.manda("volume", v))}
        d["boost"] = self._chips(g, "Sensibilidade do microfone", "+20 ou mais: a voz da caixa pode estourar",
                                 [(0, "0 dB"), (1, "+10 dB"), (2, "+20 dB"), (3, "+30 dB")], self._boost)
        d["agc"] = self._chips(g, "Ganho automático", "Aumenta sozinho quando a voz chega baixa",
                               [(0, "Desligado"), (8, "Leve"), (16, "Médio"), (31, "Forte")],
                               lambda v: self.manda("agc", v))
        d["ruido"] = self._chips(g, "Redução de ruído", "Ventilador e chiado",
                                 [("Off", "Desl."), ("Low", "Leve"), ("Medium", "Média"), ("High", "Alta"),
                                  ("Max", "Máx.")], lambda v: self.manda("ruido", v))
        g = A.grupo(p)
        _w, d["teste"] = A.linha(g, "Testar microfone", "Grava 5 segundos e toca de volta", "play_arrow", "#378ADD",
                                 self._testa, seta=False)
        self.ctl.append(d)

    # ---------------------------------------------------------------- paginas
    def _p_microfone(self):
        p = self._pag("microfone", "Microfone")
        g = A.grupo(p)
        self.sw_mic = A.chave(True, lambda v: self.manda("mudo", not v))
        A.linha(g, "Microfone ligado", "Desligado, nada escuta", "mic", "#1d9e75", extra=[self.sw_mic])
        p.append(A.rotulo("Qual microfone usar", "aj-lbl", xalign=0))
        self.cx_fontes = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        p.append(self.cx_fontes)
        self._fontes_k = None
        self._controles(p)

    def _p_voz(self):
        p = self._pag("voz", "Voz")
        g = A.grupo(p)
        self.sw_nome = A.chave(True, self._nome_liga)
        A.linha(g, "Chamar pelo nome", "Desligado, o nome não acorda ele", "graphic_eq", "#D85A30",
                extra=[self.sw_nome])
        g = A.grupo(p)
        _w, self.r_palavra = A.linha(g, "Palavra e voz", "", "smart_toy", "#7F77DD",
                                     lambda: self.aj.vai("voz_palavra"))
        _w, self.r_modelo = A.linha(g, "Modelo da IA", "Quem pensa a resposta", "memory", "#534AB7",
                                    lambda: self.aj.vai("voz_modelo"))
        A.linha(g, "Pessoas", "Separar a voz do fundo · cadastrar", "person", "#0F6E56",
                lambda: self.aj.vai("voz_pessoas"))
        _w, self.r_mic = A.linha(g, "Microfone", "", "mic", "#1d9e75", lambda: self.aj.vai("microfone"))
        self._controles(p)

    def _p_palavra(self):
        p = self._pag("voz_palavra", "Palavra e voz")
        p.append(A.rotulo("Palavra de ativação", "aj-lbl", xalign=0))
        g = A.grupo(p)
        _w, self.r_p1 = A.linha(g, "Palavra", "", "graphic_eq", "#D85A30", lambda: self.aj.vai("voz_palavra1"))
        self.s_sens = self._escala(g, "Exigência", "Mais alta: só acorda com o nome bem falado", 10, 99, "sens1",
                                   lambda v: self.manda("sens1", v / 100))
        _w, self.r_p2 = A.linha(g, "Segunda palavra", "", "add", "#5F5E5A", lambda: self.aj.vai("voz_palavra2"))
        p.append(A.rotulo("Voz da resposta", "aj-lbl", xalign=0))
        self.cx_vozes = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        p.append(self.cx_vozes)
        g = A.grupo(p)
        A.linha(g, "Ouvir a voz", "“Pronto, a luz da garagem está acesa.”", "volume_up", "#378ADD", self._ouve,
                seta=False)
        p.append(A.rotulo("Conversa", "aj-lbl", xalign=0))
        g = A.grupo(p)
        self.ch_fim = self._chips(g, "Quando parar de ouvir", "Depois que você termina de falar",
                                  [("aggressive", "Rápido"), ("default", "Normal"), ("relaxed", "Com calma")],
                                  lambda v: self.manda("fim", v))
        self.sw_pensa = A.chave(False, lambda v: self.manda("pensa", v))
        A.linha(g, "Som enquanto pensa", "", "schedule", "#BA7517", extra=[self.sw_pensa])

    def _p_pessoas(self):
        p = self._pag("voz_pessoas", "Pessoas")
        g = A.grupo(p)
        self.sw_sep = A.chave(True, lambda v: self._opcao(separar=v))
        self.sw_blo = A.chave(False, lambda v: self._opcao(bloquear=v))
        A.linha(g, "Separar a voz do fundo", "Deixa de fora a TV antes ou depois de você", "shield", "#1d9e75",
                extra=[self.sw_sep])
        A.linha(g, "Bloquear desconhecidos", "Desligado: todo mundo pode falar", "block", "#5F5E5A",
                extra=[self.sw_blo])
        self.l_filtro = A.rotulo("Ainda não está em uso: falta escolher o filtro de voz no assistente do "
                                 "Home Assistant.", "cx-sub", xalign=0, wrap=True, margin_start=6, margin_end=6)
        self.l_filtro.set_visible(False)
        p.append(self.l_filtro)
        p.append(A.rotulo("Pessoas cadastradas", "aj-lbl", xalign=0))
        self.cx_pessoas = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        p.append(self.cx_pessoas)
        g = A.grupo(p)
        A.linha(g, "Cadastrar pessoa", f"{len(FRASES)} frases curtas, uns 5 minutos", "person_add", "#2f6fe4",
                lambda: (self.e_pessoa.set_text(""), self.aj.vai("voz_novo")))
        p.append(A.rotulo("As gravações ficam só no servidor da casa e são apagadas quando você descadastra a pessoa.",
                          "cx-sub", xalign=0, wrap=True, margin_start=6, margin_end=6))

    def _p_novo(self):
        p = self._pag("voz_novo", "Cadastrar pessoa")
        p.append(A.rotulo("Quem vai gravar? A própria pessoa fala as frases, no lugar onde costuma chamar o Kronos. "
                          "Durante a gravação ele não responde.", "cx-sub", xalign=0, wrap=True, margin_start=6))
        cx = Gtk.Box(margin_start=6, margin_end=6)
        cx.add_css_class("casa-campo")
        self.e_pessoa = Gtk.Entry(hexpand=True, max_length=30, placeholder_text="Nome da pessoa")
        self.e_pessoa.connect("activate", lambda *_: self._comeca(self.e_pessoa.get_text()))
        cx.append(self.e_pessoa)
        p.append(cx)
        b = Gtk.Button(label="Começar", halign=Gtk.Align.END, margin_end=6)
        b.add_css_class("botao")
        b.add_css_class("azul")
        b.connect("clicked", lambda *_: self._comeca(self.e_pessoa.get_text()))
        p.append(b)

    def _p_grava(self):
        p = self._pag("voz_grava", "Gravar a voz")
        p.set_spacing(16)
        self.l_conta = A.rotulo("", "cx-sub")
        self.pb = Gtk.ProgressBar()
        self.pb.add_css_class("vz-barra")
        self.l_frase = A.rotulo("", "vz-grande", wrap=True, justify=Gtk.Justification.CENTER, height_request=100)
        self.b_mic = Gtk.Button(halign=Gtk.Align.CENTER)
        self.b_mic.add_css_class("vz-mic")
        self.b_mic.set_child(rapida_ui.icone("mic"))
        self.b_mic.connect("clicked", lambda *_: self._grava_ou_para())
        self.l_dica = A.rotulo("", "cx-sub", wrap=True, justify=Gtk.Justification.CENTER)
        m = Medidor()
        self.medidores.append(m)
        bts = Gtk.Box(spacing=12, homogeneous=True)
        self.b_rep, self.b_prox = Gtk.Button(label="Repetir"), Gtk.Button(label="Próxima")
        self.b_rep.connect("clicked", lambda *_: self._frase(self._cad["n"]) if self._cad else None)
        self.b_prox.connect("clicked", lambda *_: self._proxima())
        for b in (self.b_rep, self.b_prox):
            b.add_css_class("botao")
            bts.append(b)
        self.b_prox.add_css_class("azul")
        for w in (self.l_conta, self.pb, self.l_frase, self.b_mic, self.l_dica, m, bts):
            p.append(w)

    # ---------------------------------------------------------------- mostrar
    def resumo_mic(self):
        f = _le()["fonte"]
        return next((x[1] for x in ENTRADAS if x[0] == f), "") + (" · desligado" if self.st("mudo") == "on" else "")

    def resumo_voz(self):
        p = self.st("palavra1")
        return "Sem conexão com o Home Assistant" if p is None else "Chamar pelo nome desligado" if p == NADA \
            else f"Atende por “{p}”"

    def mostra(self):
        self.sinc = True
        try:
            self._fontes()
            d = _le()
            agc = self.num("agc")
            for c in self.ctl:
                c["vol"].set_value(self.num("volume", 100))
                c["boost"].marca(d["boost"])
                c["agc"].marca(min((0, 8, 16, 31), key=lambda x: abs(x - agc)))
                c["ruido"].marca(self.st("ruido"))
            self.sw_mic.set_active(self.st("mudo") != "on")
            self.sw_nome.set_active(any(self.st(k) not in (None, NADA) for k in ("palavra1", "palavra2")))
            A.resumo(self.r_mic, self.resumo_mic())
            v = self.voz_atual
            A.resumo(self.r_palavra, self.resumo_voz() + (f" · voz {self._nome_voz(v)}" if v else ""))
        finally:
            self.sinc = False

    @staticmethod
    def _plugado(nome):
        try:
            r = subprocess.run(["amixer", "-c", "3", "cget", f"iface=CARD,name={nome}"], capture_output=True,
                               text=True, timeout=2).stdout
            return "values=on" in r.split(": ")[-1]
        except (OSError, subprocess.SubprocessError):
            return True

    def _fontes(self):
        atual = _le()["fonte"]
        tem = {"traseiro": self._plugado("Rear Mic Jack"), "frontal": self._plugado("Front Mic Jack")}
        k = (atual, tem["traseiro"], tem["frontal"])
        if k == self._fontes_k:
            return
        self._fontes_k = k
        rapida_ui.M.limpa(self.cx_fontes)
        ops = [(i, n, s if tem[i] else "Nada conectado", not tem[i] and i != atual, "em uso" if i == atual else None)
               for i, n, s in ENTRADAS]
        ops.append(("bt", "Microfone Bluetooth", "Ainda não disponível nesta caixinha", True, None))
        A.grupo_radios(self.cx_fontes, ops, atual, self._troca_fonte)

    def _aplica(self):
        _fundo(lambda: subprocess.run([APLICA], timeout=5, check=True),
               lambda r: self.c._aviso("Não consegui mudar o microfone", 4, "mic_off")
               if isinstance(r, Exception) else None)

    def _troca_fonte(self, v):
        _poe(fonte=v)
        self._aplica()
        GLib.idle_add(lambda: (self.mostra(), False)[1])

    def _boost(self, v):
        _poe(boost=v)
        self._aplica()
        self.mostra()

    def _nome_liga(self, v):
        """So o nome: o microfone continua ligado (botao de falar, testes e cadastro funcionam)."""
        if self.sinc:
            return
        if v:
            d = _le()
            self.manda("palavra1", d["palavra"] if d["palavra"] in self.opcoes("palavra1") else "Kronos")
            if d.get("palavra2"):
                self.manda("palavra2", d["palavra2"])
        else:
            a, b = self.st("palavra1"), self.st("palavra2")
            b = b if b and b != NADA else ""
            _poe(palavra2=b, **({"palavra": a} if a and a != NADA else {}))
            if self.manda("palavra1", NADA) and b:
                self.manda("palavra2", NADA)
        GLib.idle_add(lambda: (self.mostra(), False)[1])

    def _lista_palavras(self, n):
        cx, k = (self.cx_p1, "palavra1") if n == 1 else (self.cx_p2, "palavra2")
        rapida_ui.M.limpa(cx)

        def bonito(o):
            t = o.replace("_", " ").replace(" (OWW)", "")
            return t.title() if t.islower() else t
        ops = [(NADA, "Nenhuma", "Ele não acorda pelo nome" if n == 1 else "")] + \
              [(o, bonito(o), "Outro reconhecedor" if "(OWW)" in o else "") for o in self.opcoes(k) if o != NADA]

        def escolhe(v):
            if n == 2:
                _poe(palavra2="" if v == NADA else v)
            elif v != NADA:
                _poe(palavra=v)
            self.manda(k, v)
        A.grupo_radios(cx, ops, self.st(k), escolhe)

    # ---------------------------------------------------------------- voz da resposta
    @staticmethod
    def _nome_voz(v):
        p = (v or "").split("-")
        return (p[1] if len(p) > 1 else v or "").capitalize()

    def _admin(self, msg):
        """Um pedido com o token de administrador (que a pessoa colocou em ADMIN)."""
        import websocket
        tok = conexoes_ui.le_env(ADMIN).get("HA_TOKEN", "")
        ws = websocket.create_connection(re.sub("^http", "ws", self.ha.url) + "/api/websocket", timeout=10)
        try:
            ws.recv()
            ws.send(json.dumps({"type": "auth", "access_token": tok}))
            if json.loads(ws.recv()).get("type") != "auth_ok":
                raise ValueError("token")
            ws.send(json.dumps({"id": 1, **msg}))
            while (r := json.loads(ws.recv())).get("id") != 1:
                pass
            if not r.get("success"):
                raise ValueError((r.get("error") or {}).get("message", "recusado"))
        finally:
            ws.close()

    def _assistente(self):
        r = self.ha._manda({"type": "assist_pipeline/pipeline/list"}, esperar=True) or {}
        ps, pref = r.get("pipelines") or [], r.get("preferred_pipeline")
        return next((p for p in ps if p["id"] == pref), ps[0] if ps else None)

    def _abre_palavra(self):
        self.sinc = True
        try:
            for r, k in ((self.r_p1, "palavra1"), (self.r_p2, "palavra2")):
                v = self.st(k)
                A.resumo(r, "Nenhuma" if v in (None, NADA) else v)
            self.s_sens.set_value(self.num("sens1", .9) * 100)
            self.ch_fim.marca(self.st("fim"))
            self.sw_pensa.set_active(self.st("pensa") == "on")
        finally:
            self.sinc = False
        self._busca_vozes(self._mostra_vozes)

    def _busca_vozes(self, fim=None):
        if not self.ha or not self.ha.ok:
            return

        def busca():
            p = self._assistente()
            v = self.ha._manda({"type": "tts/engine/voices", "engine_id": p["tts_engine"], "language": "pt_BR"},
                               esperar=True) if p else None
            return p, (v or {}).get("voices") or []

        def veio(r):
            if isinstance(r, Exception) or not r[0]:
                print("voz: assistente", repr(r), flush=True)
                return
            p, self.vozes = r
            self.voz_atual, self.motor = p.get("tts_voice"), p.get("tts_engine")
            self.filtro_ligado = any(x in (p.get("stt_engine") or "") for x in ("voice_match", "ia_local"))
            if fim:
                fim()
        _fundo(busca, veio)

    def _mostra_vozes(self):
        rapida_ui.M.limpa(self.cx_vozes)
        A.grupo_radios(self.cx_vozes, [(v["voice_id"], self._nome_voz(v["voice_id"]),
                                        "A sua voz" if "kronos" in v["voice_id"] else "Voz do Piper")
                                       for v in self.vozes or []], self.voz_atual, self._troca_voz)

    def _troca_voz(self, v):
        if v == self.voz_atual:
            return
        if not os.path.exists(ADMIN):
            self.c._aviso("Falta o acesso de administrador do HA", 5, "lock")
            GLib.idle_add(lambda: (self._mostra_vozes(), False)[1])
            return

        def faz():
            p = self._assistente()
            campos = {k: x for k, x in p.items() if k != "id"}
            self._admin({"type": "assist_pipeline/pipeline/update", "pipeline_id": p["id"], **campos, "tts_voice": v})

        def fim(r):
            if isinstance(r, Exception):
                self.c._aviso("O Home Assistant não aceitou a troca", 5, "lock")
            else:
                self.voz_atual = v
                self.c._aviso(f"Voz trocada para {self._nome_voz(v)}", 3, "record_voice_over")
            self._mostra_vozes()
        _fundo(faz, fim)

    # ---------------------------------------------------------------- modelo do Ollama (o mesmo do app do PC)
    def _abre_modelo(self, trocar=None):
        import ia_modelo
        rapida_ui.M.limpa(self.cx_modelo)
        A.linha(A.grupo(self.cx_modelo), "Trocando o modelo…" if trocar else "Consultando o Home Assistant…", "",
                "hourglass_empty", "#5F5E5A")

        def veio(r):
            rapida_ui.M.limpa(self.cx_modelo)
            if isinstance(r, Exception):
                if not isinstance(r, ia_modelo.Falha):
                    print("voz: modelo", repr(r), flush=True)
                txt = str(r) if isinstance(r, ia_modelo.Falha) else "Não deu para falar com o Home Assistant"
                A.linha(A.grupo(self.cx_modelo), txt, "Toque para tentar de novo", "cloud_off", "#A32D2D",
                        self._abre_modelo)
                return
            A.resumo(self.r_modelo, r["atual"])
            if trocar:
                self.c._aviso(f"Agora quem responde é o {r['atual']}", 4, "memory")
            self.cx_modelo.append(A.rotulo(f"{r['assistente']} · assistente padrão", "aj-lbl", xalign=0))
            A.grupo_radios(self.cx_modelo, [(m, m, "") for m in r["modelos"]], r["atual"], self._abre_modelo)
            self.cx_modelo.append(A.rotulo("Vale para toda a casa. As instruções e os acessos dele continuam iguais. "
                                           "Os maiores respondem melhor e demoram mais.", "aj-lbl", xalign=0, wrap=True))
        _fundo(lambda: ia_modelo.troca(trocar) if trocar else ia_modelo.estado(), veio)

    def _ouve(self):
        if not self.ha or not self.ha.ok or not self.voz_atual:
            self.c._aviso("Sem conexão com o Home Assistant", 4, "cloud_off")
            return
        self.ha.servico("tts/speak", {"entity_id": self.motor, "media_player_entity_id": E["tocador"],
                                      "message": "Pronto, a luz da garagem está acesa.", "language": "pt_BR",
                                      "options": {"voice": self.voz_atual}})

    # ---------------------------------------------------------------- medidor e teste
    def _pagina_agora(self):
        return self.aj.pilha.get_visible_child_name() if self.aj.raiz.get_mapped() else None

    def _tique(self):
        if not self.ouvindo and self._pagina_agora() in self.ESCUTA:
            self.ouvindo, self._para = True, False
            threading.Thread(target=self._mede, daemon=True).start()
        if self.ouvindo:
            for m in self.medidores:
                if m.get_mapped():
                    m.poe(self.nivel)
        return True

    def _mede(self):
        t0 = time.time()
        try:
            p = _parec()
            try:
                n = 0
                while not self._para and (b := p.stdout.read(2240)):  # 70 ms
                    a = array.array("h", b[:len(b) // 2 * 2])
                    if not a:
                        break
                    pico = max(abs(min(a)), abs(max(a))) / 32768 * self.ganho * max(.1, self._vol)
                    v = max(0, min(24, round((20 * math.log10(max(pico, 1e-5)) + 48) / 2)))
                    n = max(v, n - 1)
                    self.nivel = n
            finally:
                p.kill()
                p.wait()
        except Exception as e:
            print("voz: medidor", e, flush=True)
        self.nivel = 0
        if time.time() - t0 < 2:
            time.sleep(2)  # sem microfone: nao fica abrindo sem parar
        self.ouvindo = False

    def _segundo(self):
        pg = self._pagina_agora()
        self._para = pg not in self.ESCUTA
        self._vol = self.num("volume", 100) / 100
        if self._cad and pg != "voz_grava":
            self._desiste()
        if pg in ("microfone", "voz") and time.time() > self._mexido:
            self.mostra()
            if self.voz_atual is None and not self._pediu_vozes and self.ha and self.ha.ok:
                self._pediu_vozes = True
                self._busca_vozes(self.mostra)
        return True

    def _testa(self):
        if self._testando:
            return
        self._testando = True

        def diz(t):
            for c in self.ctl:
                A.resumo(c["teste"], t)

        def faz():
            b = grava(5)
            if len(b) < 16000:
                raise ValueError("curto")
            GLib.idle_add(lambda: (diz("Tocando de volta…"), False)[1])
            arq = "/run/voz/teste.wav"
            with open(arq, "wb") as f:
                f.write(_wav(_amplia(b, self.ganho * max(.1, self._vol))))  # como o Home Assistant recebe
            try:
                # volume explicito: sem isso volta com o volume baixo guardado quando o Kronos abaixa os outros sons
                subprocess.run(["paplay", "--client-name=teste-microfone", "--volume=65536", arq], timeout=15)
            finally:
                os.unlink(arq)

        def fim(r):
            self._testando = False
            diz("Não consegui gravar" if isinstance(r, Exception) else "Grava 5 segundos e toca de volta")
        diz("Fale agora… gravando 5 segundos")
        _fundo(faz, fim)

    # ---------------------------------------------------------------- pessoas
    def _abre_pessoas(self):
        _fundo(lambda: _filtro("/estado"), self._mostra_pessoas)
        self._busca_vozes(lambda: self.l_filtro.set_visible(not self.filtro_ligado))

    def _falha(self, e):
        self.c._aviso(MOTIVO.get(str(e), "Não consegui falar com o ia-local"), 5, "warning")

    def _mostra_pessoas(self, d):
        rapida_ui.M.limpa(self.cx_pessoas)
        g = A.grupo(self.cx_pessoas)
        ok = not isinstance(d, Exception)
        self.sw_sep.set_sensitive(ok)
        self.sw_blo.set_sensitive(ok)
        if not ok:
            A.linha(g, "Sem resposta do ia-local", "Tente de novo daqui a pouco", "cloud_off", "#5F5E5A")
            return
        self.sinc = True
        self.sw_sep.set_active(d["separar"])
        self.sw_blo.set_active(d["bloquear"])
        self.sinc = False
        for x in d["pessoas"]:
            A.linha(g, x["nome"], "Provisório · falta gravar aqui" if x["provisorio"] else "Cadastrado",
                    "person", "#7F77DD",
                    extra=[rapida_ui.bt_redondo("mic", lambda x=x: self._comeca(x["nome"]), "pequeno"),
                           rapida_ui.bt_redondo("delete", lambda x=x: self._tira(x), "pequeno")])
        if not d["pessoas"]:
            A.linha(g, "Ninguém cadastrado", "", "person", "#5F5E5A")

    def _opcao(self, **k):
        if not self.sinc:
            _fundo(lambda: _filtro("/opcoes", k),
                   lambda r: (self._falha(r), self._abre_pessoas()) if isinstance(r, Exception) else None)

    def _tira(self, x):
        rapida_ui.pergunta(self.c, "person_remove", f"Descadastrar {x['nome']}?",
                           "As gravações dessa pessoa serão apagadas e não dá para desfazer.", "Descadastrar",
                           lambda: _fundo(lambda: _filtro("/descadastrar", b"", nome=x["id"]), self._mostra_pessoas))

    def _comeca(self, nome):
        nome = nome.strip()
        if not re.search(r"[A-Za-zÀ-ÿ0-9]", nome) or self._cad:
            return

        def veio(r):
            if isinstance(r, Exception):
                self._falha(r)
                return
            self.aj.vai("voz_grava")
            self._cad = {"nome": nome, "n": 0, "pcm": None, "para": False, "gravando": False}
            if self.st("mudo") == "off":  # para ele nao responder as frases
                _poe(mudo_cadastro=True)
                self.manda("mudo", True)
            self._frase(0)
        _fundo(lambda: _filtro("/comeca", b"", nome=nome), veio)

    def _frase(self, n):
        c = self._cad
        c.update(n=n, pcm=None)
        self.l_conta.set_text(f"{c['nome']} · frase {n + 1} de {len(FRASES)}")
        self.pb.set_fraction(n / len(FRASES))
        self.l_frase.set_text(FRASES[n])
        self.l_dica.set_text("Toque no microfone e leia a frase" + (", agora de mais longe." if n % 3 == 2 else "."))
        self.b_prox.set_label("Próxima" if n < len(FRASES) - 1 else "Terminar")
        self.b_rep.set_sensitive(False)
        self.b_prox.set_sensitive(False)

    def _grava_ou_para(self):
        c = self._cad
        if not c:
            return
        if c["gravando"]:
            c["para"] = True
            return
        c.update(gravando=True, para=False, pcm=None)
        self.b_mic.add_css_class("grava")
        self.b_rep.set_sensitive(False)
        self.b_prox.set_sensitive(False)
        self.l_dica.set_text("Gravando… toque de novo quando terminar")

        def fim(r):
            c["gravando"] = False
            self.b_mic.remove_css_class("grava")
            if self._cad is not c:
                return
            if isinstance(r, Exception) or len(r) < 32000:
                self.l_dica.set_text("Gravou pouco. Toque no microfone e repita.")
                return
            c["pcm"] = r
            self.l_dica.set_text("Gravado! Siga para a próxima, ou repita.")
            self.b_rep.set_sensitive(True)
            self.b_prox.set_sensitive(True)
        _fundo(lambda: grava(6, lambda: c["para"]), fim)

    def _proxima(self):
        c = self._cad
        if not c or not c["pcm"] or c["gravando"]:
            return
        self.b_prox.set_sensitive(False)
        self.b_rep.set_sensitive(False)
        n, pcm = c["n"], c["pcm"]
        g = self.ganho * max(.1, self._vol)  # o filtro tem que conhecer a voz como ela chega nele
        ultima = n == len(FRASES) - 1

        def manda():
            _filtro("/gravar", _wav(_amplia(pcm, g)), nome=c["nome"], n=n)
            if ultima:
                _filtro("/cadastrar", b"", nome=c["nome"])

        def fim(r):
            if self._cad is not c:
                return
            if isinstance(r, Exception):
                self._frase(n)
                self.l_dica.set_text(MOTIVO.get(str(r), "Não consegui mandar a gravação. Tente de novo") + ".")
            elif not ultima:
                self._frase(n + 1)
            else:
                self._cad = None
                self._volta_mic()
                self.c._aviso(f"{c['nome']} está na lista do Kronos", 4, "how_to_reg")
                self.aj.hist = [h for h in self.aj.hist if h not in ("voz_novo", "voz_pessoas")]
                self.aj.vai("voz_pessoas", empilha=False)
        if ultima:
            self.l_dica.set_text("Cadastrando…")
        _fundo(manda, fim)

    def _desiste(self):
        """Saiu da pagina no meio: apaga o que gravou e religa o microfone."""
        c, self._cad = self._cad, None
        c["para"] = True
        self._volta_mic()
        _fundo(lambda: _filtro("/cancela", b"", nome=c["nome"]))

    def _volta_mic(self):
        if _le().get("mudo_cadastro") and self.manda("mudo", False):
            _poe(mudo_cadastro=False)

    def _sobrou_mudo(self):
        """A central caiu no meio de um cadastro: o microfone nao pode ficar mudo para sempre."""
        if not self._cad and _le().get("mudo_cadastro") and self.ha and self.ha.ok:
            self._volta_mic()
        return True
