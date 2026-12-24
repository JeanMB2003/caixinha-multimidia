import QtQuick
import ".."
import "../pecas"
Caixa { Lin { icone: "mic"; cor: "#5A4BC0"; nome: "Quíron ouvindo"; sub: !som.temKronos ? "Sem resposta do programa de voz" : som.kronos ? "Diga “Hey Quíron”" : "Não escuta nada"; Chave { enabled: som.temKronos; valor: som.kronos; onMudou: v => som.poeKronos(v) } } }
