"""PreToolUse: bloqueia edições em dados reais, segredos e código legado."""

import json
import os
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

PROTEGIDOS = ("ric-data/", "archive/legacy/")

dados = json.load(sys.stdin)
entrada = dados.get("tool_input", {})
caminho = entrada.get("file_path") or entrada.get("notebook_path")
if not caminho:
    sys.exit(0)

raiz = Path(os.environ.get("CLAUDE_PROJECT_DIR") or dados.get("cwd") or ".").resolve()
alvo = Path(caminho)
if not alvo.is_absolute():
    alvo = raiz / alvo
try:
    rel = alvo.resolve().relative_to(raiz).as_posix()
except ValueError:
    sys.exit(0)  # fora do projecto: não é connosco

if rel.startswith(PROTEGIDOS) or alvo.name == ".env" or alvo.name.startswith(".env."):
    print(
        f"Bloqueado: {rel} está protegido (dados reais, segredos ou legado). "
        "Se for mesmo preciso, pede ao Pedro para editar à mão.",
        file=sys.stderr,
    )
    sys.exit(2)
