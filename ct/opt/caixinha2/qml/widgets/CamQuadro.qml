import QtQuick
import ".."
// uma camera: ao vivo, foto por minuto ou so quando toca
Item {
    id: q
    property string cam
    property string modo: "vivo"
    property bool nome: true
    property bool etiqueta: true
    property bool destaca: false
    property bool contorno: true     // no Alternar quem desenha e o CamRoda, por fora do corte redondo
    property real raio: 20
    property bool tocado: false
    readonly property var c: cx.cameras.find(x => x.id === cam) || ({})
    readonly property bool passa: w.vivo && (modo === "vivo" || tocado)
    // montado uma vez, o video nao e desfeito quando a tela inicial some: volta no ultimo quadro, sem recarregar
    property bool montado: false
    onPassaChanged: if (passa) montado = true
    Component.onCompleted: if (passa) montado = true
    readonly property bool mostraVideo: montado && (modo === "vivo" || passa)
    readonly property var alerta: destaca ? wd.alertas.find(a => a.agora && a.cam === cam) : undefined
    signal tocou()
    Recorte { anchors.fill: parent; raio: q.raio
        Rectangle { anchors.fill: parent; color: "#101014"; Icone { text: "videocam"; anchors.centerIn: parent; tam: Math.min(q.width, q.height) * .3; opacity: .35 } }
        Foto { anchors.fill: parent; visible: !q.mostraVideo; url: q.c.url || ""; cada: 60000; alt: 360 }
        Loader { anchors.fill: parent; active: q.montado; visible: q.mostraVideo; sourceComponent: Video { cam: q.cam; ligada: q.passa } }
        // viu algo: o contorno e cortado junto com a imagem, entao os cantos sao sempre os mesmos
        Contorno { visible: !!q.alerta && q.contorno; raio: q.raio } }
    component Selo: Rectangle { property alias texto: sx.text; property color cor: "#D0140C12"; property color tinta: "white"; property string ic; property bool ponto: false
        height: 26; radius: 13; width: sl.width + 20; color: cor
        Row { id: sl; anchors.centerIn: parent; spacing: 6
            Rectangle { visible: parent.parent.ponto; width: 8; height: 8; radius: 4; color: "#FF5A52"; anchors.verticalCenter: parent.verticalCenter }
            Icone { visible: !!parent.parent.ic; text: parent.parent.ic; tam: 15; color: parent.parent.tinta; anchors.verticalCenter: parent.verticalCenter }
            Txt { id: sx; tam: 13; font.weight: Font.DemiBold; color: parent.parent.tinta } } }
    Selo { visible: q.etiqueta && q.width > 150; x: 12; y: 12; ponto: q.mostraVideo; texto: q.mostraVideo ? "Ao vivo" : "Foto" }
    Selo { visible: !!q.alerta; anchors.right: parent.right; anchors.rightMargin: 12; y: 12; cor: w.ac; tinta: w.sobreAc; ic: q.alerta ? q.alerta.icone : ""; texto: q.alerta ? q.alerta.nome + (q.width > 280 ? " agora" : "") : "" }
    Selo { visible: q.nome && q.height > 90; x: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 12; texto: q.c.nome || "Sem câmera" }
    Timer { id: fim; interval: 20000; onTriggered: q.tocado = false }
    MouseArea { anchors.fill: parent; onClicked: if (q.modo === "toque" && !q.tocado) { q.tocado = true; fim.restart() } else q.tocou() }
}
