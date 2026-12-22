import QtQuick
import ".."
import "../pecas"
// por onde o som entra: vale para o Quíron e para os apps
Caixa { Repeater { model: [["traseiro", "Microfone traseiro", "Entrada rosa da placa-mãe"], ["frontal", "Microfone frontal", "Entrada da frente do gabinete"]]
    Lin { required property var modelData; marca: true; marcada: hv.mic.fonte === modelData[0]; nome: modelData[1]; sub: modelData[2]; onTocou: if (!marcada) hv.poeMic("fonte", modelData[0]) } } }
