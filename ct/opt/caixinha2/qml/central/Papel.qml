import QtQuick
import ".."
import "../pecas"
import "../paginas"
// os papeis de parede dentro da propria central: um toque troca. Cores, foto do celular e papel animado ficam em "Mais ajustes"
Rola { Papeis { width: parent.width; colunas: 4 } Component.onCompleted: est.relista() }
