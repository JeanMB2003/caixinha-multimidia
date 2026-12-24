"""O que o Whisper escreve para cada pedido e o que as regras entendem. Voz do Piper; nao aciona nada e nao toca som. Precisa da IA."""
import array
import os
import sys

A = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [A, os.path.join(A, "../../ct/opt/quiron")]
import aparelhos  # noqa: E402
import luzes  # noqa: E402
import regras  # noqa: E402
import wyoming  # noqa: E402
from casa_falsa import SomFalso, meus  # noqa: E402

LS, ap = luzes.das({"meus": meus()}), SomFalso().aparelhos()
ruins = 0
for q, quer in {"Conecta na HT-S400.": "HT-S400", "Conectar HT S quatrocentos.": "HT-S400", "Liga a soundbar.": "HT-S400", "Conecta a barra de som.": "HT-S400", "Muda a saída para a caixa de som.": "Caixas de som", "Muda a saída para HT-S400.": "HT-S400", "Desconecta o Bluetooth.": "desconectar",
                "Ativar modo descanso.": "descanso_ligar", "Ativa o modo noturno.": "noturno_ligar", "Desativa o modo noturno.": "noturno_desligar", "Troca o papel de parede.": "papel_de_parede_aleatorio", "Coloca um papel de parede aleatório.": "papel_de_parede_aleatorio", "Ativa o não perturbe.": "nao_perturbe_ligar",
                "Ativa o modo música.": "modo_musica_abrir", "Volta para a tela inicial.": "inicio", "Abre o WhatsApp.": "abrir_app", "Tira um print da tela.": "foto_da_tela", "Apaga a tela.": "apagar_tela"}.items():
    rate, pcm, _ = wyoming.fala(q)
    a = array.array("h", pcm)
    b = array.array("h", [a[min(len(a) - 1, int(i * rate / 16000))] for i in range(int(len(a) * 16000 / rate))]).tobytes()
    t = wyoming.transcreve(bytes(9600) + b + bytes(16000), 16000)
    r = (regras.entende(t, LS) or [{}])[0]
    n, x = r.get("faz", ("", {}))
    veio = x.get("o_que") or n
    if n == "saida_de_som":
        e = ap.servico()
        veio = x["quer"] if x["quer"] != "usar" else (aparelhos.Aparelhos.acha(x["aparelho"], e["saidas"], ap._bluez()[1]) or {}).get("nome", "?")
    ruins += veio != quer
    print("ok  " if veio == quer else "ERRO", repr(q), "ouviu", repr(t), "->", veio or r)
print(ruins, "erradas")
sys.exit(bool(ruins))
