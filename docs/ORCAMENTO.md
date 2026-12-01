# Orçamento — RIC (PAP)

**Aluno:** Pedro Albuquerque  
**Atualizado:** 2026-11-24  
**Inventário:** [`INVENTARIO-HARDWARE.md`](INVENTARIO-HARDWARE.md)  
**Estudo Pi/HAT:** [`estudos/RASPBERRY-PI-AI-HAT.md`](estudos/RASPBERRY-PI-AI-HAT.md)

## 1. Princípio

Reaproveitar primeiro. O cérebro **ainda não está fechado**: avaliam-se a **Via A (NUC)** e a **Via B (Raspberry Pi + AI HAT+ 2)**. Software livre = 0 €. Ecrã tactile, microfone e colunas: emprestar se possível.  
Debate e arquitectura Via B: [`estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md`](estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md).

## 2. Duas vias (em avaliação)

| Peça | Via A — NUC | Via B — Raspberry Pi |
|---|---|---|
| Cérebro | NUC5i3RYH (já possui) → 16 GB RAM | Pi 5 8 GB + AI HAT+ 2 |
| Reserva | DN2820FYK (não é demo) | — |
| UI | Ecrã tactile no mesmo PC | Ecrã tactile no mesmo Pi |
| Áudio | Mic + colunas | Mic + colunas |
| SO | Linux Mint XFCE | Raspberry Pi OS (stack Hailo) |

## 3. Tabela C3 (pré-projeto)

Valores aproximados Portugal (nov 2026, Mauser onde indicado). Mesmo a 0 €, o item aparece.

### 3.1 Via A — NUC (cenário de reaproveitamento)

| Item | Possui / Adquirir | Custo aprox. (€) |
|---|---|---|
| Intel NUC5i3RYH | Já possui | 0 |
| Intel NUC DN2820FYK (reserva) | Já possui | 0 |
| RAM 2×8 GB DDR3L-1600 1,35 V | Adquirir | 35–50 |
| SSD (se faltar) | Verificar | 0–40 |
| Ecrã tactile | Emprestar ou comprar usado | 0–80 |
| Microfone USB | Emprestar ou comprar | 0–20 |
| Colunas | Emprestar ou comprar | 0–25 |
| Cabos (Mini-HDMI / Mini-DP + USB toque) | Confirmar | 0–15 |
| Corpo mínimo (estrutura) | Reaproveitar | 0–30 |
| Software | Livre | 0 |
| **Total com empréstimos (ecrã/áudio)** | | **≈ 35–90** |
| **Teto Via A** | | **≈ 70–230** |

### 3.2 Via B — Pi 5 + AI HAT+ 2 (cenário compra)

| Item | Possui / Adquirir | Custo aprox. (€) |
|---|---|---|
| Raspberry Pi 5 8 GB | Adquirir | ~198 |
| AI HAT+ 2 (Hailo-10H) | Adquirir | ~244 |
| Fonte + cooler + SD/NVMe + caixa | Adquirir | ~50–90 |
| Ecrã tactile + mic + colunas | Emprestar ou comprar | 0–125 |
| Corpo mínimo | Reaproveitar | 0–30 |
| Software (Pi OS, Hailo, Piper, …) | Livre / kits oficiais | 0 |
| **Subtotal cérebro** | | **≈ 490–550** |
| **Teto Via B** | | **≈ 550–680** |

### 3.3 O que pôr no formulário enquanto se decide

- Indicar que o hardware do cérebro está **em avaliação** (NUC reaproveitado **ou** Pi 5 + AI HAT+ 2).  
- Previsão máxima a usar com prudência: **teto Via B ≈ 680 €** (se a escola/professores puxarem para Pi).  
- Cenário preferido por reaproveitamento (se a Via A fechar): **teto ≈ 230 €**, tipicamente **35–90 €**.  
- Quando a via fechar, apagar a outra da tabela C3 ou marcá-la «não escolhida».

## 4. Fora do orçamento (ambas as vias)

- AI HAT+ só 13/26 TOPS como substituto do LLM (é visão, não conversa)  
- Arduino / motores / locomoção  
- GPU dedicada tipo placa de jogos  
- Licenças comerciais para o núcleo  

## 5. Actualização

Fechar Via A ou B após: teste de latência LLM + tools; confirmação de preço/stock; e se a escola empresta Pi/HAT. Actualizar este ficheiro e o inventário no mesmo dia.
