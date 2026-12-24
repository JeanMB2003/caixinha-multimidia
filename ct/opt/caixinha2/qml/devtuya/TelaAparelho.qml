import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// interruptor, lampada, tomada, cortina e outros. No interruptor de varias teclas a pagina e da tecla tocada; as outras vem logo abaixo. Cada funcao que o motor manda cai no controle do seu tipo (k)
Tela { id: t; readonly property var a: dv.ap; readonly property var e: T.estado(a); readonly property bool fora: T.fora(a); readonly property bool varias: T.varias(a); readonly property var so: varias ? dv.luz || a : T.unica(a); titulo: (varias && dv.luz ? T.nomeTecla(a, dv.luz) : so.nome) || ""
    sub: (fora ? "Fora do ar" : e.texto) + (so.area ? " · " + so.area : ""); ponto: e.cor; icTopo: "settings"; onTopo: dv.ir("ajustes")
    readonly property var fs: fora ? [] : a.funcoes || []; readonly property var puxa: fs.filter(f => f.k === "brilho" || f.k === "tom" || f.k === "cor"); readonly property var tecla: T.teclas(a).find(k => !varias || k.dp === so.dp) || ({}); readonly property bool acesa: tecla.v === true
    readonly property bool barras: a.tipo === "lam" && puxa.length > 0; readonly property bool semTecla: varias && !!dv.luz && !dv.luz.dp
    readonly property var mede: fs.filter(f => f.k === "le")

    Rectangle { visible: t.fora; width: parent.width; height: 158; radius: 18; color: Qt.rgba(1, 1, 1, .05)
        Column { anchors.centerIn: parent; width: parent.width - 30; spacing: 6; opacity: .7; Icone { width: parent.width; text: T.tipo(t.a.tipo)[1]; tam: 44 } Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 17; font.weight: Font.DemiBold; text: t.e.texto === "Fora do ar" ? "Sem resposta" : t.e.texto } Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 13; text: "A tecla da parede continua funcionando"; visible: t.a.tipo === "int" } } }
    Secao { visible: t.fora; texto: "O que fazer" }
    Caixa { visible: t.fora
        Lin { icone: "power"; nome: "Veja se ele está com energia"; sub: "Quando a energia voltar, ele volta sozinho aqui" }
        Lin { icone: "wifi"; nome: "Veja se o Wi-Fi da casa mudou"; sub: "Se mudou, pareie de novo no app da Tuya" }
        Lin { icone: "swap_horiz"; cor: "#6a5ae0"; nome: "Pareou de novo ou trocou o aparelho?"; sub: "Coloque o novo no lugar deste. O nome e o cômodo ficam"; seta: true; onTocou: dv.ir("troca") } }
    Recado { visible: !t.fora && t.semTecla; icone: "touch_app"; titulo: "Esta luz ficou sem tecla na última troca"; texto: "Ela espera até o interruptor ter uma tecla para ela. Na engrenagem dá para tirá-la da lista." }

    Teclas { visible: !t.fora && !t.barras && !t.semTecla && n > 0; a: t.a; so: t.tecla.dp || "-" }
    Repeater { model: t.puxa.length
        Column { id: p; required property int index; readonly property var q: t.puxa[index] || ({}); width: parent.width; spacing: 12
            Arrasta { visible: p.q.k === "brilho"; enabled: !!t.a.ligado; icone: "light_mode"; atual: t.acesa && p.q.k === "brilho" ? p.q.v / 100 : 0; texto: valor > 0 ? Math.round(valor * 100) + "%" : "Apagada"; onSoltou: x => dv.manda(t.a.ref, p.q.dp, Math.round(x * 100)) }
            Secao { visible: p.q.k !== "brilho"; texto: p.q.k === "tom" ? "Temperatura" : "Cor" }
            Faixa { visible: p.q.k !== "brilho"; enabled: !!t.a.ligado; cor: p.q.k === "cor"; ativa: t.acesa && p.q.ativo !== false; atual: (p.q.v || 0) / 100; onSoltou: x => dv.manda(t.a.ref, p.q.dp, Math.round(x * 100)) }
            Row { id: cr; visible: p.q.k === "cor"; width: parent.width; readonly property real um: Math.min(52, (width - 7 * 6) / 8); spacing: (width - 8 * um) / 7; opacity: t.a.ligado ? 1 : .5; readonly property var branco: t.puxa.find(f => f.k === "tom")
                Repeater { model: [["#FF5252", 0], ["#FF9800", 10], ["#FFEB3B", 15], ["#4CAF50", 34], ["#26C6DA", 52], ["#448AFF", 61], ["#9C5CFF", 72], ["#FFFFFF", -1]]
                    Rectangle { required property var modelData; readonly property real d: Math.abs((p.q.v || 0) - modelData[1]); visible: modelData[1] >= 0 || !!cr.branco; width: cr.um; height: cr.um; radius: cr.um / 2; color: modelData[0]; border.width: t.acesa && (modelData[1] < 0 ? p.q.ativo === false : p.q.ativo !== false && Math.min(d, 100 - d) <= 3) ? 4 : 0; border.color: modelData[1] < 0 ? raiz.realce : "white"; scale: mc.pressed ? .9 : 1
                        MouseArea { id: mc; anchors.fill: parent; enabled: !!t.a.ligado; onClicked: { if (modelData[1] >= 0) dv.manda(t.a.ref, p.q.dp, modelData[1]); else dv.manda(t.a.ref, cr.branco.dp, 50) } } } } } } }
    BotaoTexto { visible: !t.fora && t.barras && !!t.tecla.dp; width: parent.width; enabled: !!t.a.ligado; opacity: enabled ? 1 : .5; destaque: !t.acesa; icone: "power_settings_new"; texto: t.acesa ? "Apagar" : "Acender"; onTocou: dv.manda(t.a.ref, t.tecla.dp, !t.acesa) }
    Repeater { model: t.fs.filter(f => f.k === "cortina").length
        Row { id: co; required property int index; readonly property var q: t.fs.filter(f => f.k === "cortina")[index] || ({}); property string certo; width: parent.width; spacing: 10; onVisibleChanged: certo = ""      // certo: o que ja teve o primeiro toque, no portao
            Timer { id: vc; interval: 5000; onTriggered: co.certo = "" }
            Repeater { model: [["open", "keyboard_arrow_up", "Abrir"], ["stop", "pause", "Parar"], ["close", "keyboard_arrow_down", "Fechar"]]; Quadro { required property var modelData; width: (co.width - 20) / 3; forma: "alto"; icone: modelData[1]; nome: co.certo === modelData[0] ? "Toque de novo" : modelData[2]; enabled: !!t.a.ligado
                onTocou: { if (t.a.pergunta && modelData[0] !== "stop" && co.certo !== modelData[0]) { co.certo = modelData[0]; vc.restart() } else { co.certo = ""; dv.manda(t.a.ref, co.q.dp, modelData[0]) } } } } } }
    Secao { visible: t.mede.length > 0; texto: t.a.tipo === "tom" ? "Consumo agora" : "O que ele mostra" }
    Grid { id: gm; visible: t.mede.length > 0; width: parent.width; spacing: 10; columns: Math.min(3, Math.max(1, t.mede.length))
        Repeater { model: t.mede.length
            Rectangle { required property int index; readonly property var q: t.mede[index] || ({}); width: (gm.width - 10 * (gm.columns - 1)) / gm.columns; height: 84; radius: 18; color: Qt.rgba(1, 1, 1, .08)
                Column { anchors.centerIn: parent; width: parent.width - 16; Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 21; font.weight: Font.DemiBold; text: { const x = q.v === undefined ? "" : String(q.v); return x.charAt(0).toUpperCase() + x.slice(1) } } Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 13; opacity: .8; text: q.nome || "" } } } } }
    BotaoTexto { readonly property bool la: !!dv.casa && dv.casa.noDeck.indexOf(dv.id) >= 0; visible: !!dv.id && (!t.fora || la); width: parent.width; icone: "push_pin"; texto: la ? "Tirar do Meu deck" : "Pôr no Meu deck"; onTocou: dv.casa.pino(dv.id) }
    Secao { visible: ou.visible; texto: t.a.tipo === "int" ? "Mesmo interruptor" : "Mesmo aparelho" }
    Teclas { id: ou; visible: !t.fora && t.varias && n > 0; a: t.a; menos: t.semTecla ? "" : t.tecla.dp || ""; forma: "" }
    Txt { visible: !t.fora && !t.fs.length; width: parent.width; topPadding: 40; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; opacity: .8; text: t.a.ligado ? "Este tipo não combina com o aparelho. Toque na engrenagem e escolha outro." : "Procurando o aparelho…" } }
