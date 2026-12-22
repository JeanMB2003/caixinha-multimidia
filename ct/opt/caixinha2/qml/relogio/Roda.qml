import QtQuick
import ".."
import "Tempo.js" as T
// numeros que giram com o dedo ou com a rodinha
Item { id: r; property int total: 24; property alias valor: pv.currentIndex; property string nome; width: 130; height: 230; clip: true
    PathView { id: pv; anchors.fill: parent; model: r.total; pathItemCount: 3; preferredHighlightBegin: .5; preferredHighlightEnd: .5; highlightRangeMode: PathView.StrictlyEnforceRange; snapMode: PathView.SnapToItem; flickDeceleration: 900; highlightMoveDuration: 160
        path: Path { startX: r.width / 2; startY: 0; PathLine { x: r.width / 2; y: r.height } }
        delegate: Txt { required property int index; width: r.width; horizontalAlignment: Text.AlignHCenter; text: T.dois(index); tam: PathView.isCurrentItem ? 64 : 34; font.weight: Font.Light; opacity: PathView.isCurrentItem ? 1 : .4 } }
    WheelHandler { onWheel: e => { if (e.angleDelta.y > 0) pv.decrementCurrentIndex(); else pv.incrementCurrentIndex() } }
    Txt { visible: !!r.nome; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; text: r.nome; tam: 13; opacity: .7 } }
