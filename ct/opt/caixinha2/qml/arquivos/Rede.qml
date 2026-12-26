import QtQuick
import ".."
import "../pecas"
// acesso pela rede (FTP): as mesmas pastas do Arquivos, vistas de um computador ou celular da casa
Item { Cabeca { id: cab; titulo: "Acesso pela rede"; sub: "FTP: mexa nos arquivos da caixinha pelo computador ou celular"; onVoltou: arq.volta() }
    Rola { y: cab.height; width: parent.width; height: parent.height - y; folga: 60; RedeMiolo { width: parent.width; onAbriu: q => arq.vai(q) } } }
