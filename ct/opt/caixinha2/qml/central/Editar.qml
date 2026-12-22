import QtQuick
import ".."
import "../pecas"
import "Tijolos.js" as T
// colocar, tirar e mudar de lugar (segurar e arrastar)
Rola { id: p
    readonly property var cf: aj.v.central
    function guarda(k, l) { var c = Object.assign({}, cf); c[k] = l; aj.muda("central", c) }
    function troca(k, id) { var l = cf[k].slice(), i = l.indexOf(id); if (i >= 0) l.splice(i, 1); else if (k === "redondos" && l.length >= 8 || k === "largos" && l.length >= 6) return cx.aviso("Não cabe mais: tire um antes"); else l.push(id); guarda(k, l) }
    component Grade: Grid { id: g; property string chave; property bool dentro; property bool longo: chave === "largos"; columns: longo ? 2 : 4; spacing: 10; readonly property real cel: (p.width - 10 * (columns - 1)) / columns
        property string leva; property var ordem: dentro ? p.cf[chave] : Object.keys(longo ? T.L : T.R).filter(x => p.cf[chave].indexOf(x) < 0)
        Repeater { id: rp; model: g.ordem
            Item { id: it; required property string modelData; required property int index; width: g.cel; height: g.longo ? 62 : 86; z: ma.drag.active ? 5 : 0
                Item { id: mv; width: parent.width; height: parent.height; scale: ma.drag.active ? 1.06 : 1
                    Loader { width: parent.width; sourceComponent: g.longo ? cl : cr } Component { id: cl; Comprido { tipo: it.modelData; vivo: false } } Component { id: cr; Bola1 { tipo: it.modelData; vivo: false } }
                    Rectangle { x: g.longo ? -4 : 8; y: -4; width: 26; height: 26; radius: 13; color: g.dentro ? "white" : raiz.realce; Icone { anchors.centerIn: parent; text: g.dentro ? "remove" : "add"; tam: 19; color: "#2A1020" } } }
                MouseArea { id: ma; anchors.fill: parent; property bool pode: false; preventStealing: pode; pressAndHoldInterval: 250; drag.target: pode && g.dentro ? mv : undefined; onPressAndHold: pode = true; onClicked: if (!pode) p.troca(g.chave, it.modelData)
                    onReleased: { if (pode && g.dentro) { var c = Math.round((it.x + mv.x) / (g.cel + 10)), l = Math.round((it.y + mv.y) / (it.height + 10)), k = Math.max(0, Math.min(g.ordem.length - 1, l * g.columns + c)), o = g.ordem.filter(x => x !== it.modelData); o.splice(k, 0, it.modelData); mv.x = 0; mv.y = 0; p.guarda(g.chave, o) } Qt.callLater(() => { if (ma) ma.pode = false }) }
                    onCanceled: { mv.x = 0; mv.y = 0; pode = false } } } } }
    Rotulo { text: "Na central · segure e arraste" }
    Grade { chave: "largos"; dentro: true }
    Grade { chave: "redondos"; dentro: true }
    Rotulo { text: "Para colocar" }
    Grade { chave: "redondos"; dentro: false }
    Grade { chave: "largos"; dentro: false }
    Caixa { Lin { icone: "videocam"; cor: "#0E8F7E"; nome: "Câmera na central"; sub: "Ao vivo, com a mesma transmissão do resto"; Chave { valor: !!p.cf.camera; onMudou: v => p.guarda("camera", v) } }
        Lin { icone: "notifications"; cor: "#5A4BC0"; nome: "Avisos em cima da central"; Chave { valor: p.cf.avisos !== false; onMudou: v => p.guarda("avisos", v) } } }
}
