import QtQuick
import ".."
// painel com uma lista curta: tocar escolhe e fecha. opcoes: [[valor, nome, explicacao, icone], ...]
Subida { id: eu; justa: true; property var opcoes: []; property var valor; property string nota; signal escolheu(var v)
    Caixa { Repeater { model: eu.opcoes; Lin { id: li; required property var modelData; readonly property bool sim: modelData[0] === eu.valor
        nome: modelData[1]; sub: modelData[2] || ""; icone: modelData[3] || ""; cor: sim ? raiz.realce : Qt.rgba(1, 1, 1, .12); toca: true; onTocou: { eu.aberta = false; if (!sim) eu.escolheu(modelData[0]) }
        Icone { visible: li.sim; text: "check_circle"; tam: 24; color: raiz.realce } } } }
    Txt { visible: !!text; x: 4; width: parent.width - 8; text: eu.nota; tam: 13; opacity: .75; wrapMode: Text.WordWrap; maximumLineCount: 4 } }
