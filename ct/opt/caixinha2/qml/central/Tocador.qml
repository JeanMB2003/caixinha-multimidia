import QtQuick
import ".."
import "../barras"
Rectangle { id: p; property var fx: cx.faixa; height: 100; radius: 22; color: Qt.rgba(1, 1, 1, .08); readonly property int desce: b.visible ? 0 : 13      // sem tempo para mostrar, tudo no meio
    function mmss(s) { s = Math.max(0, Math.floor(s)); return Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2) }
    Capinha { x: 12; y: 11 + p.desce; width: 52; height: 52 }
    Column { x: 76; y: 14 + p.desce; width: p.width - 76 - 196; Txt { width: parent.width; text: p.fx.titulo || "Nada tocando"; tam: 16; font.weight: Font.DemiBold } Txt { width: parent.width; text: p.fx.artista || p.fx.nome || "Na caixinha"; tam: 13; opacity: .75 } }
    Row { anchors.right: parent.right; anchors.rightMargin: 12; y: 16 + p.desce; spacing: 6
        Redondo { icone: "search"; tam: 42; onTocou: if (raiz.central) centralItem.vai("busca"); else buscaMus.abre() } Redondo { icone: "skip_previous"; tam: 42; onTocou: acoes.faz("anterior") }
        Redondo { icone: p.fx.tocando ? "pause" : "play_arrow"; destaque: true; tam: 42; onTocou: cx.musica("PlayPause") } Redondo { icone: "skip_next"; tam: 42; onTocou: acoes.faz("proxima") } }
    Item { id: b; visible: p.fx.dur > 0; x: 50; width: p.width - 100; height: 24; y: 70; property real alvo: -1; readonly property real v: alvo >= 0 ? alvo : p.fx.dur > 0 ? Math.min(1, p.fx.pos / p.fx.dur) : 0
        Rectangle { width: parent.width; height: 5; radius: 3; anchors.verticalCenter: parent.verticalCenter; color: Qt.rgba(1, 1, 1, .2); Rectangle { height: 5; radius: 3; width: parent.width * b.v; color: raiz.realce } }
        MouseArea { anchors.fill: parent; anchors.margins: -4; preventStealing: true; onPressed: e => b.alvo = Math.max(0, Math.min(1, e.x / b.width)); onPositionChanged: e => b.alvo = Math.max(0, Math.min(1, e.x / b.width)); onReleased: { cx.vaiPara(b.alvo * p.fx.dur); so.restart() } }
        Timer { id: so; interval: 1200; onTriggered: b.alvo = -1 } }
    Txt { visible: b.visible; x: 12; y: 74; tam: 12; opacity: .75; text: p.mmss(b.v * p.fx.dur) } Txt { visible: b.visible; anchors.right: parent.right; anchors.rightMargin: 12; y: 74; tam: 12; opacity: .75; text: p.mmss(p.fx.dur || 0) }
}
