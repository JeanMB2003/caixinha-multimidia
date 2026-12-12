# Preparar o host Proxmox

Testado no Proxmox VE 9 (Debian 13), com uma GTX 1060 dedicada à caixinha, tela touch ELAN USB
e placa de som USB. Tudo abaixo roda como **root no host**. Os arquivos estão em `host/`, no mesmo caminho.

## 1. Driver da placa de vídeo

**NVIDIA:** instale o driver no host (pacote `nvidia-driver` do Debian ou o `.run` oficial) com o módulo
`nvidia-drm` em `modeset=1`. A versão das bibliotecas **dentro do container** precisa ser igual à do host.

```sh
echo "options nvidia-drm modeset=1" > /etc/modprobe.d/nvidia-drm.conf
cp host/etc/systemd/system/nvidia-devices.service /etc/systemd/system/
systemctl enable --now nvidia-devices.service   # cria /dev/nvidia* no boot, antes dos containers
```

**Intel/AMD:** basta o `/dev/dri` do grupo. Pule a parte da NVIDIA no `106.conf`.

## 2. Peças das "estações", ou grupos de tela

O jeito mais fácil é o instalador incluído, que só instala as peças do host e não cria container:

```sh
install -m755 host/usr/local/sbin/lxc-tela /usr/local/sbin/
lxc-tela --simular     # mostra o que faria
lxc-tela --so-base     # instala estacoes-sync, estacao, estacoes-inject, tela, hookscript, regras udev
```

Para fazer à mão, copie os arquivos de `host/`:

```sh
install -m755 host/usr/local/bin/{estacao,estacoes-sync,estacoes-inject,majors-dinamicos,tela} /usr/local/bin/
cp host/etc/udev/rules.d/{50-usb-sem-autosuspend,60-uinput-containers,99-estacoes}.rules /etc/udev/rules.d/
cp host/etc/systemd/system/estacoes.service /etc/systemd/system/
install -m755 host/var/lib/vz/snippets/tela-hook.sh /var/lib/vz/snippets/
udevadm control --reload && systemctl enable --now estacoes.service
```

Depois, crie o mapa `/etc/estacoes.conf`. Há um modelo em `host/etc-estacoes.conf.exemplo`.

```
dri   pci-0000:01:00.0           tela-nvidia   # a GPU da caixinha
input pci-0000:02:00.0-usb-0:3   tela-nvidia   # a porta USB da tela touch
padrao host                                    # entrada sem mapa fica só no Proxmox
```

Para descobrir o endereço PCI e a porta USB, use `lspci` e o próprio `estacao`, que lista os dispositivos
de entrada com a porta e o grupo de cada um. Para mapear uma porta: `estacao usb event5 tela-nvidia`.

## 3. Entrada da caixinha: toque, teclado e mouse

```sh
install -m755 host/usr/local/bin/{multimidia-input,multimidia-tela-hotplug} /usr/local/bin/
cp host/etc/udev/rules.d/{99-multimidia-input,98-multimidia-tela}.rules /etc/udev/rules.d/
cp host/etc/systemd/system/{multimidia-input,multimidia-input-sync}.service \
   host/etc/systemd/system/multimidia-input-dono.path /etc/systemd/system/
udevadm control --reload
systemctl enable --now multimidia-input.service multimidia-input-dono.path
```

O `multimidia-input` usa `MULTIMIDIA_CT=106` e `MULTIMIDIA_GRUPO=tela-nvidia` por padrão. Se o seu
container ou grupo for outro, mude as duas variáveis no início do script e no `multimidia-tela-hotplug`.

## 4. Som

A placa USB precisa entrar no container pelo número do card no host, como `/dev/snd/controlC3` e
`/dev/snd/pcmC3D0p`. Veja o número em `cat /proc/asound/cards`.

Opcional: a regra `90-caixinha-kt-usb-audio.rules` com `caixinha-som-reset.service` e `/usr/local/sbin/caixinha-som-reset`
reinicia o som do container quando a placa reconecta. Troque o `idVendor`/`idProduct` pelos da sua placa,
que aparecem no `lsusb`.

## 5. Bluetooth

O container usa o BlueZ do host. Deixe o `bluetooth.service` ativo no host. O `106.conf` monta o
`/run/dbus` do host e libera o D-Bus no AppArmor (`lxc.apparmor.raw: dbus,`).

## 6. O container

Use `host/lxc-106.conf.exemplo` como base para `/etc/pve/lxc/106.conf`. Os pontos importantes:

| Linha | Para quê |
|---|---|
| `unprivileged: 1`, `features: nesting=1` | Container sem privilégios; nesting para o Flatpak |
| `lxc.idmap ...` | O usuário `som` (2000) e os grupos `audio` (44) e `render` (992 → 993) iguais no host e no container |
| `devN: /dev/snd/...` | A placa de som do grupo |
| `devN: /dev/nvidia*`, `/dev/uinput`, `/dev/uhid` | GPU NVIDIA; dispositivos virtuais do Sunshine |
| `lxc.mount.entry: /run/estacoes/tela-nvidia/dri dev/dri` | A GPU do grupo |
| `lxc.mount.entry: /run/estacoes/tela-nvidia mnt/estacao` | O arquivo `dono`, para saber de quem é o HDMI |
| `lxc.mount.entry: /run/multimidia/input dev/input` | Toque, teclado e mouse da caixinha |
| `lxc.mount.entry: /run/udev mnt/hostudev` (ro) | Banco do udev do host, para o libinput |
| `lxc.mount.entry: /run/dbus mnt/dbus-host` | Bluetooth do host |
| `lxc.cgroup2.devices.allow: c 226/13/89/506:*` | DRM, input, i2c (brilho DDC) e nvidia-uvm |
| `tags: tela-nvidia;compartilha-tela` | Grupo de tela; solta o HDMI em vez de ser desligado |
| `hookscript: local:snippets/tela-hook.sh` | Rodízio do HDMI |

> O número do `nvidia-uvm` (aqui `506`) é dinâmico. O `majors-dinamicos`, que roda pelo `estacoes.service`,
> corrige a linha `devices.allow` no boot quando ele muda.

Para mapear o usuário 2000 e os grupos, o host precisa de `root:2000:1` em `/etc/subuid` e de
`root:44:1` e `root:993:1` em `/etc/subgid`.

## 7. Conferir

```sh
ls -l /run/estacoes/tela-nvidia/dri /run/multimidia/input   # GPU e entradas do grupo
estacao                                                    # portas USB e grupos
tela                                                       # containers de cada grupo de tela
tail /var/log/tela-hook.log /var/log/multimidia-input.log
```
