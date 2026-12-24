import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// primeiro o que se ve na Casa (a tecla, ou o aparelho inteiro); o aparelho da parede vem logo abaixo
Tela { id: t; readonly property var a: dv.ap; readonly property bool varias: T.varias(a); readonly property var luz: varias ? dv.luz : null; readonly property string dp: luz ? luz.dp : ""; readonly property var so: luz ? T.daTecla(a, dp) : T.unica(a); readonly property var espera: (a.luzes || []).filter(l => !l.dp); readonly property var fundo: (a.funcoes || []).find(f => f.dp === "16" && f.k === "liga")
    readonly property string nome: luz ? T.nomeTecla(a, luz) : so.nome || ""; titulo: "Ajustes"; sub: nome
    function muda() { if (dp) ft.abre(dp); else fn.abre() }
    Secao { texto: t.dp ? "Esta tecla" : t.a.tipo === "cam" ? "Esta câmera" : "Este aparelho" }
    Caixa {
        Lin { icone: "edit"; cor: "#2f7fd6"; nome: "Nome"; sub: T.deFabrica(t.nome) ? "Toque para dar nome" : t.nome; seta: true; onTocou: t.muda() }
        Lin { visible: !!t.dp || !t.varias || t.a.tipo === "out"; icone: "door_front"; cor: "#13a37a"; nome: "Cômodo"; sub: t.so.area || "Escolher"; seta: true; onTocou: t.muda() }
        Lin { visible: !!t.dp || !t.varias && T.teclas(t.a).length > 0; icone: "mic"; cor: "#6a5ae0"; nome: "Outros jeitos de falar"; sub: (t.so.apelidos || []).join(", ") || "Nenhum"; seta: true; onTocou: t.muda() }
        Lin { visible: !!dv.id; icone: "push_pin"; cor: "#c98a0c"; nome: "No Meu deck"; Chave { valor: !!dv.casa && dv.casa.noDeck.indexOf(dv.id) >= 0; onMudou: v => dv.casa.poeNoDeck([dv.id], v) } }
        Lin { visible: !!dv.id && dv.id.indexOf(":") < 0; icone: "add_to_home_screen"; nome: "Atalho na tela inicial"; toca: true; onTocou: { inicioItem.adiciona("aparelho", { aparelho: dv.id }); cx.aviso("Atalho no início") } Icone { text: "add"; tam: 24 } } }
    Secao { visible: ab.visible; texto: t.a.tipo === "out" ? "O que cada função faz" : t.a.nome || "" }
    ListaTeclas { visible: t.varias && ts.length > 0; a: t.a; menos: t.dp; onAbriu: d => ft.abre(d) }
    Caixa { id: ab; visible: t.varias && t.a.tipo !== "out" || !!t.fundo
        Lin { visible: t.varias; icone: "label"; nome: t.a.tipo === "int" ? "Nome do interruptor" : "Nome do aparelho"; sub: t.a.nome || ""; seta: true; onTocou: fn.abre() }
        Lin { visible: !!t.fundo; icone: "wb_iridescent"; nome: "Luz de fundo das teclas"; sub: "Para achar no escuro"; Chave { enabled: !!t.a.ligado; valor: !!t.fundo && t.fundo.v === true; onMudou: v => dv.manda(t.a.ref, "16", v) } } }
    Secao { visible: t.espera.length > 0; texto: "Sem tecla, esperando" }
    Caixa { visible: t.espera.length > 0; Repeater { model: t.espera; Duas { required property var modelData; icone: "lightbulb"; nome: modelData.nome; sub: "Toque para tirar da lista"; pergunta: "Toque de novo"; onConfirmou: dt.faz("esquece", { ref: t.a.ref, num: modelData.num }) } } }
    Secao { texto: "Problemas" }
    Caixa {
        Duas { visible: !!t.a.trocado; icone: "undo"; nome: "Desfazer a troca"; sub: "Volta a usar o aparelho antigo"; pergunta: "Toque de novo"; onConfirmou: if (dv.semCadastro()) dt.faz("desfaz", { ref: t.a.ref }) }
        Lin { icone: "swap_horiz"; cor: "#6a5ae0"; nome: "Substituir por outro"; sub: "Pareou de novo ou comprou um novo? O nome fica"; seta: true; onTocou: dv.ir("troca") }
        Lin { icone: "tune"; nome: "Está com o tipo errado"; sub: "Hoje: " + T.tipo(t.a.tipo)[0]; seta: true; onTocou: { dv.fila = []; dv.ir("tipo") } }
        Lin { visible: t.a.tipo === "cor"; icone: "swap_vert"; nome: "Inverter o sentido"; sub: "Se abre quando você manda fechar"; Chave { valor: !!t.a.inverte; onMudou: v => dv.configura({ ref: t.a.ref, inverte: v }) } } }
    Caixa { Duas { icone: "delete"; cor: "#B5443C"; nome: t.varias ? "Tirar o aparelho inteiro da casa" : "Tirar da casa"; sub: "No app da Tuya ele continua"; pergunta: "Toque de novo"; onConfirmou: { const r = t.a.ref; dv.sai(); dt.faz("tira", { ref: r }); cx.aviso("Aparelho tirado") } } }
    FolhaNome { id: fn; a: t.a } FolhaTecla { id: ft; a: t.a } }
