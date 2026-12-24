import QtQuick
import ".."
import "../pecas"
// linha que so faz no segundo toque
Lin { id: l; property string pergunta; property bool certeza: false; signal confirmou()
    toca: true; onVisibleChanged: certeza = false; onTocou: { if (certeza) { certeza = false; confirmou() } else { certeza = true; volta.restart() } }
    Txt { visible: l.certeza; text: l.pergunta; tam: 13; color: "#FFC36B" } Timer { id: volta; interval: 5000; onTriggered: l.certeza = false } }
