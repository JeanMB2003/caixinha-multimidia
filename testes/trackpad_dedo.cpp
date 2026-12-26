// so para o trackpad.py: varios dedos de mentira pelo mesmo caminho do toque de verdade. n dedos, cada um: numero, estado (1 apertou, 2 andou, 4 parado, 8 soltou), x, y
#include <QtGui/QPointingDevice>
#include <QtGui/QWindow>
#include <QtGui/qpa/qwindowsysteminterface.h>
extern "C" void cx_dedos(QWindow *w, int n, const double *d)
{
    static QPointingDevice *dev = nullptr;
    if (!dev) {
        dev = new QPointingDevice("dedos", 77, QInputDevice::DeviceType::TouchScreen, QPointingDevice::PointerType::Finger, QInputDevice::Capability::Position, 5, 0);
        QWindowSystemInterface::registerInputDevice(dev);
    }
    QList<QWindowSystemInterface::TouchPoint> l;
    for (int i = 0; i < n; ++i, d += 4) {
        QWindowSystemInterface::TouchPoint p;
        p.id = int(d[0]);
        p.state = QEventPoint::State(int(d[1]));
        p.area = QRectF(d[2] - 4, d[3] - 4, 8, 8);
        p.pressure = p.state == QEventPoint::Released ? 0 : 1;
        l.append(p);
    }
    QWindowSystemInterface::handleTouchEvent<QWindowSystemInterface::SynchronousDelivery>(w, dev, l);
}
