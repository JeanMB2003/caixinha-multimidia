import QtQuick
import ".."
// a setinha da barra. Ponto vermelho: alguem la dentro tem novidade
Redondo { id: s; tam: 46; icone: raiz.bandeja ? "keyboard_arrow_down" : "keyboard_arrow_up"; destaque: raiz.bandeja
    onTocou: raiz.bandeja = !raiz.bandeja
    Rectangle { visible: !raiz.bandeja && bandejaItem.novidade; width: 13; height: 13; radius: 7; x: 33; y: 1; color: "#FF5A52" } }
