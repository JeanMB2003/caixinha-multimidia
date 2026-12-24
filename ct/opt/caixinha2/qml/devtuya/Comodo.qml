import QtQuick
import ".."
import "../pecas"
// escolher o comodo: os de sempre, os ja usados, ou escrever outro
Column { id: c; property string valor; property var usados: []; property bool escreve: false; signal mudou(string v); width: parent ? parent.width : 400; spacing: 8
    readonly property var nomes: { const l = ["Sala", "Cozinha", "Quarto", "Banheiro", "Garagem", "Quintal", "Lavanderia"]; usados.concat([valor]).forEach(u => { if (u && l.indexOf(u) < 0) l.push(u) }); return l }
    Fichas { opcoes: c.nomes.map(n => [n, n]).concat([["+", "+ Outro"]]); valor: c.escreve ? "+" : c.valor; onMudou: v => { c.escreve = v === "+"; if (!c.escreve) c.mudou(v); else out.foca() } }
    Campo { id: out; visible: c.escreve; width: parent.width; dica: "Nome do cômodo"; maximo: 40; onEscreveu: s => c.mudou(s.trim()) } }
