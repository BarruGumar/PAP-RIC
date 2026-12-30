# `ric/config.py`

Carrega definições locais a partir de variáveis de ambiente e de `.env` (ver `config.example.env` na raiz).

- `RIC_DATA_DIR` — pasta de dados (`ric.db`, futuros media/backups). Default: `./ric-data` na raiz do repo.
- `RIC_HOST` / `RIC_PORT` — default `127.0.0.1:8787`.
- `RIC_DEBUG` — `1` liga os logs HTTP verbosos e grava as frases no registo e o último áudio em `ric-data/stt/last.wav` (só para desenvolvimento).
- `RIC_REMINDER_MAX_ALERTS` / `RIC_REMINDER_RETRY_MINUTES` — retries de lembrete (default 3 × 2 min).
- `RIC_TTS_ENGINE` — `piper` (único motor TTS do projeto).
- `RIC_PIPER_MODEL` / `RIC_PIPER_LENGTH_SCALE` — modelo e ritmo Piper.

Não contém segredos no código; tokens Telegram ficam só no `.env` (etapa 3).
