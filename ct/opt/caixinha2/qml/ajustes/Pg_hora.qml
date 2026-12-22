import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { spacing: 12; Caixa { Lin { icone: "schedule"; cor: "#1E88E5"; nome: raiz.hora; sub: raiz.dia } } Rotulo { text: "Fuso" } Caixa { Repeater { model: sis.fusos; Lin { required property var modelData; marca: true; marcada: sis.info.fuso === modelData[0]; nome: modelData[1]; onTocou: sis.poeFuso(modelData[0]) } } } }
