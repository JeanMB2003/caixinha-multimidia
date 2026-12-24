# Caixinha multimídia

> **A `main` agora traz a 2.0 beta.** A interface é nova e funciona **sem o Home Assistant**, mas o instalador ainda monta a tela da 1.4
> e várias coisas dela ainda faltam: Moonlight, Lan Mouse, atualização automática, bloqueio de apps com PIN e outras.
> **[Veja tudo o que falta, o que é novo e como montar](docs/caixinha-2.md).**
> A 1.4 continua na ramificação [`telinha-1.4.0`](https://github.com/JeanMB2003/caixinha-multimidia/tree/telinha-1.4.0).

Central de som e "multimídia de carro" para a casa, feita para uma **telinha touch em pé (720×1280)**.
Ela roda dentro de um **container LXC no Proxmox** e desenha **direto numa saída de vídeo real do host**
(o HDMI de uma placa de vídeo). Também dá para usá-la pelo **Moonlight**, no celular ou no PC, graças ao Sunshine.

Ela junta num lugar só:

- **Música:** YouTube Music, rádio (Shortwave), MPD e Music Assistant, e celular por Bluetooth.
- **Casa:** luzes, tomadas e câmera Tuya direto pela rede (pelo app Casa, que também adiciona e ajusta) ou painel do Home Assistant, câmeras do Frigate com alertas e controle do Proxmox.
- **Quíron:** assistente de voz com IA local, que também pesquisa na internet e atende pela Alexa.
- **Caixinha Web:** a caixinha numa página da rede da casa, para celular e computador.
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

## Instalação rápida

No host Proxmox (8 ou 9), como root:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/JeanMB2003/caixinha-multimidia/main/install.sh)
```

ou, com o repositório clonado: `./install.sh`. O instalador pergunta, em menus:

1. **Container:** ID, nome, storage, tamanho do disco, memória, núcleos, bridge, IP (DHCP ou fixo).
2. **Vídeo:** qual placa (NVIDIA, Intel ou AMD), ou nenhuma (só tela virtual); saída HDMI de verdade ou virtual; orientação.
3. **Som:** se vai ter, e qual placa do host toca.
4. **Bluetooth:** se vai ter (usa o Bluetooth do próprio host).
5. **USB:** se vai passar, e quais aparelhos (tela touch, teclado, controle). Vale a porta.
6. **Opcionais:** Sunshine/Moonlight, Lan Mouse, YouTube Music, Chromium e Loja.

Antes de mudar qualquer coisa, ele mostra um resumo e pede confirmação. Depois, Home Assistant, MQTT, Frigate,
Proxmox, Sunshine e Lan Mouse se configuram **na própria caixinha**, no app Conexões.

| Comando | O que faz |
|---|---|
| `./install.sh --simular` | Faz as perguntas e mostra tudo o que faria, sem mudar nada |
| `./install.sh --atualizar <id>` | Recopia o programa da caixinha e reinicia a interface (configurações ficam) |
| `./install.sh --desinstalar <id>` | Apaga o container (pede para digitar o ID) e as peças da caixinha no host |

As respostas ficam em `/etc/caixinha/instalacoes/<id>.conf`, e o log em `/var/log/caixinha-instalador.log`.
Para instalar sem perguntas, passe as respostas em variáveis (lista no topo de `instalador/perguntas.sh`), por exemplo:
`CT_ID=120 GPU=nenhuma ORIENTACAO=retrato TEM_SOM=nao BT=nao USB=nao OPCIONAIS="sunshine" CONFIRMA=sim ./install.sh`.

> Os guias abaixo explicam, peça por peça, o que o instalador faz, para quem quiser montar à mão ou entender.

## Guias

| Guia | Para quê |
|---|---|
| [docs/caixinha-2.md](docs/caixinha-2.md) | **2.0 beta:** o que falta em relação à 1.4, o que é novo e como montar |
| [docs/caixinha-web.md](docs/caixinha-web.md) | Caixinha Web: ligar, PIN e o que ela mostra |
| [skill-alexa/LEIA-ME.md](skill-alexa/LEIA-ME.md) | Falar com o Quíron pela Alexa (opcional) |
| [windows/README.md](windows/README.md) | Caixinha Plugin Windows: câmeras, casa, teclado e mouse no PC |
| [docs/arquitetura.md](docs/arquitetura.md) | Como a tela, o toque, o som e o Bluetooth chegam ao container |
| [docs/host-proxmox.md](docs/host-proxmox.md) | **O que fazer no host:** driver, regras udev, scripts, config do LXC |
| [docs/container.md](docs/container.md) | Criar o container, instalar os pacotes, copiar a interface e os serviços |
| [docs/funcionalidades.md](docs/funcionalidades.md) | Tudo o que já funciona, tela por tela |
| [docs/voz.md](docs/voz.md) | Assistente de voz na telinha (opcional) |
| [telinha/README.md](telinha/README.md) | Controle de mesa com ESP32 e tela de toque (opcional) |
| [CHANGELOG.md](CHANGELOG.md) | O que mudou em cada versão |
| [docs/extensao-chrome.md](docs/extensao-chrome.md) | Extensão "Tocar na Caixinha": manda o YouTube do PC para a caixinha |
| [docs/problemas-conhecidos.md](docs/problemas-conhecidos.md) | Armadilhas encontradas e como foram resolvidas |
| [CREDITOS.md](CREDITOS.md) | Os projetos que tornam isto possível, e agradecimentos |

## O que tem neste repositório

```
install.sh          instalador (perguntas em menus; --simular, --atualizar, --desinstalar)
ia-local/           Whisper, Piper e palavra de ativação numa conexão Wyoming só (opcional)
instalador/         partes do instalador: perguntas, host, container, dentro-do-ct
ct/                 arquivos de DENTRO do container, no mesmo caminho em que ficam lá
  opt/multimidia/       a interface (multimidia.py e módulos *_ui.py)
  opt/caixinha2/        a interface 2.0 (Qt 6), separada por assunto
  opt/caixinha-bt/      ponte Bluetooth/MQTT, telinha e app do Windows
  opt/caixinha-web/     Caixinha Web (página da rede da casa)
  opt/dispositivos/     motor dos aparelhos da Casa (os Tuya pela rede, sem nuvem no dia a dia)
  opt/quiron/           o assistente Quíron
  opt/alexa/            porta da skill da Alexa para o Quíron
  opt/voz/              palavra de ativação e conferência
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
windows/            Caixinha Plugin Windows (Electron)
telinha/            programa do ESP32 (controle de mesa)
skill-alexa/        o que se cola no console da Amazon
testes/             provas com casa, aparelhos e IA de mentira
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
