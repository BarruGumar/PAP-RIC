"""PostToolUse: depois de editar ric/<pacote>, corre só os testes que o importam."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

dados = json.load(sys.stdin)
caminho = dados.get("tool_input", {}).get("file_path")
if not caminho:
    sys.exit(0)

raiz = Path(os.environ.get("CLAUDE_PROJECT_DIR") or dados.get("cwd") or ".").resolve()
alvo = Path(caminho)
if not alvo.is_absolute():
    alvo = raiz / alvo
try:
    partes = alvo.resolve().relative_to(raiz).parts
except ValueError:
    sys.exit(0)

if partes[0] == "tests" and alvo.name.startswith("test_") and alvo.suffix == ".py":
    ficheiros = [alvo]
elif partes[0] == "ric" and len(partes) > 1:
    pacote = Path(partes[1]).stem  # ric/config.py -> config, ric/web/static/app.js -> web
    padrao = re.compile(rf"\bric\.{re.escape(pacote)}\b")
    ficheiros = [
        t for t in sorted((raiz / "tests").glob("test_*.py"))
        if padrao.search(t.read_text(encoding="utf-8"))
    ]
else:
    sys.exit(0)

if not ficheiros:
    sys.exit(0)

r = subprocess.run(
    [sys.executable, "-m", "pytest", "-q", "-x", "--no-header", *map(str, ficheiros)],
    cwd=raiz, capture_output=True, text=True, encoding="utf-8", errors="replace",
)
if r.returncode not in (0, 5):  # 5 = nenhum teste recolhido
    saida = (r.stdout + r.stderr).strip().splitlines()
    print("Testes falharam depois desta edição:\n" + "\n".join(saida[-40:]), file=sys.stderr)
    sys.exit(2)
