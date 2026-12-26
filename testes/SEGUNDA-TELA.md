# Segundo monitor: janelas soltas, barra, gaveta e tela inicial dele

Desligado por padrão. Liga com `/var/lib/multimidia/segunda-tela.json` = `{"ligada": true, "tenta": 0}` (dono `som`) e reinício da interface.

- Se a interface cair duas vezes antes de 90 s, ele se desliga sozinho na terceira.
- Desligar à mão: apagar esse arquivo e reiniciar a interface.
- App de fora em janela solta passa da Caixinha para ele e pode parar no meio, com mouse e dedo. Páginas da própria Caixinha ainda não atravessam: tocadas no segundo monitor, abrem na Caixinha. Sem toque nele.
- Barra, gaveta e tela inicial são as mesmas peças da Caixinha, dentro de `qml/monitores/Area.qml`. Fixados em `barra.json` (`monitores`) e tela inicial em `inicio-monitores.json`, os dois pela chave do monitor (EDID). Sem hora, bandeja nem teclado.
- Como no Windows: app aberto na outra tela fica lá e só vem para a frente; quando o monitor sai, as janelas vêm para a Caixinha; quando volta, voltam as que ninguém mexeu.

Também conserta a proteção de um monitor só: a NVIDIA informa "disconnected" para um DisplayPort com monitor ligado, e a interface podia ir para ele. Agora todas as outras saídas são apagadas, com ou sem aviso.

Testes: `testes/duas_saidas.py`, `testes/vigia_monitor.py` e, na 113 numa pasta separada, `testes/segunda_tela.py`. A janela entre as duas telas: `testes/duas_telas.sh pasta-do-codigo pasta-das-fotos` na 113, como root (precisa de `/tmp/varT`; `PARTES=meio,lg,menu,barra,inicio,dedo,volta,vertical,some` escolhe o que rodar, `LG=2560x1080` muda o tamanho). Nenhum deles prova a NVIDIA com duas saídas de verdade.
