import QtQuick
// os cantinhos pretos da tela, por cima de tudo (o raio 18 da 1.0). So desenho: o toque passa direto. Cada monitor liga e desliga o seu em Ajustes, Tela
Rectangle { property string monitor; visible: (aj.v.cantos_tela || ["caixinha"]).indexOf(monitor) >= 0; readonly property int raio: 18; anchors.fill: parent; anchors.margins: -40; radius: raio + 40; color: "transparent"; border.width: 40; border.color: "black" }
