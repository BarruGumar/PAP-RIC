"""Unit tests — reminders schema A + regra 2A (crítico só com cuidador)."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ric.config import Settings
from ric.db.connection import Database
from ric.reminders.service import ReminderService, ReminderPermissionError


@pytest.fixture()
def service(tmp_path: Path) -> ReminderService:
    settings = Settings(
        data_dir=tmp_path,
        reminder_max_alerts=3,
        reminder_retry_minutes=2,
    )
    db = Database(settings.db_path)
    db.init_schema()
    return ReminderService(db, settings)


def test_create_non_critical_ok(service: ReminderService) -> None:
    item = service.create(
        titulo="Beber água",
        hora="18:00",
        tipo="tarefa",
        critico=False,
        criado_por="idoso",
        caregiver_authenticated=False,
    )
    assert item.id >= 1
    assert item.titulo == "Beber água"
    assert item.critico is False
    assert item.estado == "pendente"
    assert item.criado_por == "idoso"


def test_create_medicamento_without_caregiver_blocked(service: ReminderService) -> None:
    with pytest.raises(ReminderPermissionError):
        service.create(
            titulo="Medicamento manhã",
            hora="09:00",
            tipo="medicamento",
            critico=True,
            criado_por="idoso",
            caregiver_authenticated=False,
        )


def test_create_critico_flag_without_caregiver_blocked(service: ReminderService) -> None:
    with pytest.raises(ReminderPermissionError):
        service.create(
            titulo="Consulta importante",
            hora="10:00",
            tipo="consulta",
            critico=True,
            criado_por="idoso",
            caregiver_authenticated=False,
        )


def test_create_medicamento_with_caregiver_ok(service: ReminderService) -> None:
    item = service.create(
        titulo="Medicamento manhã",
        hora="09:00",
        tipo="medicamento",
        critico=True,
        criado_por="cuidador",
        caregiver_authenticated=True,
    )
    assert item.critico is True
    assert item.tipo == "medicamento"


def test_list_and_next(service: ReminderService) -> None:
    service.create(titulo="A", hora="08:00", tipo="tarefa")
    service.create(titulo="B", hora="20:00", tipo="tarefa")
    items = service.list_active()
    assert len(items) == 2
    nxt = service.next_pending()
    assert nxt is not None


def test_confirm_one_shot_stays_confirmed(service: ReminderService) -> None:
    soon = datetime.now() + timedelta(seconds=2)
    item = service.create_at(
        titulo="Teste",
        proximo=soon,
        tipo="tarefa",
        diario=False,
    )
    service.mark_fired(item.id)
    confirmed = service.confirm(item.id)
    assert confirmed.estado == "confirmado"


def test_confirm_daily_reschedules_tomorrow(service: ReminderService) -> None:
    agora = datetime(2026, 11, 14, 16, 35, 0)
    item = service.create(
        titulo="Beber água",
        hora="16:35",
        tipo="tarefa",
        diario=True,
        agora=agora - timedelta(minutes=5),
    )
    service.mark_fired(item.id)
    service.register_alert(item.id)
    confirmed = service.confirm(item.id, agora=agora)
    assert confirmed.estado == "pendente"
    assert confirmed.avisos_feitos == 0
    nxt = datetime.fromisoformat(confirmed.proximo_em)
    assert nxt.date() == (agora + timedelta(days=1)).date()
    assert nxt.hour == 16 and nxt.minute == 35


def test_snooze(service: ReminderService) -> None:
    item2 = service.create_at(
        titulo="Adiar",
        proximo=datetime.now() + timedelta(seconds=2),
        tipo="tarefa",
    )
    service.mark_fired(item2.id)
    snoozed = service.snooze(item2.id, minutes=10)
    assert snoozed.estado == "adiado"
    assert datetime.fromisoformat(snoozed.proximo_em) > datetime.now()


def _acoes(service: ReminderService, rid: int) -> list[str]:
    with service._db.connect() as conn:
        return [
            r["acao"]
            for r in conn.execute(
                "SELECT acao FROM confirmacoes WHERE lembrete_id = ?", (rid,)
            )
        ]


def test_due_and_expire_after_max_alerts(service: ReminderService) -> None:
    past = datetime.now() - timedelta(minutes=1)
    item = service.create_at(
        titulo="Vencido", proximo=past, tipo="tarefa", diario=False
    )
    assert service.due_alert() == item

    for _ in range(4):  # 3 avisos + a volta em que expira
        service.register_alert(item.id)
    expired = service.get(item.id)
    assert expired.estado == "expirado"
    assert expired.avisos_feitos == 3
    assert _acoes(service, item.id) == ["expirado"]


def test_delete_non_critical_ok(service: ReminderService) -> None:
    item = service.create(titulo="Beber água", hora="18:00", tipo="tarefa")
    deleted = service.delete(item.id, caregiver_authenticated=False)
    assert deleted.id == item.id
    assert service.list_all() == []


def test_delete_medicamento_without_caregiver_blocked(service: ReminderService) -> None:
    item = service.create(
        titulo="Medicamento manhã",
        hora="09:00",
        tipo="medicamento",
        caregiver_authenticated=True,
    )
    with pytest.raises(ReminderPermissionError):
        service.delete(item.id, caregiver_authenticated=False)
    assert service.get(item.id).id == item.id


def test_delete_medicamento_with_caregiver_ok(service: ReminderService) -> None:
    item = service.create(
        titulo="Medicamento manhã",
        hora="09:00",
        tipo="medicamento",
        caregiver_authenticated=True,
    )
    service.delete(item.id, caregiver_authenticated=True)
    assert service.list_all() == []


@pytest.mark.parametrize(
    "dito, esperado",
    [
        ("Apaga o lembrete de ligar ao João.", ["Ligar ao João 19:00"]),
        ("Apaga o lembrete da Maria, por favor.", ["Ligar à Maria 18:00"]),
        ("Podes apagar, se fazes favor, ligar à Maria?", ["Ligar à Maria 18:00"]),
        ("apaga regar as plantas", ["Regar plantas 09:00", "Regar plantas 11:00"]),
        ("apaga regar as plantas das 11 horas", ["Regar plantas 11:00"]),
        ("apaga regar as plantas das 9h", ["Regar plantas 09:00"]),
        ("apaga regar as plantas às onze", ["Regar plantas 11:00"]),
        ("apaga o das 6 da tarde", ["Ligar à Maria 18:00"]),
        # Nunca o parecido: nem outra pessoa, nem outra coisa à mesma hora, nem outra hora.
        ("apaga ligar ao médico", []),
        ("apaga o jantar das 18:00", []),
        ("apaga regar as plantas das 10 horas", []),
        ("apaga o das 10 horas", []),  # o Passear é às 15:10
        ("apaga o das 3 e 10", ["Passear 15:10"]),
        ("apaga o lembrete", []),
    ],
)
def test_match_dito(service: ReminderService, dito: str, esperado: list[str]) -> None:
    for titulo, hora in (
        ("Ligar à Maria", "18:00"),
        ("Ligar ao João", "19:00"),
        ("Regar plantas", "09:00"),
        ("Regar plantas", "11:00"),
        ("Passear", "15:10"),
    ):
        service.create(titulo=titulo, hora=hora)
    assert sorted(f"{r.titulo} {r.hora}" for r in service.match_dito(dito)) == esperado


def test_match_dito_ignora_os_ja_resolvidos(service: ReminderService) -> None:
    antigo = service.create(titulo="Beber água", hora="18:00", diario=False)
    service.confirm(antigo.id)
    novo = service.create(titulo="Beber água", hora="18:00")
    assert [r.id for r in service.match_dito("apaga beber água")] == [novo.id]


def test_apagar_comprimido_do_tipo_tarefa_exige_cuidador(service: ReminderService) -> None:
    r = service.create(
        titulo="Comprimido", hora="09:00", tipo="tarefa", caregiver_authenticated=True
    )
    with pytest.raises(ReminderPermissionError):
        service.delete(r.id)


def test_daily_ignored_reschedules_tomorrow(service: ReminderService) -> None:
    past = datetime.now() - timedelta(minutes=1)
    item = service.create_at(
        titulo="Beber água", proximo=past, tipo="tarefa", diario=True
    )
    for _ in range(4):
        service.register_alert(item.id)
    active = {r.id: r for r in service.list_active()}
    assert item.id in active
    again = active[item.id]
    assert again.estado == "pendente"
    assert again.avisos_feitos == 0
    nxt = datetime.fromisoformat(again.proximo_em)
    assert nxt.date() == (past + timedelta(days=1)).date()
    assert (nxt.hour, nxt.minute) == (past.hour, past.minute)
    assert _acoes(service, item.id) == ["expirado"]


@pytest.mark.parametrize(
    "titulo",
    ["Tomar comprimido", "Medicação", "Remédio da tensão", "remedio",
     "Pastilha", "Xarope", "Insulina", "Gotas nos olhos"],
)
def test_create_at_medication_title_blocked_as_tarefa(
    service: ReminderService, titulo: str
) -> None:
    with pytest.raises(ReminderPermissionError):
        service.create_at(
            titulo=titulo,
            proximo=datetime.now() + timedelta(hours=1),
            tipo="tarefa",
        )
    assert service.list_all() == []


def test_create_at_medication_title_ok_with_caregiver(
    service: ReminderService,
) -> None:
    item = service.create_at(
        titulo="Tomar comprimido",
        proximo=datetime.now() + timedelta(hours=1),
        tipo="tarefa",
        caregiver_authenticated=True,
    )
    assert item.criado_por == "cuidador"


def test_aviso_nao_desfaz_confirmacao_simultanea(
    service: ReminderService, monkeypatch: pytest.MonkeyPatch
) -> None:
    item = service.create(titulo="Beber água", hora="18:00", diario=True)
    service.register_alert(item.id)
    antes = service.get(item.id)
    service.confirm(item.id)
    with monkeypatch.context() as m:
        m.setattr(service, "get", lambda _rid: antes)  # leitura feita antes da resposta
        assert service.register_alert(item.id) is None
    assert service.get(item.id).estado == "pendente"
