# Caixinha Web

A tela inicial da caixinha 2.0 numa página da rede da casa, porta 8090, para computador e celular.

- Código: `ct/opt/caixinha-web`. Serviço: `ct/etc/systemd/system/caixinha-web.service`.
- Só atende endereços da rede local e pede PIN, ou um código de 6 números mostrado na tela da caixinha.
- Sem HTTPS: não abrir para a internet.
- Roda com usuário temporário. Os tokens ficam no servidor e nunca vão para o navegador.
- Contêineres e máquinas: ligar, desligar, reiniciar e forçar parada, com pergunta antes. O da própria caixinha só reinicia. Não apaga contêiner nem desliga o servidor.

## Ligar pela primeira vez

O instalador ainda não põe a Caixinha Web sozinho. Depois de copiar os arquivos, dentro do contêiner:

```sh
install -d -m 700 /etc/caixinha-web
(umask 077; python3 -c 'import secrets; print("%08d" % secrets.randbelow(10**8))' > /etc/caixinha-web/pin)
systemctl daemon-reload
systemctl enable --now caixinha-web
```

Ler o PIN: `cat /etc/caixinha-web/pin`. Desligar: `systemctl disable --now caixinha-web`.
Mudou algo em Conexões: `systemctl restart caixinha-web` (os tokens são lidos ao ligar).

## Testar

`python testes/caixinha_web.py`: usa casa e caixinha de mentira, não aciona nada de verdade.

## Casa

As luzes vêm direto do motor Tuya da caixinha (`dispositivos.service`), sem o Home Assistant.

- Luzes: ligar, apagar e brilho, com confirmação do aparelho. São guardadas pelo `num`: renomear ou substituir o aparelho não perde a luz.
- Lâmpada com tom ou cor: o botão de paleta abre brilho, temperatura e cor, como na tela da caixinha. As contas são as de `/opt/multimidia/casa_local.py`, que precisa estar instalado.
- Nome: o lápis ao lado de "Casa" (ou botão direito na luz) troca o nome no próprio motor, então vale na casa toda.
- Tomadas: só para ver. Portões, energia e sensores: o motor ainda não tem, e a página não mostra.
- O jeito antigo, pelo Home Assistant, saiu; está no histórico do git (`02c8de9`).
- Prova (Linux): `python3 testes/casa_motor.py`. Com uma porta no fim, deixa a página aberta 3 minutos.

## Início

Os widgets ficam numa grade (24 colunas na tela larga, 8 em pé), cada formato com o seu arranjo. O arranjo fica em `/var/lib/caixinha-web/arrumacao.json` e vale para todos os aparelhos.

## Câmeras

- Tudo passa pelo servidor: o navegador nunca fala com o Frigate.
- Girar e zoom vão pelo MQTT (`frigate/<câmera>/ptz`). Se o navegador some, o servidor manda parar em 1,5 s.
- As gravações são H.265. O servidor troca a etiqueta `hev1` por `hvc1`, exigida pelo iPhone. Navegador que não toca mostra foto a foto.
- Para ver, até 130 s por vez; para baixar, até 30 minutos.
- Não há som ao vivo.
- Aviso na hora: o servidor ouve `frigate/events` no MQTT da caixinha e a página, aberta e na frente, mostra um recado com a foto. Segue os ajustes da caixinha (o que avisar, Não perturbe, repetição). Ligar e o som são de cada aparelho, no painel. Com a página fechada não avisa: o navegador exige HTTPS.

## Links

Os da caixinha são só lidos. O que se cria, edita ou tira aqui fica em `/var/lib/caixinha-web/links.json` e vale só na Caixinha Web.

## Música

A busca usa o YT Music já aberto na caixinha (`ytbuscar`, `yttocar`, `ytfila`), o mesmo caminho da telinha.
