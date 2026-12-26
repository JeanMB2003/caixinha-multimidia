import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { spacing: 12; Puxa { cada: 5000; f: () => con.lePcs() }
    Rotulo { text: "Telinha" }
    Caixa { Lin { icone: "smartphone"; cor: "#5A4BC0"; nome: "Mesmo papel e cores daqui"; sub: "Desligado, ela usa o que foi escolhido nela"; Chave { valor: sis.telinhaIgual; onMudou: v => sis.poeTelinha(v) } } }
    Rotulo { text: "Computadores" }
    Caixa { Repeater { id: r; readonly property var de: con.pcs; model: de.length; Lin { id: li; required property int index; readonly property var modelData: r.de[index] || r.de[r.de.length - 1] || ({}); icone: "computer"; cor: modelData.on ? "#1F9D63" : "#5F5A60"; nome: modelData.nome; sub: modelData.on ? "Ligado agora" : "Desligado"
            BotaoTexto { height: 40; texto: "Esquecer"; onTocou: raiz.pergunta("Esquecer " + li.nome + "?", "O app dele para de controlar a caixinha até parear de novo.", "Esquecer", () => con.tiraPc(li.modelData.id)) } } }
        Lin { visible: !r.count; nome: "Nenhum computador"; sub: "Instale o app da Caixinha no Windows e peça para parear" }
        Lin { icone: "link"; cor: "#0E9BC4"; nome: "Link da Casa"; sub: "Para um PC que só vai usar a Casa e as câmeras"; BotaoTexto { height: 40; texto: "Gerar"; onTocou: par.linkCasa() } } } }
