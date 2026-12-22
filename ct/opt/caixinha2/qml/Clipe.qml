import QtQuick
import QtMultimedia
// clipe de um evento da camera, por cima de tudo
Item { id: c; anchors.fill: parent; property var ev: null
    function abre(e) { ev = e; mp.source = e.clipe; mp.play() }
    function fecha() { mp.stop(); mp.source = ""; ev = null }
    visible: opacity > 0; opacity: ev ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 160 } }
    Rectangle { anchors.fill: parent; color: "#E6000000" } MouseArea { anchors.fill: parent; enabled: !!c.ev; onClicked: c.fecha() }
    MediaPlayer { id: mp; videoOutput: vo; audioOutput: AudioOutput { volume: 1 } onErrorOccurred: (e, t) => { if (c.ev) { cx.aviso("Não deu para tocar esse clipe"); c.fecha() } } }
    Image { anchors.fill: vo; visible: mp.position === 0; source: c.ev ? c.ev.foto : ""; fillMode: Image.PreserveAspectFit }
    VideoOutput { id: vo; width: parent.width; height: Math.min(parent.height - 200, width * 9 / 16); anchors.centerIn: parent }
    Txt { x: 28; y: 30; tam: 24; font.weight: Font.DemiBold; text: c.ev ? c.ev.nome + " · " + c.ev.local : "" } Txt { x: 28; y: 64; tam: 16; opacity: .8; text: c.ev ? c.ev.hora + " · " + c.ev.dura : "" }
    Redondo { icone: "close"; tam: 52; x: parent.width - 80; y: 28; onTocou: c.fecha() }
    Row { spacing: 14; anchors.horizontalCenter: parent.horizontalCenter; y: vo.y + vo.height + 20
        Redondo { icone: mp.playbackState === MediaPlayer.PlayingState ? "pause" : "play_arrow"; destaque: true; tam: 60; onTocou: mp.playbackState === MediaPlayer.PlayingState ? mp.pause() : mp.play() } } }
