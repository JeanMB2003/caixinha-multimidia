// A linha com o servidor de mensagens, sem esperas longas.
// O WiFiClient insiste 10 s em cada envio quando a rede emudece, e a biblioteca do MQTT, se uma mensagem para no
// meio, volta a ler do ponto errado. Nos dois casos a placa inteira ficava parada. Aqui, sem andar por PARADA_MS,
// a linha cai na hora: o conectaMqtt() liga de novo e o que e retido chega outra vez.
#pragma once
#include <Client.h>
#include <WiFiClient.h>
#ifdef ARDUINO
#include <lwip/sockets.h>
#endif

class Linha : public Client {
 public:
  static constexpr uint32_t PARADA_MS = 3000, TOTAL_MS = 12000;
  uint32_t quedas = 0;
  const char *queda = "";  // por que caiu da ultima vez: "envio" ou "leitura"

  void vez() { lendo = false; }  // antes de cada mqtt.loop(): o proximo byte comeca uma mensagem

  int available() override {
    int n = c.available();
    if (n > 0) return n;
    if (lendo && millis() - andou > PARADA_MS) cai("leitura");
    return 0;
  }
  int read() override {
    int b = c.read();
    if (b < 0) return b;
    andou = millis();
    if (!lendo) lendo = true, comecou = andou;
    if (andou - comecou > TOTAL_MS) cai("leitura");
    return b;
  }
  size_t write(const uint8_t *p, size_t n) override {
    uint32_t ini = millis(), ult = ini;
    size_t foi = 0;
    while (foi < n) {
      int f = c.fd();
      if (f < 0) return foi;
      if (millis() - ult > PARADA_MS || millis() - ini > TOTAL_MS) {
        cai("envio");
        return foi;
      }
      fd_set s;
      FD_ZERO(&s);
      FD_SET(f, &s);
      struct timeval t = {0, 200000};
      if (select(f + 1, nullptr, &s, nullptr, &t) <= 0) continue;
      int r = send(f, p + foi, n - foi, MSG_DONTWAIT);
      if (r > 0) foi += r, ult = millis();
      else if (r < 0 && errno != EAGAIN) {
        cai("envio");
        return foi;
      } else delay(5);
    }
    return foi;
  }
  size_t write(uint8_t b) override { return write(&b, 1); }
  int connect(IPAddress ip, uint16_t porta) override { return lendo = false, c.connect(ip, porta); }
  int connect(const char *host, uint16_t porta) override { return lendo = false, c.connect(host, porta); }
  int read(uint8_t *p, size_t n) override { return c.read(p, n); }
  int peek() override { return c.peek(); }
  void flush() override { c.flush(); }
  void stop() override { lendo = false, c.stop(); }
  uint8_t connected() override { return c.connected(); }
  operator bool() override { return (bool)c; }

 private:
  WiFiClient c;
  bool lendo = false;
  uint32_t andou = 0, comecou = 0;
  void cai(const char *por) {
    quedas++, queda = por;
    Serial.printf("[linha] parada no %s: religando\n", por);
    stop();
  }
};
