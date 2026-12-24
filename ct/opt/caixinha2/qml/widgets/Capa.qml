import QtQuick
import ".."
Recorte {
    id: k
    Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: "#8A3A8C" } GradientStop { position: 1; color: "#E8703A" } } }
    Icone { text: "music_note"; tam: Math.min(k.width, k.height) * .42; anchors.centerIn: parent }
    Image { anchors.fill: parent; source: cx.faixa.capa || ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; retainWhileLoading: true; sourceSize: Qt.size(480, 480) }
    MouseArea { anchors.fill: parent; enabled: !!cx.faixa.titulo; propagateComposedEvents: true; onPressAndHold: e => e.accepted = false; onClicked: modoMus.abre(k) }      // tocar na capa: Modo Musica. Segurar continua sendo do widget
}
