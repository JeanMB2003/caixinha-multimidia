// O minimo do Arduino para compilar a Linha e o PubSubClient de verdade num PC.
#pragma once
#include <arpa/inet.h>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <functional>
#include <netinet/in.h>
#include <string>
#include <sys/ioctl.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
typedef bool boolean;
typedef uint8_t byte;
#define PROGMEM
#define PGM_P const char *
#define pgm_read_byte_near(p) (*(const uint8_t *)(p))
#define strnlen_P strnlen
inline uint32_t millis() { timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000 + t.tv_nsec / 1000000; }
inline void delay(uint32_t ms) { usleep(ms * 1000); }
inline void yield() { usleep(200); }
struct IPAddress { uint8_t b[4]; IPAddress() {} IPAddress(uint8_t a, uint8_t c, uint8_t d, uint8_t e) : b{a, c, d, e} {} };
struct Print { virtual size_t write(uint8_t) = 0; virtual size_t write(const uint8_t *, size_t) = 0; virtual ~Print() {} };
struct Stream : Print { virtual int available() = 0; virtual int read() = 0; virtual int peek() = 0; virtual void flush() = 0; };
struct Client : Stream {
  virtual int connect(IPAddress, uint16_t) = 0;
  virtual int connect(const char *, uint16_t) = 0;
  virtual int read(uint8_t *, size_t) = 0;
  using Stream::read;
  virtual void stop() = 0;
  virtual uint8_t connected() = 0;
  virtual operator bool() = 0;
};
struct Serial_ { template <class... A> void printf(const char *f, A... a) { ::printf(f, a...); fflush(stdout); } };
static Serial_ Serial;
