import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// o que ocupa espaco, e por onde liberar
Item { id: p; readonly property var m: arq.mapa
    Cabeca { id: cab; titulo: "Armazenamento"; sub: "Memória da caixinha"; onVoltou: arq.volta() }
    Txt { visible: !p.m.tipos; anchors.centerIn: parent; text: "Medindo…"; opacity: .7 }
    Rola { visible: !!p.m.tipos; y: cab.height; width: parent.width; height: parent.height - y
        Caixa { Item { width: 1; height: 6 } Row { spacing: 10; Txt { text: Math.round((p.m.usado || 0) * 100) + "%"; tam: 50; font.weight: Font.Light } Txt { text: "usados"; tam: 20; anchors.bottom: parent.bottom; anchors.bottomMargin: 12 } } Txt { text: p.m.txt || ""; tam: 14; opacity: .72 } Item { width: 1; height: 12 }
            Rectangle { width: parent.width; height: 16; radius: 8; clip: true; color: Qt.rgba(1, 1, 1, .14); Row { id: rb; anchors.fill: parent; spacing: 2; Repeater { model: (p.m.tipos || []).filter(x => x.parte > .004); Rectangle { required property var modelData; required property int index; height: 16; width: Math.max(4, rb.width * modelData.parte - 2); radius: index ? 3 : 8; color: T.de(modelData.t)[1] } } } } Item { width: 1; height: 8 }
            Repeater { model: p.m.tipos || []; Lin { required property var modelData; icone: T.de(modelData.t)[0]; cor: T.de(modelData.t)[1]; nome: modelData.n; seta: !!modelData.lugar && modelData.b > 0; onTocou: arq.vai(modelData.lugar); Txt { text: modelData.g; opacity: .85 } } } }
        Caixa { Txt { text: "Liberar espaço"; height: 36; verticalAlignment: Text.AlignVCenter; font.weight: Font.DemiBold }
            Lin { risco: false; icone: "delete"; cor: "#6B6485"; nome: "Esvaziar a lixeira"; sub: arq.lixo ? "Libera " + ((p.m.tipos || []).find(x => x.t === "lixo") || { g: "" }).g : "Já está vazia"; seta: true; onTocou: arq.vai("lixeira") }
            Lin { icone: "content_copy"; cor: "#3C8DE0"; nome: "Arquivos repetidos"; sub: "Confere o conteúdo, não só o nome"; seta: true; onTocou: arq.vai("repetidos") }
            Lin { icone: "unfold_more"; cor: "#E8622C"; nome: "Arquivos grandes"; sub: "Acima de 100 MB"; seta: true; onTocou: arq.vai("grandes") } } } }
