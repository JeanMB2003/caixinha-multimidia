import QtQuick
import ".."
import "../pecas"
Caixa { Puxa { f: () => som.le() }
    Repeater { id: fm1; readonly property var de: som.saidas; model: de.length; Lin { required property int index; readonly property var modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ({}); marca: true; marcada: modelData.on; nome: modelData.nome; sub: modelData.sub; onTocou: som.usa(modelData.id) } }
    Lin { visible: !som.saidas.length; nome: "Vendo as saídas…" } }
