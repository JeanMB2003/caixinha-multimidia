"""Opcoes da camera e das lampadas, falando. Motor de mentira; nada e acionado. python testes/quiron/opcoes_prova.py [ia]      ia = as frases soltas, com a IA de verdade"""
import os
import sys

IA = "ia" in sys.argv[1:]
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, "../../ct/opt/quiron")]
sys.dont_write_bytecode = True
os.environ.setdefault("QUIRON_BUSCA", "127.0.0.1:9")
import agir  # noqa: E402
import luzes as L  # noqa: E402
import modelo  # noqa: E402
import pedido  # noqa: E402
import regras  # noqa: E402
from casa_falsa import SomFalso  # noqa: E402
from ferramentas import Invalida, valida  # noqa: E402

if not IA:
    modelo._pede = lambda *a, **k: {"models": [{"name": "x"}]} if a[1] == "/api/ps" else {"message": {"content": "IA"}}
LIGAS = {"138": False, "159": False, "105": False, "161": False, "103": False, "104": True, "134": False, "139": False}


def cam(ref="c1", nome="Câmera Garagem", ligado=False):
    return {"ref": ref, "nome": nome, "tipo": "cam", "area": "", "ligado": ligado, "gira": True, "funcoes": [], "luzes": [], "posicoes": [{"id": "p1", "n": "1", "nome": "Portão", "apelidos": []}],
            "camera": [{"dp": d, "k": "liga", "v": v} for d, v in LIGAS.items()] + [{"dp": "160", "k": "nivel", "v": 50}, {"dp": "124", "k": "escolhe", "v": "auto"}, {"dp": "106", "k": "escolhe", "v": "1"}, {"dp": "188", "k": "escolhe", "v": "0"}]}


def casa():
    t = lambda dp, nome, area: {"dp": dp, "k": "liga", "nome": nome, "v": False, "num": "n" + nome, "tecla": True, "uso": "luz", "area": area, "apelidos": []}
    return [cam(), {"ref": "i1", "nome": "Interruptor", "tipo": "int", "area": "", "ligado": True, "funcoes": [t("1", "Cozinha", "Cozinha"), t("2", "Garagem", "Garagem"), t("3", "Spot", "Sala")]},
            {"ref": "q1", "nome": "Quarto", "tipo": "lam", "area": "Quarto", "ligado": True, "funcoes": [t("20", "Quarto", "Quarto"), *({"dp": d, "k": k, "v": v, "nome": k, "num": ""} for d, k, v in (("22", "brilho", 60), ("23", "tom", 100), ("24", "cor", 31)))]}]


class Motor(L.Motor):
    """O Motor de verdade do Quiron; so o socket e de mentira e responde na hora, como o motor dos aparelhos."""
    def __init__(self, meus=None, responde=True):
        super().__init__(); self.responde, self.ordens = responde, []; self.estado, self.vivo, self._s = {"meus": meus if meus is not None else casa()}, True, self

    def sendall(self, b):
        import json
        m = json.loads(b); self.ordens.append(m)
        a = next((a for a in self.estado["meus"] if a["ref"] == m.get("ref")), None)
        if not a or not self.responde:
            return
        if m["faz"] in ("olha", "ponto"):
            a["ligado"] = True
        if m["faz"] == "manda":
            for f in (*a["funcoes"], *a.get("camera", [])):
                if f["dp"] == m["dp"]:
                    f["v"] = m["v"]
                elif f["dp"] == "20" and a["tipo"] == "lam":
                    f["v"] = True

    def vai(self, i):
        self.ordens.append({"faz": "vai", "id": i}); return ""


class YT:
    vivo = abre_e_espera = staticmethod(lambda *a: True)
    procura = staticmethod(lambda q: [])


certas = erros = 0


def certo(nome, ok, x=""):
    global certas, erros
    certas += bool(ok); erros += not ok
    if not ok:
        print("ERRO", nome, "->", x, flush=True)


def nova(m=None):
    m = m or Motor(); return pedido.Conversa(agir.Agir(lambda *x: "ok", YT, m, SomFalso().aparelhos())), m


def diz(c, q, origem="microfone", ensaio=False):
    p = {"texto": q, "ensaio": ensaio, "voz": "nao", "origem": origem}; c.atende(p); return p


def mandou(m):
    ds = [f"{o['dp']}={o['v']}" if o["faz"] == "manda" else f"{o['faz']} {o.get('lado', o.get('id', ''))}".strip() for o in m.ordens if o["faz"] != "olha" and o.get("lado") != ""]; return [d for i, d in enumerate(ds) if not i or d != ds[i - 1]]


FRASES = {
    "liga o holofote": "138=True", "Liga o holoforte da câmera.": "138=True", "acende a luz da câmera": "138=True", "acende o holofote da garagem": "138=True", "desliga o holofote, por favor": "", "ligar o holofote da câmera agora": "138=True", "Quíron, liga o holofote": "138=True",
    "deixa o holofote ligado": "138=True", "segue o movimento": "161=True", "ativa o seguir movimento": "161=True", "liga o rastreamento da câmera": "161=True", "câmera, segue quem passar": "161=True", "começa a seguir as pessoas": "161=True", "detecta som": "139=True", "ativa a detecção de som": "139=True",
    "Quero que a câmera fique seguindo o movimento de quem passar na rua": "161=True", "acompanha as pessoas": "161=True", "segundo o jornal, choveu": "", "consegui seguir o plano": "",
    "liga a detecção de barulho da câmera": "139=True", "Ativa o detectar som.": "139=True", "ativa a detecção de movimento": "134=True", "liga o sensor de movimento": "134=True", "avisa quando tiver movimento": "134=True", "liga o holofote e detecta som": "138=True 139=True", "liga o holofote e a detecção de movimento": "138=True 134=True",
    "liga o holofote e volta a câmera para o portão": "138=True vai p1", "volta para a posição portão": "vai p1", "volume da câmera em 40": "160=40", "aumenta o volume da câmera": "160=70", "coloca o som da câmera no máximo": "160=100", "abaixa o volume da câmera em 10": "160=40", "visão noturna em cores": "124=color_mode", "coloca a visão noturna em cores": "124=color_mode",
    "muda a visão noturna para infravermelho": "124=ir_mode", "sensibilidade do movimento alta": "106=2", "aumenta a sensibilidade do movimento": "106=2", "coloca a sensibilidade em baixa": "106=0", "tira a data da imagem": "104=False", "esconde a data e hora na imagem": "104=False", "inverte a imagem da câmera": "103=True", "liga a anticintilação": "188=2",
    "vira a câmera para a esquerda": "gira 7", "gira a câmera um pouco pra direita": "gira 3", "vira a câmera mais para cima": "gira 1", "sobe a câmera um pouco": "gira 1", "desce a câmera": "gira 5",
    "deixa a luz do quarto azul": "24=67", "coloca o quarto em vermelho": "24=0", "brilho do quarto em 30": "22=30", "deixa a luz do quarto mais fraca": "22=35", "aumenta o brilho da luz do quarto": "22=85", "Brilho do quarto em 30%.": "22=30", "deixa o quarto com luz quente": "23=0", "acende o quarto em 20%": "22=20",
    # o que ja existia continua igual
    "acende a garagem": "1", "acende a cozinha e o spot": "1", "vira a câmera para o portão": "vai p1", "apaga o quarto": "", "brilho em 50": "", "o que é um holofote?": "", "toca a música Sirene": "", "que cor é o céu?": "", "coloca uma música da banda Azul": "", "não liga o holofote": "", "aumenta o volume": ""}
SOLTAS = {"tá um breu lá fora, liga aquele holofote da câmera pra mim": "138=True", "será que você consegue ativar a detecção de som da câmera?": "139=True", "quero que a câmera fique seguindo o movimento de quem passar na rua": "161=True", "pode desligar esse holofote da câmera que já vi o que queria": "138=False",
          "ei, faz a câmera avisar se escutar algum barulho": "139=True", "queria a luz do quarto num azul bem bonito": "24=67", "deixa o quarto com uma luz mais fraquinha pra eu ver filme": "22=", "aumenta o volume da câmera que eu tô ouvindo baixo": "160=",
          "o que faz uma sirene de ambulância tocar?": "", "quanto custa uma câmera com holofote?": "", "acende a cozinha pra mim que tá escuro": "1=True"}

def roda():
    for q, quer in (SOLTAS if IA else FRASES).items():
        if "desligar esse" in q:
            m = Motor(); m.estado["meus"][0]["camera"][0]["v"] = True; c, m = nova(m)
        else:
            c, m = nova()
        p = diz(c, q); f = " ".join(mandou(m))
        if IA:
            print(" ", repr(q), "->", f, "|", p["resposta"], flush=True)
        certo(q, f == quer or quer == "1" and f and "=True" in f or IA and quer.endswith("=") and f.startswith(quer), (f, p["resposta"], p["via"]))
        certo(q + " | nada de sirene", "159" not in f, f)

    if not IA:
        # ligado -> desliga; para de; nao ... mais
        for q, dp in (("desliga o holofote", "138"), ("apaga a luz da câmera", "138"), ("para de seguir movimento", "161"), ("não segue mais o movimento", "161"), ("desativa a detecção de som", "139"), ("para de detectar som", "139"), ("desliga a detecção de movimento", "134"), ("desliga a sirene", "159"), ("para a sirene", "159"), ("cala a sirene", "159"), ("sai do modo privado", "105"), ("desliga o modo privado", "105"), ("desvira a imagem", "103")):
            c, m = nova()
            for o in m.estado["meus"][0]["camera"]:
                o["v"] = True if o["dp"] == dp else o["v"]
            p = diz(c, q)
            if dp in ("134", "139"):      # diminui a seguranca da casa: so com sim
                certo("pergunta antes de desligar: " + q, p["pergunta"] and not mandou(m), p); p = diz(c, "sim, desliga")
            certo("desligar: " + q, mandou(m) == [f"{dp}=False"], (mandou(m), p["resposta"]))
        c, m = nova(); m.estado["meus"][0]["camera"][3]["v"] = True; p = diz(c, "liga o holofote e para de seguir movimento"); certo("liga um e para outro", mandou(m) == ["138=True", "161=False"], (mandou(m), p["resposta"]))
        # desligar a deteccao deixa a casa sem vigia: tambem so com um sim
        for q, dp in (("desativa a detecção de som", "139"), ("para de detectar som", "139"), ("desliga a detecção de movimento", "134"), ("não detecta mais movimento", "134")):
            for fala, quer in (("ok", []), ("não", []), ("sim", [dp + "=False"]), ("Sim, desliga.", [dp + "=False"])):
                c, m = nova()
                for o in m.estado["meus"][0]["camera"]:
                    o["v"] = True if o["dp"] == dp else o["v"]
                p = diz(c, q); certo("pergunta antes: " + q, p["pergunta"] and not mandou(m), p); diz(c, fala); certo(f"{q} / {fala}", mandou(m) == quer, mandou(m))
        c, m = nova(); r = c._do_modelo("desliga a deteccao de movimento", {"chamadas": [("opcao_da_camera", {"opcao": "detectar movimento", "valor": "desligar"})], "texto": ""}); certo("IA: desligar a deteccao pergunta", len(r) == 1 and r[0].get("so_sim"), r)
        # sirene e modo privado: so depois de um sim
        for q, dp in (("liga a sirene", "159"), ("toca a sirene da câmera", "159"), ("dispara a sirene", "159"), ("ativa o modo privado", "105"), ("coloca a câmera no modo privado", "105")):
            c, m = nova(); p = diz(c, q); certo("pergunta antes: " + q, p["pergunta"] and not mandou(m), p); p = diz(c, "ok"); certo("ok nao basta", not mandou(m), mandou(m))
            diz(c, q); p = diz(c, "não"); certo("nao", not mandou(m), p); diz(c, q); p = diz(c, "Sim, liga."); certo("sim: " + q, mandou(m) == [dp + "=True"], (mandou(m), p))
        # a IA nao pula a pergunta da sirene
        c, m = nova(); r = c._do_modelo("faz um barulhao com a sirene", {"chamadas": [("opcao_da_camera", {"opcao": "sirene", "valor": "ligar"})], "texto": ""}); certo("IA: sirene pergunta", len(r) == 1 and r[0].get("so_sim"), r)
        for a in ({"opcao": "sirene"}, {"opcao": "formatar", "valor": "ligar"}, None, {"opcao": "holofote", "valor": {"a": 1}}, {"opcao": ["x"], "valor": "ligar"} if False else {"opcao": "", "valor": "ligar"}):
            r = c._do_modelo("camera holofote", {"chamadas": [("opcao_da_camera", a)], "texto": ""}); certo(f"IA torta {a}", not any("faz" in x or "sim" in x for x in r), r)
        r = c._do_modelo("bom dia", {"chamadas": [("opcao_da_camera", {"opcao": "holofote", "valor": "ligar"})], "texto": ""}); certo("IA inventou sem a frase falar disso", not any("faz" in x for x in r), r)
        for n, a in (("opcao_camera", {"ref": "c1", "dp": "105"}), ("opcao_camera", {"ref": "c1", "dp": "238", "valor": True}), ("opcao_camera", {"ref": "../x", "dp": "138", "valor": True}), ("opcao_camera", {"ref": "c1", "dp": "160", "valor": "900"}), ("girar_camera", {"ref": "c1", "lado": "9", "quanto": "muito"}), ("opcao_luz", {"ref": "q1", "o_que": "liga", "valor": "1"})):
            try:
                valida(n, a); certo(f"valida barra {a}", False)
            except Invalida:
                certo("valida", True)
        # de fora, nada disso; nem perguntar como esta
        for q in ("liga o holofote", "liga a sirene", "desliga a sirene", "vira a câmera para a esquerda", "o holofote está ligado?", "ativa a detecção de som", "deixa a luz do quarto azul"):
            for o in ("alexa", "outra"):
                c, m = nova(); p = diz(c, q, o); certo(f"de fora ({o}): {q}", not m.ordens and pedido.SO_EM_CASA in p["resposta"] and not p["pergunta"], p)
        c, m = nova(); p = diz(c, "liga o holofote", ensaio=True); certo("ensaio", not m.ordens and "holofote" in p["resposta"], p)
        # como esta, o que da para mudar, ja estava, visao sem dizer qual
        c, m = nova()
        for q, quer in (("o holofote está ligado?", "O holofote está desligado."), ("a sirene tá ligada?", "A sirene está desligada."), ("qual o volume da câmera?", "O volume da câmera está em 50."), ("a câmera está seguindo movimento?", "O modo de seguir movimento está desligado."), ("como está a visão noturna?", "A visão noturna está automática."), ("desliga o holofote", "O holofote já estava desligado."), ("o que dá para mudar na câmera?", "a sirene"), ("quais as opções da câmera?", "Ela também gira")):
            p = diz(c, q); certo(q, quer in p["resposta"] and not mandou(m), p["resposta"])
        p = diz(c, "liga a visão noturna"); certo("visao: pergunta qual", p["pergunta"] and "infravermelho" in p["resposta"], p); p = diz(c, "em cores"); certo("visao: resposta", mandou(m) == ["124=color_mode"], (mandou(m), p))
        p = diz(c, "deixa a cozinha azul"); certo("luz sem cor", "não muda de cor" in p["resposta"], p)
        c, m = nova(); diz(c, "deixa a luz do quarto azul"); p = diz(c, "apaga a que você acendeu"); certo("a luz que mudou de cor fica na memoria", "Apaguei" in p["resposta"], p)
        # camera que nao responde, sem a opcao, sumida; duas cameras; nenhuma
        m = Motor(responde=False); olha = m.olha; m.olha = lambda r: olha(r, .3); c, _ = nova(m); p = diz(c, "liga o holofote"); certo("nao respondeu", p["resposta"] == "A câmera não respondeu." and not mandou(m), p)
        m = Motor(); m.estado["meus"][0]["camera"].pop(0); c, _ = nova(m); p = diz(c, "liga o holofote"); certo("sem holofote", p["resposta"] == "Essa câmera não tem holofote.", p)
        m = Motor([cam(ligado=True)], responde=False); muda = m.muda; m.muda = lambda *a: muda(*a, prazo=.2); c, _ = nova(m); p = diz(c, "liga o holofote"); certo("nao confirmou", "não confirmou" in p["resposta"], p)
        m = Motor([cam(), cam("c2", "Câmera Quintal")]); c, _ = nova(m); p = diz(c, "liga o holofote"); certo("duas: pede o nome", "mais de uma" in p["resposta"] and not mandou(m), p); diz(c, "liga o holofote do quintal"); certo("duas: a dita", [o["ref"] for o in m.ordens if o["faz"] == "manda"] == ["c2"], m.ordens)
        m = Motor([]); c, _ = nova(m); p = diz(c, "liga o holofote"); certo("nenhuma", "nenhuma câmera" in p["resposta"], p)
        for cams in ([], [cam(), cam("c2", "Câmera Quintal")]):      # de fora, a mesma recusa, sem contar que cameras ha
            for q in ("toca a sirene", "liga o holofote", "volume da câmera em 900"):
                m = Motor(cams); c, _ = nova(m); p = diz(c, q, "alexa"); certo(f"de fora, {len(cams)} cameras: {q}", p["resposta"] == pedido.SO_EM_CASA and not p["pergunta"] and not m.ordens, p)
        m = Motor(); m._s = None; m.vivo = False; c, _ = nova(m); p = diz(c, "liga o holofote"); certo("motor parado", "não respondeu" in p["resposta"], p)
        m = Motor(); m.estado["meus"][1]["funcoes"][0]["nome"] = "Holofote"; c, _ = nova(m); diz(c, "acende o holofote"); certo("lampada chamada holofote", mandou(m) == ["1=True"], mandou(m))
        c, m = nova(); diz(c, "vira a câmera para a esquerda"); certo("sempre manda parar", m.ordens[-1] == {"faz": "gira", "ref": "c1", "lado": ""}, m.ordens)
    print(certas, "certas,", erros, "erradas"); sys.exit(bool(erros))


if __name__ == "__main__":
    roda()
