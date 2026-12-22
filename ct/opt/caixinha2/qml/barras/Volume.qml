import QtQuick
import ".."
Barrona { icone: cx.volume ? (cx.volume < 35 ? "volume_down" : "volume_up") : "volume_off"; valor: cx.volume / 100; texto: cx.volume ? cx.volume + "%" : "Mudo"; onMudou: v => cx.mudaVolume(Math.round(v * 100)); onTocouIcone: acoes.faz("mudo") }
