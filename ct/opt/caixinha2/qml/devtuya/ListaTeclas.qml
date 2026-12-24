import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// as teclas para dar nome. Apertou na parede: ela acende aqui
Caixa { id: c; property var a: ({}); property string menos; readonly property var ts: T.todasTeclas(a).filter(k => k.dp !== menos); readonly property var mexeu: a.mexeu || ({}); property int vez: -1; property string apertou; visible: ts.length > 0; signal abriu(string dp)
    Component.onCompleted: vez = mexeu.vez || 0
    onMexeuChanged: if (vez >= 0 && mexeu.vez && mexeu.vez !== vez) { vez = mexeu.vez; apertou = mexeu.dp; apaga.restart() }
    Timer { id: apaga; interval: 6000; onTriggered: c.apertou = "" }
    Repeater { model: c.ts.length
        Lin { id: l; required property int index; readonly property var q: c.ts[index] || ({}); readonly property bool semNome: T.deFabrica(q.nome); readonly property string onde: q.uso === "nao" ? "não usada" : q.area || ""
            risco: index > 0; icone: q.uso === "tomada" ? "power" : q.uso === "nao" ? "block" : "lightbulb"; cor: semNome || q.uso === "nao" ? "#5F6B8A" : q.uso === "tomada" ? "#149a72" : "#c98a0c"; nome: q.nome || ""; seta: true; onTocou: c.abriu(q.dp)
            sub: semNome ? (q.uso === "nao" ? "Não usada. Toque para escolher" : "Toque para dar nome") : (c.a.tipo === "out" ? "Função " : "Tecla ") + q.dp + (onde ? " · " + onde : "")
            Rectangle { visible: c.apertou === l.q.dp; width: tx.width + 20; height: 26; radius: 13; color: raiz.realce; anchors.verticalCenter: parent.verticalCenter; Txt { id: tx; anchors.centerIn: parent; text: "você apertou"; tam: 13; font.weight: Font.DemiBold; color: raiz.sobreRealce } } } } }
