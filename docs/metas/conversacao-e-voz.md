# Conversação e voz

## O que é

A voz não é opcional. A literacia digital de muitos idosos é baixa. Falar e ouvir (TTS e STT) é uma das melhores formas de interagirem com o RIC.

Falar com o RIC como se fala com uma pessoa normal. A fala é em português de Portugal. O RIC interpreta o que é dito. Não se limita a comandos fixos.

A conversação entra na PAP até à entrega (18/06/2027).

## Como a pessoa a usa (fala e ouve)

TTS: o RIC fala. STT: a pessoa fala e o RIC percebe, para não depender de escrever.

A pessoa fala à sua maneira e o RIC percebe a intenção. O mesmo vale para todas as coisas, não só para lembretes. Exemplo: para criar um lembrete há inúmeras formas de a pessoa pedir. O RIC tem de perceber o pedido na mesma.

Botões grandes e texto ficam como apoio (quem ouve mal, ou quando o reconhecimento falha). Não substituem a voz.

## Como o Pedro a idealiza

A referência é o modo de voz do ChatGPT: quase parece que se está a conversar com alguém.

A fala é em português de Portugal. O RIC interpreta o que é dito e não se limita a comandos fixos. A pessoa fala à sua maneira e o RIC percebe a intenção, em todas as coisas.

Ainda por descrever pelo Pedro: voz de quem, duração das respostas, interrupção a meio.

## O que esta meta não faz

Não diagnostica nem prescreve.

O que a conversa não deve fazer para além disso: Ainda por descrever pelo Pedro.

## Offline ou só com Internet

Deve funcionar offline nas funções essenciais.

## O que o protótipo já faz hoje

App nova `ric/`: Piper TTS; botão **Falar** → Whisper STT → Ollama (`qwen2.5:3b`) → resposta falada; tools ler lembretes. Wake-word contínuo «RIC» ainda não.

**Conversa contínua (2026-12-03):** depois de responder, o RIC faz um bip e fica à escuta sem wake word (~8 s após uma pergunta, ~4 s após uma resposta normal). Ver [`docs/CONVERSA-CONTINUA.md`](../CONVERSA-CONTINUA.md).

O reconhecimento no navegador enviava o áudio à Google e saiu. A análise do orientador (Piper tugão, faster-whisper, Kokoro) está em [`docs/FEEDBACK-ORIENTADOR.md`](../FEEDBACK-ORIENTADOR.md). Um Qwen que ouve áudio foi investigado em 2026-10-16 e não entra. A nota está em [`docs/TABELA-LLMS.md`](../TABELA-LLMS.md).
