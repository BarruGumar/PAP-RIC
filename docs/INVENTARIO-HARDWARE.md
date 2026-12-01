# Inventário de hardware — RIC (PAP)

**Atualizado:** 2026-11-25  
**Princípio:** reaproveitar primeiro; só comprar se o reaproveitado não cumprir o requisito.  
**Debate completo + plano de arquitectura Via B:** [`estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md`](estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md).

## Decisão (em aberto — pré-projeto)

Ainda se avaliam **dois caminhos** para o cérebro. A escolha final fica documentada aqui e no orçamento quando fechar.

| Via | Cérebro | Estado |
|---|---|---|
| **A — NUC** | Intel **NUC5i3RYH** (i3-5010U) → 16 GB DDR3L | Candidato; já possui; prototipagem actual |
| **B — Raspberry Pi** | **Pi 5 (8 GB) + AI HAT+ 2** (Hailo-10H) | Candidato; recomendação dos professores; estudo em [`estudos/RASPBERRY-PI-AI-HAT.md`](estudos/RASPBERRY-PI-AI-HAT.md) |

**Reserva (não é cérebro da demo):** NUC **DN2820FYK** (Celeron N2820) — insuficiente para LLM + STT juntos.  
**UI (ambas as vias):** ecrã **tactile** (HDMI/DP ou HDMI + USB toque) no mesmo equipamento, `http://127.0.0.1:8787`. Sem tablet à parte.  
**Áudio:** microfone + colunas (emprestar ou comprar).  
**Corpo mínimo:** estrutura parada tipo gato (cabeça = ecrã). Ver [`estudos/VISUAL-E-CORPO.md`](estudos/VISUAL-E-CORPO.md).  
**Orçamento:** [`ORCAMENTO.md`](ORCAMENTO.md) (cenários A e B).

Critérios para fechar: latência da LLM na demo, tools de lembrete, custo, reaproveitamento, esforço de integração (Ollama vs hailo-ollama / SO).

---

## Componentes principais

| # | Componente | Origem | Estado | Função no RIC | Compra? | Notas |
|---|---|---|---|---|---|---|
| 1 | **Intel NUC5i3RYH** (i3-5010U) | Já possui | **Via A** — a avaliar | Cérebro: SO, SQLite, voz, Ollama, UI | Não (máquina) / Sim (RAM) | Já corre `qwen2.5:3b` + tools no protótipo |
| 2 | Intel NUC DN2820FYK (Celeron) | Já possui | Reserva | Não é cérebro | Não | CPU/RAM insuficientes |
| 3 | RAM 2×8 GB DDR3L-1600 1,35 V | A adquirir se Via A | Planeado | 16 GB no NUC5i3RYH | Sim (Via A) | Sem 16 GB, 3B + Whisper apertam |
| 4 | SSD (M.2 ou 2,5") | Verificar no NUC | A confirmar | Sistema + modelos | Só se faltar | Via A |
| 5 | **Raspberry Pi 5 8 GB** | A adquirir se Via B | **Via B** — a avaliar | Cérebro anfitrião | Sim (Via B) | ~198 € (Mauser, nov 2026) |
| 6 | **AI HAT+ 2** (Hailo-10H) | A adquirir se Via B | **Via B** — a avaliar | Acelerador LLM/VLM | Sim (Via B) | ~244 €; modelos HEF ~1–1,5B típicos |
| 7 | AI HAT+ 13/26 TOPS (Hailo-8/8L) | — | Não preferido | Visão, não LLM GGUF | Não | Não resolve conversa do RIC |
| 8 | Ecrã tactile | Emprestar ou comprar | Pendente | Rosto kiosk + toque | Talvez | Cabeça do corpo; NUC = Mini-HDMI/Mini-DP + USB |
| 9 | Microfone USB / jack | Emprestar ou comprar | Pendente | STT | Talvez | |
| 10 | Colunas / altifalante | Emprestar ou comprar | Pendente | TTS + alertas + música | Talvez | |
| 11 | Arduino | — | Fora desta PAP | Locomoção | Não | Fora de âmbito |

## Meta de reaproveitamento

- Objetivo: ≥ 50% dos componentes principais reutilizados.
- **Via A** favorece reaproveitamento (NUC já existe).  
- **Via B** é compra nova (~500 € só o cérebro); só se desempenho/escola o justificarem.

---

## Comparação resumida (candidatos)

| Critério | Via A — NUC5i3 + 16 GB | Via B — Pi 5 + AI HAT+ 2 |
|---|---|---|
| Custo cérebro | ~35–50 € (RAM) | ~490–550 € (+ acessórios) |
| LLM | `qwen2.5:3b` Ollama (já testado) | Sobretudo **1–1,5B** HEF (~7–9 tok/s) |
| Tools lembretes | Já no protótipo | Revalidar (hailo-ollama) |
| SO previsto | Linux Mint XFCE | Raspberry Pi OS (stack Hailo) |
| Reaproveitamento | Alto | Baixo (compra) |
| Estudo detalhado | Este inventário + orçamento | [`estudos/RASPBERRY-PI-AI-HAT.md`](estudos/RASPBERRY-PI-AI-HAT.md) |

### Os dois NUCs (referência)

| Função RIC | NUC5i3RYH (i3) | DN2820FYK (Celeron) |
|---|---|---|
| Lembretes offline | Sim | Sim |
| LLM `qwen2.5:3b` + voz | Sim (devagar) | Quase inviável |
| Demo júri = lembretes | Sim | Sim |

### Limitações honestas

- **NUC i3 (2015):** LLM em CPU pode ser lento; STT continua frágil; lembretes não dependem da LLM.  
- **Pi + HAT+ 2:** custo alto; modelo tipicamente mais pequeno; mudança de stack; AI HAT+ “clássico” (26 TOPS) **não** substitui o LLM.
