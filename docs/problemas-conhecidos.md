# Problemas conhecidos e armadilhas

Coisas que custaram tempo para descobrir. Cada item diz o sintoma e o que foi feito.

## Container e dispositivos

- **O sway não vê a tela touch nem o Moonlight.** Dentro do LXC não roda udev. O host precisa criar os nós
  (`multimidia-input`) e avisar o container (`udev-inject`). Veja [arquitetura.md](arquitetura.md#2-toque-teclado-e-mouse-udev-no-host-e-udev-inject-no-container).
- **Não use `LIBINPUT_IGNORE_DEVICE` nem `ID_SEAT` nas regras udev do host.** O container lê o mesmo banco
  do udev (`/run/udev` do host), e o dispositivo some para ele também. Para tirar um dispositivo do KDE do host,
  desligue-o no KWin (`Enabled=false` em `kcminputrc` e D-Bus `InputDevice`).
- **Moonlight e a caixinha no mesmo host criam um laço de entrada.** O KDE do host passava a usar os
  dispositivos virtuais do Sunshine (vendor 4617), com milhares de eventos e o toque "preso". A solução foi
  desligá-los no KWin do host.
- **USB da tela reconecta e o toque para.** O sway do container nem sempre recupera o dispositivo novo.
  A interface avisa "USB desconectado / reconectado". Se o toque não voltar, refaça a sessão:
  `systemctl restart multimidia-sessao`.
- **Flatpak não abre no container.** O `bwrap` do Flatpak tenta escrever em `/proc/sys`, que é só leitura
  no LXC. O `/usr/local/bin/bwrap-lxc` filtra isso, e a interface exporta `FLATPAK_BWRAP`.
- **O Flathub precisa ser do usuário `som`.** O helper do Flatpak do sistema usaria o D-Bus do sistema, que
  aqui é o do host.
- **`systemctl` ou `dbus` no próprio container falham.** A sessão aponta `DBUS_SYSTEM_BUS_ADDRESS` para o
  D-Bus do host, por causa do Bluetooth. Sobrescreva a variável nesses comandos.
- **O mouse do Lan Mouse não volta para o PC com um painel aberto.** A saída é uma faixa de 1 px na borda, na
  camada `OVERLAY`; janelas abertas depois, na mesma camada, ficam por cima dela. Toda janela `OVERLAY` que encoste
  na borda esquerda precisa chamar `borda_mouse.libera(w)`. Teste com um app aberto e na altura da barra.
- **A interface travou.** Segure 4 dedos na tela por 5 s: o `multimidia-toque-reinicia` reinicia só a interface.

## Vídeo

- **A câmera fica verde ou derruba a interface.** O decodificador H.265 da Intel (VA) falha com algumas
  câmeras, e o H.265 por software com várias câmeras afoga a CPU. Por isso o ao vivo usa sempre o substream
  **H.264** por hardware, e o H.265 fica só para gravações, uma por vez. A interface desliga os decodificadores
  `va*h265*` pelo `GST_PLUGIN_FEATURE_RANK`.
- **Frigate fora do ar no boot.** A lista de câmeras é carregada de novo a cada 10 s, sem cair para o stream
  principal pesado.
- **Na tela virtual, nada pode abrir `/dev/dri/cardN`.** O primeiro processo a abrir vira "DRM master", e o outro
  container não consegue pegar o HDMI. Por isso a sessão virtual desenha por software, e o Sunshine continua no
  NVENC.

## Interface

- **Barra *layer-shell* com margem negativa some do sistema todo.** Uma superfície fora da tela não recebe
  *frame callbacks*. Para esconder a barra, use `set_visible(False)`, nunca margem negativa.
- **Apps Electron não podem herdar o `LD_PRELOAD` do gtk4-layer-shell** (Gdk-ERROR). O `LD_PRELOAD` vale só
  para a interface.
- **Botões ficam "acesos" sozinhos.** O cursor escondido continua em cima de algum botão, e o conteúdo muda
  embaixo dele. A interface limpa o estado de *hover* (PRELIGHT) depois de toques e com o mouse parado.
  Nunca limpe o ACTIVE: isso quebra os cliques ("Broken accounting of active state").
- **Nunca mova nem estacione o cursor.** Ele só some sozinho (`seat * hide_cursor 3000`).
- **Teclado virtual:** o squeekboard e o Maliit foram testados e descartados. O teclado próprio é um cliente
  input-method-v2.

## Som e Bluetooth

- **O WirePlumber cai quando o celular conecta com HFP.** O Bluetooth fica só no perfil de música
  (A2DP), em `home/som/.config/wireplumber/wireplumber.conf.d/`.
- **O Sunshine morre quando o PipeWire reinicia.** O `caixinha-som-vigia` reinicia o Sunshine depois do PipeWire.
- **Spotify:** clientes livres baseados em librespot não tocam com algumas contas (librespot#1649). Use o
  celular por Bluetooth.
- **Android Auto sem fio** foi testado e removido: o Android trata o Wi-Fi do AA como rede sem internet.

## Lan Mouse

- O Lan Mouse não avisa na tela quando a conexão cai. A interface vigia o log dele (`journalctl`) e mostra o
  aviso quando aparece "did not respond, closing connection".
- Se o mouse do PC parar de passar, confira primeiro se o Lan Mouse **do PC** está aberto.
