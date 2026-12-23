# Telinha (ESP32)

Controle remoto com tela para a caixinha, numa **ESP32-2432S028R** ("Cheap Yellow Display": ILI9341 320×240 +
toque resistivo XPT2046). Ela não espelha a tela da central (isso é o Moonlight). Ela desenha a própria
interface em LVGL e conversa com o `caixinha_bt.py` pelo **broker MQTT do Home Assistant**.

- **Início:** faixa tocando, artista, reprodutor e **capa** (120×120), ⏮ ⏯ ⏭. Sem nada tocando, mostra relógio e data.
- **Bluetooth:** estado, visível para parear, procurar, desconectar e lista de aparelhos (toque = parear/conectar).
- **Ajustes:** saída de áudio, saída do MPD e informações de rede.
- **Barra de baixo:** HOME, VOL −/+, Bluetooth, Ajustes.
- **PIN de pareamento Bluetooth:** a janela aparece por cima de tudo, com Parear/Recusar.

## Gravar

1. `cp include/config.exemplo.h include/config.h` e preencha o Wi-Fi e o MQTT (os mesmos de `/etc/caixinha/mqtt.env`).
   O `config.h` não vai para o git.
2. Com o [PlatformIO](https://platformio.org/) (`pip install platformio`), com a placa no USB, rode `pio run -t upload`.
3. Para ver o log, use `pio device monitor`. Cada toque mostra `[toque] cru X,Y -> x,y`. Se o toque sair deslocado,
   ajuste `TOQUE_*` no `config.h`.

Se a tela ficar com as cores trocadas ou em branco, troque `ILI9341_2_DRIVER` por `ST7789_DRIVER` no
`platformio.ini`. Algumas versões da placa (com 2 USB) vêm com ST7789.

## Tópicos usados (`caixinha/<NODE>/`)

| Lê | Escreve |
|---|---|
| `faixa` (JSON), `capa` (JPEG), `pin` (JSON), `volume`, `bluetooth`, `saida`, `mpd`, `visivel`, `disponivel` | `midia/set`, `volume/set`, `saida/set`, `mpd/set`, `visivel/set`, `procurar`, `desconectar`, `parear/set`, `pin/set` |

As listas de aparelhos e de saídas vêm das configurações do Discovery (`homeassistant/select/<NODE>/{parear,saida}/config`).

## Fontes

As fontes embutidas do LVGL só têm ASCII. Por isso `src/fontes/` é gerado a partir da Montserrat (OFL), com acentos:
`python ferramentas/gera_fontes.py <pasta com Montserrat-*.ttf> src/fontes`.

## Versão de 20/12/2026 (visual da caixinha)

- **Papel de parede e cores** vêm da caixinha (`telinha.py` e `telinha_tema.py` em `/opt/caixinha-bt/`). As imagens chegam
  prontas (256 cores) em blocos de 4 KB e ficam na área `spiffs` da flash (128 KB), lidas direto dela: não usam memória.
- **Ajustes**: cada página é criada ao abrir e apagada ao sair.
- **Câmera**: JPEG 320x180 decodificado direto para a tela, sem guardar a imagem.
- **Wi-Fi**: procura todos os pontos e liga no mais forte.
- Tópicos novos em `caixinha/<node>/telinha/`: `tema`, `bloco`, `voz`, `voz/lidas`, `ajustes`, `camera`, `camera/aviso`, `set`.
- **Ao ligar**: sete barras de música viram a caixinha, enquanto o Wi-Fi conecta. Um anel revela o início (`src/abertura.cpp`).
- **Papel que se mexe**: as cores andam pelo papel, uma faixa por vez (`src/papel.cpp`). Segue a opção da caixinha.
- **Agora** (`src/agora.cpp`): tempo, despertador e última câmera embaixo do relógio; um toque abre a página, com três dias.
  Os dados vêm de `telinha_agora.py`, em `telinha/agora`.
- `pio run -e telinha-teste`: versão com print da tela e toque simulado por MQTT, só para testes.
- Medido: 95 KB livres, mínimo de 83 KB depois de 10 trocas de tema seguidas.

## Visual de 22/12/2026 (igual ao app e à caixinha novos)

- Cartões de vidro com cantos mais redondos, barra de baixo como a da caixinha, marca que desliza entre Início e Casa,
  volume que enche a barra, títulos maiores.
- Passagens: páginas e grupos deslizam, a capa e o título trocam com movimento, a luz da tela baixa devagar antes do descanso.
- O toque que acorda a tela do descanso só acorda: não aperta o que está embaixo.
- O miolo do desenho roda da memória rápida (`LV_ATTRIBUTE_FAST_MEM`): de 94 para 79 ms por quadro grande. Passagens de tela
  cheia duram 320 ms, para terem quadros suficientes.
