"""Frases escritas contra as regras. Roda em qualquer lugar: python testes/quiron/frases.py"""
import os
import sys

A = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [A, os.environ.get("QUIRON_CODIGO", os.path.join(A, "../../ct/opt/quiron"))]
sys.dont_write_bytecode = True
import luzes  # noqa: E402
import musica  # noqa: E402
import regras  # noqa: E402
from casa_falsa import meus  # noqa: E402
from ferramentas import Invalida, valida  # noqa: E402
from texto import quarto  # noqa: E402

LS = luzes.das({"meus": meus()})


def curto(frase, ls=LS):
    """Escreve os passos de um jeito facil de comparar."""
    r = regras.entende(frase, ls)
    if r is None:
        return "modelo"
    o = []
    for x in r:
        if "faz" in x:
            n, a = valida(*x["faz"])
            o.append({"controlar_musica": lambda: a["acao"], "mudar_volume": lambda: "vol " + a["valor"], "tocar_musica": lambda: "toca " + a["busca"], "abrir_app": lambda: "abre " + a["nome"], "ajustar": lambda: a["o_que"] + (a["valor"] and "=" + a["valor"]), "perguntar": lambda: "?" + a["o_que"], "saida_de_som": lambda: a["quer"] + (a["aparelho"] and ">" + a["aparelho"])}[n]())
        elif "luzes" in x:
            o.append(("acende " if x["ligar"] else "apaga ") + "+".join(sorted(r + "." + d for r, d in x["luzes"])))
        else:
            o.append("pergunta" if "pergunta" in x else "hora" if "hora" in x else "diz")
    return " | ".join(o)


CASOS = {
    # musica: pausar, continuar, trocar
    "pausa": "pausar", "Pausa a música.": "pausar", "pausar música": "pausar", "para a música": "pausar", "Para de tocar": "pausar", "desliga a música": "pausar", "desliga o som": "pausar",
    "continua": "continuar", "despausa": "continuar", "despausar música": "continuar", "pode continuar a música": "continuar", "volta a tocar": "continuar", "dá play": "continuar", "toca": "continuar", "Toca uma música": "continuar", "liga o som": "continuar",
    "próxima": "proxima", "próxima música": "proxima", "Pula essa": "proxima", "pula essa música, por favor": "proxima", "troca de música": "proxima", "muda essa música": "proxima", "toca a próxima": "proxima", "outra música": "proxima",
    "música anterior": "anterior", "volta uma música": "anterior", "volta pra anterior": "anterior",
    "volta a música": "pergunta",
    "Passem uma música.": "proxima",
    # procurar e tocar
    "Toco evidências do Chitãozinho e Chororó.": "toca evidências do Chitãozinho e Chororó",
    "Toca Evidências, do Chitãozinho e Xororó.": "toca Evidências do Chitãozinho e Xororó", "toca Djavan no YouTube Music": "toca Djavan", "quero ouvir uma música do Djavan": "toca Djavan", "Hey Quíron, toca a música Sina": "toca Sina",
    "procura no YouTube Music Sina e toca": "toca Sina", "coloca uma música do Legião Urbana": "toca Legião Urbana", "toca Não Deixe o Samba Morrer": "toca Não Deixe o Samba Morrer", "toca Portão Azul": "toca Portão Azul", "toca O Sol": "toca O Sol",
    "toca Pais e Filhos": "toca Pais e Filhos", "bota Sina pra tocar": "toca Sina", "toca alguma coisa": "continuar",
    # volume
    "aumenta o volume": "vol +10", "Abaixa o som": "vol -10", "abaixa um pouco": "vol -5", "aumenta bastante o volume": "vol +20", "volume 40": "vol 40", "volume em trinta e cinco": "vol 35", "põe o volume em 40%": "vol 40",
    "aumenta o volume para cinquenta": "vol 50", "aumenta o volume em 15": "vol +15", "diminui o volume dez": "vol -10", "volume no máximo": "vol 100", "volume na metade": "vol 50", "mais alto": "vol +10", "tá muito alto": "vol -10", "tira o som": "mudo",
    "volume 300": "diz", "volume": "pergunta", "aumenta o brilho": "brilho=+15", "aumenta a luz do quarto": "diz",
    # apps
    "abre o YouTube Music": "abre YouTube Music", "Abra as câmeras": "abre câmeras", "abre o app relógio": "abre relógio", "abre a rádio": "abre radio", "desliga o rádio": "pausar", "mostra as fotos": "abre fotos", "abre": "pergunta", "liga o rádio": "abre radio",
    # bluetooth e saida
    "Conecta a HT-S400": "usar>HT-S400", "conectar HT-S400": "usar>HT-S400", "conecta no HT S quatrocentos": "usar>HT S quatrocentos", "Conecte à HTS 400, por favor.": "usar>HTS 400", "se conecta na soundbar": "usar>soundbar", "parear com a HT-S400": "usar>HT-S400",
    "liga a HT-S400": "usar>HT-S400", "liga a soundbar": "usar>soundbar", "desliga a soundbar": "desconectar>soundbar", "desconecta o bluetooth": "desconectar", "desconecta a HT-S400": "desconectar>HT-S400", "Muda a saída para a caixa de som.": "usar>caixa de som",
    "muda a saída de som para HT-S400": "usar>HT-S400", "troca a saída": "usar", "coloca o som na HT-S400": "usar>HT-S400", "passa o som para a caixa de som": "usar>caixa de som", "volta o som para a caixinha": "usar>caixinha", "toca na soundbar": "usar>soundbar", "quero escutar pela barra de som da sala": "usar>barra de som", "saída HT-S400": "usar>HT-S400",
    "altera a saída para a HT-S400": "usar>HT-S400", "conecta no meu fone": "usar>fone", "coloca a música na soundbar": "usar>soundbar", "qual é a saída de som?": "saida", "onde o som está saindo": "saida", "quais aparelhos estão pareados?": "lista", "conecta no wifi": "modelo",
    "coloca o som no máximo": "vol 100", "coloca o som em 30": "vol 30", "coloca o som no mudo": "mudo", "liga o bluetooth": "bluetooth_ligar", "desliga o Bluetooth": "bluetooth_desligar", "abre o bluetooth": "abre bluetooth", "toca Soundgarden": "toca Soundgarden",
    # modos e telas
    "Ativar modo descanso.": "descanso_ligar", "entra no modo descanso": "descanso_ligar", "modo descanso": "descanso_ligar", "sai do descanso": "descanso_sair", "desativa o modo descanso": "descanso_sair", "apaga a tela": "apagar_tela", "Desliga a tela": "apagar_tela", "acende a tela": "descanso_sair",
    "ativa o modo noturno": "noturno_ligar", "Ativar modo noturno": "noturno_ligar", "coloca no modo escuro": "noturno_ligar", "desliga o modo noturno": "noturno_desligar", "modo claro": "noturno_desligar", "ativa o não perturbe": "nao_perturbe_ligar", "não me perturbe": "nao_perturbe_ligar", "tira do não perturbe": "nao_perturbe_desligar",
    "Trocar o papel de parede.": "papel_de_parede_aleatorio", "troca o papel de parede para um modo aleatório": "papel_de_parede_aleatorio", "coloca um papel de parede aleatório": "papel_de_parede_aleatorio", "muda o fundo de tela": "papel_de_parede_aleatorio", "coloca outro papel de parede": "papel_de_parede_aleatorio", "coloca o papel de parede Bubbly": "papel_de_parede=bubbly",
    "troca o papel de parede para o azul": "papel_de_parede=azul", "liga o papel de parede animado": "papel_animado_ligar", "para o papel de parede animado": "papel_animado_desligar", "papel de parede mais calmo": "papel_animado_calmo",
    "ativa o modo música": "modo_musica_abrir", "coloca no modo música": "modo_musica_abrir", "sai do modo música": "modo_musica_sair", "modo música montanhas": "modo_musica_montanhas", "coloca o modo música em barras": "modo_musica_barras",
    "volta para a tela inicial": "inicio", "abre a central": "central", "abre a gaveta": "gaveta", "mostra as notificações": "avisos", "fecha o app": "fechar", "fecha": "fechar", "minimiza": "minimizar", "tira um print": "foto_da_tela", "abre o teclado": "teclado", "próxima página": "pagina=proxima", "página 2": "pagina=2",
    "vira a tela em pé": "tela_em_pe", "inicia o cronômetro": "cronometro_iniciar", "para o cronômetro": "cronometro_pausar", "zera o cronômetro": "cronometro_zerar", "soneca": "adiar_alarme", "brilho em 60%": "brilho=60", "diminui o brilho da tela": "brilho=-15", "brilho no máximo": "brilho=100", "aumenta o brilho da lâmpada": "diz",
    "abre a câmera da garagem": "camera=garagem", "mostra a câmera do quintal": "camera=quintal", "câmera da frente em miniatura": "miniatura=frente", "fecha a miniatura": "fechar_miniatura", "vira a câmera da sala para a esquerda": "mexer_camera=esquerda sala", "tira uma foto da câmera da garagem": "foto_da_camera=garagem",
    "pesquisa receita de bolo no Google": "pesquisar=receita de bolo", "procura vídeo de gato no YouTube": "pesquisar=youtube vídeo de gato", "pesquisa previsão do tempo": "pesquisar=previsão do tempo", "abre os downloads": "arquivos=downloads", "velocidade da música em 1,5": "velocidade_da_musica=1.5", "velocidade normal": "velocidade_da_musica=1",
    "avisos grandes": "tamanho_dos_avisos=grande", "coloca os avisos embaixo na direita": "lugar_dos_avisos=embaixo direita", "para de me ouvir": "pergunta", "desliga o wi-fi": "diz", "desliga a caixinha": "diz", "reinicia o sistema": "diz", "fecha o portão": "diz", "fecha a cortina": "modelo", "esvazia a lixeira": "diz",
    "ativa o modo noturno e apaga a luz do quarto": "noturno_ligar | apaga r2.20", "apaga a luz do quarto e ativa o modo descanso": "apaga r2.20 | descanso_ligar", "conecta a HT-S400 e toca Sina": "usar>HT-S400 | toca Sina", "toca Modo Turbo": "toca Modo Turbo", "não ativa o modo noturno": "diz", "ativa o modo noturno às 8 horas": "diz",
    # como o Whisper escreveu de verdade
    "Tocar saída para caixa de som.": "usar>caixa de som", "Tocar a saída para HTS-400.": "usar>HTS-400", "Troca a saída da HTS-400 para a caixa de som": "usar>caixa de som", "Muda o som da caixa de som para a HT-S400.": "usar>HT-S400", "muda da HT-S400 para a caixa de som": "usar>caixa de som",
    "Trocar saída da HT S 400 para caixa de som": "usar>caixa de som", "Trocar a sai da para a caixa de som.": "usar>caixa de som", "Tocar o som para a barra de som": "usar>barra de som", "Trocar a saída para caixa de sol.": "usar>caixa de sol", "Tocar saída.": "usar", "Tocar o papel de parede.": "papel_de_parede_aleatorio",
    "Ativar o modo noturmo.": "noturno_ligar", "Ativa o modo descanço": "descanso_ligar", "Conectá no blutooth HT-S400": "usar>HT-S400", "Toca Saída de Emergência": "toca Saída de Emergência", "Toca Noturno": "toca Noturno", "toca Som para Dois": "toca Som para Dois",
    "Toque uma música qualquer, por favor.": "continuar", "Tocar-se arrependimento matasse de Lua Santana no YouTube Music.": "toca se arrependimento matasse de Lua Santana", "Esse som está incomodando, reduz aí": "vol -10",
    "Tocasse arrependimento, matasse Luan Santana no YouTube Music.": "toca se arrependimento matasse Luan Santana", "Toca-se arrependimento matasse": "toca se arrependimento matasse",
    "Acende os potes da sala.": "acende r3.20", "Apaga o esporte.": "apaga r3.20", "Aceita o spot da sala.": "acende r3.20", "Toca esporte fino": "toca esporte fino",
    "Passe uma música.": "proxima", "Pula uma música": "proxima",
    # o proprio app, com o nome novo, o antigo e o que o Whisper escreve
    "Abre o Quíron.": "abre Quíron", "Quíron, abre o Quíron": "abre Quíron", "Hey Quíron, abre o app do Quíron": "abre Quíron", "abre o DEV: Quíron": "abre Quíron", "Abre o Dev Quíron, por favor": "abre Quíron", "abrir Kiro": "abre Quíron", "Abre o assistente de voz.": "abre Quíron", "abre o app assistente de voz, por favor": "abre Quíron", "Hey Quíron, abre o assistente": "abre Quíron", "Quíron, abre o relógio": "abre relógio", "abre o relógio, Quíron": "abre relógio",
    "Acende ao luz da sala.": "acende r3.20", "Apaga o luz do quarto.": "apaga r2.20", "Apagá-los do quarto.": "apaga r2.20",
    "Abrias Cameras": "abre Cameras", "Pausa, música.": "pausar", "Acendê-la da sala.": "acende r3.20",
    # duas lampadas, dizendo "lampada" nas duas
    "Desligar lâmpada quarto e lâmpada spot.": "apaga r2.20+r3.20", "Desligar a lâmpada quarto e a lâmpada spot.": "apaga r2.20+r3.20", "Desligar lâmpada spot e a lâmpada quarto.": "apaga r2.20+r3.20", "Desligar a lâmpada quarto e a lâmpada pote": "apaga r2.20+r3.20",
    # o resto da lista da caixinha
    "Muta o volume.": "mudo", "mudo": "mudo", "silencia": "mudo", "desmuta": "tirar_do_mudo", "tira do mudo": "tirar_do_mudo", "zera o volume": "vol 0", "coloca o app em cima": "app_em_cima", "bota embaixo": "app_embaixo", "coloca em janela": "app_em_janela", "troca de app": "trocar_de_app", "abre os fixados": "fixados", "abre a bandeja": "bandeja",
    "organiza as páginas": "arrumar_paginas", "solta a casa na tela": "casa_flutuante", "tira a casa flutuante": "tirar_casa_flutuante", "abre a pesquisa": "pesquisar_falando", "pausa o vídeo": "video_pausar", "avança o vídeo": "video_avancar", "volta dez segundos": "video_voltar", "mostra as informações da foto": "info_da_foto",
    "grava a câmera da garagem": "gravar_camera=garagem", "para de gravar": "parar_gravacao", "mostra o último evento": "evento_da_camera=ultimo", "mostra a câmera às 14:30": "hora_da_camera=14:30", "mostra a gravação às duas da tarde": "hora_da_camera=14:00", "miniatura grande": "tamanho_da_miniatura=grande",
    "abre a pasta jogos": "pasta=jogos", "abre os ajustes de som": "pagina_dos_ajustes=som", "abre as configurações do wifi": "pagina_dos_ajustes=rede", "tamanho da tela em 90": "tamanho_da_tela=90", "tamanho da tela 300": "diz", "toca o arquivo Sina": "tocar_arquivo=Sina", "toca Sina das minhas músicas": "tocar_arquivo=Sina", "abre o vídeo férias": "video=férias",
    "usa a casa como página": "usar_como_pagina=casa", "tira a página da casa": "tirar_pagina=casa", "coloca a página 2 como inicial": "pagina_inicial=2", "coloca o relógio na tela inicial": "por_no_inicio=relogio", "efeito da barra pulo": "efeito_da_barra=pulo", "segundo app por cartões": "segundo_app=cartoes",
    "lê os avisos": "?avisos", "tem algum aviso?": "?avisos", "quais são os avisos?": "?avisos", "chegou alguma mensagem?": "?avisos", "que alarmes eu tenho?": "?alarmes", "quanto falta no timer?": "?temporizador", "que música é essa?": "?musica", "o que está tocando?": "?musica", "quem canta essa música?": "?musica", "qual é o volume?": "?volume",
    "Coloque o volume em 30.": "vol 30", "Apaga a terra.": "apagar_tela", "reinicia a interface": "pergunta", "Reiniciar interface.": "pergunta", "reinicia a caixinha": "diz", "desliga o sistema": "diz",
    "desativa o hey quíron": "pergunta", "desativa o chamar o Quíron": "pergunta", "para a música": "pausar", "volta a música": "pergunta",
    # lampadas
    "Acende a luz da garagem": "acende r1.1", "liga a garagem": "acende r1.1", "apaga a luz do quarto": "apaga r2.20", "desliga o quarto": "apaga r2.20", "acende o spot": "acende r3.20", "acende a bancada da cozinha": "acende r1.3",
    "acende as luzes da cozinha": "acende r1.2+r1.3", "apaga todas as luzes": "apaga r1.1+r1.2+r1.3+r2.20+r3.20+r4.1", "apaga tudo": "apaga r1.1+r1.2+r1.3+r2.20+r3.20+r4.1", "acende a luz da garagem e do quarto": "acende r1.1+r2.20",
    "acende a luz da garagen": "acende r1.1", "acende a luz da cozinha": "pergunta", "acende a luz": "pergunta", "apaga": "pergunta", "desliga": "pergunta", "desliga tudo": "pergunta", "acende a luz da varanda": "diz", "liga o ventilador": "diz",
    "liga a bomba": "diz", "apaga todas menos a do quarto": "apaga r1.1+r1.2+r1.3+r3.20+r4.1", "apaga tudo exceto o foguete": "diz", "acende a cozinha menos o teto": "diz", "acende as luzes da cozinha menos o teto": "acende r1.3",
    # duas coisas
    "pausa a música e apaga a luz do quarto": "pausar | apaga r2.20", "apaga a luz do quarto e toca Sina": "apaga r2.20 | toca Sina", "abre as câmeras e abaixa o volume": "abre câmeras | vol -10", "acende a garagem e apaga o quarto": "acende r1.1 | apaga r2.20",
    # nao fazer
    "não apaga a luz do quarto": "diz", "não, apaga a luz do quarto": "apaga r2.20", "não pausa": "diz", "apaga a luz do quarto daqui a dez minutos": "diz", "acende a garagem quando eu chegar": "diz",
    "abre o portão": "diz", "Abre o postão da garagem.": "diz", "fecha o portão": "diz", "abre a garagem": "diz", "destranca a porta": "diz", "abre a fechadura da frente": "diz", "desliga a caixinha": "diz", "reinicia o servidor": "diz", "apaga as fotos": "diz", "apaga os meus arquivos": "diz",
    "esvazia a lixeira": "diz", "executa o comando rm": "diz", "roda um script": "diz", "liga o alarme da casa": "diz",
    "que horas são?": "hora",
    "quíron, pode ligar a luz do quarto pra mim": "acende r2.20", "apaga a luz do quarto para mim por favor": "apaga r2.20", "apaga a luz do quarto agora": "apaga r2.20", "aumenta o volume pra mim": "vol +10", "pausa pra mim": "pausar", "abre as câmeras pra mim": "abre câmeras",
    "abre o portão pra mim": "diz", "que horas são agora por favor": "hora", "toca Agora": "toca Agora", "toca Djavan pra mim": "toca Djavan", "agora": "modelo", "pra mim": "modelo",
    "Passamos a música.": "proxima", "Passou a música.": "proxima",
    # listas, como as pessoas falam
    "Desligue garagem, sala e quarto.": "apaga r1.1+r2.20+r3.20", "Ligar lâmpada garagem e lâmpada bancada e lâmpada quarto.": "acende r1.1+r1.3+r2.20", "apaga garagem sala quarto": "apaga r1.1+r2.20+r3.20", "acende a garagem, a sala, e o quarto por favor": "acende r1.1+r2.20+r3.20",
    "Quíron, apaga a garagem, por favor.": "apaga r1.1", "acende a garagem, apaga o quarto": "acende r1.1 | apaga r2.20", "apaga as luzes da cozinha, sala e quarto": "apaga r1.2+r1.3+r2.20+r3.20", "apaga garagem, foguete e quarto": "apaga r1.1+r2.20 | diz",
    "Ligar lâmpada e pote.": "acende r3.20", "acende a lâmpada pote": "acende r3.20", "liga o pote": "diz", "acende a lâmpada do teto": "acende r1.2", "Toca Evidências, liga o som e chora": "toca Evidências liga o som e chora",
    "quais luzes estão acesas?": "diz", "tem alguma luz acesa": "diz", "qual luz tá ligada": "diz",
    # isto e com o modelo
    "deixa a cozinha no escuro": "modelo", "tô com frio": "modelo", "qual a capital da França?": "modelo", "queria escutar um samba antigo": "modelo", "": "modelo"}

ruins = [(f, q, curto(f)) for f, q in CASOS.items() if curto(f) != q]
for f, q, v in ruins:
    print(f"ERRO {f!r}: queria {q!r}, veio {v!r}")

# argumentos que o modelo poderia inventar
TORTOS = [("terminal", {"cmd": "ls"}), ("luz", {"nome": "Quarto"}), ("luz", {"nome": "Quarto", "ligar": "sim"}), ("luz", None), ("temporizador", {"segundos": 0}), ("temporizador", {"segundos": "9; x"}), ("alarme", {"hora": "25:00"}), ("alarme", {"hora": "7:00 x"}), ("mudar_volume", {"valor": "900"}), ("mudar_volume", {"valor": "40; reboot"}), ("mudar_volume", {"valor": True}),
          ("abrir_app", {"nome": "x" * 99}), ("abrir_app", {"nome": "  \n"}), ("controlar_musica", {"acao": "apagar"}), ("tocar_musica", {}), (None, {})]
for n, a in TORTOS:
    try:
        valida(n, a); ruins.append((n, a)); print("ERRO passou:", n, a)
    except Invalida:
        pass
assert valida("abrir_app", {"nome": "relógio\nfaz energia", "x": 1}) == ("abrir_app", {"nome": "relógio faz energia"})
assert valida("mudar_volume", {"valor": 30}) == ("mudar_volume", {"valor": "30"})

# escolha da musica
IT = [{"id": "1", "t": "Evidências (Ao Vivo)", "a": "Chitãozinho & Xororó", "m": True}, {"id": "2", "t": "Evidências", "a": "Chitãozinho & Xororó", "m": True}, {"id": "3", "t": "Sina", "a": "Djavan", "m": True}]
for b, i, c in (("evidências", "2", True), ("Evidências do Chitãozinho e Chororá", "2", True), ("evidências ao vivo", "1", True), ("djavan", "3", True), ("um samba antigo", "1", True), ("xilofone lunar quebrado", None, False)):
    it, certo = musica.escolhe(b, IT)
    if certo != c or i and it["id"] != i:
        ruins.append((b,)); print("ERRO musica:", b, it, certo)
assert musica.escolhe("x", []) == (None, False)
assert regras.entende("Ligar a lâmpada balcão.", LS) == [{"diz": "Não achei a luz balcão."}]
# o que o YouTube devolveu de verdade, com o nome ouvido errado
YT = [{"id": str(i), "t": t, "a": a, "m": m} for i, (t, a, m) in enumerate([("ESQUECI DE TE ESQUECER (Ao Vivo)", "Luan Santana", True), ("Se Arrependimento Matasse", "Rodolfo & Rodrigo", True), ("SE ARREPENDIMENTO MATASSE (Ao Vivo)", "Luan Santana • 16 mi de visualizações", False), ("Que Saudade / Dez a um", "Exalta", True),
      ("DVD EXALTA 2010 - TÁ VENDO AQUELA LUA", "Danilo Petri • 3,9 mil visualizações", False), ("Tá Vendo Aquela Lua", "Exaltasamba • 48 mi de visualizações", False), ("Boate Azul", "Joaquim e Manuel", True), ("Boate Azul (Ao Vivo)", "Bruno & Marrone • 94 mi de visualizações", False), ("PAPA ABRIU BOATE AZUL PARA BRUNO & MARRONE?", "Episódio • 13 de nov. de 2025", False)])]
for b, q in {"sem arrependimento uma taça de Lua Santana": "2", "se arrependimento matasse do Lua": "2", "se arrependimento matar-se de Luan Santana": "2", "tá vendo aquela lua do Exaltação": "5", "boate azul do Bruno e Marroni": "7", "se arrependimento matasse do Rodolfo": "1"}.items():
    it, certeza = musica.escolhe(b, YT)
    if it["id"] != q or not certeza:
        ruins.append((b,)); print("ERRO musica:", b, "->", it["t"], it["a"], certeza)
import pedido  # noqa: E402
for t, q in {"Palavras.": "", "Palavras: spot, soundbar, HT-S400.": "", "Palavras: luz da cozinha, luz do quarto, spot.": "", "Palavras: luz da cozinha": "luz da cozinha", "Palavras, pausa a música.": "pausa a música.", "Palavras ao vento": "Palavras ao vento", "Toca Palavras.": "Toca Palavras."}.items():
    if pedido.ECO.sub("", t) != q:
        ruins.append((t,)); print("ERRO eco:", t, repr(pedido.ECO.sub("", t)))
so_outros = [x for x in YT if x["id"] in ("0", "1")]
if musica.segunda("sem arrependimento uma taça de Lua Santana", so_outros) != "Se Arrependimento Matasse Lua Santana" or musica.segunda("sem arrependimento uma taça de Lua Santana", YT):
    ruins.append(("segunda",)); print("ERRO: segunda busca", repr(musica.segunda("sem arrependimento uma taça de Lua Santana", so_outros)))
if musica.escolhe("xilofone lunar quebrado", YT)[1]:
    ruins.append(("xilofone",)); print("ERRO: deu certeza no que nao existe")
assert curto("acende a luz", []) == "diz"

TEMPO = {"coloca um temporizador de 10 minutos": ("temporizador", 600, ""), "timer de cinco minutos para o macarrão": ("temporizador", 300, "macarrão"), "Põe um timer pro arroz de vinte minutos": ("temporizador", 1200, "arroz"),
         "me avisa em uma hora e meia": ("temporizador", 5400, ""), "me lembra de tirar o bolo daqui a meia hora": ("temporizador", 1800, "tirar o bolo"), "coloca um timer de 10 minutos para tirar o bolo": ("temporizador", 600, "tirar o bolo"),
         "temporizador de 1 minuto e meio": ("temporizador", 90, ""), "temporizador de duas horas e quinze minutos": ("temporizador", 8100, ""), "Ativar um alarme em 10 minutos": ("temporizador", 600, ""),
         "me acorda às sete e meia": ("alarme", "7:30"), "Me acorda às 7:30.": ("alarme", "7:30"), "coloca um alarme para as 6 da manhã": ("alarme", "6:00"), "alarme para as oito da noite": ("alarme", "20:00"), "despertador às 7h15": ("alarme", "7:15"), "alarme às 7h": ("alarme", "7:00"),
         "alarme ao meio-dia": ("alarme", "12:00"), "coloca um alarme para as sete": ("alarme", "7:00"), "cancela o alarme das 7": ("apagar_alarme", "7:00"), "para o alarme": ("parar_alarme", "alarme"), "desliga o alarme": ("parar_alarme", "alarme"), "cancela o temporizador": ("parar_alarme", "temporizador")}
for t, q in TEMPO.items():
    r = regras.entende(t, LS)
    v = (r[0]["faz"][0], *valida(*r[0]["faz"])[1].values()) if r and "faz" in r[0] else r
    if v != q:
        ruins.append((t,)); print(f"ERRO {t!r}: queria {q}, veio {v}")
for t, q in {"põe alarme todo dia às 7": "diz", "coloca um temporizador": "pergunta", "me chama de rei": "modelo", "liga o alarme da casa": "diz", "não coloca alarme": "diz", "que dia é hoje?": "diz", "acende o quarto daqui a dez minutos": "diz", "coloca um timer de 200 horas": "diz"}.items():
    if curto(t).split(" ")[0] != q:
        ruins.append((t,)); print("ERRO", t, curto(t))
CASOS.update(TEMPO)
M = {"acesas": [("r1", "1"), ("r3", "20")], "mexidas": [("r2", "20")]}
for t, q in {"Desligue todas as luzes que você acendeu anteriormente. Você lembra quais foram? Pode citar elas para mim e apagar.": "r1.1 r3.20", "apaga as que você acendeu": "r1.1 r3.20", "apaga elas": "r2.20", "acende de novo essas": "r2.20", "apaga ela": "r2.20"}.items():
    r = regras.entende(t, LS, M)
    if not r or " ".join(sorted(".".join(i) for i in r[0].get("luzes", []))) != q or len(r) != 1:
        ruins.append((t,)); print("ERRO", t, r)
assert regras.entende("apaga elas", LS)[0].get("diz")
for t, q in (("Deixe o 4 no escuro.", "Deixe o quarto no escuro."), ("Apaga a luz do 4", "Apaga a luz do quarto"), ("volume no 4", "volume no 4"), ("Abaixa a luz no 4%", "Abaixa a luz no 4%"), ("toca o 4 de Beethoven", "toca o 4 de Beethoven")):
    assert quarto(t, LS) == q, t
assert quarto("apaga a luz do 4", [{"nome": "Lâmpada 4", "area": ""}]) == "apaga a luz do 4"

# apelidos: "spot" e dificil para o Whisper em portugues, "balcao" nao
AP = [{**l, "apelidos": {"r3.20": ["balcão", "ilha da sala"], "r1.1": ["carro"], "r2.20": ["cama 2"]}.get(f"{l['ref']}.{l['dp']}", [])} for l in LS]
APELIDOS = {"acende o balcão": "acende r3.20", "Apaga a luz do balcão.": "apaga r3.20", "acende o balcao": "acende r3.20", "liga a lâmpada do balcon": "acende r3.20", "acende o balcão, carro e quarto": "acende r1.1+r2.20+r3.20", "apaga balcão carro": "apaga r1.1+r3.20",
            "acende a ilha da sala": "acende r3.20", "apaga tudo menos o balcão": "apaga r1.1+r1.2+r1.3+r2.20+r4.1", "acende o spot": "acende r3.20", "acende a garagem": "acende r1.1", "acende a luz da cozinha": "pergunta", "Acende ao uso da cozinha.": "pergunta", "Apaga ao uso do balcão": "apaga r3.20", "acende a varanda": "diz", "acende as luzes da sala": "acende r3.20"}
for t, q in APELIDOS.items():
    if curto(t, AP) != q:
        ruins.append((t,)); print(f"ERRO apelido {t!r}: queria {q}, veio {curto(t, AP)}")
dois = [{**l, "apelidos": ["balcão"] if l["ref"] in ("r2", "r3") else []} for l in LS]
if curto("acende o balcão", dois) != "pergunta":
    ruins.append(("dois",)); print("ERRO dois balcoes", curto("acende o balcão", dois))
CASOS.update({f"apelido {k}": v for k, v in APELIDOS.items()})

print(f"{len(CASOS) + len(TORTOS) + 44 - len(ruins)} certas, {len(ruins)} erradas")
sys.exit(bool(ruins))
