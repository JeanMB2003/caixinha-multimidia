// Imita o WiFiClient do ESP32: o write() e o mesmo (10 tentativas de 1 s), sobre um soquete comum.
#pragma once
#include "Arduino.h"
struct WiFiClient : Client {
  int s = -1;
  int fd() { return s; }
  int connect(IPAddress ip, uint16_t porta) override {
    stop();
    s = socket(AF_INET, SOCK_STREAM, 0);
    int pouco = 5760;  // como o do ESP32
    setsockopt(s, SOL_SOCKET, SO_SNDBUF, &pouco, sizeof pouco);
    setsockopt(s, SOL_SOCKET, SO_RCVBUF, &pouco, sizeof pouco);
    sockaddr_in a{};
    a.sin_family = AF_INET, a.sin_port = htons(porta), memcpy(&a.sin_addr, ip.b, 4);
    if (::connect(s, (sockaddr *)&a, sizeof a)) return stop(), 0;
    return 1;
  }
  int connect(const char *, uint16_t p) override { return connect(IPAddress(127, 0, 0, 1), p); }
  size_t write(uint8_t b) override { return write(&b, 1); }
  size_t write(const uint8_t *p, size_t n) override {
    size_t foi = 0;
    for (int tenta = 10; tenta && s >= 0;) {
      fd_set f; FD_ZERO(&f); FD_SET(s, &f);
      timeval t = {1, 0};
      tenta--;
      if (select(s + 1, nullptr, &f, nullptr, &t) < 0) return 0;
      if (!FD_ISSET(s, &f)) continue;
      int r = send(s, p + foi, n - foi, MSG_DONTWAIT | MSG_NOSIGNAL);
      if (r > 0) { foi += r; if (foi >= n) break; tenta = 10; }
      else if (r < 0 && errno != EAGAIN) { stop(); break; }
    }
    return foi;
  }
  int available() override { int n = 0; return s < 0 || ioctl(s, FIONREAD, &n) < 0 ? 0 : n; }
  int read() override { uint8_t b; return s >= 0 && recv(s, &b, 1, MSG_DONTWAIT) == 1 ? b : -1; }
  int read(uint8_t *p, size_t n) override { return recv(s, p, n, MSG_DONTWAIT); }
  int peek() override { return -1; }
  void flush() override {}
  void stop() override { if (s >= 0) close(s); s = -1; }
  uint8_t connected() override {
    if (s < 0) return 0;
    uint8_t b;
    int r = recv(s, &b, 1, MSG_DONTWAIT | MSG_PEEK);
    if (r > 0 || (r < 0 && errno == EAGAIN)) return 1;
    return stop(), 0;
  }
  operator bool() override { return s >= 0; }
};
