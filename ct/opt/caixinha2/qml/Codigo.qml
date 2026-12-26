import QtQuick
// codigo de pareamento: Home Assistant, app do Windows ou Bluetooth
Item { id: c; anchors.fill: parent; readonly property var p: par.pedido; readonly property bool aberto: !!p.tipo; visible: aberto; onAbertoChanged: if (aberto) { descansa.fecha(); raiz.central = false }
    Rectangle { anchors.fill: parent; color: "#A0000000" } MouseArea { anchors.fill: parent }
    Rectangle { width: 520; height: co.height + 60; radius: 32; anchors.centerIn: parent; color: raiz.painel; border.width: 1; border.color: Qt.rgba(1, 1, 1, .15)
        Column { id: co; x: 30; y: 30; width: parent.width - 60; spacing: 16
            Icone { anchors.horizontalCenter: parent.horizontalCenter; tam: 52; color: raiz.realce; text: ({ pc: "computer" })[c.p.tipo] || "bluetooth_searching" }
            Txt { width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone; horizontalAlignment: Text.AlignHCenter; tam: 18; text: c.p.link ? "No app do Windows, abra a Casa e cole ou digite este link:" : c.p.tipo === "pc" ? "O computador “" + c.p.aparelho + "” quer " + (c.p.modo === "casa" ? "usar só a Casa e as câmeras" : "controlar esta caixinha") + ".\nDigite este código nele (vale 3 minutos):" : c.p.codigo ? "Parear com “" + c.p.aparelho + "”?\nConfira se o código é o mesmo no aparelho." : "“" + c.p.aparelho + "” quer se conectar à caixinha." }
            Txt { visible: !!c.p.link; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: c.p.link || ""; tam: 27; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 16 }
            Txt { visible: !!c.p.link; width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone; horizontalAlignment: Text.AlignHCenter; tam: 15; color: "#D5DAE6"; text: "Dá só a Casa e as câmeras. Serve uma vez, por 10 minutos, enquanto esta janela estiver aberta." }
            BotaoTexto { visible: !!c.p.link; anchors.horizontalCenter: parent.horizontalCenter; texto: "Fechar"; onTocou: par.fechaLink() }
            Txt { visible: !!c.p.codigo && !c.p.link; anchors.horizontalCenter: parent.horizontalCenter; text: c.p.codigo || ""; tam: 60; font.weight: Font.Light; font.letterSpacing: 8 }
            Row { visible: c.p.tipo === "confirmar"; anchors.horizontalCenter: parent.horizontalCenter; spacing: 12; BotaoTexto { texto: "Recusar"; onTocou: par.responde(false) } BotaoTexto { texto: "Parear"; destaque: true; onTocou: par.responde(true) } } } } }
