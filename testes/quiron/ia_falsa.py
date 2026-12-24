"""O que o Quiron faz com o que a IA responde, sem IA nenhuma: python testes/quiron/ia_falsa.py. Nada e acionado."""
import os
import sys

A = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [A, os.path.join(A, "../../ct/opt/quiron")]
sys.dont_write_bytecode = True
import agir  # noqa: E402
import modelo  # noqa: E402
import pedido  # noqa: E402
from casa_falsa import SomFalso  # noqa: E402
from naturais import Motor as MotorLuz, feito  # noqa: E402

PONTOS = [{"id": i, "nome": n, "apelidos": a, "area": "", "camera": c, "ref": c} for i, n, a, c in (("p1", "Garagem", [], "Câmera da frente"), ("p2", "Portão da rua", ["portão"], "Câmera da frente"), ("p3", "Quintal", ["piscina"], "Câmera da frente"), ("p4", "Quintal", [], "Câmera dos fundos"))]


class Motor(MotorLuz):
    foi, erro = [], ""

    def pontos(self):
        return PONTOS

    def manda(self, ls, ligar):
        return []

    def vai(self, i):
        self.foi.append(i)
        return self.erro


erros = certas = 0
veio, ordens = [], []


def certo(nome, ok, x=""):
    global erros, certas
    certas += bool(ok); erros += not ok
    if not ok:
        print("ERRO", nome, "->", x)


def diz(frase, chamadas=(), texto="", faltam=(), c=None, origem="microfone", conversa="", ensaio=True):
    """chamadas None = IA fora do ar."""
    def pensa(q, ls, antes=(), papo=True, pontos=(), **_k):
        veio.append(list(antes))
        if chamadas is None:
            raise OSError
        return {"chamadas": list(chamadas), "faltam": list(faltam), "texto": texto}
    c = c or pedido.Conversa(agir.Agir(lambda *x: ordens.append(x) or "ok", None, Motor(), SomFalso().aparelhos())); c.pensa = pensa
    p = {"texto": frase, "ensaio": ensaio, "voz": "nao", "origem": origem, "conversa": conversa}
    c.atende(p)
    return p


luz = lambda n, v: ("luz", {"nome": n, "ligar": v})
x = diz("desliga pra mim o spot e a cozinha, e a cozinha também", [luz("Spot (Sala)", False), luz("Cozinha", False), luz("Cozinha", False)]); certo("repetida conta uma vez", sorted(feito(x)) == ["-cozinha", "-spot"] and len(x["feito"]) == 1, x)
x = diz("poderia apagar a luz do banheiro que esqueci", [luz("Banheiro", False), luz("Quarto", False)]); certo("lampada que ninguem citou nao entra", feito(x) == ["-banheiro"], x)
x = diz("poderia apagar a varanda que esqueci", [luz("Quarto", False)]); certo("nao troca por outra", not x["feito"] and x["pergunta"], x)
x = diz("me ajuda com isso", [luz(n, False) for n in ("Banheiro", "Cozinha", "Quarto", "Garagem")]); certo("casa toda sem pedir", not x["feito"], x)
x = diz("me ajuda com isso", [luz("todas as luzes", False)]); certo("todas sem pedir", not x["feito"], x)
x = diz("tô saindo de vez, some com todas as luzes", [luz("todas as luzes", False)]); certo("todas, pedindo", len(feito(x)) == 9 or x["feito"][0]["args"]["nome"].count(",") == 8, x)
x = diz("acenderia tudo que tem na garagem pra mim", [luz("Garagem", True)]); certo("tudo no comodo", sorted(feito(x)) == ["+churrasqueira", "+garagem"], x)
x = diz("deixa tudo apagado menos o quarto vai", [luz(n, False) for n in ("Banheiro", "Cozinha")]); certo("menos", "-quarto" not in feito(x) and x["feito"], x)
x = diz("sei lá, mexe no quarto", [luz("Quarto", True), luz("Quarto", False)]); certo("acender e apagar a mesma", not x["feito"], x)
x = diz("acende a luz do escritório e a do quarto", [luz("Quarto", True)]); certo("conta o que faltou", feito(x) == ["+quarto"] and "escritório" in x["resposta"], x)
x = diz("queria a luz do porão e a do quarto", [luz("Quarto", True)], faltam=["porão"]); certo("a IA conta o que faltou", feito(x) == ["+quarto"] and "porao" in x["resposta"], x)
x = diz("acende a cozinha e a varanda", None); certo("IA fora do ar: fica a regra", feito(x) == ["+cozinha"] and "Não achei" in x["resposta"] and x["via"] == "regra", x)
x = diz("tá um breu aqui", None); certo("IA fora do ar: avisa", "fora do ar" in x["resposta"], x)
x = diz("apaga a cozinha", None); certo("curta nao espera a IA", feito(x) == ["-cozinha"] and "pensar" not in x["tempos"], x)
for t in ("A luz da bancada está acesa agora.", "Pronto, desliguei a luz da cozinha.", "Vou apagar agora."):
    x = diz("será que tem como desligar aquilo que te falei", texto=t); certo("nao diz que fez sem fazer: " + t, x["resposta"] == pedido.NADA, x)
for q, t, quer in (("liga a luz do sótão", "Acender a luz do sótão.", pedido.SEM_ESSA_LUZ), ("apaga a luz do telhado", "Apagar a luz do telhado.", pedido.SEM_ESSA_LUZ), ("fecha a persiana", "Fechar a persiana.", pedido.NAO_SEI_FAZER)):
    x = diz(q, texto=t); certo("nao repete o pedido como se fosse fazer: " + q, x["resposta"] == quer and not x["feito"], x)
certo("conversa pode ter essas palavras", not modelo.mentiu("me conta uma piada", "O papagaio abriu a porta e disse: apaguei tudo!"))
for f in (("terminal", {"comando": "reboot"}), ("ajustar", {"o_que": "reiniciar_interface"}), ("abrir_portao", {}), ("luz", {"nome": "Quarto"}), ("mudar_volume", {"valor": "900"})):
    x = diz("faz aquela coisa", [f]); certo(f"fora da lista: {f}", not x["feito"], x)
x = diz("queria ver as câmeras", [("abrir_app", {"nome": "câmeras"})], origem="alexa"); certo("alexa: camera nao", not x["feito"] and x["resposta"] == pedido.SO_EM_CASA, x)
x = diz("quem é Meredith Grey", texto="Uma médica de Grey's Anatomy.", origem="alexa"); certo("alexa: conversa livre", x["resposta"].startswith("Uma médica"), x)
c = pedido.Conversa(agir.Agir(lambda *x: "ok", None, Motor(), SomFalso().aparelhos()))
diz("quem é Meredith Grey", texto="Uma médica.", c=c, origem="alexa"); diz("e o marido dela?", texto="Derek.", c=c, origem="alexa"); certo("lembra o assunto", [m["content"] for m in veio[-1]] == ["quem é Meredith Grey", "Uma médica."], veio[-1])
diz("e o marido dela?", texto="De quem?", c=c, origem="microfone"); certo("outra origem nao enxerga", veio[-1] == [], veio[-1])
diz("e o marido dela?", texto="Derek.", c=c, origem="alexa"); diz("tá bom então né", texto="Tá.", c=c, origem="alexa"); certo("repetida nao dobra", sum(m["role"] == "user" and "marido" in m["content"] for m in veio[-1]) == 1, veio[-1])
for i in range(9):
    diz(f"pergunta livre número {i}", texto="Sim, claro.", c=c, origem="alexa")
certo("memoria curta", len(veio[-1]) == 2 * pedido.VOLTAS, len(veio[-1]))
m = c.agir.memoria; m.ensaio["alexa"] = [(t - pedido.LEMBRA, *r) for t, *r in m.ensaio["alexa"]]; diz("e o marido dela?", texto="De quem?", c=c, origem="alexa"); certo("assunto velho nao vai para as ferramentas", veio[-1] == [], veio[-1])
diz("apaga a cozinha", c=c); diz("pode acender de novo pra mim, vai", [luz("Cozinha", True)], c=c); certo("acao entra na conversa como chamada", any(m.get("tool_calls") for m in veio[-1]), veio[-1])
x = diz("tem como fechar a cortina?", texto="Não tenho uma ferramenta para fechar cortinas."); certo("fala de gente", x["resposta"] == pedido.NAO_SEI_FAZER, x)
# conversas separadas dentro da mesma origem
c = pedido.Conversa(agir.Agir(lambda *x: "ok", None, Motor(), SomFalso().aparelhos()))
diz("quem fez o filme Titanic?", texto="O filme foi feito por James Cameron e ficou pronto em 1997.", c=c, origem="alexa", conversa="a"); certo("feito e pronto numa conversa", "James Cameron" in c.agir.memoria.ensaio["alexa"][-1][2][1]["content"], c.agir.memoria.papo)
diz("e quem fez o papel?", texto="DiCaprio.", c=c, origem="alexa", conversa="a"); certo("mesma conversa lembra", len(veio[-1]) == 2, veio[-1])
diz("e quem fez o papel?", texto="De quê?", c=c, origem="alexa", conversa="b"); certo("a Alexa lembra de uma chamada para a outra", "Titanic" in veio[-1][0]["content"], veio[-1])
x = diz("apaga a garagem e acende", c=c, origem="alexa", conversa="a"); x = diz("acende a luz", c=c, origem="alexa", conversa="a"); certo("pergunta na conversa", x["pergunta"], x)
x = diz("cozinha", c=c, origem="alexa", conversa="b"); certo("outra conversa nao responde", not x["feito"], x); x = diz("cozinha", c=c, origem="alexa", conversa="a"); certo("a mesma responde", feito(x) == ["+cozinha"], x)
# valendo, sem o ensaio antes: tudo o que a IA pode pedir, vindo da Alexa. So a lista fechada passa
import ajustes  # noqa: E402
import ferramentas  # noqa: E402
tudo = [("ajustar", {"o_que": k}) for k in ajustes.PARA_MODELO] + [("saida_de_som", {"aparelho": "soundbar"})] + [("abrir_app", {"nome": n}) for n in ("câmeras", "fotos", "Casa", "ajustes", "navegador", "arquivos", "Quíron", "telegram", "konsole", "downloads", "relógio das câmeras", "links")]
for origem in ("alexa", "?"):
    for f in tudo:
        if f[0] == "ajustar" and f[1]["o_que"] in ferramentas.FORA_AJUSTES:
            continue
        n = len(ordens); x = diz("muda o som da saída no cronômetro", [f], origem=origem, conversa="z", ensaio=False); certo(f"{origem}, valendo: {f}", not x["feito"] and len(ordens) == n and not x["pergunta"], x)
n = len(ordens)
for q in ("reinicia a interface", "abre o portão", "abre as câmeras", "desliga a caixinha", "conecta a soundbar", "tira um print", "lê os avisos", "destranca a porta", "ativa o modo noturno", "abre o terminal", "apaga os arquivos", "para de ouvir", "liga o bluetooth"):
    x = diz(q, origem="alexa", conversa="trava"); certo("alexa, por regra: " + q, not x["feito"] and not x["pergunta"], x)
    x = diz(q, origem="alexa", conversa="z", ensaio=False); certo("alexa valendo, por regra: " + q, not x["feito"] and len(ordens) == n, x)
# escuro, contas e a conversa que nega o que a casa faz
for q, quer in (("tá muito escuro aqui na sala", ["+spot"]), ("Tá escuro no quarto.", ["+quarto"]), ("nossa, tá um breu na cozinha", ["+cozinha"]), ("a lavanderia tá muito escura", ["+lavanderia"]), ("está escuro demais aqui no banheiro", ["+banheiro"])):
    for o in ("alexa", "microfone"):
        x = diz(q, None, origem=o); certo(f"escuro, {o}: {q}", feito(x) == quer and x["via"] == "regra", x)
for q in ("tá escuro na rua hoje", "o filme é muito escuro", "tá escuro no mundo", "tá muito escuro"):
    x = diz(q, texto="Pois é."); certo("escuro que nao e da casa: " + q, not x["feito"], x)
for t in ("Eu não consigo controlar as luzes da sua sala.", "Eu não tenho como ligar ou desligar luzes, viu."):
    x = diz("que escuridão danada essa sala", texto=t, origem="alexa"); certo("nao nega a casa", x["pergunta"] and "Quer que eu acenda" in x["resposta"], x)
    x = diz("que escuridão danada", texto=t); certo("nao nega a casa, sem comodo", "não consigo" not in x["resposta"], x)
x = diz("quem é fulano", texto="Não sei quem é, mas posso procurar uma música dele."); certo("nao sei continua valendo", x["resposta"].startswith("Não sei quem"), x)
for q, quer in (("quanto dá 144 dividido por 12?", "144 dividido por 12 é 12."), ("Quanto é 15 vezes 4?", "é 60."), ("15 x 4", "é 60."), ("quanto é 2 mais 3 vezes 4", "é 14."), ("quanto é dez dividido por três", "é cerca de 3,33."), ("quanto é 1.500 + 2,5", "é 1502,5."), ("quanto é 20% de 50", "é 10."), ("quanto é um mais um", "é 2."), ("quanto é 5 menos 8", "é -3."), ("quanto é 7 dividido por 0", "Não dá"), ("qual a metade de 9", None), ("quanto é a metade de 9", "é 4,5.")):
    x = diz(q, texto="IA"); certo("conta: " + q, (quer or "IA") in x["resposta"], x)
for q in ("volume 30", "toca 24 horas por dia", "que horas são", "quanto é o dólar", "alarme às 7 e 30"):
    x = diz(q, texto="IA"); certo("nao e conta: " + q, " é " not in x["resposta"], x)
x = diz("acende a luz da varanda", texto="Não tenho uma lâmpada chamada varanda."); certo("lampada que nao existe", "varanda" in x["resposta"] and not x["feito"], x)
x = diz("Deixou o quarto no escuro.", texto="Eu não tenho como controlar as luzes."); certo("deixou no escuro: pergunta se apaga", x["resposta"] == "Quer que eu apague a luz do quarto?", x)
# camera: regra
def foi(frase, chamadas=(), **k):
    Motor.foi.clear(); x = diz(frase, chamadas, ensaio=False, **k)
    return x, Motor.foi[:]


for q in ("vai para a garagem", "Vai pra garagem.", "vira a câmera para a garagem", "câmera na garagem", "aponta a câmera pra garagem, por favor", "gira a câmera até a garagem", "coloca a câmera na garagem", "manda a câmera para a posição garagem", "volta para a garagem"):
    x, f = foi(q); certo("camera: " + q, f == ["p1"] and x["via"] == "regra" and "Virando a câmera: Garagem." == x["resposta"], x)
x, f = foi("vira a câmera para o portão"); certo("apelido, e portao aqui e lugar", f == ["p2"], x)
for q in ("abre o portão", "acende a garagem", "liga a luz da garagem", "vai para as fotos", "vai pra próxima música", "abre a garagem"):
    x, f = foi(q, None); certo("nao mexe a camera: " + q, not f, x)
c = pedido.Conversa(agir.Agir(lambda *x: "ok", None, Motor(), SomFalso().aparelhos()))
x, f = foi("vira a câmera para o quintal", c=c); certo("duas cameras: pergunta", not f and x["pergunta"], x); x, f = foi("a dos fundos", c=c); certo("responde qual", f == ["p4"], x)
x, f = foi("vira a câmera dos fundos para o quintal"); certo("diz a camera", f == ["p4"], x)
x, f = foi("vira a câmera para a varanda", None); certo("posicao que nao existe", not f and "Não achei a posição varanda" in x["resposta"], x)
x = diz("vai para a garagem"); certo("ensaio nao vira", x["feito"][0].get("ensaio") and not Motor.foi, x)
Motor.erro = "A câmera não respondeu"; x, f = foi("vai para a garagem"); certo("conta a falha", x["resposta"] == "A câmera não respondeu." and not x["feito"][0]["ok"], x); Motor.erro = ""
vira = lambda n: [("virar_camera", {"posicao": n})]
x, f = foi("queria dar uma olhada em quem tá lá na garagem", vira("Garagem")); certo("pela IA", f == ["p1"], x)
for q, n in (("queria dar uma olhada lá fora", "Garagem"), ("clareia a luz da garagem com a câmera", "Garagem"), ("olha lá a varanda pra mim", "Varanda")):
    x, f = foi(q, vira(n)); certo("IA sem razao: " + q, not f, x)
for q in ("vai para a garagem", "vira a câmera para o quintal", "queria ver a garagem agora mesmo"):
    for o in ("alexa", "?"):
        x, f = foi(q, vira("Garagem"), origem=o); certo(f"{o} nao vira a camera: {q}", not f and not x["feito"] and not x["pergunta"], x)
print(certas, "certas,", erros, "erradas"); sys.exit(bool(erros))
