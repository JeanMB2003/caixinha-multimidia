import QtQuick
import ".."
Column { id: e; spacing: 16; readonly property var tem: tp.mundo.map(x => x.nome)
    Txt { text: "Cidades"; tam: 20; font.weight: Font.DemiBold }
    Flow { width: parent.width; spacing: 8; Repeater { model: tp.cidades; BotaoTexto { required property string modelData; height: 44; texto: modelData; destaque: e.tem.indexOf(modelData) >= 0; onTocou: tp.cidade(modelData) } } }
    BotaoTexto { width: parent.width; height: 54; texto: "Pronto"; destaque: true; onTocou: p.folha = "" } }
