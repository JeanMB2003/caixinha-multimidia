// Telinha da caixinha multimidia: ESP32-2432S028R (CYD, 320x240, toque resistivo)
//
// Controle remoto com tela da central (CT caixinha-multimidia). Nao transmite a tela da central:
// desenha a propria interface (LVGL) e conversa com o caixinha_bt.py pelo servidor de mensagens da caixinha (MQTT).
//   caixinha/<NODE>/faixa   JSON {player, estado, titulo, artista, tem_capa}
//   caixinha/<NODE>/capa    JPEG 120x120 (vazio = sem capa)
//   caixinha/<NODE>/pin     JSON {aparelho, codigo, tipo} | {}     -> pin/set aceitar|recusar
//   volume, bluetooth, saida, mpd, visivel, disponivel             -> */set
//   midia/set PlayPause|Next|Previous, procurar, desconectar, parear/set "Nome (MAC)"
//   homeassistant/select/<NODE>/{parear,saida}/config  (listas de aparelhos e de saidas)

#include <Arduino.h>
#include <ArduinoJson.h>
#include <ArduinoOTA.h>
#include <Preferences.h>
#include <PubSubClient.h>
#include <SPI.h>
#include <TFT_eSPI.h>
#include <TJpg_Decoder.h>
#include <esp_task_wdt.h>
#include <WiFi.h>
#include <lvgl.h>
#include <time.h>

#include <vector>

#include "agora.h"
#include "casa.h"
#include "icones_tela.h"
#include "linha.h"
#include "modo_musica.h"
#include "pane.h"
#include "papel.h"
#include "trava.h"

SET_LOOP_TASK_STACK_SIZE(16 * 1024);  // padrao 8 KB: LVGL + JSON + MQTT no mesmo laco precisam de folga

volatile bool atualizando = false;  // OTA em andamento (casa.cpp tambem pausa)

#if __has_include("config.h")
#include "config.h"
#else
#error "Copie include/config.exemplo.h para include/config.h e preencha Wi-Fi e MQTT"
#endif

LV_FONT_DECLARE(fonte_11);
LV_FONT_DECLARE(fonte_14);
LV_FONT_DECLARE(fonte_18);
LV_FONT_DECLARE(fonte_relogio);
LV_FONT_DECLARE(fonte_relogio_grande);
LV_FONT_DECLARE(fonte_relogio_descanso);
LV_FONT_DECLARE(icones_tela);
LV_FONT_DECLARE(icones_grandes);

// ------------------------------------------------------------------ hardware
static constexpr int LARGURA = 320, ALTURA = 240;
static constexpr int T_CS = 33, T_IRQ = 36, T_MOSI = 32, T_MISO = 39, T_CLK = 25;  // XPT2046 (VSPI)

static TFT_eSPI tft;
static SPIClass toqueSPI(VSPI);
static lv_disp_draw_buf_t drawBuf;
static lv_color_t *buf1, *buf2;       // duas faixas: enquanto uma viaja para a tela (DMA), a outra ja e desenhada
static constexpr int FAIXA = 12;      // linhas de cada uma. As duas juntas gastam o mesmo que a faixa unica de antes

static bool cameraNaTela();
#ifdef TELINHA_TESTE  // print da tela e toque simulado por MQTT, so nas versoes de teste
static bool printando = false;
static void mandaFaixa(const lv_area_t *a, lv_color_t *c);
static int testeX = 0, testeY = 0;
static uint32_t testeAte = 0;
static uint32_t quadros = 0, quadrosMs = 0, quadroMax = 0;
static uint32_t tqEm = 0, tqPrim = 0, tqFim = 0, tqN = 0, tqMs = 0, tqPx = 0, voltaMax = 0;  // regua do toque
#endif

static void IRAM_ATTR trocaBytes(uint16_t *p, uint32_t n) {  // a tela quer o byte alto primeiro; dois pontos por vez
  if (n && ((uint32_t)p & 2)) *p = *p << 8 | *p >> 8, p++, n--;
  uint32_t *q = (uint32_t *)p;
  for (uint32_t i = n / 2; i; i--, q++) *q = (*q & 0x00FF00FF) << 8 | (*q >> 8 & 0x00FF00FF);
  if (n & 1) p[n - 1] = p[n - 1] << 8 | p[n - 1] >> 8;
}

#ifdef TELINHA_TESTE
uint32_t usEspera = 0, usTroca = 0, usPapel = 0;
#define CRONO(var, faz) { uint32_t u_ = micros(); faz; var += micros() - u_; }
#else
#define CRONO(var, faz) faz;
#endif

static void flushTela(lv_disp_drv_t *d, const lv_area_t *a, lv_color_t *c) {
#ifdef TELINHA_TESTE
  if (printando) mandaFaixa(a, c);
#endif
  int y1 = a->y1;
  if (cameraNaTela() && y1 < 180) y1 = 180;  // a foto da camera foi desenhada direto: nao apaga
  if (y1 <= a->y2) {
    uint32_t w = a->x2 - a->x1 + 1, h = a->y2 - y1 + 1, n = w * h;
    uint16_t *p = (uint16_t *)&c->full + (y1 - a->y1) * w;
    CRONO(usTroca, trocaBytes(p, n))
    CRONO(usEspera, tft.dmaWait())  // so se a faixa anterior ainda estiver indo
    tft.startWrite();
    tft.setAddrWindow(a->x1, y1, w, h);
    tft.pushPixelsDMA(p, n);
  }
  lv_disp_flush_ready(d);  // a outra faixa ja pode ser desenhada
}

static uint16_t xpt(uint8_t cmd) {
  toqueSPI.transfer(cmd);
  return (toqueSPI.transfer16(0) >> 3) & 0x0FFF;
}

static bool lerToque(int16_t &x, int16_t &y, int &cruX, int &cruY) {
  toqueSPI.beginTransaction(SPISettings(2000000, MSBFIRST, SPI_MODE0));
  digitalWrite(T_CS, LOW);
  int z1 = xpt(0xB1), z2 = xpt(0xC1);
  int z = z1 + 4095 - z2;
  xpt(0x91);  // descarta a 1a leitura (ruido)
  long a = 0, b = 0;
  for (int i = 0; i < 4; i++) {
    a += xpt(0x91);
    b += xpt(0xD1);
  }
  xpt(0xD0);  // desliga e reativa a interrupcao
  digitalWrite(T_CS, HIGH);
  toqueSPI.endTransaction();
  if (z < 350) return false;
  cruX = a / 4;
  cruY = b / 4;
  x = constrain(map(cruX, TOQUE_X_MIN, TOQUE_X_MAX, 0, LARGURA - 1), 0, LARGURA - 1);
  y = constrain(map(cruY, TOQUE_Y_MIN, TOQUE_Y_MAX, 0, ALTURA - 1), 0, ALTURA - 1);
  return true;
}

// Decodificar uma foto da camera leva uns 350 ms sem olhar o toque: um toque rapido no meio se perdia.
// Quem demora chama isto de vez em quando; o toque visto fica guardado para a proxima leitura.
static bool guardou = false;
static int16_t guardX = 0, guardY = 0;
static void espiaToque() {
  static uint32_t em = 0;
  if (guardou || millis() - em < 12) return;
  em = millis();
#ifdef TELINHA_TESTE
  if ((int32_t)(testeAte - millis()) > 0) {
    guardX = testeX, guardY = testeY, guardou = true;
    return;
  }
#endif
  int cx, cy;
  guardou = lerToque(guardX, guardY, cx, cy);
}

static void lerIndev(lv_indev_drv_t *, lv_indev_data_t *data) {
  // O toque resistivo "pisca" (a pressao cai por instantes com o dedo parado). Sem este filtro o LVGL via
  // varios toques curtos e nunca chegava ao "segurar" (LONG_PRESSED): so solta depois de 70 ms sem leitura (7 leituras
  // seguidas). Eram 120 ms, e todo botao respondia com esse atraso.
  static bool apertado = false;
  static uint32_t ultimoToque = 0;
  static int16_t ux = 0, uy = 0;
  int16_t x, y;
  int cx, cy;
  if (guardou && !apertado) {
    guardou = false;
    data->point.x = guardX;
    data->point.y = guardY;
    data->state = LV_INDEV_STATE_PR;
    return;
  }
  guardou = false;
#ifdef TELINHA_TESTE
  if ((int32_t)(testeAte - millis()) > 0) {
    data->point.x = testeX;
    data->point.y = testeY;
    data->state = LV_INDEV_STATE_PR;
    return;
  }
#endif
  if (lerToque(x, y, cx, cy)) {
    if (!apertado) Serial.printf("[toque] cru %d,%d -> %d,%d\n", cx, cy, x, y);
    bool novo = !apertado;
    apertado = true;
    ultimoToque = millis();
    // suaviza o tremido da leitura (dedo parado nao pode parecer arrasto)
    ux = (novo || abs(x - ux) > 12) ? x : (ux * 3 + x) / 4;
    uy = (novo || abs(y - uy) > 12) ? y : (uy * 3 + y) / 4;
    data->point.x = ux;
    data->point.y = uy;
    data->state = LV_INDEV_STATE_PR;
  } else if (apertado && millis() - ultimoToque < 70) {
    data->point.x = ux;
    data->point.y = uy;
    data->state = LV_INDEV_STATE_PR;
  } else {
    apertado = false;
    data->state = LV_INDEV_STATE_REL;
  }
}

// ------------------------------------------------------------------ MQTT
static Linha linhaMqtt;
static PubSubClient mqtt(linhaMqtt);
static const String BASE = String("caixinha/") + CAIXINHA_NODE + "/";
static const String DISC = String("homeassistant/select/") + CAIXINHA_NODE + "/";

static void publica(const char *sub, const String &valor) {
  if (mqtt.connected()) mqtt.publish((BASE + sub).c_str(), valor.c_str());
}

#ifdef TELINHA_TESTE
static void mandaFaixa(const lv_area_t *a, lv_color_t *c) {
  uint32_t n = lv_area_get_size(a) * 2;
  if (!mqtt.connected()) return;
  int16_t cab[4] = {a->x1, a->y1, a->x2, a->y2};
  mqtt.beginPublish((BASE + "telinha/teste/print").c_str(), n + 8, false);
  mqtt.write((uint8_t *)cab, 8);
  mqtt.write((uint8_t *)c, n);
  mqtt.endPublish();
}
#endif

// ------------------------------------------------------------------ interface
#define BRANCO lv_color_hex(0xFFFFFF)
#define CINZA T.t
#define VERMELHO lv_color_hex(0xD6453D)

static bool cameraNaTela();
Tema T;  // cores do tema da caixinha (chegam por MQTT; a ultima fica guardada)
static Preferences guarda;
static String temaJson;         // o ultimo recebido
static bool temaNovo = false;   // as cores mudaram: refazer as telas

static lv_obj_t *lblHora, *icoWifi, *icoBt, *fundoTela, *dock;
static lv_obj_t *grupoRelogio, *lblRelogio, *fichas, *miniCapa, *miniIcone, *lblMiniTit, *lblMiniSub, *btMiniPlay, *btMiniProx;
static lv_obj_t *telaDescanso, *lblDescRelogio, *lblDescData, *lblDescFaixa;
static lv_obj_t *grupoTocando, *imgCapa, *icoSemCapa, *lblPlayer, *lblTitulo, *lblArtista, *btPlay;
static lv_obj_t *linhaTempo, *barraTempo, *lblPos, *lblDur;
static lv_obj_t *lblVol;
static lv_obj_t *fundoPin, *lblPinTxt, *lblPinCod, *linhaPinBotoes;

static uint32_t ultimaTentativaWifi = 0, ultimaTentativaMqtt = 0, semWifiDesde = 0, tentativasWifi = 0;

// ---- o que a caixinha contou (as paginas de Ajustes sao montadas a partir daqui e somem ao sair)
static int volume = -1;
static bool caixinhaOnline = false, tocandoAgora = false, temCapa = false;
static String conectadoNome, btTexto = "Desconectado", titulo, artista, player, saida;
static std::vector<String> aparelhos, saidas;  // "Nome (MAC)" / nome da saida
static bool mpdTem = false, mpdLig = false, visivel = false;
static int volMax = 100, mic = -1;
static bool chamar = false, vozOk = false;
static String palavra;
static bool igual = true, soCor = false;
static int matiz = -1, nMinis = 0, miniAtual = -1;  // matiz -1 = automatica
static uint32_t posBase = 0, posEm = 0, durTotal = 0;

// ---- ajustes da propria telinha (guardados nela)
static int brilho = 100, descansoMin = -1;  // descanso -1 = junto com a caixinha
static bool avisosCam = true;

// ---- as duas telas juntas: como a caixinha esta agora (topico telinha/central)
static int cenDesc = -1, cenCena = -1;       // descanso: 0 acordada, 1 descansando, 2 escura; -1 = ainda nao contou
static bool cenMus = false, cenVale = false;  // cenVale: ha algo novo para acompanhar
static uint32_t cenEspera = 0;               // a pessoa acabou de mexer aqui: a caixinha ainda vai responder
static bool junto() { return descansoMin < 0 && caixinhaOnline && cenDesc >= 0; }
static lv_obj_t *telaAviso;
static String avisoId;
static uint32_t avisoFim = 0;
static void fechaAviso();
static const char *ultimaTrava();
static void vigiaTrava();

static constexpr size_t CAPA_BYTES = 120 * 120 * 2;
static uint16_t *capaPx;  // no heap: a regiao estatica (.bss) do ESP32 e pequena
static lv_img_dsc_t capaDsc;

static const char *DIAS[] = {"domingo", "segunda-feira", "terça-feira", "quarta-feira",
                             "quinta-feira", "sexta-feira", "sábado"};
static const char *MESES[] = {"janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
                              "agosto", "setembro", "outubro", "novembro", "dezembro"};

static void comando(const char *chave, const String &valor) {  // ordem para a caixinha: {"chave": valor}
  publica("telinha/set", String("{\"") + chave + "\":" + valor + "}");
}

static lv_obj_t *rotulo(lv_obj_t *pai, const lv_font_t *f, lv_color_t cor, const char *txt) {
  lv_obj_t *l = lv_label_create(pai);
  lv_obj_set_style_text_font(l, f, 0);
  lv_obj_set_style_text_color(l, cor, 0);
  lv_label_set_text(l, txt);
  return l;
}

static lv_obj_t *umaLinha(lv_obj_t *l, int larg) {  // corta com "..." em vez de quebrar
  lv_obj_set_size(l, larg, lv_obj_get_style_text_font(l, 0)->line_height);
  lv_label_set_long_mode(l, LV_LABEL_LONG_DOT);
  return l;
}

static void poe(lv_obj_t *l, const char *txt) {  // so redesenha se mudou
  if (l && strcmp(lv_label_get_text(l), txt)) lv_label_set_text(l, txt);
}

static void mostraSe(lv_obj_t *o, bool sim) {
  if (o && sim == lv_obj_has_flag(o, LV_OBJ_FLAG_HIDDEN)) (sim ? lv_obj_clear_flag : lv_obj_add_flag)(o, LV_OBJ_FLAG_HIDDEN);
}

static lv_obj_t *caixa(lv_obj_t *pai) {  // container transparente sem rolagem
  lv_obj_t *o = lv_obj_create(pai);
  lv_obj_remove_style_all(o);
  lv_obj_clear_flag(o, LV_OBJ_FLAG_SCROLLABLE | LV_OBJ_FLAG_CLICKABLE);
  return o;
}

static lv_obj_t *cartao(lv_obj_t *pai, int x, int y, int w, int h, lv_color_t cor, lv_opa_t opa, int raio) {
  lv_obj_t *o = caixa(pai);
  lv_obj_set_pos(o, x, y);
  lv_obj_set_size(o, w, h);
  lv_obj_set_style_bg_color(o, cor, 0);
  lv_obj_set_style_bg_opa(o, opa, 0);
  lv_obj_set_style_radius(o, raio, 0);
  return o;
}

// cartao de vidro, como os da caixinha: deixa ver o papel e tem um fio claro na borda
static void vidro(lv_obj_t *o, lv_opa_t opa = 205) {
  lv_obj_set_style_bg_opa(o, opa, 0);
  lv_obj_set_style_border_width(o, 1, 0);
  lv_obj_set_style_border_color(o, BRANCO, 0);
  lv_obj_set_style_border_opa(o, 34, 0);
}

static lv_obj_t *botaoRedondo(lv_obj_t *pai, int lado, const char *simbolo, const lv_font_t *f, lv_color_t fundo,
                              lv_opa_t opa, lv_event_cb_t cb, void *ud = nullptr) {
  lv_obj_t *b = lv_btn_create(pai);
  lv_obj_remove_style_all(b);
  lv_obj_set_size(b, lado, lado);
  lv_obj_set_style_radius(b, LV_RADIUS_CIRCLE, 0);
  lv_obj_set_style_bg_color(b, fundo, 0);
  lv_obj_set_style_bg_opa(b, opa, 0);
  lv_obj_set_style_bg_color(b, lv_color_mix(BRANCO, fundo, 80), LV_STATE_PRESSED);
  lv_obj_set_style_bg_opa(b, opa < 120 ? 120 : opa, LV_STATE_PRESSED);
  lv_obj_set_ext_click_area(b, 3);
  lv_obj_center(rotulo(b, f, BRANCO, simbolo));
  if (cb) lv_obj_add_event_cb(b, cb, LV_EVENT_CLICKED, ud);
  return b;
}

static lv_obj_t *botaoTexto(lv_obj_t *pai, const char *ic, const char *txt, lv_color_t fundo, lv_color_t cor,
                            lv_event_cb_t cb, void *ud = nullptr) {
  lv_obj_t *b = lv_btn_create(pai);
  lv_obj_remove_style_all(b);
  lv_obj_set_size(b, LV_SIZE_CONTENT, 34);
  lv_obj_set_style_radius(b, 17, 0);
  lv_obj_set_style_bg_color(b, fundo, 0);
  lv_obj_set_style_bg_opa(b, LV_OPA_COVER, 0);
  lv_obj_set_style_bg_opa(b, 200, LV_STATE_PRESSED);
  lv_obj_set_style_pad_hor(b, 12, 0);
  lv_obj_set_style_pad_column(b, 6, 0);
  lv_obj_set_flex_flow(b, LV_FLEX_FLOW_ROW);
  lv_obj_set_flex_align(b, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
  if (ic) rotulo(b, &icones_tela, cor, ic);
  rotulo(b, &fonte_14, cor, txt);
  lv_obj_add_event_cb(b, cb, LV_EVENT_CLICKED, ud);
  return b;
}

// ---- luz da tela
static void daqui(const char *chave, const String &valor) {  // a pessoa mudou algo aqui: conta e espera a resposta
  cenEspera = millis() + 2500;
  comando(chave, valor);
}
static bool descansando() { return telaDescanso && !lv_obj_has_flag(telaDescanso, LV_OBJ_FLAG_HIDDEN); }
static bool vozAberta();
static bool camAberta = false;
static bool cameraNaTela() { return camAberta; }

static void aplicaBrilho() {
  static int agora = -1;
  int b = descansando() && !vozAberta() && !camAberta && !telaAviso ? max(junto() && cenDesc == 2 ? 2 : 6, brilho * (junto() && cenDesc == 2 ? 6 : 35) / 100) : brilho;
  if (b == agora) return;
  agora = b;
  ledcWrite(0, b * 256 / 100);  // 256 = sempre ligada, sem pulsar
}

static void acorda() {
  lv_disp_trig_activity(nullptr);
  mostraSe(telaDescanso, false);
}

// ---- Inicio
static void abreAgora();
static void abreMusica() { musicaAbre(titulo, artista, tocandoAgora, temCapa ? capaPx : nullptr, true); }
static void tempoTxt(lv_obj_t *l, uint32_t s) {
  char b[12];
  snprintf(b, sizeof(b), "%lu:%02lu", (unsigned long)(s / 60), (unsigned long)(s % 60));
  poe(l, b);
}

static void atualizaTempo() {
  if (musicaAberta()) return;  // esta coberto
  mostraSe(linhaTempo, durTotal > 0);
  if (!durTotal) return;
  uint32_t p = min<uint32_t>(durTotal, posBase + (tocandoAgora ? (millis() - posEm) / 1000 : 0));
  tempoTxt(lblPos, p);
  tempoTxt(lblDur, durTotal);
  lv_bar_set_value(barraTempo, p * 1000 / durTotal, LV_ANIM_OFF);
}

// Tocando: capa grande e botoes. Parado: relogio e o cartao pequeno da musica.
static void atualizaInicio() {
  bool tem = titulo.length() > 0, tocando = tem && tocandoAgora;
  mostraSe(grupoRelogio, !tocando);
  mostraSe(grupoTocando, tocando);
  poe(lblTitulo, titulo.c_str());
  poe(lblArtista, artista.c_str());
  poe(lblPlayer, player.c_str());
  poe(lblMiniTit, tem ? titulo.c_str() : "Nada tocando");
  poe(lblMiniSub, tem ? (artista.length() ? artista.c_str() : "Pausado") : "Toque para buscar");
  poe(lv_obj_get_child(btMiniPlay, 0), tem ? IC_TOCAR : IC_BUSCAR);
  lv_obj_set_style_text_font(lv_obj_get_child(btMiniPlay, 0), tem ? &icones_grandes : &icones_tela, 0);
  mostraSe(btMiniProx, tem);
  lv_obj_set_x(btMiniPlay, tem ? 210 : 251);
  lv_point_t cabe;  // nome curto: o artista sobe junto, sem deixar um vao
  lv_txt_get_size(&cabe, titulo.c_str(), &fonte_18, 0, 0, LV_COORD_MAX, LV_TEXT_FLAG_NONE);
  bool curto = cabe.x <= 154;
  lv_obj_set_y(lblTitulo, curto ? 30 : 22);
  lv_obj_set_y(lblArtista, curto ? 54 : 65);
  mostraSe(miniCapa, temCapa && tem);
  mostraSe(miniIcone, !(temCapa && tem));
  mostraSe(imgCapa, temCapa);
  mostraSe(icoSemCapa, !temCapa);
  atualizaTempo();
  musicaAtualiza(titulo, artista, tocandoAgora);
}

static lv_obj_t *molduraCapa(lv_obj_t *pai, int x, int y, int lado, int raio, lv_obj_t **img, lv_obj_t **ico) {
  lv_obj_t *m = cartao(pai, x, y, lado, lado, T.d, LV_OPA_COVER, raio);
  lv_obj_set_style_clip_corner(m, true, 0);
  *ico = rotulo(m, &icones_tela, T.t, IC_MUSICA);
  lv_obj_center(*ico);
  *img = lv_img_create(m);
  lv_img_set_src(*img, &capaDsc);
  if (lado != 120) {
    lv_img_set_pivot(*img, 0, 0);
    lv_img_set_zoom(*img, lado * 256 / 120 + 1);
  }
  return m;
}

static void criaInicio(lv_obj_t *p) {
  capaDsc.header.always_zero = 0;
  capaDsc.header.cf = LV_IMG_CF_TRUE_COLOR;
  capaDsc.header.w = capaDsc.header.h = 120;
  capaDsc.data_size = CAPA_BYTES;
  capaDsc.data = (const uint8_t *)capaPx;
  grupoRelogio = caixa(p);
  lv_obj_set_size(grupoRelogio, LARGURA, 190);
  lblRelogio = rotulo(grupoRelogio, &fonte_relogio_grande, BRANCO, "--:--");
  lv_obj_align(lblRelogio, LV_ALIGN_TOP_MID, 0, 7);
  fichas = caixa(grupoRelogio);  // tempo, despertador e camera; o toque (tambem no relogio) abre a pagina Agora
  lv_obj_set_pos(fichas, 0, 96);
  lv_obj_set_size(fichas, LARGURA, 24);
  lv_obj_set_flex_flow(fichas, LV_FLEX_FLOW_ROW);
  lv_obj_set_flex_align(fichas, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
  lv_obj_set_style_pad_column(fichas, 6, 0);
  agoraFichas(fichas);
  lv_obj_t *alvo = caixa(grupoRelogio);
  lv_obj_set_pos(alvo, 0, 22);
  lv_obj_set_size(alvo, LARGURA, 100);
  lv_obj_add_flag(alvo, LV_OBJ_FLAG_CLICKABLE);
  lv_obj_add_event_cb(alvo, [](lv_event_t *) { abreAgora(); }, LV_EVENT_CLICKED, nullptr);
  lv_obj_t *c = cartao(grupoRelogio, 8, 126, 304, 62, T.f, 190, 20);
  vidro(c);
  lv_obj_add_flag(c, LV_OBJ_FLAG_CLICKABLE);
  lv_obj_add_event_cb(c, [](lv_event_t *) { titulo.length() ? abreMusica() : casaAbreYt(); }, LV_EVENT_CLICKED, nullptr);
  molduraCapa(c, 6, 6, 48, 14, &miniCapa, &miniIcone);
  lblMiniTit = umaLinha(rotulo(c, &fonte_14, BRANCO, ""), 142);
  lv_obj_set_pos(lblMiniTit, 63, 12);
  lblMiniSub = umaLinha(rotulo(c, &fonte_11, T.t, ""), 142);
  lv_obj_set_pos(lblMiniSub, 63, 32);
  btMiniPlay = botaoRedondo(c, 42, IC_TOCAR, &icones_grandes, T.a, LV_OPA_COVER, [](lv_event_t *) {
    if (titulo.length()) publica("midia/set", "PlayPause");
    else casaAbreYt();
  });
  lv_obj_set_style_text_color(lv_obj_get_child(btMiniPlay, 0), T.f, 0);
  lv_obj_set_pos(btMiniPlay, 210, 9);
  btMiniProx = botaoRedondo(c, 36, IC_PROXIMA, &icones_tela, BRANCO, 40, [](lv_event_t *) { publica("midia/set", "Next"); });
  lv_obj_set_pos(btMiniProx, 257, 12);

  grupoTocando = cartao(p, 8, 22, 304, 168, T.f, 190, 20);
  vidro(grupoTocando);
  lv_obj_add_flag(grupoTocando, LV_OBJ_FLAG_CLICKABLE);  // tocar no cartao (fora dos botoes) abre o Modo Musica
  lv_obj_add_event_cb(grupoTocando, [](lv_event_t *) { abreMusica(); }, LV_EVENT_CLICKED, nullptr);
  molduraCapa(grupoTocando, 9, 9, 120, 14, &imgCapa, &icoSemCapa);
  const int tx = 140, tw = 154;
  lblPlayer = umaLinha(rotulo(grupoTocando, &fonte_11, T.t, ""), tw);
  lv_obj_set_pos(lblPlayer, tx, 8);
  lblTitulo = rotulo(grupoTocando, &fonte_18, BRANCO, "");
  lv_obj_set_pos(lblTitulo, tx, 22);
  lv_obj_set_size(lblTitulo, tw, 44);
  lv_label_set_long_mode(lblTitulo, LV_LABEL_LONG_DOT);
  lblArtista = umaLinha(rotulo(grupoTocando, &fonte_14, T.t, ""), tw);
  lv_obj_set_pos(lblArtista, tx, 64);
  lv_obj_t *b = botaoRedondo(grupoTocando, 40, IC_ANTERIOR, &icones_tela, BRANCO, 40, [](lv_event_t *) { publica("midia/set", "Previous"); });
  lv_obj_set_pos(b, tx + 1, 91);
  btPlay = botaoRedondo(grupoTocando, 48, IC_PAUSAR, &icones_grandes, T.a, LV_OPA_COVER, [](lv_event_t *) { publica("midia/set", "PlayPause"); });
  lv_obj_set_style_text_color(lv_obj_get_child(btPlay, 0), T.f, 0);
  lv_obj_set_pos(btPlay, tx + 53, 87);
  b = botaoRedondo(grupoTocando, 40, IC_PROXIMA, &icones_tela, BRANCO, 40, [](lv_event_t *) { publica("midia/set", "Next"); });
  lv_obj_set_pos(b, tx + 113, 91);
  linhaTempo = caixa(grupoTocando);
  lv_obj_set_pos(linhaTempo, 12, 143);
  lv_obj_set_size(linhaTempo, 278, 16);
  lblPos = rotulo(linhaTempo, &fonte_11, T.t, "0:00");
  lv_obj_align(lblPos, LV_ALIGN_LEFT_MID, 0, 0);
  lblDur = rotulo(linhaTempo, &fonte_11, T.t, "0:00");
  lv_obj_align(lblDur, LV_ALIGN_RIGHT_MID, 0, 0);
  barraTempo = lv_bar_create(linhaTempo);
  lv_obj_remove_style_all(barraTempo);
  lv_obj_set_size(barraTempo, 210, 5);
  lv_obj_center(barraTempo);
  lv_bar_set_range(barraTempo, 0, 1000);
  for (lv_part_t pt : {LV_PART_MAIN, LV_PART_INDICATOR}) {
    lv_obj_set_style_radius(barraTempo, 3, pt);
    lv_obj_set_style_bg_opa(barraTempo, LV_OPA_COVER, pt);
    lv_obj_set_style_bg_color(barraTempo, pt == LV_PART_MAIN ? T.d : T.a, pt);
  }
}

// ---- barra de baixo: Inicio, Musica, Casa, Quíron, Ajustes e volume
static void pedeAjustes(int pagina);

static lv_obj_t *marca;  // o tracinho embaixo de onde se esta
static void mostraVolume() {
  if (volume < 0) return;
  poe(lblVol, (String(volume) + "%").c_str());
}

static void mudaVolume(int d) {
  if (volume < 0) return;
  volume = constrain(volume + d, 0, max(volMax, volume));
  if (d > 0) volume = min(volume, volMax);
  mostraVolume();
  publica("volume/set", String(volume));
}

static void criaBarra(lv_obj_t *scr) {
  dock = cartao(scr, 4, 194, 312, 42, T.b, LV_OPA_COVER, 21);
  vidro(dock, LV_OPA_COVER);
  lv_obj_add_flag(dock, LV_OBJ_FLAG_CLICKABLE);
  struct {
    const char *ic;
    uint32_t cor;
    lv_event_cb_t cb;
  } bs[] = {{IC_INICIO, 0, [](lv_event_t *) { casaFecha(); }},
            {IC_MUSICA, 0xE62117, [](lv_event_t *) { casaAbreYt(); }},
            {IC_HOME, 0x13A37A, [](lv_event_t *) { casaAbre(); }},
            {IC_VOZ, 0x7F77DD, [](lv_event_t *) { comando("falar", "true"); }},
            {IC_AJUSTES, 0x5B6B8C, [](lv_event_t *) { pedeAjustes(0); }}};
  int x = 5;
  for (auto &b : bs) {
    lv_obj_t *o = botaoRedondo(dock, 34, b.ic, &icones_tela, b.cor ? lv_color_hex(b.cor) : lv_color_mix(BRANCO, T.b, 26), LV_OPA_COVER, b.cb);
    lv_obj_set_size(o, 32, 32);
    lv_obj_set_pos(o, x, 3);
    x += 40;
  }
  marca = cartao(dock, 15, 36, 12, 3, T.a, LV_OPA_COVER, 2);
  lv_obj_t *v = cartao(dock, 206, 4, 100, 32, lv_color_mix(BRANCO, T.b, 26), LV_OPA_COVER, 16);
  lv_obj_align(botaoRedondo(v, 32, IC_MENOS, &icones_tela, BRANCO, 0, [](lv_event_t *) { mudaVolume(-5); }), LV_ALIGN_LEFT_MID, 0, 0);
  lv_obj_align(botaoRedondo(v, 32, IC_MAIS, &icones_tela, BRANCO, 0, [](lv_event_t *) { mudaVolume(5); }), LV_ALIGN_RIGHT_MID, 0, 0);
  lblVol = rotulo(v, &fonte_11, BRANCO, "--%");
  lv_obj_set_width(lblVol, 34);
  lv_obj_set_style_text_align(lblVol, LV_TEXT_ALIGN_CENTER, 0);
  lv_obj_center(lblVol);
}

void uiBarraNaFrente() { lv_obj_move_foreground(dock); }

// ------------------------------------------------------------------ Ajustes: so a pagina aberta existe na memoria
enum { AJ_MENU, AJ_SOM, AJ_SAIDAS, AJ_BT, AJ_VOZ, AJ_CORES, AJ_TELINHA, AJ_AGORA };
static lv_obj_t *telaAj, *corpoAj, *lblInfo;
static int ajPagina = -1, ajPede = -2;  // -2 nada, -1 fechar, >= 0 abrir (feito no laco, fora dos eventos)
static bool ajSuja = false;             // chegou novidade: refazer a pagina aberta

static void pedeAjustes(int pagina) { ajPede = pagina; }
static void abreAgora() { pedeAjustes(AJ_AGORA); }

static lv_obj_t *grupo() {
  lv_obj_t *g = caixa(corpoAj);
  lv_obj_set_size(g, 304, LV_SIZE_CONTENT);
  lv_obj_set_style_bg_color(g, T.c, 0);
  lv_obj_set_style_bg_opa(g, LV_OPA_COVER, 0);
  lv_obj_set_style_radius(g, 18, 0);
  lv_obj_set_flex_flow(g, LV_FLEX_FLOW_COLUMN);
  return g;
}

// Linha de 40 px: bolinha colorida, titulo, explicacao e, a direita, o que o chamador puser.
static lv_obj_t *linha(lv_obj_t *g, const char *ic, uint32_t cor, const char *tit, const String &sub,
                       lv_event_cb_t cb = nullptr, void *ud = nullptr, const char *seta = nullptr) {
  lv_obj_t *l = caixa(g);
  lv_obj_set_size(l, 304, 40);
  if (lv_obj_get_index(l) > 0) {
    lv_obj_set_style_border_width(l, 1, 0);
    lv_obj_set_style_border_side(l, LV_BORDER_SIDE_TOP, 0);
    lv_obj_set_style_border_color(l, T.d, 0);
  }
  lv_obj_t *b = cartao(l, 9, 6, 28, 28, lv_color_hex(cor), LV_OPA_COVER, 14);
  lv_obj_center(rotulo(b, &icones_tela, BRANCO, ic));
  lv_obj_t *t = umaLinha(rotulo(l, &fonte_14, BRANCO, tit), 206);
  lv_obj_align(t, LV_ALIGN_LEFT_MID, 46, sub.length() ? -7 : 0);
  if (sub.length()) lv_obj_align(umaLinha(rotulo(l, &fonte_11, T.t, sub.c_str()), 206), LV_ALIGN_LEFT_MID, 46, 9);
  if (seta) lv_obj_align(rotulo(l, &icones_tela, T.a, seta), LV_ALIGN_RIGHT_MID, -8, 0);
  if (cb) {
    lv_obj_add_flag(l, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_set_style_bg_color(l, T.d, LV_STATE_PRESSED);
    lv_obj_set_style_bg_opa(l, LV_OPA_COVER, LV_STATE_PRESSED);
    lv_obj_set_style_radius(l, 18, 0);
    lv_obj_add_event_cb(l, cb, LV_EVENT_CLICKED, ud);
  }
  return l;
}

static bool marcado(lv_event_t *e) { return lv_obj_has_state(lv_event_get_target(e), LV_STATE_CHECKED); }

static void chaveNa(lv_obj_t *l, bool on, lv_event_cb_t cb) {
  lv_obj_t *s = lv_switch_create(l);
  lv_obj_set_size(s, 42, 24);
  lv_obj_align(s, LV_ALIGN_RIGHT_MID, -10, 0);
  lv_obj_set_ext_click_area(s, 10);
  lv_obj_set_style_bg_color(s, T.d, LV_PART_MAIN);
  lv_obj_set_style_bg_color(s, T.a, (uint32_t)LV_PART_INDICATOR | LV_STATE_CHECKED);
  lv_obj_set_style_bg_color(s, BRANCO, LV_PART_KNOB);
  if (on) lv_obj_add_state(s, LV_STATE_CHECKED);
  lv_obj_add_event_cb(s, cb, LV_EVENT_VALUE_CHANGED, nullptr);
}

// Controle deslizante com icone e numero. solta(valor) ao largar; mexe(valor) enquanto arrasta (opcional).
struct Desliza {
  void (*solta)(int);
  void (*mexe)(int);
  lv_obj_t *num;
};
static void deslizante(lv_obj_t *g, const char *ic, int mn, int mx, int v, void (*solta)(int), void (*mexe)(int) = nullptr) {
  lv_obj_t *l = caixa(g);
  lv_obj_set_size(l, 304, 40);
  lv_obj_align(rotulo(l, &icones_tela, BRANCO, ic), LV_ALIGN_LEFT_MID, 12, 0);
  Desliza *d = new Desliza{solta, mexe, rotulo(l, &fonte_11, BRANCO, "")};  // liberado no LV_EVENT_DELETE
  lv_label_set_text_fmt(d->num, "%d%%", v);
  lv_obj_align(d->num, LV_ALIGN_RIGHT_MID, -10, 0);
  lv_obj_t *s = lv_slider_create(l);
  lv_obj_remove_style_all(s);
  lv_obj_set_size(s, 196, 6);
  lv_obj_align(s, LV_ALIGN_LEFT_MID, 50, 0);
  lv_obj_set_ext_click_area(s, 16);
  lv_slider_set_range(s, mn, mx);
  lv_slider_set_value(s, v, LV_ANIM_OFF);
  for (lv_part_t pt : {LV_PART_MAIN, LV_PART_INDICATOR, LV_PART_KNOB}) {
    lv_obj_set_style_bg_opa(s, LV_OPA_COVER, pt);
    lv_obj_set_style_radius(s, pt == LV_PART_KNOB ? LV_RADIUS_CIRCLE : 3, pt);
    lv_obj_set_style_bg_color(s, pt == LV_PART_MAIN ? T.d : pt == LV_PART_KNOB ? BRANCO : T.a, pt);
  }
  lv_obj_set_style_pad_all(s, 6, LV_PART_KNOB);
  lv_obj_add_event_cb(s, [](lv_event_t *e) {
    Desliza *d = (Desliza *)lv_event_get_user_data(e);
    lv_event_code_t c = lv_event_get_code(e);
    if (c == LV_EVENT_DELETE) {
      delete d;
    } else if (c == LV_EVENT_VALUE_CHANGED || c == LV_EVENT_RELEASED) {
      int v = lv_slider_get_value(lv_event_get_target(e));
      lv_label_set_text_fmt(d->num, "%d%%", v);
      if (c == LV_EVENT_RELEASED) d->solta(v);
      else if (d->mexe) d->mexe(v);
    }
  }, LV_EVENT_ALL, d);
}

static lv_obj_t *fila(lv_obj_t *pai, int alt, int vao) {
  lv_obj_t *l = caixa(pai);
  lv_obj_set_size(l, 304, alt);
  lv_obj_set_flex_flow(l, LV_FLEX_FLOW_ROW);
  lv_obj_set_flex_align(l, LV_FLEX_ALIGN_START, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
  lv_obj_set_style_pad_column(l, vao, 0);
  return l;
}

struct Opcao {
  const char *txt;
  int v;
};
static void opcoes(lv_obj_t *g, const char *tit, const Opcao *ops, int n, int atual, lv_event_cb_t cb) {
  lv_obj_t *c = caixa(g);
  lv_obj_set_size(c, 304, 66);
  lv_obj_set_pos(rotulo(c, &fonte_14, BRANCO, tit), 12, 7);
  lv_obj_t *l = fila(c, 32, 6);
  lv_obj_set_pos(l, 12, 29);
  for (int i = 0; i < n; i++) {
    bool on = ops[i].v == atual;
    lv_obj_t *b = botaoTexto(l, nullptr, ops[i].txt, on ? T.a : T.d, on ? T.f : BRANCO, cb, (void *)(intptr_t)ops[i].v);
    lv_obj_set_height(b, 30);
    lv_obj_set_style_text_font(lv_obj_get_child(b, 0), &fonte_11, 0);
  }
}
#define VALOR(e) ((int)(intptr_t)lv_event_get_user_data(e))

static void ajMenu() {
  auto ir = [](lv_event_t *e) { pedeAjustes(VALOR(e)); };
  lv_obj_t *g = grupo();
  linha(g, IC_VOL, 0xD85A30, "Som", saida + (volume >= 0 ? " · " + String(volume) + "%" : ""), ir, (void *)AJ_SOM, IC_SETA);
  linha(g, IC_BT, 0x2F6FE4, "Bluetooth", btTexto, ir, (void *)AJ_BT, IC_SETA);
  g = grupo();
  linha(g, IC_VOZ, 0x7F77DD, "Voz", !vozOk ? "Sem conexão com a voz" : chamar ? "Atende por “" + palavra + "”" : "Chamar pelo nome desligado", ir, (void *)AJ_VOZ, IC_SETA);
  linha(g, IC_PALETA, 0xD4537E, "Papel e cores", igual ? "Igual ao da caixinha" : "Só desta telinha", ir, (void *)AJ_CORES, IC_SETA);
  g = grupo();
  linha(g, IC_TELINHA, 0x1D9E75, "Esta telinha", "Brilho, descanso, Wi-Fi", ir, (void *)AJ_TELINHA, IC_SETA);
}

static void ajSom() {
  lv_obj_t *g = grupo();
  linha(g, IC_CAIXA, 0xD85A30, saida.length() ? saida.c_str() : "—", "Saída de áudio", [](lv_event_t *) { pedeAjustes(AJ_SAIDAS); }, nullptr, IC_ABRE);
  g = grupo();
  deslizante(g, IC_VOL, 0, 100, max(0, volume), [](int v) {
    volume = v;
    mudaVolume(min(v, volMax) - v);
    ajSuja = v > volMax;
  });
  g = grupo();
  static const Opcao OPS[] = {{"50%", 50}, {"70%", 70}, {"80%", 80}, {"Sem limite", 100}};
  opcoes(g, "Volume máximo", OPS, 4, volMax, [](lv_event_t *e) {
    volMax = VALOR(e);
    comando("vol_max", String(volMax));
    if (volume > volMax) mudaVolume(volMax - volume);
    ajSuja = true;
  });
  if (mpdTem) {
    g = grupo();
    chaveNa(linha(g, IC_MPD, 0x13A37A, "Saída do MPD", "Som do Music Assistant"), mpdLig, [](lv_event_t *e) {
      mpdLig = marcado(e);
      publica("mpd/set", mpdLig ? "ON" : "OFF");
    });
  }
}

static void ajSaidas() {
  lv_obj_t *g = grupo();
  for (size_t i = 0; i < saidas.size(); i++)
    linha(g, IC_CAIXA, 0xD85A30, saidas[i].c_str(), "", [](lv_event_t *e) {
      size_t i = VALOR(e);
      if (i >= saidas.size()) return;
      saida = saidas[i];
      publica("saida/set", saida);
      pedeAjustes(AJ_SOM);
    }, (void *)i, saidas[i] == saida ? IC_CERTO : nullptr);
}

static void ajBt() {
  lv_obj_t *g = grupo();
  chaveNa(linha(g, IC_VISIVEL, 0x2F6FE4, "Visível", "Outros aparelhos podem achar"), visivel, [](lv_event_t *e) {
    visivel = marcado(e);
    publica("visivel/set", visivel ? "ON" : "OFF");
  });
  if (!aparelhos.empty()) g = grupo();
  for (size_t i = 0; i < aparelhos.size() && i < 12; i++) {
    String nome = aparelhos[i];
    int par = nome.lastIndexOf(" (");
    if (par > 0) nome = nome.substring(0, par);
    bool on = conectadoNome.length() && nome == conectadoNome;
    lv_obj_t *l = linha(g, IC_CELULAR, 0x5B6B8C, nome.c_str(), on ? "Conectado" : "Toque para conectar", [](lv_event_t *e) {
      size_t i = VALOR(e);
      if (i < aparelhos.size() && !aparelhos[i].startsWith(conectadoNome + " (")) publica("parear/set", aparelhos[i]);
    }, (void *)i);
    if (on) lv_obj_align(botaoRedondo(l, 30, IC_FECHAR, &icones_tela, T.d, LV_OPA_COVER, [](lv_event_t *) { publica("desconectar", "PRESS"); }), LV_ALIGN_RIGHT_MID, -8, 0);
  }
  bool proc = btTexto.startsWith("Procurando");
  lv_obj_set_width(botaoTexto(corpoAj, IC_BUSCAR, proc ? "Procurando…" : "Procurar", T.a, T.f, [](lv_event_t *) { publica("procurar", "PRESS"); }), 304);
}

static void ajVoz() {
  lv_obj_t *g = grupo();
  if (!vozOk) {
    linha(g, IC_VOZ, 0x5B6B8C, "Sem conexão com a voz", "Tentando de novo sozinha");
    return;
  }
  chaveNa(linha(g, IC_VOZ, 0xD85A30, "Chamar pelo nome", "Desligado, o nome não acorda"), chamar, [](lv_event_t *e) {
    chamar = marcado(e);
    comando("chamar", chamar ? "true" : "false");
  });
  linha(g, IC_FALA, 0x7F77DD, palavra.length() ? palavra.c_str() : "—", "Palavra de ativação");
  if (mic >= 0) {
    g = grupo();
    deslizante(g, IC_MIC, 0, 100, mic, [](int v) {
      mic = v;
      comando("mic", String(v));
    });
  }
  lv_obj_t *l = fila(corpoAj, 36, 8);
  lv_obj_set_flex_grow(botaoTexto(l, IC_MIC, "Falar agora", T.a, T.f, [](lv_event_t *) { comando("falar", "true"); }), 1);
  lv_obj_set_flex_grow(botaoTexto(l, IC_PARAR, "Calar", T.d, BRANCO, [](lv_event_t *) { comando("calar", "true"); }), 1);
}

static void ajCores() {
  static const int16_t MATIZES[] = {-1, 2, 33, 90, 167, 210, 248};  // a 1a e a do papel de parede
  lv_obj_t *g = grupo();
  chaveNa(linha(g, IC_PAPEL, 0xD4537E, "Igual ao da caixinha", "Troca junto com ela"), igual, [](lv_event_t *e) {
    igual = marcado(e);
    comando("igual", igual ? "true" : "false");
  });
  lv_obj_t *l = fila(corpoAj, 56, 7);
  lv_obj_add_flag(l, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_set_scroll_dir(l, LV_DIR_HOR);
  auto quadro = [l](bool on) {
    lv_obj_t *m = cartao(l, 0, 0, MINI_L + 6, MINI_A + 6, T.c, LV_OPA_COVER, 6);
    lv_obj_add_flag(m, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_set_style_border_width(m, 3, 0);
    lv_obj_set_style_border_color(m, on ? T.a : T.c, 0);
    return m;
  };
  lv_obj_t *sel = nullptr;
  if (papelPronto(MINIS))
    for (int i = 0; i < nMinis; i++) {
      lv_obj_t *m = quadro(i == miniAtual && !soCor);
      if (i == miniAtual) sel = m;
      lv_obj_add_event_cb(m, [](lv_event_t *e) {
        lv_area_t a;
        lv_obj_get_coords(lv_event_get_target(e), &a);
        papelDesenha(lv_event_get_draw_ctx(e), MINIS, a.x1 + 3, a.y1 + 3, MINI_L, MINI_A, VALOR(e) * MINI_A);
      }, LV_EVENT_DRAW_MAIN_END, (void *)(intptr_t)i);
      lv_obj_add_event_cb(m, [](lv_event_t *e) { comando("papel", String(VALOR(e))); }, LV_EVENT_SHORT_CLICKED, (void *)(intptr_t)i);
    }
  lv_obj_t *m = quadro(soCor);
  lv_obj_center(rotulo(m, &fonte_11, T.t, "Só cor"));
  lv_obj_add_event_cb(m, [](lv_event_t *) { comando("so_cor", "true"); }, LV_EVENT_SHORT_CLICKED, nullptr);
  if (sel) {
    lv_obj_update_layout(l);
    lv_obj_scroll_to_view(sel, LV_ANIM_OFF);
  }
  g = grupo();
  chaveNa(linha(g, IC_PALETA, 0x7F77DD, "Cor automática", "Tirada do papel de parede"), matiz < 0, [](lv_event_t *e) {
    matiz = marcado(e) ? -1 : 210;
    comando("matiz", matiz < 0 ? String("null") : String(matiz));
  });
  l = fila(corpoAj, 36, 13);
  lv_obj_set_style_pad_left(l, 4, 0);
  for (int16_t h : MATIZES) {
    lv_obj_t *b = botaoRedondo(l, 30, "", &fonte_11, h < 0 ? T.a : lv_color_hsv_to_rgb(h, 68, 88), LV_OPA_COVER, [](lv_event_t *e) {
      matiz = VALOR(e);
      comando("matiz", matiz < 0 ? String("null") : String(matiz));
    }, (void *)(intptr_t)h);
    if (h == matiz) {
      lv_obj_set_style_border_width(b, 3, 0);
      lv_obj_set_style_border_color(b, BRANCO, 0);
    }
  }
}

static void reconectarTudo();
static void atualizaInfo();

static void ajTelinha() {
  lv_obj_t *g = grupo();
  deslizante(g, IC_BRILHO, 5, 100, brilho, [](int v) { guarda.putInt("brilho", v); }, [](int v) {
    brilho = v;
    aplicaBrilho();
  });
  g = grupo();
  static const Opcao OPS[] = {{"Junto", -1}, {"1 min", 1}, {"5 min", 5}, {"Nunca", 0}};
  opcoes(g, "Descanso: junto com a caixinha, ou depois de", OPS, 4, descansoMin, [](lv_event_t *e) {
    descansoMin = VALOR(e);
    guarda.putInt("descanso2", descansoMin);
    ajSuja = true;
  });
  g = grupo();
  chaveNa(linha(g, IC_CAMERA, 0x0F8A7A, "Avisos da câmera", "Mostra a foto quando alguém chega"), avisosCam, [](lv_event_t *e) {
    avisosCam = marcado(e);
    guarda.putBool("avisos", avisosCam);
  });
  g = grupo();
  lv_obj_set_style_pad_all(g, 10, 0);
  lblInfo = rotulo(g, &fonte_11, T.t, "");
  lv_obj_set_width(lblInfo, 284);
  atualizaInfo();
  lv_obj_t *l = fila(corpoAj, 36, 8);
  lv_obj_set_flex_grow(botaoTexto(l, IC_ATUALIZAR, "Reconectar", T.d, BRANCO, [](lv_event_t *) { reconectarTudo(); }), 1);
  lv_obj_set_flex_grow(botaoTexto(l, IC_DESLIGAR, "Reiniciar", VERMELHO, BRANCO, [](lv_event_t *) {
    delay(200);
    ESP.restart();
  }), 1);
}

// Agora: tempo la fora, proximos dias, despertador, camera, som e Bluetooth numa pagina so
static void ajAgora() {
  if (agora.clima) {
    lv_obj_t *g = grupo(), *l = caixa(g);
    lv_obj_set_size(l, 304, 54);
    lv_obj_t *b = cartao(l, 10, 8, 38, 38, lv_color_hex(agoraCor(agora.icone)), LV_OPA_COVER, 19);
    lv_obj_center(rotulo(b, &icones_grandes, BRANCO, agoraIcone(agora.icone)));
    lv_obj_set_pos(rotulo(l, &fonte_18, BRANCO, (String(agora.graus) + "°").c_str()), 58, 8);
    lv_obj_set_pos(umaLinha(rotulo(l, &fonte_11, T.t, agora.ceu.c_str()), 140), 58, 31);
    String s = agora.maxima > -99 && agora.minima > -99 ? String(agora.maxima) + "° / " + String(agora.minima) + "°" : "";
    lv_obj_align(rotulo(l, &fonte_14, BRANCO, s.c_str()), LV_ALIGN_TOP_RIGHT, -12, 9);
    if (agora.umidade >= 0) lv_obj_align(rotulo(l, &fonte_11, T.t, ("Umidade " + String(agora.umidade) + "%").c_str()), LV_ALIGN_TOP_RIGHT, -12, 31);
    if (!agora.dias.empty()) {
      lv_obj_t *f = fila(g, 46, 0);
      for (auto &d : agora.dias) {
        lv_obj_t *c = caixa(f);
        lv_obj_set_size(c, 304 / (int)agora.dias.size(), 46);
        lv_obj_align(rotulo(c, &icones_tela, T.a, agoraIcone(d.icone)), LV_ALIGN_LEFT_MID, 14, -3);
        lv_obj_set_pos(rotulo(c, &fonte_11, T.t, d.nome.c_str()), 40, 4);
        lv_obj_set_pos(rotulo(c, &fonte_11, BRANCO, (String(d.maxima) + "° / " + String(d.minima) + "°").c_str()), 40, 20);
      }
    }
  }
  lv_obj_t *g = grupo();
  linha(g, IC_ALARME, 0x3B4FB8, agora.alarme.length() ? agora.alarme.c_str() : "Nenhum despertador", agora.alarme.length() ? agora.alarmeDia : "");
  linha(g, IC_CAMERA, 0x0F8A7A, agora.camera.length() ? agora.camera.c_str() : "Câmeras", agora.camera.length() ? "Hoje às " + agora.cameraHora : "Nada visto hoje",
        [](lv_event_t *) { uiCamera(); }, nullptr, IC_SETA);
  g = grupo();
  auto ir = [](lv_event_t *e) { pedeAjustes(VALOR(e)); };
  linha(g, IC_CAIXA, 0xD85A30, saida.length() ? saida.c_str() : "—", volume >= 0 ? "Som em " + String(volume) + "%" : "", ir, (void *)AJ_SOM, IC_SETA);
  linha(g, IC_BT, 0x2F6FE4, "Bluetooth", btTexto, ir, (void *)AJ_BT, IC_SETA);
}

static void abreAjustes(int p) {
  static const struct {
    const char *nome;
    int volta;
    void (*monta)();
  } PAG[] = {{"Ajustes", -1, ajMenu}, {"Som", AJ_MENU, ajSom}, {"Saída de áudio", AJ_SOM, ajSaidas},
             {"Bluetooth", AJ_MENU, ajBt}, {"Voz", AJ_MENU, ajVoz}, {"Papel e cores", AJ_MENU, ajCores},
             {"Esta telinha", AJ_MENU, ajTelinha}, {"Agora", -1, ajAgora}};
  int rol = telaAj && p == ajPagina ? lv_obj_get_scroll_y(corpoAj) : 0;
  if (telaAj) lv_obj_del(telaAj);
  telaAj = corpoAj = lblInfo = nullptr;
  ajSuja = false;
  ajPagina = p;
  if (p < 0) return;
  telaAj = cartao(lv_scr_act(), 0, 0, LARGURA, ALTURA, T.f, LV_OPA_COVER, 0);
  lv_obj_add_flag(telaAj, LV_OBJ_FLAG_CLICKABLE);
  lv_obj_t *b = botaoRedondo(telaAj, 32, IC_VOLTAR, &icones_tela, T.c, LV_OPA_COVER, [](lv_event_t *e) { pedeAjustes(VALOR(e)); }, (void *)(intptr_t)PAG[p].volta);
  lv_obj_set_pos(b, 8, 4);
  lv_obj_set_ext_click_area(b, 14);
  lv_obj_t *nome = rotulo(telaAj, &fonte_18, BRANCO, PAG[p].nome);
  lv_obj_set_pos(nome, 50, 20 - fonte_18.line_height / 2);
  corpoAj = lv_obj_create(telaAj);
  lv_obj_remove_style_all(corpoAj);
  lv_obj_set_pos(corpoAj, 8, 42);
  lv_obj_set_size(corpoAj, 304, ALTURA - 42);
  lv_obj_set_flex_flow(corpoAj, LV_FLEX_FLOW_COLUMN);
  lv_obj_set_style_pad_row(corpoAj, 6, 0);
  lv_obj_set_style_pad_bottom(corpoAj, 8, 0);
  lv_obj_set_scroll_dir(corpoAj, LV_DIR_VER);
  lv_obj_clear_flag(corpoAj, LV_OBJ_FLAG_SCROLL_ELASTIC);
  PAG[p].monta();
  if (rol) {
    lv_obj_update_layout(corpoAj);
    lv_obj_scroll_to_y(corpoAj, rol, LV_ANIM_OFF);
  }
  if (telaDescanso) lv_obj_move_foreground(telaDescanso);
}

// ------------------------------------------------------------------ Quíron: abre quando alguem chama
static lv_obj_t *telaVoz, *lblVozTit, *lblVozFala, *vozCaixa, *lblVozResp, *vozLuz;
static String vozEstado = "parado";
static bool vozFechada = false;  // a pessoa fechou: fica fechada ate esta conversa acabar

static bool vozAberta() { return telaVoz != nullptr; }
static void fechaCamera();

static void desenhaLuz(lv_event_t *e) {  // a linha de luz embaixo, como na tela da caixinha, mas parada
  lv_draw_ctx_t *dc = lv_event_get_draw_ctx(e);
  lv_area_t a;
  lv_obj_get_coords(lv_event_get_target(e), &a);
  const lv_area_t *c = dc->clip_area, *b = dc->buf_area;
  int x1 = max(c->x1, a.x1), x2 = min(c->x2, a.x2), y1 = max(c->y1, a.y1), y2 = min(c->y2, a.y2);
  if (x1 > x2 || y1 > y2) return;
  float meio = LARGURA * 0.5f, larg = LARGURA * (vozEstado == "pensando" ? 0.22f : vozEstado == "ouvindo" ? 0.5f : 0.34f);
  int w = lv_area_get_width(b);
  for (int x = x1; x <= x2; x++) {
    float d = fabsf(x - meio) / larg;
    lv_color_t k = d >= 1 ? T.f : d > 0.35f ? lv_color_mix(T.a, T.f, (uint8_t)(255 * (1 - d) / 0.65f))
                                          : lv_color_mix(BRANCO, T.a, (uint8_t)(255 * (1 - d / 0.35f)));
    for (int y = y1; y <= y2; y++) ((lv_color_t *)dc->buf)[(y - b->y1) * w + (x - b->x1)] = k;
  }
}

static void fechaVoz() {
  if (telaVoz) lv_obj_del(telaVoz);
  telaVoz = nullptr;
}

static void mostraLidas(int n) {  // o que ja foi falado fica branco; o resto, apagado
  if (!telaVoz) return;
  lv_label_set_text_sel_start(lblVozResp, 0);
  lv_label_set_text_sel_end(lblVozResp, n);
  lv_point_t p;
  lv_label_get_letter_pos(lblVozResp, n, &p);
  int alto = fonte_14.line_height + 3, y = -max(0, (int)p.y - alto);
  if (y != lv_obj_get_y(lblVozResp)) lv_obj_set_y(lblVozResp, y);
}

static void aplicaVoz(const char *estado, const char *fala, const char *resposta) {
  vozEstado = estado;
  if (vozEstado == "parado") vozFechada = false;
  if (vozEstado == "parado" || vozFechada || !lv_obj_has_flag(fundoPin, LV_OBJ_FLAG_HIDDEN)) {
    fechaVoz();
    return;
  }
  if (camAberta) fechaCamera();
  acorda();
  if (!telaVoz) {
    telaVoz = cartao(lv_layer_top(), 0, 0, LARGURA, ALTURA, lv_color_hex(0), 90, 0);
    lv_obj_add_flag(telaVoz, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_move_background(telaVoz);  // o PIN continua por cima
    lv_obj_t *p = cartao(telaVoz, 0, 82, LARGURA, 178, T.f, LV_OPA_COVER, 24);
    vidro(p, LV_OPA_COVER);
    lblVozTit = rotulo(p, &fonte_14, T.a, "");
    lv_obj_set_pos(lblVozTit, 14, 10);
    lblVozFala = umaLinha(rotulo(p, &fonte_11, T.t, ""), 240);
    lv_obj_set_pos(lblVozFala, 14, 30);
    lv_obj_t *x = botaoRedondo(p, 36, IC_FECHAR, &icones_tela, T.c, LV_OPA_COVER, [](lv_event_t *) {
      vozFechada = true;
      comando("calar", "true");
      lv_obj_add_flag(telaVoz, LV_OBJ_FLAG_HIDDEN);
    });
    lv_obj_set_pos(x, 272, 10);
    lv_obj_set_ext_click_area(x, 10);
    vozCaixa = caixa(p);
    lv_obj_set_pos(vozCaixa, 14, 56);
    lv_obj_set_size(vozCaixa, 292, 92);
    lblVozResp = rotulo(vozCaixa, &fonte_14, T.t, "");
    lv_obj_set_width(lblVozResp, 292);
    lv_label_set_long_mode(lblVozResp, LV_LABEL_LONG_WRAP);
    lv_obj_set_style_text_line_space(lblVozResp, 3, 0);
    lv_obj_set_style_text_color(lblVozResp, lv_color_mix(T.t, T.f, 130), 0);
    lv_obj_set_style_text_color(lblVozResp, BRANCO, LV_PART_SELECTED);
    lv_obj_set_style_bg_color(lblVozResp, T.f, LV_PART_SELECTED);
    vozLuz = caixa(telaVoz);
    lv_obj_set_pos(vozLuz, 0, ALTURA - 5);
    lv_obj_set_size(vozLuz, LARGURA, 5);
    lv_obj_add_event_cb(vozLuz, desenhaLuz, LV_EVENT_DRAW_MAIN, nullptr);
  }
  lv_obj_invalidate(vozLuz);
  poe(lblVozTit, vozEstado == "ouvindo" ? "Ouvindo" : vozEstado == "pensando" ? "Só um instante" : vozEstado == "erro" ? "Não deu certo" : "Quíron");
  poe(lblVozFala, *fala ? fala : vozEstado == "ouvindo" ? "Pode falar" : "");
  if (strcmp(lv_label_get_text(lblVozResp), resposta)) {
    lv_label_set_text(lblVozResp, resposta);
    lv_obj_set_y(lblVozResp, 0);
    lv_label_set_text_sel_start(lblVozResp, LV_LABEL_TEXT_SELECTION_OFF);
    lv_label_set_text_sel_end(lblVozResp, LV_LABEL_TEXT_SELECTION_OFF);
  }
}

// ------------------------------------------------------------------ camera: foto a foto, direto do JPEG para a tela
// Nao passa pelo LVGL nem fica na memoria: e decodificada em quadradinhos de 16x16 enquanto e desenhada.
// Enquanto a camera esta aberta, flushTela() nao mexe nos 180 pontos de cima.
static lv_obj_t *telaCam, *lblCamTit, *lblCamSub;
static uint32_t camFechaEm = 0, camFotoEm = 0;
static bool camPorAviso = false, avisoTemCam = false;
static void dispensaAviso() {  // a pessoa dispensou aqui: some la tambem
  if (avisoId.length()) {
    String i = avisoId;
    i.replace("\\", "\\\\");
    i.replace("\"", "\\\"");
    comando("aviso_fecha", "\"" + i + "\"");
  }
  avisoId = "";
}

static void fechaCamera() {
  if (!camAberta) return;
  camAberta = false;
  lv_obj_del(telaCam);
  telaCam = nullptr;
  lv_obj_invalidate(lv_scr_act());
  comando("camera", "false");
}

static void abreCamera(bool aviso) {
  if (!lv_obj_has_flag(fundoPin, LV_OBJ_FLAG_HIDDEN) || vozAberta()) return;
  camFechaEm = millis() + (aviso ? 25000 : 110000);
  if (!camAberta) {
    camPorAviso = aviso;
    telaCam = cartao(lv_layer_top(), 0, 0, LARGURA, ALTURA, T.f, LV_OPA_COVER, 0);
    lv_obj_add_flag(telaCam, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_move_background(telaCam);
    lblCamTit = umaLinha(rotulo(telaCam, &fonte_14, BRANCO, "Câmera"), 200);
    lv_obj_set_pos(lblCamTit, 12, 194);
    lblCamSub = rotulo(telaCam, &fonte_11, T.t, "Abrindo…");
    lv_obj_set_pos(lblCamSub, 12, 213);
    lv_obj_t *x = botaoRedondo(telaCam, 42, IC_FECHAR, &icones_tela, T.c, LV_OPA_COVER, [](lv_event_t *) {
      camFechaEm = millis();
      if (camPorAviso) dispensaAviso();
    });
    lv_obj_set_pos(x, 268, 189);
    lv_obj_set_ext_click_area(x, 10);
    camAberta = true;
    camFotoEm = 0;
    tft.dmaWait();
    tft.fillRect(0, 0, LARGURA, 180, TFT_BLACK);
  }
  comando("camera", "true");
}

void uiCamera() { abreCamera(false); }

static bool jpegParaTela(int16_t x, int16_t y, uint16_t w, uint16_t h, uint16_t *bmp) {
  if (y >= 180 || x >= LARGURA) return true;
  espiaToque();
  if (y + h > 180) h = 180 - y;  // os blocos vem por linhas inteiras: cortar embaixo e so mandar menos
  tft.dmaWait();
  tft.startWrite();
  tft.setAddrWindow(x, y, w, h);
  tft.pushColors(bmp, (uint32_t)w * h, true);
  tft.endWrite();
  return true;
}

static bool jpegParaCapa(int16_t x, int16_t y, uint16_t w, uint16_t h, uint16_t *bmp);

static void aplicaFoto(const uint8_t *p, unsigned int n) {
  uint16_t w = 0, h = 0;
  if (!camAberta || n < 3 || p[0] != 0xFF || p[1] != 0xD8) return;
  if (TJpgDec.getJpgSize(&w, &h, p, n) != JDR_OK || w != LARGURA) return;
  TJpgDec.setJpgScale(1);
  TJpgDec.setCallback(jpegParaTela);
  TJpgDec.drawJpg(0, 0, p, n);
  TJpgDec.setCallback(jpegParaCapa);
  camFotoEm = millis();
  poe(lblCamSub, "Agora · foto a cada 2 s");
}

// ---- avisos: o que aparece na caixinha aparece aqui, e some junto
static void fechaAviso() {
  if (telaAviso) lv_obj_del(telaAviso);
  telaAviso = nullptr;
}

static void chegaAviso(JsonDocument &d) {
  if (d["fecha"].is<const char *>()) {  // saiu da tela de la
    if (avisoId != (d["fecha"] | "")) return;
    fechaAviso();
    if (camAberta && camPorAviso) camFechaEm = millis();
    avisoId = "";
    return;
  }
  String cam = d["cam"] | "", tit = d["titulo"] | "";
  if (!tit.length() || (cam.length() && !avisosCam)) return;
  avisoId = d["id"] | "";
  if (camAberta) return;  // a foto ja esta na tela
  fechaAviso();
  telaAviso = cartao(lv_layer_top(), 10, 8, 300, 48, lv_color_hex(0x251444), LV_OPA_COVER, 20);
  lv_obj_add_flag(telaAviso, LV_OBJ_FLAG_CLICKABLE);
  if (!lv_obj_has_flag(fundoPin, LV_OBJ_FLAG_HIDDEN)) lv_obj_move_background(telaAviso);
  lv_obj_t *b = cartao(telaAviso, 7, 7, 34, 34, lv_color_hex(strtoul(d["cor"] | "7F77DD", nullptr, 16)), LV_OPA_COVER, 17);
  lv_obj_center(rotulo(b, &icones_tela, BRANCO, cam.length() ? IC_CAMERA : IC_FALA));
  lv_obj_set_pos(umaLinha(rotulo(telaAviso, &fonte_14, BRANCO, tit.c_str()), 236), 50, 5);
  lv_obj_set_pos(umaLinha(rotulo(telaAviso, &fonte_11, lv_color_hex(0xD0CCDA), d["texto"] | ""), 236), 50, 26);
  avisoTemCam = cam.length();
  avisoFim = millis() + 60000;  // quem fecha e a caixinha; isto e so se ela sumir da rede
  lv_obj_add_event_cb(telaAviso, [](lv_event_t *) {
    bool c = avisoTemCam;
    lv_async_call([](void *) { fechaAviso(); }, nullptr);
    if (c) abreCamera(false);
    else dispensaAviso();
  }, LV_EVENT_CLICKED, nullptr);
}

// O descanso, o Modo Musica e a cena da caixinha valem aqui tambem. So nao tira ninguem do que esta fazendo
static void acompanha(bool apertado) {
  if (!cenVale || apertado || (int32_t)(millis() - cenEspera) < 0 || !caixinhaOnline) return;
  if (cenCena >= 0) musicaCena(cenCena);
  if (cenMus != musicaAberta()) {
    if (cenMus && (lv_disp_get_inactive_time(nullptr) < 8000 || !titulo.length() || camAberta)) return;  // tenta de novo daqui a pouco
    if (cenMus) {
      if (telaAj) abreAjustes(-1);
      casaFecha();
      musicaAbre(titulo, artista, tocandoAgora, temCapa ? capaPx : nullptr, false);
    } else musicaFecha(false);
  }
  cenVale = false;
}

// ---- janela do PIN (por cima de tudo)
static void criaPin() {
  fundoPin = cartao(lv_layer_top(), 0, 0, LARGURA, ALTURA, lv_color_hex(0), 150, 0);
  lv_obj_add_flag(fundoPin, LV_OBJ_FLAG_CLICKABLE);
  lv_obj_t *c = cartao(fundoPin, 15, 20, 290, 200, T.c, LV_OPA_COVER, 24);
  vidro(c, LV_OPA_COVER);
  lblPinTxt = rotulo(c, &fonte_14, BRANCO, "");
  lv_obj_set_width(lblPinTxt, 260);
  lv_label_set_long_mode(lblPinTxt, LV_LABEL_LONG_WRAP);
  lv_obj_set_style_text_align(lblPinTxt, LV_TEXT_ALIGN_CENTER, 0);
  lv_obj_align(lblPinTxt, LV_ALIGN_TOP_MID, 0, 14);
  lblPinCod = rotulo(c, &fonte_relogio, BRANCO, "");
  lv_obj_align(lblPinCod, LV_ALIGN_CENTER, 0, 6);
  linhaPinBotoes = caixa(c);
  lv_obj_set_size(linhaPinBotoes, 290, 36);
  lv_obj_align(linhaPinBotoes, LV_ALIGN_BOTTOM_MID, 0, -12);
  lv_obj_set_flex_flow(linhaPinBotoes, LV_FLEX_FLOW_ROW);
  lv_obj_set_flex_align(linhaPinBotoes, LV_FLEX_ALIGN_SPACE_EVENLY, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
  botaoTexto(linhaPinBotoes, IC_FECHAR, "Recusar", VERMELHO, BRANCO, [](lv_event_t *) {
    publica("pin/set", "recusar");
    lv_obj_add_flag(fundoPin, LV_OBJ_FLAG_HIDDEN);
  });
  botaoTexto(linhaPinBotoes, IC_CERTO, "Parear", T.a, T.f, [](lv_event_t *) {
    publica("pin/set", "aceitar");
    lv_obj_add_flag(fundoPin, LV_OBJ_FLAG_HIDDEN);
  });
  lv_obj_add_flag(fundoPin, LV_OBJ_FLAG_HIDDEN);
}

// ---- descanso: sem musica e sem toque -> so o relogio gigante, com a luz baixa. Um toque sai.
static void criaDescanso(lv_obj_t *scr) {
  telaDescanso = cartao(scr, 0, 0, LARGURA, ALTURA, lv_color_hex(0), LV_OPA_COVER, 0);
  lv_obj_add_flag(telaDescanso, LV_OBJ_FLAG_CLICKABLE);  // pega o toque: nao aperta nada embaixo
  lblDescRelogio = rotulo(telaDescanso, &fonte_relogio_descanso, lv_color_hex(0xB0B0B0), "--:--");
  lv_obj_align(lblDescRelogio, LV_ALIGN_CENTER, 0, -26);
  lblDescData = rotulo(telaDescanso, &fonte_14, lv_color_hex(0x8C8C8C), "");
  lv_obj_align(lblDescData, LV_ALIGN_BOTTOM_MID, 0, -46);
  lblDescFaixa = umaLinha(rotulo(telaDescanso, &fonte_11, lv_color_hex(0x6A6A6A), ""), 280);
  lv_obj_set_style_text_align(lblDescFaixa, LV_TEXT_ALIGN_CENTER, 0);
  lv_obj_align(lblDescFaixa, LV_ALIGN_BOTTOM_MID, 0, -18);
  lv_obj_add_event_cb(telaDescanso, [](lv_event_t *) {
    lv_indev_wait_release(lv_indev_get_act());  // este toque so acorda: nao aperta o que estava embaixo
    lv_obj_add_flag(telaDescanso, LV_OBJ_FLAG_HIDDEN);
    if (junto()) daqui("descanso", "false");
  }, LV_EVENT_PRESSED, nullptr);
  lv_obj_add_flag(telaDescanso, LV_OBJ_FLAG_HIDDEN);
}

static void criaInterface() {
  lv_obj_t *scr = lv_scr_act();
  lv_obj_clear_flag(scr, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_set_style_bg_color(scr, T.f, 0);
  lv_obj_set_style_bg_grad_dir(scr, LV_GRAD_DIR_NONE, 0);
  lv_obj_set_style_text_color(scr, BRANCO, 0);
  fundoTela = caixa(scr);  // papel de parede, lido direto da flash
  lv_obj_set_size(fundoTela, LARGURA, ALTURA);
  lv_obj_add_event_cb(fundoTela, [](lv_event_t *e) { CRONO(usPapel, papelDesenha(lv_event_get_draw_ctx(e), PAPEL, 0, 0, LARGURA, ALTURA, 0)) },
                      LV_EVENT_DRAW_MAIN, nullptr);
  lblHora = rotulo(scr, &fonte_14, BRANCO, "");
  lv_obj_set_pos(lblHora, 12, 2);
  icoBt = rotulo(scr, &lv_font_montserrat_14, BRANCO, LV_SYMBOL_BLUETOOTH);
  lv_obj_align(icoBt, LV_ALIGN_TOP_RIGHT, -32, 4);
  icoWifi = rotulo(scr, &lv_font_montserrat_14, BRANCO, LV_SYMBOL_WIFI);
  lv_obj_align(icoWifi, LV_ALIGN_TOP_RIGHT, -8, 4);
  criaInicio(scr);
  criaBarra(scr);
  casaCria(scr);      // telas da Casa por cima
  criaDescanso(scr);  // por cima de tudo, menos do que fica na camada de cima (PIN, Quíron e camera)
  criaPin();
  mostraVolume();
  atualizaInicio();
}

// ---- tema: cores e imagens que a caixinha manda
static lv_color_t corJson(JsonDocument &d, const char *k, uint32_t padrao) {
  const char *s = d[k] | "";
  return lv_color_hex(strlen(s) == 6 ? strtoul(s, nullptr, 16) : padrao);
}

static void leTema(const String &js, bool imagens) {
  JsonDocument d;
  deserializeJson(d, js);  // vazio ou invalido: fica o azul de sempre
  Tema n = {corJson(d, "f", 0x042C53), corJson(d, "c", 0x224567), corJson(d, "d", 0x486481), corJson(d, "a", 0x6CCBFF),
            corJson(d, "t", 0xB5D4F4), corJson(d, "s", 0x2F6FE4), corJson(d, "b", 0x021930)};
  if (memcmp(&n, &T, sizeof(T))) {
    T = n;
    temaNovo = true;
  }
  igual = d["igual"] | true;
  soCor = d["so_cor"] | false;
  matiz = d["matiz"].is<int>() ? d["matiz"].as<int>() : -1;
  nMinis = d["np"] | 0;
  miniAtual = d["atual"] | -1;
  ajSuja = true;
  if (!imagens) return;
  papelQuer(PAPEL, d["papel"]["id"] | 0u, d["papel"]["n"] | 0u);
  papelQuer(MINIS, d["minis"]["id"] | 0u, d["minis"]["n"] | 0u);
  lv_obj_invalidate(lv_scr_act());
}

static void refazTudo() {  // as cores mudaram: joga as telas fora e monta de novo (os dados ficam)
  temaNovo = false;
  int p = ajPagina;
  if (camAberta) fechaCamera();
  bool musica = musicaAberta();
  musicaFecha(false);
  fechaAviso();
  telaAj = corpoAj = lblInfo = telaVoz = nullptr;
  telaDescanso = nullptr;
  lv_obj_clean(lv_layer_top());
  lv_obj_clean(lv_scr_act());
  criaInterface();
  if (p >= 0) abreAjustes(p);
  else if (musica) musicaAbre(titulo, artista, tocandoAgora, temCapa ? capaPx : nullptr, false);
  atualizaInfo();
}

#ifdef TELINHA_TESTE
static bool pedePrint = false;
static void fazPrint() {
  pedePrint = false;
  printando = true;
  lv_obj_invalidate(lv_scr_act());
  lv_refr_now(nullptr);
  printando = false;
}
#endif

#ifdef TELINHA_TESTE
static bool pedePainel = false;
static void fazPainel() {  // le de volta o que esta mesmo na tela: prova que o envio rapido nao estraga nada
  pedePainel = false;
  tft.dmaWait();
  tft.endWrite();
  uint16_t *b = (uint16_t *)malloc(LARGURA * 8 * 2);
  for (int y = 0; b && y < ALTURA; y += 8) {
    tft.readRect(0, y, LARGURA, 8, b);
    lv_area_t a = {0, (lv_coord_t)y, LARGURA - 1, (lv_coord_t)(y + 7)};
    mandaFaixa(&a, (lv_color_t *)b);
  }
  free(b);
}
#endif

static void uiLoop() {
#ifdef TELINHA_TESTE
  if (pedePrint) fazPrint();
  if (pedePainel) fazPainel();
  static uint32_t volta = 0;
  voltaMax = max<uint32_t>(voltaMax, millis() - volta);  // quanto a placa ficou sem olhar o toque
  volta = millis();
  if (tqEm && millis() - tqEm > 1500) {
    char b[260];
    snprintf(b, sizeof(b), "primeiro %lu ms, assentou %lu ms, %lu quadros, %lu ms desenhando, %lu mil pontos, maior volta %lu ms, livre %u, menor %u, bloco %u, espera %lu troca %lu papel %lu",
             (unsigned long)tqPrim, (unsigned long)tqFim, (unsigned long)tqN, (unsigned long)tqMs, (unsigned long)(tqPx / 1000), (unsigned long)voltaMax,
             (unsigned)ESP.getFreeHeap(), (unsigned)ESP.getMinFreeHeap(), (unsigned)ESP.getMaxAllocHeap(), (unsigned long)usEspera / 1000,
             (unsigned long)usTroca / 1000, (unsigned long)usPapel / 1000);
    usEspera = usTroca = usPapel = 0;
    tqEm = 0;
    publica("telinha/teste/toque", b);
  }
#endif
  lv_indev_t *dedo = lv_indev_get_next(nullptr);
  bool apertado = dedo && dedo->proc.state == LV_INDEV_STATE_PR;
  if (papelLoop([](const String &s) { publica("telinha/bloco/pedir", s); })) {
    lv_obj_invalidate(lv_scr_act());
    ajSuja = true;
  }
  if (temaNovo && !apertado && !casaAberta() && !vozAberta()) refazTudo();
  if (ajPede != -2 && !apertado) {
    int p = ajPede;
    ajPede = -2;
    if (p >= 0) casaFecha();
    abreAjustes(p);
  }
  if (ajSuja && !apertado) {
    if (telaAj) abreAjustes(ajPagina);
    ajSuja = false;
  }
  if (camAberta && (int32_t)(millis() - camFechaEm) >= 0) fechaCamera();
  if (telaAviso && (int32_t)(millis() - avisoFim) >= 0) fechaAviso();
  acompanha(apertado);
  musicaLoop();
  static bool naCasa = false;
  if (casaAberta() != naCasa) {  // o tracinho fica embaixo do Inicio ou da Casa
    naCasa = !naCasa;
    lv_obj_set_x(marca, naCasa ? 95 : 15);
  }
  aplicaBrilho();
}

// ------------------------------------------------------------------ mensagens MQTT -> tela
static bool jpegParaCapa(int16_t x, int16_t y, uint16_t w, uint16_t h, uint16_t *bmp) {
  for (int j = 0; j < h; j++) {
    int yy = y + j;
    if (yy >= 120) break;
    for (int i = 0; i < w; i++) {
      int xx = x + i;
      if (xx < 120) capaPx[yy * 120 + xx] = bmp[j * w + i];
    }
  }
  return true;
}

static void aplicaCapa(const uint8_t *p, unsigned int n) {
  uint16_t w = 0, h = 0;
  temCapa = false;
  if (n > 2 && p[0] == 0xFF && p[1] == 0xD8 && TJpgDec.getJpgSize(&w, &h, p, n) == JDR_OK) {
    memset(capaPx, 0, CAPA_BYTES);
    TJpgDec.setJpgScale(w >= 240 ? 2 : 1);
    temCapa = TJpgDec.drawJpg(0, 0, p, n) == JDR_OK;
    lv_obj_invalidate(imgCapa);
    lv_obj_invalidate(miniCapa);
  }
  musicaCapa(temCapa ? capaPx : nullptr);
  atualizaInicio();
}

static void atualizaInfo() {
  lv_obj_set_style_text_color(icoWifi, WiFi.isConnected() ? (mqtt.connected() ? BRANCO : T.d) : VERMELHO, 0);
  lv_obj_set_style_text_color(icoBt, conectadoNome.length() ? T.a : BRANCO, 0);
  lv_obj_set_style_text_opa(icoBt, conectadoNome.length() ? LV_OPA_COVER : 110, 0);
  if (!lblInfo) return;
  String s = WiFi.isConnected()
                 ? "Wi-Fi " + WiFi.localIP().toString() + " (" + String(WiFi.RSSI()) + " dBm)"
                 : "Wi-Fi desconectado (tentativa " + String(tentativasWifi) + ", a cada 10 s)";
  s += String("\nCaixinha ") + (mqtt.connected() ? (caixinhaOnline ? "conectada" : "desligada") : "sem conexão");
  s += "\nMemória livre " + String(ESP.getFreeHeap() / 1024) + " KB (mínimo " + String(ESP.getMinFreeHeap() / 1024) + " KB)";
  s += "\nLigada há " + String(millis() / 3600000) + " h " + String(millis() / 60000 % 60) + " min";
  poe(lblInfo, s.c_str());
}

static void aoMensagem(char *topico, byte *p, unsigned int n) {
  String t(topico);
  String v;
  if (!t.endsWith("/capa") && !t.endsWith("/bloco") && !t.endsWith("/camera")) {  // essas sao binarias
    v.reserve(n);
    for (unsigned int i = 0; i < n; i++) v += (char)p[i];
  }
  if (t.startsWith(DISC)) {  // listas de aparelhos e de saidas
    JsonDocument d;
    if (deserializeJson(d, v)) return;
    bool ap = t.endsWith("/parear/config");
    std::vector<String> nova;
    for (JsonVariant o : d["options"].as<JsonArray>()) {
      String s = o.as<String>();
      if (!ap || s.indexOf('(') > 0) nova.push_back(s);
    }
    std::vector<String> &alvo = ap ? aparelhos : saidas;
    if (nova != alvo) {
      alvo.swap(nova);
      if (ajPagina == (ap ? AJ_BT : AJ_SAIDAS)) ajSuja = true;
    }
    return;
  }
  String sub = t.substring(BASE.length());
  bool mudou = false;
  struct Troca {  // guarda e anota se mudou
    bool &m;
    void operator()(int &o, int n) { if (o != n) o = n, m = true; }
    void operator()(bool &o, bool n) { if (o != n) o = n, m = true; }
    void operator()(String &o, const String &n) { if (o != n) o = n, m = true; }
  } troca{mudou};
  if (sub == "faixa") {
    JsonDocument d;
    if (deserializeJson(d, v)) return;
    titulo = d["titulo"] | "";
    artista = d["artista"] | "";
    player = d["player"] | "";
    bool tocando = String(d["estado"] | "") == "Playing";
    if (tocando && !tocandoAgora && !junto()) acorda();
    tocandoAgora = tocando;
    posBase = d["pos"] | 0;
    durTotal = d["dur"] | 0;
    posEm = millis();
    atualizaInicio();
  } else if (sub == "telinha/tema") {
    if (v != temaJson) {
      temaJson = v;
      guarda.putString("tema", v);  // na proxima vez ja liga com estas cores
    }
    leTema(v, true);
  } else if (sub == "telinha/bloco") {
    papelBloco(p, n);
  } else if (sub == "telinha/agora") {
    if (agoraLe(v)) {
      mudou = true;
      if (fichas) agoraFichas(fichas);
    }
  } else if (sub == "telinha/voz") {
    JsonDocument d;
    if (!deserializeJson(d, v)) aplicaVoz(d["estado"] | "parado", d["fala"] | "", d["resposta"] | "");
  } else if (sub == "telinha/aviso") {  // o que apareceu, ou saiu, na tela da caixinha
    JsonDocument d;
    if (!deserializeJson(d, v)) chegaAviso(d);
  } else if (sub == "telinha/central") {
    JsonDocument d;
    if (deserializeJson(d, v)) return;
    cenDesc = d["descanso"] | 0;
    cenMus = d["musica"] | false;
    cenCena = d["cena"] | -1;
    musicaSom(d["som"] | "");
    cenVale = true;
  } else if (sub == "telinha/voz/lidas") {
    mostraLidas(v.toInt());
  } else if (sub == "telinha/ajustes") {
    JsonDocument d;
    if (deserializeJson(d, v)) return;
    troca(volMax, d["vol_max"] | 100);
    troca(mic, d["mic"] | -1);
    troca(chamar, d["chamar"] | false);
    troca(vozOk, d["voz_ok"] | false);
    troca(palavra, String(d["palavra"] | ""));
  } else if (sub == "telinha/camera/aviso") {
    // nao interrompe quem esta mexendo na telinha
    if (avisosCam && !musicaAberta() && (camAberta || lv_disp_get_inactive_time(nullptr) > 5000)) {
      abreCamera(true);
      JsonDocument d;
      if (camAberta && !deserializeJson(d, v)) poe(lblCamTit, d["texto"] | "Câmera");
    }
#ifdef TELINHA_TESTE
  } else if (sub == "telinha/teste/pede") {  // "" = print, "x y ms" = toque
    int ms = 0;
    if (v == "trava") while (true) {}      // prova que a placa se recupera sozinha
    if (v == "falta") travou("teste.c", 1);
    if (sscanf(v.c_str(), "%d %d %d", &testeX, &testeY, &ms) == 3) {
      testeAte = millis() + ms;
      tqEm = millis(), tqPrim = tqFim = tqN = tqMs = tqPx = voltaMax = 0;
    }
    else if (v == "painel") pedePainel = true;
    else pedePrint = true;
#endif
  } else if (sub == "telinha/camera") {
    aplicaFoto(p, n);
  } else if (sub == "ytmusic/resultados") {
    casaYtResultados(v);
  } else if (sub == "capa") {
    aplicaCapa(p, n);
  } else if (sub == "pin") {
    JsonDocument d;
    if (!deserializeJson(d, v) && d["tipo"].is<const char *>()) {
      String ap = d["aparelho"] | "?", cod = d["codigo"] | "", tipo = d["tipo"] | "";
      String txt = cod.length() ? "Parear com “" + ap + "”?\nConfira se o código é o mesmo no aparelho."
                                : "“" + ap + "” quer se conectar à caixinha.";
      if (tipo != "confirmar") txt = "Digite no aparelho “" + ap + "”:";
      if (camAberta) fechaCamera();
      acorda();
      lv_label_set_text(lblPinTxt, txt.c_str());
      lv_label_set_text(lblPinCod, cod.c_str());
      mostraSe(linhaPinBotoes, tipo == "confirmar");
      mostraSe(fundoPin, true);
    } else {
      mostraSe(fundoPin, false);
    }
  } else if (sub == "volume") {
    troca(volume, (int)v.toInt());
    mostraVolume();
  } else if (sub == "bluetooth") {
    troca(btTexto, v);
    conectadoNome = v.startsWith("Conectado: ") ? v.substring(11) : "";
    atualizaInfo();
  } else if (sub == "saida") {
    troca(saida, v);
  } else if (sub == "mpd") {
    troca(mpdTem, true);
    troca(mpdLig, v == "ON");
  } else if (sub == "visivel") {
    troca(visivel, v == "ON");
  } else if (sub == "disponivel") {
    caixinhaOnline = v == "online";
    atualizaInfo();
  }
  if (mudou && ajPagina >= 0) ajSuja = true;
}

// Diagnostico remoto (sem cabo): motivo do ultimo reinicio e memoria, em caixinha/<NODE>/telinha/diag (retido)
static void publicaDiag() {
  static const char *MOTIVOS[] = {"?", "ligou", "externo", "software", "panico", "watchdog int", "watchdog tarefa",
                                  "watchdog", "sono", "queda de tensao", "sdio"};
  int r = (int)esp_reset_reason();
#ifdef TELINHA_TESTE
  mqtt.publish((BASE + "telinha/teste/quadros").c_str(), (String(quadros) + " quadros, media " + String(quadros ? quadrosMs / quadros : 0) + " ms, pior " + String(quadroMax)).c_str());
  quadros = quadrosMs = quadroMax = 0;
#endif
  char b[380];
  snprintf(b, sizeof(b),
           "{\"reinicio\":\"%s\",\"trava\":\"%s\",\"uptime_s\":%lu,\"heap\":%u,\"heap_min\":%u,\"maior_bloco\":%u,"
           "\"rssi\":%d,\"canal\":%d,\"ap\":\"%s\",\"pilha\":%u,\"quedas\":%lu,\"queda\":\"%s\"}",
           r >= 0 && r <= 10 ? MOTIVOS[r] : "?", ultimaTrava(), millis() / 1000, (unsigned)ESP.getFreeHeap(),
           (unsigned)ESP.getMinFreeHeap(), (unsigned)ESP.getMaxAllocHeap(), WiFi.RSSI(), WiFi.channel(),
           WiFi.BSSIDstr().substring(9).c_str(), (unsigned)uxTaskGetStackHighWaterMark(nullptr),
           (unsigned long)linhaMqtt.quedas, linhaMqtt.queda);
  Serial.printf("[diag] heap %u (min %u, maior bloco %u)\n", (unsigned)ESP.getFreeHeap(),
                (unsigned)ESP.getMinFreeHeap(), (unsigned)ESP.getMaxAllocHeap());
  if (mqtt.connected()) mqtt.publish((BASE + "telinha/diag").c_str(), b, true);
}

// ---- rede: a telinha costuma ligar antes do roteador/servidor (volta da energia). O Wi-Fi do ESP32 nem
// sempre tenta de novo sozinho quando a 1a conexao falha, e ela ficava "morta" ate desligar e ligar.
// Agora: Wi-Fi e MQTT tentam a cada 10 s; sem Wi-Fi por 5 min seguidos, a placa reinicia.
static constexpr uint32_t TENTA_A_CADA_MS = 10UL * 1000;
static constexpr uint32_t REINICIA_SEM_WIFI_MS = 5UL * 60 * 1000;

static void vigiaWifi() {
  if (WiFi.status() == WL_CONNECTED) {
    if (semWifiDesde) Serial.printf("[wifi] conectado (%s) depois de %lu tentativa(s)\n",
                                    WiFi.localIP().toString().c_str(), (unsigned long)tentativasWifi);
    semWifiDesde = 0;
    tentativasWifi = 0;
    return;
  }
  if (!semWifiDesde) semWifiDesde = millis() ? millis() : 1;
  if (millis() - semWifiDesde > REINICIA_SEM_WIFI_MS) {
    Serial.println("[wifi] 5 min sem rede: reiniciando");
    delay(200);
    ESP.restart();
  }
  if (millis() - ultimaTentativaWifi < TENTA_A_CADA_MS) return;
  ultimaTentativaWifi = millis();
  tentativasWifi++;
  Serial.printf("[wifi] sem conexao (status %d), tentativa %lu\n", (int)WiFi.status(), (unsigned long)tentativasWifi);
  WiFi.disconnect();
  WiFi.begin(WIFI_SSID, WIFI_SENHA);
}

// Botao "Reconectar": derruba e refaz Wi-Fi, MQTT e a conexao com a Casa agora.
static void reconectarTudo() {
  Serial.println("[rede] reconectando tudo (botao)");
  mqtt.disconnect();
  casaReconecta();
  WiFi.disconnect();
  WiFi.begin(WIFI_SSID, WIFI_SENHA);
  ultimaTentativaWifi = millis();
  ultimaTentativaMqtt = 0;  // MQTT tenta assim que o Wi-Fi voltar
}

static void conectaMqtt() {
  if (mqtt.connected() || WiFi.status() != WL_CONNECTED || millis() - ultimaTentativaMqtt < TENTA_A_CADA_MS) return;
  ultimaTentativaMqtt = millis();
  String id = "caixinha_telinha_" + String((uint32_t)ESP.getEfuseMac(), HEX);
  Serial.printf("[mqtt] conectando em %s...\n", MQTT_HOST);
  if (mqtt.connect(id.c_str(), MQTT_USUARIO, MQTT_SENHA)) {
    Serial.println("[mqtt] conectado");
    publicaDiag();
    for (const char *s : {"faixa", "capa", "pin", "volume", "bluetooth", "saida", "mpd", "visivel", "disponivel", "ytmusic/resultados",
                          "telinha/tema", "telinha/bloco", "telinha/agora", "telinha/voz", "telinha/voz/lidas", "telinha/ajustes",
                          "telinha/camera", "telinha/camera/aviso", "telinha/aviso", "telinha/central", "telinha/teste/pede"})
      if (!mqtt.subscribe((BASE + s).c_str())) return;  // caiu no meio: a proxima tentativa refaz tudo
    static String pane = paneTexto();
    if (pane.length()) mqtt.publish((BASE + "telinha/pane").c_str(), pane.c_str(), true);
    mqtt.subscribe((DISC + "parear/config").c_str());
    mqtt.subscribe((DISC + "saida/config").c_str());
  } else {
    Serial.printf("[mqtt] falhou (estado %d)\n", mqtt.state());
  }
  atualizaInfo();
}

static void atualizaDescanso(const char *hora, const char *data) {
  if (!telaDescanso) return;
  bool escondida = lv_obj_has_flag(telaDescanso, LV_OBJ_FLAG_HIDDEN);
  bool com = junto();
  if ((tocandoAgora && !com) || vozAberta() || camAberta) {
    if (!escondida) lv_obj_add_flag(telaDescanso, LV_OBJ_FLAG_HIDDEN);
    return;
  }
  uint32_t parada = lv_disp_get_inactive_time(nullptr);
  bool entra = false;
  if (!com) entra = descansoMin && parada >= max(1, descansoMin) * 60000UL;
  else if ((int32_t)(millis() - cenEspera) >= 0) {  // junto: entra e sai com ela, menos no meio de um uso aqui
    entra = cenDesc > 0 && parada > 8000;
    if (!cenDesc && !escondida) return acorda();
  }
  if (escondida && entra) {
    lv_obj_clear_flag(telaDescanso, LV_OBJ_FLAG_HIDDEN);
    lv_obj_move_foreground(telaDescanso);
    escondida = false;
  }
  if (!escondida) {
    poe(lblDescRelogio, hora);
    poe(lblDescData, data);
    poe(lblDescFaixa, titulo.length() ? ((tocandoAgora ? "Tocando · " : "Pausado · ") + titulo).c_str() : "");
  }
}

static void tiqueRelogio(lv_timer_t *) {
  static uint8_t n = 0;
  if (++n % 10 == 0) publicaDiag();  // memoria a cada 10 s (ver o que acontece antes de um reinicio)
  atualizaTempo();
  struct tm t;
  bool temHora = getLocalTime(&t, 0) && t.tm_year > 120;
  char hDesc[8] = "--:--", dDesc[48] = "";
  if (temHora) {
    strftime(hDesc, sizeof(hDesc), "%H:%M", &t);
    snprintf(dDesc, sizeof(dDesc), "%s, %d de %s", DIAS[t.tm_wday], t.tm_mday, MESES[t.tm_mon]);
  }
  atualizaDescanso(hDesc, agora.clima ? (String(dDesc) + "  ·  " + String(agora.graus) + "°").c_str() : dDesc);
  if (temHora) {
    char h[8];
    strftime(h, sizeof(h), "%H:%M", &t);
    poe(lblRelogio, h);
    String cima = h;
    if (agora.clima) cima += "   " + String(agora.graus) + "°";
    poe(lblHora, lv_obj_has_flag(grupoRelogio, LV_OBJ_FLAG_HIDDEN) ? cima.c_str() : dDesc);
  }
  atualizaInfo();
}

// ------------------------------------------------------------------ setup / loop
void setup() {
  Serial.begin(115200);
  Serial.println("\nTelinha da caixinha");

  tft.begin();
  tft.setRotation(1);
#ifndef TELA_INVERTIDA
#define TELA_INVERTIDA 1  // este lote de CYD vem com o painel de cores invertidas
#endif
  tft.invertDisplay(TELA_INVERTIDA);
  // A inicializacao ILI9341_2 traz uma curva de gama que deixa este painel lavado (pretos acinzentados).
  // Aplica a curva padrao do ILI9341.
  {
    static const uint8_t gamaPos[] = {0x0F, 0x31, 0x2B, 0x0C, 0x0E, 0x08, 0x4E, 0xF1, 0x37, 0x07, 0x10, 0x03, 0x0E, 0x09, 0x00};
    static const uint8_t gamaNeg[] = {0x00, 0x0E, 0x14, 0x03, 0x11, 0x07, 0x31, 0xC1, 0x48, 0x08, 0x0F, 0x0C, 0x31, 0x36, 0x0F};
    tft.writecommand(0x26);  // curva de gama 1
    tft.writedata(0x01);
    tft.writecommand(0xE0);
    for (uint8_t b : gamaPos) tft.writedata(b);
    tft.writecommand(0xE1);
    for (uint8_t b : gamaNeg) tft.writedata(b);
  }
  tft.fillScreen(TFT_BLACK);
  guarda.begin("telinha", false);
  brilho = constrain(guarda.getInt("brilho", 100), 5, 100);
  descansoMin = guarda.getInt("descanso2", -1);
  avisosCam = guarda.getBool("avisos", true);
  ledcSetup(0, 5000, 8);  // luz da tela regulavel
  ledcAttachPin(TFT_BL, 0);
  ledcWrite(0, brilho * 256 / 100);

  pinMode(T_CS, OUTPUT);
  digitalWrite(T_CS, HIGH);
  pinMode(T_IRQ, INPUT);
  toqueSPI.begin(T_CLK, T_MISO, T_MOSI, T_CS);

  TJpgDec.setSwapBytes(false);
  TJpgDec.setCallback(jpegParaCapa);

  tft.initDMA();
  buf1 = (lv_color_t *)heap_caps_malloc(LARGURA * FAIXA * sizeof(lv_color_t), MALLOC_CAP_DMA | MALLOC_CAP_8BIT);
  buf2 = (lv_color_t *)heap_caps_malloc(LARGURA * FAIXA * sizeof(lv_color_t), MALLOC_CAP_DMA | MALLOC_CAP_8BIT);
  capaPx = (uint16_t *)malloc(CAPA_BYTES);
  memset(capaPx, 0, CAPA_BYTES);

  lv_init();
  lv_disp_draw_buf_init(&drawBuf, buf1, buf2, LARGURA * FAIXA);
  static lv_disp_drv_t disp;
  lv_disp_drv_init(&disp);
  disp.hor_res = LARGURA;
  disp.ver_res = ALTURA;
  disp.flush_cb = flushTela;
  disp.draw_buf = &drawBuf;
#ifdef TELINHA_TESTE  // quanto demora desenhar um quadro grande
  disp.monitor_cb = [](lv_disp_drv_t *, uint32_t ms, uint32_t px) {
    if (tqEm && !printando) {
      tqFim = millis() - tqEm;
      if (!tqPrim) tqPrim = tqFim;
      tqN++, tqMs += ms, tqPx += px;
    }
    if (px < 20000 || printando) return;
    quadros++;
    quadrosMs += ms;
    quadroMax = max(quadroMax, ms);
  };
#endif
  lv_disp_drv_register(&disp);
  static lv_indev_drv_t indev;
  lv_indev_drv_init(&indev);
  indev.type = LV_INDEV_TYPE_POINTER;
  indev.read_cb = lerIndev;
  indev.long_press_time = 500;
  indev.scroll_limit = 16;  // toque resistivo treme: so vira arrasto com movimento maior
  lv_indev_drv_register(&indev);

  papelInicia();
  leTema(guarda.getString("tema", ""), false);
  temaNovo = false;
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("caixinha-telinha");
  WiFi.setAutoReconnect(true);
  // casa com mais de um ponto de Wi-Fi: procura todos e liga no mais forte (o padrao e o primeiro que aparecer,
  // que podia ser o do outro lado da casa: o sinal caia de -41 para -70 e a rede morria)
  WiFi.setScanMethod(WIFI_ALL_CHANNEL_SCAN);
  WiFi.setSortMethod(WIFI_CONNECT_AP_BY_SIGNAL);
  WiFi.begin(WIFI_SSID, WIFI_SENHA);
  WiFi.setSleep(false);  // sem economia de energia no Wi-Fi: o radio "cochilando" perdia pacotes (OTA caia, ping falhava)
  configTzTime(FUSO, "a.st1.ntp.br", "pool.ntp.org");

  criaInterface();
  tiqueRelogio(nullptr);

  mqtt.setServer(MQTT_HOST, MQTT_PORTA);
  mqtt.setBufferSize(16 * 1024);  // capa (JPEG ~10 KB) e configs do Discovery
  mqtt.setKeepAlive(15);     // sem resposta por 30 s: liga de novo
  mqtt.setSocketTimeout(4);  // um pouco mais que Linha::PARADA_MS
  mqtt.setCallback(aoMensagem);

  lv_timer_create(tiqueRelogio, 1000, nullptr);
  casaInicia();

  // atualizacao pelo Wi-Fi: pio run -t upload --upload-port caixinha-telinha.local (ou o IP)
  ArduinoOTA.setHostname("caixinha-telinha");
  ArduinoOTA.setPassword(OTA_SENHA);
  ArduinoOTA.setMdnsEnabled(false);  // sem mDNS: atualizacao pelo IP; o mDNS gastava memoria e travou sem ela
  ArduinoOTA.onStart([]() {  // durante a atualizacao a placa so cuida dela (Casa, MQTT e tela pausados)
    atualizando = true;
    mqtt.disconnect();
    tft.dmaWait();
    tft.fillScreen(TFT_BLACK);
    tft.setTextColor(TFT_WHITE);
    tft.drawCentreString("Atualizando...", LARGURA / 2, ALTURA / 2 - 8, 2);
  });
  ArduinoOTA.onError([](ota_error_t e) {  // falhou no meio: reinicia e volta ao normal (em vez de ficar parada)
    Serial.printf("[ota] erro %u, reiniciando\n", e);
    delay(500);
    ESP.restart();
  });
  ArduinoOTA.onProgress([](unsigned, unsigned) { feedLoopWDT(); });
  ArduinoOTA.begin();
  vigiaTrava();
}

// ---- a placa nunca fica parada esperando a tomada
RTC_NOINIT_ATTR static char ondeTravou[40];
RTC_NOINIT_ATTR static uint32_t travaMarca;
extern "C" void travou(const char *arquivo, int linha) {
  const char *n = strrchr(arquivo, '/');
  snprintf(ondeTravou, sizeof(ondeTravou), "%.24s:%d %u", n ? n + 1 : arquivo, linha, (unsigned)ESP.getMaxAllocHeap());
  travaMarca = 0x7E117A;
  Serial.printf("[trava] %s\n", ondeTravou);
  ESP.restart();
}
static void vigiaTrava() {  // o laco principal parado por 40 s: reinicia
  esp_task_wdt_init(40, true);
  enableLoopWDT();
}
static const char *ultimaTrava() { return travaMarca == 0x7E117A ? ondeTravou : ""; }

void loop() {
  ArduinoOTA.handle();
  if (atualizando) return;
  vigiaWifi();
  conectaMqtt();
  linhaMqtt.vez();
  mqtt.loop();
  casaLoop();
  uiLoop();
  lv_timer_handler();
  delay(5);
}

void musicaPede(const char *metodo) { publica("midia/set", metodo); }
void musicaConta(bool aberta) { daqui("musica", aberta ? "true" : "false"); }
void musicaContaCena(int cena) { daqui("cena", String(cena)); }
void ytPublica(const char *sub, const String &valor) { publica(sub, valor); }
