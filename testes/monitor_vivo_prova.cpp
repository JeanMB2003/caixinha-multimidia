// So para testes/monitor_vivo.py: telas de mentira entrando e saindo pelo mesmo caminho da libmonitor.so, sem placa
#include "../ct/opt/caixinha2/monitor_vivo.cpp"
#include <QtGui/qpa/qplatformscreen.h>

struct Falsa : QPlatformScreen {
    QRect geometry() const override { return {5000, 0, 2560, 1080}; }
    int depth() const override { return 32; }
    QImage::Format format() const override { return QImage::Format_RGB32; }
    QString name() const override { return QStringLiteral("FALSA"); }
};
extern "C" void prova_poe() { QWindowSystemInterface::handleScreenAdded(new Falsa); }
extern "C" void prova_tira(int comoAntes)
{
    for (QScreen *s : QGuiApplication::screens()) if (s->name() == QLatin1String("FALSA")) { if (comoAntes) delete s; else tiraPublica(s); return; }
}
