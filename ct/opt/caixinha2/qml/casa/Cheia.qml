import QtQuick
import ".."
Item { id: p; property string luz; readonly property real mg: width < 560 ? 14 : 24
    Item { id: cab; x: p.mg; y: 18; width: p.width - 2 * p.mg; height: 54; Redondo { visible: !!p.luz; icone: "arrow_back"; tam: 48; anchors.verticalCenter: parent.verticalCenter; onTocou: p.luz = "" }
        Column { x: p.luz ? 62 : 0; anchors.verticalCenter: parent.verticalCenter; Txt { text: p.luz ? (raiz.aparelhos[p.luz] || {}).nome || "" : "Casa"; tam: 27; font.weight: Font.DemiBold } Txt { visible: !p.luz; tam: 13; opacity: .75; text: Object.keys(raiz.aparelhos).length ? "Home Assistant · conectado" : "Home Assistant · conectando" } }
        Row { visible: !p.luz; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8; BotaoTexto { height: 44; icone: "view_module"; texto: p.width < 560 ? "" : "Abrir o deck"; destaque: true; onTocou: { raiz.guarda("casa"); acoes.faz("flutuante", "deck") } } } }
    Lista { visible: !p.luz; x: p.mg; y: 88; width: p.width - 2 * p.mg; height: p.height - 100; cheia: true; cols: Math.max(1, Math.round(width / 225)); onAjusta: i => p.luz = i }
    Loader { active: !!p.luz; x: p.mg; y: 96; width: p.width - 2 * p.mg; source: "Luz.qml"; onLoaded: item.ident = p.luz } }
