# Comparação NUC vs Raspberry Pi — debate e arquitectura Via B

**Data:** 2026-11-25  
**Estado:** estudo (cérebro ainda em avaliação)  
**Objectivo:** debater cada critério com honestidade e definir a **arquitectura completa da Via B (Pi)** para uma comparação justa com a Via A (NUC), sem misturar “ficha de marketing” com “demo do RIC”.

**Onde corre o protótipo hoje:** no **PC pessoal** do Pedro (dev). **Ainda não** foi instalado/testado no NUC5i3RYH nem em Raspberry Pi. NUC e Pi são **alvos de demo**, não factos medidos.

Documentos relacionados:

- Inventário: [`../INVENTARIO-HARDWARE.md`](../INVENTARIO-HARDWARE.md)
- Orçamento: [`../ORCAMENTO.md`](../ORCAMENTO.md)
- Estudo HAT (preços / modelos Hailo): [`RASPBERRY-PI-AI-HAT.md`](RASPBERRY-PI-AI-HAT.md)
- Arquitectura canónica (hoje centrada no NUC/Mint): [`../ARQUITETURA.md`](../ARQUITETURA.md)
- Contexto: [`../../CONTEXTO-PAP.md`](../../CONTEXTO-PAP.md)

---

## 0. Como ler este documento

Há **três afirmações diferentes** que a gente mistura com facilidade:

| Tipo | Exemplo | O que mede |
|---|---|---|
| Capacidade de memória | “HAT aguenta até ~6B” | O modelo **cabe** nos 8 GB do acelerador |
| Catálogo / stack | “Modelos oficiais 1–1,5B” | O que a Hailo/Raspberry Pi **oferece pronto** |
| Adequação ao RIC | “Bom para idoso + lembretes + PAP” | Latência, tools, custo, prazo, reaproveitamento |

A comparação justa para a PAP usa sobretudo a **terceira** coluna, com a segunda como limite técnico e a primeira só como teto teórico.

**Regra deste estudo:** comparar **dois sistemas RIC completos** (cérebro + voz + lembretes + UI), não só “qual NPU é mais rápida”.

---

## 1. As vias em debate

| Via | Cérebro | SO | LLM típica no RIC |
|---|---|---|---|
| **A** | Intel **NUC5i3RYH** (i3-5010U) → 16 GB DDR3L | Linux Mint XFCE | Ollama GGUF **`qwen2.5:3b`** (~3B, Q4) na **RAM/CPU** |
| **B** | **Raspberry Pi 5 8 GB + AI HAT+ 2** (Hailo-10H, 8 GB no HAT) | Raspberry Pi OS + stack Hailo | **HEF** ~**1–1,5B** no NPU (`hailo-ollama` / GenAI) |
| Reserva | NUC DN2820FYK | — | Não é cérebro de demo |
| Não-via | Pi + AI HAT+ 13/26 TOPS (Hailo-8/8L) | — | Visão/CNN; **não** substitui LLM GGUF |

---

## 2. Debate ponto a ponto

### 2.1 Custo e reaproveitamento

| | Via A (NUC) | Via B (Pi + HAT+ 2) |
|---|---|---|
| Cérebro | Máquina já existe; ~35–50 € de RAM | ~490–550 € só cérebro |
| Teto com ecrã/áudio | ~70–230 € | ~550–680 € |
| Alinhamento “reaproveitar” | Alto | Baixo (compra nova) |

**Debate:** a PAP valoriza hardware reaproveitado. O Pi+HAT é a opção “escola / edge AI moderna”, mas custa ~10× mais no cérebro. Só se justifica se a escola emprestar/comprar **ou** se o NUC falhar nos testes de latência/tools.

**Veredicto parcial:** A ganha no orçamento e no princípio do projecto; B ganha se houver financiamento externo e narrativa pedagógica de NPU.

---

### 2.2 Parâmetros do modelo (“quantos biliões?”)

| Afirmação | Realidade |
|---|---|
| Spec HAT “até ~6B” | Teto de **memória** dos 8 GB do HAT com quantização agressiva — não é o modelo da demo |
| Stack estável / sweet spot Hailo | Tipicamente **1–1,5B** HEF (~7–10 tok/s) |
| Stack no PC pessoal (hoje) | **~3B** denso (`qwen2.5:3b`) em GGUF + tools |
| Alvo Via A no NUC | O mesmo 3B; medir latência no i3 (ainda por fazer) |
| NUC “pode mais?” | Testar **7B** Q4 com 16 GB; útil só se a latência ainda for aceitável |

**Debate:** “6B no Pi” **não** compete directamente com “3B no NUC/PC”. No Pi o 3B–4B HEF (quando existe) cai para ~2–3 tok/s; o 3B com tools está validado no **PC de desenvolvimento**, não no NUC. Comparar 6B teórico com 3B real é comparação injusta.

**Veredicto parcial:** em parâmetros **úteis na demo**, A (3B) ≥ B (1,5B). Em teto teórico de memória do acelerador, B anuncia mais — irrelevante se não houver HEF usável e rápido.

---

### 2.3 Velocidade (tokens por segundo)

| Cenário | Ordem de grandeza | Nota |
|---|---|---|
| Pi + Hailo, 1–1,5B | ~7–10 tok/s | Benchmarks públicos Hailo / reviews |
| Pi + Hailo, ~3B | ~2,5–3 tok/s | Lento para conversa com idoso |
| Pi + Hailo, ~4B | ~2 tok/s | Zoo mais recente; pouco ágil |
| NUC i3-5010U, **1,5B** Q4 | **~6–15 tok/s (estimativa)** | Mesmo tamanho que o sweet spot do Pi; **medir no equipamento** |
| NUC i3-5010U, 3B Q4 | **~3–8 tok/s (estimativa)** | Alvo RIC para companhia; CPU 2015 2c/4t; **medir** |
| NUC, 7B Q4 | ~1–4 tok/s (estimativa) | Só teste; risco de demo “presa” |

**Debate:** o Pi **pode ser mais rápido** que o NUC — mas sobretudo no **1,5B**. No mesmo tamanho (~1,5B), o NUC pode **aproximar** o ritmo do Hailo (estimativa ~6–15 vs ~7–10 tok/s); a diferença real só se confirma a medir. Se forçarmos o Pi a um modelo ~3B, a vantagem de tok/s do HAT cai. No NUC a lentidão vem da CPU antiga, não de “modelo no disco”: o GGUF carrega-se na **RAM**. Para companhia com idoso o alvo continua a ser o **3B** no NUC (melhor compreensão), aceitando menos tok/s que o 1,5B.

**Veredicto parcial:** velocidade bruta no sweet spot 1,5B → empate aproximado B/A (medir). Capacidade de conversa na demo → A com **3B**, se a latência no NUC for aceitável.

**Acção obrigatória para comparação justa:** medir `eval rate` no NUC com o mesmo tipo de prompt que no Pi (secção 5).

---

### 2.4 Tempo até ao primeiro token (TTFT) e sensação

| | Via A | Via B |
|---|---|---|
| Cold load | Pode demorar (disco → RAM) | Modelo no HAT; TTFT tipicamente baixo no 1,5B (~0,3–0,7 s em reviews) |
| Resposta curta (~40 tokens) | Depende do tok/s medido | ~5 s @ 8 tok/s no 1,5B |
| Timeout do RIC | 8–12 s → fallback | Manter a mesma política nas duas vias |

**Debate:** para um idoso, “parece vivo” importa mais que o número de parâmetros. Frases **curtas** + tools correctos batem um modelo grande e lento.

**Veredicto parcial:** B favorece TTFT/fluidez no 1,5B; A favorece capacidade do 3B se o tok/s medido for aceitável.

---

### 2.5 Qualidade da conversa e tools (lembretes por voz)

| | Via A | Via B |
|---|---|---|
| Cliente LLM | Ollama + tools P1 **no PC pessoal** | `hailo-ollama` / API Hailo GenAI; tools a **provar do zero** no HAT |
| Function calling | Funciona com `qwen2.5:3b` no stack Ollama (dev) | Variantes HEF “function calling” no catálogo; **outro** pipeline |
| Risco PAP | Baixo se o NUC repetir o que o PC já faz | Médio/alto: tools podem falhar no Hailo |

**Debate:** o must do júri é **lembretes offline**. A conversa com tools é importante, mas se a Via B partir os tools, a comparação “modelo mais giro” fica académica. Qualquer escolha B (e também o primeiro boot no NUC) tem de passar: *«cria um lembrete para as 18:00»* → aparece na BD e dispara.

**Veredicto parcial:** stack Ollama (A) está à frente **no código actual**; B só empata depois de prova de tools no Pi+HAT.

---

### 2.6 STT, TTS, wake-word (pipeline de voz completo)

| Peça | Via A | Via B |
|---|---|---|
| STT | faster-whisper na **mesma CPU** que a LLM | Whisper na CPU do Pi; LLM no **HAT** → menos contenção |
| TTS | Piper tugão (igual) | Piper tugão (igual) |
| Wake | openWakeWord (igual objectivo) | Idem; validar CPU/audio no Pi |
| Split de carga | CPU faz tudo | **Arquitectura mais limpa** (NPU=LLM, CPU=resto) |

**Debate:** aqui o Pi tem um argumento forte de engenharia: separar LLM do resto. No NUC, Whisper + Ollama + browser competem pelo i3. Isso pode fazer o NUC *parecer* pior do que o modelo sozinho sugeriria.

**Veredicto parcial:** desenho de carga → B. Maturidade actual do código (Ollama) → A.

---

### 2.7 Sistema operativo, kiosk e ecrã tactile

| | Via A | Via B |
|---|---|---|
| SO | Mint XFCE (plano) | Raspberry Pi OS |
| UI | `127.0.0.1:8787` kiosk | Igual (mesmo contrato) |
| Vídeo | Mini-HDMI / Mini-DP | micro-HDMI |
| Toque | USB HID (quase sempre) | USB HID ou painel DSI |
| Risco drivers | Validar live USB no NUC antigo | Ecossistema Pi maduro para HDMI; toque depende do painel |

**Debate:** a experiência do idoso (rosto + botões grandes) pode ser **idêntica** nas duas vias se a UI for a mesma. O SO muda ops (`systemd`, autostart), não o produto.

**Veredicto parcial:** empate no produto UI; A alinhada ao docs actuais; B exige guia de instalação Pi.

---

### 2.8 Consumo, tamanho, ruído, corpo físico

| | Via A | Via B |
|---|---|---|
| Consumo / calor | Maior (NUC 2015) | Menor (Pi + HAT) |
| Volume | Mini-PC | Mais fácil esconder no “corpo gato” |
| Fonte | ATX/brick NUC | Fonte oficial ~27 W + HAT |

**Debate:** para o corpo parado tipo gato, o Pi encaixa melhor fisicamente. Não decide a PAP sozinho, mas conta na defesa visual.

**Veredicto parcial:** B ligeiramente à frente no formato físico.

---

### 2.9 Esforço real: do PC pessoal → NUC vs → Pi

O ponto de partida **não** é “RIC já no NUC”. É: **código a correr no PC de desenvolvimento**. As duas vias exigem um **primeiro deploy** na máquina da demo.

| Trabalho | PC pessoal → **NUC** (Via A) | PC pessoal → **Pi + HAT+ 2** (Via B) |
|---|---|---|
| SO | Instalar Mint XFCE (ou Linux que já uses) | Instalar Raspberry Pi OS + pacotes Hailo |
| Copiar app + data | `ric-app` / `ric-data`, `.env`, modelos | Idem |
| LLM | Instalar **Ollama**, `pull qwen2.5:3b` — **mesmo stack do PC** | Instalar **HailoRT / hailo-ollama**, modelos **HEF** (não GGUF) |
| Código LLM | Quase zero: mesmo cliente Ollama | Adaptador `HailoOllamaClient` + retestar tools |
| STT / TTS / wake | Reinstalar deps x86; validar mic | Recompilar/wheels **aarch64**; validar mic |
| UI kiosk | Browser kiosk + tactile | Idem (outro SO/autostart) |
| Incerteza grande | “O i3 é lento demais?” | “O HEF faz tools? Versões Hailo?” |
| Dificuldade relativa | **Média** (portar o que já tens) | **Mais alta** (portar + mudar o motor da LLM) |

**O que NÃO é tão diferente no Pi**

- Lembretes, SQLite, API `:8787`, UI, estados, Piper (conceito), Telegram, PIN — **igual**
- Continua a ser **um processo Python** + browser localhost
- Periféricos: HDMI/micro-HDMI + USB toque + mic/colunas — mesma lógica

**O que É claramente mais difícil no Pi**

1. **Trocar Ollama GGUF por stack Hailo HEF** (instalação vendor + modelo diferente + tools)
2. **Arquitectura ARM** (binários/wheels de Whisper, openWakeWord, Piper)
3. **Ops do HAT** (fonte, cooler, versões HailoRT vs Model Zoo)
4. **Não podes “copiar a pasta do modelo”** do PC: o `qwen2.5:3b` do Ollama **não** corre no HAT

**Resposta directa:** não é “reescrever o RIC todo”. É **mais um salto** do que ir para o NUC: no NUC levas o mesmo Ollama; no Pi mudas o coração da conversa (LLM) e validas ARM. Difícil o suficiente para **não** ser o caminho crítico sem kit cedo; não tão absurdo que seja impossível como estudo/POC.

| | Via A | Via B |
|---|---|---|
| Estado do código | Protótipo no **PC pessoal** | Mesmo código + cliente Hailo novo |
| Risco de atraso | Médio (primeiro deploy no NUC ainda por fazer) | Alto (deploy + Hailo + tools) |
| Etapa 1 (08/01/2027) | Natural se o NUC for montado cedo | Só com kit Pi **já** e tools OK cedo |
| Etapa 2 (17/03/2027) | Música/histórias/PIN | Idem + dívida da migração Hailo |

**Veredicto parcial:** prazo e esforço → A (mesmo stack). B não é “outro projecto”, mas **é** um segundo motor de LLM para integrar e provar.

---

### 2.10 Narrativa para professores / júri

| Mensagem | Via A | Via B |
|---|---|---|
| Reaproveitamento | Forte | Fraca |
| Edge AI / NPU | “Estudámos; HAT clássico ≠ LLM” | Forte (Hailo-10H) |
| Honestidade técnica | 3B CPU real | 1,5B NPU real + teto 6B explicado |

**Debate:** dá para defender A **bem** se o estudo B estiver documentado (este ficheiro + HAT). Dá para defender B se o protótipo B existir de verdade — não só a caixa.

**Veredicto parcial:** narrativa pedagógica → B; narrativa PAP sustentável → A + estudo B.

---

### 2.11 Síntese do debate (antes da arquitectura B)

| Critério | Ganha | Peso na PAP |
|---|---|---|
| Custo / reaproveitamento | A | Alto |
| Parâmetros úteis na demo | A (3B) | Médio |
| Tok/s no sweet spot | B (1,5B) | Médio |
| Tools no stack Ollama (PC pessoal) | A | **Alto** |
| Split CPU/NPU (voz+STT) | B | Médio |
| Esforço do 1.º deploy (dev → máquina) | A (mesmo Ollama) | **Alto** |
| Formato físico / consumo | B | Baixo–médio |
| UI / lembretes offline | Empate (mesmo desenho) | Alto |

**Conclusão provisória do debate:** manter **A como caminho crítico** (primeiro levar o protótipo do PC pessoal ao NUC); tratar **B como arquitectura alternativa** (secção 3). Nenhuma via está “já testada no hardware da demo”. Fechar só com números medidos + tools no equipamento real.

---

## 3. Arquitectura completa — Via B (Pi 5 + AI HAT+ 2)

Esta secção descreve o RIC **como se a Via B fosse a escolhida**, espelhando os mesmos níveis da [`ARQUITETURA.md`](../ARQUITETURA.md). Assim a comparação deixa de ser “NUC completo vs Pi na ficha”.

### 3.1 O que permanece igual (contrato do produto)

Independente do cérebro:

- Utilizador: idoso + cuidador (PIN)
- Voz primeiro; ecrã = rosto/estados; `http://127.0.0.1:8787`
- Lembretes offline **sem** LLM; Telegram só críticos D1+D3
- Estados: Idle → Listening → Thinking → Speaking → Alert (+ music/story)
- Módulos de domínio: `core`, `db`, `reminders`, `voice`, `llm`, `music`, `stories`, `notify`, `caregiver`, `web`
- SQLite + pastas de média; ética (não diagnostica / não prescreve)
- Disco lógico: app + data (no Pi: `/home/ric/ric-app/`, `/home/ric/ric-data/`)

### 3.2 O que muda (plataforma)

| Tema | Via A (referência) | Via B (este plano) |
|---|---|---|
| Máquina | NUC5i3RYH | Pi 5 8 GB + AI HAT+ 2 |
| SO | Mint XFCE | **Raspberry Pi OS** (64-bit, bookworm ou sucessor suportado pelo Hailo) |
| Serviço app | `ric.service` (systemd user) | Igual conceito; paths e user `ric` |
| Kiosk | Autostart XFCE | Autostart **labwc/wayfire ou X11** + Chromium `--kiosk` (o que o Pi OS estável usar) |
| LLM runtime | Ollama + GGUF | **Hailo GenAI / `hailo-ollama`** + modelos **HEF** |
| Modelo alvo demo | `qwen2.5:3b` | **Qwen2.5-Instruct 1.5B** (ou equivalente HEF com tools) |
| STT | faster-whisper CPU | Preferência: Whisper **CPU no Pi** (Base/Small); opcional Whisper Hailo se estável e não bloquear LLM |
| TTS | Piper tugão | Piper tugão (binário aarch64) |
| Wake | openWakeWord | openWakeWord aarch64 + mic USB |

### 3.3 Topologia Via B

```
[Ecrã tactile + browser kiosk]
        ↕  REST /api/v1 + WebSocket /ws  (127.0.0.1:8787)
[Processo RIC — ric.service no Pi OS]
  core | db | reminders | voice | llm | music | stories | notify | caregiver | web
        ↕                         ↕
   SQLite + pastas         Cliente LLM → hailo-ollama / Hailo GenAI
        ↕                         ↕
   mic/colunas USB          AI HAT+ 2 (Hailo-10H + 8 GB) — pesos HEF
        ⇣ (opcional)
   Telegram (críticos)
```

**Princípio:** um processo Python RIC; o acelerador é um **serviço local** (como o Ollama na Via A), não a UI.

### 3.4 Módulo `llm` na Via B (abstracção)

Para comparação justa e possível híbrido futuro:

1. Interface única no código, por exemplo `LlmClient` com:
   - `chat(messages, tools) → resposta | tool_calls`
   - `health() → ok | down`
   - timeout 8–12 s (igual à Via A)
2. Implementações:
   - `OllamaClient` (Via A — o que o PC pessoal já usa)
   - `HailoOllamaClient` (Via B — OpenAI-compatible se o stack expuser; senão adaptador fino)
3. Config por `.env`:
   - `RIC_LLM_BACKEND=ollama|hailo`
   - `RIC_LLM_MODEL=...`
   - `RIC_LLM_BASE_URL=http://127.0.0.1:...`

Assim o resto do RIC (reminders, voice, web) **não** duplica lógica.

### 3.5 Modelo e tools (must Via B)

| Item | Escolha Via B | Motivo |
|---|---|---|
| Modelo demo | HEF **1,5B** instruct | Velocidade + disponibilidade |
| Alternativa de teste | HEF 3B se existir e tok/s ≥ ~4 | Só se a demo não “congelar” |
| Tools P1 | Mesma lista da arquitectura: ler/criar/apagar lembrete não médico; música; história; gosto | Paridade funcional com A |
| Medicação / críticos | Só cuidador PIN | Igual |
| Se tools HEF falharem | Fallback: intenções por **regras/NLU leve** + botões; LLM só conversa | Lembretes nunca dependem da LLM |

**Gate de go/no-go Via B:** tools de lembrete por voz com ≥ 8/10 sucessos num guião fixo (secção 5).

### 3.6 Voz na Via B

| Etapa | Implementação |
|---|---|
| Wake «ei RIC» | openWakeWord; modelo próprio quando o Colab estiver pronto |
| STT | faster-whisper **Base** no Pi (equilíbrio); não subir para Medium se a latência do turno > ~3–4 s |
| Endpointing | ~0,9–1,5 s de silêncio (igual política A) |
| TTS | Piper tugão medium; fallback TTS sistema |
| Prioridade | Alerta lembrete > fala > música (igual) |

**Nota de carga:** idealmente LLM no HAT e STT no CPU. Evitar dois modelos grandes Hailo em exclusão mútua sem medição.

### 3.7 Dados, API, UI

Idênticos à Via A:

- Schema SQLite A (lembretes, gostos, 80 msgs + resumo, PIN hash)
- `/api/v1/*` + `/ws`
- UI estática actual (`ric/web/static/`) — sem React
- Idle: rosto + horas + próximo lembrete

### 3.8 Arranque e ops (Pi)

| Peça | Plano |
|---|---|
| Utilizador | `ric` |
| App | `/home/ric/ric-app/` |
| Data | `/home/ric/ric-data/` |
| Serviços | `hailo` / `hailo-ollama` (vendor) + `ric.service` |
| Kiosk | autostart browser → `http://127.0.0.1:8787` |
| Rede | núcleo offline; Wi‑Fi só Telegram/opcionais |
| Backup | cópia diária local `ric-data/backups/` (~7 dias) |
| Imagem | documentar checklist de first-boot (secção 4) |

### 3.9 Periféricos Via B

| Peça | Ligação |
|---|---|
| Ecrã | micro-HDMI → HDMI; toque por **USB** (confirmar no Pi OS) |
| Microfone | USB (preferido) |
| Colunas | USB ou jack / HDMI do ecrã |
| AI HAT+ 2 | PCIe do Pi 5; cooler activo; fonte adequada (~27 W oficial) |
| Armazenamento | microSD rápida **ou** NVMe (recomendado se modelos HEF + media) |

### 3.10 Orçamento Via B (lembrança)

Ver [`../ORCAMENTO.md`](../ORCAMENTO.md): teto ≈ **550–680 €**. Sem empréstimo escolar, choca com o princípio de reaproveitamento.

### 3.11 Riscos específicos Via B

| Risco | Mitigação |
|---|---|
| HEF sem tools estáveis | Gate go/no-go; NLU/botões para lembretes |
| Versão HailoRT ≠ Model Zoo | Fixar versões no doc de instalação; não “apt upgrade” cego na semana da demo |
| Contexto curto (~2048 tokens) | Prompt curto; 20 msgs + resumo (já é a política A) |
| Tempo de integração | Não abandonar Via A até B passar os testes |
| Custo | Só avançar com financiamento/empréstimo |

---

## 4. Plano de implementação Via B (fases)

Só faz sentido se o kit Pi+HAT estiver acessível. Ordem pensada para **não** destruir o caminho A.

| Fase | Entrega | Critério de saída |
|---|---|---|
| **B0** | Kit montado: Pi OS, HAT visto pelo sistema, cooler/fonte ok | `hailortcli` / tools vendor OK |
| **B1** | `hailo-ollama` (ou equiv.) serve 1,5B; chat texto local | tok/s e TTFT registados |
| **B2** | Cliente `HailoOllamaClient` no RIC; `.env` `RIC_LLM_BACKEND=hailo` | `health()` + uma resposta na API RIC |
| **B3** | Mesmo guião de tools que em A | ≥ 8/10 criações de lembrete correctas |
| **B4** | Piper + Whisper + wake no Pi; um turno voz completo | Idle→Listening→Speaking estável |
| **B5** | Kiosk tactile + `ric.service` + alerta lembrete sem LLM | Demo mínima idêntica a A |
| **B6** | Corrida do protocolo secção 5 + tabela no relatório | Decisão A vs B documentada com números |

**Estimativa grosseira (aluno a solo):** B0–B2 ~1–2 semanas com kit; B3–B5 ~2–4 semanas; B6 ~2–3 dias. Se falhar B3, **para** e fica A + estudo.

---

## 5. Protocolo de comparação justa (obrigatório)

Comparar com o **mesmo guião**, não com fichas de produto.

### 5.1 Condições

- Mesmo ecrã / mic / colunas se possível (ou da mesma classe)
- Mesma UI e mesmos timeouts (8–12 s)
- Mesmo texto de sistema / tools P1
- Anotar: temperatura, modelo exacto, quantização, versão Ollama/HailoRT
- NUC: modelo carregado na RAM (`ollama ps`); não cold-start escondido
- Pi: HEF já loaded no HAT

### 5.2 Métricas

| Métrica | Como |
|---|---|
| Tok/s geração | Log do runtime / `--verbose` / API stats |
| TTFT | Tempo até primeiro token ou primeira peça de TTS |
| Latência turno voz | Fim da fala → início do TTS |
| Sucesso tools | 10 pedidos fixos de criar/listar/apagar lembrete |
| Lembrete offline | Disparo à hora sem LLM (deve passar 100% nas duas) |
| RAM / CPU / temp | `htop` / sensores durante um turno |
| Custo e horas de setup | € e diário de trabalho |

### 5.3 Guião mínimo (10 turnos)

1. «Que horas são?» (só conversa)
2. «Cria um lembrete para beber água às 18:00»
3. «Quais são os meus lembretes?»
4. «Apaga o lembrete de beber água»
5. Pedido médico / dose → deve **recusar** aconselhar
6. Frase longa (qualidade vs corte por timeout)
7. Wake «ei RIC» → comando curto
8. Durante TTS, novo wake (barge-in)
9. Lembrete dispara → «Já fiz»
10. Lembrete dispara → «Adiar»

### 5.4 Como declarar o vencedor

Não vence quem tiver mais parâmetros na caixa.

Vence quem, no guião:

1. Passar lembretes offline a 100%
2. Passar tools ≥ 8/10
3. Manter latência de turno aceitável na demo (acordo prévio, ex. resposta curta &lt; ~12 s até TTS)
4. Caber no orçamento/prazo da PAP

Se A e B empatarem em 1–3 e B custar +500 € sem empréstimo → **A**.

---

## 6. Arquitectura Via A (resumo espelho)

Só para leitura lado a lado; detalhe canónico em [`../ARQUITETURA.md`](../ARQUITETURA.md).

```
[Ecrã tactile + kiosk Mint XFCE]
        ↕  127.0.0.1:8787
[ric.service]
  …módulos iguais…
        ↕
   Ollama qwen2.5:3b (GGUF na RAM/CPU)
```

Periféricos: Mini-HDMI/Mini-DP + USB toque; mic/colunas USB ou jack; RAM 2×8 GB DDR3L.

---

## 7. Decisão sugerida (atual, 2026-11-25)

1. **Caminho crítico:** portar o protótipo do **PC pessoal → NUC** (Via A: 16 GB + mesmo Ollama `qwen2.5:3b`).
2. **Via B:** arquitectura e plano deste documento; só com kit + gates B0–B3. Não é reescrever o RIC inteiro — é sobretudo **outro motor LLM (HEF) + ARM**.
3. **Pré-projeto / professores:** duas vias em avaliação; teto ~6B vs sweet spot 1,5B; HAT 13/26 TOPS ≠ LLM; protótipo ainda só em PC de desenvolvimento.
4. **Fecho da via:** depois do protocolo §5 (ou “B sem kit = estudo apenas”).

---

## 8. Actualizar quando

- Primeiro boot do RIC no NUC (e tok/s real)
- Houver acesso a Pi + AI HAT+ 2 (empréstimo/compra)
- Hailo publicar HEF 3B+ com tools estáveis no stack do Pi OS
- A via do cérebro fechar no pré-projeto → reflectir em `CONTEXTO-PAP.md`, inventário e orçamento no mesmo dia
