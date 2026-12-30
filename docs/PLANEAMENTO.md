# Planeamento do RIC

**Aluno:** Pedro Albuquerque  
**Turma:** 3-TIS  
**Orientador:** Gil Ribeiro  
**Trabalho:** RIC — Robô Interativo Companheiro  
**Atualizado:** 2026-12-30 (hardware alinhado com a decisão D8)

Um aluno, fora das aulas. A voz é a forma principal de uso; o ecrã mostra o rosto e só revela texto/botões quando necessário. SO alvo do protótipo: **Linux Mint XFCE**. Hardware: **NUC DN2820FYK** como máquina-alvo, se for suficiente, e **NUC5i3RYH** de reserva; Raspberry Pi 5 + AI HAT+ 2 como alternativa estudada (não é etapa à parte).

As fichas em [`docs/metas/`](metas/README.md) dizem o que cada função é. A arquitetura (incl. detalhe ops §6) está em [`docs/ARQUITETURA.md`](ARQUITETURA.md). Este ficheiro diz **como e quando**.

## Processo

O mesmo processo vale para cada meta, quando chegar a vez dela.

1. Fechar só os pontos «ainda por descrever» dessa meta.
2. Definir o mínimo que se demonstra nessa etapa.
3. Fazer a função a falar e a ouvir, em português de Portugal. Rosto no ecrã tactile; botões/texto como apoio.
4. O núcleo (lembretes, voz, música local, histórias guardadas, perfil) **não depende da Internet**.
5. Registar o que ficou de fora e o que o protótipo já faz, na ficha e no [`CONTEXTO-PAP.md`](../CONTEXTO-PAP.md).

## Calendário oficial (âncora)

Fonte: COORD.007 Regulamento da PAP 2026/27 (23/11/2026). Detalhe no [`CONTEXTO-PAP.md`](../CONTEXTO-PAP.md) §12.

| Etapa | De | Até | Entrega escolar |
|---|---|---|---|
| **1** | **07/11/2026** | 08/01/2027 | 1.º relatório intercalar + autoavaliação |
| **2** | 09/01/2027 | 17/03/2027 | 2.º relatório intercalar + autoavaliação |
| **3** | 18/03/2027 | 21/05/2027 | 3.º relatório intercalar + autoavaliação |
| Final | 22/05/2027 | 18/06 + até 09/07/2027 | Relatório final + defesa (fora das 3 etapas de desenvolvimento) |

Planificação (Anexo I): 06/11/2026 — a Etapa 1 **começa no dia seguinte** (07/11/2026). Aceitação pelo Conselho Pedagógico: 30/11/2026.

Exactamente **3 etapas** de desenvolvimento (= 3 relatórios intercalares). Cada etapa tem **subfases** internas (1.1…, 2.1…, 3.1…). Não há 4.ª etapa de produto.

---

## Etapa 1 — Núcleo fiável + voz (07/11/2026 a 08/01/2027)

**Objectivo:** demonstrar lembretes offline + conversa básica por voz no caminho NUC (ou pelo menos pipeline completo no PC, com deploy NUC iniciado).

| Subfase | Foco | Estado (2026-12-30) |
|---|---|---|
| **1.1** | Lembretes + API `:8787` + UI kiosk (rosto, Já fiz / Adiar) | Feito no PC |
| **1.2** | Voz: STT Whisper + TTS Piper + LLM `qwen2.5:3b` + tools básicos de lembrete | Feito no PC (+ tools gostos, conversa contínua) |
| **1.3** | Wake-word contínuo; alvo «ei RIC» (`ric.onnx`); botão fallback | Parcial: `ric.onnx` instalado, pronúncia frágil (retreinar `ay rick`) |
| **1.4** | Deploy no **DN2820FYK** (Mint XFCE, kiosk, medir com `py -m ric bench`) | Adiado para janeiro de 2027 (sem acesso ao hardware) |
| **1.5** | 1.º relatório + autoavaliação (o que funciona / limites / hardware) | Em curso ([`RELATORIO-1.md`](RELATORIO-1.md)) |

**Must da etapa 1:** lembretes sem LLM; um turno voz completo; tools criar/listar lembrete não médico.

**Nota:** [`PLANEAMENTO-ETAPA-1.md`](PLANEAMENTO-ETAPA-1.md) ainda descreve o legado; prevalece este ficheiro e a arquitetura de 2026-10-25.

---

## Etapa 2 — Companhia e cuidador (09/01/2027 a 17/03/2027)

| Subfase | Foco | Estado (2026-11-26) |
|---|---|---|
| **2.1** | Música local (pastas + `catalogo.json` + player) | Por fazer |
| **2.2** | Histórias (txt/meta ± áudio + TTS) | Por fazer |
| **2.3** | Memória/gostos (80 msgs + resumo + perfil mínimo) | Por fazer |
| **2.4** | Modo cuidador PIN + medicação/críticos só cuidador | Por fazer |
| **2.5** | 2.º relatório + autoavaliação | Por fazer |

**Must da etapa 2:** música + histórias locais + memória mínima + PIN cuidador estáveis.

**Stretch nesta etapa (só se 2.1–2.4 estáveis):** não abrir agenda/meteo ainda — isso fica na etapa 3.

---

## Etapa 3 — Avisos, polish e fecho técnico (18/03/2027 a 21/05/2027)

| Subfase | Foco | Estado (2026-11-26) |
|---|---|---|
| **3.1** | Telegram D1+D3 (falha de crítico) via `notify` | Por fazer |
| **3.2** | Polish voz/rosto/kiosk/tactile + testes do guião de demo | Por fazer |
| **3.3** | Docs, ética, limites; corpo mínimo físico se ainda pendente | Por fazer |
| **3.4** | Stretch se sobrar: agenda, livros, meteo, história LLM, barge-in duck | Opcional |
| **3.5** | 3.º relatório + autoavaliação | Por fazer |

**Must da etapa 3:** aviso Telegram em falha de crítico; polish + testes do guião; docs/ética alinhados ao protótipo real.

---

## Depois das 3 etapas (fecho escolar)

Não é 4.ª fase de produto — só calendário de entrega:

| Até | O quê |
|---|---|
| 18/06/2027 | Relatório final e entrega do trabalho |
| até 09/07/2027 | Apresentação e defesa perante o júri |

---

## Must / stretch / fora (resumo)

Ver tabela completa em [`ARQUITETURA.md`](ARQUITETURA.md) secção 3.

- **Must:** companheiro por voz (rosto, wake-word, STT/TTS), lembretes, música, histórias locais, memória mínima, cuidador local, aviso Telegram em falha de crítico.
- **Stretch:** agenda rica, livros, meteo, história LLM, barge-in duck.
- **Fora desta PAP:** BackOffice, notícias completas, locomoção, diagnóstico; canal de comunicação próprio = visão do projeto final (módulo `notify` preparado para trocar a implementação).

BackOffice e canal próprio de monitorização remota **não** entram nestas etapas como produto. O Telegram na PAP é o aviso mínimo de falha crítica; a arquitetura isola `notify` para substituir depois.

**Hardware:** DN2820FYK = máquina-alvo da demo, NUC5i3RYH = reserva (critérios na D8); o desenvolvimento é no PC. Pi + AI HAT+ 2 = alternativa estudada (custo, desempenho, esforço); não abre etapa extra.

---

## Estrutura do trabalho

| Onde | Para quê |
|---|---|
| [`docs/metas/`](metas/README.md) | O que cada função é |
| [`docs/ARQUITETURA.md`](ARQUITETURA.md) | Sistema informático acordado |
| `docs/PLANEAMENTO.md` | Como e quando (este ficheiro) |
| `archive/legacy/` + novo `ric/` | Legado arquivado; app Python (API+UI no mesmo processo) |
| [`CONTEXTO-PAP.md`](../CONTEXTO-PAP.md) | Fonte de verdade do projeto |

### Ordem de código (dentro das etapas)

1. API + SQLite lembretes + UI mínima  
2. Voz (wake → STT → LLM → TTS)  
3. Deploy NUC  
4. Música / histórias / memória / PIN  
5. Telegram / polish  

Ver [`ARQUITETURA.md`](ARQUITETURA.md) §6.11.

### Backlog de voz (quando o Pedro estiver em casa)

- **Default UI (2026-11-14):** Piper **tugão medium Piper 1.5.0** (`ric-data/vozes/pt_PT-tugao-medium.onnx`) — retrain HF `main` (base `hifi_tts_92`). Backup antigo: `extras/pt_PT-tugao-medium-v1.0.onnx`.
- **Sem rotina de updates:** o tugão ficou ~3 anos sem mudança; updates são irregulares — não vale a pena verificar de tempos a tempos.
- **TTS:** **Piper** tugão medium. Chatterbox **descartado** (pesado/lento demais para a PAP). Não há variante high/quality do tugão no catálogo.
- **Voz própria / fine-tune:** fora do caminho crítico da PAP.
- Critérios: naturalidade em pt-PT (não BR), clareza para idoso, latência no PC reciclado, tamanho/RAM.

### Fatia voz wake→STT→LLM (estado)

- Feito: botão **Falar**, Whisper STT, `VoiceSession`, API `/voice/*`, Ollama `qwen2.5:3b` + tools ler/criar/apagar lembretes não médicos, resposta em Piper; Chatterbox descartado; listagem só activos; diário reagenda ao confirmar; watchdog com `lag=`/`tts=` e TTS fora do lock; **wake contínuo** openWakeWord + `sounddevice` (modelo temporário `hey_jarvis`; UI grava em `wake_detected`).
- Em falta: retreinar `ric.onnx` com `ay rick` (roteiro em `docs/ROTEIRO-WAKE-EI-RIC.md`); deploy no DN2820FYK (1.4); tools P1 música/história; cuidador PIN.
