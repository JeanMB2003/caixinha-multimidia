import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// aparelho novo, ou com o tipo errado: o que ele e e que nome tem
Tela { id: t; readonly property var a: dv.ap; readonly property int n: dv.fila.length; readonly property bool varias: T.varias(a); readonly property var k: T.teclas(a); readonly property var cortina: (a.funcoes || []).find(f => f.k === "cortina")
    titulo: a.nome || ""; sub: n ? "Passo 4 de 4" + (n > 1 ? " · aparelho " + (dv.vez + 1) + " de " + n : "") : "O que ele é"
    botao: n && dv.vez + 1 < n ? "Guardar e ir ao próximo" : "Guardar"; vale: a.tipo === "out" ? !!a.ref : varias ? k.length > 0 : !!no.nome.trim()
    onConfirmou: { no.larga(); dv.configura(a.tipo === "out" ? { ref: a.ref, pronto: true } : varias ? { ref: a.ref, area: "", pronto: true } : fn.pedido(no)); dv.proximo() }
    readonly property string quem: a.ref || ""; onQuemChanged: carrega(); Component.onCompleted: carrega(); function carrega() { if (quem) no.carrega(T.unica(a)) }
    Passos { visible: t.n > 0; feito: 4 }
    Caixa { Lin { icone: T.tipo(t.a.tipo)[1]; cor: T.tipo(t.a.tipo)[2]; nome: T.descobriu(t.a); sub: t.a.conhecido ? "A caixinha descobriu sozinha" : "Confira se está certo"; Pequeno { texto: "Trocar"; onTocou: fp.aberta = true } } }
    Recado { visible: !t.a.ligado && t.a.tipo !== "cam"; icone: "hourglass_empty"; titulo: "Esperando o aparelho responder"; texto: T.fora(t.a) ? T.estado(t.a).texto + ". Veja se ele está ligado e no Wi-Fi da casa." : "Leva alguns segundos." }
    Recado { visible: !!t.a.ligado && t.a.tipo !== "cam" && !(t.a.funcoes || []).length; titulo: "Este tipo não combina com o aparelho"; texto: "Toque em Trocar e escolha outro." }
    // cada tecla com o seu nome
    Secao { visible: lt.visible; texto: t.a.tipo === "out" ? "O que cada função faz" : "Dê nome a cada tecla" }
    Txt { visible: lt.visible; x: 4; width: parent.width - 8; wrapMode: Text.Wrap; tam: 15; opacity: .85; text: "Aperte a tecla na parede: ela acende aqui embaixo." }
    ListaTeclas { id: lt; visible: t.varias && ts.length > 0; a: t.a; onAbriu: d => ft.abre(d) }
    Caixa { visible: t.varias; Lin { icone: "edit"; cor: "#2f7fd6"; nome: t.a.tipo === "out" ? "Nome e cômodo" : "Nome do aparelho"; sub: (t.a.nome || "") + (t.a.tipo === "out" && t.a.area ? " · " + t.a.area : ""); seta: true; onTocou: fn.abre() } }
    // um nome so
    Secao { visible: !t.varias; texto: "Que nome ele tem?" }
    Caixa { visible: !t.varias; Item { width: 1; height: 8 } Nomes { id: no; ref: t.a.ref || ""; comFala: t.k.length > 0; dica: t.a.tipo === "tom" ? "Ex.: Cafeteira" : t.a.tipo === "cam" ? "Ex.: Câmera da garagem" : "Ex.: Varanda" } Item { width: 1; height: 10 } }
    Caixa { visible: !t.varias && t.k.length === 1; Lin { icone: "touch_app"; cor: "#6a5ae0"; nome: "Testar"; sub: "É este mesmo?"; Chave { enabled: !!t.a.ligado; valor: t.k.length === 1 && t.k[0].v === true; onMudou: v => dv.manda(t.a.ref, t.k[0].dp, v) } } }
    Caixa { visible: !!t.cortina
        Lin { id: tc; property string certo; onVisibleChanged: certo = ""; icone: "touch_app"; cor: "#6a5ae0"; nome: "Testar"; sub: certo ? "Toque de novo para " + (certo === "open" ? "abrir" : "fechar") : "Abre, para e fecha"; Timer { id: vc; interval: 5000; onTriggered: tc.certo = "" } Repeater { model: [["open", "keyboard_arrow_up"], ["stop", "pause"], ["close", "keyboard_arrow_down"]]; Redondo { required property var modelData; tam: 42; icone: modelData[1]; enabled: !!t.a.ligado; destaque: tc.certo === modelData[0]
            onTocou: { if (t.a.pergunta && modelData[0] !== "stop" && tc.certo !== modelData[0]) { tc.certo = modelData[0]; vc.restart() } else { tc.certo = ""; dv.manda(t.a.ref, t.cortina.dp, modelData[0]) } } } } }
        Lin { icone: "swap_vert"; nome: "Inverter o sentido"; sub: "Se abre quando você manda fechar"; Chave { valor: !!t.a.inverte; onMudou: v => dv.configura({ ref: t.a.ref, inverte: v }) } } }
    FolhaTipo { id: fp; a: t.a } FolhaNome { id: fn; a: t.a } FolhaTecla { id: ft; a: t.a } }
