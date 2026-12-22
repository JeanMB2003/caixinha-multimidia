import QtQuick
import ".."
import "../pecas"
// uma opcao que mora no Home Assistant: lista, numero ou chave, conforme o que ele oferece
Column { id: d; property string chave; property string nome; property string dica; property var rotulos: ({}); readonly property var e: hv.v[chave]; readonly property bool lista: !!e && e.ops.length > 0; readonly property bool liga: !!e && (e.v === "on" || e.v === "off"); width: parent ? parent.width : 400; visible: !!e
    // sem o nome tecnico na frente; o "(OWW)" so fica quando existem duas palavras iguais
    function limpo(o) { var t = o.replace(/^.* - /, ""), s = t.replace(" (OWW)", ""); if (s !== t && e.ops.some(q => q !== o && q.replace(/^.* - /, "") === s)) s += " 2"; s = s.replace(/_/g, " "); return s.charAt(0).toUpperCase() + s.slice(1) }
    readonly property bool longa: lista && e.ops.length > 5       // muitas opcoes: so a escolhida, e a lista abre ao tocar
    property bool abre: false
    function rotulo(o) { return rotulos[o] || limpo(o) }
    Lin { risco: d.y > 1; toca: d.longa; onTocou: d.abre = !d.abre; nome: d.nome; sub: d.longa ? d.rotulo(d.e.v) : d.dica; Icone { visible: d.longa; text: d.abre ? "expand_less" : "expand_more"; tam: 26 } Chave { visible: d.liga; valor: !!d.e && d.e.v === "on"; onMudou: v => hv.poe(d.chave, v) }
        Row { visible: !d.liga && !d.lista; spacing: 8; Redondo { icone: "remove"; tam: 40; onTocou: hv.poe(d.chave, Math.max(d.e.min, +(+d.e.v - d.e.passo).toFixed(3))) } Txt { width: 56; height: 40; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: d.e ? String(+(+d.e.v).toFixed(2)).replace(".", ",") : ""; font.weight: Font.DemiBold } Redondo { icone: "add"; tam: 40; onTocou: hv.poe(d.chave, Math.min(d.e.max, +(+d.e.v + d.e.passo).toFixed(3))) } } }
    Fichas { visible: d.lista && (!d.longa || d.abre); bottomPadding: 10; opcoes: d.e ? d.e.ops.map(o => [o, d.rotulo(o)]) : []; valor: d.e ? d.e.v : ""; onMudou: v => { hv.poe(d.chave, v); d.abre = false } } }
