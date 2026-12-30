# RIC — comparação de LLMs locais (2026-12-11)

> Escrito quando o NUC5 ainda era o alvo final. Desde 2026-12-11 o alvo é o **DN2820FYK** (se for suficiente); o NUC5i3RYH fica de reserva.

Contexto: hoje `qwen2.5:3b` (Ollama) com tools de lembretes e gostos. Máquinas: **DN2820FYK** (Celeron N2820, 2 núcleos, **sem AVX**, DDR3L num só canal ~10,7 GB/s) e **NUC5i3RYH** (i3-5010U, AVX2, 16 GB DDR3L em dois canais ~25,6 GB/s).

Regra prática em CPU: a velocidade de geração ≈ largura de banda da RAM ÷ tamanho do modelo. Sem AVX (DN2820) também fica limitado pelo cálculo, e o **processamento do prompt** (system + tools ≈ 800–1500 tokens) passa a ser o maior atraso.

## Tabela

t/s = tokens gerados por segundo. **Estimativas por cálculo, não medidas** — confirmar com `ollama run <modelo> --verbose`.

| Modelo | Tag Ollama | Disco (Q4) | RAM total aprox. | t/s DN2820 | t/s NUC5 | Tools | Português | Nota |
|---|---|---|---|---|---|---|---|---|
| Qwen2.5 3B (atual) | `qwen2.5:3b` | 1,9 GB | ~2,5–3 GB | ~0,5–1,5 | ~4–6 | bom, estável | bom | referência de qualidade; lento no DN2820 |
| Qwen2.5 1.5B | `qwen2.5:1.5b` | ~1,0 GB | ~1,5 GB | ~2–3 | ~8–11 | razoável | bom | troca direta, mesmo formato de tools |
| Qwen2.5 0.5B | `qwen2.5:0.5b` | ~0,4 GB | ~0,8 GB | ~5–8 | ~18–25 | fraco | razoável | só conversa simples |
| **Qwen3.5 2B** | `qwen3.5:2b` | ~1,3 GB (Q4_K_M) | ~2 GB | ~1,5–2,5 | ~7–10 | bom para o tamanho | bom | melhor candidato para o NUC5; usar `think:false`; inclui visão |
| **Qwen3.5 0.8B** | `qwen3.5:0.8b` | 0,8 GB (Q8) + visão + draft ≈ 1,3 GB | ~1,5 GB | ~3–5 | ~12–16 | básico | razoável/bom | **melhor candidato para o DN2820** (conversa) |
| Granite 4.0 1B | `granite4:1b` | ~1,1 GB | ~1,5 GB | ~2–3 | ~8–12 | bom (BFCLv3 ~51 no H-1B) | PT listado oficialmente | foco em tools e instruções |
| Granite 4.0 350M | `granite4:350m` | ~0,25 GB | ~0,5 GB | ~8–12 | ~30+ | básico | PT listado | o mais rápido; respostas pobres |
| Granite 4.1 3B | (HF / `ibm/granite4:3b` p/ 4.0) | ~2,1 GB | ~2,7 GB | ~0,5–1,5 | ~4–6 | muito bom | PT listado | alternativa ao qwen2.5:3b, sem «thinking» |
| LFM2.5 1.2B | `LiquidAI/lfm2.5-1.2b-instruct` | 0,7 GB | ~1 GB | ~3–5 | ~14–18 | bom (BFCLv3 49) | **não lista PT** | muito rápido em CPU, mas sem português → descartar |
| Llama 3.2 3B / 1B | `llama3.2:3b` / `:1b` | 2,0 / 1,3 GB | ~2,7 / ~1,8 GB | ~0,5–1,5 / ~2–3 | ~4–6 / ~9–12 | médio (1B fraco) | PT oficial | sem vantagem sobre Qwen |
| Gemma 4 E2B | `gemma4:e2b` | 7,2 GB (com visão/áudio) | >7 GB | ✗ | ~1–2 | bom | bom | pesado demais para estas máquinas |

## Recomendação

1. **DN2820:** `qwen3.5:0.8b` (ou `granite4:1b`) só para conversa. Lembretes por **parser determinístico** (regex «lembra-me de X às HH:MM») antes do LLM — modelos <1B falham muito em tool calling.
2. **NUC5 (se for preciso):** testar `qwen3.5:2b` (`think:false`) contra o `qwen2.5:3b` atual. Alternativa: `granite4:1b`.
3. **Maior ganho independente do modelo:**
   - Manter o início do prompt **sempre igual** (system + tools) para o Ollama reutilizar a cache KV. A data/hora vai **no fim** (ex.: no início da mensagem do utilizador), não no system prompt — senão a cache parte-se a cada minuto e o prompt inteiro é reprocessado.
   - `keep_alive: -1` (modelo sempre carregado), `num_ctx` 2048, `num_thread` = núcleos físicos (2).
   - Só enviar tools quando são precisas (já existe `select_tools`).
   - Streaming por frase.
4. **Ollama no DN2820:** sem AVX pode correr numa variante de CPU mais antiga e lenta, ou falhar com `illegal instruction`. Se falhar: compilar `llama.cpp` com `-DGGML_NATIVE=ON` e usar o `llama-server` (API compatível com OpenAI).

## Fontes
- Qwen3.5 Small (0.8B/2B/4B/9B, mar/2026): https://gigazine.net/gsc_news/en/20260303-qwen-3-5-small ; https://ollama.com/library/qwen3.5:0.8b ; https://unsloth.ai/docs/models/qwen3.5
- LFM2.5: https://ollama.com/LiquidAI/lfm2.5-1.2b-instruct:q4_0
- Granite 4 / 4.1: https://ollama.com/ibm/granite4:micro-q4_1 ; https://www.ibm.com/granite/docs/models/granite4-1
- Gemma 4 E2B no Ollama: https://ollama.com/library/gemma4:e2b
- Modelos <1B vs 1–3B em tool calling: https://huggingface.co/papers/2511.22138
- Medições em CPU: https://itsfoss.com/testing-local-llms-without-gpu
