// O laco da telinha (conecta, le, publica) com o PubSubClient de verdade. ANTES=1: a linha como era.
// uso: prova <porta> <caso> <segundos>. Mostra quanto a volta mais longa demorou e o que chegou.
#include "linha.h"
#include <PubSubClient.h>
#include <signal.h>
#include <vector>
#ifdef ANTES
static WiFiClient linha;
#else
static Linha linha;
#endif
static PubSubClient mqtt(linha);
int main(int, char **v) {
  signal(SIGPIPE, SIG_IGN);
  std::string caso = v[2];
  uint32_t fim = millis() + atoi(v[3]) * 1000, tentou = 0, ultPub = millis(), pior = 0;
  static int fotos = 0, curtas = 0, ligou = 0;
  static uint32_t ultCurta = 0;
  mqtt.setServer(IPAddress(127, 0, 0, 1), atoi(v[1]));
  mqtt.setBufferSize(16 * 1024);
#ifdef ANTES
  mqtt.setKeepAlive(30);
#else
  mqtt.setKeepAlive(15), mqtt.setSocketTimeout(4);
#endif
  mqtt.setCallback([](char *t, uint8_t *p, unsigned n) {
    bool certo = true;
    if (!strcmp(t, "foto")) { for (unsigned i = 0; i < n; i++) certo &= p[i] == (uint8_t)(i * 7); fotos += certo && n == 12000; }
    else if (!strcmp(t, "curta")) curtas++, ultCurta = millis();
  });
  uint32_t t0 = millis();
  static uint8_t faixa[7680];
  bool pediu = false;
  while (millis() < fim) {
    uint32_t a = millis();
    if (!mqtt.connected() && (!tentou || a - tentou > 10000)) {
      tentou = a;
      if (mqtt.connect("t", "u", "s")) { ligou++; for (int i = 0; i < 20; i++) if (!mqtt.subscribe("x")) break; }
    }
#ifndef ANTES
    linha.vez();
#endif
    mqtt.loop();
    if (a - ultPub > 2000 && mqtt.connected()) ultPub = a, mqtt.publish("diag", "0123456789");
    if (caso == "envio" && !pediu && a - t0 > 1500) {  // a foto da tela: 20 faixas numa volta so
      pediu = true;
      for (int i = 0; i < 20 && mqtt.connected(); i++) mqtt.beginPublish("print", 7680, false), mqtt.write(faixa, 7680), mqtt.endPublish();
    }
    uint32_t d = millis() - a;
    if (d > pior) pior = d;
    delay(5);
  }
  printf("RESULTADO {\"volta_ms\":%u,\"fotos\":%d,\"curtas\":%d,\"ultima_curta_s\":%.1f,\"ligou\":%d}\n", pior, fotos, curtas, ultCurta ? (ultCurta - t0) / 1000.0 : -1, ligou);
}
