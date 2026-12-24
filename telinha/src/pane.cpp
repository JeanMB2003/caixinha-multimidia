// O ESP32 guarda na flash onde estava quando reiniciou por pane ou travamento. Aqui isso vira uma linha de texto,
// que vai para caixinha/<NODE>/telinha/pane. Para ler: xtensa-esp32-elf-addr2line -pfiaC -e firmware.elf <enderecos>
#include "pane.h"

#include <esp_core_dump.h>

String paneTexto() {
  if (esp_core_dump_image_check() != ESP_OK) return "";
  auto *s = (esp_core_dump_summary_t *)calloc(1, sizeof(esp_core_dump_summary_t));
  if (!s) return "";
  String t;
  if (esp_core_dump_get_summary(s) == ESP_OK) {
    char b[24];
    t = String("{\"tarefa\":\"") + String(s->exc_task).substring(0, 15) + "\",\"programa\":\"";
    t += String((const char *)s->app_elf_sha256).substring(0, 16) + "\",\"onde\":\"";
    snprintf(b, sizeof(b), "%08lx", (unsigned long)s->exc_pc);
    t += b;
    for (uint32_t i = 0; i < s->exc_bt_info.depth && i < 16; i++) {
      snprintf(b, sizeof(b), " %08lx", (unsigned long)s->exc_bt_info.bt[i]);
      t += b;
    }
    t += "\"}";
  }
  free(s);
  return t;
}
