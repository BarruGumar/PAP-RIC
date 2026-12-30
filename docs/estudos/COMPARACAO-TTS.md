# RIC — comparação de TTS pt-PT (2026-12-11)

> Alvo atual: **DN2820FYK** (sem AVX); NUC5i3RYH de reserva.

Atual: Piper `pt_PT-tugão-medium` (63 MB, 1 voz, afinada a partir da voz inglesa `lessac`).

RTF = tempo de síntese ÷ duração do áudio (menor = mais rápido; <1 = mais rápido que tempo real).

| Opção | pt-PT? | Tamanho | Velocidade CPU | Licença | Encaixe no RIC |
|---|---|---|---|---|---|
| Piper tugão medium (atual) | sim | 63 MB | muito rápido, corre num Raspberry Pi | MIT (voz) / GPL-3.0 (piper1-gpl) | funciona em ambas as máquinas |
| **Piper OpenVoiceOS `dii` (fem.) / `miro` (masc.)** | sim (+ versões `phoonnx_*_tugaphone`) | ~60 MB | igual ao Piper | ver página | **troca direta, testar já** |
| **Kokoro pt-PT (`tts_eu_pt`)** | sim (sotaque de Lisboa, G2P TugaPhone, sem espeak) | 327 MB, PyTorch | RTF ≈ 0,14 num CPU não indicado; no NUC5 talvez 0,4–1 (estimativa) | Apache-2.0 | melhor qualidade provável; só no NUC5, com streaming por frase |
| Sopro V2 turbo | sim + clonagem de voz (5–20 s de referência) | 120M parâm. | RTF 0,21–0,24 num M3; ~300 ms até ao 1.º áudio | Apache-2.0 | voz própria; provavelmente lento demais nestas máquinas |
| Supertonic 3 / Kitten / Kokoro original | Kokoro original só pt-BR; Supertonic tem «pt» (variante não confirmada) | — | muito rápidos | — | sotaque brasileiro → não serve |
| XTTS v2 / F5-TTS | pt | grande | precisam de GPU (4–6 GB VRAM) | — | fora de questão |

## Recomendação
1. Testar `dii` e `miro` do OpenVoiceOS no mesmo Piper — sem mudar código, só o ficheiro `.onnx`.
2. **DN2820:** fica com Piper (Kokoro/PyTorch sem AVX é duvidoso).
3. **NUC5 (se for preciso):** experimentar Kokoro pt-PT.
4. Para o relatório: medir RTF + tempo até ao 1.º áudio + RAM, e um teste de audição com 3–5 pessoas (nota 1–5 por voz).

## Fontes
- Kokoro pt-PT: https://huggingface.co/logus2k/kokoro_tts_eu_pt
- Sopro V2: https://huggingface.co/Guile/sopro-v2-turbo
- Vozes Piper OpenVoiceOS: https://huggingface.co/OpenVoiceOS/pipertts_pt-PT_dii ; https://huggingface.co/OpenVoiceOS/pipertts_pt-PT_miro
- Model card tugão: https://huggingface.co/rhasspy/piper-voices/blame/refs%2Fpr%2F10/pt/pt_PT/tug%C3%A3o/medium/MODEL_CARD
