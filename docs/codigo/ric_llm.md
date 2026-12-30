# `ric/llm/`

Cliente **Ollama** local (`qwen2.5:3b` por defeito) + tools P1 mínimas.

## Ficheiros

| Ficheiro | Papel |
|---|---|
| `client.py` | HTTP `/api/chat` e probe `/api/tags` |
| `prompt.py` | System prompt PT-PT + tools + fallback |
| `service.py` | `LlmService.chat()` com tool loop |

**Ollama em baixo:** enquanto não responder, cada pedido volta a testá-lo (1 s no máximo) e o RIC diz a frase de fallback. Quando o Ollama arrancar, mesmo depois do RIC, a conversa regressa sozinha.

## Tools (esta fatia)

- `listar_lembretes` — só **activos** (`pendente` / `adiado` / `disparado`), com `proximo_em`
- `proximo_lembrete` — leitura
- `criar_lembrete` — cria rotina **não médica** (`tarefa` / `consulta` / `outro`) com `titulo` + `hora` HH:MM
- `apagar_lembrete` — apaga rotina **autorizada** (não médica / não crítica) por `id` ou `titulo`
- `guardar_gosto` — grava preferência (`categoria` + `valor`) em SQLite
- `listar_gostos` — lê gostos guardados

`sanitize_assistant_reply` evita vazar nomes crus de tools para a UI/voz (ex.: `LISTAR_LEMBRETES`), e qualquer chamada escrita em texto do tipo `nome_nome(` mesmo com nome trocado (`Guarda_gosto("…")`) → «Não percebi bem. Podes repetir?».  
O `qwen2.5:3b` às vezes **escreve** a chamada em vez de a fazer (`Guardar_gosto({...})`, `Guardar gosto. {...}`). `_text_tool_call` converte isso numa chamada real, mas só para tools oferecidas nesse turno e, se o nome tiver espaço, só com JSON (para não confundir com frases normais).  
Tools só entram no pedido Ollama se `select_tools()` detectar hints de lembrete **ou** gosto (cumprimentos ficam sem tools). As hints são **palavras inteiras** (regex `\b…s?\b`, aceita plural): `cria` não apanha `criança`. Inclui `médico`, `consulta`, `amanhã` e `às`. Nos gostos: `gosto`, `prefer…`, `favorit…` e `adoro`/`adora`/`adorar`/`adoramos` (sem esta última, «Adoro fado» não chamava a tool e o 3b escrevia `Guarda_gosto(…)` como texto).

**Proibido:** criar/apagar/editar medicamentos ou críticos (só cuidador com PIN).  
Após criar/apagar por voz publica `reminders_changed` + `next_reminder` no WebSocket.

## Contexto de cada pedido

`messages` = system prompt + histórico curto + mensagem actual.

- **Data/hora:** o system prompt leva no fim `Agora: quarta-feira, 2 de dezembro de 2026, 20:15.` (`format_agora`, nomes pt-PT fixos, sem depender do locale).
- **Histórico curto:** só em memória, últimas **6** mensagens `user`/`assistant` (sem mensagens de tool nem respostas de fallback). **Turnos com tool bem-sucedida não entram no histórico:** com só o texto («foi criado»), o 3b passava a imitar a confirmação sem chamar a tool (falsas confirmações em 3/3 testes reais; 0 depois da mudança). Turnos em que a tool **falhou com pergunta** («A que horas queres que te lembre?») ficam, para a resposta seguinte («Às 16h.») ter contexto; quando a pergunta é respondida com sucesso, sai do histórico (senão o 3b repetia-a no pedido seguinte). Recusas fixas (medicação) não ficam (o 3b passava a imitá-las). Limpa-se após **120 s** sem interacção. Não vai para SQLite (privacidade).
- `clock` é injectável no construtor (testes).
- **Resposta vazia:** o 3b às vezes devolve 1 token vazio (~1 em 50); repete-se o pedido uma vez antes do fallback.

## Frases fixas (`dizer`)

Quando o resultado de uma tool traz `"dizer"`, o RIC diz essa frase **tal e qual**, sem 2.ª chamada ao modelo (mais rápido e sem o 3b trocar a hora ou dizer «você»):

| Situação | Frase |
|---|---|
| Lembrete criado | «Combinado, lembro-te de {título} às {HH:MM}.» (hora real da BD) |
| Falta o quê | «O que queres que te lembre?» |
| Falta a hora | «A que horas queres que te lembre?» |
| Medicação | «Lembretes de medicação só o teu cuidador pode marcar.» |
| Gosto guardado | «Que bom! Vou lembrar-me que gostas de {valor}.» |

Depois de uma pergunta, a frase seguinte recebe as tools de lembrete mesmo sem hints («De beber chá.»).

## Validações de `criar_lembrete`

Por esta ordem:
1. **Medicação** (tipo ou título com `comprimid`, `medica`…) → recusa logo, antes de perguntar a hora.
2. **Título dito pela pessoa:** pelo menos uma palavra do título tem de estar na frase actual ou na anterior (sem acentos/artigos). Antes, «Cria para daqui uma hora» virava «Beber água» (exemplo da descrição da tool). «De beber chá» grava-se como «beber chá».
3. **Hora dita pela pessoa nesse turno** (`_menciona_hora`): `18:30`, `18.30`, `16h`, `9 horas`, `às 9`, `às quatro`, `à uma`, `meio-dia`, `meia-noite`. Antes, o 3b inventava 15:00.
4. **Hora relativa** (`_hora_relativa`): «daqui a 20 minutos», «daqui uma hora», «dentro de duas horas e meia», «em 10 min», «daqui a meia hora» (máx. 24 h). A hora é calculada pelo **relógio** (a do modelo é ignorada — errava as contas) e o lembrete é **único** (`diario=False`). `_proximo_relativo`: **menos de 1 hora = exacto ao segundo** (cronómetro: pedido às 19:52:40 «daqui a 1 minuto» → 19:53:40; a frase diz «daqui a 1 minuto», não «às 19:53», que enganava); **1 hora ou mais = arredonda ao minuto seguinte** (nunca antes do pedido; a frase diz «às 18:41»).

5. **Único ou diário:** por voz o lembrete é **único** (`diario=False`); só é diário se a frase tiver «todos os dias», «diariamente», «cada dia» ou «todas as manhãs/tardes/noites». A confirmação diz-o: «…todos os dias às 15:00» / «…amanhã às 09:00» (se a hora de hoje já passou).

6. **Dia:** «amanhã» → dia seguinte, «depois de amanhã» → +2 dias, mesmo que a hora ainda não tenha passado hoje (antes, às 19:00, «amanhã às 20h» ficava para hoje). Conta a frase actual e, se o RIC acabou de perguntar «A que horas…?», também a anterior («Amanhã lembra-me de ligar ao médico» → «Às 9h.»). Dias da semana («segunda-feira») ainda não são suportados.

Limitações: confirma que **há** uma hora, não que o modelo a converteu bem («às 9» → 21:00 passaria); se a hora foi dita num turno anterior e a pessoa só diz «sim, cria», o RIC volta a perguntar.

## «você» em vez de «tu»

O 3b às vezes diz «você» na conversa livre (ex.: «Você é chamada Maria»). Testado em 2026-12-03 com 3 formulações no prompt: (a) exemplos no prompt geral → **deixou de chamar tools** (falsas confirmações de novo); (b) exemplos só nos turnos sem tools → copiava os exemplos fora de contexto («Tens razão.» a quem disse que estava triste); (c) só formas verbais → respostas robóticas («Tu estás um bocado triste hoje.», «De nada, tu.»). Ficou como estava: um «você» ocasional é menos mau. Rever com outro modelo (ver comparação em `CONTEXTO-PAP.md`).

## Config

```text
RIC_OLLAMA_URL=http://127.0.0.1:11434
RIC_MODEL=qwen2.5:3b
RIC_LLM_TIMEOUT=20
```

Timeout por defeito: 20 s (→ frase de fallback). O warm-up ao arrancar evita o 1.º turno lento (~50 s no CPU).  
Cumprimentos simples **não** enviam tools (mais rápido).  
Ollama: `num_predict=80`, `num_ctx=2048`, `keep_alive=30m`.  
Ao arrancar a UI há warm-up em background (Piper + Whisper + Ollama).

## Resiliência

Se Ollama estiver em baixo, o core (lembretes/UI/TTS) sobe na mesma.  
`chat()` devolve frase de fallback; não rebenta o servidor.  
Falhas LLM aparecem no terminal como `[RIC] LLM …`.

## Fluxo na voz

`VoiceSession`: STT → `llm.chat` → Piper (`assistant_reply` + `audio_url` no WS).
