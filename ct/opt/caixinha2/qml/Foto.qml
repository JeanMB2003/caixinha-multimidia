import QtQuick
// imagem da camera que se renova enquanto esta na tela
Item {
    id: f
    property string url
    property int cada: 1000
    property int alt: 480
    clip: true
    Image { id: i; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false; retainWhileLoading: true; smooth: true
        source: f.url ? f.url + "?h=" + f.alt + "&t=" + f.n : "" }
    property int n: 0
    Timer { interval: f.cada; repeat: true; running: f.visible && f.url !== ""; onTriggered: if (i.status !== Image.Loading) f.n++ }
}
