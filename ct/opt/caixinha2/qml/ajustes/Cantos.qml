import QtQuick
import ".."
import "../pecas"
// um ajuste de canto redondo que vale por monitor: fechado, uma linha so; tocou, abre um para todos e um para cada monitor
Column { id: c; width: parent ? parent.width : 400
    property string nome; property string dica; property string icone; property string cor: "#5A4BC0"
    property var tem: k => false                 // o monitor desta chave esta arredondado?
    property var poe: (l, sim) => {}             // muda os desta lista de chaves
    property bool abre: false; property bool risco: false
    readonly property var mons: mon.mesa.mons
    readonly property var chaves: mons.map((m, i) => i ? m.edid || m.id : "caixinha")      // "caixinha": a chave guardada do primeiro monitor
    readonly property int quantos: chaves.filter(k => tem(k)).length
    Lin { risco: c.risco; icone: c.icone; cor: c.cor; nome: c.nome; toca: true; onTocou: c.abre = !c.abre
        sub: c.dica + " · " + (!c.quantos ? "Desligado" : c.quantos < c.mons.length ? "Em " + c.quantos + " de " + c.mons.length : "Ligado")
        Icone { text: c.abre ? "expand_less" : "expand_more"; tam: 24 } }
    Item { width: parent.width; height: c.abre ? den.height : 0; clip: true; visible: height > 0; Behavior on height { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        Column { id: den; x: 48; width: parent.width - 48
            Lin { visible: c.mons.length > 1; nome: "Em todos"; Chave { valor: c.quantos === c.mons.length; onMudou: v => c.poe(c.chaves, v) } }
            Repeater { model: c.mons.length; Lin { id: l; required property int index; readonly property string k: c.chaves[index] || ""; risco: index > 0 || c.mons.length > 1
                nome: c.mons[index] ? c.mons[index].num + " · " + c.mons[index].nome : ""; Chave { valor: c.tem(l.k); onMudou: v => c.poe([l.k], v) } } } } } }
