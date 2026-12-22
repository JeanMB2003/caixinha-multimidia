import QtQuick
import ".."
import "../widgets/Catalogo.js" as Cat
// as barrinhas entre os widgets de um grupo "juntos": arrastar da espaco para um e tira do outro, como na divisao dos apps.
// fica por cima do widget, do tamanho dele. Usada em "mover e mudar tamanho" e na previa do Personalizar
Item { id: d
    property var ms: []                  // membros
    property var pesos: null             // enquanto o dedo arrasta (quem usa liga no widget)
    signal arrasta(var l)
    signal pronto(var membros)
    signal cancela()
    property var cfg: null
    readonly property bool lado: Cat.eixo(cfg, width, height)
    readonly property var partes: ms.length ? Cat.partilha(ms, lado, lado ? width : height, pesos) : []
    Repeater { model: Math.max(0, d.ms.length - 1)
        Item { id: dv; required property int index; readonly property var q: d.partes[index + 1] || [0, 0]; width: d.lado ? 48 : d.width; height: d.lado ? d.height : 48
            x: d.lado ? q[0] - 10.5 - 24 : 0; y: d.lado ? 0 : q[0] - 10.5 - 24
            Rectangle { visible: dm.pressed; anchors.centerIn: parent; width: d.lado ? 2 : parent.width - 24; height: d.lado ? parent.height - 24 : 2; color: raiz.realce; opacity: .7 }
            Rectangle { anchors.centerIn: parent; width: d.lado ? 9 : 56; height: d.lado ? 56 : 9; radius: 4.5; color: raiz.realce; border.width: 1; border.color: "#40000000"; scale: dm.pressed ? 1.2 : 1; Behavior on scale { NumberAnimation { duration: 100 } } }
            MouseArea { id: dm; anchors.centerIn: parent; width: d.lado ? 48 : Math.min(parent.width, 220); height: d.lado ? Math.min(parent.height, 220) : 48; preventStealing: true; cursorShape: d.lado ? Qt.SplitHCursor : Qt.SplitVCursor; property real p0; property var t0
                function onde(e) { var p = mapToItem(d, e.x, e.y); return d.lado ? p.x : p.y }
                onPressed: e => { p0 = onde(e); t0 = d.partes.map(x => x[1]) }
                onPositionChanged: e => { var k = dv.index, l = t0.slice(), min = 56, a = onde(e) - p0; a = Math.max(min - l[k], Math.min(l[k + 1] - min, a)); l[k] += a; l[k + 1] -= a; d.arrasta(l) }
                onReleased: if (d.pesos) d.pronto(d.ms.map((m, i) => Object.assign({}, m, { peso: Math.round(d.pesos[i]) })))
                onCanceled: d.cancela() } } }
}
