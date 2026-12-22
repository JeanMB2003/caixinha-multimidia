import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { spacing: 12
    Kronos1 {}
    Rotulo { text: "Dispositivo de entrada" }
    EntradaSom {}
    Caixa { Lin { nome: "Teste"; sub: hv.nivel >= 0 ? "Fale normalmente…" : "Mostra a altura da sua voz por 6 segundos"; BotaoTexto { height: 40; texto: hv.nivel >= 0 ? "Ouvindo" : "Testar"; destaque: true; onTocou: hv.mede() } }
        Lin { nome: "Ouvir como eu soo"; sub: hv.teste || "Grava 5 segundos e toca de volta"; BotaoTexto { height: 40; texto: "Gravar"; onTocou: hv.testa() } }
        Row { visible: hv.nivel >= 0; spacing: 4; bottomPadding: 12; Repeater { model: 24; Rectangle { required property int index; readonly property bool on: 20 * Math.log10(Math.max(.0001, hv.nivel)) > -48 + index * 2; width: (parent.parent.width - 23 * 4) / 24; height: 24; radius: 4; color: on ? index < 19 ? "#5DCAA5" : index < 22 ? "#EF9F27" : "#E24B4A" : Qt.rgba(1, 1, 1, .12) } } } }
    Caixa { Item { width: 1; height: 4 } Txt { text: "Sensibilidade do microfone"; tam: 16; font.weight: Font.DemiBold; height: 34; verticalAlignment: Text.AlignVCenter } Fichas { opcoes: [[0, "Baixa"], [1, "Normal"], [2, "Alta"], [3, "Máxima"]]; valor: hv.mic.boost; onMudou: v => hv.poeMic("boost", v) } Item { width: 1; height: 8 } }
    Caixa { visible: !!hv.v.agc; Item { width: 1; height: 4 } Txt { text: "Ganho automático"; tam: 16; font.weight: Font.DemiBold; height: 28; verticalAlignment: Text.AlignVCenter } Txt { text: "Aumenta sozinho quando a voz chega baixa"; tam: 13; opacity: .75; height: 26 }
        Fichas { opcoes: [[0, "Desligado"], [8, "Leve"], [16, "Médio"], [31, "Forte"]]; valor: hv.v.agc ? [0, 8, 16, 31].reduce((a, b) => Math.abs(b - hv.v.agc.v) < Math.abs(a - hv.v.agc.v) ? b : a) : 0; onMudou: v => hv.poe("agc", v) } Item { width: 1; height: 8 } }
    Caixa { visible: !!hv.v.ruido; DoHa { chave: "ruido"; nome: "Redução de ruído"; dica: "Tira ventilador e chiado"; rotulos: ({ Off: "Desligada", Low: "Leve", Medium: "Média", High: "Alta", Max: "Máxima" }) } } }
