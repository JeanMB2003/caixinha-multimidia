#include "modo_musica.h"

#include <Preferences.h>
#include <lwip/sockets.h>

#include "icones_tela.h"
#include "papel.h"

LV_FONT_DECLARE(fonte_11);
LV_FONT_DECLARE(fonte_14);
LV_FONT_DECLARE(fonte_18);
LV_FONT_DECLARE(icones_tela);
LV_FONT_DECLARE(icones_grandes);

static constexpr int LARG = 320, ALT = 240, CAPA = 120, NB = 64, FILAS = 16, PONTOS = 49, RAIOS = 48, COLUNAS = 20;
static constexpr int DX = 160, DY = 106, DR = 54;  // o disco: centro e raio
enum { DISCO, MONTANHAS, BARRAS, LIQUIDO, CENAS };
static const char *NOMES[] = {"Disco", "Montanhas", "Barras", "Líquido"};

struct Cor { float r, g, b; };
struct Dados {  // so existe com a tela aberta
  Cor c[4];                      // tres cores da capa e uma escura
  float s[NB], pico[NB];         // o desenho do som desta musica
  int16_t y[FILAS][PONTOS];      // montanhas, em oitavos de ponto
  uint8_t passo[FILAS];          // distancia entre os pontos de cada fila
  float base[NB], topo[NB];      // o mesmo desenho, para quando a caixinha nao manda o ritmo
  float sn[RAIOS], cs[RAIOS];
  lv_color_t corRaio[RAIOS], pe[COLUNAS], alto[COLUNAS];
  uint8_t raio[RAIOS], al[COLUNAS], ap[COLUNAS];  // o que esta desenhado agora (raio em quartos de ponto)
  uint8_t som[FILAS][PONTOS / 2 + 1];  // o som de cada fila das montanhas: a da frente e a mais nova
  float jeito, grave[3];         // o liquido: em que ponto do passeio esta, e o som que o empurra, amaciado
  float seno[257];
  uint32_t versao;               // muda quando o liquido precisa ser recalculado
};
static Dados *D;
static const uint16_t *capaPx;
static lv_obj_t *telaMus, *lblTit, *lblArt, *painel, *icoPlay, *btVolta, *lblNome;
static int cena = -1;
static bool tocando = false;
static String chaveMus;
static uint32_t nomeAte = 0, botoesAte = 0;
static lv_point_t dedo;

static Cor mist(const Cor &a, const Cor &b, float k) { return {a.r + (b.r - a.r) * k, a.g + (b.g - a.g) * k, a.b + (b.b - a.b) * k}; }
static float solta(float x) { return x - floorf(x); }
static float sorte(float n) { return solta(sinf(n * 127.1f) * 43758.5f); }
static Cor tom(Cor c, float k) {  // de 0 a 255. Pausado: quase sem cor
  if (!tocando) {
    float z = (c.r * .3f + c.g * .55f + c.b * .15f) * .55f;
    c = {z + (c.r - z) * .12f, z + (c.g - z) * .12f, z + (c.b - z) * .12f};
  }
  auto v = [k](float x) { return constrain(x * k * 255 + .5f, 0.f, 255.f); };
  return {v(c.r), v(c.g), v(c.b)};
}
static lv_color_t tinta(Cor c, float k = 1) {
  c = tom(c, k);
  return lv_color_make((uint8_t)c.r, (uint8_t)c.g, (uint8_t)c.b);
}
static Cor arco(float u) {  // passeia pelas tres cores da capa
  u = solta(u) * 3;
  return u < 1 ? mist(D->c[0], D->c[1], u) : u < 2 ? mist(D->c[1], D->c[2], u - 1) : mist(D->c[2], D->c[0], u - 2);
}

// ---- cores tiradas da capa: os tres tons mais fortes, separados entre si
static void cores() {
  float peso[12] = {0}, r[12] = {0}, g[12] = {0}, b[12] = {0}, tudo = 0;
  for (int y = 2; capaPx && y < CAPA; y += 4)
    for (int x = 2; x < CAPA; x += 4) {
      lv_color_t p;
      p.full = capaPx[y * CAPA + x];
      uint32_t c = lv_color_to32(p);
      uint8_t R = c >> 16, G = c >> 8, B = c;
      lv_color_hsv_t h = lv_color_rgb_to_hsv(R, G, B);
      if (h.s < 18 || h.v < 15) continue;
      int i = h.h / 30 % 12;
      float w = h.s * h.v / 1e4f;
      peso[i] += w, r[i] += R / 255.f * w, g[i] += G / 255.f * w, b[i] += B / 255.f * w, tudo += w;
    }
  int esc[3] = {-1, -1, -1}, n = 0;
  while (n < 3) {
    int m = -1;
    for (int i = 0; i < 12; i++) {
      bool perto = false;
      for (int k = 0; k < n; k++) {
        int d = abs(i - esc[k]);
        perto |= min(d, 12 - d) < 2;
      }
      if (!perto && peso[i] > max(.56f, tudo * .02f) && (m < 0 || peso[i] > peso[m])) m = i;
    }
    if (m < 0) break;
    esc[n++] = m;
  }
  lv_color_hsv_t base = {248, 34, 100};
  if (!n) {  // sem capa, ou capa sem cor: as mesmas da caixinha (musica/modo.py)
    D->c[0] = {1, .561f, .439f}, D->c[1] = {1, .239f, .498f}, D->c[2] = {.478f, .235f, 1}, D->c[3] = {.102f, .043f, .239f};
    return;
  }
  for (int k = 0; k < 3; k++) {
    lv_color_hsv_t h;
    if (k < n) {
      int i = esc[k];
      h = lv_color_rgb_to_hsv(r[i] / peso[i] * 255, g[i] / peso[i] * 255, b[i] / peso[i] * 255);
      if (!k) base = h;
    } else {  // capa de uma cor so: vizinhas dela
      h = base;
      h.h = (base.h + (k == 1 ? 326 : 40)) % 360;
    }
    lv_color_t c = lv_color_hsv_to_rgb(h.h, constrain((int)h.s, 52, 88), max<int>(h.v, k == 2 ? 82 : 96));
    uint32_t v = lv_color_to32(c);
    D->c[k] = {(v >> 16 & 255) / 255.f, (v >> 8 & 255) / 255.f, (v & 255) / 255.f};
  }
  D->c[3] = mist(D->c[2], {0, 0, 0}, .80f);
}

// ---- o desenho do som: a mesma conta do mockup, parada numa batida. Cada musica tem o seu
static void som(float t, float *o) {
  float b = t * 1.97f, k = expf(-solta(b) * 6), s = expf(-solta(b / 2 + .5f) * 7), h = expf(-solta(b * 2 + .5f) * 9), n = floorf(b * 2);
  float m = 16 + sorte(n) * 20, md = expf(-solta(b * 2) * 2.2f), bx = 5 + sorte(floorf(b / 4)) * 4;
  auto g = [](int i, float c, float l) { float d = (i - c) / l; return expf(-d * d); };
  for (int i = 0; i < NB; i++)
    o[i] = min(1.f, .10f + .05f * sinf(i * .9f + t * 3) + k * g(i, 1, 4) + .6f * g(i, bx, 3) * (.6f + .4f * sinf(b * 6.28f)) + md * .72f * g(i, m, 3.2f) +
                        md * .4f * g(i, m * 1.5f, 3) + s * .45f * g(i, 34, 13) + h * .42f * g(i, 54, 8) + .10f * sorte(i + floorf(t * 22) * 3)) * (1 - .28f * i / NB);
}

static float fundura(int j) { return .32f + j / 16.f * 1.4f; }

static void suja(int x1, int y1, int x2, int y2) {
  lv_area_t a = {(lv_coord_t)x1, (lv_coord_t)y1, (lv_coord_t)x2, (lv_coord_t)y2};
  lv_obj_invalidate_area(telaMus, &a);
}

static void ergue(bool avisa) {  // a altura das montanhas; avisa: manda redesenhar, em 8 colunas, so entre a altura velha e a nova
  int16_t de[8], ate[8];
  for (int k = 0; k < 8; k++) de[k] = ALT, ate[k] = -1;
  for (int j = 0; j < FILAS; j++) {
    float e = 1 / fundura(j), yb = 94 + 34 * e, passo = D->passo[j] / 8.f;
    for (int i = 0; i < PONTOS; i++) {
      int l = abs(i - 24);
      float v = D->som[j][l] / 255.f, va = min(1.f, l * 5 / 24.f);
      int16_t y = (yb - e * (26 * v * v * va + 6 * v * va)) * 8, era = D->y[j][i];
      if (avisa && abs(y - era) < 4) continue;
      D->y[j][i] = y;
      if (!avisa) continue;
      int x = 160 + (i - 24) * passo, a = max(0, (int)(x - passo - 2)) / 40, b = min(LARG - 1, (int)(x + passo + 2)) / 40;
      if (x + passo + 2 < 0 || a > 7) continue;
      for (int k = a; k <= b; k++) de[k] = min<int>(de[k], min(y, era) / 8 - 4), ate[k] = max<int>(ate[k], max(y, era) / 8 + 5);
    }
  }
  for (int k = 0; k < 8; k++)
    if (ate[k] >= 0) suja(k * 40, max<int>(de[k], 0), k * 40 + 39, min<int>(ate[k], ALT - 1));
}

static void prepara() {
  uint32_t h = 2166136261u;
  for (char ch : chaveMus) h = (h ^ (uint8_t)ch) * 16777619u;
  float t0 = 20 + (h % 200) / 1.97f + .04f, fila[NB];  // logo depois de uma batida, de musica para musica
  som(t0, D->s);
  som(t0 - .13f, D->pico);
  for (int i = 0; i < NB; i++) D->pico[i] = max(D->s[i], D->pico[i]) + .05f;
  memcpy(D->base, D->s, sizeof(D->s));
  memcpy(D->topo, D->pico, sizeof(D->pico));
  D->jeito = (h >> 8) % 1000 / 50.f;
  for (int n = 0; n < 3; n++) D->grave[n] = D->s[4 + n * 8];
  for (int i = 0; i <= 256; i++) D->seno[i] = sinf(i * 2 * PI / 256);
  D->versao++;
  for (int j = 0; j < FILAS; j++) {
    D->passo[j] = (uint8_t)(7.4f * max(1.f, .8f / fundura(j)) * 8);
    som(t0 - j * .09f, fila);
    for (int i = 0; i <= PONTOS / 2; i++) D->som[j][i] = constrain(fila[(int)(i / 24.f * 46 + .5f)] * 255, 0.f, 255.f);
  }
  ergue(false);
}

// ---- desenho direto na faixa que esta sendo montada
struct Faixa {
  lv_color_t *buf;
  int x1, y1, x2, y2, bx, by, w;
  lv_color_t *em(int x, int y) const { return buf + (y - by) * w + (x - bx); }
};

static lv_color_t daCapa(float u, float v) {  // ponto da capa (0 a 1), misturando os quatro vizinhos
  if (!capaPx) return tinta(mist(D->c[0], D->c[2], constrain((u + v) * .5f, 0.f, 1.f)), .92f);
  int X = constrain((int)(u * CAPA * 32 - 16), 0, (CAPA - 1) * 32 - 1), Y = constrain((int)(v * CAPA * 32 - 16), 0, (CAPA - 1) * 32 - 1);
  const uint16_t *p = capaPx + (Y >> 5) * CAPA + (X >> 5);
  uint32_t fx = X & 31, fy = Y & 31;
  auto abre = [](uint32_t c) { return (c | c << 16) & 0x07E0F81FUL; };
  uint32_t a = abre(p[0]), b = abre(p[1]), c = abre(p[CAPA]), d = abre(p[CAPA + 1]);
  a = (a + (((b - a) * fx) >> 5)) & 0x07E0F81FUL;
  c = (c + (((d - c) * fx) >> 5)) & 0x07E0F81FUL;
  a = (a + (((c - a) * fy) >> 5)) & 0x07E0F81FUL;
  lv_color_t r;
  r.full = a | a >> 16;
  if (!tocando) {  // pausado: cinza e mais escura
    uint32_t v = lv_color_to32(r);
    r = tinta({(v >> 16 & 255) / 255.f, (v >> 8 & 255) / 255.f, (v & 255) / 255.f}, 1.35f);
  }
  return r;
}

static void discoCapa(const Faixa &f, int cx, int cy, float r, float furo) {
  int a = max(f.y1, (int)(cy - r - 1)), b = min(f.y2, (int)(cy + r + 1));
  for (int y = a; y <= b; y++) {
    float dy = y - cy, meia = (r + 1) * (r + 1) - dy * dy;
    if (meia <= 0) continue;
    int l = sqrtf(meia) + 1, x1 = max(f.x1, cx - l), x2 = min(f.x2, cx + l);
    lv_color_t *o = f.em(x1, y);
    for (int x = x1; x <= x2; x++, o++) {
      float dx = x - cx, d2 = dx * dx + dy * dy, k = 1, h = 0;
      if (d2 > (r - 1) * (r - 1)) k = constrain(r + .5f - sqrtf(d2), 0.f, 1.f);
      if (k <= 0) continue;
      if (furo > 0 && d2 < (furo + 1) * (furo + 1)) h = constrain(furo + .5f - sqrtf(d2), 0.f, 1.f);
      lv_color_t c = daCapa((dx + r) / (2 * r), (dy + r) / (2 * r));
      if (h > 0) c = lv_color_mix(lv_color_black(), c, h * 255);
      *o = k < 1 ? lv_color_mix(c, *o, k * 255) : c;
    }
  }
}

// ---- Disco e Barras: as medidas de agora, e so o que mudou desde o quadro anterior volta a ser desenhado
static float faixaDe(const float *v, float m, float k) { return tocando ? v[min(63, (int)(m * k + .5f))] : 0; }

static void pinta() {
  D->versao++;
  for (int i = 0; i < RAIOS; i++) {
    float a = (i + .5f) / RAIOS * 2 * PI;
    D->sn[i] = sinf(a), D->cs[i] = cosf(a);
    D->corRaio[i] = tinta(arco((1 - fabsf((i + .5f) / 24 - 1)) * .8f));
  }
  for (int i = 0; i < COLUNAS; i++) {
    float m = fabsf(i - 9.5f) / 9.5f;
    D->pe[i] = tinta(arco(m * .33f)), D->alto[i] = tinta(arco(m * .33f + .25f));
  }
}
static int colX(int i) { return lroundf(14 + i * 14.7f); }

static void mede(bool avisa) {  // avisa: manda redesenhar o que mudou
  for (int i = 0; i < RAIOS; i++) {
    float s = faixaDe(D->s, 1 - fabsf((i + .5f) / 24 - 1), 52.8f);
    int z = 4 * (3 + 42 * s * s + 8 * s), era = D->raio[i];
    if (avisa && abs(z - era) < 3) continue;
    D->raio[i] = z;
    if (!avisa || cena != DISCO) continue;
    float a = DR + 8 + min(z, era) / 4.f - 1, b = DR + 8 + max(z, era) / 4.f;
    float xa = DX + D->sn[i] * a, xb = DX + D->sn[i] * b, ya = DY - D->cs[i] * a, yb = DY - D->cs[i] * b;
    suja(min(xa, xb) - 3, min(ya, yb) - 3, max(xa, xb) + 4, max(ya, yb) + 4);
  }
  for (int i = 0; i < COLUNAS; i++) {
    float m = fabsf(i - 9.5f) / 9.5f, s = faixaDe(D->s, m, 52.8f), k = faixaDe(D->pico, m, 52);
    int al = 6 + 128 * s * (.5f + .5f * s), ap = 6 + 128 * k * (.5f + .5f * k), al0 = D->al[i], ap0 = D->ap[i], x = colX(i);
    D->al[i] = al, D->ap[i] = ap;
    if (!avisa || cena != BARRAS) continue;
    int y1 = 168 - max(al, al0), y2 = 168 - min(al, al0) + 6, p1 = 160 - max(ap, ap0), p2 = 162 - min(ap, ap0);
    if (al != al0) {
      if (ap != ap0 && p2 >= y1 - 8) y1 = min(y1, p1), y2 = max(y2, p2), ap0 = ap;
      suja(x, y1, x + 10, min(y2, 168));
      int r = max(1, (int)(al * .22f)), r0 = max(1, (int)(al0 * .22f));
      if (r != r0) suja(x, max(171, 171 + min(r, r0) - 4), x + 10, 171 + max(r, r0));
    }
    if (ap != ap0) suja(x, p1, x + 10, p2);
  }
}

static void cenaDisco(const Faixa &f) {
  discoCapa(f, DX, DY, DR, DR * .13f);
  for (int i = 0; i < RAIOS; i++) {
    float sn = D->sn[i], cs = D->cs[i], a = DR + 8, b = a + D->raio[i] / 4.f;
    float xa = DX + sn * a, xb = DX + sn * b, ya = DY - cs * a, yb = DY - cs * b;
    int x1 = max(f.x1, (int)min(xa, xb) - 3), x2 = min(f.x2, (int)max(xa, xb) + 4), y1 = max(f.y1, (int)min(ya, yb) - 3), y2 = min(f.y2, (int)max(ya, yb) + 4);
    if (x1 > x2 || y1 > y2) continue;
    lv_color_t cor = D->corRaio[i];
    for (int y = y1; y <= y2; y++) {
      lv_color_t *o = f.em(x1, y);
      float dy = DY - y;
      for (int x = x1; x <= x2; x++, o++) {  // distancia ate o fio do raio: 4 pontos de largura, pontas redondas
        float dx = x - DX, la = dx * cs - dy * sn;
        if (la > 2.5f || la < -2.5f) continue;
        float at = dx * sn + dy * cs, e = at < a ? a - at : at > b ? at - b : 0, d = e * e + la * la;
        if (d >= 6.25f) continue;
        *o = d <= 2.25f ? cor : lv_color_mix(cor, *o, (2.5f - sqrtf(d)) * 255);
      }
    }
  }
}

static void cenaMontanhas(const Faixa &f) {
  discoCapa(f, 160, 72, 45, 0);
  if (f.y2 < 60) return;
  lv_color_t cheio[FILAS], fio[FILAS];
  float inv[FILAS], y[FILAS], sobe[FILAS];
  for (int j = 0; j < FILAS; j++) {
    float z = j / 16.f;
    cheio[j] = tinta(mist(D->c[3], {0, 0, 0}, .35f + .5f * z)), fio[j] = tinta(arco(.1f + z * .55f));
    inv[j] = 8.f / D->passo[j];
  }
  for (int x = f.x1; x <= f.x2; x++) {
    float livre[FILAS], m = ALT;  // livre: ate onde a fila aparece, antes de uma da frente a cobrir
    int fim = 0;
    for (int j = 0; j < FILAS; j++) {
      float u = (x - 160) * inv[j] + 24;
      u = u < 0 ? 0 : u > PONTOS - 1.01f ? PONTOS - 1.01f : u;
      int i = u;
      const int16_t *p = D->y[j] + i;
      float dif = (p[1] - p[0]) * .125f;
      y[j] = p[0] * .125f + dif * (u - i), sobe[j] = dif * inv[j], livre[j] = m;
      if (y[j] < m) m = y[j];
      fim = j;
      if (m < f.y1 - 8) break;  // daqui para tras nada aparece nesta faixa
    }
    for (int j = fim; j >= 0; j--) {  // de tras para a frente
      if (y[j] - 9 > f.y2 || y[j] > livre[j] + 9) continue;
      float meia = sqrtf(1 + sobe[j] * sobe[j]) + .5f;
      int ini = max(f.y1, (int)(y[j] - meia)), ate = min(f.y2, (int)livre[j] + 1);
      int forca = 255 * (1 - j / 16.f * .7f);
      if (ini > ate) continue;
      lv_color_t *o = f.em(x, ini);
      for (int k = ini; k <= ate; k++, o += f.w) {
        if (k >= y[j]) *o = cheio[j];
        float d = meia - fabsf(k - y[j]);
        if (d > 0) *o = lv_color_mix(fio[j], *o, (d < 1 ? d : 1) * forca);
      }
    }
  }
}

static void tubo(const Faixa &f, int x, int y1, int y2, float r, lv_color_t pe, lv_color_t alto) {  // 11 de largura; a cor depende da altura
  r = min(r, (y2 - y1 + 1) / 2.f);
  int xa = max(f.x1, x), xb = min(f.x2, x + 10);
  if (xa > xb) return;
  for (int y = max(f.y1, y1); y <= min(f.y2, y2); y++) {
    lv_color_t c = pe.full == alto.full ? pe : lv_color_mix(alto, pe, constrain((167 - y) * 255 / 134, 0, 255)), *o = f.em(xa, y);
    float dy = max(max(y1 + r - (y + .5f), y + .5f - (y2 + 1 - r)), 0.f);
    for (int k = xa; k <= xb; k++, o++) {
      float dx = max(max(x + r - (k + .5f), k + .5f - (x + 11 - r)), 0.f), d = dx * dx + dy * dy;
      if (dy <= 0 || d <= (r - .5f) * (r - .5f)) *o = c;
      else if (d < (r + .5f) * (r + .5f)) *o = lv_color_mix(c, *o, (r + .5f - sqrtf(d)) * 255);
    }
  }
}

static void cenaBarras(const Faixa &f) {
  for (int i = 0; i < COLUNAS; i++) {
    int x = colX(i);
    if (x > f.x2 || x + 10 < f.x1) continue;
    tubo(f, x, 168 - D->al[i], 167, 5.5f, D->pe[i], D->alto[i]);
    if (tocando) tubo(f, x, 160 - D->ap[i], 162 - D->ap[i], 1.5f, lv_color_white(), lv_color_white());
    lv_color_t chao = lv_color_mix(D->pe[i], lv_color_black(), 56);  // o reflexo
    tubo(f, x, 171, 170 + max(1, (int)(D->al[i] * .22f)), 3, chao, chao);
  }
}

// A tela so tem 32 tons de vermelho e azul e 64 de verde: num degrade suave apareciam faixas. O resto da conta vira um
// pontilhado de 4 x 4, que de longe parece liso.
static const uint8_t PONTILHA[4][4] = {{0, 8, 2, 10}, {12, 4, 14, 6}, {3, 11, 1, 9}, {15, 7, 13, 5}};

static float seno(float x) {  // de tabela: a do processador e lenta para mexer a tela toda
  x *= 256 / (2 * PI);
  int i = x < 0 ? (int)x - 1 : (int)x;
  float k = x - i;
  i &= 255;
  return D->seno[i] + (D->seno[i + 1] - D->seno[i]) * k;
}

static void cenaLiquido(const Faixa &f) {  // conta um ponto a cada 8 e mistura entre eles: liso e barato
  constexpr int P = 8, N = LARG / P + 1;
  struct Px { int16_t r, g, b; };
  static Px lin[2][N];
  static int tem = -9;
  static uint32_t de = 0;
  if (de != D->versao) de = D->versao, tem = -9;
  float t = D->jeito;
  auto conta = [&](int j, Px *o) {
    for (int i = 0; i < N; i++) {
      float a = (i * P / 320.f - .5f) * 2.6f, b = (j * P / 240.f - .5f) * 2;
      for (int n = 0; n < 3; n++) {
        float k = .4f / (1 + n * .5f);
        a += seno(b * (1.5f + n * .6f) + t * .35f + n) * k * (1 + .4f * D->grave[n]);
        b += seno(a * (1.4f + n * .5f) - t * .3f + n * 2 + PI / 2) * k;
      }
      Cor c = tom(arco(a * .5f + b * .3f + t * .04f), .35f + .65f * (seno(a * 3 + b * 2) * .5f + .5f));
      o[i] = {(int16_t)c.r, (int16_t)c.g, (int16_t)c.b};
    }
  };
  for (int y = f.y1; y <= f.y2; y++) {
    int j = y / P, v = y % P;
    if (j != tem) {
      if (j == tem + 1) memcpy(lin[0], lin[1], sizeof(lin[0]));
      else conta(j, lin[0]);
      conta(j + 1, lin[1]);
      tem = j;
    }
    lv_color_t *o = f.em(f.x1, y);
    const uint8_t *pt = PONTILHA[y & 3];
    for (int x = f.x1; x <= f.x2;) {  // um pedaco de 8 pontos por vez, so somando
      int i = x / P, h = x % P, ate = min(f.x2, i * P + P - 1);
      const Px *a = lin[0] + i, *b = lin[1] + i;
      auto lado = [&](int16_t Px::*k, int q) { return a[q].*k * (P - v) + b[q].*k * v; };
      int r = lado(&Px::r, 0), g = lado(&Px::g, 0), z = lado(&Px::b, 0);
      int dr = lado(&Px::r, 1) - r, dg = lado(&Px::g, 1) - g, dz = lado(&Px::b, 1) - z;
      r = r * P + dr * h, g = g * P + dg * h, z = z * P + dz * h;
      for (; x <= ate; x++, r += dr, g += dg, z += dz) {
        int d = pt[x & 3], R = (r >> 6) + (d >> 1), G = (g >> 6) + (d >> 2), B = (z >> 6) + (d >> 1);
        *o++ = lv_color_make(R > 255 ? 255 : R, G > 255 ? 255 : G, B > 255 ? 255 : B);
      }
    }
  }
}

static void desenha(lv_event_t *e) {
  if (!D) return;
  lv_draw_ctx_t *dc = lv_event_get_draw_ctx(e);
  const lv_area_t *c = dc->clip_area, *b = dc->buf_area;
  Faixa f = {(lv_color_t *)dc->buf, max<int>(c->x1, 0), max<int>(c->y1, 0), min<int>(c->x2, LARG - 1), min<int>(c->y2, ALT - 1), b->x1, b->y1, lv_area_get_width(b)};
  if (f.x1 > f.x2 || f.y1 > f.y2) return;
  if (cena == DISCO) cenaDisco(f);
  else if (cena == MONTANHAS) cenaMontanhas(f);
  else if (cena == BARRAS) cenaBarras(f);
  else cenaLiquido(f);
}

// ---- o que fica por cima
static void ve(lv_obj_t *o, bool sim) {
  if (sim == lv_obj_has_flag(o, LV_OBJ_FLAG_HIDDEN)) (sim ? lv_obj_clear_flag : lv_obj_add_flag)(o, LV_OBJ_FLAG_HIDDEN);
}
static void poeTxt(lv_obj_t *l, const char *t) {
  if (strcmp(lv_label_get_text(l), t)) lv_label_set_text(l, t);
}
static bool comBotoes() { return !lv_obj_has_flag(painel, LV_OBJ_FLAG_HIDDEN); }

static void botoes(bool sim) {  // os botoes tomam o lugar do nome da musica
  ve(painel, sim);
  ve(btVolta, sim);
  ve(lblTit, !sim);
  ve(lblArt, !sim);
  botoesAte = sim && tocando ? millis() + 5000 : 0;  // pausado: ficam
}

static void lugares() {  // nas montanhas o nome fica no alto, a esquerda; nas outras, embaixo
  bool alto = cena == MONTANHAS;
  for (lv_obj_t *l : {lblTit, lblArt}) lv_obj_set_style_text_align(l, alto ? LV_TEXT_ALIGN_LEFT : LV_TEXT_ALIGN_CENTER, 0);
  lv_obj_set_pos(lblTit, alto ? 14 : 10, alto ? 9 : 194);
  lv_obj_set_pos(lblArt, alto ? 14 : 10, alto ? 31 : 216);
}

void musicaCena(int n) {
  n = (n + CENAS) % CENAS;
  if (n == cena) return;
  cena = n;
  Preferences p;
  p.begin("musica", false);
  p.putUChar("cena", cena);
  p.end();
  if (!telaMus) return;
  mede(false);
  lugares();
  poeTxt(lblNome, NOMES[cena]);
  ve(lblNome, true);
  nomeAte = millis() + 1500;
  lv_obj_invalidate(telaMus);
}

static void aoToque(lv_event_t *e) {
  lv_point_t p;
  lv_indev_get_point(lv_indev_get_act(), &p);
  if (lv_event_get_code(e) == LV_EVENT_PRESSED) {
    dedo = p;
    return;
  }
  int d = p.x - dedo.x;
  if (abs(d) > 40) {
    musicaCena(cena + (d < 0 ? 1 : -1));
    musicaContaCena(cena);
  }
  else if (!tocando) musicaPede("PlayPause");  // pausado: um toque volta a tocar
  else botoes(!comBotoes());
}

static lv_obj_t *pilula(lv_obj_t *pai, int x, int y, int w, int h, int raio, lv_color_t cor) {
  lv_obj_t *o = lv_obj_create(pai);
  lv_obj_remove_style_all(o);
  lv_obj_clear_flag(o, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_set_pos(o, x, y);
  lv_obj_set_size(o, w, h);
  lv_obj_set_style_radius(o, raio, 0);
  lv_obj_set_style_bg_color(o, cor, 0);
  lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
  return o;
}
static lv_obj_t *letra(lv_obj_t *pai, const lv_font_t *f, lv_color_t cor, const char *t) {
  lv_obj_t *l = lv_label_create(pai);
  lv_obj_set_style_text_font(l, f, 0);
  lv_obj_set_style_text_color(l, cor, 0);
  lv_label_set_text(l, t);
  return l;
}
static lv_obj_t *botao(lv_obj_t *pai, int x, int y, int lado, const char *ic, const lv_font_t *f, lv_color_t fundo, lv_color_t cor, lv_event_cb_t cb) {
  lv_obj_t *b = pilula(pai, x, y, lado, lado, lado / 2, fundo);
  lv_obj_add_flag(b, LV_OBJ_FLAG_CLICKABLE);
  lv_obj_set_style_bg_color(b, lv_color_mix(lv_color_white(), fundo, 80), LV_STATE_PRESSED);
  lv_obj_set_ext_click_area(b, 7);
  lv_obj_center(letra(b, f, cor, ic));
  lv_obj_add_event_cb(b, cb, LV_EVENT_CLICKED, nullptr);
  return b;
}
static void umaSo(lv_obj_t *l, int larg) {
  lv_obj_set_size(l, larg, lv_obj_get_style_text_font(l, 0)->line_height);
  lv_label_set_long_mode(l, LV_LABEL_LONG_DOT);
}

static void corDoPlay() {
  lv_obj_t *b = lv_obj_get_parent(icoPlay);
  uint32_t v = 0;
  Cor c = D->c[0];
  v = (uint32_t)(c.r * 255) << 16 | (uint32_t)(c.g * 255) << 8 | (uint32_t)(c.b * 255);
  lv_obj_set_style_bg_color(b, lv_color_hex(v), 0);
}

// ---- o ritmo: pede uma vez por segundo e a caixinha responde com as 64 faixas, sempre as ultimas
static sockaddr_in dela;
static bool temDela = false, vivo = false;
static int canal = -1;
static uint32_t pediu = 0, chegou = 0;

void musicaSom(const char *onde) {
  char ip[20];
  int porta = 0;
  temDela = sscanf(onde, "%15[0-9.]:%d", ip, &porta) == 2 && porta > 0 && inet_aton(ip, &dela.sin_addr);
  dela.sin_family = AF_INET;
  dela.sin_port = htons(porta);
}

static void ritmo() {
  if (!temDela || !tocando) return;
  uint32_t t = millis();
  if (canal < 0) {
    canal = socket(AF_INET, SOCK_DGRAM, 0);
    if (canal < 0) return;
    fcntl(canal, F_SETFL, O_NONBLOCK);
    pediu = t - 1000;
  }
  if (t - pediu >= 1000) {
    pediu = t;
    sendto(canal, "ritmo", 5, 0, (sockaddr *)&dela, sizeof(dela));
  }
  uint8_t b[72];
  bool novo = false;
  sockaddr_in de;
  socklen_t n = sizeof(de);
  static uint8_t v[NB];
  while (recvfrom(canal, b, sizeof(b), 0, (sockaddr *)&de, &n) == NB) {  // so interessa o ultimo
    if (de.sin_addr.s_addr == dela.sin_addr.s_addr) memcpy(v, b, NB), novo = true;
    n = sizeof(de);
  }
  if (novo) {
    float cai = min(.2f, (t - chegou) / 1000.f) * .42f;
    chegou = t;
    vivo = true;
    for (int i = 0; i < NB; i++) {
      D->s[i] = v[i] / 255.f;
      D->pico[i] = max(D->s[i] + .05f, D->pico[i] - cai);
    }
    mede(true);
  } else if (vivo && t - chegou > 1500) {  // a caixinha parou de mandar: volta o desenho parado
    vivo = false;
    memcpy(D->s, D->base, sizeof(D->s));
    memcpy(D->pico, D->topo, sizeof(D->pico));
    mede(true);
  }
}

// Montanhas e Liquido mexem quase a tela toda: menos quadros, para sobrar tempo para o toque
static constexpr uint32_t CADA_MONTANHA = 70, CADA_LIQUIDO = 80;
static void anda() {
  static uint32_t foi = 0;
  uint32_t t = millis(), dt = t - foi;
  if (!tocando) return;
  if (cena == MONTANHAS && vivo && dt >= CADA_MONTANHA) {  // o som novo entra na frente e corre para o fundo
    memmove(D->som[1], D->som[0], sizeof(D->som) - sizeof(D->som[0]));
    for (int i = 0; i <= PONTOS / 2; i++) D->som[0][i] = D->s[(int)(i / 24.f * 46 + .5f)] * 255;
    ergue(true);
  } else if (cena == LIQUIDO && dt >= CADA_LIQUIDO) {
    for (int n = 0; n < 3; n++) D->grave[n] += (D->s[4 + n * 8] - D->grave[n]) * .35f;
    D->jeito += min<uint32_t>(dt, 200) / 1000.f * (1 + 2 * D->grave[0]);
    D->versao++;
    lv_obj_invalidate(telaMus);
  } else return;
  foi = t;
}

bool musicaAberta() { return telaMus != nullptr; }

void musicaAbre(const String &t, const String &a, bool toca, const uint16_t *capa, bool conta) {
  if (telaMus || !t.length()) return;
  D = (Dados *)calloc(1, sizeof(Dados));
  if (!D) return;
  if (cena < 0) {
    Preferences p;
    p.begin("musica", true);
    cena = p.getUChar("cena", 0) % CENAS;
    p.end();
  }
  capaPx = capa;
  tocando = toca;
  chaveMus = t + a;
  cores();
  prepara();
  pinta();
  mede(false);
  const lv_color_t branco = lv_color_white(), roxo = lv_color_hex(0x140C28), vidro = lv_color_hex(0x3A3349);
  telaMus = pilula(lv_scr_act(), 0, 0, LARG, ALT, 0, lv_color_black());
  lv_obj_add_flag(telaMus, LV_OBJ_FLAG_CLICKABLE);
  lv_obj_add_event_cb(telaMus, desenha, LV_EVENT_DRAW_MAIN_END, nullptr);
  lv_obj_add_event_cb(telaMus, aoToque, LV_EVENT_PRESSED, nullptr);
  lv_obj_add_event_cb(telaMus, aoToque, LV_EVENT_RELEASED, nullptr);
  lblTit = letra(telaMus, &fonte_18, branco, t.c_str());
  umaSo(lblTit, 300);
  lblArt = letra(telaMus, &fonte_14, lv_color_hex(0xC4C4C4), a.c_str());
  umaSo(lblArt, 300);
  painel = pilula(telaMus, 56, 182, 208, 52, 26, roxo);
  lv_obj_add_flag(painel, LV_OBJ_FLAG_CLICKABLE);
  botao(painel, 14, 7, 38, IC_ANTERIOR, &icones_tela, vidro, branco, [](lv_event_t *) { musicaPede("Previous"); botoes(true); });
  icoPlay = lv_obj_get_child(botao(painel, 82, 4, 44, IC_PAUSAR, &icones_grandes, branco, lv_color_hex(0x17132F), [](lv_event_t *) { musicaPede("PlayPause"); }), 0);
  botao(painel, 156, 7, 38, IC_PROXIMA, &icones_tela, vidro, branco, [](lv_event_t *) { musicaPede("Next"); botoes(true); });
  btVolta = botao(telaMus, 8, 4, 32, IC_VOLTAR, &icones_tela, roxo, branco, [](lv_event_t *) { lv_async_call([](void *) { musicaFecha(true); }, nullptr); });
  lv_obj_set_ext_click_area(btVolta, 14);
  lblNome = letra(telaMus, &fonte_11, branco, "");
  lv_obj_set_style_bg_color(lblNome, roxo, 0);
  lv_obj_set_style_bg_opa(lblNome, LV_OPA_COVER, 0);
  lv_obj_set_style_radius(lblNome, 12, 0);
  lv_obj_set_style_pad_hor(lblNome, 12, 0);
  lv_obj_set_style_pad_ver(lblNome, 5, 0);
  lv_obj_align(lblNome, LV_ALIGN_TOP_MID, 0, 10);
  ve(lblNome, false);
  poeTxt(icoPlay, tocando ? IC_PAUSAR : IC_TOCAR);
  corDoPlay();
  lugares();
  botoes(!tocando);
  if (conta) musicaConta(true);
}

void musicaFecha(bool conta) {
  if (!telaMus) return;
  lv_obj_del(telaMus);
  telaMus = nullptr;
  free(D);
  D = nullptr;
  if (canal >= 0) close(canal);
  canal = -1;
  nomeAte = botoesAte = 0;
  if (conta) musicaConta(false);
}

void musicaAtualiza(const String &t, const String &a, bool toca) {
  if (!telaMus) return;
  if (!t.length()) {  // o player fechou
    lv_async_call([](void *) { musicaFecha(false); }, nullptr);
    return;
  }
  poeTxt(lblTit, t.c_str());
  poeTxt(lblArt, a.c_str());
  bool muda = toca != tocando;
  tocando = toca;
  if (t + a != chaveMus) {
    chaveMus = t + a;
    prepara();
    mede(false);
    lv_obj_invalidate(telaMus);
  }
  if (muda) {
    poeTxt(icoPlay, tocando ? IC_PAUSAR : IC_TOCAR);
    botoes(!tocando);
    pinta();
    mede(false);
    lv_obj_invalidate(telaMus);
  }
}

void musicaCapa(const uint16_t *capa) {
  if (!telaMus) return;
  capaPx = capa;
  cores();
  pinta();
  corDoPlay();
  lv_obj_invalidate(telaMus);
}

void musicaLoop() {
  if (!telaMus) return;
  uint32_t t = millis();
  auto venceu = [t](uint32_t &x) { return x && (int32_t)(t - x) >= 0 ? (x = 0, true) : false; };
  if (venceu(nomeAte)) ve(lblNome, false);
  if (venceu(botoesAte)) botoes(false);
  ritmo();
  anda();
}
