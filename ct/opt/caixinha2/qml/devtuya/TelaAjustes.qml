import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
Tela { id: t; readonly property var a: dv.ap; readonly property var so: T.unica(a); readonly property bool varias: T.varias(a); readonly property var espera: (a.luzes || []).filter(l => !l.dp); titulo: "Ajustes do aparelho"; sub: a.nome || ""
    Secao { texto: t.varias ? "Nomes" : "Nome" }
    Caixa { Lin { icone: "edit"; cor: "#2f7fd6"; nome: t.a.tipo === "out" ? "Nome e cômodo" : t.varias ? "Nome do aparelho" : "Nome, cômodo e jeitos de falar"; sub: t.so.nome + ((!t.varias || t.a.tipo === "out") && t.so.area ? " · " + t.so.area : ""); seta: true; onTocou: fn.abre() } }
    ListaTeclas { visible: t.varias && ts.length > 0; a: t.a; onAbriu: d => ft.abre(d) }
    Secao { visible: t.espera.length > 0; texto: "Sem tecla, esperando" }
    Caixa { visible: t.espera.length > 0; Repeater { model: t.espera; Duas { required property var modelData; icone: "lightbulb"; nome: modelData.nome; sub: "Toque para tirar da lista"; pergunta: "Toque de novo"; onConfirmou: dt.faz("esquece", { ref: t.a.ref, num: modelData.num }) } } }
    Secao { texto: "Problemas" }
    Caixa {
        Lin { icone: "swap_horiz"; cor: "#6a5ae0"; nome: "Substituir por outro"; sub: "Pareou de novo ou comprou um novo? Os nomes ficam"; seta: true; onTocou: dv.pagina = "troca" }
        Duas { visible: !!t.a.trocado; icone: "undo"; nome: "Desfazer a troca"; sub: "Volta a usar o aparelho antigo"; pergunta: "Toque de novo"; onConfirmou: dt.faz("desfaz", { ref: t.a.ref }) }
        Lin { icone: "tune"; nome: "Está com o tipo errado"; sub: "Hoje: " + T.tipo(t.a.tipo)[0]; seta: true; onTocou: { dv.fila = []; dv.pagina = "tipo" } }
        Lin { visible: t.a.tipo === "cor"; icone: "swap_vert"; nome: "Inverter o sentido"; sub: "Se abre quando você manda fechar"; Chave { valor: !!t.a.inverte; onMudou: v => dv.configura({ ref: t.a.ref, inverte: v }) } } }
    Caixa { Duas { icone: "delete"; cor: "#B5443C"; nome: "Tirar da caixinha"; sub: "No app da Tuya ele continua"; pergunta: "Toque de novo"; onConfirmou: { const r = t.a.ref; dv.pagina = "lista"; dt.faz("tira", { ref: r }); cx.aviso("Aparelho tirado") } } }
    FolhaNome { id: fn; a: t.a } FolhaTecla { id: ft; a: t.a } }
