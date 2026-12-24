import QtQuick
// tracinhos do caminho: quantos ja foram
Row { id: p; property int feito: 1; property int total: dv.tr.ref || dv.pagina === "troca" ? 3 : 4; width: parent ? parent.width : 400; spacing: 6
    Repeater { model: p.total; Rectangle { required property int index; width: (p.width - 6 * (p.total - 1)) / p.total; height: 5; radius: 3; color: index < p.feito ? raiz.realce : Qt.rgba(1, 1, 1, .18) } } }
