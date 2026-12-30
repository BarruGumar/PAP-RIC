"""Integração — ciclo dos alertas: vigilante, lembretes e estado do RIC."""

from __future__ import annotations

import itertools
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ric.config import Settings
from ric.web.server import RicApp


@pytest.fixture()
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> RicApp:
    monkeypatch.setattr("ric.llm.service.ollama_alive", lambda *a, **k: False)
    app = RicApp(Settings(data_dir=tmp_path, wake_enabled=False))
    n = itertools.count()
    app.voice.synthesize_alert = lambda texto, *, stem="alert": Path(f"{stem}-{next(n)}.wav")
    app.eventos = []
    app.events.subscribe(app.eventos.append)
    return app


def _vencer(app: RicApp, rid: int) -> None:
    """Simula a passagem do tempo: o lembrete fica devido agora."""
    antes = (datetime.now() - timedelta(seconds=1)).isoformat(timespec="seconds")
    with app.db.connect() as conn:
        conn.execute("UPDATE lembretes SET proximo_em = ? WHERE id = ?", (antes, rid))
        conn.commit()


def _alertas(app: RicApp) -> list[dict]:
    return [e for e in app.eventos if e["type"] == "alert"]


def test_os_tres_avisos_tocam(app: RicApp) -> None:
    r = app.reminders.create(titulo="Beber água", hora="09:00", diario=False)
    for _ in range(3):
        _vencer(app, r.id)
        app._watchdog_tick()
    assert [e["reminder"]["avisos_feitos"] for e in _alertas(app)] == [1, 2, 3]


def test_diario_volta_a_tocar_no_dia_seguinte(app: RicApp) -> None:
    r = app.reminders.create(titulo="Beber água", hora="09:00", diario=True)
    for _ in range(2):
        _vencer(app, r.id)
        app._watchdog_tick()
        app.confirm_reminder(r.id)
    a, b = _alertas(app)
    assert a["play_id"] != b["play_id"]  # o browser ignora um play_id repetido


def test_responder_enquanto_a_voz_e_gerada_cala_o_aviso(app: RicApp) -> None:
    r = app.reminders.create(titulo="Beber água", hora="09:00", diario=False)
    app.voice.synthesize_alert = lambda *a, **k: app.confirm_reminder(r.id) and None
    _vencer(app, r.id)
    app._watchdog_tick()
    assert _alertas(app) == []
    assert app.events.state == "idle"


def test_sem_resposta_o_ric_volta_a_ouvir(app: RicApp) -> None:
    r = app.reminders.create(titulo="Beber água", hora="09:00", diario=False)
    for _ in range(4):
        _vencer(app, r.id)
        app._watchdog_tick()
    assert len(_alertas(app)) == 3
    expirados = [e for e in app.eventos if e["type"] == "reminder_expired"]
    assert [e["reminder"]["titulo"] for e in expirados] == ["Beber água"]
    assert app.events.state == "idle"
    app.session.on_wake()
    assert app.events.state == "listening"
