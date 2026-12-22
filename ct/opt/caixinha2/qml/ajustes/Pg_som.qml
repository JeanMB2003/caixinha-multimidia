import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { spacing: 12
    Rotulo { text: "Dispositivo de saída" } SaidaSom {}
    Rotulo { text: "Volume" } Volume { width: parent.width; height: 42 }
    Rotulo { text: "Dispositivo de entrada" } EntradaSom {}
    Barrona { visible: som.mic >= 0; width: parent.width; height: 42; icone: "mic"; valor: Math.max(0, som.mic) / 100; onMudou: v => som.poeMic(Math.round(v * 100)) }
    Caixa { Item { width: 1; height: 4 } Txt { text: "Volume máximo"; tam: 16; font.weight: Font.DemiBold; height: 34; verticalAlignment: Text.AlignVCenter } Fichas { opcoes: [[50, "50%"], [70, "70%"], [80, "80%"], [100, "Sem limite"]]; valor: aj.v.vol_max; onMudou: v => { aj.muda("vol_max", v); if (cx.volume > v) cx.mudaVolume(v) } } Item { width: 1; height: 8 } } }
