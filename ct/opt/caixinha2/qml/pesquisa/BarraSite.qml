import QtQuick
import ".."
// em cima do site aberto pela busca: voltar, endereco, guardar no Links e encolher de volta para os resultados
Rectangle { id: b; height: 52; color: raiz.barraCor
    Row { x: 8; height: parent.height; spacing: 8
        Redondo { tam: 38; icone: "arrow_back"; anchors.verticalCenter: parent.verticalCenter; onTocou: pq.volta() } }
    Rectangle { x: 54; width: bs.x - x - 8; height: 38; radius: 19; color: Qt.rgba(1, 1, 1, .1); anchors.verticalCenter: parent.verticalCenter; clip: true
        Icone { x: 14; text: "lock"; tam: 16; opacity: .7; anchors.verticalCenter: parent.verticalCenter; visible: (pq.pagina.u || "").startsWith("https") }
        Txt { x: 38; width: parent.width - 52; anchors.verticalCenter: parent.verticalCenter; tam: 15; text: pq.pagina.host || "" }
        Rectangle { anchors.bottom: parent.bottom; height: 3; color: raiz.realce; width: bw.carrega ? parent.width * .85 : parent.width; opacity: bw.carrega ? 1 : 0; Behavior on width { NumberAnimation { duration: bw.carrega ? 2600 : 200; easing.type: Easing.OutCubic } } Behavior on opacity { NumberAnimation { duration: 260 } } } }
    Row { id: bs; anchors.right: parent.right; anchors.rightMargin: 8; height: parent.height; spacing: 8
        Redondo { id: gu; property bool foi: false; tam: 38; icone: foi ? "check" : "add_link"; anchors.verticalCenter: parent.verticalCenter; onTocou: { var p = pq.pagina; if (lk.poe({ url: p.u, nome: (p.nome || "").slice(0, 40) })) { foi = true; volta1.restart(); raiz.avisa("Guardado no Links") } } Timer { id: volta1; interval: 1600; onTriggered: gu.foi = false } }
        Redondo { tam: 38; icone: "close_fullscreen"; anchors.verticalCenter: parent.verticalCenter; onTocou: pq.resultados(bw.ultimo) } } }
