# Créditos e agradecimentos

A caixinha é uma montagem de peças feitas por muita gente. O código deste repositório é só a cola e a
interface. O trabalho pesado é dos projetos abaixo, e os direitos são dos seus autores, cada projeto com a
sua licença, publicada no respectivo repositório.

**Obrigado a todas as pessoas que mantêm esses projetos abertos.**

## O que faz a caixinha existir

| Projeto | Para que serve aqui | Onde |
|---|---|---|
| **Lan Mouse**, de Ferdinand Schober (feschber) e colaboradores | O mouse e o teclado do PC passam para a caixinha pela borda da tela, como se fossem um só computador | https://github.com/feschber/lan-mouse |
| **Sunshine**, da LizardByte | Transmite a tela da caixinha, com o NVENC da placa de vídeo, e recebe o toque | https://github.com/LizardByte/Sunshine |
| **Moonlight**, do projeto moonlight-stream | O cliente no celular ou no PC para ver e tocar na caixinha | https://github.com/moonlight-stream |
| **Home Assistant**, da Open Home Foundation e da comunidade | Automação da casa, painel Casa, notificações e entidades da caixinha por MQTT | https://www.home-assistant.io |
| **Frigate NVR**, de Blake Blackshear e colaboradores | Câmeras, detecção de pessoa, carro e moto, gravações e o go2rtc | https://frigate.video · https://github.com/blakeblackshear/frigate |
| **go2rtc**, de Alexey Khit (AlexxIT) | Os streams RTSP das câmeras que a caixinha mostra ao vivo | https://github.com/AlexxIT/go2rtc |
| **Proxmox VE**, da Proxmox Server Solutions | O host, os containers LXC e a API do app Sistema | https://www.proxmox.com |
| **LXC / Incus**, do projeto Linux Containers | Os containers | https://linuxcontainers.org |
| **sway** e **wlroots** | O compositor Wayland que desenha no HDMI ou na tela virtual | https://swaywm.org · https://gitlab.freedesktop.org/wlroots |
| **GTK 4**, do projeto GNOME | Toda a interface | https://gtk.org |
| **gtk4-layer-shell**, de William Wold (wmww) | Barra, painéis, avisos e teclado como camadas do Wayland | https://github.com/wmww/gtk4-layer-shell |
| **PyGObject** e **pycairo** | GTK e Cairo no Python | https://pygobject.gnome.org |
| **pywayland** | O teclado virtual (input-method-v2) | https://github.com/flacjacket/pywayland |
| **PipeWire** e **WirePlumber** | Som, mixagem e Bluetooth A2DP | https://pipewire.org |
| **BlueZ** | Bluetooth, pareamento e `mpris-proxy` | https://www.bluez.org |
| **MPD**, Music Player Daemon | Saída de áudio do Music Assistant | https://www.musicpd.org |
| **Music Assistant** | Música da casa pelo Home Assistant | https://music-assistant.io |
| **YouTube Music Desktop App**, de th-ch e pear-devs | O app de música e o plugin API Server usado pela busca e pela extensão | https://github.com/pear-devs/pear-desktop |
| **Shortwave**, de Felix Häcker | O app de rádio (radio-browser.info) | https://gitlab.gnome.org/World/Shortwave |
| **Qt 6 e PySide6**, da The Qt Company | A interface da 2.0 | https://www.qt.io |
| **Electron** | O app do Windows | https://www.electronjs.org |
| **Tuya Local** (make-all) | O catálogo de aparelhos do motor Tuya foi gerado a partir das definições dele | https://github.com/make-all/tuya-local |
| **TinyTuya** | A conversa com os aparelhos Tuya pela rede | https://github.com/jasonacox/tinytuya |
| **Ollama** | Roda a IA local do Quíron | https://ollama.com |
| **SearXNG** | A busca na internet do Quíron | https://github.com/searxng/searxng |
| **LVGL** e **TFT_eSPI** | A tela da telinha ESP32 | https://lvgl.io · https://github.com/Bodmer/TFT_eSPI |
| **Eclipse Paho MQTT** | Python ↔ broker MQTT | https://eclipse.dev/paho |
| **Mosquitto**, da Eclipse | O broker MQTT, pelo app do Home Assistant | https://mosquitto.org |
| **GStreamer** e **FFmpeg/libav** | O vídeo das câmeras | https://gstreamer.freedesktop.org · https://ffmpeg.org |
| **Chromium** | O navegador | https://www.chromium.org |
| **Flatpak**, **Flathub** e **GNOME Software** | A Loja e os apps instalados nela | https://flatpak.org · https://flathub.org |
| **swayidle**, **grim**, **wtype** e **wf-recorder** | Detecção de inatividade, capturas, digitação em apps de fora e gravações de teste | — |
| **Material Design Icons**, do Pictogrammers, e **Material Symbols/Icons**, do Google | Os ícones da interface e do painel Casa | https://pictogrammers.com · https://fonts.google.com/icons |
| **Noto Fonts**, do Google | A fonte da interface | https://fonts.google.com/noto |
| **Debian** | O sistema base do host e do container | https://www.debian.org |
| **NVIDIA** | O driver que permite desenhar e codificar na GTX 1060 dentro do LXC | — |

## Ideias e inspiração

- O visual de multimídia de carro, a barra no estilo do ChromeOS e os ajustes no estilo do Android foram
  inspirações de design. Nenhum código ou arte deles foi copiado.
- As comunidades do Proxmox, do Home Assistant e do Frigate, cujos fóruns e issues ajudaram a resolver boa parte
  dos problemas descritos em [docs/problemas-conhecidos.md](docs/problemas-conhecidos.md).

## O que não está incluído

- **Binários de terceiros**, como Lan Mouse, Sunshine, YouTube Music e o driver NVIDIA: baixe dos sites
  oficiais acima.
- **Papéis de parede:** são as imagens "Colors" do **ChromeOS**, do Google, e os direitos são do Google. Elas não
  ficam neste repositório: o script `ct/usr/local/sbin/baixar-papeis` as baixa da coleção publicada em
  https://github.com/pacman2108/wallpapers-chromeos. Obrigado a quem reuniu e publicou a coleção.

Se você é autor de algum desses projetos e quer que algo seja corrigido ou citado de outro jeito, abra uma
*issue*.
