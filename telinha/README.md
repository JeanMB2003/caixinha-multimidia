# Telinha (ESP32)

Controle remoto com tela para a caixinha, numa **ESP32-2432S028R** ("Cheap Yellow Display": ILI9341 320×240 +
toque resistivo XPT2046). Ela não espelha a tela da central (isso é o Moonlight). Ela desenha a própria
interface em LVGL e conversa com o `caixinha_bt.py` pelo **servidor de mensagens da própria caixinha** (MQTT). As luzes vêm do Tuya Local, também pela caixinha. Não usa o Home Assistant.

- **Início:** faixa tocando, artista, reprodutor e **capa** (120×120), ⏮ ⏯ ⏭. Sem nada tocando, mostra relógio e data.
- **Bluetooth:** estado, visível para parear, procurar, desconectar e lista de aparelhos (toque = parear/conectar).
- **Ajustes:** saída de áudio, saída do MPD e informações de rede.
- **Barra de baixo:** HOME, VOL −/+, Bluetooth, Ajustes.
- **PIN de pareamento Bluetooth:** a janela aparece por cima de tudo, com Parear/Recusar.

## Gravar

1. `cp include/config.exemplo.h include/config.h` e preencha o Wi-Fi, o MQTT (usuário e senha de `/etc/caixinha/mqtt.env`; o endereço é o da
   caixinha na rede) e a `CASA_CHAVE`, igual à de `/var/lib/multimidia/telinha/casa.chave` na caixinha (sem esse arquivo a porta não existe).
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
- **Agora** (`src/agora.cpp`): tempo, despertador e última câmera embaixo do relógio; um toque abre a página, com três dias.
  Os dados vêm de `telinha_agora.py`, em `telinha/agora`.
- `pio run -e telinha-teste`: versão com print da tela e toque simulado por MQTT, só para testes.
- Medido: 95 KB livres, mínimo de 83 KB depois de 10 trocas de tema seguidas.

## Visual de 22/12/2026 (igual ao app e à caixinha novos)

- Cartões de vidro com cantos mais redondos, barra de baixo como a da caixinha, marca que desliza entre Início e Casa,
  títulos maiores.
- Passagens: saíram na versão de 23/12.
- O toque que acorda a tela do descanso só acorda: não aperta o que está embaixo.
- O miolo do desenho roda da memória rápida (`LV_ATTRIBUTE_FAST_MEM`): de 94 para 79 ms por quadro grande. Passagens de tela
  cheia duram 320 ms, para terem quadros suficientes.

## Versão de 23/12/2026 (junto com a caixinha)

- Sem animações: tudo aparece na hora. Abrir uma tela desenha até 4 vezes menos.
- O volume de baixo não tem mais a barra preenchida: só o número.
- Busca do YouTube: toca a música tocada. Com o YT Music fechado, a caixinha o abre sozinha na barra. Resposta de outra busca é ignorada e a lista não troca com o dedo na tela.
- Papel de parede sempre parado, do tema da caixinha (também quando o dela é animado).
- Modo Música (`src/modo_musica.cpp`): Disco, Montanhas, Barras e Líquido, paradas. Tocar na capa abre; um toque mostra os botões; arrastar troca a cena.
- Junto com a caixinha: descanso, Modo Música, cena e avisos entram e saem nas duas. Em Ajustes > Esta telinha, o descanso "Junto" pode virar um tempo próprio.
- Se faltar memória ou o programa parar por 40 s, a placa reinicia sozinha; o `telinha/diag` conta onde foi, em `trava`.

| Tópico | O que leva |
|---|---|
| `telinha/central` | como a caixinha está: `{"descanso": 0, 1 ou 2, "musica": bool, "cena": 0 a 3, "som": "ip:porta"}`. Em `som` (UDP) a telinha pede o ritmo da música: manda `ritmo` 1 vez por segundo e recebe 64 bytes, até 30 vezes por segundo, para mexer as quatro cenas |
| `telinha/aviso` | aviso na tela dela (`id`, `titulo`, `texto`, `cor`, `cam`) ou `{"fecha": id}` |
| `telinha/set` | o que a pessoa fez aqui: `musica`, `cena`, `descanso`, `aviso_fecha` |

## Casa pelo Tuya Local (23/12/2026)

- A Casa fala com a caixinha na porta 8096 (`casa_pc.telinha`), com a chave dela: ler os botões, buscar, ligar, ajustar e trocar o nome.
- Vai um ajuste por pedido (brilho, temperatura ou cor): é o que o motor aceita.
- O nome é um só, o do Tuya Local. **Trocar o nome** aqui muda em todas as telas; se não der, aparece o motivo.
- Duas colunas, com ícone, nome e estado em linha. Tocar em "1 de 2" ou arrastar troca a página. Segurar abre o menu.
- Lâmpada: barras de brilho, temperatura e cor, sem a roda, que usava emprestada a memória da capa.
- "Adicionar" já mostra as luzes que faltam; tocar em cima abre o teclado.
- Duas falhas seguidas mostram "A caixinha não respondeu"; ela tenta de novo sozinha.
- Avisos do Frigate: Frigate → servidor de mensagens da caixinha → tela dela → `telinha/aviso` e `telinha/camera/aviso`.

## Quando a rede emudece (23/12/2026)

- A conversa com a caixinha passa por `src/linha.h`: 3 s sem andar no meio de um envio ou de uma leitura derrubam a linha, e ela religa
  sozinha. Antes, cada envio parado prendia a placa por 10 s; com vários seguidos o vigia de 40 s reiniciava tudo.
- `telinha/diag` conta as `quedas` e o motivo da última. `telinha/pane` diz onde a placa estava na última pane (`src/pane.cpp`).
- Prova sem a placa (precisa de `g++`): `python3 testes/telinha/linha/prova.py <PubSubClient/src> telinha/src`.
