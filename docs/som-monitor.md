# Som pelo monitor (HDMI ou DisplayPort)

Ligar um monitor que aceita som faz aparecer mais uma saida em Ajustes > Som e na central. Escolher e da pessoa. Ao tirar o
monitor, o som volta para a saida de antes; ao liga-lo de novo, volta para ele, se era o escolhido. Cada saida guarda o seu volume.

O codigo e o `ct/opt/caixinha-bt/monitor_som.py`, chamado a cada 5 s pelo servico `caixinha-bt`. Ele le o ELD da placa e cria a saida
com `module-alsa-sink`. Nao muda a configuracao do PipeWire nem o reinicia. As telas nao mudaram: elas ja mostram qualquer saida.

## Aplicar
1. **Copia da configuracao**, no servidor: `cp /etc/pve/lxc/113.conf /root/113.conf.antes-som-monitor`
2. **Entregar o som da NVIDIA a 113**, no servidor (dev0 a dev9 ja estao em uso):
   `pct set 113 -dev10 /dev/snd/controlC0,gid=29,mode=0660 -dev11 /dev/snd/pcmC0D3p,gid=29,mode=0660 -dev12 /dev/snd/pcmC0D7p,gid=29,mode=0660 -dev13 /dev/snd/pcmC0D8p,gid=29,mode=0660 -dev14 /dev/snd/pcmC0D9p,gid=29,mode=0660`
   Sao quatro saidas porque o numero pode mudar com o conector. O LG esta na 3.
3. **Conferir**: `pct pending 113` nao pode mostrar `dev10` a `dev14` como pendentes, e `pct exec 113 -- ls -ln /dev/snd` mostra os cinco, grupo 29.
   Se ficaram pendentes, a entrega ao vivo nao funcionou: valem no proximo desligar e ligar da 113. Os arquivos novos nao atrapalham ate la.
4. **Instalar** `caixinha-bt/monitor_som.py`, `caixinha-bt/caixinha_bt.py`, `voz/eco.py` e `quiron/aparelhos.py`. Reiniciar `caixinha-bt`,
   `voz-assistente` e o Quiron. A interface nao precisa reiniciar.
5. **Olhar**: o registro do `caixinha-bt` diz `[som do monitor] LG HDR WFHD em hw:0,3: pronto`. O som continua na Caixinha.
6. **Ouvir**: escolher o LG em Ajustes. Na primeira vez ele comeca em 30%.

Precisa desligar e ligar? Pelo codigo do Proxmox instalado (pve-container 6.1.10, `device_passthrough_hotplug`), nao. Nao foi experimentado.

## Voltar atras
- Rapido: escolher "Caixas de som" e por de volta os quatro arquivos de antes. Reiniciar `pipewire-pulse` tira a saida que ficou.
- Completo: `pct set 113 -delete dev10,dev11,dev12,dev13,dev14`. Tirar so vale no proximo desligar e ligar; ate la eles ficam sem uso.

## Cuidados
- Um `devN` que nao existe **impede a 113 de ligar**. Vale se a placa de video for trocada, como ja acontece hoje com `/dev/nvidia0`:
  tirar essas linhas antes da troca.
- O ELD diz que o monitor aceita som, nao que tem alto-falante. Alguns so passam o som para a saida de fone.
- A voz: o cancelamento de eco usa o que esta tocando como referencia. Com o som no LG, o `eco.py` passa a usar a saida dele.
- Desligar no botao conta como tirar o monitor, se ele responde por DDC (`caixinha2/partes/apagado.py`). O LG responde.
- A leitura e a cada 5 s, e a saida so sai na segunda leitura seguida: ate 10 s de silencio ao tirar o cabo.

## Outra placa
O codigo e o mesmo: o ELD e do driver do kernel (`snd_hda`), igual nas tres marcas. Muda o que se entrega ao conteiner. Ver com `aplay -l`:

| Placa | Onde fica o som do monitor | O que entregar |
|---|---|---|
| NVIDIA | placa de som propria, na mesma placa de video (funcao `.1` do PCI) | `controlCx` e os `pcmCxDyp` dela |
| AMD | igual. Nesta maquina a do processador e a placa 2, mas ela e da Android TV | igual |
| Intel | em geral junto com o som da placa-mae, na mesma placa | o `controlCx` ja vai para a Caixinha; faltam os `pcm` de HDMI |

O numero da placa pode mudar entre maquinas; aqui ele esta preso no `/etc/modprobe.d/alsa-ordem-placas.conf`. So a NVIDIA foi medida.

## Prova
`bash testes/som_monitor.sh ct/opt`, na Caixinha: PipeWire proprio, placa de mentira, nenhum som de verdade.
