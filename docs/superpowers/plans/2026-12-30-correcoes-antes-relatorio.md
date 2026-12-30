# Correções antes do 1.º relatório — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** corrigir as falhas de alertas, privacidade e segurança (pontos 7 a 15 da revisão) antes de 08/01/2027.

**Architecture:** correções no sítio, sem módulos novos em `ric/`. O corpo do vigilante sai do ciclo para `RicApp._watchdog_tick()`, que os testes chamam diretamente. As regras dos lembretes ficam em `ReminderService`.

**Tech Stack:** Python 3.11, SQLite, pytest, JavaScript sem framework.

**Spec:** `docs/superpowers/specs/2026-12-30-correcoes-antes-relatorio-design.md`

## Global Constraints

- Sem dependências novas. Textos em pt-PT.
- Não mexer em `ric-data/`, `archive/legacy/`, `SYSTEM_PROMPT` nem `TOOLS`.
- Uma tarefa = teste a falhar, correção, testes todos a passar, `ponytail-review`, um commit. Sem push.
- Cada tarefa atualiza a ficha respetiva em `docs/codigo/`.
- Por defeito: 3 avisos, 2 minutos de intervalo, adiar 10 minutos.

## Review Focus

1. Lembrete diário confirmado ao primeiro aviso em dois dias seguidos: toca nos dois (tarefa 1).
2. Responder ao primeiro de dois lembretes: o segundo toca logo a seguir (tarefa 3).
3. RIC reiniciado com um alerta por responder: retoma esse alerta e não bloqueia os outros (tarefa 3).
4. Ollama que cai e volta durante o uso: a conversa regressa (tarefa 6).
5. «Ligar à Maria» e «Ligar ao João»: apagar um nunca apaga o outro (tarefa 8).

---

### Task 1: Todos os avisos tocam (ponto 7)

**Files:** Modify `ric/reminders/service.py` (`register_alert`), `ric/web/server.py` (`_watchdog_loop`, `__init__`), `tests/test_reminders.py`, `docs/codigo/ric_reminders.md` · Create `tests/test_watchdog.py`

**Interfaces (produces):**
- `ReminderService.register_alert(reminder_id: int) -> Reminder | None` — `estado == "disparado"`: tocar este aviso; outro estado: já tinha tocado o último e expirou; `None`: já resolvido.
- `RicApp._watchdog_tick() -> None` — um passo do vigilante; o ciclo só o chama e apanha exceções.
- Em `tests/test_watchdog.py`: fixture `app`, `_vencer(app, rid)`, `_alertas(app) -> list[dict]`.

- [ ] **Step 1: testes a falhar**

```python
@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setattr("ric.llm.service.ollama_alive", lambda *a, **k: False)
    app = RicApp(Settings(data_dir=tmp_path, wake_enabled=False))
    n = itertools.count()
    app.voice.synthesize_alert = lambda texto, *, stem="alert": Path(f"{stem}-{next(n)}.wav")
    app.eventos = []
    app.events.subscribe(app.eventos.append)
    return app

def _vencer(app, rid):
    """Simula a passagem do tempo: o lembrete fica devido agora."""
    antes = (datetime.now() - timedelta(seconds=1)).isoformat(timespec="seconds")
    with app.db.connect() as conn:
        conn.execute("UPDATE lembretes SET proximo_em = ? WHERE id = ?", (antes, rid))

def test_os_tres_avisos_tocam(app):
    r = app.reminders.create(titulo="Beber água", hora="09:00", diario=False)
    for _ in range(3):
        _vencer(app, r.id)
        app._watchdog_tick()
    assert [e["reminder"]["avisos_feitos"] for e in _alertas(app)] == [1, 2, 3]

def test_diario_volta_a_tocar_no_dia_seguinte(app):
    r = app.reminders.create(titulo="Beber água", hora="09:00", diario=True)
    for _ in range(2):
        _vencer(app, r.id)
        app._watchdog_tick()
        app.confirm_reminder(r.id)
    a, b = _alertas(app)
    assert a["play_id"] != b["play_id"]  # o browser ignora um play_id repetido
```

- [ ] **Step 2:** `py -m pytest tests/test_watchdog.py -q` → falha por não existir `_watchdog_tick`.
- [ ] **Step 3:** em `register_alert`, expirar só se `item.avisos_feitos >= reminder_max_alerts` à entrada (contagem inalterada); senão somar 1, `disparado`, `proximo_em = agora + intervalo`. Um só `UPDATE` com a proteção de estado atual, e `expirado` em `confirmacoes` para diários e únicos.
- [ ] **Step 4:** extrair `_watchdog_tick`; remover `_alert_lock` e `_last_alert_key`; `play_id` = `wav.stem`, ou `f"{id}-{avisos_feitos}"` sem áudio.
- [ ] **Step 5:** em `test_reminders.py`, os dois testes de expiração passam de `range(3)` para `range(4)`; as asserções ficam iguais.
- [ ] **Step 6:** `py -m pytest tests/ -q` → tudo passa. Commit `fix(lembretes): todos os avisos tocam, também no dia seguinte`.

### Task 2: Lembrete ignorado não prende o RIC (ponto 8)

**Files:** Modify `ric/web/server.py` (`_watchdog_tick`), `ric/web/static/app.js` (mensagens do WS), `tests/test_watchdog.py`, `docs/codigo/ric_web.md`

**Interfaces:** consumes `register_alert` (tarefa 1) · produces evento `{"type": "reminder_expired", "reminder": {...}}`

- [ ] **Step 1: teste a falhar**

```python
def test_sem_resposta_o_ric_volta_a_ouvir(app):
    r = app.reminders.create(titulo="Beber água", hora="09:00", diario=False)
    for _ in range(4):
        _vencer(app, r.id)
        app._watchdog_tick()
    assert len(_alertas(app)) == 3
    assert [e["reminder"]["titulo"] for e in app.eventos if e["type"] == "reminder_expired"] == ["Beber água"]
    assert app.events.state == "idle"
    app.session.on_wake()
    assert app.events.state == "listening"
```

- [ ] **Step 2:** correr → falha (`state == "alert"`).
- [ ] **Step 3:** quando `register_alert` devolve outro estado que não `disparado`: `idle` se o estado for `alert`, e publicar `reminder_expired`.
- [ ] **Step 4:** em `app.js`, `reminder_expired` → `hideAlert()`, `refreshNext()` e `heardEl` com «Ficou por responder: {titulo}, das {hora}.».
- [ ] **Step 5:** testes todos; confirmar no Chrome sem janela, com base temporária, que o painel fecha e o texto aparece. Commit `fix(alertas): lembrete ignorado liberta o RIC`.

### Task 3: Um alerta de cada vez (ponto 9)

**Files:** Modify `ric/reminders/service.py`, `ric/web/server.py` (`_watchdog_tick`), `tests/test_watchdog.py`, `docs/codigo/ric_reminders.md`

**Interfaces:** produces `ReminderService.due_alert() -> Reminder | None` — o lembrete a avisar agora; se um está `disparado` à espera de resposta, só ele pode voltar.

- [ ] **Step 1: testes a falhar**

```python
def _dois(app):
    a, b = (app.reminders.create(titulo=t, hora="09:00", diario=False) for t in ("Regar", "Passear"))
    _vencer(app, a.id); _vencer(app, b.id)
    app._watchdog_tick(); app._watchdog_tick()
    return a, b

def _titulos(app): return [e["reminder"]["titulo"] for e in _alertas(app)]

def test_segundo_espera_pela_resposta_ao_primeiro(app):
    a, _ = _dois(app)
    assert _titulos(app) == ["Regar"]
    app.confirm_reminder(a.id)
    app._watchdog_tick()
    assert _titulos(app) == ["Regar", "Passear"]

def test_segundo_toca_quando_o_primeiro_expira(app):
    a, _ = _dois(app)
    for _ in range(3):
        _vencer(app, a.id); app._watchdog_tick()
    app._watchdog_tick()
    assert _titulos(app) == ["Regar"] * 3 + ["Passear"]

def test_reinicio_retoma_o_alerta_por_responder(app):
    a, _ = _dois(app)
    _vencer(app, a.id)
    assert ReminderService(app.db, app.settings).due_alert().id == a.id
```

- [ ] **Step 2:** correr → falha. **Step 3:** implementar `due_alert` e usá-la no vigilante em vez de `due_now()[0]`.
- [ ] **Step 4:** testes todos; repetir no Chrome a experiência dos dois comprimidos: o painel não muda sozinho. Commit `fix(alertas): um lembrete de cada vez no ecrã`.

### Task 4: «Adiar» recomeça a contagem (ponto 10)

**Files:** Modify `ric/reminders/service.py` (`snooze`), `tests/test_watchdog.py`, `docs/codigo/ric_reminders.md`

- [ ] **Step 1: teste a falhar**

```python
def test_adiar_recomeca_os_avisos(app):
    r = app.reminders.create(titulo="Beber água", hora="09:00", diario=False)
    for _ in range(2):
        _vencer(app, r.id); app._watchdog_tick()
    app.snooze_reminder(r.id, 10)
    for _ in range(3):
        _vencer(app, r.id); app._watchdog_tick()
    assert [e["reminder"]["avisos_feitos"] for e in _alertas(app)] == [1, 2, 1, 2, 3]
```

- [ ] **Step 2:** correr → falha. **Step 3:** `avisos_feitos = 0` no `UPDATE` de `snooze`. **Step 4:** testes todos. Commit `fix(lembretes): adiar recomeça a contagem de avisos`.

### Task 5: Nada gravado por defeito (ponto 11)

**Files:** Modify `ric/voice/stt.py`, `ric/voice/session.py`, `ric/web/server.py`, `ric/llm/service.py` (registos), `tests/test_stt.py`, `tests/test_voice_session.py`, `docs/codigo/ric_voice.md`

**Interfaces:** `SpeechToText(..., keep_last: bool = False)` · `VoiceSession(..., debug: bool = False)`; `RicApp` passa `settings.debug` aos dois.

- [ ] **Step 1: testes a falhar**

```python
@pytest.mark.parametrize("keep_last, ficheiros", [(False, []), (True, ["last.wav"])])
def test_audio_so_fica_em_disco_em_debug(tmp_path, keep_last, ficheiros):
    stt = SpeechToText(backend=lambda _p: "olá", cache_dir=tmp_path, keep_last=keep_last)
    stt.transcribe_bytes(b"RIFF")
    assert [p.name for p in tmp_path.iterdir()] == ficheiros

@pytest.mark.parametrize("debug", [False, True])
def test_frases_so_vao_para_o_registo_em_debug(capsys, debug):
    session = VoiceSession(events=EventBus(), stt=SpeechToText(backend=lambda _p: "estou triste"),
                           llm=_ReplyLlm({"estou triste": "Conta-me mais."}), debug=debug)
    session.process_audio(b"RIFF")
    saida = capsys.readouterr().out
    assert ("estou triste" in saida, "Conta-me mais" in saida) == (debug, debug)
    assert "voz: stt=" in saida
```

- [ ] **Step 2:** correr → falha. **Step 3:** implementar. No registo da resposta ao alerta (`server.py`) fica só a ação; em `llm/service.py`, criar, apagar e gosto registam `#id` sem título nem valor.
- [ ] **Step 4:** testes todos. Commit `fix(privacidade): áudio e frases só com RIC_DEBUG=1`.

### Task 6: A LLM volta sozinha (ponto 12)

**Files:** Modify `ric/llm/service.py` (`__init__`, `available`), `tests/test_llm.py`, `docs/codigo/ric_llm.md`

- [ ] **Step 1: teste a falhar**

```python
def test_ollama_que_arranca_depois_ou_volta(monkeypatch):
    vivo = [False]
    def chat(**_kw):
        if not vivo[0]:
            raise OllamaError("em baixo")
        return {"message": {"content": "Olá!"}}
    monkeypatch.setattr("ric.llm.service.ollama_alive", lambda *a, **k: vivo[0])
    monkeypatch.setattr("ric.llm.service.ollama_chat", chat)
    llm = LlmService(reminders=None)
    respostas = []
    for vivo[0] in (False, True, False, False, True):
        respostas.append(llm.chat("olá"))
    assert respostas == [FALLBACK_REPLY, "Olá!", FALLBACK_REPLY, FALLBACK_REPLY, "Olá!"]
```

- [ ] **Step 2:** correr → falha. **Step 3:** uma sondagem falhada guarda `None` (voltar a tentar) e não `False`; `auto_probe=False` continua desligado. **Step 4:** testes todos. Commit `fix(llm): detetar o Ollama que arranca depois do RIC`.

### Task 7: A API não aceita «sou o cuidador» (ponto 13)

**Files:** Modify `ric/web/server.py` (`POST /reminders`), `tests/test_api.py`, `docs/codigo/ric_web.md`

- [ ] **Step 1: teste a falhar** — `POST /api/v1/reminders` com `{"titulo": "Comprimido", "hora": "09:00", "tipo": "medicamento", "caregiver_authenticated": True}` → `status == 403` e a lista fica vazia.
- [ ] **Step 2:** correr → falha (201). **Step 3:** deixar de ler o campo. **Step 4:** testes todos. Commit `fix(api): medicação só com cuidador, sem campo no pedido`.

### Task 8: Apagar só o que foi dito (ponto 14)

**Files:** Modify `ric/reminders/service.py`, `ric/llm/service.py` (`_tool_apagar`), `tests/test_reminders.py`, `tests/test_llm.py`, `docs/codigo/ric_llm.md`, `docs/codigo/ric_reminders.md`

**Interfaces:** produces `ReminderService.match_dito(texto: str) -> list[Reminder]` — ativos com mais palavras em comum entre «título + hora» e o texto; vazio se nenhuma. Substitui `find_by_titulo` (sai, com os seus testes).

- [ ] **Step 1: testes a falhar**

```python
def test_match_dito(service):
    for titulo, hora in (("Ligar à Maria", "18:00"), ("Ligar ao João", "19:00"), ("Regar plantas", "10:00"), ("Regar plantas", "11:00")):
        service.create(titulo=titulo, hora=hora)
    dito = lambda t: [(r.titulo, r.hora) for r in service.match_dito(t)]
    assert dito("apaga o lembrete de ligar ao joão") == [("Ligar ao João", "19:00")]
    assert dito("apaga regar as plantas") == [("Regar plantas", "10:00"), ("Regar plantas", "11:00")]
    assert dito("apaga regar as plantas das 11 horas") == [("Regar plantas", "11:00")]
    assert dito("apaga o jantar") == []

def test_apagar_comprimido_do_tipo_tarefa_exige_cuidador(service):
    r = service.create(titulo="Comprimido", hora="09:00", tipo="tarefa", caregiver_authenticated=True)
    with pytest.raises(ReminderPermissionError):
        service.delete(r.id)
```

Em `test_llm.py`, com um modelo falso que devolve sempre `apagar_lembrete` com o `id` errado:

| Frase | Resposta | Lembretes que ficam |
|---|---|---|
| «Apaga o lembrete de ligar à Maria» | «Pronto, apaguei o lembrete de ligar à Maria às 18:00.» | «Ligar ao João» |
| «Apaga o jantar» | «Que lembrete queres apagar?» | todos |
| «Apaga regar as plantas» (há dois) | «Tenho vários parecidos. A que horas é o que queres apagar?» | todos |
| a seguir, «O das 11 horas» | «Pronto, apaguei o lembrete de regar plantas às 11:00.» | o das 10:00 |
| «Apaga o comprimido» | «Lembretes de medicação só o teu cuidador pode apagar.» | todos |

- [ ] **Step 2:** correr → falha. **Step 3:** uma só função privada decide «só cuidador» para criar e apagar. `_tool_apagar` ignora os argumentos do modelo e usa `match_dito` com a frase atual, mais a anterior se o RIC tiver acabado de perguntar. As duas perguntas entram em `_PERGUNTAS`.
- [ ] **Step 4:** testes todos e `py -m ric bench --texto` com `RIC_DATA_DIR` temporário → continua 20/20. Commit `fix(llm): apagar por voz só o lembrete dito`.

### Task 9: Documentos de acordo com o código (ponto 15)

**Files:** Modify `README.md`, `CONTEXTO-PAP.md`, `docs/ARQUITETURA.md`, `docs/PLANEAMENTO.md`, `docs/INVENTARIO-HARDWARE.md`, `docs/ORCAMENTO.md`, `docs/GUIAO-DEMO.md`, `docs/CHECKLIST-REGRESSAO.md`, `docs/RELATORIO-1.md`, `docs/relatorio/decisoes.md`

- [ ] **Step 1:** hardware igual à D8 em todos: DN2820FYK é a máquina-alvo se for suficiente, NUC5i3RYH é a reserva.
- [ ] **Step 2:** `README.md`: comando `py -m ric soon "Teste" 1`; memória = gostos (o nome ainda não existe); `ei RIC` instalado com pronúncia frágil.
- [ ] **Step 3:** `GUIAO-DEMO.md` e `CHECKLIST-REGRESSAO.md` reescritos para o que existe: lembretes, voz, gostos, recusa de medicação e alertas por voz. Sem música, chat escrito nem perfil.
- [ ] **Step 4:** decisão D9 (ciclo dos alertas) em `decisoes.md` e em `CONTEXTO-PAP.md`.
- [ ] **Step 5:** `RELATORIO-1.md`, só factos: número de testes por ficheiro, estas falhas na tabela de problemas corrigidos, e o campo «sou o cuidador» sai dos problemas por corrigir.
- [ ] **Step 6:** `git grep` sem «DN2820FYK só reserva», «não é demo» nem `--minutos 1`; ligações relativas válidas. Commit `docs: alinhar hardware, demo e relatório com o código`.
