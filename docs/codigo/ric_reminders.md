# `ric/reminders/`

Lógica de lembretes **independente** da LLM e da Internet.

Regra **2A**: tipo `medicamento`, `critico=True` **ou título com palavra de medicação** (`comprimid`, `medica`, `remédio`/`remedio`, `pastilha`, `xarope`, `insulina`, `gotas`) exige `caregiver_authenticated=True` para **criar** (mesmo com `tipo='tarefa'`). Apagar segue **a mesma regra** (`_so_cuidador`). Sem PIN nesta fatia — a UI/CLI/voz só gerem rotinas não-críticas; o cuidador com PIN (etapa 2) passará `caregiver_authenticated`.

Estados: `pendente` → `disparado` → `confirmado` | `adiado` | `expirado` (ignorado depois dos N avisos, só **one-shot**).

- **Diário (`diario=True`, default):** ao confirmar, volta a `pendente` na **próxima** ocorrência da hora (tipicamente amanhã) com `avisos_feitos=0`.
- **Avisos:** tocam **todos** os `RIC_REMINDER_MAX_ALERTS` (default 3). O lembrete só expira `RIC_REMINDER_RETRY_MINUTES` (default 2) depois do último, para a pessoa ter tempo de responder.
- **Diário ignorado:** ao expirar regista `acao='expirado'` em `confirmacoes` e reagenda para a próxima ocorrência de `hora` (`pendente`, `avisos_feitos=0`). Nunca fica `expirado` para sempre.
- **One-shot (`diario=False`):** ao confirmar fica `confirmado`; ignorado fica `expirado`, também registado em `confirmacoes`.
- `register_alert` conta o aviso e agenda o seguinte: devolve `disparado` (tocar), outro estado (expirou) ou `None` (alguém respondeu entretanto).
- **Adiar** recomeça a contagem: quando voltar, o lembrete tem outra vez direito a todos os avisos.
- **Um alerta de cada vez** (`due_alert`): enquanto um lembrete está `disparado` à espera de resposta, os outros esperam. Tocam quando ele for confirmado, adiado ou expirar (com os valores por defeito, cerca de 6 minutos no máximo **por cada lembrete à frente**). Se o RIC esteve desligado, os atrasados tocam primeiro, um a um.
- Watchdog (~3 s, `RicApp._watchdog_tick`): no máximo um aviso por passo; regista `lag=` (atraso desde `proximo_em`) e `tts=`.

`match_dito(texto)`: os lembretes **ativos** que a pessoa nomeou, para apagar por voz. Compara palavras sem acentos, artigos nem plural. Conta se ela disse o título todo, ou se tudo o que disse (tirando «apaga», «por favor»…) está no título e na hora: «a Maria» encontra «Ligar à Maria», mas «ligar ao João» nunca. A hora pode vir em número ou por extenso («às onze», «11h», «às 6» para as 18:00), e os minutos só contam com a hora. Não percebe «meio-dia», «e meia» nem «à uma»: nesses casos o RIC volta a perguntar.

API de serviço: `create`, `create_at`, `delete`, `match_dito`, `due_alert`, `register_alert`, `confirm`, `snooze`, `next_pending`, `list_active`.
