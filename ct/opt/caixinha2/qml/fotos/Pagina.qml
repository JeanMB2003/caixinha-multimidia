import QtQuick
// o app Fotos
Item { id: a; property bool noFloat: false; readonly property real mg: width < 560 ? 14 : 22
    Galeria { x: a.mg; y: a.noFloat ? 0 : 8; width: a.width - 2 * a.mg; height: a.height - y; noFloat: a.noFloat; volta: !a.noFloat; onSaiu: raiz.guarda("fotos") } }
