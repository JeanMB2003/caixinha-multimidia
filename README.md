# Caixinha multimídia

Central de som e "multimídia de carro" para a casa, feita para uma **telinha touch em pé (720×1280)**.
Ela roda dentro de um **container LXC no Proxmox** e desenha **direto numa saída de vídeo real do host**
(o HDMI de uma placa de vídeo). Também dá para usá-la pelo **Moonlight**, no celular ou no PC, graças ao Sunshine.

Ela junta num lugar só:

- **Música:** YouTube Music, rádio (Shortwave), MPD e Music Assistant, e celular por Bluetooth.
- **Casa:** painel do Home Assistant, câmeras do Frigate com alertas e controle do Proxmox.
- **Uso no dia a dia:** apps (Chromium, Loja do Flathub), tela dividida e teclado virtual próprio.
- **Outros aparelhos:** modo descanso com relógio e o mouse/teclado do PC pelo Lan Mouse.

> Projeto pessoal, feito e testado num único equipamento (Proxmox 9 / Debian 13, GTX 1060, tela ELAN USB).
> Não é um instalador "aperte um botão": é um guia de como montar e os arquivos que funcionam hoje.
> Adapte os IPs, IDs de container e portas USB ao seu caso.

## Como está montado

```
 Proxmox (host)                                       Container LXC 106 "caixinha-multimidia"
 ───────────────────────────────────────────          ─────────────────────────────────────────────
 GPU NVIDIA ──(/run/estacoes/tela-nvidia/dri)──────►  /dev/dri  ─►  sway (wlroots, backend DRM) ─► HDMI
 Tela touch USB ─ udev ─ multimidia-input ─────────►  /dev/input + udev-inject ─► libinput no sway
 Placa de som USB ─────────────────────────────────►  /dev/snd  ─►  PipeWire / WirePlumber
 Bluetooth do host ─ /run/dbus ─────────────────────►  BlueZ do host (via D-Bus)
 hookscript tela-hook.sh ─ /run/estacoes/<grupo>/dono ►  a sessão troca entre HDMI e tela virtual
                                                      Sunshine ─► Moonlight (celular / PC)
                                                      Interface: GTK4 + gtk4-layer-shell (Python)
```

O container **não tem privilégios** e não roda udev. O host prepara os dispositivos e avisa o container
de cada "conectou/desconectou". Os detalhes estão em [docs/arquitetura.md](docs/arquitetura.md).

## Guias

| Guia | Para quê |
|---|---|
| [docs/arquitetura.md](docs/arquitetura.md) | Como a tela, o toque, o som e o Bluetooth chegam ao container |
| [docs/host-proxmox.md](docs/host-proxmox.md) | **O que fazer no host:** driver, regras udev, scripts, config do LXC |
| [docs/container.md](docs/container.md) | Criar o container, instalar os pacotes, copiar a interface e os serviços |
| [docs/funcionalidades.md](docs/funcionalidades.md) | Tudo o que já funciona, tela por tela |
| [docs/extensao-chrome.md](docs/extensao-chrome.md) | Extensão "Tocar na Caixinha": manda o YouTube do PC para a caixinha |
| [docs/problemas-conhecidos.md](docs/problemas-conhecidos.md) | Armadilhas encontradas e como foram resolvidas |
| [CREDITOS.md](CREDITOS.md) | Os projetos que tornam isto possível, e agradecimentos |

## O que tem neste repositório

```
ct/                 arquivos de DENTRO do container, no mesmo caminho em que ficam lá
  opt/multimidia/       a interface (multimidia.py e módulos *_ui.py)
  opt/caixinha-bt/      ponte Bluetooth/MQTT com o Home Assistant
  etc/multimidia/       sway.conf, sunshine.conf e configs (*.exemplo = preencha com os seus dados)
  etc/caixinha/         ambiente da sessão e MQTT
  etc/systemd/system/   serviços (sessão, PipeWire, Bluetooth, Lan Mouse, vigia do som)
  usr/local/bin, sbin/  scripts da sessão (tela, Sunshine, teclado, ações, udev-inject...)
  home/som/.config/     PipeWire, WirePlumber e Lan Mouse do usuário "som"
host/               arquivos do HOST Proxmox, no mesmo caminho em que ficam lá
  etc/udev/rules.d/     regras de entrada, tela, som e uinput
  usr/local/bin, sbin/  estacoes-*, multimidia-input, tela, lxc-tela (instalador de LXC com vídeo)
  var/lib/vz/snippets/  tela-hook.sh (hookscript do Proxmox)
  lxc-106.conf.exemplo  config do container
extensao-caixinha/  extensão do Chrome/Edge "Tocar na Caixinha"
```

**Segredos não vão para o git.** Tokens e senhas (Home Assistant, MQTT, Proxmox, Sunshine), a chave da
ponte da extensão e o PIN ficam só na caixinha. Aqui há apenas os arquivos `*.exemplo`.

**Papéis de parede:** as imagens são do ChromeOS (Google) e não vêm no repositório. O script
`/usr/local/sbin/baixar-papeis` baixa as 12 imagens da coleção "Colors" de
[pacman2108/wallpapers-chromeos](https://github.com/pacman2108/wallpapers-chromeos/tree/master/Colors)
para `/opt/multimidia/papeis/`. Também dá para usar as suas imagens ou uma foto sua em Ajustes › Papel de parede.

## Licença e créditos

O código deste repositório é do autor. Os programas usados (Sunshine, Moonlight, Lan Mouse, sway,
Home Assistant, Frigate e outros) têm cada um a sua licença e os seus autores: veja [CREDITOS.md](CREDITOS.md).
