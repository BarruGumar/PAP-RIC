# 1.º Relatório Intercalar — esqueleto (Anexo II)

**Aluno:** Pedro Albuquerque · **Turma:** 3-TIS · **Orientador:** Gil Ribeiro  
**Projeto:** RIC — Robô Interativo Companheiro  
**Prazo:** 08/01/2027  
**Etapa:** 1 (07/11/2026 a 08/01/2027) — Núcleo fiável + voz  

Preencher / expandir antes da entrega. Fonte viva: `CONTEXTO-PAP.md`, `docs/PLANEAMENTO.md`.

---

## 1. Identificação e objectivo da etapa

Nesta etapa o objectivo é demonstrar **lembretes offline** e **conversa básica por voz**, com interface kiosk, no caminho de hardware principal (NUC5i3RYH).  
Objectivo geral e específicos: ver pré-projeto / `CONTEXTO-PAP.md` §3.

---

## 2. Trabalho realizado

### 2.1 Lembretes e API (subfase 1.1)

- [ ] Descrever: SQLite, disparo, «Já fiz» / «Adiar», API `:8787`, UI
- **Estado:** em grande parte feito no PC de desenvolvimento

### 2.2 Voz e LLM (subfase 1.2)

- [ ] STT (Whisper), TTS (Piper tugão), Ollama `qwen2.5:3b`
- [ ] Tools: listar / criar / apagar lembretes não médicos; **guardar / listar gostos**
- **Estado:** feito no PC; latência no NUC ainda por medir

### 2.3 Wake-word (subfase 1.3)

- [ ] Modelo `ric.onnx` instalado; treino Colab com limitação **inglês** (pronúncia «Iai» vs «ei»)
- [ ] Plano: retreinar com `TARGET_PHRASE = ["ay rick"]` (ver `docs/ROTEIRO-WAKE-EI-RIC.md`)
- [ ] Fallback: botão **Falar**
- **Estado:** parcial / usável com ressalvas

### 2.4 Deploy NUC (subfase 1.4)

- [ ] Ainda por fazer: Mint XFCE, 16 GB no NUC5i3RYH, kiosk, medição tok/s
- [ ] DN2820FYK identificado (foto): **reserva**, não cérebro da demo

---

## 3. Resultados / demonstração possível

Guião mínimo sugerido:

1. Criar lembrete (voz ou UI) → disparar → Já fiz / Adiar  
2. Pedido de conversa curto com LLM  
3. «Gosto de …» → confirmar que ficou guardado  
4. Wake ou botão Falar  

---

## 4. Dificuldades e limites

- Wake-word: pipeline openWakeWord gera áudio em inglês  
- STT offline ainda frágil  
- Hardware da demo ainda não validado no NUC i3  
- Sem testes com utentes idosos reais  

---

## 5. Trabalho seguinte (etapa 2)

Música local, histórias, memória/perfil mais rica, PIN cuidador (ver `PLANEAMENTO.md` 2.1–2.4).

---

## 6. Autoavaliação (Anexo IV)

- [ ] Preencher grelha da escola (pontualidade, autonomia, qualidade, …)

---

## Anexos úteis

- Comparação NUC vs Pi: `docs/estudos/COMPARACAO-NUC-VS-PI-ARQUITETURA.md`  
- Roteiro wake: `docs/ROTEIRO-WAKE-EI-RIC.md`  
