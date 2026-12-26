import QtQuick
import ".."
// ha um monitor novo e o segundo estava desligado, ou nao deu para acende-lo com a interface aberta: ai, como ultimo recurso, reinicia
Confirma { id: n; property bool foi: false
    Component.onCompleted: abre("Usar o monitor " + mon.novo.nome + "?", mon.novo.vivo ? "Ele acabou de ser ligado." : "Para a imagem aparecer nele, a interface reinicia e fecha os apps abertos.", "Usar", () => { foi = true; mon.respondeNovo(true) })
    onAbertaChanged: if (!aberta) Qt.callLater(() => { if (!n.foi) mon.respondeNovo(false) }) }
