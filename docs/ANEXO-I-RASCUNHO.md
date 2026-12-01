# Anexo I — rascunho para transcrição

Texto para copiar para o formulário oficial. Não substitui o formulário.

Planeamento: [`PLANEAMENTO.md`](PLANEAMENTO.md). Correções do pré-projeto (Gil, 2026-11-20): [`CORRECOES-PRE-PROJETO.md`](CORRECOES-PRE-PROJETO.md).

## Identificação

Pedro Albuquerque, turma 3-TIS, orientador Gil Ribeiro.

## O que é o RIC

O RIC (Robô Interativo Companheiro) é um protótipo de companheiro digital para quem precisa de apoio no dia a dia — em especial idosos. Ajuda a lembrar o essencial e faz companhia. Nesta PAP o trabalho é construir e testar o próprio robô: interação, privacidade e hardware reaproveitado.

Tem **corpo mínimo parado** (estrutura tipo gato: cabeça = ecrã tactile com rosto; tronco fixo; sem locomoção nem braços). A pessoa fala e ouve (TTS e STT); botões grandes e texto existem para quem ouve mal ou quando o reconhecimento falha.

## Objetivo geral

Construir e testar o RIC como protótipo de apoio à pessoa, com privacidade e uso offline sempre que possível — companhia, lembretes e memória.

## Objetivos específicos

1. Implementar lembretes offline (criar, disparar, «Já fiz», «Adiar») sem LLM e sem Internet.  
2. Desenvolver interação por voz em pt-PT (STT, TTS, wake-word), com apoio por toque no ecrã.  
3. Integrar LLM local para conversa básica e tools de lembrete não médico (dados locais por defeito).  
4. Construir UI kiosk (rosto e alertas) em ecrã tactile, com corpo mínimo parado.  
5. Garantir memória mínima local e modo cuidador com PIN (críticos só pelo cuidador).

## Versão mínima (MVP)

1. Voz offline em português de Portugal (STT + TTS Piper)  
2. Lembretes fiáveis (criar, disparar, Já fiz, Adiar) — **não** dependem da LLM  
3. Memória mínima local (nome, preferências, histórico curto)  
4. UI kiosk (rosto + alertas)

**Função única para o júri:** sistema de lembretes offline.

Extra (se sobrar tempo): música, histórias, livros, meteo, notícias, Telegram cuidador.

## Hardware e orçamento

**Caminho principal:** Intel NUC5i3RYH (i3) reaproveitado → 16 GB; SO Linux Mint XFCE.  
**Alternativa estudada:** Raspberry Pi 5 (8 GB) + AI HAT+ 2 (Hailo-10H); SO Raspberry Pi OS — não é uma etapa à parte.

Em ambos os cenários: ecrã tactile + microfone + colunas. Estudo: [`estudos/RASPBERRY-PI-AI-HAT.md`](estudos/RASPBERRY-PI-AI-HAT.md).  
Orçamento: [`ORCAMENTO.md`](ORCAMENTO.md) — NUC teto ≈ 70–230 €; Pi + HAT teto ≈ 550–680 €.

## Etapas

Exactamente **3 etapas** (= 3 relatórios intercalares), cada uma com subfases. Detalhe: [`PLANEAMENTO.md`](PLANEAMENTO.md).

| Etapa | De | Até | O que se faz |
|---|---|---|---|
| **1** Núcleo + voz | **07/11/2026** | 08/01/2027 | Lembretes + UI kiosk; voz (Whisper/Piper/LLM); wake-word; deploy NUC; 1.º relatório |
| **2** Companhia + cuidador | 09/01/2027 | 17/03/2027 | Música local; histórias; memória/gostos; PIN cuidador; 2.º relatório |
| **3** Avisos + polish | 18/03/2027 | 21/05/2027 | Telegram (falha crítico); polish/testes; docs/ética; stretch se sobrar; 3.º relatório |
| Final | 22/05/2027 | 18/06 + até 09/07/2027 | Relatório final + defesa (fora das 3 etapas de desenvolvimento) |

## Recursos

NUC reaproveitado (caminho principal; Pi + AI HAT+ 2 como alternativa estudada), Python, LLM local (Ollama), SQLite, Piper, faster-whisper. Lembretes e núcleo offline funcionam sem Internet.

## O que não entra

- Diagnóstico de doenças e prescrição de medicação  
- Testes com utentes idosos reais nesta PAP (se houver no futuro: consentimento escrito)  
- Recolha escolar de equipamentos  
- Locomoção e braços  
- BackOffice como produto desta PAP  

## C5 Observações (rascunho)

Projeto individual. Sem cliente externo nesta fase: protótipo escolar sem utentes reais. Limites: não diagnostica nem prescreve; sem locomoção/braços; núcleo offline-first; LLM local para conversa. Hardware: NUC5i3RYH como caminho principal; Raspberry Pi 5 + AI HAT+ 2 como alternativa estudada. Função central a demonstrar: lembretes fiáveis.
