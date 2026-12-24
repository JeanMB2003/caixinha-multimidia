import QtQuick
import ".."
// uma capa pronta para o shader. Sao duas: a da musica de agora e a da que esta chegando
Item { id: c
    property string url: ""
    readonly property bool pronta: !url || im.status === Image.Ready || (im.status === Image.Error && (falhou || grande === url))
    property var cores: ["#ff8f70", "#ff3d7f", "#7a3cff", "#1a0b3d"]
    // o disco tem uns 700 pontos de largura: pede a capa grande a quem sabe mandar; se nao vier, a de sempre
    property string maior: ""        // a mesma capa, achada maior (musica/modo.py)
    readonly property string grande: maior ? maior : url.indexOf("googleusercontent.com") > 0 ? url.replace(/=w\d+-h\d+/, "=w960-h960") : url
    property bool falhou: false
    onUrlChanged: { falhou = false; maior = "" }
    width: 480; height: 480; visible: false; layer.enabled: true; layer.smooth: true; layer.mipmap: true; layer.textureSize: Qt.size(960, 960)
    Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: c.cores[0] } GradientStop { position: 1; color: c.cores[2] } } }
    Icone { visible: im.status !== Image.Ready; text: "music_note"; tam: 190; anchors.centerIn: parent }
    Image { id: im; anchors.fill: parent; source: c.falhou ? c.url : c.grande; onStatusChanged: if (status === Image.Error && c.grande !== c.url) c.falhou = true; fillMode: Image.PreserveAspectCrop; asynchronous: true; retainWhileLoading: true; sourceSize: Qt.size(960, 960) }
}
