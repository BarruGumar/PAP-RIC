"""Regra do CLAUDE.md: lembretes funcionam sem LLM, sem voz e sem Internet."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

PROIBIDOS = (
    "ric.llm", "ric.voice", "ric.web",
    "socket", "ssl", "http", "urllib.request", "requests", "httpx", "ollama",
)

CODIGO = """
import json, sys
antes = set(sys.modules)
import ric.reminders, ric.reminders.service, ric.reminders.voz
print(json.dumps(sorted(set(sys.modules) - antes)))
"""


def test_lembretes_nao_importam_llm_voz_nem_rede() -> None:
    # Interpretador novo: o sys.modules dos outros testes não contamina o resultado.
    raiz = Path(__file__).resolve().parents[1]
    r = subprocess.run(
        [sys.executable, "-c", CODIGO], cwd=raiz, capture_output=True, text=True, check=True
    )
    carregados = json.loads(r.stdout)
    maus = [m for m in carregados if any(m == p or m.startswith(p + ".") for p in PROIBIDOS)]
    assert maus == [], f"ric.reminders puxa módulos proibidos: {maus}"
