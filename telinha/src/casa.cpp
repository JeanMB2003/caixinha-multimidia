// Painel "Casa" da telinha: grade 3x4 de botoes do Home Assistant, busca com teclado e controle de lampada.
// A logica segue o app Casa do PC (src2/Casa): mesmos icones por tipo, mesma busca (nome, comeco de palavra,
// iniciais, entity_id), toque = homeassistant/toggle (ou press/turn_on/lock), lampada em HS ou Kelvin.
//
// A conversa com o HA (REST, token de longa duracao) roda numa tarefa propria (nucleo 0), para a tela nao travar.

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

#ifndef HA_URL
#define HA_URL ""
#define HA_TOKEN ""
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
  String eid, nome, estado, unidade, icone, classe;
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
static volatile bool pedeReconexao = false;  // botao Reconectar  // a tarefa do HA le isto (nao mexe no LVGL)
static volatile bool sujo = false, listaPronta = false, pedeLista = false, refrescaJa = false;
static volatile uint32_t ignorarAte[MAX_BOTOES];  // depois de um toque, nao desfaz o estado otimista
static String erroHa;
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

static const char *iconeDominio(const String &dom) {
  static const char *m[][2] = {{"light", "lightbulb"}, {"switch", "toggle-switch-variant"}, {"fan", "fan"},
                               {"climate", "thermostat"}, {"media_player", "cast"}, {"cover", "window-shutter"},
                               {"lock", "lock"}, {"scene", "palette"}, {"script", "script-text"},
                               {"automation", "robot"}, {"input_boolean", "toggle-switch-outline"},
                               {"button", "gesture-tap-button"}, {"input_button", "gesture-tap-button"},
                               {"camera", "cctv"}, {"vacuum", "robot-vacuum"}, {"sensor", "eye"},
                               {"binary_sensor", "checkbox-blank-circle-outline"}, {"person", "account"},
                               {"sun", "white-balance-sunny"}, {"weather", "weather-partly-cloudy"},
                               {"select", "format-list-bulleted"}, {"input_select", "format-list-bulleted"},
                               {"number", "ray-vertex"}, {"input_number", "ray-vertex"},
                               {"alarm_control_panel", "shield-home"}, {"siren", "bullhorn"},
                               {"update", "package-up"}, {"device_tracker", "map-marker"},
                               {"water_heater", "thermometer"}, {"humidifier", "air-humidifier"},
                               {"remote", "remote"}, {"valve", "valve"}, {"timer", "timer-outline"},
                               {"counter", "counter"}, {"group", "google-circles-communities"}};
  for (auto &p : m)
    if (dom == p[0]) return p[1];
  return "help-circle-outline";
}

static const char *iconeClasse(const String &cls, bool aberto) {
  static const char *m[][2] = {{"temperature", "thermometer"}, {"humidity", "water-percent"}, {"power", "flash"},
                               {"energy", "lightning-bolt"}, {"battery", "battery"},
                               {"illuminance", "brightness-5"}, {"motion", "motion-sensor"}, {"door", "door"},
                               {"window", "window-closed"}, {"occupancy", "home-account"},
                               {"presence", "home-account"}, {"moisture", "water"}, {"smoke", "smoke-detector"},
                               {"connectivity", "wifi"}, {"plug", "power-plug"}, {"outlet", "power-socket-de"},
                               {"tv", "television"}, {"speaker", "speaker"}, {"garage", "garage"},
                               {"garage_door", "garage"}, {"gate", "gate"}, {"shutter", "window-shutter"},
                               {"blind", "blinds"}, {"curtain", "curtains"}, {"pressure", "gauge"}};
  if (aberto) {
    if (cls == "door") return "door-open";
    if (cls == "window") return "window-open";
    if (cls == "garage" || cls == "garage_door") return "garage-open";
  }
  for (auto &p : m)
    if (cls == p[0]) return p[1];
  return nullptr;
}

static const char *iconeDe(const Botao &b) {
  if (b.icone.startsWith("mdi:")) {
    const char *i = icone(b.icone.c_str() + 4);
    if (i) return i;
  }
  String dom = dominio(b.eid);
  if (b.classe.length()) {
    const char *n = iconeClasse(b.classe, b.estado == "on");
    if (n) return icone(n);
  }
  if (dom == "light" && b.estado == "off") return icone("lightbulb-outline");
  if (dom == "lock" && b.estado == "unlocked") return icone("lock-open-variant");
  if (dom == "switch" && b.estado == "off") return icone("toggle-switch-variant-off");
  const char *i = icone(iconeDominio(dom));
  return i ? i : icone("help-circle-outline");
}

static bool aceso(const String &st) {
  return st == "on" || st == "playing" || st == "open" || st == "unlocked" || st == "home" || st == "heat" ||
         st == "cool" || st == "auto";
}

static String textoEstado(const Botao &b) {
  const String &s = b.estado;
  if (!b.ok) return "…";
  if (s == "on") return "Ligado";
  if (s == "off") return "Desligado";
  if (s == "unavailable") return "Indisponível";
  if (s == "unknown") return "—";
  if (s == "playing") return "Tocando";
  if (s == "paused") return "Pausado";
  if (s == "idle") return "Ocioso";
  if (s == "standby") return "Em espera";
  if (s == "locked") return "Trancado";
  if (s == "unlocked") return "Destrancado";
  if (s == "open") return "Aberto";
  if (s == "closed") return "Fechado";
  if (s == "home") return "Em casa";
  if (s == "not_home") return "Fora";
  if (b.unidade.length()) return s + " " + b.unidade;
  String d = dominio(b.eid);
  if (d == "scene" || d == "script" || d == "button" || d == "input_button") return "Tocar para ativar";
  return s;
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

// ------------------------------------------------------------------ Home Assistant (tarefa)
// Uma conexao so com o HA, reaproveitada (keep-alive). Abrir uma conexao nova por pedido esgotava as ~10
// conexoes do ESP32 (as fechadas ficam um tempo "ocupando a vaga"): MQTT, HA e OTA paravam de conectar.
static WiFiClient cliHa;
static HTTPClient httpHa;

static int haPost(const String &caminho, const String &corpo, String &resposta) {
  String url = String(HA_URL);
  while (url.endsWith("/")) url.remove(url.length() - 1);
  httpHa.setReuse(true);
  httpHa.setTimeout(8000);
  resposta = "";
  if (!httpHa.begin(cliHa, url + caminho)) return -1;
  httpHa.addHeader("Authorization", String("Bearer ") + HA_TOKEN);
  httpHa.addHeader("Content-Type", "application/json");
  int c = httpHa.POST(corpo);
  if (c > 0) resposta = httpHa.getString();
  httpHa.end();  // com setReuse(true) a conexao continua aberta para o proximo pedido
  if (c <= 0) cliHa.stop();
  return c;
}

static void leEstado(JsonObject st, Botao &b) {
  JsonObject a = st["a"];
  b.estado = st["s"] | "unknown";
  b.nome = st["n"] | b.eid.c_str();
  b.unidade = a["unit_of_measurement"] | "";
  b.icone = a["icon"] | "";
  b.classe = a["device_class"] | "";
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
  else b.k = (b.kmin + b.kmax) / 2;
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

// Nome curto (como o app Casa): tira o nome do aparelho da frente ("Interruptor Cozinha Lampada Cozinha" ->
// "Lampada Cozinha"). Trecho de template que define `n` para o estado `s`.
#define NOME_CURTO                                                                                           \
  "{% set d = device_attr(s.entity_id, 'name_by_user') or device_attr(s.entity_id, 'name') %}{% set n = s.name %}" \
  "{% if d and n.startswith(d ~ ' ') %}{% set n = n[(d | length) + 1:] %}{% endif %}"

// Estado de TODOS os botoes num pedido so (template do HA -> JSON so com o que a telinha usa).
static void baixaEstados(const std::vector<String> &eids) {
  if (eids.empty()) return;
  String lista;
  for (auto &e : eids) lista += (lista.length() ? "," : "") + String("'") + e + "'";
  String t = "{% set ns = namespace(l=[]) %}{% for e in [" + lista + "] %}{% set s = states[e] %}{% if s %}" NOME_CURTO
             "{% set a = s.attributes %}"
             "{% set ns.l = ns.l + [{'e': e, 'n': n, 's': s.state, 'a': {"
             "'unit_of_measurement': a.get('unit_of_measurement'), 'icon': a.get('icon'),"
             "'device_class': a.get('device_class'), 'supported_color_modes': a.get('supported_color_modes'),"
             "'min_color_temp_kelvin': a.get('min_color_temp_kelvin'), 'max_color_temp_kelvin': a.get('max_color_temp_kelvin'),"
             "'color_temp_kelvin': a.get('color_temp_kelvin'), 'hs_color': a.get('hs_color'),"
             "'brightness': a.get('brightness'), 'color_mode': a.get('color_mode'), 'rgb_color': a.get('rgb_color')}}] %}"
             "{% else %}{% set ns.l = ns.l + [{'e': e, 'n': e, 's': 'unavailable', 'a': {}}] %}{% endif %}"
             "{% endfor %}{{ ns.l | tojson }}";
  String r;
  int c = haPost("/api/template", "{\"template\":\"" + t + "\"}", r);
  if (c != 200) {
    erroHa = "Home Assistant: erro " + String(c);
    Serial.printf("[ha] estados: erro %d\n", c);
    return;
  }
  JsonDocument d;
  if (deserializeJson(d, r)) {
    erroHa = "Home Assistant: resposta invalida";
    return;
  }
  xSemaphoreTake(trava, portMAX_DELAY);
  for (JsonObject o : d.as<JsonArray>()) {
    String eid = o["e"] | "";
    for (size_t i = 0; i < ids.size(); i++) {
      if (ids[i] != eid || millis() < ignorarAte[i]) continue;
      Botao b;
      b.eid = eid;
      leEstado(o, b);
      if (i < nomes.size() && nomes[i].length()) b.nome = nomes[i];  // nome salvo (curto ou renomeado)
      botoes[i] = b;
    }
  }
  xSemaphoreGive(trava);
  sujo = true;
  erroHa = "";
}

static void baixaBusca(String q) {
  // O HA filtra (sem acento/maiusculas via slugify) e devolve no maximo 40 linhas "entity_id<TAB>nome<TAB>estado".
  // A lista inteira nao cabe na memoria da placa.
  std::vector<Ent> nova;
  String t = "{% set q = '" + q + "' | slugify %}{% set ns = namespace(n=0) %}"
             "{% for s in states %}{% if ns.n < 40 and (q == '' or q in (s.name | slugify) or q in s.entity_id) %}"
             "{% set ns.n = ns.n + 1 %}" NOME_CURTO "{{ s.entity_id }}\\t{{ n | replace('\\t',' ') }}\\t{{ s.state }}\\n"
             "{% endif %}{% endfor %}";
  // "\\t" e "\\n" (barra + letra) sao escapes do JSON: TAB/quebra crus dentro da string invalidam o JSON (HTTP 400)
  String corpo;
  int c = haPost("/api/template", "{\"template\":\"" + t + "\"}", corpo);
  if (c == 200) {
    int ini = 0;
    while (ini < (int)corpo.length()) {
      int fim = corpo.indexOf('\n', ini);
      if (fim < 0) fim = corpo.length();
      int a = corpo.indexOf('\t', ini), b = a < 0 ? -1 : corpo.indexOf('\t', a + 1);
      if (a > ini && b > a && b < fim) {
        Ent x;
        x.eid = corpo.substring(ini, a);
        x.nome = corpo.substring(a + 1, b);
        x.estado = corpo.substring(b + 1, fim);
        x.estado.trim();
        nova.push_back(std::move(x));
      }
      ini = fim + 1;
    }
    Serial.printf("[ha] busca '%s': %u resultados, heap livre %u\n", q.c_str(), (unsigned)nova.size(),
                  (unsigned)ESP.getFreeHeap());
    erroHa = "";
  } else {
    erroHa = "Busca: erro " + String(c);
    Serial.printf("[ha] busca: erro %d\n", c);
  }
  xSemaphoreTake(trava, portMAX_DELAY);
  lista.swap(nova);
  xSemaphoreGive(trava);
  listaPronta = true;
}

static void servico(const char *svc, const String &corpo) {
  Cmd c;
  strlcpy(c.svc, svc, sizeof(c.svc));
  strlcpy(c.corpo, corpo.c_str(), sizeof(c.corpo));
  xQueueSend(fila, &c, 0);
}

static void tarefaHa(void *) {
  uint32_t ultima = 0;
  for (;;) {
    Cmd c;
    if (xQueueReceive(fila, &c, pdMS_TO_TICKS(100)) == pdTRUE && WiFi.isConnected() && !atualizando) {
      String r;
      int code = haPost(String("/api/services/") + c.svc, String(c.corpo), r);
      Serial.printf("[ha] %s -> %d\n", c.svc, code);
      if (code != 200) erroHa = "HA recusou: " + String(code);
      ultima = millis() - 3000;  // estado real logo em seguida (~0,7 s, como o app)
      continue;
    }
    if (atualizando) {  // OTA em andamento: o Wi-Fi fica so para ela
      cliHa.stop();
      vTaskDelay(pdMS_TO_TICKS(500));
      continue;
    }
    if (pedeReconexao) {
      pedeReconexao = false;
      cliHa.stop();
    }
    if (!WiFi.isConnected() || !strlen(HA_URL)) continue;
    if (ESP.getFreeHeap() < 30000) {  // pouca memoria: espera (o Wi-Fi/lwIP precisa de folga)
      Serial.printf("[ha] pouca memoria (%u), esperando\n", (unsigned)ESP.getFreeHeap());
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
    uint32_t intervalo = aberta ? 3500 : 30000;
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
static lv_obj_t *telaGrade, *grade, *lblPagina, *lblErro;
static lv_obj_t *telaBusca, *taBusca, *listaRes, *teclado;
static lv_obj_t *telaLuz, *lblLuzNome, *btLuzOnOff, *discoCaixa, *discoImg, *pino, *abaCor, *abaTemp, *sliderBri,
    *lblBri, *gradePresets;
static lv_obj_t *fundoConfirma, *lblConfirma, *btMenuCor;
static int renomearIdx = -1;  // >= 0: a tela do teclado esta renomeando este botao
static lv_obj_t *tiles[POR_PAGINA];
static int pagina = 0, luzIdx = -1, removerIdx = -1;
static uint16_t *discoPx;
static lv_img_dsc_t discoDsc;
static lv_timer_t *timerEnvio;
static constexpr int DISCO = 120;  // = tamanho da capa (o buffer e emprestado dela)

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
    if (lv_obj_has_flag(t, LV_OBJ_FLAG_HIDDEN)) uiEntra(t == telaGrade ? grade : t, 0, 46, 320);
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
  String eid = b.eid, antes = b.estado, dom = dominio(eid);
  bool ligavel = dom == "light" || dom == "switch" || dom == "fan" || dom == "input_boolean" ||
                 dom == "automation" || dom == "siren" || dom == "humidifier" || dom == "climate" ||
                 dom == "media_player" || dom == "cover" || dom == "lock" || dom == "group" || dom == "valve";
  if (b.ok && ligavel && dom != "cover" && dom != "lock" && dom != "media_player" && dom != "climate") {
    b.estado = antes == "on" ? "off" : "on";  // resposta imediata; o estado real chega logo depois
    if (b.estado == "off") b.rgb = -1;
    ignorarAte[i] = millis() + 1500;
  }
  xSemaphoreGive(trava);
  String corpo = "{\"entity_id\":\"" + eid + "\"}";
  if (dom == "scene" || dom == "script") servico((dom + "/turn_on").c_str(), corpo);
  else if (dom == "button" || dom == "input_button") servico((dom + "/press").c_str(), corpo);
  else if (dom == "lock") servico(antes == "locked" ? "lock/unlock" : "lock/lock", corpo);
  else if (dom == "cover") servico("cover/toggle", corpo);
  else if (dom == "media_player") servico("media_player/media_play_pause", corpo);
  else if (ligavel) servico("homeassistant/toggle", corpo);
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
    if (lv_obj_has_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN)) uiEntra(lv_obj_get_child(fundoConfirma, 0), 0, 60, 240);
    lv_obj_clear_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN);
    lv_obj_move_foreground(fundoConfirma);
  }
}

static void desenhaGrade() {
  int n = ids.size();
  int paginas = max(1, min(MAX_BOTOES / POR_PAGINA, (n + POR_PAGINA) / POR_PAGINA));
  pagina = min(pagina, paginas - 1);
  if (paginas > 1) lv_label_set_text_fmt(lblPagina, "%d de %d", pagina + 1, paginas);
  else lv_label_set_text(lblPagina, "");
  xSemaphoreTake(trava, portMAX_DELAY);
  for (int s = 0; s < POR_PAGINA; s++) {
    lv_obj_t *t = tiles[s];
    lv_obj_t *ic = lv_obj_get_child(t, 0), *nm = lv_obj_get_child(t, 1), *st = lv_obj_get_child(t, 2);
    int i = pagina * POR_PAGINA + s;
    if (i < n) {
      Botao &b = botoes[i];
      bool on = aceso(b.estado);
      lv_color_t fundo = on ? (b.rgb >= 0 ? lv_color_hex(b.rgb) : ACESO) : T.c;
      lv_color_t txt = BRANCO;
      if (on) {
        uint32_t c = b.rgb >= 0 ? (uint32_t)b.rgb : lv_color_to32(ACESO);
        float lum = (0.2126f * ((c >> 16) & 255) + 0.7152f * ((c >> 8) & 255) + 0.0722f * (c & 255)) / 255;
        txt = lum > 0.55f ? TEXTO_ACESO : BRANCO;
      }
      lv_obj_set_style_bg_color(t, fundo, 0);
      lv_obj_clear_flag(t, LV_OBJ_FLAG_HIDDEN);
      lv_label_set_text(ic, iconeDe(b));
      lv_label_set_text(nm, b.nome.c_str());
      lv_label_set_text(st, textoEstado(b).c_str());
      for (lv_obj_t *x : {ic, nm, st}) lv_obj_set_style_text_color(x, txt, 0);
      lv_obj_set_style_text_opa(st, 200, 0);
      lv_obj_clear_flag(nm, LV_OBJ_FLAG_HIDDEN);
      lv_obj_clear_flag(st, LV_OBJ_FLAG_HIDDEN);
    } else if (i > n) {  // so um "Adicionar", logo depois do ultimo
      lv_obj_add_flag(t, LV_OBJ_FLAG_HIDDEN);
    } else {
      lv_obj_clear_flag(t, LV_OBJ_FLAG_HIDDEN);
      lv_obj_set_style_bg_color(t, T.c, 0);
      lv_label_set_text(ic, icone("plus"));
      lv_label_set_text(nm, "Adicionar");
      for (lv_obj_t *x : {ic, nm}) lv_obj_set_style_text_color(x, BRANCO, 0);
      lv_obj_add_flag(st, LV_OBJ_FLAG_HIDDEN);
    }
  }
  xSemaphoreGive(trava);
  lv_label_set_text(lblErro, erroHa.c_str());
}

static void criaGrade(lv_obj_t *pai) {
  telaGrade = tela(pai);
  lv_obj_t *h = cabecalho(telaGrade, [](lv_event_t *) { mostra(nullptr); });
  rotulo(h, &fonte_18, BRANCO, "Casa");
  lblErro = rotulo(h, &fonte_11, lv_color_hex(0xFFB4A8), "");
  lv_obj_set_flex_grow(lblErro, 1);
  lv_label_set_long_mode(lblErro, LV_LABEL_LONG_DOT);
  lblPagina = rotulo(h, &fonte_11, T.t, "");
  lv_obj_t *cam = pilula(h, IC_CAMERA, T.c, LV_OPA_COVER, BRANCO, [](lv_event_t *) { uiCamera(); });
  lv_obj_set_size(cam, 32, 32);
  lv_obj_set_style_pad_hor(cam, 0, 0);
  lv_obj_set_style_radius(cam, 16, 0);
  lv_obj_set_style_text_font(lv_obj_get_child(cam, 0), &icones_tela, 0);

  grade = lv_obj_create(telaGrade);
  lv_obj_remove_style_all(grade);
  lv_obj_set_pos(grade, 8, 40);
  lv_obj_set_size(grade, 304, 149);
  lv_obj_clear_flag(grade, LV_OBJ_FLAG_SCROLLABLE);
  static lv_coord_t col[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_TEMPLATE_LAST};
  static lv_coord_t lin[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_TEMPLATE_LAST};
  lv_obj_set_grid_dsc_array(grade, col, lin);
  lv_obj_set_style_pad_row(grade, 6, 0);
  lv_obj_set_style_pad_column(grade, 6, 0);
  lv_obj_add_event_cb(
      grade,
      [](lv_event_t *) {
        lv_dir_t d = lv_indev_get_gesture_dir(lv_indev_get_act());
        int paginas = max(1, min(MAX_BOTOES / POR_PAGINA, ((int)ids.size() + POR_PAGINA) / POR_PAGINA));
        int era = pagina;
        if (d == LV_DIR_LEFT && pagina < paginas - 1) pagina++;
        else if (d == LV_DIR_RIGHT && pagina > 0) pagina--;
        else return;
        desenhaGrade();
        uiEntra(grade, pagina > era ? 150 : -150, 0, 340);
      },
      LV_EVENT_GESTURE, nullptr);
  for (int s = 0; s < POR_PAGINA; s++) {
    lv_obj_t *t = lv_obj_create(grade);
    lv_obj_remove_style_all(t);
    lv_obj_set_grid_cell(t, LV_GRID_ALIGN_STRETCH, s % 3, 1, LV_GRID_ALIGN_STRETCH, s / 3, 1);
    lv_obj_set_style_radius(t, 18, 0);
    uiAperta(t, 3);
    lv_obj_set_style_bg_opa(t, LV_OPA_COVER, 0);
    lv_obj_set_style_bg_color(t, T.c, 0);
    lv_obj_set_style_bg_opa(t, 200, LV_STATE_PRESSED);
    lv_obj_add_flag(t, LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_GESTURE_BUBBLE);
    lv_obj_clear_flag(t, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_t *ic = rotulo(t, &icones_mdi, BRANCO, "");
    lv_obj_align(ic, LV_ALIGN_TOP_MID, 0, 9);
    lv_obj_t *nm = rotulo(t, &fonte_11, BRANCO, "");
    lv_obj_set_width(nm, 92);
    lv_obj_set_style_text_align(nm, LV_TEXT_ALIGN_CENTER, 0);
    lv_label_set_long_mode(nm, LV_LABEL_LONG_DOT);
    lv_obj_set_height(nm, 13);
    lv_obj_align(nm, LV_ALIGN_TOP_MID, 0, 37);
    lv_obj_t *st = rotulo(t, &fonte_11, BRANCO, "");
    lv_obj_set_width(st, 92);
    lv_obj_set_style_text_align(st, LV_TEXT_ALIGN_CENTER, 0);
    lv_label_set_long_mode(st, LV_LABEL_LONG_DOT);
    lv_obj_set_height(st, 13);
    lv_obj_align(st, LV_ALIGN_TOP_MID, 0, 51);
    lv_obj_add_event_cb(t, eventoTile, LV_EVENT_SHORT_CLICKED, (void *)(intptr_t)s);
    lv_obj_add_event_cb(t, eventoTile, LV_EVENT_LONG_PRESSED, (void *)(intptr_t)s);
    tiles[s] = t;
  }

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
  lv_obj_set_size(c, 284, 100);
  lv_obj_center(c);
  lv_obj_set_style_bg_color(c, T.c, 0);
  lv_obj_set_style_border_width(c, 0, 0);
  lv_obj_set_style_radius(c, 24, 0);
  lv_obj_clear_flag(c, LV_OBJ_FLAG_SCROLLABLE);
  lblConfirma = rotulo(c, &fonte_14, BRANCO, "");
  lv_obj_set_width(lblConfirma, 230);
  lv_label_set_long_mode(lblConfirma, LV_LABEL_LONG_WRAP);
  lv_obj_set_style_text_align(lblConfirma, LV_TEXT_ALIGN_CENTER, 0);
  lv_obj_align(lblConfirma, LV_ALIGN_TOP_MID, 0, 0);
  lv_obj_t *l = lv_obj_create(c);
  lv_obj_remove_style_all(l);
  lv_obj_set_size(l, LV_PCT(100), 30);
  lv_obj_align(l, LV_ALIGN_BOTTOM_MID, 0, 0);
  lv_obj_set_flex_flow(l, LV_FLEX_FLOW_ROW);
  lv_obj_set_flex_align(l, LV_FLEX_ALIGN_SPACE_EVENLY, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
  btMenuCor = pilula(l, "Cor e brilho", ACESO, LV_OPA_COVER, TEXTO_ACESO, [](lv_event_t *) {
    lv_obj_add_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN);
    if (removerIdx >= 0) abreLuz(removerIdx);
  });
  pilula(l, "Renomear", BRANCO, 40, BRANCO, [](lv_event_t *) {
    lv_obj_add_flag(fundoConfirma, LV_OBJ_FLAG_HIDDEN);
    if (removerIdx >= 0) abreRenomear(removerIdx);
  });
  pilula(l, "Remover", lv_color_hex(0xD6453D), LV_OPA_COVER, BRANCO, [](lv_event_t *) {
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
    rotulo(listaRes, &fonte_14, BRANCO, pedeLista || consulta.length() ? "Buscando…" : "Digite e toque em OK para buscar.");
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
    if (p > 0) res.push_back({p, (int)i});
  }
  std::stable_sort(res.begin(), res.end(), [](const Par &a, const Par &b) { return a.pts > b.pts; });
  int total = res.size();
  for (int k = 0; k < (int)res.size() && k < 10; k++) {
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
    String sub = x.eid + " · " + x.estado;
    lv_obj_t *s = rotulo(b, &fonte_11, T.t, sub.c_str());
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
  if (!total) rotulo(listaRes, &fonte_14, BRANCO, "Nada encontrado.");
  else if (total > 10) rotulo(listaRes, &fonte_11, T.t, (String(total) + " resultado(s) — digite mais para filtrar").c_str());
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
        if (t == "OK" && renomearIdx >= 0) {  // renomear: guarda o nome na placa
          String nome = lv_textarea_get_text(taBusca);
          nome.trim();
          xSemaphoreTake(trava, portMAX_DELAY);
          if (nome.length() && renomearIdx < (int)ids.size()) {
            if (nomes.size() < ids.size()) nomes.resize(ids.size());
            nomes[renomearIdx] = nome;
            botoes[renomearIdx].nome = nome;
            salva();
          }
          xSemaphoreGive(trava);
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
        if (t == "OK") {  // so agora pergunta ao HA (nada de recarregar a cada letra)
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

static void abreBusca() {
  modoYt = false;
  renomearIdx = -1;
  lv_textarea_set_placeholder_text(taBusca, "Nome ou iniciais");
  lv_textarea_set_text(taBusca, "");
  numeros = false;
  ajustaMapa();
  mostraTeclado(true);
  xSemaphoreTake(trava, portMAX_DELAY);
  consulta = "";
  lista.clear();
  xSemaphoreGive(trava);
  listaPronta = false;
  refazResultados();
  mostra(telaBusca);
}

// ---- lampada
static lv_color_t corPrevia(const Botao &b) { return b.modoCor ? hsvCor(b.h, b.s) : kelvinCor(b.k); }

// Cores em ponto flutuante (0..255) para o pontilhado: arredondar direto para as 65 mil cores da tela fazia
// degraus ("faixas") bem visiveis nos degrades suaves.
static void hsvF(float h, float s, float &r, float &g, float &b) {  // v = 1
  float c = s, hh = fmodf(h, 360) / 60, x = c * (1 - fabsf(fmodf(hh, 2) - 1)), m = 1 - c;
  float rr = 0, gg = 0, bb = 0;
  if (hh < 1) rr = c, gg = x;
  else if (hh < 2) rr = x, gg = c;
  else if (hh < 3) gg = c, bb = x;
  else if (hh < 4) gg = x, bb = c;
  else if (hh < 5) rr = x, bb = c;
  else rr = c, bb = x;
  r = (rr + m) * 255, g = (gg + m) * 255, b = (bb + m) * 255;
}

static void kelvinF(float kelvin, float &r, float &g, float &b) {  // mesma aproximacao do app Casa
  float t = kelvin / 100;
  r = t <= 66 ? 255 : 329.698727446f * powf(t - 60, -0.1332047592f);
  g = t <= 66 ? 99.4708025861f * logf(t) - 161.1195681661f : 288.1221695283f * powf(t - 60, -0.0755148492f);
  b = t >= 66 ? 255 : (t <= 19 ? 0 : 138.5177312231f * logf(t - 10) - 305.0447927307f);
  r = constrain(r, 0.0f, 255.0f), g = constrain(g, 0.0f, 255.0f), b = constrain(b, 0.0f, 255.0f);
}

static uint16_t rgb565Pontilhado(float r, float g, float b, int x, int y) {  // Bayer 4x4
  static const uint8_t M[4][4] = {{0, 8, 2, 10}, {12, 4, 14, 6}, {3, 11, 1, 9}, {15, 7, 13, 5}};
  float lim = (M[y & 3][x & 3] + 0.5f) / 16;
  int r5 = min(31, (int)(r * 31 / 255 + lim)), g6 = min(63, (int)(g * 63 / 255 + lim)), b5 = min(31, (int)(b * 31 / 255 + lim));
  return (r5 << 11) | (g6 << 5) | b5;
}

static void desenhaDisco(const Botao &b) {
  const float R = DISCO / 2.0f;
  for (int y = 0; y < DISCO; y++) {
    for (int x = 0; x < DISCO; x++) {
      float dx = x + 0.5f - R, dy = y + 0.5f - R, cr, cg, cb;
      if (b.modoCor) {
        float r = sqrtf(dx * dx + dy * dy) / R;
        float h = atan2f(-dy, dx) * 180 / PI;  // vermelho a direita, como no HA
        if (h < 0) h += 360;
        hsvF(h, min(1.0f, r), cr, cg, cb);
      } else {  // temperatura: quente embaixo, fria em cima (vai um pouco alem dos limites: mais contraste)
        float t = 1 - (float)y / (DISCO - 1);
        kelvinF(b.kmin - 500 + (b.kmax - b.kmin + 1500) * t, cr, cg, cb);
      }
      discoPx[y * DISCO + x] = rgb565Pontilhado(cr, cg, cb, x, y);
    }
  }
  lv_img_set_src(discoImg, &discoDsc);
  lv_obj_invalidate(discoImg);
}

static void posicionaPino(const Botao &b) {
  float R = DISCO / 2.0f - 8, cx, cy;
  if (b.modoCor) {
    float a = b.h * PI / 180, r = b.s / 100 * R;
    cx = DISCO / 2.0f + cosf(a) * r;
    cy = DISCO / 2.0f - sinf(a) * r;
  } else {
    float t = (float)(b.k - b.kmin) / max(1, b.kmax - b.kmin);
    cx = DISCO / 2.0f;
    cy = 8 + (1 - t) * (DISCO - 16);
  }
  lv_obj_set_pos(pino, (int)cx - 9, (int)cy - 9);
  lv_obj_set_style_bg_color(pino, corPrevia(b), 0);
}

static void atualizaLuz() {
  if (luzIdx < 0) return;
  xSemaphoreTake(trava, portMAX_DELAY);
  Botao b = botoes[luzIdx];
  xSemaphoreGive(trava);
  lv_label_set_text(lblLuzNome, b.nome.c_str());
  lv_label_set_text(lv_obj_get_child(btLuzOnOff, 0), b.estado == "on" ? "Desligar" : "Ligar");
  lv_obj_set_style_bg_color(abaCor, b.modoCor ? ACESO : BRANCO, 0);
  lv_obj_set_style_bg_opa(abaCor, b.modoCor ? LV_OPA_COVER : 30, 0);
  lv_obj_set_style_text_color(lv_obj_get_child(abaCor, 0), b.modoCor ? TEXTO_ACESO : BRANCO, 0);
  lv_obj_set_style_bg_color(abaTemp, !b.modoCor ? ACESO : BRANCO, 0);
  lv_obj_set_style_bg_opa(abaTemp, !b.modoCor ? LV_OPA_COVER : 30, 0);
  lv_obj_set_style_text_color(lv_obj_get_child(abaTemp, 0), !b.modoCor ? TEXTO_ACESO : BRANCO, 0);
  (b.temCor ? lv_obj_clear_flag : lv_obj_add_flag)(abaCor, LV_OBJ_FLAG_HIDDEN);
  (b.temTemp ? lv_obj_clear_flag : lv_obj_add_flag)(abaTemp, LV_OBJ_FLAG_HIDDEN);
  (b.temCor || b.temTemp ? lv_obj_clear_flag : lv_obj_add_flag)(discoCaixa, LV_OBJ_FLAG_HIDDEN);
  lv_slider_set_value(sliderBri, b.brilho, LV_ANIM_OFF);
  lv_obj_set_style_bg_color(sliderBri, corPrevia(b), LV_PART_INDICATOR);
  lv_label_set_text_fmt(lblBri, "Brilho %d%%", b.brilho);
  posicionaPino(b);
}

static void enviaLuz(bool ligar) {  // mesma chamada do app Casa (light/turn_on com brilho + hs ou kelvin)
  if (luzIdx < 0) return;  // sem lampada aberta: nunca tocar em botoes[-1]
  xSemaphoreTake(trava, portMAX_DELAY);
  Botao &b = botoes[luzIdx];
  String corpo;
  if (ligar) {
    corpo = "{\"entity_id\":\"" + b.eid + "\",\"brightness_pct\":" + String(b.brilho);
    if (b.temCor && b.modoCor) corpo += ",\"hs_color\":[" + String(b.h, 1) + "," + String(b.s, 1) + "]";
    else if (b.temTemp) corpo += ",\"color_temp_kelvin\":" + String(b.k);
    corpo += "}";
    b.estado = "on";
    b.rgb = b.modoCor ? (int32_t)(lv_color_to32(hsvCor(b.h, b.s)) & 0xFFFFFF) : -1;
  } else {
    corpo = "{\"entity_id\":\"" + b.eid + "\"}";
    b.estado = "off";
    b.rgb = -1;
  }
  ignorarAte[luzIdx] = millis() + 2000;
  xSemaphoreGive(trava);
  servico(ligar ? "light/turn_on" : "light/turn_off", corpo);
  atualizaLuz();
}

static void agendaEnvio() {  // enquanto arrasta: no maximo 4x por segundo
  if (!timerEnvio) {
    timerEnvio = lv_timer_create(
        [](lv_timer_t *t) {
          enviaLuz(true);
          lv_timer_del(t);
          timerEnvio = nullptr;
        },
        250, nullptr);
  }
}

static void toqueDisco(lv_event_t *e) {
  if (luzIdx < 0) return;  // sem lampada aberta: nunca tocar em botoes[-1]
  lv_point_t p;
  lv_indev_get_point(lv_indev_get_act(), &p);
  lv_area_t a;
  lv_obj_get_coords(discoCaixa, &a);
  float dx = p.x - a.x1 - DISCO / 2.0f, dy = p.y - a.y1 - DISCO / 2.0f, R = DISCO / 2.0f;
  xSemaphoreTake(trava, portMAX_DELAY);
  Botao &b = botoes[luzIdx];
  if (b.modoCor) {
    float h = atan2f(-dy, dx) * 180 / PI;
    b.h = h < 0 ? h + 360 : h;
    b.s = min(100.0f, sqrtf(dx * dx + dy * dy) / (R - 8) * 100);
  } else {
    float t = 1 - constrain((p.y - a.y1 - 8) / (float)(DISCO - 16), 0.0f, 1.0f);
    b.k = b.kmin + (b.kmax - b.kmin) * t;
  }
  xSemaphoreGive(trava);
  atualizaLuz();
  if (lv_event_get_code(e) == LV_EVENT_RELEASED) {
    if (timerEnvio) lv_timer_del(timerEnvio), timerEnvio = nullptr;
    enviaLuz(true);
  } else {
    agendaEnvio();
  }
}

static void mudaModo(bool cor) {
  if (luzIdx < 0) return;  // sem lampada aberta: nunca tocar em botoes[-1]
  xSemaphoreTake(trava, portMAX_DELAY);
  Botao b = botoes[luzIdx];
  botoes[luzIdx].modoCor = cor;
  b.modoCor = cor;
  xSemaphoreGive(trava);
  desenhaDisco(b);
  atualizaLuz();
}

static void refazPresets(const Botao &b) {
  lv_obj_clean(gradePresets);
  struct P {
    bool temp;
    int a, s;
  };
  std::vector<P> ps;  // os mesmos "favoritos" do app Casa
  if (b.temTemp)
    for (float f : {0.0f, 0.3f, 0.6f, 1.0f}) ps.push_back({true, (int)(b.kmin + (b.kmax - b.kmin) * f), 0});
  if (b.temCor)
    for (auto hs : {std::make_pair(220, 50), std::make_pair(275, 45), std::make_pair(300, 40), std::make_pair(8, 70)})
      ps.push_back({false, hs.first, hs.second});
  for (auto &p : ps) {
    lv_obj_t *o = lv_btn_create(gradePresets);
    lv_obj_set_size(o, 24, 24);
    lv_obj_set_style_radius(o, LV_RADIUS_CIRCLE, 0);
    lv_obj_set_style_shadow_width(o, 0, 0);
    lv_obj_set_style_border_width(o, 1, 0);
    lv_obj_set_style_border_color(o, BRANCO, 0);
    lv_obj_set_style_border_opa(o, 60, 0);
    lv_obj_set_style_bg_color(o, p.temp ? kelvinCor(p.a) : hsvCor(p.a, p.s), 0);
    lv_obj_add_event_cb(
        o,
        [](lv_event_t *e) {
          if (luzIdx < 0) return;
          uint32_t v = (uint32_t)(uintptr_t)lv_event_get_user_data(e);
          bool temp = v >> 31;
          xSemaphoreTake(trava, portMAX_DELAY);
          Botao &b = botoes[luzIdx];
          bool mudou = b.modoCor == temp;
          if (temp) {
            b.modoCor = false;
            b.k = v & 0xFFFF;
          } else {
            b.modoCor = true;
            b.h = (v >> 8) & 0x1FF;
            b.s = v & 0xFF;
          }
          Botao copia = b;
          xSemaphoreGive(trava);
          if (mudou) desenhaDisco(copia);
          enviaLuz(true);
        },
        LV_EVENT_CLICKED, (void *)(uintptr_t)(p.temp ? (0x80000000u | (uint32_t)p.a) : (((uint32_t)p.a << 8) | p.s)));
  }
}

static void criaLuz(lv_obj_t *pai) {
  telaLuz = tela(pai);
  lv_obj_t *h = cabecalho(telaLuz, [](lv_event_t *) {
    luzIdx = -1;
    discoPx = nullptr;
    capaDevolvida();
    mostra(telaGrade);
    desenhaGrade();
  });
  lblLuzNome = rotulo(h, &fonte_14, BRANCO, "");
  lv_obj_set_flex_grow(lblLuzNome, 1);
  lv_label_set_long_mode(lblLuzNome, LV_LABEL_LONG_DOT);
  // Ligar <-> Desligar (o texto acompanha o estado)
  btLuzOnOff = pilula(h, "Ligar", BRANCO, LV_OPA_COVER, lv_color_hex(0x0D2F86), [](lv_event_t *) {
    if (luzIdx < 0) return;
    xSemaphoreTake(trava, portMAX_DELAY);
    bool on = botoes[luzIdx].estado == "on";
    xSemaphoreGive(trava);
    enviaLuz(!on);
  });
  lv_obj_set_width(btLuzOnOff, 74);

  discoCaixa = lv_obj_create(telaLuz);
  lv_obj_remove_style_all(discoCaixa);
  lv_obj_set_size(discoCaixa, DISCO, DISCO);
  lv_obj_set_pos(discoCaixa, 10, 46 + (240 - 46 - DISCO) / 2 - 10);
  lv_obj_set_style_radius(discoCaixa, LV_RADIUS_CIRCLE, 0);
  lv_obj_set_style_clip_corner(discoCaixa, true, 0);
  lv_obj_clear_flag(discoCaixa, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_add_flag(discoCaixa, LV_OBJ_FLAG_CLICKABLE);
  lv_obj_add_event_cb(discoCaixa, toqueDisco, LV_EVENT_PRESSING, nullptr);
  lv_obj_add_event_cb(discoCaixa, toqueDisco, LV_EVENT_RELEASED, nullptr);
  discoImg = lv_img_create(discoCaixa);
  lv_obj_set_pos(discoImg, 0, 0);
  pino = lv_obj_create(discoCaixa);
  lv_obj_remove_style_all(pino);
  lv_obj_set_size(pino, 18, 18);
  lv_obj_set_style_radius(pino, LV_RADIUS_CIRCLE, 0);
  lv_obj_set_style_bg_opa(pino, LV_OPA_COVER, 0);
  lv_obj_set_style_border_width(pino, 3, 0);
  lv_obj_set_style_border_color(pino, BRANCO, 0);
  lv_obj_clear_flag(pino, LV_OBJ_FLAG_CLICKABLE);
  discoDsc.header.always_zero = 0;
  discoDsc.header.cf = LV_IMG_CF_TRUE_COLOR;
  discoDsc.header.w = DISCO;
  discoDsc.header.h = DISCO;
  discoDsc.data_size = DISCO * DISCO * 2;

  lv_obj_t *dir = lv_obj_create(telaLuz);
  lv_obj_remove_style_all(dir);
  lv_obj_set_pos(dir, 150, 52);
  lv_obj_set_size(dir, 160, 180);
  lv_obj_set_flex_flow(dir, LV_FLEX_FLOW_COLUMN);
  lv_obj_set_style_pad_row(dir, 12, 0);
  lv_obj_clear_flag(dir, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_t *abas = lv_obj_create(dir);
  lv_obj_remove_style_all(abas);
  lv_obj_set_size(abas, LV_PCT(100), 24);
  lv_obj_set_flex_flow(abas, LV_FLEX_FLOW_ROW);
  lv_obj_set_style_pad_column(abas, 4, 0);
  abaCor = pilula(abas, "Cor", ACESO, LV_OPA_COVER, TEXTO_ACESO, [](lv_event_t *) { mudaModo(true); });
  abaTemp = pilula(abas, "Temperatura", BRANCO, 30, BRANCO, [](lv_event_t *) { mudaModo(false); });
  lv_obj_set_flex_grow(abaCor, 1);
  lv_obj_set_flex_grow(abaTemp, 2);

  sliderBri = lv_slider_create(dir);
  lv_obj_set_size(sliderBri, LV_PCT(100), 26);
  lv_slider_set_range(sliderBri, 1, 100);
  lv_obj_set_style_radius(sliderBri, 13, LV_PART_MAIN);
  lv_obj_set_style_radius(sliderBri, 13, LV_PART_INDICATOR);
  lv_obj_set_style_bg_color(sliderBri, BRANCO, LV_PART_MAIN);
  lv_obj_set_style_bg_opa(sliderBri, 36, LV_PART_MAIN);
  lv_obj_set_style_bg_opa(sliderBri, LV_OPA_TRANSP, LV_PART_KNOB);
  lv_obj_set_style_pad_all(sliderBri, 0, LV_PART_KNOB);
  lv_obj_set_style_shadow_width(sliderBri, 0, LV_PART_KNOB);
  lblBri = rotulo(sliderBri, &fonte_11, lv_color_hex(0x2B2410), "");
  lv_obj_align(lblBri, LV_ALIGN_LEFT_MID, 10, 0);
  lv_obj_add_event_cb(
      sliderBri,
      [](lv_event_t *e) {
        // So "valor mudou" e "soltou". Com LV_EVENT_ALL os eventos internos do LVGL (tamanho, estilo, desenho)
        // chegavam com a tela fechada (luzIdx = -1) e escreviam em botoes[-1], corrompendo a memoria vizinha.
        lv_event_code_t c = lv_event_get_code(e);
        if (luzIdx < 0 || (c != LV_EVENT_VALUE_CHANGED && c != LV_EVENT_RELEASED)) return;
        xSemaphoreTake(trava, portMAX_DELAY);
        botoes[luzIdx].brilho = lv_slider_get_value(sliderBri);
        xSemaphoreGive(trava);
        if (c == LV_EVENT_RELEASED) {
          if (timerEnvio) lv_timer_del(timerEnvio), timerEnvio = nullptr;
          enviaLuz(true);
        } else {
          atualizaLuz();
          agendaEnvio();
        }
      },
      LV_EVENT_ALL, nullptr);

  gradePresets = lv_obj_create(dir);
  lv_obj_remove_style_all(gradePresets);
  lv_obj_set_size(gradePresets, LV_PCT(100), 60);
  lv_obj_set_flex_flow(gradePresets, LV_FLEX_FLOW_ROW_WRAP);
  lv_obj_set_flex_align(gradePresets, LV_FLEX_ALIGN_SPACE_EVENLY, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
  lv_obj_set_style_pad_row(gradePresets, 10, 0);
  lv_obj_clear_flag(gradePresets, LV_OBJ_FLAG_SCROLLABLE);
}

static void abreLuz(int i) {
  // A roda de cores usa emprestado o espaco da capa da musica (120x120, 28,8 KB): reservar memoria propria
  // deixava o Wi-Fi sem folga. Ao sair, a capa e pedida de novo ao MQTT.
  discoPx = capaEmprestada();
  if (!discoPx) return;
  discoDsc.data = (const uint8_t *)discoPx;
  luzIdx = i;
  xSemaphoreTake(trava, portMAX_DELAY);
  Botao b = botoes[i];
  xSemaphoreGive(trava);
  desenhaDisco(b);
  refazPresets(b);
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

// prioridade 0 (a mesma da tarefa ociosa): ler/ordenar a lista grande do HA nao pode deixar o nucleo 0
// sem a tarefa ociosa por segundos (o watchdog reiniciava a placa ao abrir a busca)
void casaInicia() { xTaskCreatePinnedToCore(tarefaHa, "ha", 12288, nullptr, tskIDLE_PRIORITY, nullptr, 0); }

void casaAbre() {
  if (!strlen(HA_URL)) erroHa = "Configure HA_URL e HA_TOKEN";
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
  if (ytChegou) aplicaYtResultados();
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

bool casaLuzAberta() { return luzIdx >= 0; }

void casaReconecta() {  // botao Reconectar: a tarefa do HA abre uma conexao nova e busca os estados ja
  pedeReconexao = true;
  refrescaJa = true;
}

void casaFecha() { mostra(nullptr); }
