# Decisões do projeto

Cada decisão grande do RIC, com a data em que ficou escrita. As primeiras vêm do `CONTEXTO-PAP.md` (§8–§10), da `docs/ARQUITETURA.md` e da `docs/PLANEAMENTO.md`. As novas entram aqui no dia em que se tomam.

## D1 — Qwen com entrada de áudio fica de fora (2026-10-16)

**Escolha:** o RIC não usa um Qwen que ouve áudio diretamente. O caminho é Whisper (ouvir) → LLM de texto → Piper (falar).
**Porquê:** esse modelo não corre no Ollama e pede GPU.
**Fonte:** `CONTEXTO-PAP.md` §9 e `docs/TABELA-LLMS.md`.

---

## D2 — Arquitetura acordada, níveis 0–5 (2026-10-25)

**Escolha:** um só processo Python no equipamento: lembretes, base de dados SQLite, voz, LLM local e a página do rosto em `http://127.0.0.1:8787` (REST `/api/v1` + WS `/ws`). O plano cobre só o entregável da PAP; a visão completa fica documentada à parte.
**Porquê:** regra de ouro — os lembretes e o núcleo offline não dependem da LLM nem da Internet.
**Fonte:** `docs/ARQUITETURA.md` e `CONTEXTO-PAP.md` §8–§9.

---

## D3 — Corpo físico: um gato parado (2026-11-12)

**Escolha:** gato de cabeça grande e tronco pequeno, parado, sem copiar uma personagem.
**Fonte:** `CONTEXTO-PAP.md` §9 e `docs/estudos/VISUAL-E-CORPO.md`.

---

## D4 — Voz do RIC: Piper tugão medium (2026-11-14)

**Escolha:** voz por defeito Piper `pt_PT-tugão-medium` (Piper 1.5.0). A versão antiga fica como cópia de segurança.
**Alternativa:** Chatterbox (Resemble AI), testado e descartado por ser demasiado pesado e lento para o hardware alvo.
**Fonte:** `docs/PLANEAMENTO.md` e `docs/codigo/ric_voice.md`.

---

## D5 — NUC5i3RYH é o caminho principal (2026-12-01)

> Substituída pela D8 (2026-12-11).

**Escolha:** o cérebro do RIC é um Intel NUC5i3RYH com 16 GB, com Linux Mint XFCE e Ollama `qwen2.5:3b`.
**Alternativas:** Raspberry Pi 5 8 GB + AI HAT+ 2 fica como alternativa estudada; o DN2820FYK fica de reserva, porque não chega para LLM + reconhecimento de voz.
**Fonte:** `CONTEXTO-PAP.md` §9–§10 e `docs/ARQUITETURA.md`.

---

## D6 — Lembretes por voz validados pelo programa (2026-12-03)

**Problema:** o `qwen2.5:3b` inventava horas e títulos e confirmava lembretes que não tinha criado.
**Escolha:** o modelo só propõe; o programa valida. A hora e o título têm de ser ditos pela pessoa (senão o RIC pergunta), as horas relativas («daqui a uma hora») são calculadas pelo relógio, o lembrete é único salvo «todos os dias», e as confirmações e a recusa de medicação são frases fixas.
**Fonte:** `CONTEXTO-PAP.md` §9 e `docs/codigo/ric_llm.md`.

---

## D7 — Conversa contínua e resposta a alertas por voz (2026-12-03)

**Problema:** cada frase precisava da wake word, mesmo para responder a uma pergunta do RIC.
**Escolha:** depois de responder, bip e escuta sem wake word (~8 s após uma pergunta, ~4 s nos outros casos); pára com silêncio, despedida ou 6 turnos. Os alertas respondem-se por voz («já fiz» / «adia») sem LLM; um «sim» solto não confirma.
**Porquê:** numa conversa, repetir «ei RIC» corta o ritmo; num lembrete de medicação, confirmar por engano é pior do que não perceber.
**Fonte:** `CONTEXTO-PAP.md` §9 e `docs/CONVERSA-CONTINUA.md`.

---

## D8 — DN2820FYK passa a máquina-alvo; NUC5i3RYH fica de reserva (2026-12-11)

**Escolha:** o cérebro do RIC passa a ser o Intel NUC DN2820FYK (Celeron N2820, 2 núcleos, sem AVX, máx. 8 GB), se for suficiente. O NUC5i3RYH (16 GB) fica de reserva.
**Porquê:** reaproveitamento. Se o equipamento mais fraco chegar, o mais forte fica livre para outra função. Os riscos são conhecidos: sem AVX o Ollama pode ser muito lento ou nem arrancar (alternativa: compilar `llama.cpp`), e a memória tem metade da largura de banda.
**Critérios para passar ao NUC5i3RYH** (medidos no DN2820 com `py -m ric bench` e `docs/estudos/FRASES-TESTE.md`): resposta a uma frase simples > ~5 s; tool certa com argumentos válidos < ~80 % das frases; RAM > ~6,5 GB; STT com WER > 25 %.
**Consequência:** a subfase 1.4 (deploy) fica para janeiro de 2027, por falta de acesso ao hardware. O modelo LLM só se decide com essas medições.
**Fonte:** `docs/estudos/COMPARACAO-LLM.md`, `CONTEXTO-PAP.md` §9–§10, `docs/RELATORIO-1.md` §2.4.

---

## D9 — Ciclo dos alertas e apagar por voz (2026-12-30)

**Problema:** a revisão do código mostrou que o último aviso não tocava, que um lembrete ignorado deixava o RIC sem ouvir «ei RIC», que um lembrete diário podia falhar no dia seguinte e que, por voz, se podia apagar o lembrete errado.
**Escolha:**
- Tocam todos os avisos (3 por defeito, de 2 em 2 minutos). Sem resposta, 2 minutos depois do último o painel fecha, o ecrã mostra o que ficou por responder e a falha fica no histórico.
- Um alerta de cada vez: o segundo espera pelo primeiro, no máximo cerca de 6 minutos por cada lembrete à frente. «Adiar» recomeça a contagem.
- Para apagar por voz, o programa escolhe pelas palavras da pessoa e ignora o `id` da LLM. Na dúvida pergunta. Não pede confirmação antes, mas diz o que apagou.
- Medicação: a mesma regra para criar e para apagar. A API deixou de aceitar «sou o cuidador»; até haver PIN (etapa 2) não se cria medicação por nenhum caminho.
**Alternativa:** mostrar os alertas todos ao mesmo tempo. Ficou de fora porque «Já fiz» podia confirmar o lembrete errado.
**Fonte:** `docs/superpowers/specs/2026-12-30-correcoes-antes-relatorio-design.md`, `docs/codigo/ric_reminders.md` e `docs/codigo/ric_llm.md`.

---
