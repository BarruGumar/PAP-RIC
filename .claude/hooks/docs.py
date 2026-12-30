"""Stop: avisa (sem bloquear) se código de ric/ mudou e a ficha em docs/codigo/ não."""

import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

# pacote ou módulo de ric/ -> prefixo da ficha em docs/codigo/
FICHAS = {
    "cli": "ric_cli", "__main__": "ric_cli", "config": "ric_config",
    "db": "ric_db", "llm": "ric_llm", "reminders": "ric_reminders",
    "core": "ric_core_events", "web": "ric_web", "voice": "ric_voice",
}

json.load(sys.stdin)
raiz = os.environ.get("CLAUDE_PROJECT_DIR") or "."
r = subprocess.run(
    ["git", "status", "--porcelain", "-uall"],
    cwd=raiz, capture_output=True, text=True, encoding="utf-8",
)
if r.returncode != 0:
    sys.exit(0)

mudados = [linha[3:].split(" -> ")[-1].strip('"') for linha in r.stdout.splitlines()]
docs = [m for m in mudados if m.startswith("docs/codigo/")]

em_falta = set()
for m in mudados:
    partes = m.split("/")
    if partes[0] != "ric" or len(partes) < 2:
        continue
    ficha = FICHAS.get(partes[1].removesuffix(".py"))
    if ficha and not any(d.startswith(f"docs/codigo/{ficha}") for d in docs):
        em_falta.add(ficha)

if em_falta:
    lista = ", ".join(f"docs/codigo/{f}.md" for f in sorted(em_falta))
    print(json.dumps({
        "systemMessage": f"Código de ric/ mudou sem actualizar {lista} "
                         "(e ver se CONTEXTO-PAP.md também precisa)."
    }, ensure_ascii=False))
