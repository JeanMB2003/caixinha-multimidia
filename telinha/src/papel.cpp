#include "papel.h"

#include <Preferences.h>
#include <esp_partition.h>
#include <esp_rom_crc.h>

static constexpr uint32_t BLOCO = 4096, PALETA = 512;
struct Area {
  const char *nome;
  uint32_t base, cabe;
  uint32_t id, n;          // gravado e conferido
  uint32_t querId, querN;  // o que falta buscar
  uint32_t bloco, pedidoEm;
  uint8_t erros;
};
static Area areas[2] = {{"papel", 0, 0x13000}, {"minis", 0x13000, 0xD000}};
static const esp_partition_t *part;
static const uint8_t *flash;
static Preferences guarda;
static bool terminou = false;

static String chave(int q, const char *s) { return String(areas[q].nome) + s; }

void papelInicia() {
  guarda.begin("papel", false);
  part = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_SPIFFS, nullptr);
  if (!part || part->size < 0x20000) {
    part = nullptr;
    return;
  }
  spi_flash_mmap_handle_t h;
  const void *p;
  if (esp_partition_mmap(part, 0, 0x20000, SPI_FLASH_MMAP_DATA, &p, &h) != ESP_OK) {
    part = nullptr;
    return;
  }
  flash = (const uint8_t *)p;
  for (int q = 0; q < 2; q++) {
    Area &a = areas[q];
    uint32_t id = guarda.getUInt(chave(q, "_id").c_str(), 0), n = guarda.getUInt(chave(q, "_n").c_str(), 0);
    if (id && n > PALETA && n <= a.cabe && esp_rom_crc32_le(0, flash + a.base, n) == id) a.id = id, a.n = n;
  }
}

void papelQuer(int q, uint32_t id, uint32_t n) {
  Area &a = areas[q];
  if (!part || n > a.cabe) id = 0;
  if (a.querId == id && id) return;  // ja esta buscando essa
  a.querId = 0;
  if (id && a.id == id) return;
  if (!id) {
    a.id = 0;
    return;
  }
  a.querId = id, a.querN = n;
  a.bloco = a.pedidoEm = 0;
  a.erros = 0;
}

bool papelPronto(int q) { return areas[q].id != 0; }

// Cabecalho: area (1), zero (1), bloco (2), id (4). Os bytes vem em ordem pequena.
void papelBloco(const uint8_t *p, unsigned int n) {
  if (n <= 8 || p[0] > 1 || !part) return;
  Area &a = areas[p[0]];
  uint32_t k = p[2] | p[3] << 8, id = p[4] | p[5] << 8 | p[6] << 16 | (uint32_t)p[7] << 24;
  if (!a.querId || id != a.querId || k != a.bloco || !a.pedidoEm) return;
  uint32_t ini = k * BLOCO, tem = n - 8, devia = min(BLOCO, a.querN - ini);
  if (tem != devia) return;
  if (a.id) {  // a antiga deixa de valer antes de a primeira parte ser apagada
    a.id = 0;
    guarda.remove(chave(p[0], "_id").c_str());
    lv_obj_invalidate(lv_scr_act());
  }
  if (esp_partition_erase_range(part, a.base + ini, BLOCO) != ESP_OK ||
      esp_partition_write(part, a.base + ini, p + 8, tem) != ESP_OK)
    return;  // pede de novo quando vencer o prazo
  a.bloco++;
  a.pedidoEm = 0;
  if (a.bloco * BLOCO < a.querN) return;
  if (esp_rom_crc32_le(0, flash + a.base, a.querN) == a.querId) {
    a.id = a.querId, a.n = a.querN;
    a.querId = 0;
    guarda.putUInt(chave(p[0], "_id").c_str(), a.id);
    guarda.putUInt(chave(p[0], "_n").c_str(), a.n);
    terminou = true;
  } else if (++a.erros < 3) {
    a.bloco = 0;
  } else {
    a.querId = 0;  // nao insiste: cada volta gasta a flash. Fica so a cor do tema
  }
}

bool papelLoop(void (*pede)(const String &)) {
  for (int q = 0; q < 2; q++) {
    Area &a = areas[q];
    if (!a.querId) continue;
    if (!a.pedidoEm || millis() - a.pedidoEm > 4000) {
      a.pedidoEm = max(1UL, millis());
      pede(String(a.nome) + " " + String(a.querId) + " " + String(a.bloco));
    }
    break;  // uma imagem por vez
  }
  bool r = terminou;
  terminou = false;
  return r;
}

void papelDesenha(lv_draw_ctx_t *dc, int q, int x0, int y0, int w, int h, int linha0) {
  const Area &a = areas[q];
  if (!a.id) return;
  const lv_area_t *c = dc->clip_area, *b = dc->buf_area;
  int x1 = max<int>(c->x1, x0), x2 = min<int>(c->x2, x0 + w - 1), y1 = max<int>(c->y1, y0), y2 = min<int>(c->y2, y0 + h - 1);
  if (x1 > x2 || y1 > y2 || PALETA + (uint32_t)(linha0 + h) * w > a.n) return;
  uint16_t pal[256];  // a paleta na memoria rapida: so 512 bytes de pilha
  memcpy(pal, flash + a.base, PALETA);
  int larg = lv_area_get_width(b);
  for (int y = y1; y <= y2; y++) {
    const uint8_t *o = flash + a.base + PALETA + (linha0 + y - y0) * w + (x1 - x0);
    uint16_t *d = (uint16_t *)dc->buf + (y - b->y1) * larg + (x1 - b->x1);
    for (int x = x1; x <= x2; x++) *d++ = pal[*o++];
  }
}
