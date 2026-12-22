import QtQuick
// circulo de um app, ou de uma pasta da gaveta (ate 4 apps dentro)
Rectangle {
    id: b
    property string ident
    property real tam: 46
    readonly property bool pasta: ident.startsWith("pasta:")
    readonly property var dentro: pasta && gavetaItem.pastas[ident.slice(6)] ? gavetaItem.pastas[ident.slice(6)].apps.slice(0, 4) : []
    width: tam; height: tam; radius: tam / 2
    color: pasta ? Qt.rgba(1, 1, 1, .18) : "transparent"

    component Disco: Rectangle {
        id: d
        property var app
        property real t: 46
        width: t; height: t; radius: t / 2
        color: app && app.cor ? app.cor : Qt.rgba(1, 1, 1, .92)
        Icone { visible: !!(d.app && d.app.glifo); text: d.app ? d.app.glifo : ""; tam: d.t * .53; anchors.centerIn: parent }
        Image {
            visible: !!(d.app && d.app.arq); source: d.app && d.app.arq ? "file://" + d.app.arq : ""
            anchors.centerIn: parent; width: d.t * .62; height: width
            sourceSize: Qt.size(128, 128); fillMode: Image.PreserveAspectFit; asynchronous: true; mipmap: true
        }
        Txt { visible: !!d.app && !d.app.arq && !d.app.glifo; text: d.app ? d.app.nome.charAt(0) : ""; color: "#333"; tam: d.t * .42; anchors.centerIn: parent }
    }

    Disco { visible: !b.pasta; app: b.pasta || !b.ident ? null : raiz.app(b.ident); t: b.tam }
    Grid {
        visible: b.pasta; anchors.centerIn: parent; columns: 2; spacing: 3
        Repeater { model: b.dentro; Disco { required property string modelData; app: raiz.app(modelData); t: b.tam * .375 } }
    }
    // quantos itens tem na lixeira
    Rectangle { visible: b.ident === "lixeira" && raiz.lixo > 0 && b.tam > 30; height: Math.max(17, b.tam * .3); width: Math.max(height, nl.implicitWidth + height * .5); radius: height / 2; color: "#FF5A52"; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: -2
        Txt { id: nl; anchors.centerIn: parent; text: raiz.lixo > 99 ? "99+" : raiz.lixo; tam: parent.height * .58; font.weight: Font.Bold } }
}
