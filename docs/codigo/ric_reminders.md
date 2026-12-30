# `ric/reminders/`

Lógica de lembretes **independente** da LLM e da Internet.

Regra **2A**: tipo `medicamento`, `critico=True` **ou título com palavra de medicação** (`comprimid`, `medica`, `remédio`/`remedio`, `pastilha`, `xarope`, `insulina`, `gotas`) exige `caregiver_authenticated=True` para **criar** (mesmo com `tipo='tarefa'`). Apagar exige PIN para `medicamento`/`critico`. Sem PIN nesta fatia — a UI/CLI/voz só gerem rotinas não-críticas; o cuidador com PIN (etapa 2) passará `caregiver_authenticated`.

Estados: `pendente` → `disparado` → `confirmado` | `adiado` | `expirado` (ignorado depois dos N avisos, só **one-shot**).

- **Diário (`diario=True`, default):** ao confirmar, volta a `pendente` na **próxima** ocorrência da hora (tipicamente amanhã) com `avisos_feitos=0`.
- **Avisos:** tocam **todos** os `RIC_REMINDER_MAX_ALERTS` (default 3). O lembrete só expira `RIC_REMINDER_RETRY_MINUTES` (default 2) depois do último, para a pessoa ter tempo de responder.
- **Diário ignorado:** ao expirar regista `acao='expirado'` em `confirmacoes` e reagenda para a próxima ocorrência de `hora` (`pendente`, `avisos_feitos=0`). Nunca fica `expirado` para sempre.
- **One-shot (`diario=False`):** ao confirmar fica `confirmado`; ignorado fica `expirado`, também registado em `confirmacoes`.
- `register_alert` conta o aviso e agenda o seguinte: devolve `disparado` (tocar), outro estado (expirou) ou `None` (alguém respondeu entretanto).
- **Adiar** recomeça a contagem: quando voltar, o lembrete tem outra vez direito a todos os avisos.
- **Um alerta de cada vez** (`due_alert`): enquanto um lembrete está `disparado` à espera de resposta, os outros esperam. Tocam quando ele for confirmado, adiado ou expirar (com os valores por defeito, cerca de 6 minutos no máximo).
- Watchdog (~3 s, `RicApp._watchdog_tick`): no máximo um aviso por passo; regista `lag=` (atraso desde `proximo_em`) e `tts=`.

`find_by_titulo`: primeiro substring; se nada bater, compara **palavras** sem acentos, artigos (`o`, `as`, `de`…) nem plural — «regar as plantas» encontra «Regar plantas». Todas as palavras do pedido têm de estar no título (não apaga o lembrete errado).

API de serviço: `create`, `create_at`, `delete`, `find_by_titulo`, `due_alert`, `register_alert`, `confirm`, `snooze`, `next_pending`, `list_active`.
