# Correções do pré-projeto — feedback Gil Ribeiro

**Data:** 2026-11-20 (actualizado 2026-11-27: objetivos específicos + datas de início das etapas)  
**Aluno:** Pedro Albuquerque (n.º — turma 3-TIS)  
**Título:** RIC: companheiro interativo por voz  

Textos prontos a colar / adaptar no Word do pré-projeto. Fonte viva: `CONTEXTO-PAP.md`, `docs/PLANEAMENTO.md`, `INVENTARIO-HARDWARE.md`, `ORCAMENTO.md`, `estudos/RASPBERRY-PI-AI-HAT.md`.

---

## O que já estava bem (manter)

- Protótipo a correr com modelo local  
- Privacidade e offline como princípios  
- Lembretes **não** dependem da LLM  
- Limites claros: não diagnostica nem prescreve  

---

## 1. «Robô» sem corpo → corpo mínimo

**Decisão:** manter o nome **RIC — Robô Interativo Companheiro** e apresentar um **corpo mínimo parado**.

**Texto sugerido:**

> O RIC mantém a designação de robô. Nesta PAP a locomoção e os braços ficam de fora. O protótipo tem um **corpo mínimo parado**: estrutura tipo companheiro animal (proporção de gato — cabeça grande, tronco pequeno), sem motores. A «cabeça» é um ecrã tactile com o rosto do RIC; o tronco é suporte fixo reaproveitado. Assim o júri vê um robô físico, sem prometer mobilidade fora de âmbito.

---

## 2. Hardware (NUC caminho principal; Pi alternativa estudada)

**Estado:** caminho principal = **NUC**. Pi + AI HAT+ 2 documentado como alternativa estudada (não é etapa à parte).

| Via | Cérebro | Papel |
|---|---|---|
| **A (principal)** | Intel **NUC5i3RYH** (i3) → 16 GB | Já possui; protótipo actual com Ollama `qwen2.5:3b`; Mint XFCE |
| **B (estudada)** | **Raspberry Pi 5** + **AI HAT+ 2** (Hailo-10H) | Recomendação dos professores; LLM tipicamente 1–1,5B; custo ~500 € |

Reserva (não é demo): NUC DN2820FYK (Celeron).  
UI: ecrã tactile + mic + colunas. Estudo: `docs/estudos/RASPBERRY-PI-AI-HAT.md`.

**Texto sugerido (colar no Word):**

> O caminho principal de hardware é o mini-PC Intel NUC5i3RYH (i3-5010U) reaproveitado, com expansão para 16 GB DDR3L e Linux Mint XFCE — é o equipamento onde o protótipo já corre. Como alternativa estudada (documentada, sem abrir uma etapa própria): Raspberry Pi 5 (8 GB) com AI HAT+ 2 (Hailo-10H), alinhada com a recomendação dos professores para edge AI local; implica compra (~500 € só o cérebro) e modelos tipicamente até cerca de 1,5B parâmetros. Em ambos os cenários: ecrã tactile no mesmo equipamento, microfone e colunas; um segundo NUC (DN2820FYK) existe só como reserva e não sustenta LLM + voz juntos. Inventário e orçamento com os dois cenários estão documentados.

---

## 3. Objetivo geral, objetivos específicos e versão mínima (MVP)

**Objetivo geral (colar):**

> Construir e testar o RIC como protótipo de apoio à pessoa, com privacidade e uso offline sempre que possível. A prioridade é a interação (companhia, lembretes e memória) e a documentação do trabalho para a PAP.

**Objetivos específicos (colar — eram o que faltava):**

> 1. Implementar um sistema de lembretes offline (criar, disparar, «Já fiz» e «Adiar») que funcione sem modelo de linguagem e sem Internet.  
> 2. Desenvolver a interação por voz em português de Portugal (reconhecimento de fala, síntese de voz e wake-word), com botões e texto no ecrã como apoio.  
> 3. Integrar uma LLM local para conversa básica e para ferramentas de lembrete não médico, mantendo os dados no dispositivo por defeito.  
> 4. Construir a interface kiosk (rosto e alertas) num ecrã tactile no mesmo equipamento, com corpo mínimo parado.  
> 5. Garantir memória mínima local (perfil, gostos e histórico curto) e modo cuidador com PIN, de modo a que medicação e lembretes críticos só sejam geridos pelo cuidador.

| MVP (obrigatório na defesa) | Extra (se sobrar tempo) |
|---|---|
| Voz offline em português de Portugal (STT + TTS Piper) | Música, histórias, livros |
| Lembretes (criar, disparar, «Já fiz», «Adiar») — sem LLM | Agenda completa, meteo, notícias |
| Memória mínima (nome, preferências, histórico curto) | Aviso Telegram ao cuidador, BackOffice |
| UI kiosk (rosto + alertas) | Modelo AMALIA, wake-word perfeito |

**Texto sugerido (versão mínima):**

> A versão mínima desta PAP é: (1) interação por voz offline em português de Portugal; (2) lembretes fiáveis independentes do modelo de linguagem; (3) memória mínima local. Tudo o resto (música, histórias, livros, meteorologia, notícias, BackOffice) é extra. O reconhecimento de fala offline é a parte mais exigente e ainda frágil — os lembretes e a interface por toque garantem a demonstração mesmo se o STT falhar pontualmente.

---

## 4. Função única para o júri (próxima sessão)

**Resposta:**

> Se só pudesse mostrar uma função ao júri, seria o **sistema de lembretes offline**: criar um aviso, disparar à hora com som e ecrã, e confirmar com «Já fiz» ou «Adiar». É a função mais fiável, não depende de Internet nem da LLM, e mostra o valor concreto do companheiro no dia a dia.

---

## 5. Consentimento informado

**Texto sugerido:**

> Nesta PAP não há testes com utentes idosos reais. Os testes são feitos pelo aluno e por pessoas próximas em cenário simulado. Se no futuro houver testes com idosos, será obtido **consentimento informado por escrito** antes de qualquer recolha de dados ou sessão.

---

## 6. C3 — Orçamento

Copiar as tabelas de [`ORCAMENTO.md`](ORCAMENTO.md) secção 3 (Via A e Via B).

**Resumo para o formulário:** cérebro ainda em avaliação.  
- Se fechar **Via A (NUC):** teto ≈ **70–230 €**; com empréstimos ≈ **35–90 €** (sobretudo RAM).  
- Se fechar **Via B (Pi + AI HAT+ 2):** teto ≈ **550–680 €**.  
Enquanto não decidir: indicar as duas vias e usar o teto da Via B como previsão máxima prudente, ou anexar as duas tabelas.

---

## 7. C5 — Observações

**Texto sugerido:**

> Projeto **individual**. Não existe cliente externo nesta fase: trata-se de um protótipo escolar sem utentes reais integrados. Limites do trabalho: o RIC não diagnostica doenças nem prescreve medicação; não inclui locomoção nem braços; o núcleo é offline-first com LLM local opcional para conversa. Hardware: NUC5i3RYH reaproveitado como caminho principal; Raspberry Pi 5 + AI HAT+ 2 como alternativa estudada. Testes sem idosos reais; se houver, com consentimento escrito. A função central a demonstrar é o sistema de lembretes fiáveis.

---

## 8. Texto fases (colar no Word)

**Decisão:** exactamente **3 etapas** (= 3 relatórios intercalares), cada uma com subfases internas. O NUC é o caminho principal; o Raspberry Pi 5 + AI HAT+ 2 fica só como alternativa estudada (não é uma 4.ª etapa).

**Texto sugerido (colar no Word — secção de fases / cronograma):**

> O trabalho organiza-se em **três etapas**, alinhadas com os três relatórios intercalares do calendário oficial da PAP 2026/27.
>
> **Etapa 1 (07/11/2026 a 08/01/2027) — Núcleo fiável e voz.** Início no dia seguinte à planificação (Anexo I, 06/11/2026). Começa pelos lembretes offline e pela interface kiosk (rosto no ecrã, «Já fiz» e «Adiar»). Segue a conversa por voz: reconhecimento de fala, síntese Piper, modelo local e ferramentas básicas de lembrete. Inclui o wake-word contínuo (alvo «ei RIC», com botão de apoio se falhar) e o arranque do sistema no NUC com Linux Mint XFCE. Fecha com o 1.º relatório intercalar e a autoavaliação.
>
> **Etapa 2 (09/01/2027 a 17/03/2027) — Companhia e cuidador.** Acrescenta música local, histórias guardadas, memória e gostos mínimos, e o modo cuidador com PIN (medicação e lembretes críticos só pelo cuidador). Fecha com o 2.º relatório e a autoavaliação.
>
> **Etapa 3 (18/03/2027 a 21/05/2027) — Avisos, polish e fecho técnico.** Liga o aviso ao cuidador por Telegram quando um lembrete crítico falha; afina voz, rosto e kiosk; testa o guião de demonstração; fecha documentação, ética e limites. Se sobrar tempo, entram extras (agenda, livros, meteorologia, etc.). Fecha com o 3.º relatório e a autoavaliação.
>
> Depois destas três etapas vem o relatório final (18/06/2027) e a defesa (até 09/07/2027). Não há uma quarta etapa de desenvolvimento: o que não couber nestas três fica registado como limite ou trabalho futuro.
>
> **Hardware:** o caminho principal é o Intel NUC reaproveitado (16 GB, Mint XFCE). O Raspberry Pi 5 com AI HAT+ 2 foi estudado como alternativa e documentado; não abre uma etapa própria.

**Tabela curta (se o formulário pedir grelha):**

| Etapa | De | Até | Foco |
|---|---|---|---|
| 1 — Núcleo + voz | 07/11/2026 | 08/01/2027 | Lembretes, UI, voz, wake-word, deploy NUC, 1.º relatório |
| 2 — Companhia + cuidador | 09/01/2027 | 17/03/2027 | Música, histórias, memória, PIN cuidador, 2.º relatório |
| 3 — Avisos + polish | 18/03/2027 | 21/05/2027 | Telegram, polish/testes, docs/ética, stretch, 3.º relatório |
| Final | 22/05/2027 | 18/06–09/07/2027 | Relatório final + defesa |

Detalhe das subfases (1.1–3.5): [`PLANEAMENTO.md`](PLANEAMENTO.md).

---

## Checklist antes de entregar a correção

- [ ] Corpo mínimo descrito (não só «sem locomoção»)  
- [ ] Hardware: **NUC caminho principal** + Pi+AI HAT+ 2 como alternativa estudada + ecrã + áudio  
- [ ] Objetivo geral + **4–5 objetivos específicos** (secção 3)  
- [ ] MVP vs extras explícito  
- [ ] Função única = lembretes  
- [ ] **3 etapas** com **data de início e fim** e subfases (secção 8 — colar no Word)  
- [ ] Tabela C3 com cenários A e B (ou teto prudente)  
- [ ] C5 Observações preenchido  
- [ ] Consentimento: sem utentes reais nesta PAP  
