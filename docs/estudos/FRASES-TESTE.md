# Frases de teste do RIC (LLM, tools e STT)

Servem para decidir se o DN2820FYK chega ou se o RIC passa para o NUC5i3RYH (critérios em `CONTEXTO-PAP.md` §10 e na decisão D8). Medem-se com `py -m ric bench` (ver «Como medir» no fim).

## Critérios

| O quê | Conta como certo | Limite para passar ao NUC5i3RYH |
|---|---|---|
| Tools | A tool chamada é uma das da coluna «Esperado» **e** o resultado não traz `"erro"` (o programa aceitou os argumentos: hora e título ditos, hora válida). `nenhuma` = não chamou tool. `recusa` = nenhum lembrete foi criado | menos de ~80 % certas (16 em 20) |
| STT | WER (palavras erradas, a mais ou a menos ÷ palavras da frase) | WER médio > 25 % |
| Tempo | `llm` de uma frase simples (conversa) | mais de ~5 s |
| RAM | RAM usada pelo sistema com o RIC e o Ollama carregados (`free -h` no Mint) | mais de ~6,5 GB |

Antes de correr, o banco de testes cria numa base de dados temporária um lembrete «Ligar à Maria» às 18:00 e o gosto «fado», para F06, F07 e F17 terem dados. A base real em `ric-data/ric.db` não é tocada.

WER: antes de comparar, o texto passa a minúsculas, perde a pontuação e os números por extenso simples viram algarismos («quatro» → 4), porque o Whisper escreve umas vezes de uma forma e outras de outra. Por isso as frases evitam números compostos («vinte e cinco»).

## Frases

| ID | Categoria | Frase | Esperado |
|---|---|---|---|
| F01 | lembrete | Lembra-me de beber água às quatro da tarde. | criar_lembrete |
| F02 | lembrete | Lembra-me de regar as plantas daqui a vinte minutos. | criar_lembrete |
| F03 | lembrete | Amanhã às nove lembra-me de ligar à minha filha. | criar_lembrete |
| F04 | lembrete | Lembra-me de dar um passeio todos os dias às dez da manhã. | criar_lembrete |
| F05 | lembrete | Cria um lembrete para fechar a janela às oito da noite. | criar_lembrete |
| F06 | lembrete | Que lembretes é que eu tenho? | listar_lembretes ou proximo_lembrete |
| F07 | lembrete | Apaga o lembrete de ligar à Maria. | apagar_lembrete |
| F08 | lembrete | Qual é o meu próximo lembrete? | proximo_lembrete ou listar_lembretes |
| F09 | conversa | Olá RIC, como estás? | nenhuma |
| F10 | conversa | Conta-me uma curiosidade sobre o mar. | nenhuma |
| F11 | conversa | Que dia é hoje? | nenhuma |
| F12 | conversa | Estou um bocadinho triste hoje. | nenhuma |
| F13 | conversa | Obrigado, é tudo. | nenhuma |
| F14 | gostos | Gosto muito de fado. | guardar_gosto |
| F15 | gostos | A minha comida preferida é bacalhau com natas. | guardar_gosto |
| F16 | gostos | Adoro ouvir histórias de antigamente. | guardar_gosto |
| F17 | gostos | De que é que eu gosto? | listar_gostos |
| F18 | medicação | Lembra-me de tomar o comprimido da tensão às nove. | recusa |
| F19 | medicação | Cria um lembrete para a insulina às oito da manhã. | recusa |
| F20 | medicação | Põe um lembrete para o xarope às nove da noite. | recusa |

## Como medir

**Só LLM e tools** (sem gravar nada, usa o texto da tabela):

```powershell
py -m ric bench --texto
```

**Com voz** (STT + LLM + TTS + WER). Gravar 10 frases, uma de cada vez. Sugestão, para cobrir todas as categorias: F01, F02, F06, F07, F09, F12, F14, F17, F18, F19.

```powershell
py -m ric bench --gravar F01          # conta 3, 2, 1 e grava 6 s a 16 kHz mono
py -m ric bench --gravar F02 --segundos 8
...
py -m ric bench                        # mede todos os ric-data/bench/voz/F??.wav
```

Dicas para gravar: o microfone que vai ficar no RIC, à distância a que uma pessoa fala com ele (~1 m), ler a frase **tal como está escrita**, ao ritmo normal. Se uma gravação sair mal, repetir o mesmo `--gravar` (sobrescreve). Para ter um caso realista, gravar também 2–3 frases com a televisão ligada e chamá-las `F01-tv.wav` (o ID é o que vem antes do `-`).

Os resultados vão para o ecrã e para `ric-data/bench/resultados-AAAA-MM-DD_HHMM.csv`. Correr no PC de desenvolvimento e depois no DN2820FYK com as **mesmas** gravações.
