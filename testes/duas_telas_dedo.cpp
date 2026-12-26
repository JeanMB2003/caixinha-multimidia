// so para o duas_telas.py: um dedo de mentira pelo mesmo caminho do toque de verdade
#include <QtGui/QPointingDevice>
#include <QtGui/QWindow>
#include <QtGui/qpa/qwindowsysteminterface.h>
extern "C" void cx_dedo(QWindow *w, int estado, double x, double y)      // 1 apertou, 2 andou, 8 soltou
{
    static QPointingDevice *d = nullptr;
    if (!d) {
        d = new QPointingDevice("dedo", 77, QInputDevice::DeviceType::TouchScreen, QPointingDevice::PointerType::Finger, QInputDevice::Capability::Position, 5, 0);
        QWindowSystemInterface::registerInputDevice(d);
    }
    QWindowSystemInterface::TouchPoint p;
    p.id = 1;
    p.state = QEventPoint::State(estado);
    p.area = QRectF(x - 4, y - 4, 8, 8);
    p.pressure = estado == 8 ? 0 : 1;
    QWindowSystemInterface::handleTouchEvent<QWindowSystemInterface::SynchronousDelivery>(w, d, {p});
}
