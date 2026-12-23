import QtQuick
import ".."
// a lista de downloads. A linha so nasce quando o arquivo chega e so sai quando ele sai: o andamento nao redesenha nada
Column { id: l; spacing: 8; property bool vista: true; signal abriu(var f); signal pasta(var f); signal menu(var f, real x, real y)
    readonly property var linhas: vista ? dl.v.linhas : []
    property var por: ({})
    onLinhasChanged: casa()
    Component.onCompleted: casa()
    ListModel { id: ms }
    function casa() { if (!vista) return; var m = {}, ks = linhas.map(x => { m[x.k] = x; return x.k }); por = m
        for (var i = ms.count - 1; i >= 0; i--) if (ks.indexOf(ms.get(i).k) < 0) ms.remove(i)
        ks.forEach((k, i) => { for (var j = 0; j < ms.count; j++) if (ms.get(j).k === k) { if (j !== i) ms.move(j, i, 1); return } ms.insert(i, { k: k }) }) }
    move: Transition { NumberAnimation { property: "y"; duration: 180; easing.type: Easing.OutCubic } }
    Repeater { model: ms; Baixa { id: b; required property string k; width: l.width; d: l.por[k] || ({}); onAbriu: l.abriu(d); onPasta: l.pasta(d); onMenu: (x, y) => l.menu(d, x, y)
        opacity: 0; Component.onCompleted: opacity = 1; Behavior on opacity { NumberAnimation { duration: 180 } } } }
    Txt { visible: !ms.count; x: 2; height: 34; tam: 14; opacity: .7; verticalAlignment: Text.AlignVCenter; text: "Nada baixado ainda" } }
