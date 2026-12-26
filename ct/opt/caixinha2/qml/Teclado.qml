import QtQuick
Rectangle {
    id: k
    property bool maiusc: false
    property bool nums: false
    signal letra(string t)
    signal especial(int tecla)
    // o que ja foi escrito: o campo da propria caixinha ou, em outro app, o que saiu deste teclado
    property string feito: ""
    property bool esconde: false
    readonly property var dono: { if (raiz.campoLa && raiz.campoLa.visible) return raiz.campoLa; var f = raiz.Window.activeFocusItem; return f && f.cursorPosition !== undefined && f.text !== undefined ? f : null }
    readonly property bool segredo: esconde || (!!dono && dono.echoMode === TextInput.Password)
    readonly property string mostra: { var t = raiz.gavetaLa ? raiz.gavetaLa.gavetaItem.busca : raiz.campo && raiz.campo.busca !== undefined ? raiz.campo.busca : raiz.gaveta && gavetaItem.digitando ? (gavetaItem.campo === "nome" ? gavetaItem.nome("pasta:" + gavetaItem.pasta) : gavetaItem.busca) : dono ? dono.text : feito; return segredo ? "•".repeat(t.length) : t }
    onVisibleChanged: if (!visible) { feito = ""; esconde = false }
    onLetra: t => feito = (feito + t).slice(-400)
    onEspecial: q => { if (q === Qt.Key_Backspace) feito = feito.slice(0, -1); else if (q === Qt.Key_Return) feito = "" }
    Rectangle { id: cxt; x: 14; y: 10; width: parent.width - 28; height: 42; radius: 14; color: Qt.rgba(1, 1, 1, .08); clip: true
        Text { visible: !k.mostra; x: 16; anchors.verticalCenter: parent.verticalCenter; text: "O que você escrever aparece aqui"; color: "white"; opacity: .5; font.family: "Noto Sans"; font.pixelSize: 16 }
        // texto comprido: mostra sempre o fim, onde se esta escrevendo
        Item { x: 16; width: parent.width - 32 - 40; height: parent.height; clip: true
            Text { id: tx; text: k.mostra.replace(/\n/g, " "); textFormat: Text.PlainText; color: "white"; font.family: "Noto Sans"; font.pixelSize: 18; anchors.verticalCenter: parent.verticalCenter; x: Math.min(0, parent.width - width - 4) }
            Rectangle { visible: !!k.mostra; width: 2; height: 22; color: raiz.realce; x: tx.x + tx.width + 1; anchors.verticalCenter: parent.verticalCenter } }
        Icone { anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; text: k.segredo ? "visibility_off" : "visibility"; tam: 20; opacity: .8; MouseArea { anchors.fill: parent; anchors.margins: -11; onClicked: k.esconde = !k.esconde } } }
    color: Qt.alpha(raiz.barraCor, .98); radius: 24; border.width: 1; border.color: Qt.rgba(1, 1, 1, .1)
    property var linhas: nums ? ["1234567890", "@#$%&*-+()", "!\"':;/?_="] : ["1234567890", "qwertyuiop", "asdfghjklç", "zxcvbnm,."]
    component T: Rectangle { id: t; property string r; property string ic; property real l: 62; signal ok(); width: l; height: 54; radius: 12; color: Qt.rgba(1, 1, 1, tm.pressed ? .34 : .11)
        Txt { visible: !t.ic; anchors.centerIn: parent; text: t.r; tam: 22 } Icone { visible: !!t.ic; text: t.ic; anchors.centerIn: parent }
        MouseArea { id: tm; anchors.fill: parent; onPressed: t.ok(); onPressAndHold: if (t.ic === "backspace") rep.start(); onReleased: rep.stop(); onCanceled: rep.stop() }
        Timer { id: rep; interval: 60; repeat: true; onTriggered: t.ok() } }
    Column { anchors.horizontalCenter: parent.horizontalCenter; y: 62; spacing: 7
        Repeater { model: k.linhas; Row { id: ln; required property string modelData; anchors.horizontalCenter: parent.horizontalCenter; spacing: 7
            Repeater { model: ln.modelData.split(""); T { required property string modelData; r: k.maiusc ? modelData.toUpperCase() : modelData; onOk: { k.letra(r); k.maiusc = false } } } } }
        Row { anchors.horizontalCenter: parent.horizontalCenter; spacing: 7
            T { ic: "keyboard_capslock"; l: 70; color: k.maiusc ? raiz.realce : Qt.rgba(1, 1, 1, .11); onOk: k.maiusc = !k.maiusc }
            T { r: k.nums ? "abc" : "?123"; l: 80; onOk: k.nums = !k.nums }
            T { r: "espaço"; l: 211; onOk: k.letra(" ") }
            T { ic: "backspace"; l: 90; onOk: k.especial(Qt.Key_Backspace) }
            T { ic: "keyboard_return"; l: 90; onOk: k.especial(Qt.Key_Return) }
            T { ic: "keyboard_hide"; l: 62; onOk: { raiz.teclado = false; gavetaItem.digitando = false } } } }
}
