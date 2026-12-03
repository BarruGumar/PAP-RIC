# `ric/reminders/`

Lógica de lembretes **independente** da LLM e da Internet.

Regra **2A**: tipo `medicamento`, `critico=True` **ou título com palavra de medicação** (`comprimid`, `medica`, `remédio`/`remedio`, `pastilha`, `xarope`, `insulina`, `gotas`) exige `caregiver_authenticated=True` para **criar** (mesmo com `tipo='tarefa'`). Apagar exige PIN para `medicamento`/`critico`. Sem PIN nesta fatia — a UI/CLI/voz só gerem rotinas não-críticas; o cuidador com PIN (etapa 2) passará `caregiver_authenticated`.

Estados: `pendente` → `disparado` → `confirmado` | `adiado` | `expirado` (após N avisos, só **one-shot**).

- **Diário (`diario=True`, default):** ao confirmar, volta a `pendente` na **próxima** ocorrência da hora (tipicamente amanhã) com `avisos_feitos=0`.
- **Diário ignorado:** ao atingir `RIC_REMINDER_MAX_ALERTS` regista `acao='expirado'` em `confirmacoes` e reagenda para a próxima ocorrência de `hora` (`pendente`, `avisos_feitos=0`). Nunca fica `expirado` para sempre.
- **One-shot (`diario=False`):** ao confirmar fica `confirmado`; ignorado N vezes fica `expirado`.
- Reavisos: `register_alert` agenda `proximo_em = agora + RIC_REMINDER_RETRY_MINUTES` (default 2).
- Watchdog (~3 s): regista `lag=` (atraso desde `proximo_em`) e `tts=`; a síntese TTS corre **fora** do lock para não bloquear o tick.

`find_by_titulo`: primeiro substring; se nada bater, compara **palavras** sem acentos, artigos (`o`, `as`, `de`…) nem plural — «regar as plantas» encontra «Regar plantas». Todas as palavras do pedido têm de estar no título (não apaga o lembrete errado).

API de serviço: `create`, `create_at`, `delete`, `find_by_titulo`, `due_now`, `register_alert`, `confirm`, `snooze`, `next_pending`, `list_active`.
