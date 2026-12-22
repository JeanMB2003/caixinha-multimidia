import QtQuick
import ".."
import "../pecas"
Rola { Caixa { Lin { icone: "do_not_disturb_on"; cor: "#5A4BC0"; nome: "Não perturbe"; sub: aj.calado ? "Ligado: os avisos vão direto para a central" : "Desligado"; Chave { valor: aj.calado; onMudou: v => acoes.faz("nao_perturbe", v ? "on" : "off") } } } }
