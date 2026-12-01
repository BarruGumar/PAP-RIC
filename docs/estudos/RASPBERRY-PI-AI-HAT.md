# Pesquisa — Raspberry Pi + AI HAT para o RIC (PAP)

**Data:** 2026-11-23 (ligado ao pré-projeto 2026-11-24)  
**Contexto:** professores recomendaram Raspberry Pi com AI HAT.  
**Estado no pré-projeto:** cérebro **em avaliação** — Via A (NUC) vs Via B (Pi + AI HAT+ 2). Ver `INVENTARIO-HARDWARE.md` e `ORCAMENTO.md`.  
**Debate ponto a ponto + arquitectura completa Via B (comparação justa):** [`COMPARACAO-NUC-VS-PI-ARQUITETURA.md`](COMPARACAO-NUC-VS-PI-ARQUITETURA.md).  
**Objetivo deste ficheiro:** preços, famílias de HAT e benchmarks Hailo face ao NUC5i3RYH + 16 GB.  
**Preços PT:** Mauser (IVA incluído), consultados ~nov 2026 — confirmar stock antes de comprar.

---

## 1. O que o RIC precisa (critérios)

| Função | Requisito PAP |
|---|---|
| LLM local | Conversa pt-PT + **tools** (criar lembrete, música, …) |
| Modelo actual | `qwen2.5:3b` no Ollama (já validado no PC do Pedro) |
| STT | Whisper / faster-whisper local |
| TTS | Piper tugão |
| UI | Kiosk touch `127.0.0.1:8787` |
| Núcleo | Offline; lembretes **sem** LLM |
| SO alvo (plano) | Linux Mint XFCE |
| Orçamento | Reaproveitar primeiro |

---

## 2. Famílias de AI HAT (não confundir)

| Produto | Chip | TOPS | RAM no HAT | Bom para | LLM generativo? |
|---|---|---|---|---|---|
| **AI HAT+** (13 TOPS) | Hailo-8L | 13 | Não | Visão (YOLO, câmara) | **Não** acelera GGUF/Ollama |
| **AI HAT+** (26 TOPS) | Hailo-8 | 26 | Não | Visão multi-rede | **Não** acelera GGUF/Ollama |
| **AI HAT+ 2** | Hailo-10H | 40 INT4 | **8 GB** dedicados | LLM/VLM compilados HEF | **Sim**, modelos Hailo pré-compilados |

**Ponto crítico para os professores:** o AI HAT+ “clássico” (13/26 TOPS, ~130 € na Mauser) é excelente para **visão**, não substitui um LLM tipo ChatGPT local. Para linguagem, a peça certa é o **AI HAT+ 2** (Hailo-10H).

Fontes: [raspberrypi.com/products/ai-hat-plus-2](https://www.raspberrypi.com/products/ai-hat-plus-2/), Hailo Model Zoo GenAI, reviews (Tom's Hardware, localaiscout, schwab.sh).

---

## 3. Desempenho LLM no AI HAT+ 2 (Hailo-10H)

Modelos oficiais / benchmarks públicos (~jan–out 2026):

| Modelo | ~tok/s | Sensação na demo |
|---|---|---|
| Qwen2 / Qwen2.5 **1.5B** | ~7–9 | Aceitável para respostas curtas |
| DeepSeek-R1-Distill 1.5B | ~7–8 | Idem |
| Llama 3.2 **3B** (quando disponível no stack) | ~2,5–3 | Lento para conversa com idoso |
| Qwen2.5 **3B** (Ollama GGUF no PC) | (CPU/NUC) | Já usado no RIC; **não** é o mesmo binário Hailo |

Notas:

- No HAT+ 2 os modelos são ficheiros **HEF** + **hailo-ollama**, não o GGUF do Ollama “normal”.
- O stack oficial Raspberry Pi (HailoRT ~5.1.1) lista sobretudo **1–1,5B**. Modelos maiores (Qwen3 4B, etc.) pedem versões Hailo mais novas e/ou só cabem com os 8 GB do HAT.
- **Function calling / tools:** há variantes Hailo “function calling”, mas **não** é o mesmo pipeline que o RIC já tem com tools Ollama. Há risco de regressão nos lembretes por voz.
- Whisper no Hailo: Base sim em apps Hailo; Small/Medium dependem de versão — o RIC hoje usa faster-whisper no CPU.

TTFT típico 1.5B no Hailo-10H: ~0,3–0,7 s (bom). Velocidade de geração ~8 tok/s ≈ ler em voz alta; frases longas demoram.

---

## 4. Preços aproximados (Portugal, Mauser, IVA)

### Opção A — Pi 5 + AI HAT+ 2 (GenAI)

| Item | ≈ € |
|---|---|
| Raspberry Pi 5 **8 GB** | **198** |
| AI HAT+ **2** (Hailo-10H) | **244** |
| Fonte oficial ~27 W | 12–20 |
| Active Cooler | 8–15 |
| microSD 64 GB (ou NVMe + HAT) | 10–40 |
| Caixa compatível HAT | 15–35 |
| **Subtotal cérebro** | **≈ 490–550** |
| + ecrã tactile + mic + colunas (se comprar) | +0–125 |
| **Teto kit completo** | **≈ 550–680** |

### Opção B — Pi 5 + AI HAT+ 26 TOPS (só visão)

| Item | ≈ € |
|---|---|
| Pi 5 8 GB | 198 |
| AI HAT+ 26 TOPS | **130** |
| Acessórios | ~50 |
| **Subtotal** | **≈ 380** |

Útil se o projecto fosse câmara/YOLO. **Não resolve** o LLM do RIC.

### Opção C — plano actual (já no orçamento PAP)

| Item | ≈ € |
|---|---|
| NUC5i3RYH (já possui) | **0** |
| RAM 2×8 GB DDR3L | **35–50** |
| SSD / ecrã / áudio (se faltar) | 0–180 |
| **Teto** | **≈ 70–230** |

---

## 5. Comparação directa para o RIC

| Critério | NUC5i3 + 16 GB (plano) | Pi 5 + HAT+ 2 | Pi 5 + HAT+ 26 TOPS | NUC DN2820 (Celeron) |
|---|---|---|---|---|
| Custo cérebro | **0–50 €** (RAM) | **~500 €** | ~380 € | 0 € (insuficiente) |
| LLM actual `qwen2.5:3b` | **Sim** (Ollama) | Não nativo; descer a **1.5B** HEF | Não no HAT | Não viável |
| Tools lembretes | Já funciona | Revalidar / risco | N/A | — |
| Whisper + Piper + UI | Cabe com 16 GB | Pi livre + HAT para LLM (bom split) | LLM na CPU do Pi (aperto) | Não |
| SO | Mint XFCE (plano) | **Raspberry Pi OS** (recomendado Hailo) | Pi OS | Mint possível |
| Privacidade offline | Sim | Sim | Sim | — |
| Consumo / tamanho | Maior | Excelente | Excelente | Excelente |
| Alinhamento “reaproveitar” | **Alto** | Compra nova | Compra nova | Alto mas fraco |
| Adequação demo PAP | **Alta** | Média (mudança de stack) | Baixa para voz+LLM | Baixa |

---

## 6. Cenários possíveis (se os professores insistirem)

### Cenário 1 — Manter NUC (recomendado para entrega 2027)
- Comprar só RAM 16 GB.
- Escrever no relatório: Pi+HAT estudado; custo e modelos 1.5B vs 3B; escolha pelo reaproveitamento e tools já testados.
- Pi fica como **trabalho futuro** / prova de conceito pós-PAP.

### Cenário 2 — Pi + HAT+ 2 como cérebro da demo
- Aceitar modelo **1.5B**, latência ~8 tok/s, stack Hailo.
- Reescrever cliente LLM (`hailo-ollama` em vez de Ollama GGUF).
- Validar tools de lembrete **antes** de comprometer a etapa 1.
- Orçamento sobe ~500 € + tempo de integração.

### Cenário 3 — Híbrido (só se sobrar tempo/dinheiro)
- NUC = cérebro da demo.
- Pi + HAT+ 2 = anexo “estudo de edge AI” / cartaz / vídeo comparativo.
- Não duplicar o caminho crítico.

### Cenário 4 — Pi + HAT+ 26 TOPS
- Só faz sentido se houver **câmara** e visão (fora do must actual).
- Não comprar só porque “tem AI HAT”.

---

## 7. Resposta sugerida aos professores

> O AI HAT clássico (13/26 TOPS) acelera visão, não o LLM do RIC. O HAT+ 2 (Hailo-10H, ~244 € + Pi 5 ~198 € ≈ 500 €) corre bem modelos **1–1,5B** (~7–9 tok/s), com modelos pré-compilados Hailo. O nosso protótipo já corre **qwen2.5:3b** com tools de lembrete num NUC reaproveitado; com 16 GB de RAM (~40 €) fechamos o must da PAP sem comprar placa nova. Se a escola quiser investir em Pi+HAT+2, propomos como **linha futura** ou POC paralelo, com a limitação 1.5B e a mudança de software documentadas.

---

## 8. Fontes

- Raspberry Pi — [AI HAT+ 2](https://www.raspberrypi.com/products/ai-hat-plus-2/) (~200 USD MSRP)
- Mauser PT — Pi 5 8 GB ≈ 197,64 €; AI HAT+ 2 ≈ 244,44 €; AI HAT+ 26 TOPS ≈ 129,99 €
- Hailo Model Zoo GenAI — lista de modelos HEF / versões HailoRT
- localaiscout.com — modelos e tok/s (out 2026)
- schwab.sh — benchmarks HAT+ 2 (~8 tok/s em 1.5B; ~2,7 em Llama 3.2 3B)
- Tom's Hardware — review AI HAT+ 2
- Docs PAP — `FEEDBACK-ORIENTADOR.md`, `ORCAMENTO.md`, `INVENTARIO-HARDWARE.md`

## 9. Actualizar quando

- Confirmar preços Mauser no dia da compra.
- Se a escola oferecer Pi+HAT emprestado → reavaliar Cenário 2/3 sem custo.
- Se Hailo publicar Qwen 3B/tools estáveis no Pi OS oficial → rever decisão.
