# Arquitetura: um container LXC com saída de vídeo real

O normal é um container LXC não ter tela. Aqui o container 106 desenha **direto no HDMI de uma placa de
vídeo do host**, recebe o **toque de uma tela USB** e toca som numa **placa USB**, tudo sem privilégios.
Cada peça abaixo resolve um pedaço disso.

## 1. Vídeo: a GPU entra no container por "grupo de tela"

- O host tem um mapa, `/etc/estacoes.conf`, que diz qual GPU, placa de som e porta USB pertencem a cada
  **grupo de tela**. Os grupos são as tags `tela-*` do container, por exemplo `tela-nvidia`.
- O `estacoes-sync`, chamado pelo udev e no boot, monta em `/run/estacoes/<grupo>/{dri,input,snd}` os nós de
  dispositivo daquele grupo. É um tmpfs com `dev`, porque o `/run` do host é `nodev`.
- O container monta essa pasta como `/dev/dri`. No `106.conf`:
  `lxc.mount.entry: /run/estacoes/tela-nvidia/dri dev/dri ...`
- Os nós da NVIDIA (`/dev/nvidia0`, `nvidiactl`, `nvidia-modeset`, `nvidia-uvm`) entram como `devN:` no
  `106.conf`. O serviço `nvidia-devices.service` garante que eles existam no boot.
- Dentro do container, `/usr/local/bin/multimidia-tela` escolhe a saída:
  - **HDMI**, se a tela está livre e há monitor ligado: sway com `WLR_BACKENDS=drm,libinput` e GBM/EGL da NVIDIA.
  - **Tela virtual**, se outro container do mesmo grupo está com o HDMI ou se não há monitor: sway `headless`,
    desenhando por software. A caixinha continua acessível pelo Moonlight.

### Rodízio do HDMI entre containers

`tela-hook.sh` é um hookscript do Proxmox: `pct set 106 --hookscript local:snippets/tela-hook.sh`.

- **Container sem a tag `compartilha-tela`:** quando liga, o hook desliga os outros containers do mesmo grupo.
- **Container com `compartilha-tela`, como a caixinha:** não é desligado. Ele só **solta** a tela, e a sessão
  vai para a tela virtual. Quando o outro container desliga, ele a **retoma**.

Quem é o dono da tela fica em `/run/estacoes/<grupo>/dono`, que o container vê em `/mnt/estacao/dono`.
O hook avisa o container chamando `/usr/local/sbin/tela-evento soltar|retomar`.

Quando um monitor é ligado ou desligado naquela GPU, a regra `98-multimidia-tela.rules` chama
`multimidia-tela-hotplug`, que refaz a sessão na saída certa.

## 2. Toque, teclado e mouse: udev no host e udev-inject no container

Dentro de um LXC sem privilégios **não roda udevd**, então o libinput do sway nunca fica sabendo quando um
dispositivo aparece. A solução tem três partes:

1. **`99-multimidia-input.rules` e `/usr/local/bin/multimidia-input`, no host**, criam em
   `/run/multimidia/input` os nós `eventN` que pertencem à caixinha. Eles têm o dono certo para o
   mapeamento de IDs do container (`100000:100996`):
   - os virtuais do Sunshine, criados por `/dev/uinput`, entram sempre;
   - os físicos entram só se a porta USB estiver mapeada para o grupo da caixinha, com
     `estacao usb <eventN> tela-nvidia`, e só enquanto a caixinha for dona da tela.
2. O container monta essa pasta como `/dev/input`.
3. **`udev-inject`, no container**, recebe as propriedades do dispositivo e as publica no netlink "udev",
   exatamente como o udevd faria. Assim o libinput enxerga a tela touch, o teclado e o mouse ao conectar
   e ao desconectar.

O sway roda com `LIBSEAT_BACKEND=noop` e `WLR_LIBINPUT_NO_DEVICES=1`. O `/run/udev` do host é montado
somente leitura, em `mnt/hostudev`.

> **Limite conhecido:** se o USB da tela touch reconecta, por mau contato ou porta sem energia, o toque pode
> parar até a sessão ser refeita. A interface mostra o aviso "USB desconectado".

## 3. Som

- A placa de som USB do grupo entra por `devN: /dev/snd/...` no `106.conf`.
- O PipeWire, o pipewire-pulse e o WirePlumber rodam como serviços do sistema com o usuário `som`
  (`caixinha-pipewire*.service`), com configs em `ct/home/som/.config/`.
- O `caixinha-som-vigia` reinicia o PipeWire quando a placa USB trava, e depois também o Sunshine.
- No host, `90-caixinha-kt-usb-audio.rules` chama `caixinha-som-reset.service` quando a placa reconecta.

## 4. Bluetooth

O container usa o **BlueZ do host** pelo D-Bus: `lxc.mount.entry: /run/dbus mnt/dbus-host`, com
`DBUS_SYSTEM_BUS_ADDRESS` apontando para lá em `/etc/caixinha/ambiente`. O `caixinha_bt.py` faz:

- o agente de pareamento;
- a ponte MQTT com o Home Assistant;
- a API local `127.0.0.1:8095` que a interface usa.

O celular aparece como player pelo `mpris-proxy`.

> Atenção: com esse ambiente, qualquer `systemctl`/`dbus` para o **próprio container** precisa sobrescrever
> `DBUS_SYSTEM_BUS_ADDRESS`.

## 5. Moonlight (Sunshine)

`multimidia-sunshine`, chamado pelo `sway.conf`, mantém o Sunshine vivo e captura a saída 0 do sway:
- com o HDMI em uso, o Moonlight vê a mesma imagem que está no HDMI;
- na tela virtual, ele é o único jeito de ver a caixinha.

O codificador é o NVENC, que usa `/dev/nvidia*` e não precisa do `cardN`. O teclado, o mouse e o toque do
Moonlight viram dispositivos virtuais por `/dev/uinput` e `/dev/uhid`, liberados por `60-uinput-containers.rules`.

## 6. A interface

- `/opt/multimidia/multimidia.py` é o processo principal, em GTK4 com `gtk4-layer-shell`. O sway o inicia por
  `multimidia-ui`, um laço que o religa em 1 s se ele cair.
- A barra, os painéis, os avisos e o teclado são janelas *layer-shell*.
- Os apps de fora, como Chromium, YouTube Music e Flatpaks, são janelas normais que o sway coloca em
  tela cheia ou numa das metades da tela dividida.
- Testes e automação usam a ação D-Bus `br.casa.multimidia`, `Activate abrir ['<ação>']`, ou
  `/usr/local/bin/multimidia-acao`.

Os módulos principais:

| Arquivo | O que faz |
|---|---|
| `multimidia.py` | Janela principal, barra, tela dividida, transições, avisos, ponte HTTP da extensão, vigias (USB, Lan Mouse, atividade) |
| `rapida_ui.py` | Barra nova, central de ações rápidas, painel "+N" dos apps, menus e diálogos |
| `ajustes_ui.py` | Ajustes no estilo Android (som, tela, notificações, segurança/PIN, descanso...) |
| `descanso.py` | Modo descanso (relógio grande, anti-burn-in, escuro, brilho noturno) |
| `frigate_cam.py` | App Câmeras, vídeo ao vivo (go2rtc/RTSP), PTZ por MQTT |
| `notificacoes.py` | Notificações do HA e detecções do Frigate (MQTT) |
| `casa_ha.py`, `casa_ui.py` | Painel Casa (Home Assistant por WebSocket) |
| `drawer_ui.py`, `apps_central.py` | Gaveta e grade de apps (arquivos .desktop e Flatpak) |
| `teclado.py`, `im_wayland.py`, `protocolos/` | Teclado virtual próprio (input-method-v2) |
| `conexoes_ui.py` | App Conexões: edita os `.env` (HA, Frigate, MQTT, Lan Mouse...) |
| `sistema_ui.py` | Containers e VMs do Proxmox pela API |
| `papel_ui.py`, `tema.py`, `brilho.py` | Papel de parede, tema claro/escuro/noturno, brilho |
| `links_ui.py`, `lixeira_ui.py`, `appinfo_ui.py`, `arrasta_tela.py` | Links, desinstalar, informações do app, arrastar app para meia tela |
