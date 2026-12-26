import QtQuick
Item { id: p; Cartaz {}
    Le { de: "alertas"; cada: 8000 }
    readonly property var itens: wd.alertas.filter(a => a.hoje && (w.cfg.quais === "tudo" || a.tipo === w.cfg.quais))
    readonly property int cabem: Math.max(1, Math.floor((height - 62) / 62))
    readonly property bool curto: width < 420      // estreito: o lugar desce para a linha de baixo, em vez de sair cortado
    WTxt { x: 18; y: 16; text: "Alertas de hoje"; t: 16; font.weight: Font.DemiBold; width: p.width - 80 }
    WTxt { visible: p.itens.length > 0; anchors.right: parent.right; anchors.rightMargin: 18; y: 16; text: p.itens.length > 49 ? "50+" : p.itens.length; t: 16; color: w.ac; font.weight: Font.DemiBold }
    WTxt { visible: !p.itens.length; x: 18; y: 54; width: p.width - 36; text: "Nada por enquanto"; t: 15; opacity: .7 }
    Column { x: 16; y: 52; width: p.width - 30
        Repeater { id: fm1; readonly property var de: p.itens.slice(0, p.cabem); model: de.length
            Item { id: li; required property int index; readonly property var modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ({}); width: parent.width; height: 62
                Rectangle { id: b; width: 40; height: 40; radius: 20; color: "#5B4BC4"; anchors.verticalCenter: parent.verticalCenter; WIcone { text: li.modelData.icone; tam: 22; color: "white"; anchors.centerIn: parent } }
                Column { x: 54; width: parent.width - 54 - 52; anchors.verticalCenter: parent.verticalCenter
                    WTxt { width: parent.width; text: li.modelData.nome + (p.curto ? "" : " · " + li.modelData.local); t: 15; font.weight: Font.DemiBold }
                    WTxt { width: parent.width; text: li.modelData.hora + " · " + (p.curto ? li.modelData.local : li.modelData.dura); wrapMode: p.curto ? Text.Wrap : Text.NoWrap; maximumLineCount: p.curto ? 2 : 1; t: 13; opacity: .75 } }
                WBotao { visible: !!li.modelData.clipe; icone: "play_arrow"; tam: 42; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; onTocou: raiz.tocaClipe(li.modelData) } } } } }
