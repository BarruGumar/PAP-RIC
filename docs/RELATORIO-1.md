# 1.º Relatório Intercalar (Anexo II)

**Aluno:** Pedro Albuquerque · **Turma:** 3-TIS · **Orientador:** Gil Ribeiro  
**Projeto:** RIC, Robô Interativo Companheiro  
**Etapa:** 1, Núcleo fiável + voz (07/11/2026 a 08/01/2027)  
**Entrega:** 08/01/2027

---

## 1. Objetivo da etapa

O RIC é um companheiro para pessoas idosas que corre num computador reaproveitado, sem depender da Internet. Nesta primeira etapa quis ter duas coisas a funcionar: lembretes que tocam à hora certa mesmo sem LLM e sem rede, e uma conversa básica por voz em português de Portugal, com o rosto do RIC num ecrã em modo kiosk.

Dividi a etapa em cinco subfases, como está no planeamento:

| Subfase | O que é | Estado |
|---|---|---|
| 1.1 | Lembretes, API e interface | Feito (no PC de desenvolvimento) |
| 1.2 | Voz (ouvir e falar) e LLM com ferramentas | Feito (no PC de desenvolvimento) |
| 1.3 | Palavra de ativação «ei RIC» | Parcial |
| 1.4 | Instalação na máquina do RIC | Adiado para janeiro |
| 1.5 | Este relatório e a autoavaliação | Em curso |

O que o planeamento exigia como mínimo da etapa (lembretes sem LLM, um turno de voz completo, criar e listar lembretes não médicos por voz) está cumprido no PC de desenvolvimento. Falta prová-lo na máquina final.

---

## 2. Trabalho realizado

Escrevi a aplicação nova na pasta `ric/`, em Python, e arquivei o protótipo antigo em `archive/legacy/`. Tudo corre num só processo, que serve o rosto no browser em `http://127.0.0.1:8787` e guarda os dados numa base SQLite em `ric-data/`.

No dia 30/12/2026 corri a bateria de testes automáticos (`py -m pytest tests/`): **208 testes, todos a passar**, em menos de 30 segundos. O número de testes de cada subfase vai indicado abaixo.

Desenvolvo num portátil com Intel Core i7-12700H (14 núcleos, 20 threads), 16 GB de RAM, placa gráfica NVIDIA GeForce RTX 3050 Ti e Windows 11 Home. Este portátil é muito mais potente do que a máquina final, e o Ollama usa lá a placa gráfica, por isso os tempos que meço nele não servem para prever os do RIC.

![Figura 1: arquitetura prevista do RIC](relatorio/figuras/arquitetura-ric.png)

*Figura 1: arquitetura prevista (fonte: `docs/design/arquitetura-ric.html`). Os módulos de música, histórias e aviso ao cuidador (`music`, `stories`, `notify`) ainda não existem na aplicação nova; são das etapas 2 e 3.*

### 2.1 Lembretes, API e interface (subfase 1.1) · Feito

Os lembretes são a parte em que o RIC não pode falhar, por isso deixei-os separados de tudo o resto. O código está em `ric/reminders/` e `ric/db/` e não usa a LLM, a voz nem a rede. Criei um teste só para verificar isto (`tests/test_lembretes_offline.py`): abre um Python novo, carrega os lembretes e falha se aparecer algum módulo de LLM, de voz ou de rede.

Como funciona:

- Cada lembrete tem título, hora, tipo e indicação de se é diário. Fica guardado em SQLite.
- Um vigilante corre em segundo plano, a cada poucos segundos, e dispara os lembretes que chegaram à hora: o rosto muda para alerta e o RIC diz «Atenção, é a hora de …».
- A pessoa responde com **Já fiz** ou **Adiar 10 min**, no ecrã ou por voz. Se não responder, o RIC avisa 3 vezes, de 2 em 2 minutos (os dois valores podem mudar-se na configuração). Se ninguém responder, fica escrito no ecrã o que ficou por responder e a falha fica no histórico.
- Aparece um alerta de cada vez. Se houver dois lembretes à mesma hora, o segundo espera pela resposta ao primeiro.
- Um lembrete diário volta para o dia seguinte depois de confirmado. Um lembrete único fica confirmado ou expirado.
- Lembretes de medicação ou críticos ficam bloqueados: só o cuidador os poderá criar, e o modo cuidador com PIN é trabalho da etapa 2. O bloqueio reconhece também títulos com palavras como «comprimido», «xarope» ou «insulina», mesmo que o tipo escolhido seja outro.

A interface comunica com o processo por uma API local (`/api/v1/...`) e por um WebSocket (`/ws`) que avisa o ecrã quando algo muda. Confirmei no código (`ric/web/server.py`) estas rotas: estado do sistema, listar e criar lembretes, próximo lembrete, confirmar, adiar, e as rotas de voz.

No ecrã desenhei um rosto com olhos e boca de píxeis tipo LED, ciano em repouso e laranja nos alertas, com 16 expressões. Em repouso mostra o nome, as horas e o próximo lembrete. Os botões só aparecem ao toque ou quando um lembrete dispara. Escolhi a letra Atkinson Hyperlegible, pensada para quem vê mal, e guardei-a no próprio projeto para funcionar sem Internet.

![Figura 2: rosto do RIC em repouso](relatorio/figuras/rosto-repouso.png)

*Figura 2: rosto em repouso, com o nome, as horas e o botão do próximo lembrete.*

![Figura 3: rosto do RIC num alerta](relatorio/figuras/rosto-alerta.png)

*Figura 3: alerta de um lembrete criado pela API para daqui a 1 minuto, com Já fiz e Adiar 10 min. Capturas tiradas a 20/12/2026 com o Playwright, numa base de dados temporária. O fluxo completo do lembrete está em `docs/design/fluxo-lembretes-ric.html` e a identidade visual em `docs/design/identidade-visual/IDENTIDADE.md`.*

**Evidência:** `ric/reminders/service.py`, `ric/db/`, `ric/web/server.py`, `ric/web/static/`; testes `test_reminders.py` (39), `test_watchdog.py` (8), `test_api.py` (9), `test_lembretes_offline.py` (1).

### 2.2 Voz e LLM (subfase 1.2) · Feito no PC

Um turno de voz segue sempre o mesmo caminho: a pessoa fala, o faster-whisper (modelo `small`) passa o áudio a texto, a LLM local responde e o Piper lê a resposta com a voz portuguesa «tugão». Tudo isto corre no computador, sem enviar áudio nem texto para fora.

> Figura 4: sequência de um turno de voz, `docs/design/sequencia-voz-ric.html`.

A LLM é o `qwen2.5:3b`, a correr no Ollama. Dei-lhe seis ferramentas (definidas em `ric/llm/prompt.py`): listar lembretes, dizer o próximo lembrete, criar lembrete, apagar lembrete, guardar um gosto e listar gostos. As ferramentas só são enviadas quando a frase fala de lembretes ou de gostos; num simples «olá» o modelo responde mais depressa sem elas.

A parte que mais trabalho me deu foi tornar fiáveis os lembretes criados por voz. Nos testes com o Ollama a sério, o modelo de 3 mil milhões de parâmetros inventava horas, copiava títulos dos exemplos e dizia «foi criado» sem ter criado nada. Decidi que o modelo só propõe e o programa verifica:

- a hora e o título têm de ter sido ditos pela pessoa; se faltar algum, o RIC pergunta («A que horas queres que te lembre?»);
- horas relativas («daqui a meia hora») e «amanhã» são calculadas pelo relógio do sistema, não pelo modelo;
- por voz, um lembrete é único, a não ser que a pessoa diga «todos os dias»;
- para apagar, o programa procura o lembrete pelas palavras da pessoa; se não encontrar nenhum, ou se houver vários, pergunta;
- as confirmações e a recusa de medicação são frases fixas escritas por mim, por exemplo «Lembretes de medicação só o teu cuidador pode marcar.»

Também fiz a conversa contínua: depois de responder, o RIC faz um bip e fica à escuta sem precisar da palavra de ativação (8 segundos se fez uma pergunta, 4 nos outros casos), até haver silêncio, uma despedida ou 6 turnos seguidos. Aos alertas pode responder-se por voz («já fiz», «adia») e essa parte não passa pela LLM. Um «sim» solto não confirma, porque num lembrete de medicação confirmar por engano é pior do que não perceber.

Se o Ollama estiver desligado, o resto do RIC arranca na mesma e a conversa responde com uma frase de recurso. O histórico da conversa fica só em memória (6 mensagens, apagado ao fim de 2 minutos sem uso) e não é gravado em disco.

Testei e pus de parte o Chatterbox como voz, por ser demasiado pesado para este hardware (ver secção 3).

**Evidência:** `ric/voice/stt.py`, `ric/voice/tts.py`, `ric/voice/session.py`, `ric/llm/`, `ric/reminders/voz.py`, `ric/db/gostos.py`; testes `test_llm.py` (57), `test_stt.py` (20), `test_voice.py` (11), `test_voice_session.py` (16), `test_alert_voice.py` (25), `test_bench.py` (3). Explicação por módulo em `docs/codigo/ric_llm.md` e `docs/codigo/ric_voice.md`.

**Medições.** Para medir, criei um banco de testes (`py -m ric bench`, código em `ric/bench.py`) com 20 frases fixas em `docs/estudos/FRASES-TESTE.md`. No PC, só com texto, o `qwen2.5:3b` escolheu a ferramenta certa em 19 de 20 frases. Corrigi a que falhava («adoro», ver secção 5) e passou a **20 de 20**. Respondeu em 0,2 s, em média, nas frases de conversa e em 1,7 s no pior caso. Estes tempos são com a placa gráfica do portátil e não se aplicam ao DN2820FYK. Lá vou medir o mesmo, e também com voz. Antes de o RIC passar a pré-aquecer o Piper, o Whisper e o Ollama ao arrancar, o primeiro turno demorava cerca de 50 s. [PREENCHER: tempos stt/tts e turno completo com as 10 gravações (`py -m ric bench`)]

### 2.3 Palavra de ativação «ei RIC» (subfase 1.3) · Parcial

O RIC tem dois modos de começar a ouvir: o botão **Falar**, que funciona sempre, e a escuta contínua com o openWakeWord. Treinei um modelo próprio no Google Colab e instalei-o em `ric-data/wake/ric.onnx`. Enquanto o RIC está a ouvir, a pensar, a falar ou em alerta, a deteção fica em pausa para não se ativar com a própria voz.

O modelo funciona mal com a pronúncia portuguesa. O notebook de treino gera as frases de exemplo com uma voz inglesa, e ao escrever «ei ric» o modelo aprendeu algo parecido com «Iai rick». Explico o problema e a solução na secção 5.

**Evidência:** `ric/voice/wake.py`, `ric/voice/oww_detector.py`, `docs/ROTEIRO-WAKE-EI-RIC.md`; testes `test_wake.py` (7), `test_oww_detector.py` (12).

### 2.4 Instalação na máquina do RIC (subfase 1.4) · Adiado para janeiro

Esta subfase previa instalar o Linux Mint XFCE, pôr o RIC a arrancar sozinho em modo kiosk e medir a velocidade da LLM. Não a fiz porque ainda não tive acesso ao hardware. Passa para janeiro de 2027. [PREENCHER: data prevista de acesso ao hardware]

Entretanto mudei a decisão sobre a máquina. Tenho dois computadores Intel NUC reaproveitados:

| | DN2820FYK | NUC5i3RYH |
|---|---|---|
| Processador | Celeron N2820, 2 núcleos, sem AVX | Core i3-5010U, com AVX2 |
| Memória | máximo 8 GB, um canal | 16 GB, dois canais |
| Papel | **máquina-alvo, se for suficiente** | reserva |

Antes tinha escolhido o NUC5i3RYH, por ser mais rápido. Voltei atrás por uma razão de reaproveitamento: o objetivo do RIC é dar uso a equipamento parado, e se o computador mais fraco chegar, o mais forte fica livre para outra função. O DN2820FYK tem dois problemas conhecidos. Não tem AVX, que é o conjunto de instruções que o Ollama usa para acelerar os cálculos, e pode até não arrancar (nesse caso compilo o `llama.cpp` para este processador). Tem também metade da largura de banda de memória, e num CPU a velocidade de uma LLM depende muito disso.

Por isso a decisão vem com critérios. Passo para o NUC5i3RYH se, no DN2820FYK, acontecer alguma destas coisas:

- o tempo de resposta a uma frase simples passa de cerca de 5 segundos;
- a LLM acerta nas ferramentas em menos de cerca de 80 % dos pedidos de teste;
- o uso de RAM passa de cerca de 6,5 GB (de 8 GB);
- o reconhecimento de voz dá muitos erros com o modelo que lá couber, ou seja, uma taxa de palavras erradas (WER) acima de 25 %.

Para medir isto de forma igual nas duas máquinas, escrevi 20 frases de teste em `docs/estudos/FRASES-TESTE.md`: 8 de lembretes, 5 de conversa, 4 de gostos e 3 de medicação, que o RIC tem de recusar. Uma frase conta como certa se a LLM chamar a ferramenta esperada e o programa aceitar os argumentos (hora e título ditos, hora válida). Nas de conversa não deve chamar nenhuma ferramenta, e nas de medicação não pode ficar nenhum lembrete criado. O comando `py -m ric bench` corre as frases numa base de dados temporária e dá a percentagem de acertos, os tempos e o WER.

---

## 3. Investigação

### 3.1 LLM local

Comparei modelos pequenos que correm no Ollama. Os valores de velocidade são **estimativas por cálculo**, não medições: só vou ter números reais quando correr `ollama run <modelo> --verbose` nas máquinas (subfase 1.4). Detalhe e fontes em `docs/estudos/COMPARACAO-LLM.md`.

| Modelo | RAM aprox. | Tokens/s DN2820 (estim.) | Tokens/s NUC5 (estim.) | Ferramentas | Português |
|---|---|---|---|---|---|
| `qwen2.5:3b` (atual) | 2,5–3 GB | 0,5–1,5 | 4–6 | bom, estável | bom |
| `qwen2.5:1.5b` | 1,5 GB | 2–3 | 8–11 | razoável | bom |
| `qwen3.5:2b` | 2 GB | 1,5–2,5 | 7–10 | bom para o tamanho | bom |
| `qwen3.5:0.8b` | 1,5 GB | 3–5 | 12–16 | básico | razoável |
| `granite4:1b` | 1,5 GB | 2–3 | 8–12 | bom | listado |
| LFM2.5 1.2B | 1 GB | 3–5 | 14–18 | bom | não lista português |
| Gemma 4 E2B | mais de 7 GB | não cabe | 1–2 | bom | bom |

Fiquei com o `qwen2.5:3b` porque foi o que testei a sério com as ferramentas: chama-as de forma estável e escreve bom português. Não é perfeito (às vezes trata a pessoa por «você» em vez de «tu», e tentei três formas de corrigir isso no prompt sem sucesso). No DN2820FYK, pelas estimativas, deve ser lento. Se as medições o confirmarem, a alternativa é um modelo mais pequeno (`qwen3.5:0.8b` ou `granite4:1b`) só para a conversa, com os lembretes tratados por regras no programa, sem depender da LLM. A escolha final vai ser decidida em janeiro, com as medições no DN2820FYK.

A AMALIA-9B, que o orientador me pediu para testar, fica prevista para a etapa 2. Não cabe no DN2820FYK.

### 3.2 Voz (síntese de fala)

Resumo de `docs/estudos/COMPARACAO-TTS.md`:

| Opção | Português de Portugal | Tamanho | Velocidade em CPU | Encaixe no RIC |
|---|---|---|---|---|
| Piper «tugão» medium (atual) | sim | 63 MB | muito rápida, corre num Raspberry Pi | funciona nas duas máquinas |
| Piper vozes `dii` / `miro` | sim | ~60 MB | igual | troca direta, por testar |
| Kokoro pt-PT | sim | 327 MB, PyTorch | estimada 0,4–1× tempo real no NUC5 | só no NUC5, se for preciso |
| Chatterbox | sim | grande | lenta | testado e descartado |
| XTTS v2 / F5-TTS | sim | grande | precisam de placa gráfica | fora de questão |

Escolhi o Piper porque tem sotaque de Portugal, é leve e corre depressa num processador sem AVX. O Kokoro também fala português de Portugal, mas precisa de PyTorch e não sei se corre bem sem AVX. O Chatterbox era demasiado pesado e lento para este hardware. As vozes `dii` e `miro` podem experimentar-se sem mudar código, só trocando o ficheiro do modelo. O `py -m ric bench` mede também o tempo do Piper em cada resposta. [PREENCHER: teste de audição com 3 a 5 pessoas, nota de 1 a 5 por voz, se o fizer]

---

## 4. Demonstração possível hoje

No PC de desenvolvimento, com `py -m ric ui` e o browser em `http://127.0.0.1:8787`, consigo mostrar isto em cerca de 5 minutos:

1. **Lembrete.** Carrego em Falar e digo «Lembra-me de regar as plantas daqui a 2 minutos». O RIC confirma com uma frase fixa. Quando chega a hora, o rosto fica laranja e o RIC avisa; respondo «já fiz» por voz ou carrego em Já fiz. Repito com Adiar para mostrar o reaviso.
2. **Conversa curta.** Pergunto «Olá RIC, como estás?» e depois uma pergunta simples. Mostro que, se pedir um lembrete de comprimidos, o RIC recusa e diz que é o cuidador que os marca.
3. **Gostos.** Digo «Gosto de fado». O RIC responde «Que bom! Vou lembrar-me que gostas de fado.» Depois pergunto «De que é que eu gosto?» e ele lê o que ficou guardado na base de dados.
4. **Ativação.** Experimento «ei RIC». Se não disparar, uso o botão Falar, que é o recurso previsto.

[PREENCHER: confirmar que o guião corre com o Wi-Fi desligado e gravar um vídeo para o site de provas]

---

## 5. Dificuldades e como as resolvi

**Palavra de ativação em inglês.** O treino do openWakeWord gera as frases de exemplo com uma voz inglesa. Com «ei ric» o modelo aprendeu um som tipo «Iai rick» e dispara mal quando se diz «ei RIC» à portuguesa. A solução é escrever a frase como um inglês a diria para soar ao nosso «ei»: `TARGET_PHRASE = ["ay rick"]` (e, se falhar, `"ey rick"` ou `"hey rick"`). Deixei os passos todos em `docs/ROTEIRO-WAKE-EI-RIC.md`, porque o notebook oficial está partido e precisei de várias correções para o pôr a funcionar. Até retreinar, o botão Falar resolve.

**Reconhecimento de voz.** O reconhecimento offline com o Whisper ainda é frágil. Uso o modelo `small`, que reconhece melhor o português do que o `base`, descarto os trechos em que o próprio Whisper indica que não há fala e encurtei o texto de contexto: com um contexto longo, o Whisper inventava frases inteiras. Ainda não validei a conversa contínua com microfone real e uma televisão ligada (o teste de ponta a ponta usou um microfone simulado no Chrome), nem no hardware final. Para o medir, o `py -m ric bench` calcula o WER sobre 10 frases gravadas por mim. [PREENCHER: WER médio das 10 gravações]

**Hardware.** Ainda não tive acesso às máquinas, por isso nada foi medido fora do PC de desenvolvimento. Resolvi a escolha com os critérios da secção 2.4, para que a decisão em janeiro dependa de números e não de impressões.

**Problemas encontrados e corrigidos no código.** Os testes reais com o Ollama mostraram erros que os testes automáticos não apanhavam:

- O modelo dizia «foi criado» sem ter criado o lembrete, por imitar as confirmações que ficavam no histórico. Tirei do histórico os turnos com ferramentas bem-sucedidas: passou de 3 falsas confirmações em 3 testes para 0.
- O modelo inventava a hora (15:00) quando a pessoa não a dizia, e copiava «Beber água» do exemplo da ferramenta. O programa passou a verificar se a hora e o título foram ditos.
- A palavra «cria» ativava as ferramentas na frase «criança». Passei a comparar palavras inteiras.
- Às 19:00, «amanhã às 20h» ficava para hoje. Corrigi o cálculo de «amanhã» e «depois de amanhã».
- Pedido às 19:52:40, «daqui a 1 minuto» tocava às 19:53:40 mas a frase dizia «às 19:53» e parecia atrasado. Agora, abaixo de uma hora, o RIC diz «daqui a 1 minuto».
- Na escuta contínua, o silêncio levava a «Não percebi. Podes repetir?», que é uma pergunta e abria outra escuta, em ciclo. Agora, sem fala, o RIC fica calado.
- Cerca de 1 resposta em 50 vinha vazia do modelo. O RIC repete o pedido uma vez antes de usar a frase de recurso.
- A síntese de voz bloqueava o vigilante dos lembretes. Passou a correr fora dessa zona, e o vigilante regista o atraso de cada disparo.

**Problemas da revisão de código.** Numa revisão ao código encontrei quatro problemas. Já estão todos corrigidos, e confirmei-o no código atual:

| Problema | Estado |
|---|---|
| Um lembrete diário ignorado ficava «expirado» para sempre e deixava de tocar nos dias seguintes | Corrigido: regista a falha no histórico e volta a agendar para o dia seguinte (`ric/reminders/service.py`) |
| O bloqueio de medicação só olhava para o tipo do lembrete: «comprimido da tensão» com o tipo «tarefa» passava | Corrigido: também verifica palavras do título (comprimido, xarope, insulina…) |
| A LLM não tinha histórico nem sabia a data e a hora, e por isso não percebia «amanhã» nem respostas curtas como «Às 16h.» | Corrigido: histórico curto em memória (6 mensagens) e data/hora no fim do prompt |
| A LLM esperava até 90 s por uma resposta antes de desistir | Corrigido: 20 s, configuráveis em `RIC_LLM_TIMEOUT`. O valor de 90 s ainda é o padrão interno da classe, mas a aplicação passa sempre os 20 s da configuração |

Uma segunda revisão, a 30/12/2026, mostrou mais oito problemas. Os 165 testes que havia nessa altura não os apanhavam, por isso cada correção tem agora um teste próprio:

| Problema | Estado |
|---|---|
| Com 3 avisos configurados só tocavam 2, e um lembrete diário confirmado ao primeiro aviso não tocava à hora certa no dia seguinte | Corrigido: tocam todos os avisos, todos os dias (`ric/reminders/service.py`, `ric/web/server.py`) |
| Um lembrete ignorado deixava o RIC em alerta, sem reagir a «ei RIC» | Corrigido: o painel fecha, o ecrã mostra o que ficou por responder e o RIC volta a ouvir |
| Com dois lembretes à mesma hora, o segundo tomava o lugar do primeiro no ecrã ao fim de 3 segundos, e «Já fiz» podia confirmar o errado | Corrigido: um alerta de cada vez |
| «Adiar» não recomeçava a contagem, e o lembrete adiado podia expirar sem tocar | Corrigido |
| O último áudio e as frases da pessoa ficavam gravados no computador | Corrigido: só com `RIC_DEBUG=1`, para desenvolvimento |
| Se o Ollama arrancasse depois do RIC, a conversa ficava indisponível até reiniciar | Corrigido: o RIC volta a testar a cada pedido |
| A rota da API que cria lembretes aceitava um campo «sou o cuidador», que deixava criar medicação sem PIN | Corrigido: o campo deixou de existir |
| Ao apagar por voz, a LLM podia indicar o lembrete errado, e um «Comprimido» guardado com o tipo «tarefa» apagava-se sem o cuidador | Corrigido: o programa escolhe pelo que a pessoa disse, e a regra da medicação é a mesma ao criar e ao apagar |

O banco de testes encontrou outro: em «Adoro ouvir histórias de antigamente», o RIC não usou a ferramenta e respondeu com o texto cru `Guarda_gosto("histórias antigas")`, que seria lido em voz alta. A causa era «adoro» não estar na lista de palavras que ativam as ferramentas de gostos. Acrescentei-a e o RIC passou a responder «Que bom! Vou lembrar-me que gostas de histórias de antigamente.». Também passei a bloquear qualquer chamada de ferramenta escrita em texto, mesmo com o nome trocado, para nunca ser lida em voz alta.

**Problemas que encontrei agora e ainda não corrigi:**

- O mesmo gosto pode ficar guardado duas vezes («fado e fado»).
- Na conversa livre, o `qwen2.5:3b` às vezes usa construções do Brasil («está sendo»), responde de forma estranha («De nada, domingo.») ou inventa factos («Mar de Tonel»). Isto não afeta os lembretes, mas pesa na escolha do modelo.

**Limite que não resolvi:** ainda não testei o RIC com pessoas idosas. Nesta PAP não há utentes reais envolvidos, por isso os testes de uso vão ser com família ou colegas. [PREENCHER: quem vai testar e quando]

---

## 6. Plano até à etapa 2

| Quando | O quê |
|---|---|
| até 31/01/2027 | Subfase 1.4 em atraso: instalar Mint XFCE no DN2820FYK, kiosk, correr `py -m ric bench` e medir a RAM; decidir entre DN2820FYK e NUC5i3RYH com os critérios da secção 2.4. Retreinar a palavra de ativação com `ay rick` |
| 09/01 a 31/01/2027 | 2.1 Música local por géneros (no PC, em paralelo com a 1.4) |
| 01/02 a 14/02/2027 | 2.2 Histórias guardadas, lidas pelo Piper |
| 15/02 a 28/02/2027 | 2.3 Memória: gostos, últimas 80 mensagens e um resumo |
| 01/03 a 10/03/2027 | 2.4 Modo cuidador com PIN; medicação e lembretes críticos só pelo cuidador |
| 11/03 a 17/03/2027 | 2.5 2.º relatório intercalar e autoavaliação (entrega a 17/03/2027) |

O `PLANEAMENTO.md` só fixa o início e o fim da etapa 2 (09/01/2027 a 17/03/2027). As datas internas são uma proposta minha. A música vai primeiro porque é a subfase que menos depende do hardware e pode avançar no PC enquanto a 1.4 espera pelo acesso às máquinas. Se a 1.4 se atrasar para fevereiro, encurto o tempo das histórias (2.2).

---

## 7. Autoavaliação (Anexo IV)

[PREENCHER: critérios exatos da grelha oficial do Anexo IV]

| Critério | Nota (escala da escola) | Justificação |
|---|---|---|
| Pontualidade e cumprimento de prazos | [PREENCHER] | [PREENCHER] |
| Autonomia e iniciativa | [PREENCHER] | [PREENCHER] |
| Qualidade do trabalho realizado | [PREENCHER] | [PREENCHER] |
| Organização e registo do trabalho | [PREENCHER] | [PREENCHER] |
| Resolução de problemas | [PREENCHER] | [PREENCHER] |
| Relação com o orientador | [PREENCHER] | [PREENCHER] |

**O que correu bem:** [PREENCHER]  
**O que correu pior:** [PREENCHER]  
**O que vou mudar na etapa 2:** [PREENCHER]

---

## Anexos

- Arquitetura completa: `docs/ARQUITETURA.md`
- Planeamento: `docs/PLANEAMENTO.md`
- Comparações: `docs/estudos/COMPARACAO-LLM.md`, `docs/estudos/COMPARACAO-TTS.md`, `docs/estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md`
- Treino da palavra de ativação: `docs/ROTEIRO-WAKE-EI-RIC.md`
- Diagramas: `docs/design/arquitetura-ric.html`, `estados-ric.html`, `sequencia-voz-ric.html`, `fluxo-lembretes-ric.html`
- Explicação do código: `docs/codigo/`
- Decisões e diário: `docs/relatorio/decisoes.md`, `docs/relatorio/diario/2026-12.md`
