import QtQuick
import ".."
import "../abrir" as Ab
import "../widgets" as W
// onde os resultados do Google aparecem: a janela de verdade do Chromium, encaixada aqui (Buscador.qml)
Item { id: r; property bool vista: false; property real raio: 26; signal mostra()
    readonly property bool meu: bw.dono === r
    readonly property string estado: meu ? bw.estado : ""
    function lugar() { var a = mapToItem(raiz, 0, 0), b = mapToItem(raiz, width, height); return { x: a.x, y: a.y, w: b.x - a.x, h: b.y - a.y } }
    function mede() { if (meu && bw.t && !bw.uid && width > 40 && height > 40) bw.t.sendConfigure(Qt.size(Math.round(width), Math.round(height)), [1, 4]) }
    onEstadoChanged: if (estado === "aqui") mede()
    onVistaChanged: { if (vista) { bw.volta(r); mede() } else bw.larga(r) }
    onWidthChanged: espera.restart()
    onHeightChanged: espera.restart()
    Component.onDestruction: if (bw.dono === r) { bw.larga(r); bw.dono = null }
    Timer { id: espera; interval: 180; onTriggered: r.mede() }
    W.Recorte { anchors.fill: parent; raio: r.raio
        Rectangle { anchors.fill: parent; color: "#1F1F23" }
        Loader { active: r.estado === "aqui" && r.vista && !!bw.s; anchors.fill: parent; sourceComponent: Item {
            Superficie { id: s; Component.onCompleted: { shellSurface = bw.s; takeFocus() }
                readonly property size d: surface ? surface.destinationSize : Qt.size(1, 1)
                // o Chromium tem uma largura minima: abaixo dela encolhe em vez de cortar
                scale: Math.min(1, r.width / Math.max(1, d.width)) / raiz.densidade; x: (r.width - width * scale) / 2 } } } }
    Loader { active: r.estado === "aqui" && r.vista; anchors.fill: parent; sourceComponent: MenusDe { dono: bw.s } }
    // fininho em cima enquanto a pagina carrega
    Rectangle { y: 0; x: r.raio; height: 3; radius: 1.5; color: raiz.realce; width: bw.carrega ? (r.width - 2 * r.raio) * .85 : r.width - 2 * r.raio; opacity: bw.carrega && r.estado === "aqui" ? 1 : 0
        Behavior on width { NumberAnimation { duration: bw.carrega ? 2600 : 200; easing.type: Easing.OutCubic } } Behavior on opacity { NumberAnimation { duration: 260 } } }
    Column { visible: r.estado !== "aqui"; anchors.centerIn: parent; spacing: 14
        Ab.Gira { width: 64; height: 64; anchors.horizontalCenter: parent.horizontalCenter; vale: r.estado === "abrindo" && r.vista; visible: r.estado === "abrindo" }
        Icone { visible: r.estado === "fora" || r.estado === "falhou"; anchors.horizontalCenter: parent.horizontalCenter; text: r.estado === "fora" ? "open_in_full" : "cloud_off"; tam: 44 }
        Txt { anchors.horizontalCenter: parent.horizontalCenter; tam: 17; opacity: .85; text: ({ abrindo: "Abrindo o Google…", fora: bw.mexendo ? "" : "O site está aberto em tela cheia", falhou: "O Chromium não abriu" })[r.estado] || "" }
        BotaoTexto { visible: r.estado === "falhou" || (r.estado === "fora" && !bw.mexendo); anchors.horizontalCenter: parent.horizontalCenter; destaque: true; texto: r.estado === "fora" ? "Mostrar" : "Tentar de novo"; onTocou: r.estado === "fora" ? raiz.mostra("busca", "cheia") : bw.deNovo() } } }
