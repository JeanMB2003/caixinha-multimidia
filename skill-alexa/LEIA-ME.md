# Alexa, falar com minha caixinha

Skill de uso pessoal. A Alexa ouve e transcreve; a frase vai para o Quíron na caixinha; a resposta volta na voz da Alexa.

```
você -> Echo -> Amazon (transcreve) -> Nginx Proxy Manager -> porta.py -> Quíron -> luz, música, volume...
```

Não usa Lambda, AWS nem Home Assistant.

## Arquivos

- `skill-package/`: o que se cola no console da Amazon. Gerado por `gera.py`.
- `../ct/opt/alexa/skill.py`: conversa. `porta.py`: recebe os pedidos. `assinatura.py`: confere que veio da Amazon. `quiron.py`: fala com o Quíron.
- `../ct/etc/systemd/system/caixinha-alexa.service`: nasce em ensaio (`ALEXA_AGE=0`); na caixinha, `skill.env` troca para `1`.
- Provas: `QUIRON_RAIZ=../repo-quiron python3 testes/alexa/prova.py real` (Linux com openssl). Precisa do Quíron que separa a Alexa por origem (`68584bc` ou mais novo).
- A frase vai inteira e a resposta volta como veio. Inteligência, memória da conversa e a lista do que a Alexa pode acionar ficam no Quíron. A cada início dele, a porta ensaia três frases proibidas; se alguma passar, não manda nada.
- Conversa com a IA de verdade e casa de mentira: `QUIRON_OLLAMA=endereço:porta python3 testes/alexa/conversa.py`.
  Com `ALEXA_CAMERA=1` a casa de mentira ganha uma câmera, para provar que sirene e câmera são recusadas. Para pesquisar de verdade, use também `QUIRON_BUSCA` e `QUIRON_RESERVA` iguais aos da caixinha.

## Como foi ligada (só para refazer do zero)

1. **Sublink no Nginx Proxy Manager** (*Proxy Host* novo): esquema `http`, destino o endereço da caixinha, porta `8099`; certificado SSL e *Force SSL* ligados; *Access List* pública, porque a Amazon não tem senha. A porta só atende o endereço do NPM, escrito em `/etc/caixinha-alexa/skill.env` como `ALEXA_DE=...`, e só o caminho `/alexa`. A Amazon exige a porta 443. O endereço da caixinha precisa ser fixo.
2. **Conta de desenvolvedor da Amazon**, grátis, com a **mesma conta dos Echo**: developer.amazon.com/alexa/console/ask
3. Criar skill: idioma **Português (BR)**, tipo **Custom**, hospedagem **Provision your own**. A hospedagem da Amazon não aceita mais skill nova desde 08/12/2026.
4. Em *JSON Editor*, colar `interactionModels/custom/pt-BR.json`, salvar e construir (*Build*).
5. Em *Endpoint*, escolher **HTTPS**, pôr `https://SUBLINK/alexa` em *Default Region* e marcar que o certificado é de uma autoridade confiável (*trusted certificate authority*); se o certificado do NPM for curinga (`*.`), escolher a opção *wildcard*.
6. Copiar o número da skill (`amzn1.ask.skill...`) para `/etc/caixinha-alexa/skill.env`, como `ALEXA_SKILL_ID=...`. Sem ele, a porta recusa tudo.
7. Em *Test*, mudar de *Off* para **Development**. Ela aparece nos Echo da conta. Não publicar.
8. Provar em ensaio. Só depois trocar para `ALEXA_AGE=1`.

## O que dizer

- "Alexa, falar com minha caixinha" ... "Diga." ... "apaga a luz da cozinha"
- "Alexa, pedir à minha caixinha para tocar Queen"
- "Você está na cozinha": aquele Echo aprende o cômodo. Depois "apaga a luz" vale para a cozinha.

## Limites

- A Amazon não entrega o som, só a frase. Não há como passar pelo nosso Whisper.
- 8 segundos por resposta. Em 2 s ela diz "só um instante"; em 6,8 s pergunta se pode contar (basta dizer "sim").
- Alexa+: relato de que skill não publicada não funciona direito. Serve para a Alexa comum.
- Ações que valem pela Alexa: luz, música, volume, mudo, temporizador, alarme, abrir relógio, rádio, músicas, YouTube e YouTube Music, e conversa. O resto é recusado.
