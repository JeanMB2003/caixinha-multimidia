import QtQuick
import ".."
import "../pecas"
Rola { id: p; property date mes: new Date(raiz.agora.getFullYear(), raiz.agora.getMonth(), 1)
    readonly property string titulo: { var s = Qt.locale("pt_BR").standaloneMonthName(mes.getMonth()); return s.charAt(0).toUpperCase() + s.slice(1) + " de " + mes.getFullYear() }
    function anda(n) { mes = new Date(mes.getFullYear(), mes.getMonth() + n, 1) }
    function pascoa(a) { var g = a % 19, c = Math.floor(a / 100), h = (c - Math.floor(c / 4) - Math.floor((8 * c + 13) / 25) + 19 * g + 15) % 30, i = h - Math.floor(h / 28) * (1 - Math.floor(29 / (h + 1)) * Math.floor((21 - g) / 11)), j = (a + Math.floor(a / 4) + i + 2 - c + Math.floor(c / 4)) % 7, l = i - j, m = 3 + Math.floor((l + 40) / 44); return new Date(a, m - 1, l + 28 - 31 * Math.floor(m / 4)) }
    function feriados(a) { var l = [[0, 1, "Ano-novo"], [3, 21, "Tiradentes"], [4, 1, "Dia do Trabalho"], [8, 7, "Independência"], [9, 12, "Nossa Senhora Aparecida"], [10, 2, "Finados"], [10, 15, "Proclamação da República"], [10, 20, "Consciência Negra"], [11, 25, "Natal"]].map(x => ({ d: new Date(a, x[0], x[1]), n: x[2] })), q = pascoa(a), v = (k, n) => l.push({ d: new Date(a, q.getMonth(), q.getDate() + k), n: n })
        v(-47, "Carnaval"); v(-2, "Sexta-feira Santa"); v(0, "Páscoa"); v(60, "Corpus Christi"); return l.sort((x, y) => x.d - y.d) }
    readonly property var fer: feriados(mes.getFullYear())
    readonly property var proximos: { var h = new Date(raiz.agora.getFullYear(), raiz.agora.getMonth(), raiz.agora.getDate()); return feriados(h.getFullYear()).concat(feriados(h.getFullYear() + 1)).filter(x => x.d >= h).slice(0, 3) }
    Caixa { Grid { columns: 7; width: parent.width; Repeater { model: ["D", "S", "T", "Q", "Q", "S", "S"]; Txt { required property string modelData; width: (p.width - 28) / 7; height: 32; horizontalAlignment: Text.AlignHCenter; text: modelData; tam: 13; opacity: .75 } }
        Repeater { model: 42; Item { id: q; required property int index; readonly property date d: new Date(p.mes.getFullYear(), p.mes.getMonth(), index - p.mes.getDay() + 1); readonly property bool hoje: d.toDateString() === raiz.agora.toDateString(); readonly property bool dele: d.getMonth() === p.mes.getMonth(); readonly property bool fe: p.fer.some(x => x.d.toDateString() === d.toDateString())
            width: (p.width - 28) / 7; height: 40; Rectangle { visible: q.hoje; anchors.centerIn: parent; width: 38; height: 38; radius: 19; color: raiz.realce } Txt { anchors.centerIn: parent; text: q.d.getDate(); tam: 15; font.weight: Font.DemiBold; opacity: q.dele ? 1 : .35; color: q.hoje ? raiz.sobreRealce : "white" }
            Rectangle { visible: q.fe; width: 5; height: 5; radius: 3; color: q.hoje ? raiz.sobreRealce : raiz.realce; anchors.horizontalCenter: parent.horizontalCenter; y: 33 } } } } }
    Rotulo { text: "Próximos feriados" }
    Caixa { Repeater { id: fm1; readonly property var de: p.proximos; model: de.length; Lin { required property int index; readonly property var modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ({}); icone: "celebration"; cor: "#B2387E"; nome: modelData.n; sub: ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"][modelData.d.getDay()] + ", " + Qt.formatDate(modelData.d, "dd/MM") } } } }
