import QtQuick
// caixa de texto da propria caixinha: serve o teclado da tela e o teclado de verdade
Rectangle {
    id: c
    property alias texto: t.text
    property alias eco: t.echoMode
    property alias valida: t.validator
    property alias maximo: t.maximumLength
    property string dica
    property string icone
    property real recuo: icone ? 46 : 16      // onde a letra comeca e quanto sobra no fim (botoes por cima)
    property real fim: 14
    property real tamLetra: 16
    readonly property bool ativo: t.activeFocus
    signal pronto(string s)
    signal escreveu(string s)
    function foca() { t.forceActiveFocus(); if (aj.v.teclado_virtual) raiz.teclado = true }
    function larga() { t.focus = false; raiz.teclado = false; raiz.devolveFoco() }
    implicitWidth: 300; height: 48; radius: 18; color: Qt.rgba(1, 1, 1, .12); border.width: t.activeFocus ? 2 : 0; border.color: raiz.realce
    Icone { id: ic; visible: !!c.icone; text: c.icone; x: 14; tam: 22; anchors.verticalCenter: parent.verticalCenter; opacity: .8 }
    Txt { visible: !t.text; x: t.x; width: t.width; text: c.dica; tam: c.tamLetra; opacity: .6; anchors.verticalCenter: parent.verticalCenter }
    TextInput { id: t; x: c.recuo; width: parent.width - x - c.fim; anchors.verticalCenter: parent.verticalCenter; color: "white"; font.family: "Noto Sans"; font.pixelSize: c.tamLetra; clip: true
        selectionColor: raiz.realce; selectedTextColor: raiz.sobreRealce; onAccepted: { c.larga(); c.pronto(text) } onTextEdited: c.escreveu(text) }
    MouseArea { anchors.fill: parent; onClicked: e => { c.foca(); t.cursorPosition = t.positionAt(e.x - t.x, e.y) } }
    Component.onDestruction: if (t.activeFocus) raiz.teclado = false
}
