import QtQuick
import "ajustes/Indice.js" as I
// depois de ligar, com calma: le e compila as telas uma por uma, fora da linha da tela. A primeira abertura fica igual as outras
Timer {
    property var fila: ["casa/Cheia.qml", "cameras/Pagina.qml", "Relogio.qml", "links/Pagina.qml", "ajustes/Cheio.qml"].concat(I.P.filter(x => x).map(x => "ajustes/Pg_" + x[0] + ".qml"))
    property var guarda: []       // segura as referencias: sem elas o Qt joga fora
    interval: 250; repeat: true; running: fila.length > 0
    onTriggered: { guarda.push(Qt.createComponent(Qt.resolvedUrl(fila[0]), Component.Asynchronous)); fila = fila.slice(1) }
}
