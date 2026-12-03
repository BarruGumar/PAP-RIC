"""Unit — resposta falada a um alerta (sem LLM)."""

from __future__ import annotations

import pytest

from ric.reminders.voz import interpretar_resposta


@pytest.mark.parametrize(
    "texto",
    [
        "Já fiz.",
        "Já tomei o comprimido",
        "já bebi",
        "Já está!",
        "Está feito.",
        "Feito",
        "Pronto, já tratei disso.",
        "Sim, já fiz",
        "Já tomei depois do almoço",  # «depois» não é adiar aqui
        "Já fiz logo de manhã",
    ],
)
def test_confirmar(texto: str) -> None:
    assert interpretar_resposta(texto) == "confirmar"


@pytest.mark.parametrize(
    "texto",
    [
        "Adia",
        "Adia lá isso",
        "Mais tarde.",
        "Daqui a pouco",
        "Agora não.",
        "Ainda não fiz",
        "Ainda não tomei",
        "Lembra-me depois",
        "Espera um bocadinho",
    ],
)
def test_adiar(texto: str) -> None:
    assert interpretar_resposta(texto) == "adiar"


@pytest.mark.parametrize(
    "texto",
    [
        "",
        "Sim",  # ambíguo: «sim, vou fazer» ≠ «já fiz»
        "Ok",
        "Obrigado",
        "Que horas são?",
        "Não fiz nada disso",  # negação sem pedido de adiar: não decidir
    ],
)
def test_nao_decide(texto: str) -> None:
    assert interpretar_resposta(texto) is None
