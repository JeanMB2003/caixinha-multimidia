import QtQuick
import ".."
import "../abrir" as Ab
import "../relogio" as Re
// o botao da barra, ao lado da setinha. Baixando: o anel enche em volta e o selo diz quantos, mesmo com o painel fechado
Redondo { id: b; tam: 46; readonly property var v: dl.v; icone: v.ativos ? "download" : "move_to_inbox"; destaque: raiz.guardados; onTocou: raiz.guardados = !raiz.guardados
    Loader { anchors.fill: parent; anchors.margins: -2; active: b.v.ativos > 0 && raiz.docaVista; sourceComponent: Item {
        Re.Anel { visible: b.v.f >= 0; anchors.fill: parent; esp: 3.5; v: b.v.f; cor: raiz.guardados ? "white" : raiz.realce; Behavior on v { NumberAnimation { duration: 450 } } }
        Ab.Gira { visible: b.v.f < 0; anchors.fill: parent; traco: 3.5; vale: b.v.andando > 0 }
        Rectangle { x: parent.width - width + 3; y: -3; width: Math.max(20, tn.width + 10); height: 20; radius: 10; color: raiz.realce; border.width: 2; border.color: raiz.painel; Txt { id: tn; anchors.centerIn: parent; text: b.v.ativos; tam: 12; font.weight: Font.Bold; color: raiz.sobreRealce } } } } }
