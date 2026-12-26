import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { spacing: 12
    Caixa { Repeater { id: fm1; readonly property var de: [["Versão", sis.info.versao + " · " + sis.info.qt], ["Ligada há", sis.info.ligada], ["Disco", sis.info.disco], ["Endereço", sis.info.ip], ["Tela", (raiz.casa || raiz).paisagem ? "1280 × 720, horizontal" : "720 × 1280, vertical"]]; model: de.length; Lin { required property int index; readonly property var modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ({}); nome: modelData[0]; sub: modelData[1] } } }
    Caixa { Lin { icone: "refresh"; cor: "#1E88A8"; nome: "Reiniciar a interface"; sub: "Os apps abertos fecham"; seta: true; onTocou: raiz.pergunta("Reiniciar a interface?", "Os apps abertos fecham.", "Reiniciar", () => acoes.faz("reinicia_interface")) }
        Lin { icone: "restart_alt"; cor: "#C27A10"; nome: "Reiniciar a caixinha"; sub: "Perto de um minuto"; seta: true; onTocou: raiz.pergunta("Reiniciar a caixinha?", "Demora perto de um minuto para voltar.", "Reiniciar", () => acoes.faz("reinicia_caixinha")) }
        Lin { icone: "power_settings_new"; cor: "#B3261E"; nome: "Desligar a caixinha"; seta: true; onTocou: raiz.pergunta("Desligar a caixinha?", "Para ligar de novo vai ser preciso ir no Proxmox.", "Desligar", () => acoes.faz("desliga_caixinha")) } } }
