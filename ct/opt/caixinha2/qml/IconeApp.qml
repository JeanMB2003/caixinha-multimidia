import QtQuick
// um app com o nome embaixo (inicio, escolher o segundo app)
Item {
    id: a
    property string ident
    property var app: raiz.app(ident)
    property real bola: 76
    property bool nome: true
    property var aoTocar: null
    implicitWidth: bola + 34; implicitHeight: bola + (nome ? 34 : 0)
    Bolinha {
        id: b; ident: a.ident; tam: a.bola; anchors.horizontalCenter: parent.horizontalCenter
        opacity: a.enabled && arrasto.ativo && arrasto.ident === a.ident && arrasto.de === "inicio" ? 0 : 1
        scale: m.pressed ? .9 : m.sob ? 1.08 : 1; Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutBack } }
    }
    Txt { visible: a.nome; text: a.app ? a.app.nome : ""; tam: 15; width: parent.width; horizontalAlignment: Text.AlignHCenter; anchors.bottom: parent.bottom }
    ToqueApp { id: m; anchors.fill: parent; ident: a.ident; de: "inicio"; circulo: b; onTocou: a.aoTocar ? a.aoTocar() : raiz.abre(a.ident, "cheia", 0, 0) }
}
