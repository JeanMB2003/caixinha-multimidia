import QtQuick
// painel do "+N": os apps abertos que nao couberam na barra
Rectangle {
    id: p
    readonly property var itens: barra.sobra
    readonly property int colunas: Math.min(5, Math.max(1, itens.length))
    width: colunas * 72 + 28; readonly property int linhas: Math.ceil(itens.length / 5)
    height: Math.min(6.5, linhas) * 84 + 24; radius: 26
    x: Math.max(12, Math.min(raiz.width - width - 12, barra.xDe(barra.itens.length) - 50)); y: raiz.height - 86 - height
    color: Qt.alpha(raiz.painel, .97); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
    opacity: !raiz.mais ? 0 : arrasto.ativo && arrasto.de === "mais" && arrasto.zona !== "" ? .02 : 1   // arrastando: some, mas continua com o toque
    visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 150 } }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
    Flickable { x: 14; y: 14; width: p.width - 28; height: p.height - 24; contentHeight: p.linhas * 84; clip: true; interactive: contentHeight > height + 1; boundsBehavior: Flickable.StopAtBounds
      Grid {
        columns: 5
        Repeater {
            model: p.itens
            Item {
                id: it
                required property string modelData
                width: 72; height: 84; opacity: arrasto.ativo && arrasto.ident === modelData ? 0 : 1
                Bolinha { id: bo; ident: it.modelData; tam: 46; x: 13; y: 5; scale: tq.pressed ? .9 : tq.sob ? 1.1 : 1; Behavior on scale { NumberAnimation { duration: 130; easing.type: Easing.OutCubic } } }
                PontoApp { ident: it.modelData }
                Txt { y: 61; width: 70; anchors.horizontalCenter: parent.horizontalCenter; horizontalAlignment: Text.AlignHCenter; tam: 13; opacity: .85; text: (raiz.app(it.modelData) || { nome: "" }).nome }
                ToqueApp { id: tq; anchors.fill: parent; ident: it.modelData; de: "mais"; circulo: bo; onTocou: { raiz.mais = false; raiz.mostra(it.modelData, "cheia") } }
            }
        }
    }
    }
}
