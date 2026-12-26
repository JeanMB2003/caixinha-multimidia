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
    readonly property bool la: raiz.segundo === true      // no segundo monitor o Qt nao da foco: quem esta em uso fica em campoLa (Main.qml), e o nativo.cpp escreve nele
    readonly property bool ativo: la ? raiz.casa.campoLa === t : t.activeFocus
    onAtivoChanged: { if (la) t.cursorVisible = ativo; if (!ativo && dona.campoUso === c) outro.restart() }
    // o teclado da tela recolhe quando o campo em uso sai da vista (janela guardada ou fechada, pagina trocada). Guardar a janela tira o foco antes de ela sumir: por isso a espera
    readonly property var dona: raiz.casa || raiz
    Timer { id: outro; interval: 700; onTriggered: if (!c.ativo && c.dona.campoUso === c) c.dona.campoUso = null }
    function sumiu() { if (!dona || dona.campoUso !== c) return; dona.campoUso = null; dona.teclado = false; if (!la) t.focus = false; else if (ativo) dona.campoLa = null; dona.devolveFoco() }
    onVisibleChanged: if (!visible) sumiu()
    signal pronto(string s)
    signal escreveu(string s)
    function foca() { dona.campoUso = c; if (la) { raiz.casa.campoLa = t; if (aj.v.teclado_virtual) raiz.casa.teclado = true; return } raiz.campoLa = null; t.forceActiveFocus(); if (aj.v.teclado_virtual) raiz.teclado = true }
    function larga() { if (la) { if (ativo) { raiz.casa.campoLa = null; raiz.casa.teclado = false } raiz.devolveFoco(); return } t.focus = false; raiz.teclado = false; raiz.devolveFoco() }
    implicitWidth: 300; height: 48; radius: 18; color: Qt.rgba(1, 1, 1, .12); border.width: ativo ? 2 : 0; border.color: raiz.realce
    Icone { id: ic; visible: !!c.icone; text: c.icone; x: 14; tam: 22; anchors.verticalCenter: parent.verticalCenter; opacity: .8 }
    Txt { visible: !t.text; x: t.x; width: t.width; text: c.dica; tam: c.tamLetra; opacity: .6; anchors.verticalCenter: parent.verticalCenter }
    TextInput { id: t; x: c.recuo; width: parent.width - x - c.fim; anchors.verticalCenter: parent.verticalCenter; color: "white"; font.family: "Noto Sans"; font.pixelSize: c.tamLetra; clip: true
        selectionColor: raiz.realce; selectedTextColor: raiz.sobreRealce; onAccepted: { c.larga(); c.pronto(text) } onTextEdited: c.escreveu(text) }
    MouseArea { anchors.fill: parent; onClicked: e => { c.foca(); t.cursorPosition = t.positionAt(e.x - t.x, e.y) } }
    Component.onDestruction: if (la) { if (ativo) { raiz.casa.campoLa = null; raiz.casa.teclado = false } } else if (t.activeFocus) raiz.teclado = false
}
