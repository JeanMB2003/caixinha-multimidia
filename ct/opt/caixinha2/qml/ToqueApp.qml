import QtQuick
// gestos de um app, iguais em todo lugar:
// tocar abre; segurar levanta (soltar parado = menu, arrastar = leva); botao direito = menu
MouseArea {
    id: m
    property string ident
    property string de               // inicio, gaveta, pasta, barra, mais
    property Item circulo            // de onde o app sai (e para onde volta)
    property bool direto: false      // arrasta sem precisar segurar (barra)
    property bool segurou: false
    property bool levou: false
    property bool esq: false
    property bool sob: false         // mouse em cima
    property point p0
    signal tocou()
    acceptedButtons: Qt.LeftButton | Qt.RightButton
    pressAndHoldInterval: 450
    preventStealing: segurou || levou || direto

    function menu() {
        var p = circulo.mapToItem(raiz, 0, 0)
        menuApp.abre(ident, de, p.x + circulo.width / 2, p.y, p.y + circulo.height)
    }
    function levanta() {
        var p = circulo.mapToItem(raiz, circulo.width / 2, circulo.height / 2)
        arrasto.levanta(ident, de, p0.x, p0.y, p.x, p.y)
    }
    onPressed: e => {
        segurou = false; levou = false; esq = e.button === Qt.LeftButton
        p0 = mapToItem(raiz, e.x, e.y)
        if (!esq) menu()
    }
    onPressAndHold: if (esq && !levou) { segurou = true; levanta() }
    onPositionChanged: e => {
        if (!esq || !pressed) return
        var p = mapToItem(raiz, e.x, e.y), dx = p.x - p0.x, dy = p.y - p0.y
        if (!levou) {
            if (segurou ? dx * dx + dy * dy < 90 : !(direto && (Math.abs(dx) > 16 || dy < -30))) return
            if (!segurou) levanta()
            levou = true
        }
        arrasto.leva(p.x, p.y)
    }
    onReleased: { if (levou) arrasto.solta(); else if (segurou) { arrasto.baixa(); menu() } }
    onCanceled: if (levou || segurou) arrasto.volta()
    onClicked: if (esq && !segurou && !levou) { abertura.nasce(ident, circulo, de); tocou() }
}
