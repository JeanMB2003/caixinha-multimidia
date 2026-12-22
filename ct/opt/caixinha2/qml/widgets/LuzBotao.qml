import QtQuick
Aparelho { eid: (w.cfg.aparelho || (w.cfg.aparelhos || [])[0]); raio: w.cfg.canto; apagado: w.nu ? w.leve : w.corFundo; aceso: w.aceso; border.width: on ? 0 : w.comContorno; border.color: w.contorno }
