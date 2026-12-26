// Monitor ligado ou tirado com a interface aberta. O eglfs do Qt 6.8 so le os monitores ao iniciar; aqui a tela nova entra pelo mesmo
// caminho que ele usa na partida (QKmsDevice::createScreenForConnector), no mesmo acesso a placa. So a libmonitor.so depende das partes
// internas do Qt: se nao compilar ou nao abrir, a interface sobe igual, sem esta funcao. A tela principal nunca e tocada.
#include <QtCore/QMutex>
#include <QtCore/QWaitCondition>
#include <QtGui/QGuiApplication>
#include <QtGui/QScreen>
#include <QtGui/QWindow>
#include <QtGui/qpa/qwindowsysteminterface.h>
#include <private/qguiapplication_p.h>
#include <private/qeglfshooks_p.h>
#include <private/qeglfskmsgbmdevice_p.h>
#include <private/qeglfskmsgbmscreen_p.h>
#include <private/qeglfskmsintegration_p.h>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <string>
#include <sys/stat.h>
#include <thread>
#include <vector>

namespace {
// o Qt deixa estas partes "protected": a classe filha so serve para dar o endereco delas
struct Placa : QKmsDevice {
    static auto cria() { return &Placa::createScreenForConnector; }
    static auto usados() { return &Placa::m_crtc_allocator; }
    static auto registra() { return static_cast<void (QKmsDevice::*)(QPlatformScreen *, bool, const QPoint &, const QList<QPlatformScreen *> &)>(&Placa::registerScreen); }
};
struct Conf : QKmsScreenConfig { static auto saidas() { return &Conf::m_outputSettings; } };
struct Espera : QEglFSKmsGbmScreen {
    static auto cond() { return &Espera::m_flipCond; }
    static auto area() { return &Espera::m_gbm_surface; }
    static auto agora() { return &Espera::m_gbm_bo_current; }
    static auto depois() { return &Espera::m_gbm_bo_next; }
};

struct Con { uint32_t id; std::string nome; bool ligado; int w, h; };
struct Extra { std::string nome; QEglFSKmsGbmScreen *tela; bool morta; const void *quadro = nullptr; int presa = 0; };

QKmsDevice *placa = nullptr;
std::string principal, arquivo;
std::mutex tranca;                 // protege: cons, extras
std::vector<Con> cons;
std::vector<Extra> extras;         // as telas alem da principal
std::atomic<int> versao{0};
std::atomic<bool> pedido{false}, sair{false};
bool envelhece = false;            // NVIDIA: o que o sistema sabe fica velho ate alguem perguntar; ali so vale o aviso do servidor
std::thread fio;

// igual ao nameForConnector do Qt. "" = tipo que nao recebe monitor (virtual, gravacao...)
std::string nomeQt(const drmModeConnector *c)
{
    const char *t = "";
    switch (c->connector_type) {
    case DRM_MODE_CONNECTOR_VGA: t = "VGA"; break;
    case DRM_MODE_CONNECTOR_DVII: case DRM_MODE_CONNECTOR_DVID: case DRM_MODE_CONNECTOR_DVIA: t = "DVI"; break;
    case DRM_MODE_CONNECTOR_LVDS: t = "LVDS"; break;
    case DRM_MODE_CONNECTOR_DisplayPort: t = "DP"; break;      // USB-C tambem chega assim
    case DRM_MODE_CONNECTOR_HDMIA: case DRM_MODE_CONNECTOR_HDMIB: t = "HDMI"; break;
    case DRM_MODE_CONNECTOR_eDP: t = "eDP"; break;
    default: return "";
    }
    return t + std::to_string(c->connector_type_id);
}

// o que o sistema ja sabe, sem perguntar a placa: barato. Intel e AMD mantem isto em dia sozinhas
std::string sabido()
{
    std::string r;
    drmModeRes *res = drmModeGetResources(placa->fd());
    for (int i = 0; res && i < res->count_connectors; ++i)
        if (drmModeConnector *c = drmModeGetConnectorCurrent(placa->fd(), res->connectors[i])) {
            r += nomeQt(c) + (c->connection == DRM_MODE_CONNECTED ? "1 " : "0 ");
            drmModeFreeConnector(c);
        }
    if (res) drmModeFreeResources(res);
    return r;
}

// pergunta a placa, em todas as saidas menos a principal
std::vector<Con> olha()
{
    std::vector<Con> r;
    drmModeRes *res = drmModeGetResources(placa->fd());
    if (!res) return r;
    for (int i = 0; i < res->count_connectors; ++i) {
        drmModeConnector *c = drmModeGetConnectorCurrent(placa->fd(), res->connectors[i]);
        const bool serve = c && !nomeQt(c).empty() && nomeQt(c) != principal;
        if (c) drmModeFreeConnector(c);
        if (!serve || !(c = drmModeGetConnector(placa->fd(), res->connectors[i]))) continue;
        const bool on = c->connection == DRM_MODE_CONNECTED && c->count_modes > 0;
        r.push_back({c->connector_id, nomeQt(c), on, on ? c->modes[0].hdisplay : 0, on ? c->modes[0].vdisplay : 0});
        drmModeFreeConnector(c);
    }
    drmModeFreeResources(res);
    return r;
}

// sem cabo, a placa pode nunca avisar que o quadro saiu: o desenho dessa tela espera para sempre e segura a interface inteira
// Acordar uma tela que esta bem faz o Qt achar que o quadro ja saiu, e a placa recusa os seguintes: a imagem piscava ("Could not queue DRM page flip").
// Por isso so quem tem o cabo tirado, ou quem ficou com o mesmo quadro preso por muitas olhadas seguidas
void acorda()
{
    std::lock_guard<std::mutex> l(tranca);
    for (auto &e : extras) if (e.morta || e.presa >= 25) { (e.tela->*Espera::cond()).wakeAll(); e.presa = 0; }
}
void vigia()
{
    std::lock_guard<std::mutex> l(tranca);
    for (auto &e : extras) { const void *q = e.tela->*Espera::depois(); e.presa = q && q == e.quadro ? e.presa + 1 : 0; e.quadro = q; }
}

void dorme(int ms) { std::this_thread::sleep_for(std::chrono::milliseconds(ms)); }

void laco()
{
    auto marca = [] { struct stat s; return arquivo.empty() || stat(arquivo.c_str(), &s) ? 0LL : s.st_mtim.tv_sec * 1000000000LL + s.st_mtim.tv_nsec; };
    long long antes = marca();
    std::string tinha = envelhece ? "" : sabido();
    int volta = 0;
    while (!sair) {
        dorme(400);
        acorda();
        const long long agora = marca();
        bool mudou = pedido.exchange(false) || agora != antes;
        if (!envelhece && ++volta % 5 == 0) { auto s = sabido(); mudou |= s != tinha; tinha = std::move(s); }
        if (!mudou) continue;
        antes = agora;
        // o monitor pisca ao acordar: espera assentar
        for (int i = 0; i < 50 && !sair; ++i) { dorme(30); vigia(); acorda(); }
        if (sair) break;
        auto v = olha();
        {
            std::lock_guard<std::mutex> l(tranca);
            for (auto &e : extras) { e.morta = false; for (auto &c : v) if (c.nome == e.nome && !c.ligado) e.morta = true; }
            cons = std::move(v);
        }
        ++versao;
    }
}

// o mesmo que QWindowSystemInterface::handleScreenRemoved (6.8.2), na mesma ordem, menos o fim: a QPlatformScreen nao e apagada.
// Apagar so o QScreen nao basta: quem o tira da lista de telas e isto aqui, nao o destrutor dele
void tiraPublica(QScreen *s)
{
    QScreen *p = QGuiApplication::primaryScreen();
    if (s == p) return;
    // janela com a tela apagada: as visiveis iriam para a principal, e duas no mesmo monitor derrubam o eglfs
    const auto todas = QGuiApplication::allWindows();
    for (QWindow *w : todas) if (w->screen() == s && w->handle()) { w->hide(); w->destroy(); }
    QGuiApplicationPrivate::screen_list.removeOne(s);
    QGuiApplicationPrivate::resetCachedDevicePixelRatio();
    emit qGuiApp->screenRemoved(s);
    const auto sobra = QGuiApplication::allWindows();
    for (QWindow *w : sobra) if (w->isTopLevel() && w->screen() == s) { if (w->handle()) { w->hide(); w->destroy(); } w->setScreen(p); }
    delete s;
}

QEglFSKmsGbmScreen *telaDe(QScreen *s) { return s ? dynamic_cast<QEglFSKmsGbmScreen *>(s->handle()) : nullptr; }
}

// 1 = pronto para acompanhar. "aviso": arquivo que o servidor toca quando um cabo muda
extern "C" int cx_mon_inicia(const char *aviso)
{
    if (placa) return 1;
    if (QGuiApplication::platformName() != QLatin1String("eglfs") || qgetenv("QT_QPA_EGLFS_INTEGRATION") != "eglfs_kms") return 0;
    if (std::strcmp(qVersion(), QT_VERSION_STR)) { std::fprintf(stderr, "monitor ao vivo: feito para o Qt %s, este e o %s\n", QT_VERSION_STR, qVersion()); return 0; }
    auto *k = dynamic_cast<QEglFSKmsIntegration *>(qt_egl_device_integration());
    QScreen *p = QGuiApplication::primaryScreen();
    if (!k || !k->device() || k->device()->fd() < 0 || !telaDe(p) || !dynamic_cast<QEglFSKmsGbmDevice *>(k->device())) return 0;
    placa = k->device();
    principal = p->name().toStdString();
    arquivo = aviso ? aviso : "";
    if (drmVersion *v = drmGetVersion(placa->fd())) { envelhece = !std::strcmp(v->name, "nvidia-drm"); drmFreeVersion(v); }
    for (QScreen *s : QGuiApplication::screens()) if (s != p && telaDe(s)) extras.push_back({s->name().toStdString(), telaDe(s), false});
    fio = std::thread(laco);
    return 1;
}

extern "C" void cx_mon_fim() { sair = true; if (fio.joinable()) fio.join(); }
extern "C" void cx_mon_procura() { pedido = true; }
extern "C" int cx_mon_versao() { return versao; }

// uma linha por saida: "DP4 1 2560 1080"
extern "C" int cx_mon_lista(char *para, int tam)
{
    std::string t;
    { std::lock_guard<std::mutex> l(tranca); for (auto &c : cons) t += c.nome + (c.ligado ? " 1 " : " 0 ") + std::to_string(c.w) + " " + std::to_string(c.h) + "\n"; }
    if (int(t.size()) >= tam) return 0;
    std::memcpy(para, t.c_str(), t.size() + 1);
    return 1;
}

// no fio da interface. Acende a saida e o Qt avisa com screenAdded
extern "C" int cx_mon_liga(const char *nome)
{
    if (!placa || principal == nome) return 0;
    for (QScreen *s : QGuiApplication::screens()) if (s->name() == QLatin1String(nome)) return 1;
    uint32_t id = 0;
    { std::lock_guard<std::mutex> l(tranca); for (auto &c : cons) if (c.nome == nome && c.ligado) id = c.id; }
    drmModeRes *res = id ? drmModeGetResources(placa->fd()) : nullptr;
    drmModeConnector *c = res ? drmModeGetConnectorCurrent(placa->fd(), id) : nullptr;
    QEglFSKmsGbmScreen *tela = nullptr;
    if (c && c->connection == DRM_MODE_CONNECTED && c->count_modes > 0) {
        // se a partida deixou esta saida como "off", a configuracao guardada a manteria apagada
        auto &saidas = placa->screenConfig()->*Conf::saidas();
        const QString q = QString::fromLatin1(nome);
        if (saidas.value(q).value(QStringLiteral("mode")).toString() == QLatin1String("off")) saidas.remove(q);
        QKmsDevice::ScreenInfo info;
        tela = static_cast<QEglFSKmsGbmScreen *>((placa->*Placa::cria())(res, c, &info));
    }
    if (c) drmModeFreeConnector(c);
    if (res) drmModeFreeResources(res);
    if (!tela) { std::fprintf(stderr, "monitor ao vivo: %s nao abriu\n", nome); return 0; }
    // a direita de todas as que ja existem, e todas sabendo umas das outras
    QList<QPlatformScreen *> irmas;
    int x = 0;
    for (QScreen *s : QGuiApplication::screens()) { irmas << s->handle(); x = qMax(x, s->handle()->geometry().right() + 1); }
    irmas << tela;
    for (QScreen *s : QGuiApplication::screens()) if (auto *t = telaDe(s)) t->setVirtualSiblings(irmas);
    { std::lock_guard<std::mutex> l(tranca); extras.push_back({nome, tela, false}); }
    (placa->*Placa::registra())(tela, false, QPoint(x, 0), irmas);
    return 1;
}

// so o ritmo do monitor, no mesmo tamanho de imagem: nada fecha e nenhuma janela muda. O Qt marca o modo novo no proximo quadro (ensureModeSet).
// Vale tambem para a principal: a tela e a mesma, so o modo dela troca. hz 0 = o do monitor. Devolve o que ficou, ou 0
extern "C" int cx_mon_taxa(const char *nome, int hz)
{
    if (!placa) return 0;
    for (QScreen *s : QGuiApplication::screens()) {
        auto *t = s->name() == QLatin1String(nome) ? telaDe(s) : nullptr;
        if (!t) continue;
        auto &o = t->output();
        if (o.mode < 0 || o.mode >= o.modes.size()) return 0;
        const auto agora = o.modes[o.mode];
        int qual = -1;
        for (int i = 0; i < o.modes.size() && qual < 0; ++i) {
            const auto &m = o.modes[i];
            if (m.hdisplay != agora.hdisplay || m.vdisplay != agora.vdisplay || (m.flags & DRM_MODE_FLAG_INTERLACE)) continue;
            if (hz ? int(m.vrefresh) == hz : bool(m.type & DRM_MODE_TYPE_PREFERRED)) qual = i;
        }
        if (qual < 0) return 0;
        if (qual != o.mode) {
            o.mode = qual;
            o.mode_set = false;      // por ultimo: quem desenha so olha o modo depois de ver isto
            QWindowSystemInterface::handleScreenRefreshRateChange(s, t->refreshRate());
        }
        for (QWindow *w : QGuiApplication::allWindows()) if (w->screen() == s && w->isVisible()) w->requestUpdate();
        return int(o.modes[qual].vrefresh);
    }
    return 0;
}

// no fio da interface, com as janelas dela ja fechadas. O Qt avisa com screenRemoved
extern "C" int cx_mon_desliga(const char *nome)
{
    if (!placa || principal == nome) return 0;
    QScreen *s = nullptr;
    for (QScreen *x : QGuiApplication::screens()) if (x->name() == QLatin1String(nome)) s = x;
    auto *t = telaDe(s);
    if (!t || s == QGuiApplication::primaryScreen()) return 0;
    { std::lock_guard<std::mutex> l(tranca); for (auto &e : extras) if (e.tela == t) e.morta = true; }      // dai em diante o fio solta qualquer espera
    const uint32_t crtc = t->output().crtc_id;
    if (auto *p = telaDe(QGuiApplication::primaryScreen()); p && p->output().crtc_id == crtc) return 0;
    // antes de apagar a saida, ninguem mais desenha nela
    const auto todas = QGuiApplication::allWindows();
    for (QWindow *w : todas) if (w->screen() == s && w->handle()) w->hide();
    if (drmModeSetCrtc(placa->fd(), crtc, 0, 0, 0, nullptr, 0, nullptr)) std::perror("monitor ao vivo: apagar a saida");
    // o resetSurface do Qt esquece as duas ultimas imagens sem devolver: cada volta do monitor deixava uns 20 MB presos na placa
    if (gbm_surface *a = t->*Espera::area())
        for (auto m : {Espera::agora(), Espera::depois()}) if (t->*m) { gbm_surface_release_buffer(a, t->*m); t->*m = nullptr; }
    for (QWindow *w : todas) if (w->screen() == s && w->handle()) w->destroy();
    placa->*Placa::usados() &= ~(1u << t->output().crtc_index);
    QList<QPlatformScreen *> irmas;
    for (QScreen *x : QGuiApplication::screens()) if (x != s) irmas << x->handle();
    for (QScreen *x : QGuiApplication::screens()) if (auto *o = telaDe(x); o && x != s) o->setVirtualSiblings(irmas);
    { std::lock_guard<std::mutex> l(tranca); for (size_t i = 0; i < extras.size(); ++i) if (extras[i].tela == t) { extras.erase(extras.begin() + i); break; } }
    // so a parte publica some. A QPlatformScreen fica guardada de proposito (poucos KB): um aviso atrasado da placa ainda aponta para ela
    tiraPublica(s);
    return 1;
}
