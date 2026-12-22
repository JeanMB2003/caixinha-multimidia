import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { id: p; spacing: 12
    component Hora: Row { id: h; property int v; signal mudou(int v); spacing: 6; Redondo { icone: "remove"; tam: 40; onTocou: h.mudou((h.v + 23) % 24) } Txt { width: 54; height: 40; text: h.v + "h"; tam: 17; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter } Redondo { icone: "add"; tam: 40; onTocou: h.mudou((h.v + 1) % 24) } }
    Caixa { Lin { icone: "do_not_disturb_on"; cor: "#5A4BC0"; nome: "Não perturbe agora"; sub: "Os avisos vão direto para a central"; Chave { valor: !!aj.v.dnd_agora; onMudou: v => aj.muda("dnd_agora", v) } } }
    Caixa { Lin { nome: "Ligar sozinho"; Chave { valor: !!aj.v.dnd_prog; onMudou: v => aj.muda("dnd_prog", v) } }
        Lin { visible: !!aj.v.dnd_prog; nome: "Começa"; Hora { v: aj.v.dnd_ini; onMudou: v => aj.muda("dnd_ini", v) } } Lin { visible: !!aj.v.dnd_prog; nome: "Termina"; Hora { v: aj.v.dnd_fim; onMudou: v => aj.muda("dnd_fim", v) } }
        Row { visible: !!aj.v.dnd_prog; spacing: 6; bottomPadding: 10; Repeater { model: ["S", "T", "Q", "Q", "S", "S", "D"]; Rectangle { id: q; required property int index; required property string modelData; readonly property bool on: aj.v.dnd_dias.indexOf(index) >= 0; width: 42; height: 42; radius: 21; color: on ? raiz.realce : Qt.rgba(1, 1, 1, .12); Txt { anchors.centerIn: parent; text: q.modelData; tam: 15; font.weight: Font.DemiBold; color: q.on ? raiz.sobreRealce : "white" }
            MouseArea { anchors.fill: parent; onClicked: aj.muda("dnd_dias", q.on ? aj.v.dnd_dias.filter(x => x !== q.index) : aj.v.dnd_dias.concat([q.index]).sort()) } } } } }
    Rotulo { text: "O que passa mesmo assim" }
    Caixa { Lin { icone: "person"; cor: "#5A4BC0"; nome: "Pessoa na câmera"; Chave { valor: !!aj.v.dnd_cam_urgente; onMudou: v => aj.muda("dnd_cam_urgente", v) } } Lin { icone: "alarm"; cor: "#3949AB"; nome: "Alarme e temporizador"; sub: "Sempre tocam" } }
    Caixa { Lin { icone: "volume_down"; cor: "#7A5BD6"; nome: "Limitar o volume"; sub: "Enquanto estiver ligado"; Chave { valor: !!aj.v.dnd_limitar; onMudou: v => aj.muda("dnd_limitar", v) } } Fichas { visible: !!aj.v.dnd_limitar; bottomPadding: 10; opcoes: [[10, "10%"], [20, "20%"], [30, "30%"], [50, "50%"]]; valor: aj.v.dnd_limite; onMudou: v => aj.muda("dnd_limite", v) } } }
