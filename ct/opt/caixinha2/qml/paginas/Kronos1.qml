import QtQuick
import ".."
import "../pecas"
import "../ajustes/Palavras.js" as W
Caixa { Lin { icone: "mic"; cor: "#5A4BC0"; nome: "Assistente ouvindo"; sub: !som.temKronos ? "Sem resposta do programa de voz" : som.kronos ? W.usa(hv.v) ? "Diga “" + W.usa(hv.v) + "”" : "Não acorda pelo nome" : "Não escuta nada"; Chave { enabled: som.temKronos; valor: som.kronos; onMudou: v => som.poeKronos(v) } } }
