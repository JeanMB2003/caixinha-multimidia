import QtQuick
import ".."
import "../widgets/Listas.js" as L
// um app inteiro numa pagina da tela inicial. A barra de baixo continua no lugar
Item { id: pa
    property string app; property bool perto: false
    readonly property bool viva: ini.vista && perto && !ini.organizando
    property bool acordada: false              // video so liga com a pagina parada, para nao engasgar o deslizar
    onVivaChanged: acorda.restart()
    Component.onCompleted: acorda.restart()
    Timer { id: acorda; interval: 300; onTriggered: if (pa.viva && ini.listaPg.moving) restart(); else pa.acordada = pa.viva }
    readonly property var telas: ({ casa: "../casa/PaginaDeck.qml", cameras: "../cameras/Pagina.qml", links: "../links/Pagina.qml", relogio: "../Relogio.qml", musicas: "../musica/Pagina.qml", arquivos: "../arquivos/Pagina.qml", fotos: "../fotos/Pagina.qml", monitor: "../monitor/Pagina.qml" })
    Rectangle { anchors.fill: parent; anchors.margins: 10; anchors.bottomMargin: 0; radius: 30; color: Qt.alpha(raiz.painel, .86); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12) }
    // o vazio do app: segurar (ou botao direito) edita a tela inicial. Em cima de uma lista que rola, a roda e so dela
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; pressAndHoldInterval: 500
        onPressAndHold: ini.editando = true; onClicked: e => { if (e.button === Qt.RightButton) ini.editando = true }
        onWheel: e => { e.accepted = L.sob(cx1, this, e.x, e.y) } }
    Item { id: cx1; anchors.fill: parent; anchors.margins: 10; anchors.bottomMargin: 0; clip: true
        Loader { id: ld; anchors.fill: parent; asynchronous: true; active: !!pa.app; visible: pa.perto; source: pa.telas[pa.app] ? Qt.resolvedUrl(pa.telas[pa.app]) : ""; enabled: !ini.editando
            onLoaded: { if (item.noInicio !== undefined) item.noInicio = true } } }
    // editando: nada do app responde, e da para ver que a pagina e dele
    MouseArea { visible: ini.editando; anchors.fill: parent; onWheel: e => e.accepted = false
        Rectangle { anchors.fill: parent; anchors.margins: 10; anchors.bottomMargin: 0; radius: 30; color: "black"; opacity: .45 }
        Rectangle { anchors.centerIn: parent; width: ro.width + 44; height: 56; radius: 28; color: raiz.realce; Row { id: ro; spacing: 10; anchors.centerIn: parent; Icone { text: "view_carousel"; tam: 24; color: raiz.sobreRealce; anchors.verticalCenter: parent.verticalCenter } Txt { text: "Organizar páginas"; font.weight: Font.DemiBold; color: raiz.sobreRealce; anchors.verticalCenter: parent.verticalCenter } }
            MouseArea { anchors.fill: parent; onClicked: ini.organiza(true) } } }
}
