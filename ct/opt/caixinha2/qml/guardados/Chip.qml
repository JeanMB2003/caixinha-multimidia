import QtQuick
import ".."
import "../arquivos" as Ar
// um arquivo: bolinha com a miniatura e o nome. Tocar abre; segurar (ou botao direito) da as opcoes
Rectangle { id: c; property var f: ({}); signal abriu(); signal menu(real x, real y); height: 52; radius: 16; color: Qt.rgba(1, 1, 1, m.pressed ? .2 : .09)
    Ar.Miniatura { x: 9; width: 34; height: 34; raio: 17; anchors.verticalCenter: parent.verticalCenter; p: c.f.p || ""; t: c.f.t || "arq" }
    Txt { x: 52; width: parent.width - 62; anchors.verticalCenter: parent.verticalCenter; text: c.f.n || ""; tam: 14; font.weight: Font.DemiBold; elide: Text.ElideMiddle }
    MouseArea { id: m; anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; pressAndHoldInterval: 450; function pede(e) { var q = mapToItem(raiz, e.x, e.y); c.menu(q.x, q.y) } onClicked: e => { if (e.button === Qt.RightButton) pede(e); else c.abriu() } onPressAndHold: e => { if (e.source !== Qt.MouseEventNotSynthesized || !ponteiro.visible) pede(e) } } }
