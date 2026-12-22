// Tom da tela (modo noturno quente, mais frio...) pela tabela de cores da placa de video: vale para tudo, videos tambem, sem custo.
#include <QtGui/QGuiApplication>
#include <QtGui/QScreen>
#include <QtGui/qpa/qplatformnativeinterface.h>
#include <drm/drm.h>
#include <drm/drm_mode.h>
#include <sys/ioctl.h>
#include <vector>
#include <cstring>
#include <cerrno>
#include <cstdio>

extern "C" int cx_tom(double r, double g, double b)
{
    auto *n = QGuiApplication::platformNativeInterface();
    QScreen *s = QGuiApplication::primaryScreen();
    if (!n || !s) return 0;
    const int fd = int(reinterpret_cast<qintptr>(n->nativeResourceForIntegration("dri_fd")));
    const quint32 crtc = quint32(reinterpret_cast<quintptr>(n->nativeResourceForScreen("dri_crtcid", s)));
    if (fd <= 0 || !crtc) return 0;
    drm_mode_crtc c;
    std::memset(&c, 0, sizeof c);
    c.crtc_id = crtc;
    if (ioctl(fd, DRM_IOCTL_MODE_GETCRTC, &c) || c.gamma_size < 2) { std::fprintf(stderr, "tom: sem tabela de cores (%d)\n", int(c.gamma_size)); return 0; }
    const double k[3] = {r, g, b};
    std::vector<quint16> t[3];
    for (int i = 0; i < 3; ++i) { t[i].resize(c.gamma_size); for (quint32 j = 0; j < c.gamma_size; ++j) t[i][j] = quint16(65535.0 * k[i] * j / (c.gamma_size - 1)); }
    drm_mode_crtc_lut l;
    std::memset(&l, 0, sizeof l);
    l.crtc_id = crtc; l.gamma_size = c.gamma_size;
    l.red = quintptr(t[0].data()); l.green = quintptr(t[1].data()); l.blue = quintptr(t[2].data());
    if (ioctl(fd, DRM_IOCTL_MODE_SETGAMMA, &l)) { std::fprintf(stderr, "tom: %s\n", std::strerror(errno)); return 0; }
    return 1;
}
