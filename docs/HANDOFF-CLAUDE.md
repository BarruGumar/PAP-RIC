# Handoff Cursor → Claude — RIC (PAP)

> **TEMPORÁRIO (migração Cursor → Claude).**  
> Quando o Claude já tiver o contexto do projecto e as skills/hooks instalados, **apagar este ficheiro** — não faz parte da documentação permanente da PAP.  
> Apagar em conjunto: `docs/HANDOFF-CLAUDE.md`, `docs/CLAUDE-SETUP-SKILLS-HOOKS.md`, `docs/PROMPT-INICIO-CLAUDE.md`.  
> Manter `CLAUDE.md`; limpar referências a estes docs no `CONTEXTO-PAP.md`.

**Data do handoff:** 2026-12-01  
**Aluno:** Pedro Albuquerque · **Orientador:** Gil Ribeiro · **Turma:** 3-TIS (ETEO)  
**Repo / pasta:** `C:\Users\pedro\Desktop\PAP`

Este documento resume o que o assistente no Cursor sabia no momento da mudança.  
**Fonte de verdade contínua:** [`../CONTEXTO-PAP.md`](../CONTEXTO-PAP.md). Em conflito, prevalece o CONTEXTO + código actual.

---

## 1. Ideia do projecto

O **RIC** (Robô Interativo Companheiro / *Robotic Interactive Companion*) é um **companheiro digital** pensado sobretudo para **idosos**:

- lembrar medicamentos, consultas e rotinas;
- fazer companhia (conversa, histórias, música);
- privacidade: **LLM e dados locais** por defeito;
- **hardware reaproveitado** (PCs/NUCs antigos, ecrã tactile, mic, colunas);
- corpo **mínimo parado** tipo gato (cabeça = ecrã; sem locomoção/braços nesta PAP).

**Nesta PAP** o Pedro constrói e testa o protótipo.  
**Visão futura (escola, ainda não existe):** recolha de equipamentos (ex. Ponto Eletrão), TAS avalia utentes, TIS gere hardware. Não é entregável desta PAP.

**Ética:** nunca diagnosticar doenças nem aconselhar doses; só lembretes e registo.

---

## 2. Objectivos (pré-projeto)

**Geral:** construir e testar o RIC com privacidade e offline sempre que possível — companhia, lembretes, memória.

**Específicos (5):**

1. Lembretes offline (criar, disparar, Já fiz, Adiar) sem LLM/Internet.  
2. Voz pt-PT (STT, TTS, wake) + apoio por toque.  
3. LLM local + tools de lembrete não médico.  
4. UI kiosk (rosto/alertas) + corpo mínimo.  
5. Memória mínima + PIN cuidador (críticos só cuidador).

**Função única para o júri:** sistema de lembretes offline.

**MVP:** voz offline + lembretes sem LLM + memória mínima + UI kiosk.  
**Extra:** música, histórias, livros, meteo, Telegram, etc.

---

## 3. Arquitectura (resumo)

Um processo Python (`ric.service` no Linux da demo):

```
Ecrã kiosk (browser) ↔ http://127.0.0.1:8787 (REST /api/v1 + WS /ws)
         ↓
  core | db | reminders | voice | llm | music* | stories* | notify | caregiver* | web
         ↓                    ↓
      SQLite + pastas     Ollama qwen2.5:3b (+ tools)
```

\* música / histórias / PIN = sobretudo etapa 2 (ainda incompletos no código).

**Estados:** Idle → Listening → Thinking → Speaking → Alert (+ music/story).  
Prioridade: **alerta lembrete > fala > música**.

**Disco na máquina RIC (alvo Linux):** `/home/ric/ric-app/` + `/home/ric/ric-data/`.  
**No PC do Pedro (Windows):** `ric/` + `ric-data/` na pasta PAP.

Detalhe: [`ARQUITETURA.md`](ARQUITETURA.md). Diagramas: [`design/`](design/).

---

## 4. Hardware

| Papel | Equipamento | Notas |
|---|---|---|
| **Caminho principal** | Intel **NUC5i3RYH** (i3-5010U) → **16 GB** DDR3L | Demo; Mint XFCE; Ollama 3B |
| **Reserva** | **DN2820FYK/FYB** (Celeron N2820) | Confirmado por foto da placa; 1 slot RAM; **não** aguenta LLM+STT juntos |
| **Alternativa estudada** | Pi 5 8 GB + **AI HAT+ 2** (Hailo-10H) | ~500 €; modelos HEF ~1–1,5B; HAT 13/26 TOPS = visão, **não** LLM GGUF |
| UI | Ecrã tactile + mic + colunas | Mesmo equipamento; sem tablet à parte |

O **protótipo corre hoje no PC pessoal** do Pedro (Windows). **Ainda não** foi deployado no NUC i3.

Estudos: [`estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md`](estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md), [`estudos/RASPBERRY-PI-AI-HAT.md`](estudos/RASPBERRY-PI-AI-HAT.md), [`INVENTARIO-HARDWARE.md`](INVENTARIO-HARDWARE.md), [`ORCAMENTO.md`](ORCAMENTO.md).

**LLM no NUC:** alvo `qwen2.5:3b` (melhor companhia). 1,5B mais rápido; 7B só se latência ok. Tok/s do i3 **ainda não medido**.

---

## 5. Calendário e fases (oficial 2026/27)

| Etapa | De | Até | Foco |
|---|---|---|---|
| **1** Núcleo + voz | 07/11/2026 | 08/01/2027 | Lembretes, UI, voz, wake, deploy NUC, 1.º relatório |
| **2** Companhia + cuidador | 09/01/2027 | 17/03/2027 | Música, histórias, memória, PIN |
| **3** Avisos + polish | 18/03/2027 | 21/05/2027 | Telegram, polish, docs/ética |
| Final | — | 18/06 + defesa até 09/07/2027 | Relatório + júri (**não** é 4.ª etapa de produto) |

Subfases 1.1–3.5: [`PLANEAMENTO.md`](PLANEAMENTO.md).  
Pré-projeto Word (actualizado): `Downloads/PAP-pre_projeto-Pedro_Clemente_26-27.docx` (+ textos em [`CORRECOES-PRE-PROJETO.md`](CORRECOES-PRE-PROJETO.md)).

---

## 6. Estado do código (dezembro 2026)

### Feito (no PC de desenvolvimento)

- Reescrita em `ric/` (legado em `archive/legacy/`)
- Lembretes SQLite + API + UI kiosk (rosto EVE, alertas Já fiz/Adiar, a11y dialog)
- Piper tugão medium 1.5.0; Whisper; Ollama tools lembretes (criar/listar/apagar não médicos)
- Tools **gostos:** `guardar_gosto` / `listar_gostos` (`ric/db/gostos.py`); `select_tools()` separa tools de lembrete vs gosto
- Wake openWakeWord: `ric-data/wake/ric.onnx` instalado (`py -m ric wake-install`)
- Roteiro Colab: [`ROTEIRO-WAKE-EI-RIC.md`](ROTEIRO-WAKE-EI-RIC.md)

### Problemas conhecidos / parciais

- **Wake «ei RIC»:** treinado com TTS inglês → dispara melhor com pronúncia tipo «Iai»; em pt-PT falha. **Retreinar** com `TARGET_PHRASE = ["ay rick"]` (MODEL_NAME `ei_ric`). Entretanto: botão **Falar**.
- Deploy NUC + 16 GB + Mint: **por fazer**
- PIN cuidador, música local, histórias, Telegram D1+D3: **por fazer**
- Esqueleto 1.º relatório: [`RELATORIO-1-ESQUELETO.md`](RELATORIO-1-ESQUELETO.md) (preencher até 08/01/2027)

### Comandos úteis

```powershell
cd C:\Users\pedro\Desktop\PAP
py -m ric ui
py -m ric wake-install C:\Users\pedro\Downloads\ei_ric.onnx
py -m pytest tests/ -v
```

Ollama: `qwen2.5:3b` em `http://127.0.0.1:11434`.

---

## 7. Ideias futuras (fora do caminho crítico / pós-PAP ou stretch)

- Recolha escolar de hardware + fluxo TAS/TIS  
- Canal próprio de notificação (substituir Telegram via módulo `notify`)  
- BackOffice remoto  
- Locomoção / braços  
- Fine-tune voz própria; AMALIA só se o orientador pedir e couber  
- Pi + Hailo como POC paralelo se a escola emprestar kit  
- Agenda rica, livros, meteo, notícias, barge-in duck  

Não implementar isto sem o Pedro pedir e sem caber no prazo.

---

## 8. Como trabalhar com o Pedro

- Fala de forma directa («opa man», «agr»); docs formais em pt-PT limpo.  
- Prefere **código e iteração** + tarefas práticas.  
- Sempre: early returns, sem inventar âmbito, actualizar docs de código em `docs/codigo/`.

---

## 8.1 Skills, hooks e ambiente Claude (obrigatório ler)

**Doc dedicado (instalar / copiar skills):** [`CLAUDE-SETUP-SKILLS-HOOKS.md`](CLAUDE-SETUP-SKILLS-HOOKS.md)

### Pacote diário (tem de existir no Claude Code)

| Skill | Função |
|---|---|
| **Ponytail** (+ help/review/audit/debt/gain) | Código: menor mudança completa |
| **Humanizer** | Prosa PAP sem “cheiro a IA” |
| **Diagram Design** | Diagramas HTML/SVG em `docs/design/` |
| **Impeccable** | UI / a11y / polish do kiosk |
| **Learning** | Modo professor + `TODO(human)` (skill **custom** em `~\.cursor\skills\learning`) |

Origem actual no PC do Pedro: `~\.agents\skills\` (globais) + `~\.cursor\skills\learning`.  
No Claude: copiar para `~\.claude\skills\` (script no doc de setup).

### Não instalar tudo de uma vez

O repo PAP tem **dezenas** de skills ECC em `PAP\.cursor\skills\` (tdd, verification-loop, council, …). São **biblioteca**. No Claude, instalar só as do pacote diário no dia 1; ECC completo só se o Pedro pedir.

### Regras do projecto

`PAP\.cursor\rules\` (`00-ric-base`, lembretes, ollama, UI, docs, `docs/codigo`). Respeitar mesmo se o Claude não carregar `.mdc` automaticamente — o `CLAUDE.md` já resume.

### Hooks

Não há hooks obrigatórios no PAP neste momento. Hooks Claude Code = opcional depois (format, secrets). Não bloquear o arranque por falta de hooks.

### Equivalência de comandos

- Cursor `/ponytail` → «Usa Ponytail»  
- Cursor `/learning` → «Modo learning/professor»  
- Humanizer / Diagram / Impeccable → pedir pelo nome da skill  

---

## 9. Ordem sugerida a seguir

1. **Instalar skills** — [`CLAUDE-SETUP-SKILLS-HOOKS.md`](CLAUDE-SETUP-SKILLS-HOOKS.md) §2.1  
2. Confirmar que o Claude absorveu contexto (CONTEXTO + arquitectura + planeamento)  
3. **Apagar docs de migração** (já não fazem sentido na pasta da PAP): `HANDOFF-CLAUDE.md`, `CLAUDE-SETUP-SKILLS-HOOKS.md`, `PROMPT-INICIO-CLAUDE.md`; limpar links em `CLAUDE.md` e `CONTEXTO-PAP.md`  
4. Retreinar wake com `ay rick` (quando houver Colab) **ou** avançar música local / PIN  
5. Completar [`RELATORIO-1-ESQUELETO.md`](RELATORIO-1-ESQUELETO.md) → 1.º relatório (08/01)  
6. Deploy NUC5i3 quando o hardware estiver acessível (RAM 2×8 GB DDR3L 1,35 V)  
7. Etapa 2 conforme `PLANEAMENTO.md`

---

## 10. Índice rápido de ficheiros

| Path | Conteúdo |
|---|---|
| `CONTEXTO-PAP.md` | Contexto vivo |
| `CLAUDE.md` | Entrada Claude Code |
| `docs/CLAUDE-SETUP-SKILLS-HOOKS.md` | Skills a instalar, ECC, rules, hooks |
| `docs/ARQUITETURA.md` | Decisões de sistema |
| `docs/PLANEAMENTO.md` | Cronograma |
| `docs/codigo/` | Explicações por módulo |
| `docs/metas/` | Fichas de funções |
| `docs/design/*.html` | Diagramas SVG |
| `ric/` | App actual |
| `tests/` | pytest |
