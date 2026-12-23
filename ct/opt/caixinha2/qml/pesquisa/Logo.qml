import QtQuick
import ".."
// o G do Google e o botao do YouTube
Item { id: l; property string qual: "g"; property real tam: 40; width: tam; height: tam
    Image { visible: l.qual === "g"; anchors.centerIn: parent; width: l.tam * .86; height: width; source: "google.svg"; sourceSize: Qt.size(128, 128); smooth: true; mipmap: true }
    Rectangle { visible: l.qual === "y"; anchors.centerIn: parent; width: l.tam; height: width * .71; radius: width * .21; color: "#FF0033"; Icone { anchors.centerIn: parent; text: "play_arrow"; tam: parent.height * .8 } } }
