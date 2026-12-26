import QtQuick
// o risco das quatro pilulas (barra, alto, janela e divisoria), igual em todas e em todos os monitores. A cor le em app claro e em app escuro
Rectangle { property bool pe: false; width: pe ? 4 : 72; height: pe ? 72 : 4; radius: 2; color: "#8b8b97"; antialiasing: true }
