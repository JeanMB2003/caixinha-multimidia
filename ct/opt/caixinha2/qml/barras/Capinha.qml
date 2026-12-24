import QtQuick
import ".."
import "../widgets"
// capa da musica, com cantos redondos
Item { id: c; property real radius: 14
    Rectangle { anchors.fill: parent; radius: c.radius; color: Qt.rgba(1, 1, 1, .14); Icone { text: "music_note"; tam: c.width * .5; anchors.centerIn: parent } }
    Recorte { anchors.fill: parent; raio: c.radius; visible: im.status === Image.Ready; Image { id: im; anchors.fill: parent; source: cx.faixa.capa || ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize: Qt.size(400, 400) } }
    MouseArea { anchors.fill: parent; enabled: !!cx.faixa.titulo; onClicked: modoMus.abre(c) } }      // tocar na capa: Modo Musica
