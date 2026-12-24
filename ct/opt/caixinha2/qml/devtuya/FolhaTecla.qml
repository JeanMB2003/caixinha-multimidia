import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// uma tecla: nome, comodo, o que ela liga e um teste
Folha { id: f; property var a: ({}); property string dp; property string uso: "luz"; readonly property var q: T.todasTeclas(a).find(k => k.dp === dp) || ({}); titulo: (a.tipo === "out" ? "Função " : "Tecla ") + dp
    function abre(d) { dp = d; const k = T.todasTeclas(a).find(k => k.dp === d) || {}; no.carrega(k); uso = k.uso || "luz"; aberta = true }
    Nomes { id: no; ref: f.a.ref || ""; dp: f.dp; dica: f.uso === "tomada" ? "Ex.: Cafeteira" : "Ex.: Varanda" }
    Txt { text: "O que esta tecla liga"; tam: 14; opacity: .85 }
    Fichas { opcoes: [["luz", "Luz"], ["tomada", "Tomada"], ["nao", "Nada"]]; valor: f.uso; onMudou: v => f.uso = v }
    Caixa { visible: f.q.k === "liga"; Lin { icone: "touch_app"; cor: "#6a5ae0"; nome: "Testar"; sub: "Acende a luz certa?"; Chave { enabled: !!f.a.ligado; valor: f.q.v === true; onMudou: v => dv.manda(f.a.ref, f.dp, v) } } }
    BotaoTexto { width: parent.width; destaque: true; texto: "Guardar"; onTocou: { no.larga(); const t = {}; t[f.dp] = { nome: no.nome.trim(), area: no.area, apelidos: no.apelidos, uso: f.uso }; dv.configura({ ref: f.a.ref, teclas: t }); f.aberta = false; cx.aviso("Tecla guardada") } } }
