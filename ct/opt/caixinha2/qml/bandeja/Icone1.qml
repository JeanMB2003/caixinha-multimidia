import QtQuick
import ".."
// um app da bandeja: tocar abre do jeito dele; segurar ou botao direito, menu
Item { id: i; property var d: ({ app: "", nome: "", img: "", novos: 0 }); property bool pega: ma.pressed
    signal tocou(); signal menu()
    Rectangle { anchors.fill: parent; anchors.margins: 2; radius: 18; color: Qt.rgba(1, 1, 1, ma.pressed ? .16 : passa.hovered ? .08 : 0) }
    HoverHandler { id: passa; onHoveredChanged: bandejaItem.dica = hovered ? i.d.nome : "" }
    Bolinha { visible: !!i.d.app; ident: i.d.app; tam: 48; anchors.centerIn: parent }
    Rectangle { visible: !i.d.app; width: 48; height: 48; radius: 24; anchors.centerIn: parent; color: Qt.rgba(1, 1, 1, .14)
        Image { id: im; visible: status === Image.Ready; anchors.centerIn: parent; width: 28; height: 28; source: i.d.app ? "" : i.d.img; sourceSize: Qt.size(64, 64); fillMode: Image.PreserveAspectFit; mipmap: true }
        Txt { visible: !im.visible; anchors.centerIn: parent; text: i.d.nome.charAt(0).toUpperCase(); tam: 20; font.weight: Font.DemiBold } }
    Rectangle { visible: i.d.novos > 0 || !!i.d.chama; height: i.d.novos ? 20 : 13; width: i.d.novos ? Math.max(20, nn.implicitWidth + 11) : 13; radius: height / 2; x: parent.width / 2 + 10; y: 8; color: "#FF5A52"
        Txt { id: nn; anchors.centerIn: parent; text: i.d.novos > 99 ? "99+" : i.d.novos || ""; tam: 13; font.weight: Font.DemiBold } }
    MouseArea { id: ma; anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; pressAndHoldInterval: 450; property bool longo: false
        onPressed: e => { longo = false; if (e.button === Qt.RightButton) i.menu() } onPressAndHold: e => { if (e.button === Qt.LeftButton) { longo = true; i.menu() } } onClicked: e => { if (e.button === Qt.LeftButton && !longo) i.tocou() } } }
