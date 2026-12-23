import QtQuick
import ".."
import "../arquivos" as Ar
import "../abrir" as Ab
import "../relogio" as Re
// uma linha de download: anel com o quanto ja veio, e os botoes do momento. Pronto: tocar abre
Rectangle { id: b; property var d: ({}); readonly property string st: d.st || "ok"; readonly property bool anda: st === "b" || st === "p" || st === "e"
    signal abriu(); signal pasta(); signal menu(real x, real y)
    height: 62; radius: 18; color: Qt.rgba(1, 1, 1, m.pressed ? .2 : .09); Behavior on color { ColorAnimation { duration: 120 } }
    MouseArea { id: m; anchors.fill: parent; enabled: b.st === "ok"; acceptedButtons: Qt.LeftButton | Qt.RightButton; pressAndHoldInterval: 450; function pede(e) { var q = mapToItem(raiz, e.x, e.y); b.menu(q.x, q.y) }
        onClicked: e => { if (e.button === Qt.RightButton) pede(e); else b.abriu() } onPressAndHold: e => { if (!ponteiro.visible) pede(e) } }
    Item { x: 10; width: 44; height: 44; anchors.verticalCenter: parent.verticalCenter
        Ar.Miniatura { visible: b.st === "ok"; anchors.fill: parent; anchors.margins: 2; raio: 20; p: visible ? b.d.p || "" : ""; t: b.d.t || "arq" }
        Re.Anel { visible: b.anda && b.d.f >= 0; anchors.fill: parent; esp: 4; v: visible ? b.d.f : 0; cor: b.st === "e" ? "#FF8A7E" : b.st === "p" ? Qt.rgba(1, 1, 1, .6) : raiz.realce; Behavior on v { NumberAnimation { duration: 450 } } }
        Ab.Gira { visible: b.st === "b" && b.d.f < 0; anchors.fill: parent; traco: 4; vale: visible }
        Icone { visible: b.st !== "ok"; anchors.centerIn: parent; tam: 22; text: ({ b: "download", p: "pause", e: "error_outline", c: "block", x: "delete", s: "download" })[b.st] || "" } }
    Column { x: 64; width: bt.x - x - 8; anchors.verticalCenter: parent.verticalCenter
        Txt { width: parent.width; text: b.d.n || ""; tam: 14; font.weight: Font.DemiBold; elide: Text.ElideMiddle }
        Txt { width: parent.width; text: b.d.txt || ""; tam: 12.5; opacity: .78; maximumLineCount: 2; wrapMode: Text.Wrap } }
    Row { id: bt; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; spacing: 6
        Redondo { visible: b.st === "b" && b.d.id > 0; tam: 40; icone: "pause"; onTocou: dl.faz("pausa", b.d.id) }
        Redondo { visible: b.st === "p" || b.st === "e"; tam: 40; destaque: true; icone: b.st === "p" ? "play_arrow" : "refresh"; onTocou: dl.faz("continua", b.d.id) }
        Redondo { visible: b.anda && b.d.id > 0; tam: 40; icone: "close"; onTocou: dl.faz("cancela", b.d.id) }
        Redondo { visible: b.st === "ok"; tam: 40; icone: "folder_open"; onTocou: b.pasta() }
        Redondo { visible: b.st === "ok" || b.st === "s"; tam: 40; icone: "delete"; onTocou: dl.apaga(b.d.p) }
        BotaoTexto { visible: b.st === "c" || b.st === "x"; height: 40; texto: b.st === "c" ? "Baixar de novo" : "Desfazer"; onTocou: b.st === "c" ? dl.faz("denovo", b.d.id) : dl.desfaz(b.d.p) } } }
