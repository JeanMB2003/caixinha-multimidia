import QtQuick
// cantos redondos da tela, fixos por cima de tudo (o raio 18 da 1.0). So desenho: o toque passa direto
Rectangle { readonly property int raio: 18; anchors.fill: parent; anchors.margins: -40; radius: raio + 40; color: "transparent"; border.width: 40; border.color: "black" }
