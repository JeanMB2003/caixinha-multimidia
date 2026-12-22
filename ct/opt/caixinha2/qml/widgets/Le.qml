import QtQuick
// pede uma leitura enquanto o widget esta a vista (na galeria, uma vez so)
Timer { property string de; property int cada: 5000; interval: cada; repeat: w.vivo; running: w.vivo || w.amostra; triggeredOnStart: true; onTriggered: wd.le(de) }
