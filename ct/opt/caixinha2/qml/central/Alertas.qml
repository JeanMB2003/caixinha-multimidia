import QtQuick
import ".."
import "../pecas"
Caixa { id: a; property int max: 4
    Repeater { model: wd.alertas.slice(0, a.max); Lin { id: l; required property var modelData; icone: modelData.icone || "notifications"; cor: "#5A4BC0"; nome: modelData.nome + " · " + modelData.local; sub: modelData.hora + " · " + modelData.dura; toca: !!modelData.clipe; onTocou: { raiz.central = false; raiz.tocaClipe(modelData) } Icone { visible: !!l.modelData.clipe; text: "play_arrow"; tam: 24 } } }
    Txt { visible: !wd.alertas.length; height: 48; verticalAlignment: Text.AlignVCenter; opacity: .75; text: "Nenhum alerta hoje" } }
