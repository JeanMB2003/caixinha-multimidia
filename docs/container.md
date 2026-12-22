# Montar o container da caixinha

Antes, prepare o host: [host-proxmox.md](host-proxmox.md).

## 1. Criar o container

Debian 13 (trixie), sem privilégios, com uns 16 GB de disco, 3 GB de RAM e 4 núcleos:

```sh
pct create 106 local:vztmpl/debian-13-standard_*.tar.zst --hostname caixinha-multimidia \
  --unprivileged 1 --features nesting=1 --cores 4 --memory 3072 --swap 512 \
  --rootfs local-lvm:16 --net0 name=eth0,bridge=vmbr0,ip=192.168.0.104/24,gw=192.168.0.1 --onboot 1
```

Depois, acrescente ao `/etc/pve/lxc/106.conf` as linhas de dispositivos, montagens, `idmap`, tags e hookscript
de `host/lxc-106.conf.exemplo`, explicadas em [host-proxmox.md](host-proxmox.md#6-o-container).

## 2. Usuário e pacotes

Os comandos desta seção rodam dentro do container: `pct enter 106`.

```sh
groupadd -g 996 input 2>/dev/null; groupadd -g 992 render 2>/dev/null
useradd -m -u 2000 -s /usr/sbin/nologin -G audio,video,input,render,sudo som

apt install sway swaybg swayidle grim wtype wf-recorder xwayland seatd libinput-bin \
  python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1 \
  libgtk4-layer-shell0 gir1.2-gtk4layershell-1.0 libgtk-4-media-gstreamer \
  gstreamer1.0-plugins-good gstreamer1.0-plugins-bad gstreamer1.0-libav \
  python3-paho-mqtt python3-pil python3-requests python3-websocket python3-dbus python3-pywayland \
  pipewire pipewire-pulse wireplumber bluez mpd mpc \
  fonts-noto-core fonts-material-design-icons-iconfont \
  chromium flatpak gnome-software gnome-software-plugin-flatpak shortwave
```

O que vem de fora do Debian:

- **Sunshine:** o `.deb` para Debian trixie, em https://github.com/LizardByte/Sunshine/releases.
- **YouTube Music**, o app de desktop da comunidade, com o plugin "API Server" ligado:
  https://github.com/pear-devs/pear-desktop/releases (antigo th-ch/youtube-music).
- **Lan Mouse**, só para quem não usa o app do Windows (ele já leva o teclado e o mouse): binário em https://github.com/feschber/lan-mouse/releases ou `cargo build --release`.
  Coloque em `/usr/local/bin/lan-mouse`.
- **Driver NVIDIA (só as bibliotecas, sem módulo):** a mesma versão do host, por exemplo
  `./NVIDIA-Linux-*.run --no-kernel-module`.
- **Fonte Material Design Icons**, para o painel Casa: `materialdesignicons-webfont.ttf` em
  `/usr/local/share/fonts/mdi/` (https://github.com/Templarian/MaterialDesign-Webfont).
- **Flathub do usuário** (Loja e apps), como `som`:
  `flatpak --user remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo`

## 3. Copiar os arquivos

Do repositório para o container, mantendo os caminhos:

```sh
# no host, com o repositório em /root/caixinha-multimidia
cd /root/caixinha-multimidia/ct
tar cf - . | pct exec 106 -- tar xf - -C /
pct exec 106 -- chown -R som:som /home/som/.config
pct exec 106 -- sh -c 'chmod 755 /usr/local/bin/* /usr/local/sbin/* /opt/multimidia/multimidia-ui; chmod 440 /etc/sudoers.d/*'
pct exec 106 -- mkdir -p /var/lib/multimidia /var/log/multimidia
pct exec 106 -- chown som:som /var/lib/multimidia /var/log/multimidia
pct exec 106 -- /usr/local/sbin/baixar-papeis   # papéis de parede (ChromeOS "Colors"), baixados da internet
```

Depois, crie as configs de verdade a partir dos `*.exemplo`. Também dá para preencher tudo depois pelo app
**Conexões**, dentro da própria caixinha.

| Arquivo | Conteúdo | Permissão |
|---|---|---|
| `/etc/multimidia/ha.env` | URL e token de longa duração do Home Assistant | root:som 640 |
| `/etc/caixinha/mqtt.env` | Broker MQTT, como o Mosquitto do HA | root:som 660 |
| `/etc/multimidia/frigate.env` | URL do Frigate e do go2rtc (RTSP) | 644 |
| `/etc/multimidia/proxmox.env` | Token de API do Proxmox, para o app Sistema | root:som 640 |
| `/etc/multimidia/sunshine.creds` | Usuário e senha da interface web do Sunshine | root:som 640 |
| `/home/som/.config/lan-mouse/config.toml` | IP do PC e fingerprint autorizado | som 600 |

## 4. Ligar os serviços

```sh
systemctl enable --now seatd caixinha-pipewire caixinha-pipewire-pulse caixinha-wireplumber \
  caixinha-som-vigia caixinha-bt mpd multimidia-sessao multimidia-toque-reinicia
```

A sequência é esta:

1. O `multimidia-sessao.service` chama `multimidia-tela`.
2. O `multimidia-tela` sobe o sway no HDMI ou na tela virtual.
3. O `sway.conf` inicia a interface (`multimidia-ui`), o Sunshine (`multimidia-sunshine`) e o `mpris-proxy`.

**Orientação da tela:** fica em `/var/lib/multimidia/tela.conf`, criado pela interface em Ajustes › Tela.
Para a tela em pé, use `output <saída> transform 90`, ou 270 conforme a montagem.

## 5. Moonlight

Abra `https://<ip-da-caixinha>:47990`, crie o usuário do Sunshine e pareie o Moonlight. O PIN do pareamento
também pode ser digitado pelo Home Assistant, que ganha uma entidade "PIN do Moonlight" via MQTT.

## 6. Conferir e depurar

```sh
journalctl -u multimidia-sessao -f            # sessão / sway
tail -f /var/log/multimidia/ui.log            # interface (procure "Traceback")
cat /run/som/tela-modo                        # hdmi <saída> | virtual
```

Para reiniciar só a interface, sem derrubar a música nem os apps, mate o processo Python. O `multimidia-ui`
o religa em cerca de 1 s:

```sh
pkill -9 -f '^/usr/bin/python3 /opt/multimidia/multimidia[.]py'
```

Para testar sem encostar na tela, use as ações D-Bus da interface, como usuário `som` na sessão:

```sh
gdbus call --session --dest br.casa.multimidia --object-path /br/casa/multimidia \
  --method org.gtk.Actions.Activate abrir "[<'inicio'>]" {}
```
