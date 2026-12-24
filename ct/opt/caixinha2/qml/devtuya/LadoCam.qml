import QtQuick
// a imagem da camera e os controles dela. Em pe, um embaixo do outro; deitada, lado a lado, para os controles nao sairem da tela
Item { id: l; property var a: ({}); property real alto: 0; default property alias dentro: ct.data
    readonly property bool tem: !!im.cam; readonly property bool lado: tem && dv.width > dv.height && width >= 900; readonly property real alturaImagem: im.height
    width: parent ? parent.width : 400; height: lado ? Math.max(im.height, alto) : (tem ? im.height + (alto > 0 ? 12 : 0) : 0) + alto; visible: tem || alto > 0
    Imagem { id: im; a: l.a; width: l.lado ? Math.round((l.width - 14) / 2) : l.width }
    Item { id: ct; x: l.lado ? im.width + 14 : 0; y: l.lado || !l.tem ? 0 : im.height + 12; width: l.width - x; height: l.lado ? l.height : l.alto } }
