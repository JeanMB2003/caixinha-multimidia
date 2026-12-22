import QtQuick
import ".."
import "../pecas"
// "Voz da resposta": tocar escolhe e ja fala uma frase curta
Subida { id: ev; titulo: "Voz da resposta"
    Txt { visible: !hv.vozes.lista.length; x: 4; text: "Perguntando ao Home Assistant…"; tam: 15; opacity: .75 }
    Caixa { visible: hv.vozes.lista.length > 0
        Repeater { model: hv.vozes.lista; Lin { id: lv; required property var modelData; readonly property bool sim: hv.vozes.atual === modelData.id; readonly property bool fala: hv.falando === modelData.id
            icone: fala ? "graphic_eq" : "play_arrow"; cor: fala ? raiz.realce : Qt.rgba(1, 1, 1, .12); nome: modelData.nome; sub: fala ? (sim ? "Falando…" : "Trocando…") : ""; toca: true; onTocou: hv.escolheVoz(modelData.id)
            Icone { visible: lv.sim; text: "check_circle"; tam: 24; color: raiz.realce } } } } }
