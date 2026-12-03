"""Resposta falada a um alerta («já fiz» / «adia») — palavras-chave, SEM LLM.

Conservador de propósito: só confirma com frases explícitas («já fiz»,
«já tomei», «feito»). Um «sim» solto não chega — num lembrete de medicação,
confirmar por engano é pior do que não perceber (os botões continuam lá).
"""

from __future__ import annotations

import re

_AINDA_NAO = re.compile(r"\b(?:ainda|agora)\s+não\b")
_CONFIRMAR = re.compile(
    r"\b(?:já\s+(?:fiz|tomei|bebi|comi|está|foi|tratei|fui)|(?:está\s+)?feito"
    r"|fiz|tomei|bebi)\b"
)
_ADIAR = re.compile(
    r"\b(?:adia\w*|mais\s+tarde|daqui\s+a\s+(?:pouco|bocado)|depois|espera\w*)\b"
)
_NEGACAO = re.compile(r"\bnão\b")


def interpretar_resposta(texto: str) -> str | None:
    """'confirmar', 'adiar' ou None (não percebeu — nada muda)."""
    t = (texto or "").casefold()
    if not t.strip():
        return None
    # Ordem importa: «ainda não fiz» tem «fiz»; «já tomei depois do almoço»
    # tem «depois».
    if _AINDA_NAO.search(t):
        return "adiar"
    if _CONFIRMAR.search(t) and not _NEGACAO.search(t):
        return "confirmar"
    if _ADIAR.search(t):
        return "adiar"
    return None
