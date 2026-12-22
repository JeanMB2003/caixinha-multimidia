import QtQuick
import ".."
import "../arquivos" as Ar
import "../abrir" as Ab
// painel da barra, como no ChromeOS: em cima os fixados, sozinhos; embaixo, juntos, capturas de tela e downloads
Item { id: r0; readonly property var v: gd.v; readonly property real lc: (width - 32 - 10) / 2
    width: 452; height: co.height; x: raiz.width - width - 8; y: Math.max(8, (raiz.teclado ? tecladoItem.y : raiz.height - 74) - height - 12)
    enabled: raiz.guardados; opacity: raiz.guardados ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 150 } }
    transform: Translate { y: raiz.guardados ? 0 : 16; Behavior on y { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } } }
    onVisibleChanged: if (visible) gd.atualiza()
    function abre(f) { raiz.guardados = false; if (f.t === "pasta") { arq.vai(f.p); raiz.mostra("arquivos", "cheia") } else arq.abre(f.p) }
    function lugar(l) { raiz.guardados = false; arq.vai(l); raiz.mostra("arquivos", "cheia") }
    function menu(f, x, y) { var fx = arq.fixos.indexOf(f.p) >= 0
        menuApp.abreCom([["open_in_new", "Abrir", () => r0.abre(f)], ["push_pin", fx ? "Tirar dos favoritos" : "Favoritar", () => arq.fixa([f.p])], ["folder_open", "Ver na pasta", () => r0.lugar(f.p.substring(0, f.p.lastIndexOf("/")))], null, ["delete", "Mandar para a lixeira", () => arq.apaga([f.p])]], x, y, y + 20); menuApp.de = "barra" }
    component Cx: Rectangle { default property alias d: cc.data; width: r0.width; height: cc.height + 28; radius: 26; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14); MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} } Column { id: cc; x: 16; y: 12; width: parent.width - 32; spacing: 8 } }
    component Cab: Item { property string t; property string l; width: parent.width; height: 34; Txt { x: 2; text: parent.t; tam: 16; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter } Icone { visible: !!parent.l; text: "chevron_right"; tam: 24; anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter } MouseArea { anchors.fill: parent; enabled: !!parent.l; onClicked: r0.lugar(parent.l) } }
    component Nada: Txt { width: parent.width; height: 34; x: 2; tam: 14; opacity: .7; verticalAlignment: Text.AlignVCenter }
    component Chips: Grid { id: gch; property var l: []; columns: 2; spacing: 10; Repeater { model: gch.l; Chip { required property var modelData; f: modelData; width: r0.lc; onAbriu: r0.abre(f); onMenu: (x, y) => r0.menu(f, x, y) } } }
    Column { id: co; spacing: 8
        Cx { Cab { t: "Fixados"; l: r0.v.fixos.length ? "fixos" : "" } Chips { visible: r0.v.fixos.length > 0; l: r0.v.fixos } Nada { visible: !r0.v.fixos.length; text: "Favorite um arquivo para ele ficar aqui" } }
        Cx { Cab { t: "Capturas de tela"; l: "imagens" }
            Row { visible: r0.v.capturas.length > 0; spacing: 10; Repeater { model: r0.v.capturas; Ar.Miniatura { id: mc; required property var modelData; width: (painelGuardados.width - 32 - 20) / 3; height: 84; raio: 16; t: "img"; p: modelData.p
                MouseArea { anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; onClicked: e => { if (e.button === Qt.RightButton) { var q = mapToItem(raiz, e.x, e.y); painelGuardados.menu(mc.modelData, q.x, q.y) } else painelGuardados.abre(mc.modelData) } onPressAndHold: e => { var q = mapToItem(raiz, e.x, e.y); if (!ponteiro.visible) painelGuardados.menu(mc.modelData, q.x, q.y) } } } } }
            Nada { visible: !r0.v.capturas.length; text: "Nenhuma captura ainda" }
            Item { width: 1; height: 4 }
            Cab { t: "Downloads recentes"; l: "baixados" }
            Repeater { model: r0.v.baixando; Rectangle { id: bx; required property var modelData; width: r0.width - 32; height: 52; radius: 16; color: Qt.rgba(1, 1, 1, .09); Item { x: 9; width: 34; height: 34; anchors.verticalCenter: parent.verticalCenter; Icone { anchors.centerIn: parent; text: "download"; tam: 20 } Ab.Gira { anchors.fill: parent; traco: 3; vale: r0.visible } }
                Column { x: 52; width: parent.width - 62; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: bx.modelData.n; tam: 14; font.weight: Font.DemiBold; elide: Text.ElideMiddle } Txt { tam: 13; opacity: .75; text: "Baixando, " + bx.modelData.g + " até agora" } } } }
            Chips { visible: r0.v.baixados.length > 0; l: r0.v.baixados } Nada { visible: !r0.v.baixados.length && !r0.v.baixando.length; text: "Nada baixado ainda" } } } }
