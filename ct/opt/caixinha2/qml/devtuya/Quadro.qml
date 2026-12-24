import QtQuick
import ".."
// o quadro de um aparelho: cheio de cor quando ligado. forma: "" normal, "alto" com o icone em cima, "baixo" para caber na lista
// chave: liga e desliga ao tocar, mostra na hora o que foi pedido e volta sozinho se nao aconteceu
Rectangle { id: q
    property string icone: "lightbulb"; property string nome; property string sub; property string forma; property bool on: false; property bool chave: false; property string ponta
    property int pediu: -1; readonly property bool aceso: enabled && (pediu >= 0 ? pediu === 1 : on); readonly property bool alto: forma === "alto"; readonly property color tinta: aceso ? raiz.sobreRealce : "white"
    signal tocou(); signal mudou(bool v)
    onOnChanged: pediu = -1
    height: alto ? 158 : forma === "baixo" ? 56 : 78; radius: 18; opacity: enabled ? 1 : .55
    color: aceso ? (m.pressed ? Qt.darker(raiz.realce, 1.15) : raiz.realce) : Qt.rgba(1, 1, 1, m.pressed ? .2 : .1); Behavior on color { ColorAnimation { duration: 140 } }
    Timer { id: volta; interval: 9000; onTriggered: q.pediu = -1 }
    Icone { id: ic; text: q.icone; tam: q.alto ? 44 : q.forma === "baixo" ? 22 : 27; color: q.tinta; x: q.alto ? (q.width - width) / 2 : 14; y: q.alto ? (q.height - height - 8 - tx.height) / 2 : (q.height - height) / 2 }
    Column { id: tx; x: q.alto ? 8 : ic.x + ic.width + 10; y: q.alto ? ic.y + ic.height + 8 : (q.height - height) / 2; width: q.width - x - (q.ponta ? 40 : q.alto ? 8 : 12)
        Txt { width: parent.width; text: q.nome; tam: q.alto && q.width > 170 ? 17 : q.forma === "baixo" || q.alto ? 15 : 16; font.weight: Font.DemiBold; color: q.tinta; horizontalAlignment: q.alto ? Text.AlignHCenter : Text.AlignLeft; wrapMode: Text.Wrap; maximumLineCount: 2 }
        Txt { width: parent.width; visible: !!text; text: q.sub; tam: 13; color: q.tinta; opacity: q.aceso ? 1 : .78; horizontalAlignment: q.alto ? Text.AlignHCenter : Text.AlignLeft } }
    Icone { visible: !!q.ponta; text: q.ponta; tam: 21; color: q.tinta; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter }
    MouseArea { id: m; anchors.fill: parent; onClicked: { if (q.chave) { const n = !q.aceso; q.pediu = n ? 1 : 0; volta.restart(); q.mudou(n) } q.tocou() } } }
