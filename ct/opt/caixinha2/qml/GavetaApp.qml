import QtQuick
// um lugar da gaveta (app ou pasta), na grade ou dentro de uma pasta; desliza quando a ordem muda
Item {
    id: t
    property string ident
    property string de: "gaveta"
    property int lugar: 0
    property int colunas: 4
    property bool alvo: false        // outro app em cima dele: vai virar pasta
    property alias toque: tq
    width: gavetaItem.cw; height: gavetaItem.ch
    x: lugar % colunas * width; y: Math.floor(lugar / colunas) * height
    property bool posto: false       // o primeiro lugar nao desliza
    Component.onCompleted: Qt.callLater(() => { if (t) t.posto = true })
    Behavior on x { enabled: t.posto; NumberAnimation { duration: 190; easing.type: Easing.OutCubic } }
    Behavior on y { enabled: t.posto; NumberAnimation { duration: 190; easing.type: Easing.OutCubic } }
    // outro app desta gaveta esta abrindo: sai da frente
    readonly property var fuga: abertura.daGaveta && de === "gaveta" ? abertura.fuga(gavetaItem.x + 18 + x + width / 2, gavetaItem.base - gavetaItem.height + 68 - gavetaItem.rolagem + y + 44) : null
    transform: Translate { x: t.fuga ? t.fuga.x : 0; y: t.fuga ? t.fuga.y : 0 }
    scale: fuga ? fuga.s : 1
    opacity: (arrasto.ativo && arrasto.ident === ident && (arrasto.de === "gaveta" || arrasto.de === "pasta")) || abertura.esconde(ident, "gav") ? 0 : fuga ? fuga.o : 1
    Rectangle {
        anchors.centerIn: bo; width: 84; height: 84; radius: 42; color: Qt.rgba(1, 1, 1, .22)
        scale: t.alvo ? 1 : .7; opacity: t.alvo ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 150 } }
        Behavior on scale { NumberAnimation { duration: 150 } }
    }
    Bolinha { id: bo; ident: t.ident; tam: 64; x: (t.width - 64) / 2; y: 12; scale: tq.pressed ? .93 : tq.sob ? 1.08 : 1; Behavior on scale { NumberAnimation { duration: 120 } } }
    Txt { text: gavetaItem.nome(t.ident); tam: 14; opacity: .92; horizontalAlignment: Text.AlignHCenter; width: t.width - 10; x: 5; y: 82 }
    ToqueApp { id: tq; anchors.fill: parent; ident: t.ident; de: t.de; circulo: bo; onTocou: gavetaItem.abrir(t.ident) }
}
