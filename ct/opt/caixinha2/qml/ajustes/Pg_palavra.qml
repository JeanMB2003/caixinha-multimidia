import QtQuick
import ".."
import "../pecas"
import "Palavras.js" as W
// mostra so o que esta valendo; cada linha abre a propria escolha
Column { id: pv; spacing: 12; Component.onCompleted: hv.leVozes()
    readonly property var vz: hv.vozes.lista.find(x => x.id === hv.vozes.atual)
    // 0 a 1: quanto mais alto, mais certinho tem que falar
    readonly property var graus: [[.5, "Fácil"], [.7, "Normal"], [.85, "Exigente"]]
    readonly property real grau: { var n = hv.v.sens1 ? +hv.v.sens1.v : .7, m = .7; for (var g of graus) if (Math.abs(g[0] - n) < Math.abs(m - n)) m = g[0]; return m }
    readonly property var fins: ({ aggressive: "Rápido", default: "Normal", relaxed: "Com calma" })
    TestaPalavra {}
    Caixa { Lin { visible: !!hv.v.palavra1; icone: "chat_bubble"; cor: "#6B52D6"; nome: "Palavra"; sub: hv.v.palavra1 ? W.nome(hv.v.palavra1.v) + (hv.v.palavra2 && hv.v.palavra2.v !== "no_wake_word" ? " e " + W.nome(hv.v.palavra2.v) : "") : ""; seta: true; onTocou: ep1.aberta = true }
        Lin { visible: dq.ligado; icone: "badge"; cor: "#5b4bc4"; nome: "Nome"; sub: pq.nome + (pq.quem.nome ? " · Personalizado" : " · Igual à ativação"); seta: true; onTocou: pq.escreve(["nome"]) }
        Lin { icone: "record_voice_over"; cor: "#1E88E5"; nome: "Voz"; sub: pv.vz ? pv.vz.nome + (pv.vz.casa ? ", a voz da casa" : "") : "Procurando as vozes…"; seta: true; onTocou: ev1.aberta = true; Redondo { visible: !!pv.vz; icone: hv.falando ? "graphic_eq" : "volume_up"; tam: 40; onTocou: hv.escolheVoz(hv.vozes.atual) } } }
    component Grupo: Rectangle { id: gr; property string nome; default property alias dentro: cg.data; width: parent ? parent.width : 400; height: cg.height + 28; radius: 22; color: Qt.rgba(1, 1, 1, .08)
        Column { id: cg; x: 14; y: 12; width: parent.width - 28; spacing: 10; Txt { text: gr.nome; tam: 16; font.weight: Font.DemiBold } } }
    Grupo { visible: !!hv.v.sens1 && hv.v.palavra1 && hv.v.palavra1.v !== "no_wake_word"; nome: "Atende com que facilidade"; Segmento { opcoes: pv.graus; valor: pv.grau; onMudou: v => hv.poe("sens1", v) } }
    Grupo { visible: !!hv.v.fim; nome: "Espera você terminar"; Segmento { opcoes: Object.keys(pv.fins).filter(k => hv.v.fim && hv.v.fim.ops.indexOf(k) >= 0).map(k => [k, pv.fins[k]]); valor: hv.v.fim ? hv.v.fim.v : ""; onMudou: v => hv.poe("fim", v) } }
    Caixa { visible: !!hv.v.pensa; DoHa { chave: "pensa"; nome: "Som enquanto pensa" } }
    EscolhePalavra { id: ep1 }
    EscolheVoz { id: ev1 } }
