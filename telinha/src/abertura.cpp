#include "abertura.h"

static constexpr float S = 96, CX = 160, CY = 99;           // tamanho e centro do desenho
static constexpr int W = 144, H = 112, X0 = 88, Y0 = 43;    // so esta janela e redesenhada
static constexpr float ONDA_Y = CY + .165f * S;             // o alto-falante grande: de onde sai a onda
static float ondaR = -1, ondaL = 0;
int aberturaQuadros = 0;

struct Cor { float r, g, b; };
static Cor mistura(const Cor &a, const Cor &b, float k) { return {a.r + (b.r - a.r) * k, a.g + (b.g - a.g) * k, a.b + (b.b - a.b) * k}; }
static float suave(float a, float b, float x) { x = constrain((x - a) / (b - a), 0.f, 1.f); return x * x * (3 - 2 * x); }
static uint16_t tinta(const Cor &c) {
  int r = constrain((int)(c.r * 31.9f), 0, 31), g = constrain((int)(c.g * 63.9f), 0, 63), b = constrain((int)(c.b * 31.9f), 0, 31);
  return r << 11 | g << 5 | b;
}
static Cor arco(float u) {
  static const Cor k[] = {{1, .56f, .44f}, {1, .37f, .66f}, {.65f, .42f, 1}, {.37f, .55f, 1}, {.33f, .84f, .91f}};
  u = constrain(u, 0.f, .999f) * 4;
  int i = (int)u;
  return mistura(k[i], k[i + 1], u - i);
}
static float pulso(float x) { x -= floorf(x); return expf(-5.5f * x) * suave(0, .06f, x) * 1.25f; }
static float altura(int i, float t) {  // uma batida que nasce no meio e corre para os lados, com cada barra no seu ritmo
  float g = pulso(t * 1.55f - abs(i - 3) * .035f), v = .5f + .5f * sinf(t * (3.1f + .7f * i) + i * 2.1f) * sinf(t * (1.7f + .33f * i) + i * 4.7f);
  return (.10f + .62f * v * (.45f + .55f * g) + .22f * g * (1 - abs(i - 3) * .2f)) * suave(i * .07f, .7f + i * .07f, t);
}
static inline float expRapida(float x) {  // e^x com erro de 2%: aqui so pesa a mistura entre barras vizinhas
  if (x < -40) return 0;
  union { float f; int32_t i; } u;
  u.i = (int32_t)(12102203.0f * x + 1064986823.0f);
  return u.f;
}
static inline float disco(float x, float y, float cy, float r) { return r <= 0 ? 0 : constrain(.5f + r - sqrtf(x * x + (y - cy) * (y - cy)), 0.f, 1.f); }

static void quadro(uint16_t *px, float t, float junta, float bate, int j0, int passo) {  // so as linhas j0, j0+passo...: uma parte por nucleo
  static const Cor AZUL = {.424f, .796f, 1}, ESCURO = {.047f, .184f, .31f};
  float bx[7], mx[7], my[7], ra[7], kk[7];
  float estica = 1 + .05f * sinf(junta * PI);
  for (int i = 0; i < 7; i++) {
    float k = suave(0, 1, constrain(junta * 1.35f - abs(i - 3) * .115f, 0.f, 1.f));
    kk[i] = suave(.35f, 1, k);
    bx[i] = (i - 3) * .205f * S * (1 - k);
    mx[i] = S * (.052f + (.32f * estica - .052f) * k);
    float alto = max(.052f, altura(i, t) * .56f);
    my[i] = S * (alto + (.475f * estica - alto) * k);
    ra[i] = S * (.052f + .098f * k);
  }
  // quanto as barras se fundem: pouco dancando, muito no meio da juncao (como liquido)
  float liga = .9f + (.2f - .9f) * suave(0, .25f, junta) * (1 - suave(.6f, 1, junta));
  float cone = 1 + .10f * bate * (1 - bate) * 4 * sinf(bate * 9.4f), nasce = suave(0, .45f, bate);
  float r1 = .068f * S * nasce, r2 = .205f * S * nasce * cone, r3 = .098f * S * suave(.2f, .6f, bate) * cone * cone;
  Cor arcos[7];
  for (int i = 0; i < 7; i++) arcos[i] = arco(i / 6.f);
  float alcance = 4 / liga, dentro = expf(.5f * liga), fora0 = expf(-.5f * liga), maior = 0;
  for (float m : my) maior = max(maior, m);
  uint8_t quais[W][7], quantas[W];  // que barras pesam em cada coluna
  for (int i = 0; i < W; i++) {
    float x = i + X0 + .5f - CX;
    quantas[i] = 0;
    for (int n = 0; n < 7; n++) if (fabsf(x - bx[n]) - mx[n] <= alcance) quais[i][quantas[i]++] = n;
  }
  for (int j = j0; j < H; j += passo) {
    float y = j + Y0 + .5f - CY, z = 1.02f - .10f * y / S;
    if (fabsf(y) > maior + alcance) {
      memset(px + j * W, 0, W * 2);
      continue;
    }
    Cor tom[7];  // a cor de cada barra nesta linha
    for (int n = 0; n < 7; n++) {
      float luz = .14f * constrain(-y / my[n], -1.f, 1.f);
      tom[n] = mistura({arcos[n].r + luz, arcos[n].g + luz, arcos[n].b + luz}, {AZUL.r * z, AZUL.g * z, AZUL.b * z}, kk[n]);
    }
    for (int i = 0; i < W; i++) {
      float x = i + X0 + .5f - CX, soma = 0;
      Cor c = {0, 0, 0};
      for (int m = 0; m < quantas[i]; m++) {
        int n = quais[i][m];
        float qx = fabsf(x - bx[n]) - mx[n] + ra[n], qy = fabsf(y) - my[n] + ra[n];
        float fora = max(qx, qy);
        if (fora - ra[n] > alcance) continue;  // longe demais para pesar
        float d = (qx > 0 && qy > 0 ? sqrtf(qx * qx + qy * qy) : fora) - ra[n];
        float w = expRapida(-liga * max(d, -60.f));
        soma += w;
        c.r += w * tom[n].r;
        c.g += w * tom[n].g;
        c.b += w * tom[n].b;
      }
      uint16_t v = 0;
      if (soma > fora0) {
        float cobre = (soma >= dentro ? 1 : .5f + logf(soma) / liga) / soma;  // o logaritmo, caro, so na borda
        c = {c.r * cobre, c.g * cobre, c.b * cobre};
        if (nasce > 0) {
          c = mistura(c, ESCURO, max(disco(x, y, -.255f * S, r1), disco(x, y, .165f * S, r2)));
          c = mistura(c, AZUL, disco(x, y, .165f * S, r3));
        }
        v = tinta(c);
      }
      px[j * W + i] = v;
    }
  }
}

// o outro nucleo desenha as linhas impares
static struct { uint16_t *px; float t, junta, bate; SemaphoreHandle_t vai, foi; } ajuda;
static void ajudante(void *) {
  for (;;) {
    xSemaphoreTake(ajuda.vai, portMAX_DELAY);
    if (!ajuda.px) break;
    quadro(ajuda.px, ajuda.t, ajuda.junta, ajuda.bate, 1, 2);
    xSemaphoreGive(ajuda.foi);
  }
  xSemaphoreGive(ajuda.foi);
  vTaskDelete(nullptr);
}

void aberturaToca(TFT_eSPI &tft) {
  uint16_t *px = (uint16_t *)malloc(W * H * 2);
  if (!px) return;  // sem memoria: liga direto
  static constexpr float JUNTA = 1.9f, BATE = 2.7f, FIM = 3.5f;
  static constexpr int BL = 90, BX = 115, BY = 196;
  int cheia = 0, n = 0;
  ajuda.vai = xSemaphoreCreateBinary();
  ajuda.foi = xSemaphoreCreateBinary();
  bool dois = ajuda.vai && ajuda.foi && xTaskCreatePinnedToCore(ajudante, "logo", 4096, nullptr, 1, nullptr, 0) == pdPASS;
  uint32_t ini = millis();
  for (float t = 0; t < FIM; n++) {
    t = (millis() - ini) / 1000.f;
    float junta = suave(JUNTA, BATE, t), bate = constrain((t - BATE) / (FIM - BATE), 0.f, 1.f);
    if (dois) {
      ajuda.px = px, ajuda.t = t, ajuda.junta = junta, ajuda.bate = bate;
      xSemaphoreGive(ajuda.vai);
    }
    quadro(px, t, junta, bate, 0, dois ? 2 : 1);
    if (dois) xSemaphoreTake(ajuda.foi, portMAX_DELAY);
    tft.startWrite();
    tft.setAddrWindow(X0, Y0, W, H);
    tft.pushColors(px, W * H, true);
    tft.endWrite();
    if (t > .3f) {
      if (!cheia) tft.fillRoundRect(BX, BY, BL, 4, 2, 0x3186);
      int w = constrain((int)(BL * (t - .3f) / (FIM - .5f)), 4, BL);
      if (w != cheia) tft.fillRoundRect(BX, BY, cheia = w, 4, 2, 0x6E5F);
    }
    delay(1);
  }
  if (dois) {
    ajuda.px = nullptr;
    xSemaphoreGive(ajuda.vai);
    xSemaphoreTake(ajuda.foi, portMAX_DELAY);
  }
  if (ajuda.vai) vSemaphoreDelete(ajuda.vai);
  if (ajuda.foi) vSemaphoreDelete(ajuda.foi);
  free(px);
  aberturaQuadros = n;
  Serial.printf("[abertura] %d quadros em %lu ms\n", n, millis() - ini);
}

void aberturaOnda() {
  ondaR = ondaL = 0;
  lv_refr_now(nullptr);  // o que estava pendente sai recortado (raio zero = nada)
  uint32_t ini = millis();
  float antes = 0;
  for (float k = 0; k < 1; aberturaQuadros += 1000) {
    k = min(1.f, (millis() - ini + 30) / 750.f);
    ondaR = (.35f * k + .65f * k * k) * 215;
    ondaL = 10 + 34 * k;
    for (int y = 0; y < 240; y += 20) {  // so o anel: o meio ja esta na tela, e refaze-lo custava 100 ms por quadro
      float longe = max(fabsf(y - ONDA_Y), fabsf(y + 19 - ONDA_Y)), perto = y <= ONDA_Y && y + 19 >= ONDA_Y ? 0 : min(fabsf(y - ONDA_Y), fabsf(y + 19 - ONDA_Y)), f = ondaR + ondaL;
      if (perto >= f) continue;
      int de = longe < antes ? (int)sqrtf(antes * antes - longe * longe) - 1 : 0, ate = (int)sqrtf(f * f - perto * perto) + 1;
      if (de >= CX) continue;
      lv_area_t e = {(lv_coord_t)max<int>(0, CX - ate), (lv_coord_t)y, (lv_coord_t)(CX - de), (lv_coord_t)(y + 19)};
      lv_area_t d = {(lv_coord_t)(CX + de), (lv_coord_t)y, (lv_coord_t)min<int>(319, CX + ate), (lv_coord_t)(y + 19)};
      if (de <= 1) e.x2 = d.x2;
      lv_obj_invalidate_area(lv_scr_act(), &e);
      if (de > 1) lv_obj_invalidate_area(lv_scr_act(), &d);
    }
    antes = ondaR;
    lv_refr_now(nullptr);
  }
  ondaR = -1;
  lv_obj_invalidate(lv_scr_act());
}

bool aberturaRecorta(TFT_eSPI &tft, const lv_area_t *a, lv_color_t *c) {
  if (ondaR < 0) return false;
  int w = a->x2 - a->x1 + 1;
  float fora = ondaR + ondaL;
  tft.startWrite();
  for (int y = a->y1; y <= a->y2; y++, c += w) {
    float dy = y - ONDA_Y;
    if (fabsf(dy) >= fora) continue;
    int meio = (int)sqrtf(fora * fora - dy * dy), x1 = max<int>(a->x1, CX - meio), x2 = min<int>(a->x2, CX + meio);
    if (x1 > x2) continue;
    for (int x = x1; x <= x2; x++) {
      float dx = x - CX, d2 = dx * dx + dy * dy;
      if (d2 <= ondaR * ondaR) continue;
      float k = (sqrtf(d2) - ondaR) / ondaL;
      k = (1 - k) * (1 - k);
      Cor q = arco((x + (y - 120) * .3f + 30) / 380.f);
      c[x - a->x1].full = tinta({q.r * k, q.g * k, q.b * k});
    }
    tft.setAddrWindow(x1, y, x2 - x1 + 1, 1);
    tft.pushColors((uint16_t *)&c[x1 - a->x1], x2 - x1 + 1, true);
  }
  tft.endWrite();
  return true;
}
