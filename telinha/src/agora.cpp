#include "agora.h"

#include <ArduinoJson.h>

#include "icones_tela.h"
#include "papel.h"

LV_FONT_DECLARE(fonte_11);
LV_FONT_DECLARE(fonte_14);
LV_FONT_DECLARE(icones_tela);
Agora agora;
static String ultimo;

bool agoraLe(const String &json) {
  JsonDocument d;
  if (json == ultimo || deserializeJson(d, json)) return false;
  ultimo = json;
  Agora n;
  n.clima = d["t"].is<int>();
  n.graus = d["t"] | 0;
  n.maxima = d["x"] | -99;
  n.minima = d["n"] | -99;
  n.umidade = d["u"] | -1;
  n.ceu = d["ceu"] | "";
  n.icone = d["i"] | "";
  n.alarme = d["al"] | "";
  n.alarmeDia = d["ald"] | "";
  n.camera = d["cam"] | "";
  n.cameraHora = d["ch"] | "";
  for (JsonObject o : d["dias"].as<JsonArray>()) n.dias.push_back({o["d"] | "", o["i"] | "", o["x"] | 0, o["n"] | 0});
  agora = n;
  return true;
}

static const struct { const char *nome, *ic; uint32_t cor; } CEU[] = {
    {"sol", IC_SOL, 0xF2A81D}, {"parcial", IC_PARCIAL, 0x3E8FD0}, {"nuvem", IC_NUVEM, 0x6B7F99}, {"chuva", IC_CHUVA, 0x2F6FE4},
    {"raio", IC_RAIO, 0x7F56D9}, {"lua", IC_LUA, 0x5A63C8}};
const char *agoraIcone(const String &i) { for (auto &c : CEU) if (i == c.nome) return c.ic; return IC_NUVEM; }
uint32_t agoraCor(const String &i) { for (auto &c : CEU) if (i == c.nome) return c.cor; return 0x6B7F99; }

static void ficha(lv_obj_t *pai, const char *ic, const String &txt, const String &extra) {
  lv_obj_t *f = lv_obj_create(pai);
  lv_obj_remove_style_all(f);
  lv_obj_clear_flag(f, LV_OBJ_FLAG_SCROLLABLE | LV_OBJ_FLAG_CLICKABLE);
  lv_obj_set_size(f, LV_SIZE_CONTENT, 24);
  lv_obj_set_style_radius(f, 12, 0);
  lv_obj_set_style_bg_color(f, T.f, 0);
  lv_obj_set_style_bg_opa(f, 190, 0);
  lv_obj_set_style_border_width(f, 1, 0);
  lv_obj_set_style_border_color(f, lv_color_white(), 0);
  lv_obj_set_style_border_opa(f, 34, 0);
  lv_obj_set_style_pad_hor(f, 9, 0);
  lv_obj_set_style_pad_column(f, 5, 0);
  lv_obj_set_flex_flow(f, LV_FLEX_FLOW_ROW);
  lv_obj_set_flex_align(f, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
  auto poe = [f](const lv_font_t *fonte, lv_color_t cor, const char *t) {
    lv_obj_t *l = lv_label_create(f);
    lv_obj_set_style_text_font(l, fonte, 0);
    lv_obj_set_style_text_color(l, cor, 0);
    lv_label_set_text(l, t);
    return l;
  };
  poe(&icones_tela, T.a, ic);
  poe(&fonte_14, lv_color_white(), txt.c_str());
  if (extra.length()) {
    lv_obj_t *l = poe(&fonte_11, T.t, extra.c_str());
    lv_point_t p;
    lv_txt_get_size(&p, extra.c_str(), &fonte_11, 0, 0, LV_COORD_MAX, LV_TEXT_FLAG_NONE);
    if (p.x > 74) {
      lv_obj_set_size(l, 74, fonte_11.line_height);
      lv_label_set_long_mode(l, LV_LABEL_LONG_DOT);
    }
  }
}

void agoraFichas(lv_obj_t *linha) {
  lv_obj_clean(linha);
  if (agora.clima) ficha(linha, agoraIcone(agora.icone), String(agora.graus) + "°", agora.maxima > -99 && agora.minima > -99 ? String(agora.maxima) + "° / " + String(agora.minima) + "°" : "");
  if (agora.alarme.length()) ficha(linha, IC_ALARME, agora.alarme, "");
  if (agora.camera.length()) {
    int p = agora.camera.indexOf(" · ");  // na ficha cabe so o que foi visto; o lugar fica na pagina Agora
    ficha(linha, IC_CAMERA, agora.cameraHora, p > 0 ? agora.camera.substring(0, p) : agora.camera);
  }
}
