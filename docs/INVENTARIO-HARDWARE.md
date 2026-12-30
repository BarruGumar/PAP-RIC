# Inventário de hardware — RIC (PAP)

**Atualizado:** 2026-12-30  
**Princípio:** reaproveitar primeiro; só comprar se o reaproveitado não cumprir o requisito.  
**Debate completo + plano de arquitectura Via B:** [`estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md`](estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md).

## Decisão (D8, 2026-12-11)

O cérebro é um **NUC reaproveitado**. O DN2820FYK é a máquina-alvo **se for suficiente**; se não for, passa-se para o NUC5i3RYH. Falta medir as duas (janeiro de 2027).

| Via | Cérebro | Estado |
|---|---|---|
| **A — máquina-alvo** | Intel **NUC DN2820FYK** (Celeron N2820, 2 núcleos, sem AVX, máx. 8 GB) | Já possui; por instalar e medir |
| **A — reserva** | Intel **NUC5i3RYH** (i3-5010U) → 16 GB DDR3L | Já possui; entra se o DN2820FYK falhar os critérios |
| **B — Raspberry Pi** | **Pi 5 (8 GB) + AI HAT+ 2** (Hailo-10H) | Alternativa estudada, não escolhida; recomendação dos professores; estudo em [`estudos/RASPBERRY-PI-AI-HAT.md`](estudos/RASPBERRY-PI-AI-HAT.md) |

**Risco conhecido:** sem AVX, a LLM e o reconhecimento de voz podem ser lentos demais no DN2820FYK. Os lembretes não dependem deles.  
**UI (ambas as vias):** ecrã **tactile** (HDMI/DP ou HDMI + USB toque) no mesmo equipamento, `http://127.0.0.1:8787`. Sem tablet à parte.  
**Áudio:** microfone + colunas (emprestar ou comprar).  
**Corpo mínimo:** estrutura parada tipo gato (cabeça = ecrã). Ver [`estudos/VISUAL-E-CORPO.md`](estudos/VISUAL-E-CORPO.md).  
**Orçamento:** [`ORCAMENTO.md`](ORCAMENTO.md) (cenários A e B).

Passa-se para o NUC5i3RYH se, no DN2820FYK: resposta a uma frase simples > ~5 s; tools certas < ~80 %; RAM > ~6,5 GB; ou WER > 25 %. Detalhe em [`relatorio/decisoes.md`](relatorio/decisoes.md) (D8).

---

## Componentes principais

| # | Componente | Origem | Estado | Função no RIC | Compra? | Notas |
|---|---|---|---|---|---|---|
| 1 | **Intel NUC5i3RYH** (i3-5010U) | Já possui | **Reserva** | Cérebro, se o DN2820FYK não chegar | Não (máquina) / Sim (RAM) | Ainda não testado: o protótipo corre no PC |
| 2 | **Intel NUC DN2820FYK** (Celeron) | Já possui | **Máquina-alvo** | Cérebro: SO, SQLite, voz, LLM, UI | Não | Sem AVX, máx. 8 GB; falta medir |
| 3 | RAM 2×8 GB DDR3L-1600 1,35 V | A adquirir só se passar ao NUC5i3RYH | Condicional | 16 GB no NUC5i3RYH | Só nesse caso | Sem 16 GB, 3B + Whisper apertam |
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
| LLM `qwen2.5:3b` + voz | Estimado: devagar | Estimado: muito lento; pode precisar de modelo menor ou regras |
| Demo júri = lembretes | Sim | Sim |

### Limitações honestas

- **DN2820FYK (2014):** sem AVX, o Ollama pode ser muito lento ou nem arrancar (alternativa: compilar `llama.cpp`).  
- **NUC i3 (2015):** LLM em CPU pode ser lento; STT continua frágil; lembretes não dependem da LLM.  
- **Pi + HAT+ 2:** custo alto; modelo tipicamente mais pequeno; mudança de stack; AI HAT+ “clássico” (26 TOPS) **não** substitui o LLM.
