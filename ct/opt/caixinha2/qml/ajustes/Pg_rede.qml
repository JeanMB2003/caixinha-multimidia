import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { spacing: 12; Internet { width: parent.width } Caixa { visible: !!red.cabo.ip; Lin { nome: "Endereço da caixinha"; sub: red.cabo.ip || "" } } }
