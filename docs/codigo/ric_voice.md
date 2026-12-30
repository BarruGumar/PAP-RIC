# `ric/voice/`

## TTS (`tts.py`)

**Motor do projeto: Piper** (`pt_PT-tugão-medium`).

Ordem: **Piper** → **SAPI** (Windows) → **espeak** (Linux).  
Síntese Piper: API `PiperVoice` → WAV PCM em `ric-data/tts/`.

**Reprodução na UI:** o browser toca o WAV (`audio_url` no evento WS `/ws` ou `GET /api/v1/tts/….wav`).

Alertas: `Atenção, é a hora de {título}.` · `length_scale` default **1.35**.  
Respostas (`stem="reply"`): ritmo **1.20** via `length_scale_for_stem`.

```text
py -m pip install piper-tts
```

**Default guardado:** `ric-data/vozes/pt_PT-tugao-medium.onnx` (**Piper 1.5.0**, retrain HF 2026-11-13).  
Backup: `ric-data/vozes/extras/pt_PT-tugao-medium-v1.0.onnx`.

**Nota:** Chatterbox (Resemble AI) foi testado e **descartado** na PAP — demasiado pesado/lento para o hardware alvo.

```text
py -m ric voices
py -m ric say "…" --model extras/OUTRA.onnx
```

Health: `/api/v1/health` → `voice.engine` / `voice.piper`.

## Wake (`wake.py` + `oww_detector.py`)

- `WakeWordService`: callback `on_detect`.
- **Sempre** disponível: `trigger_manual()` (botão «Falar» / `POST /api/v1/voice/wake`).
- **Contínuo:** `OpenWakeWordDetector` (`sounddevice` 16 kHz + openWakeWord).
  - Frase alvo: **«ei RIC»** (`ric-data/wake/ric.onnx` quando instalado).
  - Modelo: `RIC_WAKE_MODEL` → `ric-data/wake/ric.onnx` → fallback temporário **`hey_jarvis`**.
  - Pausa em `listening` / `thinking` / `speaking` / `alert` (anti-eco).
  - Debounce ~1,5 s; limiar `RIC_WAKE_THRESHOLD` (default 0,5).
  - Desligar: `RIC_WAKE_ENABLED=0`. Sem deps → modo `manual`.
- Setup base (1×): `py -m pip install openwakeword sounddevice numpy` → `py -m ric wake-setup`.
- Treino «ei RIC»: roteiro Colab [`docs/ROTEIRO-WAKE-EI-RIC.md`](../ROTEIRO-WAKE-EI-RIC.md) → `py -m ric wake-install CAMINHO\ei_ric.onnx`.
- Health: `voice.wake.mode` (`openwakeword`|`manual`), `phrase`, `model`.

## STT (`stt.py`)

- `SpeechToText` com backend injectável (testes) ou **faster-whisper** se instalado.
- `RIC_WHISPER_MODEL` (default **`small`** — melhor PT que `base`), `RIC_STT_LANGUAGE` (default `pt`).
- Decode: `beam_size=3` (e `best_of=3`; com `temperature=0` o best_of não entra em jogo).
- `vad_filter=False` (o browser corta silêncio).
- `join_transcript_segments`: rejeita segmentos com `no_speech_prob ≥ 0.6` ou `avg_logprob < -1.2`.
- `initial_prompt` curto (PT-PT). Prompt longo + beam baixo fazia o Whisper inventar frases.
- Warm-up: carrega o modelo e corre uma transcrição de WAV silencioso curto (aquece CTranslate2).
- **Privacidade:** o áudio só existe num ficheiro temporário enquanto é transcrito. O último áudio (`ric-data/stt/last.wav`) e as frases ouvidas e ditas no registo só ficam gravados com `RIC_DEBUG=1`. Por defeito o registo mostra só tempos, ações e o `#id` do lembrete ou gosto. A voz gerada pelo RIC fica em `ric-data/tts/` (últimos 8 ficheiros), porque o browser precisa de a ir buscar.
- Sem pacote: `available=False` → API devolve 503 com mensagem clara.

```text
py -m pip install faster-whisper
```

UI: **tocar** Falar → falar ≥ ~0,35 s → **envia sozinho** após ~0,9 s de silêncio (ou toca **Parar**); máximo ~15 s.  
Microfone abre **antes** do wake; PCM a 16 kHz com silêncio cortado **antes** da normalização.

## Sessão (`session.py`)

Fluxo: **wake → listening → STT → LLM → TTS → idle**.

Publica o texto da resposta **antes** do TTS; o browser toca o áudio via WS.  
Timings no terminal: `[RIC] voz: stt=…s llm=…s tts=…s total=…s`.

Eventos WS: `wake_detected`, `stt_started`, `transcript`, `assistant_reply`, `stt_error`, `listen_cancelled`.

### Conversa contínua (`follow_up_s`)

Cada `assistant_reply` (e a resposta HTTP de `/voice/utterance`) leva `follow_up_s`: quantos segundos o browser fica à escuta **sem wake word** depois de tocar a resposta. Decisão em `_decide_follow_up`:

| Situação | `follow_up_s` |
|---|---|
| Resposta termina em «?» | `RIC_FOLLOWUP_QUESTION_S` (8) |
| Outra resposta | `RIC_FOLLOWUP_S` (4) |
| Despedida («obrigado», «é tudo», «até logo», «adeus», «boa noite»…) | 0 |
| LLM em baixo (frase de fallback) | 0 |
| Já houve `RIC_FOLLOWUP_MAX_TURNS` (6) seguidos sem wake word | 0 |

- `on_wake(follow_up=True)` (de `POST /voice/wake {"follow_up": true}`): estado `listening` (pausa o openWakeWord), **sem** publicar `wake_detected` (o browser já grava). A wake word normal recomeça a contagem de turnos.
- Silêncio na escuta contínua → **sem resposta** (nada de «Não percebi. Podes repetir?», que é pergunta e abria outra escuta → ciclo). Depois da wake word o «Não percebi» mantém-se.
- `last_play_id` vai na resposta HTTP para o browser casar o áudio com o do WS.

## Resposta a alertas (`ric/reminders/voz.py`)

`interpretar_resposta(texto)` → `"confirmar"`, `"adiar"` ou `None`, **sem LLM** (os lembretes têm de funcionar sem LLM). Conservador: só confirma com frases explícitas («já fiz», «já tomei», «feito»); «sim»/«ok» soltos **não** confirmam (medicação). Ordem: «ainda/agora não» → adiar; confirmação explícita sem «não» → confirmar; «adia», «mais tarde», «daqui a pouco», «depois», «espera» → adiar.

`POST /api/v1/voice/alert-reply {reminder_id, audio_base64}` (só com alerta activo): Whisper → `interpretar_resposta` → `RicApp.confirm_reminder` / `snooze_reminder` (os mesmos dos botões; adiar = 10 min) + frase falada curta («Muito bem, fica registado.» / «Está bem, volto a lembrar-te daqui a 10 minutos.»). `None` → nada muda.
