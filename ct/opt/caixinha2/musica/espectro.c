/* O som que esta saindo vira 64 faixas (graves a agudos). Compilar: sh musica/faz.sh (gera libespectro.so).
   Quem escreve (es_poe) e a linha que le o som; quem le (es_passo) e a tela, uma vez por quadro: so conta o que vai ser mostrado. */
#include <math.h>
#include <string.h>
#define N 1024          /* a 24000 Hz: 23,4 Hz por casa */
#define NB 64
#define PI 3.14159265358979f
static float anel[N], jan[N], liso[N / 2], lento[NB], pico[NB];
static unsigned fim;
static float topo = -60, baixo, media, desde = 9;

void es_zera(void) {
  memset(anel, 0, sizeof anel); memset(liso, 0, sizeof liso); memset(lento, 0, sizeof lento); memset(pico, 0, sizeof pico);
  topo = -60; baixo = media = 0; desde = 9;
  for (int i = 0; i < N; i++) jan[i] = .42f - .5f * cosf(2 * PI * i / N) + .08f * cosf(4 * PI * i / N);
}

void es_poe(const short *p, int n) {
  unsigned f = fim;
  for (int i = 0; i < n; i++) anel[f++ % N] = p[i] / 32768.f;
  fim = f;
}

static void fft(float *re, float *im) {
  for (int i = 1, j = 0; i < N; i++) {
    int b = N >> 1;
    for (; j & b; b >>= 1) j ^= b;
    j ^= b;
    if (i < j) { float t = re[i]; re[i] = re[j]; re[j] = t; }     /* a parte imaginaria entra zerada */
  }
  for (int l = 2; l <= N; l <<= 1) {
    float wr = cosf(-2 * PI / l), wi = sinf(-2 * PI / l);
    for (int i = 0; i < N; i += l) {
      float cr = 1, ci = 0;
      for (int k = 0; k < l / 2; k++) {
        int a = i + k, b = a + l / 2;
        float xr = re[b] * cr - im[b] * ci, xi = re[b] * ci + im[b] * cr;
        re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi;
        float t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t;
      }
    }
  }
}

/* d: segundos desde o quadro anterior; vida: 1 tocando, 0 pausado. fora: 64 faixas, 64 picos, o grave e 1 se foi uma batida */
void es_passo(float d, float vida, float *fora) {
  float re[N], im[N] = {0}, f[NB], maior = -120, g = 0;
  unsigned ini = fim;
  for (int i = 0; i < N; i++) re[i] = anel[(ini + i) % N] * jan[i];
  fft(re, im);
  float gruda = powf(.55f, d * 60);
  for (int i = 0; i < N / 2; i++) liso[i] = liso[i] * gruda + sqrtf(re[i] * re[i] + im[i] * im[i]) / N * (1 - gruda);
  for (int i = 0; i < NB; i++) {
    int a = 2 * powf(281, i / 64.f), b = 2 * powf(281, (i + 1) / 64.f);
    float m = 0;
    if (b <= a) b = a + 1;
    for (int k = a; k < b && k < N / 2; k++) if (liso[k] > m) m = liso[k];
    f[i] = 20 * log10f(m + 1e-7f);
    if (f[i] > maior) maior = f[i];
  }
  /* musica baixa ou alta enche a tela do mesmo jeito; o silencio nao vira barulho */
  topo += (maior - topo) * fminf(1, d * (maior > topo ? 9 : .25f));
  if (topo < -62) topo = -62;
  for (int i = 0; i < NB; i++) {
    float v = fmaxf(0, fminf(1, (f[i] - topo) / 58 + 1));
    v = powf(v, 1.7f) * (.85f + .4f * i / NB) * vida;
    if (v > 1) v = 1;
    if (i < 7) g += v / 7;
    lento[i] += (v - lento[i]) * fminf(1, d * (v > lento[i] ? 30 : 8));
    pico[i] = fmaxf(lento[i], pico[i] - d * .42f);
    fora[i] = lento[i]; fora[NB + i] = pico[i];
  }
  media += (g - media) * fminf(1, d * 2.2f);
  desde += d;
  fora[129] = g > media * 1.22f && g > .24f && desde > .26f;
  if (fora[129]) desde = 0;
  baixo += (g - baixo) * fminf(1, d * (g > baixo ? 26 : 7));
  fora[128] = baixo;
}
