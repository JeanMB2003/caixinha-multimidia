// Painel "Casa" da telinha: as luzes do Tuya Local em duas colunas, busca com teclado e a pagina da lampada.
// Quem fala com elas e a caixinha (casa_pc.py). A conversa roda numa tarefa propria (nucleo 0), para a tela nao travar.

#include "casa.h"

#include <Arduino.h>
#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>

#include <algorithm>
#include <vector>

#include "config.h"
#include "icones_mdi.h"
#include "icones_tela.h"
#include "papel.h"

LV_FONT_DECLARE(fonte_11);
LV_FONT_DECLARE(fonte_14);
LV_FONT_DECLARE(fonte_18);
LV_FONT_DECLARE(icones_mdi);
LV_FONT_DECLARE(icones_tela);

#ifndef CASA_URL
#define CASA_URL ""
#define CASA_CHAVE ""
#endif

extern volatile bool atualizando;  // main.cpp
static constexpr int POR_PAGINA = 6, MAX_BOTOES = 24;
// cores do tema da caixinha (mudam com o papel de parede): as telas sao refeitas quando elas mudam
#define BRANCO lv_color_hex(0xFFFFFF)
#define FORTE T.s
#define ACESO T.a
#define TEXTO_ACESO T.f

// ------------------------------------------------------------------ dados
struct Botao {
  String eid, nome, estado;
  bool ok = false;
  bool temCor = false, temTemp = false, temBrilho = false;
  int kmin = 2700, kmax = 6500, k = 4000, brilho = 100;
  float h = 30, s = 60;
  bool modoCor = true;
  int32_t rgb = -1;  // cor da lampada acesa (modo colorido)
};
struct Ent {
  String eid, nome, estado;
};
struct Cmd {
  char svc[40];
  char corpo[200];
};

static SemaphoreHandle_t trava;
static QueueHandle_t fila;
static std::vector<String> ids;    // botoes salvos, em ordem
static std::vector<String> nomes;  // nome curto de cada botao ("" = ainda nao buscado)
static Botao botoes[MAX_BOTOES];
static std::vector<Ent> lista;  // todas as entidades (para a busca)
static volatile bool aberta = false;
static volatile bool pedeReconexao = false;  // botao Reconectar: a tarefa da Casa le isto
static volatile bool sujo = false, listaPronta = false, listaFalhou = false, pedeLista = false, refrescaJa = false;
static volatile uint32_t ignorarAte[MAX_BOTOES];  // depois de um toque, nao desfaz o estado otimista
static volatile bool semContato = false, avisoNovo = false;  // a caixinha nao responde; ha um recado curto para mostrar
static String aviso;        // "Cozinha não respondeu": some sozinho
static uint32_t avisoAte = 0;
static Preferences prefs;

// ------------------------------------------------------------------ utilidades (portadas do app Casa)
static String semAcento(const String &s) {
  String o;
  o.reserve(s.length());
  for (size_t i = 0; i < s.length(); i++) {
    uint8_t c = s[i];
    if (c == 0xC3 && i + 1 < s.length()) {
      uint8_t d = (uint8_t)s[++i] | 0x20;  // minuscula
      const char *m = "aaaaaaaceeeeiiiidnooooo/ouuuuyty";  // 0xE0..0xFF
      o += (d >= 0xE0) ? m[d - 0xE0] : '?';
    } else {
      o += (char)tolower(c);
    }
  }
  return o;
}

static int buscaPontua(const String &texto, const String &nome, const String &eid) {
  String q = semAcento(texto);
  q.trim();
  if (!q.length()) return 1;
  String n = semAcento(nome), e = semAcento(eid);
  std::vector<String> pal;
  String atual;
  for (size_t i = 0; i <= n.length(); i++) {
    char c = i < n.length() ? n[i] : ' ';
    if (c == ' ' || c == '_' || c == '-') {
      if (atual.length()) pal.push_back(atual);
      atual = "";
    } else {
      atual += c;
    }
  }
  String iniciais;
  for (auto &p : pal) iniciais += p[0];
  String qs = q;
  qs.replace(" ", "");
  if (n.startsWith(q)) return 100;
  for (auto &p : pal)
    if (p.startsWith(q)) return 80;
  if (iniciais.startsWith(qs)) return 70;
  bool todas = true;
  int ini = 0;
  while (ini <= (int)q.length()) {
    int fim = q.indexOf(' ', ini);
    if (fim < 0) fim = q.length();
    String t = q.substring(ini, fim);
    if (t.length()) {
      bool achou = false;
      for (auto &p : pal)
        if (p.startsWith(t)) achou = true;
      if (!achou) todas = false;
    }
    ini = fim + 1;
  }
  if (todas) return 60;
  if (n.indexOf(q) >= 0) return 50;
  if (e.indexOf(q) >= 0) return 30;
  return 0;
}

static const char *icone(const char *nome) {
  for (int i = 0; i < ICONES_MDI_N; i++)
    if (!strcmp(ICONES_MDI[i].nome, nome)) return ICONES_MDI[i].utf8;
  return nullptr;
}

static String dominio(const String &eid) { return eid.substring(0, eid.indexOf('.')); }

static const char *iconeDe(const Botao &b) {
  return icone(dominio(b.eid) != "light" ? "power" : b.estado == "on" ? "lightbulb" : "lightbulb-outline");
}

static String textoEstado(const Botao &b) {
  if (!b.ok) return "…";
  bool luz = dominio(b.eid) == "light";
  if (b.estado == "on") return luz ? String("Acesa") + (b.temBrilho ? " · " + String(b.brilho) + "%" : "") : String("Ligada");
  if (b.estado == "off") return luz ? "Apagada" : "Desligada";
  return b.estado == "saiu" ? "Saiu da Casa" : "Fora do ar";
}

static lv_color_t hsvCor(float h, float s) {
  return lv_color_hsv_to_rgb((uint16_t)h % 360, (uint8_t)constrain(s, 0, 100), 100);
}

static lv_color_t kelvinCor(int kelvin) {  // mesma aproximacao do app Casa
  float t = kelvin / 100.0f, r, g, b;
  r = t <= 66 ? 255 : 329.698727446f * powf(t - 60, -0.1332047592f);
  g = t <= 66 ? 99.4708025861f * logf(t) - 161.1195681661f : 288.1221695283f * powf(t - 60, -0.0755148492f);
  b = t >= 66 ? 255 : (t <= 19 ? 0 : 138.5177312231f * logf(t - 10) - 305.0447927307f);
  return lv_color_make(constrain((int)r, 0, 255), constrain((int)g, 0, 255), constrain((int)b, 0, 255));
}

// ------------------------------------------------------------------ a Casa da caixinha (tarefa)
// Quem conhece as luzes e o Tuya Local, na caixinha. Ela atende na porta 8096 (casa_pc.py), so com a chave da telinha.
// Uma conexao so, reaproveitada (keep-alive). Abrir uma conexao nova por pedido esgotava as ~10
// conexoes do ESP32 (as fechadas ficam um tempo "ocupando a vaga"): MQTT, Casa e OTA paravam de conectar.
static WiFiClient cliCasa;
static HTTPClient httpCasa;

static int pede(const String &caminho, const String &corpo, String &resposta) {
  String url = String(CASA_URL);
  while (url.endsWith("/")) url.remove(url.length() - 1);
  httpCasa.setReuse(true);
  httpCasa.setTimeout(8000);
  resposta = "";
  if (!httpCasa.begin(cliCasa, url + caminho)) return -1;
  httpCasa.addHeader("Authorization", String("Bearer ") + CASA_CHAVE);
  httpCasa.addHeader("Content-Type", "application/json");
  int c = httpCasa.POST(corpo);
  if (c > 0) resposta = httpCasa.getString();
  httpCasa.end();  // com setReuse(true) a conexao continua aberta para o proximo pedido
  if (c <= 0) cliCasa.stop();
  return c;
}

static void leEstado(JsonObject st, Botao &b) {
  JsonObject a = st["a"];
  b.estado = st["s"] | "unknown";
  b.nome = st["n"] | b.eid.c_str();
  b.temCor = b.temTemp = b.temBrilho = false;
  for (JsonVariant m : a["supported_color_modes"].as<JsonArray>()) {
    String s = m.as<String>();
    if (s == "hs" || s == "rgb" || s == "xy" || s == "rgbw" || s == "rgbww") b.temCor = true;
    if (s == "color_temp") b.temTemp = true;
    if (s == "brightness") b.temBrilho = true;
  }
  if (b.temCor || b.temTemp) b.temBrilho = true;
  b.kmin = a["min_color_temp_kelvin"] | 2700;
  b.kmax = a["max_color_temp_kelvin"] | 6500;
  if (!a["color_temp_kelvin"].isNull()) b.k = a["color_temp_kelvin"];
  if (!a["hs_color"].isNull()) {
    b.h = a["hs_color"][0];
    b.s = a["hs_color"][1];
  }
  if (!a["brightness"].isNull()) b.brilho = max(1, (int)lround((int)a["brightness"] / 2.55));
  String modo = a["color_mode"] | "";
  b.modoCor = !(modo == "color_temp" || !b.temCor);
  b.rgb = -1;
  if (b.estado == "on" && b.temCor && b.modoCor && !a["rgb_color"].isNull())
    b.rgb = ((int)a["rgb_color"][0] << 16) | ((int)a["rgb_color"][1] << 8) | (int)a["rgb_color"][2];
  b.ok = true;
}

static void salva();
static String consulta;  // texto da busca (so letras/numeros/espaco/_-.), definido ao tocar OK

static void avisa(const String &t) {  // chamada pela tarefa: quem desenha e o casaLoop()
  xSemaphoreTake(trava, portMAX_DELAY);
  aviso = t;
  xSemaphoreGive(trava);
  avisoNovo = true;
}

// Uma falha sozinha acontece (Wi-Fi): so conta como "sem contato" na segunda seguida.
static void contato(int codigo) {
  static int falhas = 0;
  falhas = codigo == 200 ? 0 : falhas + 1;
  bool sem = codigo == 401 || falhas >= 2;
  if (sem != semContato) sujo = true;
  semContato = sem;
}

// Estado de TODOS os botoes num pedido so. A caixinha entende so esta frase (casa_pc.telinha).
static void baixaEstados(const std::vector<String> &eids) {
  String l;
  for (auto &e : eids) l += (l.length() ? "," : "") + String("'") + e + "'";
  String r;
  int c = pede("/api/template", eids.empty() ? "{\"template\":\"set q = '-'\"}" : "{\"template\":\"for e in [" + l + "]\"}", r);
  contato(c);
  if (c != 200) {
    Serial.printf("[casa] estados: erro %d\n", c);
    return;
  }
  if (eids.empty()) return;
  JsonDocument d;
  if (deserializeJson(d, r)) return;
  bool trocouNome = false;
  xSemaphoreTake(trava, portMAX_DELAY);
  for (JsonObject o : d.as<JsonArray>()) {
    String eid = o["e"] | "";
    for (size_t i = 0; i < ids.size(); i++) {
      if (ids[i] != eid || millis() < ignorarAte[i]) continue;
      Botao b = botoes[i];  // apagada, a caixinha nao conta o brilho: fica o ultimo
      leEstado(o, b);
      if (nomes.size() < ids.size()) nomes.resize(ids.size());
      if (b.nome == eid) {  // a caixinha nao conhece mais: fica o ultimo nome que tinha
        if (nomes[i].length()) b.nome = nomes[i];
        b.estado = "saiu";
      } else if (nomes[i] != b.nome) {  // o nome e um so, o do Tuya Local
        nomes[i] = b.nome;
        trocouNome = true;
      }
      botoes[i] = b;
    }
  }
  if (trocouNome) salva();
  xSemaphoreGive(trava);
  sujo = true;
}

static void baixaBusca(const String &q) {  // vem uma linha por aparelho: "id<TAB>nome<TAB>estado"
  std::vector<Ent> nova;
  String corpo;
  int c = pede("/api/template", "{\"template\":\"set q = '" + q + "'\"}", corpo);
  contato(c);
  int ini = 0;
  while (c == 200 && ini < (int)corpo.length()) {
    int fim = corpo.indexOf('\n', ini);
    if (fim < 0) fim = corpo.length();
    int a = corpo.indexOf('\t', ini), b = a < 0 ? -1 : corpo.indexOf('\t', a + 1);
    if (a > ini && b > a && b < fim) nova.push_back({corpo.substring(ini, a), corpo.substring(a + 1, b), corpo.substring(b + 1, fim)});
    ini = fim + 1;
  }
  xSemaphoreTake(trava, portMAX_DELAY);
  lista.swap(nova);
  xSemaphoreGive(trava);
  listaFalhou = c != 200;
  listaPronta = true;
}

static void servico(const char *svc, const String &corpo) {
  Cmd c;
  strlcpy(c.svc, svc, sizeof(c.svc));
  strlcpy(c.corpo, corpo.c_str(), sizeof(c.corpo));
  xQueueSend(fila, &c, 0);
}

static void tarefaCasa(void *) {
  uint32_t ultima = 0;
  for (;;) {
    Cmd c;
    if (xQueueReceive(fila, &c, pdMS_TO_TICKS(100)) == pdTRUE && WiFi.isConnected() && !atualizando) {
      String r;
      int code = pede(String("/api/services/") + c.svc, String(c.corpo), r);
      Serial.printf("[casa] %s -> %d\n", c.svc, code);
      if (code != 200) {
        JsonDocument d;
        if (code > 0) deserializeJson(d, r);
        String motivo = d["erro"] | "";  // "Cozinha: não respondeu"
        avisa(motivo.length() ? motivo : code == 409 ? "Não respondeu" : code == 400 ? "Não dá para fazer isso" : "A caixinha não respondeu");
        for (auto &x : ignorarAte) x = 0;  // volta ja ao que esta valendo
      }
      ultima = millis() - 2700;  // o estado real, logo em seguida
      continue;
    }
    if (atualizando) {  // OTA em andamento: o Wi-Fi fica so para ela
      cliCasa.stop();
      vTaskDelay(pdMS_TO_TICKS(500));
      continue;
    }
    if (pedeReconexao) {
      pedeReconexao = false;
      cliCasa.stop();
    }
    if (!WiFi.isConnected() || !strlen(CASA_URL)) continue;
    if (ESP.getFreeHeap() < 30000) {  // pouca memoria: espera (o Wi-Fi/lwIP precisa de folga)
      Serial.printf("[casa] pouca memoria (%u), esperando\n", (unsigned)ESP.getFreeHeap());
      vTaskDelay(pdMS_TO_TICKS(1000));
      continue;
    }
    if (pedeLista) {
      pedeLista = false;
      xSemaphoreTake(trava, portMAX_DELAY);
      String q = consulta;
      xSemaphoreGive(trava);
      baixaBusca(q);
    }
    uint32_t intervalo = aberta ? 3500 : 60000;
    if (refrescaJa || millis() - ultima > intervalo) {
      refrescaJa = false;
      ultima = millis();
      xSemaphoreTake(trava, portMAX_DELAY);
      std::vector<String> copia = ids;
      xSemaphoreGive(trava);
      baixaEstados(copia);
    }
  }
}

// ------------------------------------------------------------------ salvar / carregar a lista de botoes
static void salva() {  // uma linha por botao: "entity_id<TAB>nome curto"
  String s;
  for (size_t i = 0; i < ids.size(); i++)
    s += (s.length() ? "\n" : "") + ids[i] + "\t" + (i < nomes.size() ? nomes[i] : String());
  prefs.putString("botoes", s);
}

static void carrega() {
  String s = prefs.getString("botoes", "");
  ids.clear();
  nomes.clear();
  int ini = 0;
  while (ini < (int)s.length() && (int)ids.size() < MAX_BOTOES) {
    int fim = s.indexOf('\n', ini);
    if (fim < 0) fim = s.length();
    String linha = s.substring(ini, fim);
    int tab = linha.indexOf('\t');  // versoes antigas: so o entity_id
    if (linha.length()) {
      ids.push_back(tab < 0 ? linha : linha.substring(0, tab));
      nomes.push_back(tab < 0 ? String() : linha.substring(tab + 1));
    }
    ini = fim + 1;
  }
  for (size_t i = 0; i < ids.size(); i++) botoes[i].eid = ids[i], botoes[i].nome = nomes[i].length() ? nomes[i] : ids[i];
}

// ------------------------------------------------------------------ interface
static lv_obj_t *telaGrade, *grade, *btPagina, *lblSub, *cartaoSem, *lblSemPor;
static lv_obj_t *telaBusca, *taBusca, *listaRes, *teclado;
static lv_obj_t *telaLuz, *lblLuzNome, *lblLuzEst, *btLuzOnOff, *barraBri, *icoBri, *lblBri, *faixaTom, *faixaCor, *pinoTom, *pinoCor, *amostras;
static lv_obj_t *fundoConfirma, *lblConfirma, *btMenuCor;
static int renomearIdx = -1;  // >= 0: a tela do teclado esta renomeando este botao
static lv_obj_t *tiles[POR_PAGINA];
static int pagina = 0, luzIdx = -1, removerIdx = -1;
static lv_timer_t *timerEnvio;
enum Ajuste { BRILHO, TOM, COR };  // o motor aceita um ajuste por pedido
static Ajuste mexeu = BRILHO;

static lv_obj_t *rotulo(lv_obj_t *pai, const lv_font_t *f, lv_color_t cor, const char *txt) {
  lv_obj_t *l = lv_label_create(pai);
  lv_obj_set_style_text_font(l, f, 0);
  lv_obj_set_style_text_color(l, cor, 0);
  lv_label_set_text(l, txt);
  return l;
}

static lv_obj_t *tela(lv_obj_t *pai) {
  lv_obj_t *t = lv_obj_create(pai);
  lv_obj_remove_style_all(t);
  lv_obj_set_size(t, 320, 240);
  lv_obj_clear_flag(t, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_add_flag(t, LV_OBJ_FLAG_CLICKABLE);  // nao deixa o toque passar para a tela de baixo
  lv_obj_set_style_bg_opa(t, LV_OPA_COVER, 0);
  lv_obj_set_style_bg_color(t, T.f, 0);
  lv_obj_add_flag(t, LV_OBJ_FLAG_HIDDEN);
  return t;
}

static lv_obj_t *pilula(lv_obj_t *pai, const char *txt, lv_color_t fundo, lv_opa_t opa, lv_color_t cor_txt,
                        lv_event_cb_t cb, void *ud = nullptr) {
  lv_obj_t *b = lv_btn_create(pai);
  lv_obj_set_height(b, 24);
  lv_obj_set_style_radius(b, 12, 0);
  lv_obj_set_style_bg_color(b, fundo, 0);
  lv_obj_set_style_bg_opa(b, opa, 0);
  lv_obj_set_style_shadow_width(b, 0, 0);
  lv_obj_set_style_pad_hor(b, 10, 0);
  lv_obj_set_style_pad_ver(b, 0, 0);
  lv_obj_t *l = rotulo(b, &fonte_11, cor_txt, txt);
  lv_obj_center(l);
  lv_obj_add_event_cb(b, cb, LV_EVENT_CLICKED, ud);
  return b;
}

static lv_obj_t *umaLinha(lv_obj_t *l, int larg) {  // corta com "..." em vez de quebrar
  lv_obj_set_size(l, larg, lv_obj_get_style_text_font(l, 0)->line_height);
  lv_label_set_long_mode(l, LV_LABEL_LONG_DOT);
  return l;
}

static void poe(lv_obj_t *l, const char *txt) {  // so redesenha se mudou
  if (strcmp(lv_label_get_text(l), txt)) lv_label_set_text(l, txt);
}

static void mostraSe(lv_obj_t *o, bool sim) {
  if (sim == lv_obj_has_flag(o, LV_OBJ_FLAG_HIDDEN)) (sim ? lv_obj_clear_flag : lv_obj_add_flag)(o, LV_OBJ_FLAG_HIDDEN);
}

static void vidro(lv_obj_t *o) {  // cartao com o fio claro na borda, como os da caixinha
  lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
  lv_obj_set_style_border_width(o, 1, 0);
  lv_obj_set_style_border_color(o, BRANCO, 0);
  lv_obj_set_style_border_opa(o, 34, 0);
}

static lv_obj_t *titulos(lv_obj_t *h, const char *nome, lv_obj_t **sub) {  // nome da pagina e, embaixo, como ela esta
  lv_obj_t *c = lv_obj_create(h);
  lv_obj_remove_style_all(c);
  lv_obj_set_height(c, 36);
  lv_obj_set_flex_grow(c, 1);
  lv_obj_clear_flag(c, LV_OBJ_FLAG_SCROLLABLE | LV_OBJ_FLAG_CLICKABLE);
  lv_obj_t *n = umaLinha(rotulo(c, &fonte_18, BRANCO, nome), LV_PCT(100));
  lv_obj_set_pos(n, 0, 0);
  *sub = umaLinha(rotulo(c, &fonte_11, T.t, ""), LV_PCT(100));
  lv_obj_set_pos(*sub, 0, 22);
  return n;
}

static lv_obj_t *botaoVoltar(lv_obj_t *pai, lv_event_cb_t cb) {
  lv_obj_t *b = pilula(pai, IC_VOLTAR, T.c, LV_OPA_COVER, BRANCO, cb);
  lv_obj_set_size(b, 32, 32);
  lv_obj_set_style_pad_hor(b, 0, 0);
  lv_obj_set_style_radius(b, 16, 0);
  lv_obj_set_ext_click_area(b, 8);  // o toque resistivo e impreciso
  lv_obj_set_style_text_font(lv_obj_get_child(b, 0), &icones_tela, 0);
  return b;
}

static lv_obj_t *cabecalho(lv_obj_t *t, lv_event_cb_t voltar) {
  lv_obj_t *h = lv_obj_create(t);
  lv_obj_remove_style_all(h);
  lv_obj_set_size(h, 320, 40);
  lv_obj_set_style_pad_hor(h, 8, 0);
  lv_obj_set_flex_flow(h, LV_FLEX_FLOW_ROW);
  lv_obj_set_flex_align(h, LV_FLEX_ALIGN_START, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
  lv_obj_set_style_pad_column(h, 8, 0);
  lv_obj_clear_flag(h, LV_OBJ_FLAG_SCROLLABLE);
  botaoVoltar(h, voltar);
  return h;
}

static void mostra(lv_obj_t *t) {
  for (lv_obj_t *x : {telaGrade, telaBusca, telaLuz})
    if (x != t) lv_obj_add_flag(x, LV_OBJ_FLAG_HIDDEN);
  if (t) {
    lv_obj_clear_flag(t, LV_OBJ_FLAG_HIDDEN);
    lv_obj_move_foreground(t);
    if (t == telaGrade) uiBarraNaFrente();  // na Casa a barra de baixo continua
  }
}

// ---- grade
static void desenhaGrade();

static void tocaBotao(int i) {
  xSemaphoreTake(trava, portMAX_DELAY);
  Botao &b = botoes[i];
  bool pode = b.estado == "on" || b.estado == "off";
  String corpo = "{\"entity_id\":\"" + b.eid + "\"}";
  if (pode) {
    b.estado = b.estado == "on" ? "off" : "on";  // resposta imediata; o estado real chega logo depois
    b.rgb = -1;
    ignorarAte[i] = millis() + 1500;
  }
  xSemaphoreGive(trava);
  if (!pode) return;
  servico("homeassistant/toggle", corpo);
  desenhaGrade();
}

static void abreLuz(int i);
static void abreRenomear(int i);
static void abreBusca();

static void eventoTile(lv_event_t *e) {
  int slot = (int)(intptr_t)lv_event_get_user_data(e);
  int i = pagina * POR_PAGINA + slot;
  lv_event_code_t c = lv_event_get_code(e);
  if (i >= (int)ids.size()) {
    if (c == LV_EVENT_SHORT_CLICKED && (int)ids.size() < MAX_BOTOES) abreBusca();
    return;
  }
  if (c == LV_EVENT_SHORT_CLICKED) {
    tocaBotao(i);
  } else if (c == LV_EVENT_LONG_PRESSED) {  // segurar: menu (Cor e brilho / Renomear / Remover)
    xSemaphoreTake(trava, portMAX_DELAY);
    bool luz = dominio(ids[i]) == "light" && botoes[i].temBrilho;
    String nome = botoes[i].nome;
    xSemaphoreGive(trava);
    removerIdx = i;
    lv_label_set_text(lblConfirma, nome.c_str());
    (luz ? lv_obj_clear_flag : lv_obj_add_flag)(btMenuCor, LV_OBJ_FLAG_HIDDEN);
    lv_obj_clear_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN);
    lv_obj_move_foreground(fundoConfirma);
  }
}

static int paginasCasa() { return max(1, min(MAX_BOTOES / POR_PAGINA, ((int)ids.size() + POR_PAGINA) / POR_PAGINA)); }

static void desenhaGrade() {
  int n = ids.size(), paginas = paginasCasa(), acesas = 0;
  pagina = min(pagina, paginas - 1);
  mostraSe(btPagina, paginas > 1 && !semContato);
  lv_label_set_text_fmt(lv_obj_get_child(btPagina, 0), "%d de %d", pagina + 1, paginas);
  mostraSe(cartaoSem, semContato);
  mostraSe(grade, !semContato);
  xSemaphoreTake(trava, portMAX_DELAY);
  for (int i = 0; i < n; i++) acesas += botoes[i].ok && botoes[i].estado == "on";
  for (int s = 0; s < POR_PAGINA; s++) {
    lv_obj_t *t = tiles[s];
    lv_obj_t *ic = lv_obj_get_child(t, 0), *nm = lv_obj_get_child(t, 1), *st = lv_obj_get_child(t, 2);
    int i = pagina * POR_PAGINA + s;
    mostraSe(t, i <= n && i < MAX_BOTOES);  // so um "Adicionar", logo depois do ultimo
    if (i > n) continue;
    bool mais = i == n, on = !mais && botoes[i].estado == "on", fora = !mais && botoes[i].ok && !on && botoes[i].estado != "off";
    lv_color_t txt = on ? TEXTO_ACESO : fora ? lv_color_mix(T.t, T.c, 150) : BRANCO;
    lv_obj_set_style_bg_color(t, on ? ACESO : T.c, 0);
    poe(ic, mais ? icone("plus") : iconeDe(botoes[i]));
    poe(nm, mais ? "Adicionar" : botoes[i].nome.c_str());
    if (!mais) poe(st, textoEstado(botoes[i]).c_str());
    mostraSe(st, !mais);
    lv_obj_set_y(nm, mais ? 13 : 5);
    for (lv_obj_t *x : {ic, nm, st}) lv_obj_set_style_text_color(x, txt, 0);
    lv_obj_set_style_text_color(st, on ? TEXTO_ACESO : fora ? txt : T.t, 0);
  }
  if (millis() < avisoAte) poe(lblSub, aviso.c_str());
  else if (semContato) poe(lblSub, "Sem contato");
  else poe(lblSub, !n ? "Nenhuma luz aqui ainda" : !acesas ? "Tudo apagado" : acesas == 1 ? "1 acesa" : (String(acesas) + " acesas").c_str());
  xSemaphoreGive(trava);
}

static void criaGrade(lv_obj_t *pai) {
  telaGrade = tela(pai);
  lv_obj_t *h = cabecalho(telaGrade, [](lv_event_t *) { mostra(nullptr); });
  titulos(h, "Casa", &lblSub);
  btPagina = pilula(h, "", T.c, LV_OPA_COVER, BRANCO, [](lv_event_t *) {  // arrastar tambem troca
    pagina = (pagina + 1) % paginasCasa();
    desenhaGrade();
  });
  lv_obj_set_height(btPagina, 32);
  lv_obj_set_style_radius(btPagina, 16, 0);
  lv_obj_set_ext_click_area(btPagina, 4);
  lv_obj_t *cam = pilula(h, IC_CAMERA, T.c, LV_OPA_COVER, BRANCO, [](lv_event_t *) { uiCamera(); });
  lv_obj_set_size(cam, 32, 32);
  lv_obj_set_style_pad_hor(cam, 0, 0);
  lv_obj_set_style_radius(cam, 16, 0);
  lv_obj_set_style_text_font(lv_obj_get_child(cam, 0), &icones_tela, 0);

  grade = lv_obj_create(telaGrade);
  lv_obj_remove_style_all(grade);
  lv_obj_set_pos(grade, 8, 42);
  lv_obj_set_size(grade, 304, 148);
  lv_obj_clear_flag(grade, LV_OBJ_FLAG_SCROLLABLE);
  static lv_coord_t col[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_TEMPLATE_LAST};
  static lv_coord_t lin[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_TEMPLATE_LAST};
  lv_obj_set_grid_dsc_array(grade, col, lin);
  lv_obj_set_style_pad_row(grade, 6, 0);
  lv_obj_set_style_pad_column(grade, 6, 0);
  lv_obj_add_event_cb(
      grade,
      [](lv_event_t *) {
        lv_dir_t d = lv_indev_get_gesture_dir(lv_indev_get_act());
        if (d == LV_DIR_LEFT && pagina < paginasCasa() - 1) pagina++;
        else if (d == LV_DIR_RIGHT && pagina > 0) pagina--;
        else return;
        desenhaGrade();
      },
      LV_EVENT_GESTURE, nullptr);
  for (int s = 0; s < POR_PAGINA; s++) {
    lv_obj_t *t = lv_obj_create(grade);
    lv_obj_remove_style_all(t);
    lv_obj_set_grid_cell(t, LV_GRID_ALIGN_STRETCH, s % 2, 1, LV_GRID_ALIGN_STRETCH, s / 2, 1);
    lv_obj_set_style_radius(t, 15, 0);
    vidro(t);
    lv_obj_set_style_bg_color(t, T.c, 0);
    lv_obj_set_style_bg_opa(t, 200, LV_STATE_PRESSED);
    lv_obj_add_flag(t, LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_GESTURE_BUBBLE);
    lv_obj_clear_flag(t, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_t *ic = rotulo(t, &icones_mdi, BRANCO, "");
    lv_obj_align(ic, LV_ALIGN_LEFT_MID, 8, 0);
    lv_obj_set_pos(umaLinha(rotulo(t, &fonte_14, BRANCO, ""), 106), 39, 5);
    lv_obj_set_pos(umaLinha(rotulo(t, &fonte_11, T.t, ""), 106), 39, 25);
    lv_obj_add_event_cb(t, eventoTile, LV_EVENT_SHORT_CLICKED, (void *)(intptr_t)s);
    lv_obj_add_event_cb(t, eventoTile, LV_EVENT_LONG_PRESSED, (void *)(intptr_t)s);
    tiles[s] = t;
  }

  cartaoSem = lv_obj_create(telaGrade);
  lv_obj_remove_style_all(cartaoSem);
  lv_obj_set_pos(cartaoSem, 8, 42);
  lv_obj_set_size(cartaoSem, 304, 148);
  lv_obj_clear_flag(cartaoSem, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_t *bola = lv_obj_create(cartaoSem);
  lv_obj_remove_style_all(bola);
  lv_obj_set_size(bola, 48, 48);
  lv_obj_set_style_radius(bola, 24, 0);
  lv_obj_set_style_bg_color(bola, lv_color_hex(0xB5443C), 0);
  lv_obj_set_style_bg_opa(bola, LV_OPA_COVER, 0);
  lv_obj_align(bola, LV_ALIGN_TOP_MID, 0, 16);
  lv_obj_center(rotulo(bola, &icones_tela, BRANCO, IC_SEM_CONTATO));
  lv_obj_align(rotulo(cartaoSem, &fonte_18, BRANCO, "A caixinha não respondeu"), LV_ALIGN_TOP_MID, 0, 74);
  lblSemPor = rotulo(cartaoSem, &fonte_14, T.t, "Tentando de novo sozinha…");
  lv_obj_align(lblSemPor, LV_ALIGN_TOP_MID, 0, 102);

  // menu ao segurar um botao: Cor e brilho (lampadas) / Renomear / Remover; tocar fora fecha
  fundoConfirma = lv_obj_create(pai);  // fora da grade: cobre tambem a barra de baixo
  lv_obj_remove_style_all(fundoConfirma);
  lv_obj_set_size(fundoConfirma, 320, 240);
  lv_obj_set_style_bg_color(fundoConfirma, lv_color_hex(0), 0);
  lv_obj_set_style_bg_opa(fundoConfirma, 150, 0);
  lv_obj_add_flag(fundoConfirma, LV_OBJ_FLAG_CLICKABLE);
  lv_obj_add_event_cb(
      fundoConfirma,
      [](lv_event_t *e) {
        if (lv_event_get_target(e) == fundoConfirma) lv_obj_add_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN);
      },
      LV_EVENT_CLICKED, nullptr);
  lv_obj_t *c = lv_obj_create(fundoConfirma);
  lv_obj_remove_style_all(c);
  lv_obj_set_size(c, 260, LV_SIZE_CONTENT);
  lv_obj_center(c);
  lv_obj_set_style_bg_color(c, T.f, 0);
  vidro(c);
  lv_obj_set_style_radius(c, 22, 0);
  lv_obj_set_style_pad_all(c, 10, 0);
  lv_obj_set_style_pad_row(c, 6, 0);
  lv_obj_set_flex_flow(c, LV_FLEX_FLOW_COLUMN);
  lv_obj_clear_flag(c, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_t *topo = lv_obj_create(c);
  lv_obj_remove_style_all(topo);
  lv_obj_set_size(topo, LV_PCT(100), 32);
  lv_obj_clear_flag(topo, LV_OBJ_FLAG_SCROLLABLE | LV_OBJ_FLAG_CLICKABLE);
  lblConfirma = umaLinha(rotulo(topo, &fonte_18, BRANCO, ""), 192);
  lv_obj_align(lblConfirma, LV_ALIGN_LEFT_MID, 6, 0);
  lv_obj_t *x = pilula(topo, IC_FECHAR, T.c, LV_OPA_COVER, BRANCO, [](lv_event_t *) { lv_obj_add_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN); });
  lv_obj_set_size(x, 32, 32);
  lv_obj_set_style_pad_hor(x, 0, 0);
  lv_obj_set_style_radius(x, 16, 0);
  lv_obj_set_style_text_font(lv_obj_get_child(x, 0), &icones_tela, 0);
  lv_obj_align(x, LV_ALIGN_RIGHT_MID, 0, 0);
  auto opcao = [c](const char *ic, const char *txt, bool forte, lv_event_cb_t cb) {
    lv_obj_t *b = pilula(c, ic, forte ? ACESO : T.c, LV_OPA_COVER, forte ? TEXTO_ACESO : BRANCO, cb);
    lv_obj_set_size(b, LV_PCT(100), 38);
    lv_obj_set_style_radius(b, 19, 0);
    lv_obj_set_style_text_font(lv_obj_get_child(b, 0), &icones_tela, 0);
    lv_obj_align(lv_obj_get_child(b, 0), LV_ALIGN_LEFT_MID, 3, 0);
    lv_obj_align(rotulo(b, &fonte_14, forte ? TEXTO_ACESO : BRANCO, txt), LV_ALIGN_LEFT_MID, 34, 0);
    return b;
  };
  btMenuCor = opcao(IC_PALETA, "Cor e brilho", true, [](lv_event_t *) {
    lv_obj_add_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN);
    if (removerIdx >= 0) abreLuz(removerIdx);
  });
  opcao(IC_EDITAR, "Trocar o nome", false, [](lv_event_t *) {
    lv_obj_add_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN);
    if (removerIdx >= 0) abreRenomear(removerIdx);
  });
  opcao(IC_TIRAR, "Tirar daqui", false, [](lv_event_t *) {
    xSemaphoreTake(trava, portMAX_DELAY);
    if (removerIdx >= 0 && removerIdx < (int)ids.size()) {
      ids.erase(ids.begin() + removerIdx);
      if (removerIdx < (int)nomes.size()) nomes.erase(nomes.begin() + removerIdx);
      for (int i = removerIdx; i < MAX_BOTOES - 1; i++) botoes[i] = botoes[i + 1];
      botoes[MAX_BOTOES - 1] = Botao();
      salva();
    }
    xSemaphoreGive(trava);
    removerIdx = -1;
    lv_obj_add_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN);
    desenhaGrade();
  });
  lv_obj_add_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN);
}

// ---- busca (adicionar botao)
static const char *MAPA_LETRAS[] = {"Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "\n",
                                    "A", "S", "D", "F", "G", "H", "J", "K", "L", LV_SYMBOL_BACKSPACE, "\n",
                                    "Z", "X", "C", "V", "B", "N", "M", "Ç", "-", ".", "\n",
                                    "123", "espaço", "Limpar", "OK", ""};
static const char *MAPA_NUMEROS[] = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "\n",
                                     "_", "/", ":", "(", ")", "#", "@", "+", "=", LV_SYMBOL_BACKSPACE, "\n",
                                     "%", "°", "!", "?", ",", "'", "&", "*", "<", ">", "\n",
                                     "ABC", "espaço", "Limpar", "OK", ""};
static bool numeros = false;

static void mostraTeclado(bool sim) {
  if (sim) {
    lv_obj_clear_flag(teclado, LV_OBJ_FLAG_HIDDEN);
    lv_obj_set_height(listaRes, 240 - 42 - 164 - 2);
  } else {
    lv_obj_add_flag(teclado, LV_OBJ_FLAG_HIDDEN);
    lv_obj_set_height(listaRes, 240 - 42 - 6);
  }
}

static void ajustaMapa() {
  lv_btnmatrix_set_map(teclado, numeros ? MAPA_NUMEROS : MAPA_LETRAS);
  // ultima linha (indices 30..33): 123 | espaco | Limpar | OK  -> "Limpar" precisa de 3 partes na fonte 18
  lv_btnmatrix_set_btn_width(teclado, 30, 2);
  lv_btnmatrix_set_btn_width(teclado, 31, 4);
  lv_btnmatrix_set_btn_width(teclado, 32, 3);
  lv_btnmatrix_set_btn_width(teclado, 33, 2);
  lv_btnmatrix_set_btn_ctrl(teclado, 33, LV_BTNMATRIX_CTRL_CHECKED);
  lv_btnmatrix_set_btn_ctrl_all(teclado, LV_BTNMATRIX_CTRL_NO_REPEAT);  // segurar nao repete a letra
}

static bool modoYt = false;  // a tela do teclado esta buscando no YT Music
static String ytErro;
static void refazResultadosYt();

static void refazResultados() {
  if (modoYt) {
    refazResultadosYt();
    return;
  }
  lv_obj_clean(listaRes);
  if (!listaPronta) {
    rotulo(listaRes, &fonte_14, BRANCO, "Buscando…");
    return;
  }
  if (listaFalhou) {
    rotulo(listaRes, &fonte_14, lv_color_hex(0xFFB4A8), "A caixinha não respondeu.");
    return;
  }
  String q = lv_textarea_get_text(taBusca);
  struct Par {
    int pts;
    int idx;
  };
  std::vector<Par> res;
  xSemaphoreTake(trava, portMAX_DELAY);
  for (size_t i = 0; i < lista.size(); i++) {
    int p = buscaPontua(q, lista[i].nome, lista[i].eid);
    if (std::find(ids.begin(), ids.end(), lista[i].eid) != ids.end()) continue;  // ja esta na Casa
    if (p > 0) res.push_back({p, (int)i});
  }
  std::stable_sort(res.begin(), res.end(), [](const Par &a, const Par &b) { return a.pts > b.pts; });
  int total = res.size();
  for (int k = 0; k < (int)res.size() && k < 14; k++) {
    Ent &x = lista[res[k].idx];
    lv_obj_t *b = lv_btn_create(listaRes);
    lv_obj_set_size(b, LV_PCT(100), 34);
    lv_obj_set_style_radius(b, 9, 0);
    lv_obj_set_style_shadow_width(b, 0, 0);
    lv_obj_set_style_bg_color(b, k == 0 && q.length() ? FORTE : BRANCO, 0);
    lv_obj_set_style_bg_opa(b, k == 0 && q.length() ? LV_OPA_COVER : 23, 0);
    lv_obj_set_style_pad_hor(b, 8, 0);
    lv_obj_set_style_pad_ver(b, 0, 0);
    Botao tmp;
    tmp.eid = x.eid;
    tmp.estado = x.estado;
    lv_obj_t *ic = rotulo(b, &icones_mdi, BRANCO, iconeDe(tmp));
    lv_obj_align(ic, LV_ALIGN_LEFT_MID, 0, 0);
    lv_obj_t *n = rotulo(b, &fonte_11, BRANCO, x.nome.c_str());
    lv_obj_set_width(n, 250);
    lv_label_set_long_mode(n, LV_LABEL_LONG_DOT);
    lv_obj_align(n, LV_ALIGN_TOP_LEFT, 30, 3);
    tmp.ok = true;
    lv_obj_t *s = rotulo(b, &fonte_11, T.t, textoEstado(tmp).c_str());
    lv_obj_set_width(s, 250);
    lv_label_set_long_mode(s, LV_LABEL_LONG_DOT);
    lv_obj_align(s, LV_ALIGN_BOTTOM_LEFT, 30, -3);
    String *guardado = new String(x.eid + "\t" + x.nome);  // liberado no LV_EVENT_DELETE
    lv_obj_add_event_cb(
        b,
        [](lv_event_t *e) {
          String *dado = (String *)lv_event_get_user_data(e);
          int tab = dado->indexOf('\t');
          String eid = dado->substring(0, tab), nome = dado->substring(tab + 1);
          xSemaphoreTake(trava, portMAX_DELAY);
          if ((int)ids.size() < MAX_BOTOES && std::find(ids.begin(), ids.end(), eid) == ids.end()) {
            ids.push_back(eid);
            nomes.resize(ids.size() - 1);
            nomes.push_back(nome);
            int i = ids.size() - 1;
            botoes[i] = Botao();
            botoes[i].eid = eid;
            botoes[i].nome = nome;
            salva();
            pagina = i / POR_PAGINA;
          }
          xSemaphoreGive(trava);
          refrescaJa = true;
          desenhaGrade();
          mostra(telaGrade);
        },
        LV_EVENT_CLICKED, guardado);
    lv_obj_add_event_cb(
        b, [](lv_event_t *e) { delete (String *)lv_event_get_user_data(e); }, LV_EVENT_DELETE, guardado);
  }
  xSemaphoreGive(trava);
  if (!total) rotulo(listaRes, &fonte_14, BRANCO, q.length() ? "Nada novo com esse nome." : "Todas as luzes já estão aqui.");
  else if (total > 14) rotulo(listaRes, &fonte_11, T.t, "Há mais. Toque em cima e escreva o nome.");
}


// ---- YT Music: busca pelo teclado, a caixinha procura no app da central (MQTT) e devolve a lista
// (modoYt e ytErro declarados antes de refazResultados)

static lv_style_t *estiloLinha() {  // linhas das listas: um estilo so para todas
  static lv_style_t st;
  static bool pronto = false;
  if (!pronto) {
    lv_style_init(&st);
    lv_style_set_radius(&st, 9);
    lv_style_set_shadow_width(&st, 0);
    lv_style_set_bg_color(&st, lv_color_hex(0xFFFFFF));
    lv_style_set_bg_opa(&st, 23);
    lv_style_set_pad_hor(&st, 8);
    lv_style_set_pad_ver(&st, 0);
    pronto = true;
  }
  return &st;
}

static void refazResultadosYt() {
  lv_obj_clean(listaRes);
  if (!listaPronta) {
    rotulo(listaRes, &fonte_14, BRANCO, consulta.length() ? "Buscando no YT Music…" : "Digite a música ou artista e toque em OK.");
    return;
  }
  if (ytErro.length()) {
    rotulo(listaRes, &fonte_14, lv_color_hex(0xFFB4A8), ytErro.c_str());
    return;
  }
  if (lista.empty()) {
    rotulo(listaRes, &fonte_14, BRANCO, "Nada encontrado.");
    return;
  }
  rotulo(listaRes, &fonte_11, T.t, "Toque para tocar agora · segure para pôr na fila");
  for (size_t k = 0; k < lista.size(); k++) {
    Ent &x = lista[k];
    lv_obj_t *b = lv_btn_create(listaRes);
    lv_obj_set_size(b, LV_PCT(100), 34);
    lv_obj_add_style(b, estiloLinha(), 0);  // estilo compartilhado: gasta bem menos memoria
    lv_obj_t *ic = rotulo(b, &icones_mdi, lv_color_hex(0xFF5A5A), icone("music"));
    lv_obj_align(ic, LV_ALIGN_LEFT_MID, 0, 0);
    lv_obj_t *n = rotulo(b, &fonte_11, BRANCO, x.nome.c_str());
    lv_obj_set_width(n, 250);
    lv_label_set_long_mode(n, LV_LABEL_LONG_DOT);
    lv_obj_align(n, LV_ALIGN_TOP_LEFT, 30, 3);
    lv_obj_t *s = rotulo(b, &fonte_11, T.t, x.estado.c_str());
    lv_obj_set_width(s, 250);
    lv_label_set_long_mode(s, LV_LABEL_LONG_DOT);
    lv_obj_align(s, LV_ALIGN_BOTTOM_LEFT, 30, -3);
    String *id = new String(x.eid);  // liberado no LV_EVENT_DELETE
    lv_obj_add_event_cb(
        b,
        [](lv_event_t *e) {
          ytPublica("ytmusic/tocar", *(String *)lv_event_get_user_data(e));
          modoYt = false;
          mostra(nullptr);  // volta para o Inicio, onde a musica aparece
        },
        LV_EVENT_SHORT_CLICKED, id);
    lv_obj_add_event_cb(
        b,
        [](lv_event_t *e) {
          ytPublica("ytmusic/fila", *(String *)lv_event_get_user_data(e));
          lv_obj_t *alvo = lv_event_get_target(e);
          lv_label_set_text(lv_obj_get_child(alvo, 2), "Adicionada à fila");
          lv_obj_set_style_bg_color(alvo, FORTE, 0);
          lv_obj_set_style_bg_opa(alvo, LV_OPA_COVER, 0);
        },
        LV_EVENT_LONG_PRESSED, id);
    lv_obj_add_event_cb(b, [](lv_event_t *e) { delete (String *)lv_event_get_user_data(e); }, LV_EVENT_DELETE, id);
  }
}

void casaAbreYt() {
  modoYt = true;
  renomearIdx = -1;
  lv_textarea_set_placeholder_text(taBusca, "Música ou artista");
  lv_textarea_set_text(taBusca, "");
  numeros = false;
  ajustaMapa();
  mostraTeclado(true);
  lista.clear();
  consulta = "";
  ytErro = "";
  listaPronta = false;
  refazResultadosYt();
  mostra(telaBusca);
}

// Chega dentro do callback do MQTT: so guarda. Montar a lista ali (pilha do MQTT + JSON + 12 botoes do LVGL)
// estourava a pilha e a placa reiniciava ("panico"). A lista e montada no casaLoop().
static String ytPendente;
static bool ytChegou = false;

void casaYtResultados(const String &json) {
  if (!modoYt) return;
  ytPendente = json;
  ytChegou = true;
}

static void aplicaYtResultados() {
  String json = ytPendente;
  ytPendente = "";
  ytChegou = false;
  if (!modoYt) return;
  JsonDocument d;
  if (deserializeJson(d, json)) return;
  // a caixinha responde a todos no mesmo topico: resposta atrasada, ou da busca de outra tela, nao troca esta lista
  if (consulta != (d["q"] | "")) return;
  if (d["abrindo"] | false) {  // o app estava fechado: a resposta vem depois
    lv_obj_clean(listaRes);
    rotulo(listaRes, &fonte_14, BRANCO, "Abrindo o YT Music…");
    return;
  }
  lista.clear();
  for (JsonObject o : d["itens"].as<JsonArray>()) {
    Ent x;
    x.eid = o["id"] | "";
    x.nome = o["t"] | "";
    x.estado = o["a"] | "";
    if (x.eid.length()) lista.push_back(x);
  }
  ytErro = d["erro"] | "";
  listaPronta = true;
  if (!lv_obj_has_flag(telaBusca, LV_OBJ_FLAG_HIDDEN)) refazResultadosYt();
}

static void criaBusca(lv_obj_t *pai) {
  telaBusca = tela(pai);
  lv_obj_t *h = cabecalho(telaBusca, [](lv_event_t *) {
    renomearIdx = -1;
    if (modoYt) {
      modoYt = false;
      mostra(nullptr);  // a busca do YT Music abre do Inicio: volta para ele
    } else {
      mostra(telaGrade);
    }
  });
  taBusca = lv_textarea_create(h);
  lv_obj_set_flex_grow(taBusca, 1);
  lv_obj_set_height(taBusca, 32);
  lv_textarea_set_one_line(taBusca, true);
  lv_textarea_set_placeholder_text(taBusca, "Nome ou iniciais");
  lv_obj_set_style_text_font(taBusca, &fonte_14, 0);
  lv_obj_set_style_bg_color(taBusca, BRANCO, 0);
  lv_obj_set_style_bg_opa(taBusca, 36, 0);
  lv_obj_set_style_text_color(taBusca, BRANCO, 0);
  lv_obj_set_style_text_color(taBusca, T.t, LV_PART_TEXTAREA_PLACEHOLDER);
  lv_obj_set_style_border_width(taBusca, 0, 0);
  lv_obj_set_style_radius(taBusca, 13, 0);
  lv_obj_set_style_pad_ver(taBusca, 4, 0);
  lv_obj_set_style_pad_hor(taBusca, 10, 0);
  lv_obj_add_event_cb(taBusca, [](lv_event_t *) { mostraTeclado(true); }, LV_EVENT_CLICKED, nullptr);

  listaRes = lv_obj_create(telaBusca);
  lv_obj_remove_style_all(listaRes);
  lv_obj_set_pos(listaRes, 8, 42);
  lv_obj_set_width(listaRes, 304);
  lv_obj_set_flex_flow(listaRes, LV_FLEX_FLOW_COLUMN);
  lv_obj_set_style_pad_row(listaRes, 4, 0);
  lv_obj_set_scroll_dir(listaRes, LV_DIR_VER);
  lv_obj_clear_flag(listaRes, LV_OBJ_FLAG_SCROLL_ELASTIC);

  teclado = lv_btnmatrix_create(telaBusca);
  lv_obj_set_size(teclado, 320, 164);  // teclas ~37 px de altura (a lista so aparece depois do OK)
  lv_obj_align(teclado, LV_ALIGN_BOTTOM_MID, 0, 0);
  lv_obj_set_style_bg_color(teclado, T.b, 0);
  lv_obj_set_style_bg_opa(teclado, 245, 0);
  lv_obj_set_style_border_width(teclado, 0, 0);
  lv_obj_set_style_radius(teclado, 0, 0);
  lv_obj_set_style_pad_all(teclado, 4, 0);
  lv_obj_set_style_pad_gap(teclado, 4, 0);
  lv_obj_set_style_bg_color(teclado, BRANCO, LV_PART_ITEMS);
  lv_obj_set_style_bg_opa(teclado, 36, LV_PART_ITEMS);
  lv_obj_set_style_bg_opa(teclado, 90, LV_PART_ITEMS | LV_STATE_PRESSED);
  lv_obj_set_style_bg_color(teclado, FORTE, LV_PART_ITEMS | LV_STATE_CHECKED);
  lv_obj_set_style_bg_opa(teclado, LV_OPA_COVER, LV_PART_ITEMS | LV_STATE_CHECKED);
  lv_obj_set_style_text_color(teclado, BRANCO, LV_PART_ITEMS);
  lv_obj_set_style_text_font(teclado, &fonte_18, LV_PART_ITEMS);
  lv_obj_set_style_radius(teclado, 5, LV_PART_ITEMS);
  lv_obj_set_style_shadow_width(teclado, 0, LV_PART_ITEMS);
  lv_obj_set_style_border_width(teclado, 0, LV_PART_ITEMS);
  ajustaMapa();
  lv_obj_add_event_cb(
      teclado,
      [](lv_event_t *) {
        uint16_t id = lv_btnmatrix_get_selected_btn(teclado);
        if (id == LV_BTNMATRIX_BTN_NONE) return;
        // toque resistivo "pisca": a mesma tecla de novo em menos de 250 ms e o mesmo toque, nao duas letras
        static uint16_t ultimaTecla = LV_BTNMATRIX_BTN_NONE;
        static uint32_t ultimaVez = 0;
        if (id == ultimaTecla && millis() - ultimaVez < 250) return;
        ultimaTecla = id;
        ultimaVez = millis();
        String t = lv_btnmatrix_get_btn_text(teclado, id);
        if (t == "123" || t == "ABC") {
          numeros = !numeros;
          ajustaMapa();
          return;
        }
        if (t == "OK" && renomearIdx >= 0) {  // o nome e um so: troca no Tuya Local e vale em todas as telas
          String nome = lv_textarea_get_text(taBusca), seguro;
          nome.trim();
          for (char ch : nome) {
            if (ch == '"' || ch == '\\') seguro += '\\';
            seguro += ch;
          }
          String corpo;
          xSemaphoreTake(trava, portMAX_DELAY);
          if (nome.length() && renomearIdx < (int)ids.size() && nome != botoes[renomearIdx].nome) {
            botoes[renomearIdx].nome = nome;
            ignorarAte[renomearIdx] = millis() + 4000;
            corpo = "{\"entity_id\":\"" + ids[renomearIdx] + "\",\"nome\":\"" + seguro + "\"}";
          }
          xSemaphoreGive(trava);
          if (corpo.length()) servico("casa/nome", corpo);
          renomearIdx = -1;
          desenhaGrade();
          mostra(telaGrade);
          return;
        }
        if (t == "OK" && modoYt) {  // YT Music: a caixinha busca no app da central
          String q = lv_textarea_get_text(taBusca);
          q.trim();
          if (!q.length()) return;
          consulta = q;
          ytErro = "";
          listaPronta = false;
          ytPublica("ytmusic/buscar", q);
          mostraTeclado(false);
          refazResultadosYt();
          return;
        }
        if (t == "OK") {  // so agora pergunta a caixinha (nada de recarregar a cada letra)
          String q = semAcento(lv_textarea_get_text(taBusca)), limpo;
          for (char ch : q)
            if (isalnum((unsigned char)ch) || ch == ' ' || ch == '_' || ch == '-' || ch == '.') limpo += ch;
          limpo.trim();
          xSemaphoreTake(trava, portMAX_DELAY);
          consulta = limpo;
          xSemaphoreGive(trava);
          listaPronta = false;
          pedeLista = true;
          mostraTeclado(false);
          refazResultados();
          return;
        }
        if (t == LV_SYMBOL_BACKSPACE) lv_textarea_del_char(taBusca);
        else if (t == "Limpar") lv_textarea_set_text(taBusca, "");
        else if (t == "espaço") lv_textarea_add_char(taBusca, ' ');
        else {
          String atual = lv_textarea_get_text(taBusca);
          bool maiuscula = renomearIdx >= 0 && (!atual.length() || atual.endsWith(" "));  // Inicio De Palavra
          if (!maiuscula) {
            t.toLowerCase();
            if (t == "Ç") t = "ç";
          }
          lv_textarea_add_text(taBusca, t.c_str());
        }
      },
      LV_EVENT_VALUE_CHANGED, nullptr);
}

static void abreRenomear(int i) {
  modoYt = false;
  renomearIdx = i;
  xSemaphoreTake(trava, portMAX_DELAY);
  String nome = botoes[i].nome;
  xSemaphoreGive(trava);
  lv_textarea_set_text(taBusca, nome.c_str());
  lv_textarea_set_placeholder_text(taBusca, "Novo nome");
  numeros = false;
  ajustaMapa();
  mostraTeclado(true);
  lv_obj_clean(listaRes);
  rotulo(listaRes, &fonte_14, BRANCO, "Digite o novo nome e toque em OK.");
  mostra(telaBusca);
}

static void abreBusca() {  // sao poucas luzes: ja mostra todas; tocar em cima abre o teclado
  modoYt = false;
  renomearIdx = -1;
  lv_textarea_set_placeholder_text(taBusca, "Nome da luz");
  lv_textarea_set_text(taBusca, "");
  numeros = false;
  ajustaMapa();
  mostraTeclado(false);
  xSemaphoreTake(trava, portMAX_DELAY);
  consulta = "";
  lista.clear();
  xSemaphoreGive(trava);
  listaPronta = false;
  pedeLista = true;
  refazResultados();
  mostra(telaBusca);
}

// ---- lampada
static constexpr int PINO = 28, MARGEM = 4;

static void corDaFaixa(bool tom, float v, int *c) {  // de 0 a 255, em vermelho, verde e azul
  if (tom) {
    static const uint8_t P[3][3] = {{0xFF, 0xB0, 0x55}, {0xFF, 0xF3, 0xDF}, {0xBC, 0xD6, 0xFF}};  // as mesmas das outras telas
    int i = v < .5f ? 0 : 1;
    float t = v * 2 - i;
    for (int k = 0; k < 3; k++) c[k] = P[i][k] + (P[i + 1][k] - P[i][k]) * t;
  } else {
    float h = v * 6;
    c[0] = constrain((fabsf(h - 3) - 1) * 255, 0.0f, 255.0f);
    c[1] = constrain((2 - fabsf(h - 2)) * 255, 0.0f, 255.0f);
    c[2] = constrain((2 - fabsf(h - 4)) * 255, 0.0f, 255.0f);
  }
}

static void desenhaFaixa(lv_event_t *e) {  // pontas redondas e lisas, sem guardar imagem
  lv_draw_ctx_t *dc = lv_event_get_draw_ctx(e);
  bool tom = lv_event_get_target(e) == faixaTom;
  lv_area_t a;
  lv_obj_get_coords(lv_event_get_target(e), &a);
  const lv_area_t *c = dc->clip_area, *b = dc->buf_area;
  int x1 = max(c->x1, a.x1), x2 = min(c->x2, a.x2), y1 = max(c->y1, a.y1), y2 = min(c->y2, a.y2), w = lv_area_get_width(b);
  float larg = lv_area_get_width(&a), r = lv_area_get_height(&a) / 2.0f, meio = a.y1 + r;
  for (int x = x1; x <= x2; x++) {
    float px = x - a.x1 + .5f, d = px < r ? r - px : px > larg - r ? px - (larg - r) : 0;
    int n[3];
    corDaFaixa(tom, constrain((px - MARGEM - PINO / 2) / (larg - 2 * MARGEM - PINO), 0.0f, 1.0f), n);
    for (int y = y1; y <= y2; y++) {
      static const uint8_t M[4][4] = {{0, 8, 2, 10}, {12, 4, 14, 6}, {3, 11, 1, 9}, {15, 7, 13, 5}};
      int m = M[y & 3][x & 3];  // pontilhado: sem ele, as 65 mil cores da tela fazem degraus
      lv_color_t k = lv_color_make(min(255, n[0] + m / 2), min(255, n[1] + m / 4), min(255, n[2] + m / 2));
      lv_color_t *q = (lv_color_t *)dc->buf + (y - b->y1) * w + (x - b->x1);
      float dy = y + .5f - meio, dentro = d > 0 ? r + .5f - sqrtf(d * d + dy * dy) : 1;
      if (dentro >= 1) *q = k;
      else if (dentro > 0) *q = lv_color_mix(k, *q, dentro * 255);
    }
  }
}

static void atualizaLuz() {
  if (luzIdx < 0) return;
  xSemaphoreTake(trava, portMAX_DELAY);
  Botao b = botoes[luzIdx];
  xSemaphoreGive(trava);
  bool on = b.estado == "on";
  poe(lblLuzNome, b.nome.c_str());
  poe(lblLuzEst, millis() < avisoAte ? aviso.c_str() : semContato ? "A caixinha não respondeu" : textoEstado(b).c_str());
  poe(lv_obj_get_child(btLuzOnOff, 0), on ? "Apagar" : "Acender");
  lv_slider_set_value(barraBri, on ? b.brilho : 0, LV_ANIM_OFF);
  lv_obj_set_style_text_color(icoBri, on && b.brilho > 15 ? TEXTO_ACESO : BRANCO, 0);
  lv_obj_set_style_text_color(lblBri, on && b.brilho > 90 ? TEXTO_ACESO : BRANCO, 0);
  poe(lblBri, on ? (String(b.brilho) + "%").c_str() : "Apagada");
  int curso = 300 - 2 * MARGEM - PINO;
  mostraSe(faixaTom, b.temTemp);
  mostraSe(faixaCor, b.temCor);
  mostraSe(amostras, b.temCor);
  mostraSe(pinoTom, on && !b.modoCor);
  mostraSe(pinoCor, on && b.modoCor);
  lv_obj_set_x(pinoTom, MARGEM + curso * constrain((b.k - b.kmin) / (float)max(1, b.kmax - b.kmin), 0.0f, 1.0f));
  lv_obj_set_x(pinoCor, MARGEM + curso * constrain(b.h / 360, 0.0f, 1.0f));
  lv_obj_set_style_bg_color(pinoCor, hsvCor(b.h, 100), 0);
}

static void enviaLuz(bool so_ligar = false, bool liga = true) {  // um ajuste por pedido: o que a pessoa mexeu
  if (luzIdx < 0) return;  // sem lampada aberta: nunca tocar em botoes[-1]
  xSemaphoreTake(trava, portMAX_DELAY);
  Botao &b = botoes[luzIdx];
  String corpo = "{\"entity_id\":\"" + b.eid + "\"";
  if (!so_ligar) corpo += mexeu == BRILHO ? ",\"brightness_pct\":" + String(b.brilho)
                          : mexeu == TOM  ? ",\"color_temp_kelvin\":" + String(b.k)
                                          : ",\"hs_color\":[" + String((int)b.h) + ",100]";
  corpo += "}";
  b.estado = liga ? "on" : "off";
  ignorarAte[luzIdx] = millis() + 2500;
  xSemaphoreGive(trava);
  servico(liga ? "light/turn_on" : "light/turn_off", corpo);
  atualizaLuz();
}

static void agendaEnvio() {  // enquanto arrasta: no maximo 4x por segundo
  if (!timerEnvio) {
    timerEnvio = lv_timer_create(
        [](lv_timer_t *t) {
          lv_timer_del(t);
          timerEnvio = nullptr;
          enviaLuz();
        },
        250, nullptr);
  }
}

static bool podeMexer() {
  if (luzIdx < 0) return false;
  xSemaphoreTake(trava, portMAX_DELAY);
  bool ok = botoes[luzIdx].estado == "on" || botoes[luzIdx].estado == "off";
  xSemaphoreGive(trava);
  return ok;
}

static void aplicaAjuste(Ajuste o, float v, bool soltou) {
  if (!podeMexer()) return atualizaLuz();
  xSemaphoreTake(trava, portMAX_DELAY);
  Botao &b = botoes[luzIdx];
  b.estado = "on";
  if (o == BRILHO) b.brilho = max(1, (int)v);
  else b.modoCor = o == COR;
  if (o == TOM) b.k = b.kmin + (b.kmax - b.kmin) * v;
  if (o == COR) b.h = v * 359;
  ignorarAte[luzIdx] = millis() + 2500;
  xSemaphoreGive(trava);
  if (timerEnvio && (soltou || mexeu != o)) lv_timer_del(timerEnvio), timerEnvio = nullptr;
  mexeu = o;
  atualizaLuz();
  if (soltou) enviaLuz();
  else agendaEnvio();
}

static void toqueFaixa(lv_event_t *e) {
  lv_obj_t *f = lv_event_get_target(e);
  lv_event_code_t c = lv_event_get_code(e);
  lv_point_t p;
  lv_indev_get_point(lv_indev_get_act(), &p);
  lv_area_t a;
  lv_obj_get_coords(f, &a);
  aplicaAjuste(f == faixaTom ? TOM : COR, constrain((p.x - a.x1 - MARGEM - PINO / 2) / (float)(300 - 2 * MARGEM - PINO), 0.0f, 1.0f),
               c != LV_EVENT_PRESSING);
}

static lv_obj_t *criaFaixa(int y, lv_obj_t **pino, lv_color_t borda) {
  lv_obj_t *f = lv_obj_create(telaLuz);
  lv_obj_remove_style_all(f);
  lv_obj_set_pos(f, 10, y);
  lv_obj_set_size(f, 300, 36);
  lv_obj_clear_flag(f, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_add_flag(f, LV_OBJ_FLAG_PRESS_LOCK);
  lv_obj_add_event_cb(f, desenhaFaixa, LV_EVENT_DRAW_MAIN, nullptr);
  for (lv_event_code_t c : {LV_EVENT_PRESSING, LV_EVENT_RELEASED}) lv_obj_add_event_cb(f, toqueFaixa, c, nullptr);
  *pino = lv_obj_create(f);
  lv_obj_remove_style_all(*pino);
  lv_obj_set_size(*pino, PINO, PINO);
  lv_obj_set_y(*pino, MARGEM);
  lv_obj_set_style_radius(*pino, PINO / 2, 0);
  lv_obj_set_style_border_width(*pino, 4, 0);
  lv_obj_set_style_border_color(*pino, borda, 0);
  lv_obj_clear_flag(*pino, LV_OBJ_FLAG_CLICKABLE);
  return f;
}

static void criaLuz(lv_obj_t *pai) {
  telaLuz = tela(pai);
  lv_obj_t *h = cabecalho(telaLuz, [](lv_event_t *) {
    if (timerEnvio) lv_timer_del(timerEnvio), timerEnvio = nullptr, enviaLuz();  // o ultimo ajuste nao se perde
    luzIdx = -1;
    mostra(telaGrade);
    desenhaGrade();
  });
  lblLuzNome = titulos(h, "", &lblLuzEst);
  btLuzOnOff = pilula(h, "Acender", T.c, LV_OPA_COVER, BRANCO, [](lv_event_t *) {
    if (!podeMexer()) return;
    xSemaphoreTake(trava, portMAX_DELAY);
    bool on = botoes[luzIdx].estado == "on";
    xSemaphoreGive(trava);
    if (timerEnvio) lv_timer_del(timerEnvio), timerEnvio = nullptr;
    enviaLuz(true, !on);
  });
  lv_obj_set_size(btLuzOnOff, 84, 32);
  lv_obj_set_style_radius(btLuzOnOff, 16, 0);
  lv_obj_set_style_text_font(lv_obj_get_child(btLuzOnOff, 0), &fonte_14, 0);

  barraBri = lv_slider_create(telaLuz);
  lv_obj_remove_style_all(barraBri);
  lv_obj_set_pos(barraBri, 10, 48);
  lv_obj_set_size(barraBri, 300, 42);
  lv_slider_set_range(barraBri, 0, 100);
  for (lv_part_t pt : {LV_PART_MAIN, LV_PART_INDICATOR}) {
    lv_obj_set_style_radius(barraBri, 21, pt);
    lv_obj_set_style_bg_opa(barraBri, LV_OPA_COVER, pt);
    lv_obj_set_style_bg_color(barraBri, pt == LV_PART_MAIN ? T.c : ACESO, pt);
  }
  icoBri = rotulo(barraBri, &icones_tela, BRANCO, IC_BRILHO);
  lv_obj_align(icoBri, LV_ALIGN_LEFT_MID, 13, 0);
  lblBri = rotulo(barraBri, &fonte_14, BRANCO, "");
  lv_obj_align(lblBri, LV_ALIGN_RIGHT_MID, -14, 0);
  // So "valor mudou" e "soltou": com LV_EVENT_ALL os eventos internos chegavam com a tela fechada
  for (lv_event_code_t c : {LV_EVENT_VALUE_CHANGED, LV_EVENT_RELEASED})
    lv_obj_add_event_cb(barraBri, [](lv_event_t *e) { aplicaAjuste(BRILHO, lv_slider_get_value(barraBri), lv_event_get_code(e) == LV_EVENT_RELEASED); }, c, nullptr);

  faixaTom = criaFaixa(100, &pinoTom, TEXTO_ACESO);
  faixaCor = criaFaixa(146, &pinoCor, BRANCO);
  lv_obj_set_style_bg_opa(pinoCor, LV_OPA_COVER, 0);

  amostras = lv_obj_create(telaLuz);
  lv_obj_remove_style_all(amostras);
  lv_obj_set_pos(amostras, 10, 194);
  lv_obj_set_size(amostras, 300, 36);
  lv_obj_set_flex_flow(amostras, LV_FLEX_FLOW_ROW);
  lv_obj_set_style_pad_column(amostras, 5, 0);
  lv_obj_clear_flag(amostras, LV_OBJ_FLAG_SCROLLABLE);
  static const struct { uint32_t cor; int8_t h; } CORES[] = {{0xFF5252, 0}, {0xFF9800, 10}, {0xFFEB3B, 15}, {0x4CAF50, 34}, {0x26C6DA, 52},
                                                            {0x448AFF, 61}, {0x9C5CFF, 72}, {0xFFFFFF, -1}};  // as mesmas das outras telas
  for (auto &k : CORES) {
    lv_obj_t *o = lv_btn_create(amostras);
    lv_obj_remove_style_all(o);
    lv_obj_set_height(o, 34);
    lv_obj_set_flex_grow(o, 1);
    lv_obj_set_style_radius(o, 17, 0);
    lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
    lv_obj_set_style_bg_opa(o, 170, LV_STATE_PRESSED);
    lv_obj_set_style_bg_color(o, lv_color_hex(k.cor), 0);
    lv_obj_add_event_cb(o, [](lv_event_t *e) {
      int h = (int)(intptr_t)lv_event_get_user_data(e);
      aplicaAjuste(h < 0 ? TOM : COR, h < 0 ? .6f : h / 100.0f, true);  // branca: luz neutra
    }, LV_EVENT_CLICKED, (void *)(intptr_t)k.h);
  }
}

static void abreLuz(int i) {
  luzIdx = i;
  atualizaLuz();
  mostra(telaLuz);
}

// ------------------------------------------------------------------ API
void casaCria(lv_obj_t *t) {
  if (!trava) {  // na troca de cores as telas sao refeitas, os dados ficam
    trava = xSemaphoreCreateMutex();
    fila = xQueueCreate(8, sizeof(Cmd));
    prefs.begin("casa", false);
    carrega();
  }
  if (timerEnvio) lv_timer_del(timerEnvio), timerEnvio = nullptr;
  luzIdx = removerIdx = renomearIdx = -1;
  modoYt = false;
  criaGrade(t);
  criaBusca(t);
  criaLuz(t);
  desenhaGrade();
}

// prioridade 0 (a mesma da tarefa ociosa): nao pode deixar o nucleo 0 sem ela por segundos (o watchdog reinicia a placa)
void casaInicia() { xTaskCreatePinnedToCore(tarefaCasa, "casa", 12288, nullptr, tskIDLE_PRIORITY, nullptr, 0); }

void casaAbre() {
  refrescaJa = true;
  desenhaGrade();
  mostra(telaGrade);
}

bool casaAberta() {
  return telaGrade && (!lv_obj_has_flag(telaGrade, LV_OBJ_FLAG_HIDDEN) || !lv_obj_has_flag(telaLuz, LV_OBJ_FLAG_HIDDEN) ||
                       !lv_obj_has_flag(telaBusca, LV_OBJ_FLAG_HIDDEN));
}

void casaLoop() {
  static bool listaVista = false;
  aberta = casaAberta();
  // com o dedo na lista os resultados novos esperam: trocar as linhas debaixo dele tocava outra musica
  if (ytChegou) {
    lv_indev_t *d = lv_indev_get_next(nullptr);
    if (!d || d->proc.state != LV_INDEV_STATE_PRESSED) aplicaYtResultados();
  }
  if (avisoNovo) {
    avisoNovo = false;
    avisoAte = millis() + 4000;
    sujo = true;
  }
  static bool tinhaAviso = false;
  if ((millis() < avisoAte) != tinhaAviso) tinhaAviso = !tinhaAviso, sujo = true;
  if (sujo) {
    sujo = false;
    if (!lv_obj_has_flag(telaGrade, LV_OBJ_FLAG_HIDDEN)) desenhaGrade();
    if (luzIdx >= 0 && !timerEnvio) atualizaLuz();
  }
  if (listaPronta != listaVista) {
    listaVista = listaPronta;
    if (!lv_obj_has_flag(telaBusca, LV_OBJ_FLAG_HIDDEN)) refazResultados();
  }
}

void casaReconecta() {  // botao Reconectar: a tarefa da Casa abre uma conexao nova e busca os estados ja
  pedeReconexao = true;
  refrescaJa = true;
}

void casaFecha() { mostra(nullptr); }
