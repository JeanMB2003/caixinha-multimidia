# Monitor ligado ou tirado com a interface aberta

O eglfs do Qt 6.8.2 só lê os monitores ao iniciar. `libmonitor.so` (`monitor_vivo.cpp`) faz a tela nova entrar pelo mesmo caminho da partida, no processo que já está no ar. Não troca o plugin do Qt nem o `sobe.sh`.

Caminho do aviso: cabo muda → udev do servidor → `multimidia-tela-hotplug` toca `/run/estacoes/<grupo>/monitor` (na caixinha, `/mnt/estacao/monitor`) → a biblioteca espera 1,5 s e pergunta à placa, em todas as saídas menos a principal → `partes/vivo.py` decide.

Serve para qualquer placa: usa só o DRM comum. Em Intel e AMD o sistema mantém o estado das saídas em dia, então a biblioteca também o olha a cada 2 s e funciona sem o aviso do servidor. Na NVIDIA esse estado envelhece, e ali só vale o aviso.

Só age se o segundo monitor estiver ligado nos Ajustes, e só com um a mais por vez.

## Se der errado
- Biblioteca ausente, outra versão do Qt ou fora do eglfs: nada acontece, tudo como antes.
- Interface cai durante uma troca (ou até 8 s depois): fica `/var/lib/multimidia/monitor-vivo-caiu` e o recurso não volta até apagar o arquivo ou recompilar.
- Tirar o recurso: apagar `/opt/caixinha2/libmonitor.so` e reiniciar a interface.

## Instalar
1. Arquivos da caixinha em `/opt/caixinha2`, depois `sh /opt/caixinha2/compila-monitor.sh` (repetir quando o Qt mudar de versão).
2. `multimidia-tela-hotplug` em `/usr/local/bin` do servidor.
3. Reiniciar a interface. Uns 20 s depois, o `ui2.log` diz `monitor ao vivo: pronto`.

## Provar na placa (com alguém podendo reiniciar a interface)
Do mais seguro para o menos:
1. **Só perguntar.** No servidor: `multimidia-tela-hotplug card2`. Nada muda na tela; olhar se a caixinha engasga.
2. **Tirar.** `echo off > /sys/class/drm/card2-DP-4/status` e `date > /run/estacoes/tela-nvidia/monitor` (não use o hotplug aqui: ele manda reler as saídas e desfaz o "off"). Em uns 5 s o log diz `DP4 tirado`; a caixinha continua respondendo ao toque.
3. **Voltar.** `echo detect > /sys/class/drm/card2-DP-4/status` e `date > /run/estacoes/tela-nvidia/monitor`. O log diz `DP4 ligado` e o LG acende.
4. Repetir 2 e 3 umas dez vezes e comparar a memória da placa.
5. O cabo e o botão do monitor, de verdade: com quem usa.

Se a interface travar no passo 2: `systemctl restart multimidia-sessao` na caixinha, com o conector de volta em `detect`.

## O que está provado
- Na placa, em 25/12 (38ab267): perguntar (pior resposta 33 ms) e tirar (148 ms) funcionam. Voltar derrubou a interface: a tela apagada continuava na lista do Qt. Consertado; a volta ainda precisa ser refeita na placa.
- O mesmo defeito repetido sem placa: o código antigo cai na primeira vez; o novo põe e tira 300 vezes.
- Compila e liga com o Qt 6.8.2 instalado; fora do eglfs se recusa a agir.
- As decisões, com placa de mentira: `testes/monitor_vivo.py`, 14 testes.
- Por marca, com pastas de mentira (`testes/duas_saidas.py`, 14 testes): NVIDIA igual a antes; Intel e AMD sem as escolhas que só servem na NVIDIA, com HDMI, DisplayPort ou a tela do notebook como segunda; duas placas, a que tem monitor ganha.
- **Não provado:** Intel e AMD de verdade; qualquer coisa na placa real; se a NVIDIA avisa ao tirar o DisplayPort; se a pergunta à placa engasga a tela; cabo tirado e posto em menos de 2 s (pode ficar preto até religar).
