# `ric/web/`

Um processo: `ThreadingHTTPServer` em `:8787`.

- **REST** `/api/v1/health`, `/reminders`, `/reminders/next`, `POST /reminders`, `…/confirm`, `…/snooze` — envelope `{ ok, error, data }`.
- **Medicação e críticos:** `POST /reminders` responde sempre 403. A API não aceita que o pedido diga «sou o cuidador»: até haver PIN (etapa 2) não se criam por nenhum caminho. Os que já existem continuam a tocar.
- **Voz** `POST /api/v1/voice/wake`, `/voice/cancel`, `/voice/utterance` (`audio_base64` + `content_type`).
- **WebSocket** `/ws` — push de `state`, `alert`, `next_reminder`, `transcript`, etc. (implementação mínima em `ws.py`).
- **Estáticos** `static/` — Idle: marca RIC, relógio e **próximo lembrete** sempre visíveis; **rosto SVG estilo EVE**; controlos (Falar, biblioteca, Adicionar) ao toque; Lab PAP (`D`); alerta Já fiz / Adiar.

Watchdog em thread: de X em X segundos corre `_watchdog_tick`, que regista o aviso, gera a voz (`ric/voice`) e publica `alert` no bus. O `play_id` é único por aviso, porque o browser ignora um `play_id` repetido.
Se ninguém responder depois do último aviso, publica `reminder_expired` e volta a `idle`: o painel fecha, o ecrã mostra «Ficou por responder: {título}, das {hora}.» e o RIC volta a ouvir «ei RIC».
Wake manual + STT: ver [`ric_voice.md`](ric_voice.md).
