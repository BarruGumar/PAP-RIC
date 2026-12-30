"""System prompt e tools P1 (fatia LLM mínima)."""

from __future__ import annotations

import re

SYSTEM_PROMPT = """
És o Ric, companheiro digital local. Fala sempre em português de Portugal (usa «tu», nunca «você»).
Responde APENAS ao que a pessoa disse, em 1 frase (máx. 2), fácil de ouvir em voz alta.
Se a frase for confusa, incompleta ou sem sentido, pede educadamente para repetir — não inventes um tema.
Não diagnostiques nem receites medicamentos.
Lembretes:
- Para VER lembretes usa listar_lembretes ou proximo_lembrete (só activos: pendente/adiado/disparado).
- Nunca escrevas o nome das ferramentas na resposta (ex.: listar_lembretes).
- Para CRIAR um lembrete não-médico (água, passeio, tarefa, consulta) usa sempre criar_lembrete com título e hora em HH:MM.
- Para APAGAR um lembrete autorizado (não médico / não crítico) usa apagar_lembrete (id ou título).
- Só confirma criar/apagar DEPOIS de a ferramenta devolver sucesso.
- Se faltar a hora ao criar, pergunta a hora (HH:MM) — não inventes.
- Se houver vários com o mesmo título ao apagar, pergunta qual (hora/id).
- Medicação / comprimidos / lembretes críticos: NÃO uses criar_lembrete nem apagar_lembrete; diz que só o cuidador pode gerir esses.
Gostos:
- Se a pessoa disser que gosta de algo (música, histórias, comida, …) usa guardar_gosto.
- Para lembrar o que já gostou, usa listar_gostos.
""".strip()

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "listar_lembretes",
            "description": "Lista os lembretes activos (título, hora, tipo).",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "proximo_lembrete",
            "description": "Devolve o próximo lembrete pendente.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "criar_lembrete",
            "description": (
                "Cria um lembrete NÃO médico (tarefa, consulta ou outro). "
                "Proibido para medicamento/medicação. Requer título e hora HH:MM."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "titulo": {
                        "type": "string",
                        "description": "O que lembrar (ex.: Beber água).",
                    },
                    "hora": {
                        "type": "string",
                        "description": "Hora no formato HH:MM (24h).",
                    },
                    "tipo": {
                        "type": "string",
                        "enum": ["tarefa", "consulta", "outro"],
                        "description": "Categoria. Default: tarefa.",
                    },
                },
                "required": ["titulo", "hora"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "apagar_lembrete",
            "description": (
                "Apaga um lembrete NÃO médico e NÃO crítico. "
                "Indica id e/ou titulo. Proibido para medicamento/crítico."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {
                        "type": "integer",
                        "description": "ID do lembrete (preferível se conhecido).",
                    },
                    "titulo": {
                        "type": "string",
                        "description": "Título ou parte do título (ex.: beber água).",
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "guardar_gosto",
            "description": (
                "Guarda uma preferência/gosto da pessoa "
                "(música, história, comida ou outro)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {
                        "type": "string",
                        "enum": ["musica", "historia", "comida", "outro"],
                        "description": "Tipo de gosto. Default: outro.",
                    },
                    "valor": {
                        "type": "string",
                        "description": "O que a pessoa gosta (ex.: fado, histórias de mar).",
                    },
                },
                "required": ["valor"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "listar_gostos",
            "description": "Lista gostos guardados (opcionalmente por categoria).",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {
                        "type": "string",
                        "enum": ["musica", "historia", "comida", "outro"],
                        "description": "Filtrar por categoria (opcional).",
                    },
                },
            },
        },
    },
]

FALLBACK_REPLY = (
    "Desculpa, neste momento não consigo conversar bem. "
    "Os teus lembretes continuam activos."
)

# Só anexar tools Ollama quando a pergunta parecer sobre lembretes/gostos —
# no CPU, tools em *todas* as mensagens tornam o 1.º turno muito lento.
_REMINDER_HINTS = (
    "lembrete",
    "lembretes",
    "próximo",
    "proximo",
    "medicamento",
    "comprimido",
    "remédio",
    "remedio",
    "agenda",
    "hora de",
    "que horas",
    "cria",
    "criar",
    "marca",
    "marcar",
    "lembrar",
    "lembra",
    "avisa",
    "avisar",
    "apaga",
    "apagar",
    "remove",
    "remover",
    "cancela",
    "cancelar",
    "médico",
    "medico",
    "consulta",
    "amanhã",
    "amanha",
    "às",
)

_GOSTO_HINTS = (
    "gosto",
    "gostos",
    "gosta",
    "gostar",
    r"prefer\w*",
    r"favorit\w*",
    r"ador(?:o|a|ar|amos)",  # «Adoro fado» → guardar_gosto (antes respondia com texto cru)
)

_REMINDER_TOOL_NAMES = frozenset(
    {
        "listar_lembretes",
        "proximo_lembrete",
        "criar_lembrete",
        "apagar_lembrete",
    }
)
_GOSTO_TOOL_NAMES = frozenset({"guardar_gosto", "listar_gostos"})


def _hint_re(hints: tuple[str, ...]) -> re.Pattern[str]:
    # Palavra inteira (+ plural): "cria" não apanha "criança".
    return re.compile(r"\b(?:" + "|".join(hints) + r")s?\b")


_REMINDER_RE = _hint_re(_REMINDER_HINTS)
_GOSTO_RE = _hint_re(_GOSTO_HINTS)


def _tool_fn_name(tool: dict) -> str:
    return str((tool.get("function") or {}).get("name") or "")


def select_tools(text: str) -> list | None:
    """Subconjunto de TOOLS para o texto (None = sem tools)."""
    t = (text or "").casefold()
    if not t:
        return None
    want_rem = _REMINDER_RE.search(t) is not None
    want_gos = _GOSTO_RE.search(t) is not None
    if not want_rem and not want_gos:
        return None
    names: set[str] = set()
    if want_rem:
        names |= _REMINDER_TOOL_NAMES
    if want_gos:
        names |= _GOSTO_TOOL_NAMES
    return [tool for tool in TOOLS if _tool_fn_name(tool) in names]


def needs_tools(text: str) -> bool:
    return select_tools(text) is not None


def needs_reminder_tools(text: str) -> bool:
    """Compat: True se alguma tool for anexada."""
    return needs_tools(text)
