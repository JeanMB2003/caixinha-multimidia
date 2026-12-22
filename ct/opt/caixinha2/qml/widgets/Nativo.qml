import QtQuick
import ".."
// widget do Linux (KDE): uma janela de verdade, encaixada aqui. Quem abre e guarda a janela e o Nativos.qml
Item { id: p
    readonly property var j: { nativos.rev; return nativos.janelas[w.chave] || null }
    readonly property string estado: { nativos.rev; return nativos.estados[w.chave] || "" }
    function pede() { if (!w.amostra && w.chave && w.cfg.plugin && !j) nativos.pede(w.chave, w.cfg.plugin) }
    Component.onCompleted: pede()
    readonly property var topo: j ? j.t : null
    function mede() { if (topo && width > 20 && height > 20) topo.sendConfigure(Qt.size(Math.round(width), Math.round(height)), [4]) }
    onTopoChanged: mede()
    onWidthChanged: espera.restart()
    onHeightChanged: espera.restart()
    Timer { id: espera; interval: 200; onTriggered: p.mede() }
    Recorte { anchors.fill: parent; raio: w.cfg.canto
        Rectangle { anchors.fill: parent; color: raiz.painel; opacity: .9 }
        Loader { active: !!p.j; anchors.fill: parent; sourceComponent: Item { id: q
            Superficie { id: s; Component.onCompleted: shellSurface = p.j.s
                readonly property size d: surface ? surface.destinationSize : Qt.size(1, 1)
                // janela com tamanho minimo maior que o widget: encolhe em vez de cortar
                scale: Math.min(1, p.width / Math.max(1, d.width), p.height / Math.max(1, d.height)) / raiz.densidade
                x: (p.width - width * scale) / 2; y: (p.height - height * scale) / 2 } } } }
    Loader { active: !!p.j; sourceComponent: MenusDe { dono: p.j ? p.j.s : null } }
    Column { visible: !p.j; anchors.centerIn: parent; spacing: 6
        Icone { anchors.horizontalCenter: parent.horizontalCenter; text: p.estado === "falhou" ? "refresh" : "extension"; tam: 34 }
        Txt { width: p.width - 20; horizontalAlignment: Text.AlignHCenter; text: w.cfg.nome || "Widget do Linux"; tam: 15; font.weight: Font.DemiBold }
        Txt { width: p.width - 20; horizontalAlignment: Text.AlignHCenter; text: p.estado === "falhou" ? "Fechou. Toque para abrir de novo" : p.estado ? "Abrindo…" : ""; tam: 13; opacity: .75 } }
    MouseArea { anchors.fill: parent; enabled: !p.j && p.estado === "falhou"; onClicked: p.pede() } }
