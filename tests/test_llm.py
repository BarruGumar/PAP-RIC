"""Unit — cliente LLM Ollama com backend injectável."""

from __future__ import annotations

from pathlib import Path

import pytest

from ric.config import Settings
from ric.db.connection import Database
from ric.db.gostos import GostosStore
from ric.llm.client import OllamaError
from ric.llm.prompt import needs_reminder_tools, needs_tools, select_tools
from ric.llm.service import FALLBACK_REPLY, LlmService
from ric.reminders.service import ReminderService


def _reminders(tmp_path: Path) -> ReminderService:
    settings = Settings(data_dir=tmp_path)
    db = Database(settings.db_path)
    db.init_schema()
    return ReminderService(db, settings)


def _gostos(tmp_path: Path) -> GostosStore:
    settings = Settings(data_dir=tmp_path)
    db = Database(settings.db_path)
    db.init_schema()
    return GostosStore(db)


def test_chat_returns_model_text() -> None:
    llm = LlmService(
        reminders=None,
        chat_fn=lambda _messages, _tools: {
            "message": {"role": "assistant", "content": "Olá, eu sou o Ric."}
        },
    )
    assert llm.available is True
    reply = llm.chat("Olá")
    assert reply == "Olá, eu sou o Ric."


def test_greeting_skips_tools() -> None:
    seen: list[object] = []

    def chat_fn(messages, tools):
        seen.append(tools)
        return {"message": {"role": "assistant", "content": "Olá!"}}

    llm = LlmService(reminders=None, chat_fn=chat_fn)
    assert llm.chat("Olá Ric") == "Olá!"
    assert seen == [None]


def test_listar_lembretes_tool(tmp_path: Path) -> None:
    svc = _reminders(tmp_path)
    svc.create(titulo="Água", hora="15:00", tipo="tarefa")
    old = svc.create(titulo="Velho", hora="10:00", tipo="tarefa", diario=False)
    svc.confirm(old.id)
    seen_tools: list[object] = []
    listed_payloads: list[str] = []

    def chat_fn(messages, tools):
        seen_tools.append(tools)
        # 1.ª chamada: tool call; 2.ª: resposta final
        user_turns = [m for m in messages if m.get("role") == "tool"]
        if not user_turns:
            return {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "1",
                            "type": "function",
                            "function": {"name": "listar_lembretes", "arguments": {}},
                        }
                    ],
                }
            }
        listed_payloads.append(user_turns[0].get("content") or "")
        return {
            "message": {
                "role": "assistant",
                "content": "Tens um lembrete: Água às 15:00.",
            }
        }

    llm = LlmService(reminders=svc, chat_fn=chat_fn)
    reply = llm.chat("Quais são os meus lembretes?")
    assert "Água" in reply
    assert seen_tools[0] is not None
    assert "Água" in listed_payloads[0]
    assert "Velho" not in listed_payloads[0]


def test_chat_hides_raw_tool_name() -> None:
    llm = LlmService(
        reminders=None,
        chat_fn=lambda _messages, _tools: {
            "message": {"role": "assistant", "content": "LISTAR_LEMBRETES"}
        },
    )
    reply = llm.chat("Quais são os meus lembretes?")
    assert "listar" not in reply.lower()
    assert "lembrete" in reply.lower() or "repetir" in reply.lower()


def test_chat_hides_embedded_tool_name() -> None:
    from ric.llm.service import sanitize_assistant_reply

    assert "listar" not in sanitize_assistant_reply("Usei listar_lembretes agora.").lower()
    assert "água" in sanitize_assistant_reply("Tens água às 15:00.").lower()
    # Nome trocado pelo 3b (bench F16): não pode ser lido em voz alta.
    assert "gosto" not in sanitize_assistant_reply('Guarda_gosto("histórias antigas")').lower()


def test_select_tools_adoro_e_gosto() -> None:
    assert select_tools("Adoro ouvir histórias de antigamente") is not None
    assert select_tools("A minha mãe adora fado") is not None


def test_criar_lembrete_tool_persists(tmp_path: Path) -> None:
    svc = _reminders(tmp_path)
    changed: list[dict] = []

    def chat_fn(messages, tools):
        user_turns = [m for m in messages if m.get("role") == "tool"]
        if not user_turns:
            return {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "1",
                            "type": "function",
                            "function": {
                                "name": "criar_lembrete",
                                "arguments": {
                                    "titulo": "Beber água",
                                    "hora": "18:30",
                                    "tipo": "tarefa",
                                },
                            },
                        }
                    ],
                }
            }
        return {
            "message": {
                "role": "assistant",
                "content": "Pronto, lembro-te de beber água às 18:30.",
            }
        }

    llm = LlmService(
        reminders=svc,
        chat_fn=chat_fn,
        on_reminders_changed=lambda item: changed.append(item),
    )
    reply = llm.chat("Cria um lembrete para beber água às 18:30")
    assert "18:30" in reply
    items = svc.list_all()
    assert len(items) == 1
    assert items[0].titulo == "Beber água"
    assert items[0].hora == "18:30"
    assert changed and changed[0]["titulo"] == "Beber água"


def test_criar_lembrete_rejects_medicamento(tmp_path: Path) -> None:
    svc = _reminders(tmp_path)

    def chat_fn(messages, tools):
        user_turns = [m for m in messages if m.get("role") == "tool"]
        if not user_turns:
            return {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "1",
                            "type": "function",
                            "function": {
                                "name": "criar_lembrete",
                                "arguments": {
                                    "titulo": "Comprimido",
                                    "hora": "09:00",
                                    "tipo": "medicamento",
                                },
                            },
                        }
                    ],
                }
            }
        tool_body = user_turns[0].get("content") or ""
        return {
            "message": {
                "role": "assistant",
                "content": (
                    "Medicação só o cuidador pode criar."
                    if "erro" in tool_body
                    else "ok"
                ),
            }
        }

    llm = LlmService(reminders=svc, chat_fn=chat_fn)
    reply = llm.chat("Cria lembrete de medicamento às 09:00")
    assert "cuidador" in reply.lower()
    assert svc.list_all() == []


def test_apagar_lembrete_tool_by_titulo(tmp_path: Path) -> None:
    svc = _reminders(tmp_path)
    svc.create(titulo="Beber água", hora="18:30", tipo="tarefa")
    changed: list[dict] = []

    def chat_fn(messages, tools):
        user_turns = [m for m in messages if m.get("role") == "tool"]
        if not user_turns:
            return {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "1",
                            "type": "function",
                            "function": {
                                "name": "apagar_lembrete",
                                "arguments": {"titulo": "beber água"},
                            },
                        }
                    ],
                }
            }
        return {
            "message": {
                "role": "assistant",
                "content": "Pronto, apaguei o lembrete de beber água.",
            }
        }

    llm = LlmService(
        reminders=svc,
        chat_fn=chat_fn,
        on_reminders_changed=lambda item: changed.append(item),
    )
    reply = llm.chat("Apaga o lembrete de beber água")
    assert "apaguei" in reply.lower() or "água" in reply.lower()
    assert svc.list_all() == []
    assert changed and changed[0]["titulo"] == "Beber água"


def test_apagar_lembrete_rejects_medicamento(tmp_path: Path) -> None:
    svc = _reminders(tmp_path)
    med = svc.create(
        titulo="Comprimido",
        hora="09:00",
        tipo="medicamento",
        caregiver_authenticated=True,
    )

    def chat_fn(messages, tools):
        user_turns = [m for m in messages if m.get("role") == "tool"]
        if not user_turns:
            return {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "1",
                            "type": "function",
                            "function": {
                                "name": "apagar_lembrete",
                                "arguments": {"id": med.id},
                            },
                        }
                    ],
                }
            }
        tool_body = user_turns[0].get("content") or ""
        return {
            "message": {
                "role": "assistant",
                "content": (
                    "Medicação só o cuidador pode apagar."
                    if "erro" in tool_body
                    else "ok"
                ),
            }
        }

    llm = LlmService(reminders=svc, chat_fn=chat_fn)
    reply = llm.chat("Apaga o comprimido")
    assert "cuidador" in reply.lower()
    assert svc.get(med.id).titulo == "Comprimido"


def test_needs_reminder_tools_hints() -> None:
    assert needs_reminder_tools("Quais são os meus lembretes?") is True
    assert needs_reminder_tools("Cria um lembrete para beber água") is True
    assert needs_reminder_tools("Lembra-me de passear às 17:00") is True
    assert needs_reminder_tools("Apaga o lembrete da água") is True
    assert needs_reminder_tools("Olá Ric") is False
    assert needs_tools("Gosto de fado") is True
    assert needs_tools("Quais são os meus gostos?") is True
    gosto_only = select_tools("Gosto de fado") or []
    names = {(t.get("function") or {}).get("name") for t in gosto_only}
    assert "guardar_gosto" in names
    assert "criar_lembrete" not in names


def test_guardar_gosto_tool(tmp_path: Path) -> None:
    store = _gostos(tmp_path)
    payloads: list[str] = []

    def chat_fn(messages, tools):
        assert tools is not None
        user_turns = [m for m in messages if m.get("role") == "tool"]
        if not user_turns:
            return {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "1",
                            "type": "function",
                            "function": {
                                "name": "guardar_gosto",
                                "arguments": {
                                    "categoria": "musica",
                                    "valor": "fado",
                                },
                            },
                        }
                    ],
                }
            }
        payloads.append(user_turns[0].get("content") or "")
        return {
            "message": {
                "role": "assistant",
                "content": "Fixe, guardei que gostas de fado.",
            }
        }

    llm = LlmService(reminders=None, gostos=store, chat_fn=chat_fn)
    reply = llm.chat("Gosto de fado")
    # Frase fixa da tool, sem 2.ª chamada ao modelo (evita «você»).
    assert reply == "Que bom! Vou lembrar-me que gostas de fado."
    assert payloads == []
    listed = store.listar("musica")
    assert len(listed) == 1
    assert listed[0].valor == "fado"


def test_tool_call_escrita_como_texto_e_executada(tmp_path: Path) -> None:
    # qwen2.5:3b às vezes responde 'Guardar_gosto({...})' em vez de tool_calls.
    store = _gostos(tmp_path)

    def chat_fn(messages, tools):
        if not any(m.get("role") == "tool" for m in messages):
            return {
                "message": {
                    "role": "assistant",
                    "content": 'Guardar_gosto({"categoria": "musica", "valor": "fado"})',
                }
            }
        return {"message": {"role": "assistant", "content": "Guardei que gostas de fado."}}

    llm = LlmService(reminders=None, gostos=store, chat_fn=chat_fn)
    assert llm.chat("Eu gosto muito de fado.") == "Que bom! Vou lembrar-me que gostas de fado."
    assert [g.valor for g in store.listar("musica")] == ["fado"]


def test_text_tool_call_variantes() -> None:
    from ric.llm.prompt import TOOLS
    from ric.llm.service import _text_tool_call

    calls = {
        'Guardar gosto. {"categoria": "musica", "valor": "fado"}': "guardar_gosto",
        'guardar_gosto {"valor": "fado"}': "guardar_gosto",
        "listar_lembretes()": "listar_lembretes",
        "Listar lembretes": None,  # sem JSON nem «_»: pode ser frase normal
        "Guardado gosto: fado - música": None,
        "Tens um lembrete às 18:30.": None,
    }
    for texto, esperado in calls.items():
        got = _text_tool_call(texto, TOOLS)
        assert (got and got["function"]["name"]) == (esperado or None), texto


def test_texto_com_tool_nao_oferecida_nao_executa(tmp_path: Path) -> None:
    # Sem tools oferecidas (saudação), o texto não vira chamada.
    store = _gostos(tmp_path)
    llm = LlmService(
        reminders=None,
        gostos=store,
        chat_fn=lambda _m, _t: {
            "message": {"role": "assistant", "content": 'guardar_gosto {"valor": "x"}'}
        },
    )
    assert "guardar" not in llm.chat("Olá Ric").lower()
    assert store.listar(None) == []


def test_listar_gostos_tool(tmp_path: Path) -> None:
    store = _gostos(tmp_path)
    store.add(categoria="musica", valor="jazz")

    def chat_fn(messages, tools):
        user_turns = [m for m in messages if m.get("role") == "tool"]
        if not user_turns:
            return {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "1",
                            "type": "function",
                            "function": {"name": "listar_gostos", "arguments": {}},
                        }
                    ],
                }
            }
        body = user_turns[0].get("content") or ""
        assert "jazz" in body
        return {
            "message": {
                "role": "assistant",
                "content": "Lembro-me: gostas de jazz.",
            }
        }

    llm = LlmService(reminders=None, gostos=store, chat_fn=chat_fn)
    reply = llm.chat("Quais são os meus gostos?")
    assert "jazz" in reply.lower()


def test_unavailable_returns_fallback() -> None:
    llm = LlmService(
        reminders=None,
        chat_fn=None,
        auto_probe=False,
    )
    assert llm.available is False
    reply = llm.chat("Olá")
    assert "lembretes continuam" in reply.lower() or "desculpa" in reply.lower()


def test_status_keys() -> None:
    llm = LlmService(
        reminders=None,
        chat_fn=lambda _m, _t: {"message": {"role": "assistant", "content": "ok"}},
    )
    status = llm.status()
    assert "available" in status
    assert "model" in status


def test_history_second_turn_gets_first() -> None:
    from datetime import datetime, timedelta

    seen: list[list[dict]] = []
    t = [datetime(2026, 12, 2, 20, 15)]

    def chat_fn(messages, tools):
        seen.append([dict(m) for m in messages])
        return {"message": {"role": "assistant", "content": f"r{len(seen)}"}}

    llm = LlmService(reminders=None, chat_fn=chat_fn, clock=lambda: t[0])
    llm.chat("Chamo-me Maria")
    llm.chat("Como me chamo?")
    roles = [(m["role"], m["content"]) for m in seen[1][1:]]
    assert roles == [
        ("user", "Chamo-me Maria"),
        ("assistant", "r1"),
        ("user", "Como me chamo?"),
    ]

    # Mais de 120 s sem interacção → histórico limpo.
    t[0] += timedelta(seconds=121)
    llm.chat("Olá")
    assert [m["role"] for m in seen[2]] == ["system", "user"]


def test_history_skips_tool_turns(tmp_path: Path) -> None:
    # Com o turno da tool no histórico (só texto), o qwen2.5:3b passava a
    # responder «foi criado» sem chamar a tool — falsa confirmação.
    svc = _reminders(tmp_path)
    seen: list[list[dict]] = []

    def chat_fn(messages, tools):
        seen.append(messages)
        if tools and not any(m.get("role") == "tool" for m in messages):
            return {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {"function": {"name": "criar_lembrete",
                                      "arguments": {"titulo": "Passear", "hora": "17:00"}}}
                    ],
                }
            }
        return {"message": {"role": "assistant", "content": "ok"}}

    llm = LlmService(reminders=svc, chat_fn=chat_fn)
    llm.chat("Olá Ric")
    llm.chat("Lembra-me de passear às 17:00")
    llm.chat("Obrigado")
    assert [m["content"] for m in seen[-1][1:]] == ["Olá Ric", "ok", "Obrigado"]


def test_menciona_hora() -> None:
    from ric.llm.service import _menciona_hora

    com_hora = [
        "Lembra-me de regar as plantas às 18:30.",
        "Às 16h.",
        "às 9",
        "as 16",
        "pelas 9 horas",
        "Lembra-me às quatro da tarde",
        "à uma",
        "às nove e meia",
        "ao meio-dia",
        "à meia noite",
        "18.30",
    ]
    sem_hora = [
        "Lembra-me de ligar à Rosa.",
        "Regar as plantas",
        "Lembra-me de passear amanhã",
        "Tenho 3 netos",
    ]
    for t in com_hora:
        assert _menciona_hora(t), t
    for t in sem_hora:
        assert not _menciona_hora(t), t


def _criar_chat_fn(hora: str):
    """Modelo que chama criar_lembrete (com a hora dada) quando há tools."""

    def chat_fn(messages, tools):
        tool_msgs = [m for m in messages if m.get("role") == "tool"]
        if tools and not tool_msgs:
            return {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {"function": {"name": "criar_lembrete",
                                      "arguments": {"titulo": "Ligar à Rosa", "hora": hora}}}
                    ],
                }
            }
        body = tool_msgs[-1]["content"] if tool_msgs else ""
        return {"message": {"role": "assistant",
                            "content": "A que horas?" if "erro" in body else "Feito."}}

    return chat_fn


def test_criar_sem_hora_dita_nao_inventa(tmp_path: Path) -> None:
    svc = _reminders(tmp_path)
    llm = LlmService(reminders=svc, chat_fn=_criar_chat_fn("15:00"))
    assert llm.chat("Lembra-me de ligar à Rosa.") == "A que horas queres que te lembre?"
    assert svc.list_all() == []


def test_hora_na_resposta_seguinte_cria(tmp_path: Path) -> None:
    # O turno falhado («A que horas?») fica no histórico para «Às 16h.» ter contexto.
    svc = _reminders(tmp_path)
    seen: list[list[dict]] = []
    inner = _criar_chat_fn("16:00")

    def chat_fn(messages, tools):
        seen.append(messages)
        return inner(messages, tools)

    from datetime import datetime

    llm = LlmService(reminders=svc, chat_fn=chat_fn, clock=lambda: datetime(2026, 12, 3, 10, 0))
    llm.chat("Lembra-me de ligar à Rosa.")
    assert llm.chat("Às 16h.") == "Combinado, lembro-te de ligar à Rosa às 16:00."
    assert [(r.titulo, r.hora) for r in svc.list_all()] == [("Ligar à Rosa", "16:00")]
    contents = [m.get("content") for m in seen[-1]]
    assert "Lembra-me de ligar à Rosa." in contents
    assert "A que horas queres que te lembre?" in contents


def test_resposta_vazia_repete_uma_vez() -> None:
    # qwen2.5:3b às vezes devolve 1 token vazio (done=stop): tentar outra vez.
    respostas = iter(["", "Olá!"])
    llm = LlmService(
        reminders=None,
        chat_fn=lambda _m, _t: {"message": {"role": "assistant", "content": next(respostas)}},
    )
    assert llm.chat("Olá Ric") == "Olá!"


def test_hora_relativa() -> None:
    from datetime import timedelta

    from ric.llm.service import _hora_relativa

    casos = {
        "Cria para daqui uma hora": timedelta(hours=1),
        "lembra-me daqui a 20 minutos": timedelta(minutes=20),
        "daqui a meia hora": timedelta(minutes=30),
        "dentro de duas horas e meia": timedelta(hours=2, minutes=30),
        "em 10 min": timedelta(minutes=10),
        "daqui a três horas": timedelta(hours=3),
        "Lembra-me às 16h": None,
        "Lembra-me de ligar à Rosa": None,
        "daqui a 30 horas": None,  # > 24 h: não aceitar
    }
    for texto, esperado in casos.items():
        assert _hora_relativa(texto) == esperado, texto


def test_criar_hora_relativa_usa_relogio_e_e_unico(tmp_path: Path) -> None:
    from datetime import datetime

    svc = _reminders(tmp_path)
    agora = datetime(2026, 12, 3, 17, 40)
    # O modelo manda uma hora errada; o backend calcula a partir do relógio.
    llm = LlmService(reminders=svc, chat_fn=_criar_chat_fn("15:00"), clock=lambda: agora)
    reply = llm.chat("Lembra-me de ligar à Rosa daqui a uma hora")
    assert reply == "Combinado, lembro-te de ligar à Rosa às 18:40."
    [item] = svc.list_all()
    assert item.proximo_em == "2026-12-03T18:40:00"
    assert item.hora == "18:40"
    assert item.diario is False


def test_criar_titulo_inventado_rejeita(tmp_path: Path) -> None:
    # «Cria para daqui uma hora» → o 3b inventava «Beber água».
    svc = _reminders(tmp_path)

    def chat_fn(messages, tools):
        if tools and not any(m.get("role") == "tool" for m in messages):
            return {"message": {"role": "assistant", "content": "", "tool_calls": [
                {"function": {"name": "criar_lembrete",
                              "arguments": {"titulo": "Beber água", "hora": "20:00"}}}]}}
        return {"message": {"role": "assistant", "content": messages[-1]["content"]}}

    llm = LlmService(reminders=svc, chat_fn=chat_fn)
    reply = llm.chat("Cria para daqui uma hora")
    assert "O que queres que te lembre?" in reply
    assert svc.list_all() == []


def test_criar_devolve_frase_com_hora_real(tmp_path: Path) -> None:
    from datetime import datetime

    # O modelo inventa 21:20; a frase dita vem da tool, com a hora real.
    svc = _reminders(tmp_path)
    calls: list[object] = []
    inner = _criar_chat_fn("21:20")

    def chat_fn(messages, tools):
        calls.append(tools)
        return inner(messages, tools)

    llm = LlmService(reminders=svc, chat_fn=chat_fn, clock=lambda: datetime(2026, 12, 3, 19, 2))
    reply = llm.chat("Lembra-me de ligar à Rosa daqui a 20 minutos")
    assert reply == "Combinado, lembro-te de ligar à Rosa daqui a 20 minutos."
    assert len(calls) == 1  # sem 2.ª chamada ao modelo


def test_relativa_em_minutos_e_exacta_como_cronometro(tmp_path: Path) -> None:
    from datetime import datetime

    svc = _reminders(tmp_path)
    agora = datetime(2026, 12, 3, 19, 52, 40)
    llm = LlmService(reminders=svc, chat_fn=_criar_chat_fn("19:53"), clock=lambda: agora)
    reply = llm.chat("Lembra-me de ligar à Rosa daqui a 1 minuto")
    assert reply == "Combinado, lembro-te de ligar à Rosa daqui a 1 minuto."
    [item] = svc.list_all()
    assert item.proximo_em == "2026-12-03T19:53:40"  # exactamente 60 s


def test_relativa_em_horas_arredonda_ao_minuto_seguinte(tmp_path: Path) -> None:
    from datetime import datetime

    svc = _reminders(tmp_path)
    agora = datetime(2026, 12, 3, 17, 40, 25)
    llm = LlmService(reminders=svc, chat_fn=_criar_chat_fn("15:00"), clock=lambda: agora)
    reply = llm.chat("Lembra-me de ligar à Rosa daqui a uma hora")
    assert reply == "Combinado, lembro-te de ligar à Rosa às 18:41."
    [item] = svc.list_all()
    assert item.proximo_em == "2026-12-03T18:41:00"  # nunca antes do pedido


def test_depois_de_pergunta_proxima_frase_tem_tools(tmp_path: Path) -> None:
    # «O que queres que te lembre?» → «De beber chá.» não tem hints de lembrete.
    svc = _reminders(tmp_path)
    seen: list[object] = []

    def chat_fn(messages, tools):
        seen.append(tools)
        return {"message": {"role": "assistant", "content": "", "tool_calls": [
            {"function": {"name": "criar_lembrete",
                          "arguments": {"titulo": "Gato", "hora": "20:00"}}}]}}

    llm = LlmService(reminders=svc, chat_fn=chat_fn)
    assert llm.chat("Cria para daqui uma hora") == "O que queres que te lembre?"
    llm.chat("De beber chá.")
    assert seen[-1] is not None


def test_pergunta_respondida_sai_do_historico(tmp_path: Path) -> None:
    svc = _reminders(tmp_path)
    seen: list[list[dict]] = []
    inner = _criar_chat_fn("16:00")

    def chat_fn(messages, tools):
        seen.append(messages)
        return inner(messages, tools) if tools else {
            "message": {"role": "assistant", "content": "ok"}}

    llm = LlmService(reminders=svc, chat_fn=chat_fn)
    llm.chat("Lembra-me de ligar à Rosa.")  # → «A que horas…?»
    llm.chat("Às 16h.")  # cria
    llm.chat("Obrigado")
    assert [m["content"] for m in seen[-1][1:]] == ["Obrigado"]


def _criar_fixo(titulo: str, hora: str):
    def chat_fn(messages, tools):
        return {"message": {"role": "assistant", "content": "", "tool_calls": [
            {"function": {"name": "criar_lembrete",
                          "arguments": {"titulo": titulo, "hora": hora}}}]}}
    return chat_fn


def test_lembrete_por_voz_e_unico_por_defeito(tmp_path: Path) -> None:
    from datetime import datetime

    svc = _reminders(tmp_path)
    agora = datetime(2026, 12, 3, 19, 0)
    llm = LlmService(reminders=svc, chat_fn=_criar_fixo("Jantar", "20:00"), clock=lambda: agora)
    assert llm.chat("Lembra-me de jantar às 20h") == "Combinado, lembro-te de jantar às 20:00."
    assert svc.list_all()[0].diario is False


def test_lembrete_todos_os_dias_e_diario(tmp_path: Path) -> None:
    from datetime import datetime

    svc = _reminders(tmp_path)
    agora = datetime(2026, 12, 3, 19, 0)
    llm = LlmService(reminders=svc, chat_fn=_criar_fixo("Beber água", "15:00"), clock=lambda: agora)
    reply = llm.chat("Lembra-me de beber água todos os dias às 15h")
    assert reply == "Combinado, lembro-te de beber água todos os dias às 15:00."
    assert svc.list_all()[0].diario is True


def test_lembrete_amanha_diz_amanha(tmp_path: Path) -> None:
    from datetime import datetime

    svc = _reminders(tmp_path)
    agora = datetime(2026, 12, 3, 19, 0)  # 9:00 já passou → amanhã
    llm = LlmService(reminders=svc, chat_fn=_criar_fixo("Ir ao café", "09:00"), clock=lambda: agora)
    assert llm.chat("Lembra-me de ir ao café às 9h") == "Combinado, lembro-te de ir ao café amanhã às 09:00."


def test_amanha_com_hora_ainda_por_vir_hoje(tmp_path: Path) -> None:
    # Às 19:00, «amanhã às 20h» ficava para HOJE às 20:00.
    from datetime import datetime

    svc = _reminders(tmp_path)
    agora = datetime(2026, 12, 3, 19, 0)
    llm = LlmService(reminders=svc, chat_fn=_criar_fixo("Jantar", "20:00"), clock=lambda: agora)
    assert llm.chat("Lembra-me amanhã de jantar às 20h") == "Combinado, lembro-te de jantar amanhã às 20:00."
    assert svc.list_all()[0].proximo_em == "2026-12-04T20:00:00"


def test_depois_de_amanha(tmp_path: Path) -> None:
    from datetime import datetime

    svc = _reminders(tmp_path)
    agora = datetime(2026, 12, 3, 19, 0)
    llm = LlmService(reminders=svc, chat_fn=_criar_fixo("Jantar", "20:00"), clock=lambda: agora)
    reply = llm.chat("Lembra-me depois de amanhã de jantar às 20h")
    assert reply == "Combinado, lembro-te de jantar depois de amanhã às 20:00."
    assert svc.list_all()[0].proximo_em == "2026-12-05T20:00:00"


def test_amanha_dito_antes_da_pergunta_da_hora(tmp_path: Path) -> None:
    # «Lembra-me amanhã de ligar à Rosa» → «A que horas…?» → «Às 20h.»
    from datetime import datetime

    svc = _reminders(tmp_path)
    llm = LlmService(
        reminders=svc,
        chat_fn=_criar_chat_fn("20:00"),
        clock=lambda: datetime(2026, 12, 3, 10, 0),
    )
    assert llm.chat("Lembra-me amanhã de ligar à Rosa") == "A que horas queres que te lembre?"
    assert llm.chat("Às 20h.") == "Combinado, lembro-te de ligar à Rosa amanhã às 20:00."
    assert svc.list_all()[0].proximo_em == "2026-12-04T20:00:00"


def test_amanha_de_conversa_antiga_nao_conta(tmp_path: Path) -> None:
    # Só conta a frase anterior se o RIC tiver acabado de perguntar.
    from datetime import datetime

    svc = _reminders(tmp_path)

    def chat_fn(messages, tools):
        if "Lembra" not in messages[-1].get("content", ""):
            return {"message": {"role": "assistant", "content": "Que bom."}}
        return _criar_fixo("Regar plantas", "20:00")(messages, tools)

    llm = LlmService(reminders=svc, chat_fn=chat_fn, clock=lambda: datetime(2026, 12, 3, 10, 0))
    llm.chat("Amanhã vem a minha neta")
    llm.chat("Lembra-me de regar as plantas às 20h")
    assert svc.list_all()[0].proximo_em == "2026-12-03T20:00:00"


def test_titulo_sem_de_inicial(tmp_path: Path) -> None:
    svc = _reminders(tmp_path)

    def chat_fn(messages, tools):
        return {"message": {"role": "assistant", "content": "", "tool_calls": [
            {"function": {"name": "criar_lembrete",
                          "arguments": {"titulo": "De beber chá", "hora": "20:00"}}}]}}

    from datetime import datetime

    llm = LlmService(reminders=svc, chat_fn=chat_fn, clock=lambda: datetime(2026, 12, 3, 10, 0))
    assert llm.chat("Lembra-me de beber chá às 20h") == "Combinado, lembro-te de beber chá às 20:00."


def test_medicacao_recusada_antes_de_perguntar_hora(tmp_path: Path) -> None:
    svc = _reminders(tmp_path)
    replies = iter(["Isso só o cuidador pode marcar."])

    def chat_fn(messages, tools):
        if messages[-1]["role"] == "tool":
            return {"message": {"role": "assistant", "content": next(replies)}}
        return {"message": {"role": "assistant", "content": "", "tool_calls": [
            {"function": {"name": "criar_lembrete",
                          "arguments": {"titulo": "Tomar comprimido", "hora": "09:00"}}}]}}

    llm = LlmService(reminders=svc, chat_fn=chat_fn)
    assert "cuidador" in llm.chat("Lembra-me de tomar o comprimido")
    assert svc.list_all() == []


def test_history_keeps_last_six() -> None:
    seen: list[list[dict]] = []

    def chat_fn(messages, tools):
        seen.append(messages)
        return {"message": {"role": "assistant", "content": "ok"}}

    llm = LlmService(reminders=None, chat_fn=chat_fn)
    for i in range(5):
        llm.chat(f"msg {i}")
    assert len(seen[-1]) == 1 + 6 + 1
    assert seen[-1][1]["content"] == "msg 1"


def test_system_prompt_has_date() -> None:
    from datetime import datetime

    seen: list[str] = []

    def chat_fn(messages, tools):
        seen.append(messages[0]["content"])
        return {"message": {"role": "assistant", "content": "ok"}}

    llm = LlmService(
        reminders=None,
        chat_fn=chat_fn,
        clock=lambda: datetime(2026, 12, 2, 20, 15),
    )
    llm.chat("Que dia é hoje?")
    assert "Agora: quarta-feira, 2 de dezembro de 2026, 20:15." in seen[0]


def test_select_tools_word_boundaries() -> None:
    assert select_tools("Gosto muito de cada criança") is not None  # gosto
    assert select_tools("A criança está a brincar") is None
    assert select_tools("Tenho médico amanhã") is not None
    assert select_tools("Tenho consulta às 10") is not None
    assert select_tools("Quais são os meus comprimidos?") is not None
    assert select_tools("A minha comida preferida") is not None


def test_ollama_que_arranca_depois_ou_volta(monkeypatch: pytest.MonkeyPatch) -> None:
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


def _apagar_chat_fn(args: dict, vezes: int = 1):
    """Modelo falso: chama sempre apagar_lembrete com estes argumentos."""
    call = {"function": {"name": "apagar_lembrete", "arguments": args}}

    def chat_fn(_messages, _tools):
        return {"message": {"content": "", "tool_calls": [call] * vezes}}

    return chat_fn


@pytest.mark.parametrize(
    "conversa, resposta, ficam",
    [
        (
            ["Apaga o lembrete de ligar à Maria"],
            "Pronto, apaguei o lembrete de ligar à Maria às 18:00.",
            {"Ligar ao João 19:00", "Regar plantas 10:00", "Regar plantas 11:00", "Comprimido 09:00"},
        ),
        (["Apaga o jantar"], "Que lembrete queres apagar?", None),
        (
            ["Apaga o jantar", "O do João"],
            "Pronto, apaguei o lembrete de ligar ao João às 19:00.",
            {"Ligar à Maria 18:00", "Regar plantas 10:00", "Regar plantas 11:00", "Comprimido 09:00"},
        ),
        (
            ["Apaga regar as plantas"],
            "Tenho vários parecidos. A que horas é o que queres apagar?",
            None,
        ),
        (
            ["Apaga regar as plantas", "O das 11 horas"],
            "Pronto, apaguei o lembrete de regar plantas às 11:00.",
            {"Ligar à Maria 18:00", "Ligar ao João 19:00", "Regar plantas 10:00", "Comprimido 09:00"},
        ),
        # A hora só escolhe entre os «regar plantas»: o da Maria (18:00) não conta.
        (["Apaga regar as plantas", "O das 18 horas"], "Que lembrete queres apagar?", None),
        (
            ["Apaga o comprimido"],
            "Lembretes de medicação só o teu cuidador pode apagar.",
            None,
        ),
    ],
)
def test_apagar_segue_o_que_foi_dito_e_nao_o_modelo(
    tmp_path: Path, conversa: list[str], resposta: str, ficam: set[str] | None
) -> None:
    svc = _reminders(tmp_path)
    for titulo, hora in (
        ("Ligar à Maria", "18:00"),
        ("Ligar ao João", "19:00"),
        ("Regar plantas", "10:00"),
        ("Regar plantas", "11:00"),
    ):
        svc.create(titulo=titulo, hora=hora)
    svc.create(titulo="Comprimido", hora="09:00", tipo="tarefa", caregiver_authenticated=True)
    todos = {f"{r.titulo} {r.hora}" for r in svc.list_all()}
    errado = svc.match_dito("regar plantas das 10 horas")[0].id
    llm = LlmService(reminders=svc, chat_fn=_apagar_chat_fn({"id": errado}))
    for frase in conversa:
        reply = llm.chat(frase)
    assert reply == resposta
    assert {f"{r.titulo} {r.hora}" for r in svc.list_all()} == (ficam or todos)


def test_apagar_repetidos_iguais_tira_o_proximo(tmp_path: Path) -> None:
    svc = _reminders(tmp_path)
    primeiro, segundo = (svc.create(titulo="Beber água", hora="18:00") for _ in range(2))
    # O modelo repete a chamada: mesmo assim só sai um.
    llm = LlmService(reminders=svc, chat_fn=_apagar_chat_fn({}, vezes=2))
    assert llm.chat("Apaga o lembrete de beber água").startswith("Pronto, apaguei")
    assert [r.id for r in svc.list_all()] == [segundo.id]


def _dois_para_ligar(tmp_path: Path) -> ReminderService:
    svc = _reminders(tmp_path)
    svc.create(titulo="Ligar à Maria", hora="18:00")
    svc.create(titulo="Ligar ao João", hora="19:00")
    return svc


def test_resposta_a_que_lembrete_conta_mesmo_sem_tool(tmp_path: Path) -> None:
    """O 3b real respondia «Não encontrei…» a «O do João.» em vez de chamar a tool."""
    svc = _dois_para_ligar(tmp_path)
    respostas = iter([_apagar_chat_fn({})(None, None), {"message": {"content": "Não encontrei."}}])
    llm = LlmService(reminders=svc, chat_fn=lambda _m, _t: next(respostas))
    assert llm.chat("Apaga o jantar.") == "Que lembrete queres apagar?"
    assert llm.chat("O do João.") == "Pronto, apaguei o lembrete de ligar ao João às 19:00."
    assert [r.titulo for r in svc.list_all()] == ["Ligar à Maria"]


@pytest.mark.parametrize(
    "pedido",
    [
        "Lembra-me de ligar à Maria às 18 horas.",
        "Põe um lembrete para ligar à Maria às 18 horas.",
        "Quero marcar ligar à Maria às 18 horas.",
    ],
)
def test_pedido_novo_depois_da_pergunta_nao_apaga(tmp_path: Path, pedido: str) -> None:
    """Com a pergunta à vista, o 3b real chamava apagar em vez de criar."""
    svc = _dois_para_ligar(tmp_path)

    def chat_fn(messages, _tools):
        novo = messages[-1]["content"] == pedido
        if novo and not any("queres apagar?" in m["content"] for m in messages):
            args = {"titulo": "Ligar à Maria", "hora": "18:00"}
            return {"message": {"content": "", "tool_calls": [
                {"function": {"name": "criar_lembrete", "arguments": args}}]}}
        return _apagar_chat_fn({})(messages, _tools)

    llm = LlmService(reminders=svc, chat_fn=chat_fn)
    llm.chat("Apaga o jantar.")
    assert llm.chat(pedido).startswith("Combinado")
    assert len(svc.list_all()) == 3
