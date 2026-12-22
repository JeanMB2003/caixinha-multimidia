import QtQuick
import ".."
Barrona { icone: "light_mode"; valor: Math.max(0, wd.brilho) / 100; minimo: .01; onMudou: v => wd.poeBrilho(Math.round(v * 100)) }
