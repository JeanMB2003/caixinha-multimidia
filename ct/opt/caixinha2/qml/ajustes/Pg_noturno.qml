import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { spacing: 12
    Caixa { Repeater { model: [["colorido", "Desligado", "Sempre com as cores do papel"], ["noturno", "Ligado", "Fundo escuro, sem papel de parede"], ["auto", "Sozinho à noite", "No horário abaixo"]]; Lin { required property var modelData; marca: true; marcada: est.c.modo === modelData[0]; nome: modelData[1]; sub: modelData[2]; onTocou: est.poe("modo", modelData[0]) } } }
    Caixa { visible: est.c.modo === "auto"
        Repeater { model: [["noite_ini", "Começa"], ["noite_fim", "Termina"]]; Lin { id: q; required property var modelData; readonly property int v: est.c[modelData[0]]; nome: modelData[1]; Redondo { icone: "remove"; tam: 40; onTocou: est.poe(q.modelData[0], q.v + 23) } Txt { width: 50; height: 40; text: q.v + "h"; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter } Redondo { icone: "add"; tam: 40; onTocou: est.poe(q.modelData[0], q.v + 1) } } } }
    Caixa { Lin { icone: "brightness_low"; cor: "#C27A10"; nome: "Baixar o brilho"; sub: "Volta sozinho quando o noturno acaba"; Chave { valor: !!aj.v.not_brilho; onMudou: v => aj.muda("not_brilho", v) } } Fichas { visible: !!aj.v.not_brilho; bottomPadding: 10; opcoes: [[1, "Mínimo"], [15, "15%"], [30, "30%"], [50, "50%"]]; valor: aj.v.not_brilho_pct; onMudou: v => aj.muda("not_brilho_pct", v) } }
    Caixa { Lin { icone: "thermostat"; cor: "#C2571A"; nome: "Tela mais quente"; sub: "Menos azul, cansa menos a vista"; Chave { valor: !!aj.v.not_quente; onMudou: v => aj.muda("not_quente", v) } } Fichas { visible: !!aj.v.not_quente; bottomPadding: 10; opcoes: [[1, "Pouco"], [2, "Médio"], [3, "Muito"]]; valor: aj.v.not_quente_nivel; onMudou: v => aj.muda("not_quente_nivel", v) } } }
