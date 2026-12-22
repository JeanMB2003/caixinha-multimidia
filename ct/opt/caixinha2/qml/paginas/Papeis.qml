import QtQuick
import ".."
import "../widgets" as W
// papeis em miniatura; os que a pessoa mandou ficam na frente
Grid { id: g; property int max: 999; property int colunas: 4; columns: colunas; spacing: 10; readonly property real larg: (width - spacing * (colunas - 1)) / colunas
    Repeater { id: fm1; readonly property var de: { var l = est.papeis, a = l.find(x => x.id === est.c.papel); l = l.filter(x => x.meu).concat(l.filter(x => !x.meu)); if (g.max < l.length && a) l = [a].concat(l.filter(x => x.id !== a.id)); return l.slice(0, g.max) }; model: de.length
        Column { id: q; required property int index; readonly property var modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ({}); spacing: 5; width: g.larg
            Item { width: g.larg; height: g.larg * (g.max < 9 ? .95 : 1.6)
                W.Recorte { anchors.fill: parent; raio: 16; Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: "#1B3C9E" } GradientStop { position: 1; color: "#0A1D58" } } } Image { anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; source: q.modelData.mini ? "file://" + q.modelData.mini : "" } }
                Rectangle { anchors.fill: parent; radius: 16; color: "transparent"; border.width: est.c.papel === q.modelData.id ? 3 : 0; border.color: raiz.realce }
                MouseArea { anchors.fill: parent; onClicked: est.poePapel(q.modelData.id) }
                Redondo { visible: q.modelData.meu && g.max > 9; icone: "delete"; tam: 34; color: "#C0101010"; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 6; onTocou: raiz.pergunta("Apagar esta foto?", "Ela sai dos papéis de parede da caixinha.", "Apagar", () => est.apaga(q.modelData.id)) } }
            Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: q.modelData.nome; tam: 13; font.weight: Font.DemiBold } } } }
