# Orçamento — RIC (PAP)

**Aluno:** Pedro Albuquerque  
**Atualizado:** 2026-12-30  
**Inventário:** [`INVENTARIO-HARDWARE.md`](INVENTARIO-HARDWARE.md)  
**Estudo Pi/HAT:** [`estudos/RASPBERRY-PI-AI-HAT.md`](estudos/RASPBERRY-PI-AI-HAT.md)

## 1. Princípio

Reaproveitar primeiro. O cérebro é um NUC que já existe (**Via A**, decisão D8): o **DN2820FYK** se for suficiente, senão o **NUC5i3RYH**. A **Via B (Raspberry Pi + AI HAT+ 2)** foi estudada e não foi escolhida; fica aqui para comparação. Software livre = 0 €. Ecrã tactile, microfone e colunas: emprestar se possível.  
Debate e arquitectura Via B: [`estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md`](estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md).

## 2. As duas vias

| Peça | Via A — NUC (escolhida) | Via B — Raspberry Pi (não escolhida) |
|---|---|---|
| Cérebro | DN2820FYK (já possui), se for suficiente | Pi 5 8 GB + AI HAT+ 2 |
| Reserva | NUC5i3RYH (já possui) → 16 GB RAM | — |
| UI | Ecrã tactile no mesmo PC | Ecrã tactile no mesmo Pi |
| Áudio | Mic + colunas | Mic + colunas |
| SO | Linux Mint XFCE | Raspberry Pi OS (stack Hailo) |

## 3. Tabela C3 (pré-projeto)

Valores aproximados Portugal (nov 2026, Mauser onde indicado). Mesmo a 0 €, o item aparece.

### 3.1 Via A — NUC (cenário de reaproveitamento)

| Item | Possui / Adquirir | Custo aprox. (€) |
|---|---|---|
| Intel NUC DN2820FYK (máquina-alvo) | Já possui | 0 |
| Intel NUC5i3RYH (reserva) | Já possui | 0 |
| RAM 2×8 GB DDR3L-1600 1,35 V | Adquirir só se passar ao NUC5i3RYH | 35–50 |
| SSD (se faltar) | Verificar | 0–40 |
| Ecrã tactile | Emprestar ou comprar usado | 0–80 |
| Microfone USB | Emprestar ou comprar | 0–20 |
| Colunas | Emprestar ou comprar | 0–25 |
| Cabos (Mini-HDMI / Mini-DP + USB toque) | Confirmar | 0–15 |
| Corpo mínimo (estrutura) | Reaproveitar | 0–30 |
| Software | Livre | 0 |
| **Total com empréstimos (ecrã/áudio), já com a RAM do NUC5i3RYH** | | **≈ 35–90** |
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

### 3.3 O que conta para a PAP

- Vale a **Via A**: teto ≈ 230 €, tipicamente 35–90 € com ecrã e áudio emprestados. Se o DN2820FYK chegar, poupa-se a RAM do NUC5i3RYH (35–50 €).  
- A Via B fica como comparação de custo (≈ 550–680 €).

## 4. Fora do orçamento (ambas as vias)

- AI HAT+ só 13/26 TOPS como substituto do LLM (é visão, não conversa)  
- Arduino / motores / locomoção  
- GPU dedicada tipo placa de jogos  
- Licenças comerciais para o núcleo  

## 5. Actualização

Falta medir o DN2820FYK (janeiro de 2027). Se não cumprir os critérios da D8, soma-se a RAM do NUC5i3RYH. Actualizar este ficheiro e o inventário no mesmo dia.
