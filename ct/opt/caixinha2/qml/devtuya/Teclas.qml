import QtQuick
import "Tipos.js" as T
// as teclas de um aparelho em quadros que ligam ao toque
Grid { id: g; property var a: ({}); property string forma: "alto"; property string so; property string menos; readonly property var ts: T.teclas(a).filter(k => (!so || k.dp === so) && k.dp !== menos);      // so: uma tecla; menos: todas as outras
    readonly property int n: ts.length
    width: parent ? parent.width : 400; spacing: 10; columns: n === 4 ? 2 : Math.max(1, Math.min(n, width < 460 ? 2 : 3)); readonly property real um: (width - spacing * (columns - 1)) / columns
    Repeater { model: g.n
        Quadro { required property int index; readonly property var q: g.ts[index] || ({}); width: g.um; forma: g.forma; chave: true; enabled: !!g.a.ligado; on: q.v === true; icone: q.uso === "tomada" ? "power" : "lightbulb"
            readonly property bool tomada: q.uso === "tomada"; readonly property string estado: tomada ? (aceso ? "Ligada" : "Desligada") : aceso ? "Acesa" : "Apagada"
            // sozinha na tela, o nome ja esta no titulo: o quadro diz o estado
            readonly property bool sozinha: g.n === 1 && forma === "alto"
            nome: sozinha ? estado : g.n === 1 && !g.menos ? T.unica(g.a).nome || q.nome || "" : T.nomeTecla(g.a, q); sub: sozinha ? (tomada ? (aceso ? "Toque para desligar" : "Toque para ligar") : aceso ? "Toque para apagar" : "Toque para acender") : forma === "baixo" ? "" : estado
            onMudou: v => dv.manda(g.a.ref, q.dp, v) } } }
