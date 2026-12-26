import QtQuick
import ".."
import "../pecas"
// os ajustes do assistente: as paginas sao as de ../ajustes, sem copia
Item { Rola { id: ro; x: pq.mg; width: parent.width - 2 * pq.mg; height: parent.height - 14
        Loader { width: parent.width; source: "../ajustes/Pg_" + (pq.sub || "voz") + ".qml"; onLoaded: ro.contentY = 0 } } }
