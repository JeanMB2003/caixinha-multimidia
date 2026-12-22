import QtQuick
Cartao {
    id: p
    property var fx: cx.faixa
    height: 124
    function mmss(s) { s = Math.max(0, Math.floor(s)); return Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2) }
    Rectangle { id: capa; x: 16; y: 16; width: 92; height: 92; radius: 14; color: Qt.rgba(1, 1, 1, .12); clip: true
        Icone { text: "music_note"; tam: 40; anchors.centerIn: parent }
        Image { anchors.fill: parent; source: p.fx.capa || ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize: Qt.size(200, 200) } }
    Column { x: 124; y: 16; width: p.width - 124 - 190; spacing: 1
        Txt { text: p.fx.titulo || "Nada tocando"; tam: 18; font.weight: Font.DemiBold; width: parent.width }
        Txt { text: p.fx.artista || p.fx.nome || "Na caixinha"; tam: 14; opacity: .75; width: parent.width } }
    Row { anchors.right: parent.right; anchors.rightMargin: 16; y: 16; spacing: 8
        Redondo { icone: "skip_previous"; tam: 48; onTocou: cx.musica("Previous") }
        Redondo { icone: p.fx.tocando ? "pause" : "play_arrow"; destaque: true; tam: 48; onTocou: cx.musica("PlayPause") }
        Redondo { icone: "skip_next"; tam: 48; onTocou: cx.musica("Next") } }
    Deslizante { id: ds; visible: (p.fx.dur || 0) > 0; x: 124; y: 66; width: p.width - 124 - 20
        property real alvo: -1
        valor: alvo >= 0 ? alvo : p.fx.dur > 0 ? Math.min(1, p.fx.pos / p.fx.dur) : 0
        onMudou: v => alvo = v
        onMexendoChanged: if (!mexendo && alvo >= 0) { cx.vaiPara(alvo * p.fx.dur); espera.restart() }
        Timer { id: espera; interval: 1200; onTriggered: ds.alvo = -1 } }
    Txt { visible: ds.visible; x: 124; y: 98; tam: 12; opacity: .7; text: p.mmss(ds.valor * p.fx.dur) }
    Txt { visible: ds.visible; anchors.right: parent.right; anchors.rightMargin: 20; y: 98; tam: 12; opacity: .7; text: p.mmss(p.fx.dur || 0) }
}
