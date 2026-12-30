"""Serviço LLM: chat Ollama + tools P1 (ler/criar lembretes não médicos)."""

from __future__ import annotations

import json
import re
from collections import deque
from datetime import datetime, timedelta
from datetime import time as dtime
from typing import Any, Callable

from ric.llm.client import OllamaError, ollama_alive, ollama_chat
from ric.db.gostos import GostosStore
from ric.llm.prompt import (
    FALLBACK_REPLY,
    SYSTEM_PROMPT,
    TOOLS,
    select_tools,
)
from ric.reminders.models import Reminder
from ric.reminders.service import ReminderPermissionError, ReminderService, palavras, parece_medicacao

ChatFn = Callable[[list[dict[str, Any]], list[dict[str, Any]] | None], dict[str, Any]]
RemindersChangedFn = Callable[[dict[str, Any]], None]

_ALLOWED_CREATE_TIPOS = frozenset({"tarefa", "consulta", "outro"})
_TOOL_NAMES = frozenset(
    str(t.get("function", {}).get("name") or "").casefold()
    for t in TOOLS
    if t.get("function", {}).get("name")
)
_SAFE_REPEAT = "Não percebi bem. Podes repetir?"
_PERGUNTA_O_QUE = "O que queres que te lembre?"
_PERGUNTA_HORA = "A que horas queres que te lembre?"
_PERGUNTA_APAGAR_QUAL = "Que lembrete queres apagar?"
_PERGUNTA_APAGAR_HORA = "Tenho vários parecidos. A que horas é o que queres apagar?"
_PERGUNTAS_APAGAR = frozenset({_PERGUNTA_APAGAR_QUAL, _PERGUNTA_APAGAR_HORA})
_PERGUNTAS = frozenset({_PERGUNTA_O_QUE, _PERGUNTA_HORA}) | _PERGUNTAS_APAGAR
_PEDIDO_NOVO_RE = re.compile(r"\b(?:(?:re)?lembrar?|criar?|marcar?|adicionar?|põe|poe|pôr|novo)\b")
HISTORY_MAX_MESSAGES = 6
HISTORY_IDLE_SECONDS = 120.0

_DIAS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
         "sexta-feira", "sábado", "domingo")
_MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
          "agosto", "setembro", "outubro", "novembro", "dezembro")


def format_agora(agora: datetime) -> str:
    """Ex.: 'Agora: quarta-feira, 2 de dezembro de 2026, 20:15.' (sem locale)."""
    return (
        f"Agora: {_DIAS[agora.weekday()]}, {agora.day} de "
        f"{_MESES[agora.month - 1]} de {agora.year}, {agora:%H:%M}."
    )


_NUMEROS_HORA = (
    "uma|duas|três|tres|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|"
    "treze|catorze|quinze|dezasseis|dezassete|dezoito|dezanove|vinte"
)
_HORA_RE = re.compile(
    r"\b\d{1,2}\s*[:.h]\s*\d{0,2}(?!\d)"  # 18:30, 18.30, 16h, 9h30
    r"|\b\d{1,2}\s*horas?\b"  # 9 horas
    r"|(?:\bàs|\bas|\bpelas|\bà)\s+\d{1,2}\b"  # às 9, as 16
    rf"|(?:\bàs|\bpelas|\bà)\s+(?:{_NUMEROS_HORA})\b"  # às quatro, à uma
    r"|\bmei[oa][\s-](?:dia|noite)\b"  # meio-dia, meia noite
)


_NUM_PALAVRA = {
    "um": 1, "uma": 1, "dois": 2, "duas": 2, "três": 3, "tres": 3, "quatro": 4,
    "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10,
    "quinze": 15, "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50,
}
_RELATIVA_RE = re.compile(
    r"\b(?:daqui(?:\s+a)?|dentro\s+de|em)\s+"
    rf"(meia|\d{{1,3}}|{'|'.join(_NUM_PALAVRA)})\s+"
    r"(horas?|h|minutos?|min)\b"
    r"(\s+e\s+meia)?"
)


def _hora_relativa(texto: str) -> timedelta | None:
    """'daqui a uma hora' → 1 h; 'daqui a 20 minutos' → 20 min (máx. 24 h)."""
    m = _RELATIVA_RE.search((texto or "").casefold())
    if not m:
        return None
    qtd, unidade, e_meia = m.groups()
    if qtd == "meia":
        delta = timedelta(minutes=30) if unidade.startswith("h") else None
    else:
        n = int(qtd) if qtd.isdigit() else _NUM_PALAVRA[qtd]
        delta = timedelta(hours=n) if unidade.startswith("h") else timedelta(minutes=n)
    if delta is not None and e_meia and unidade.startswith("h"):
        delta += timedelta(minutes=30)
    if delta is None or not timedelta(minutes=1) <= delta <= timedelta(hours=24):
        return None
    return delta


def _menciona_hora(texto: str) -> bool:
    """A pessoa disse uma hora? (para o modelo não inventar uma)."""
    return _HORA_RE.search((texto or "").casefold()) is not None


def _log(msg: str) -> None:
    print(f"[RIC] {msg}", flush=True)


def sanitize_assistant_reply(text: str) -> str:
    """Evita mostrar nomes crus de tools (ex.: LISTAR_LEMBRETES) no ecrã/voz."""
    raw = (text or "").strip()
    if not raw:
        return _SAFE_REPEAT
    lowered = raw.casefold()
    # Chamada escrita em texto com nome trocado («Guarda_gosto("…")»): nunca dizer.
    if re.search(r"\b[a-z]+_[a-z_]+\s*\(", lowered):
        return _SAFE_REPEAT
    for name in _TOOL_NAMES:
        if not name:
            continue
        if re.search(rf"(?<![\w]){re.escape(name)}(?![\w])", lowered):
            return _SAFE_REPEAT
        spaced = name.replace("_", " ")
        if spaced and re.search(rf"(?<![\w]){re.escape(spaced)}(?![\w])", lowered):
            return _SAFE_REPEAT
    return raw


class LlmUnavailableError(RuntimeError):
    """Ollama / modelo indisponível."""


class LlmService:
    def __init__(
        self,
        *,
        reminders: ReminderService | None,
        gostos: GostosStore | None = None,
        base_url: str = "http://127.0.0.1:11434",
        model: str = "qwen2.5:3b",
        timeout: float = 90.0,
        chat_fn: ChatFn | None = None,
        auto_probe: bool = True,
        max_tool_rounds: int = 3,
        on_reminders_changed: RemindersChangedFn | None = None,
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self.reminders = reminders
        self.gostos = gostos
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.max_tool_rounds = max_tool_rounds
        self.on_reminders_changed = on_reminders_changed
        self._chat_fn = chat_fn
        self._clock = clock
        # Histórico curto (só user/assistant), limpo após inactividade.
        self._history: deque[dict[str, str]] = deque(maxlen=HISTORY_MAX_MESSAGES)
        self._last_turn: datetime | None = None
        self._turn_text = ""
        self._apagou = False
        self._a_perguntar = False
        # None = ainda não respondeu: testar outra vez no próximo pedido.
        self._probed_ok: bool | None = None
        if chat_fn is not None:
            self._probed_ok = True
        elif auto_probe:
            self._probed_ok = ollama_alive(base_url) or None
        else:
            self._probed_ok = False

    @property
    def available(self) -> bool:
        if self._chat_fn is not None:
            return True
        if self._probed_ok is None:
            self._probed_ok = ollama_alive(self.base_url, timeout=1.0) or None
        return self._probed_ok is True

    def status(self) -> dict[str, Any]:
        return {
            "available": self.available,
            "model": self.model,
            "base_url": self.base_url,
            "timeout": self.timeout,
            "engine": "mock" if self._chat_fn is not None else "ollama",
        }

    def warm_up(self) -> None:
        """Aquecer o modelo (evita 1.º turno de ~50s no CPU)."""
        if self._chat_fn is not None or not self.available:
            return
        try:
            ollama_chat(
                base_url=self.base_url,
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": "diz só ok"},
                ],
                tools=None,
                timeout=self.timeout,
            )
            self._probed_ok = True
            _log(f"LLM aquecido ({self.model})")
        except Exception as exc:  # noqa: BLE001
            _log(f"LLM warm-up falhou: {exc}")
            self._probed_ok = None

    def chat(self, user_text: str) -> str:
        text = (user_text or "").strip()
        if not text:
            return "Não percebi. Podes repetir?"
        if not self.available:
            _log("LLM indisponível — a usar fallback")
            return FALLBACK_REPLY

        agora = self._clock()
        if (
            self._last_turn is not None
            and (agora - self._last_turn).total_seconds() > HISTORY_IDLE_SECONDS
        ):
            self._history.clear()
            self._a_perguntar = False
        self._last_turn = agora

        tools = select_tools(text)
        if tools is None and self._a_perguntar:
            # Resposta a «O que…?» / «A que horas…?» («De beber chá.») sem hints.
            tools = select_tools("lembrete")
        self._a_perguntar = False
        if _PEDIDO_NOVO_RE.search(text.casefold()):
            # «Lembra-me de…» não responde a «Que lembrete queres apagar?»; com a
            # pergunta à vista, o 3b chamava apagar em vez de criar.
            self._tirar_perguntas(_PERGUNTAS_APAGAR)
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": f"{SYSTEM_PROMPT}\n\n{format_agora(agora)}"},
            *self._history,
            {"role": "user", "content": text},
        ]
        self._turn_text = text
        self._apagou = False
        tool_ok = False
        retried = False
        rounds = 0
        try:
            while rounds < self.max_tool_rounds:
                rounds += 1
                raw = self._call_chat(messages, tools)
                message = raw.get("message") or {}
                tool_calls = message.get("tool_calls") or []
                content = (message.get("content") or "").strip()
                if not tool_calls and tools:
                    parsed = _text_tool_call(content, tools)
                    if parsed is not None:
                        _log(f"tool call em texto convertida: {_tool_name(parsed)}")
                        tool_calls = [parsed]
                        message = {"role": "assistant", "content": "", "tool_calls": tool_calls}
                    elif self._pergunta_pendente() in _PERGUNTAS_APAGAR and self._lembretes_ditos():
                        # «O do João.»: respondeu à pergunta, mas o 3b não chamou a tool.
                        tool_calls = [{"function": {"name": "apagar_lembrete", "arguments": {}}}]
                        message = {"role": "assistant", "content": "", "tool_calls": tool_calls}
                dizer = None
                if tool_calls and tools:
                    messages.append(message)
                    for call in tool_calls:
                        result = self._run_tool(call)
                        tool_ok = tool_ok or '"erro"' not in result
                        dizer = _campo_dizer(result) or dizer
                        if dizer and dizer.endswith("?"):
                            self._a_perguntar = True
                        messages.append(
                            {
                                "role": "tool",
                                "name": _tool_name(call),
                                "content": result,
                            }
                        )
                    if dizer is None:
                        continue
                if dizer or content:
                    # Frase pronta da tool (confirmação/pergunta) é dita tal e qual:
                    # o 3b reescrevia-a com a hora errada ou baralhava a pergunta.
                    reply = dizer or sanitize_assistant_reply(content)
                    # Turnos com tool bem-sucedida ficam fora do histórico: só com
                    # o texto, o modelo imitava «foi criado» sem chamar a tool.
                    # Turnos falhados com pergunta («A que horas?») ficam, para dar
                    # contexto; recusas fixas não (o 3b passava a imitá-las).
                    if not tool_ok and not (dizer and not dizer.endswith("?")):
                        self._history.append({"role": "user", "content": text})
                        self._history.append({"role": "assistant", "content": reply})
                    elif tool_ok:
                        # Pergunta(s) respondida(s): tirar do histórico, senão o
                        # 3b repetia «A que horas…?» no pedido seguinte.
                        self._tirar_perguntas(_PERGUNTAS)
                    return reply
                if not retried:
                    # O 3b às vezes devolve 1 token vazio; uma 2.ª tentativa resolve.
                    retried = True
                    rounds -= 1
                    _log("LLM resposta vazia — a repetir")
                    continue
                break
        except LlmUnavailableError as exc:
            _log(f"LLM unavailable: {exc}")
            self._probed_ok = None
            return FALLBACK_REPLY
        except OllamaError as exc:
            # Timeout / rede: re-probe na próxima vez (não silenciar para sempre)
            _log(f"LLM OllamaError: {exc}")
            self._probed_ok = None
            return FALLBACK_REPLY
        except Exception as exc:  # noqa: BLE001
            _log(f"LLM erro inesperado: {exc}")
            return FALLBACK_REPLY
        _log("LLM sem conteúdo útil — fallback")
        return FALLBACK_REPLY

    def _pergunta_pendente(self) -> str | None:
        """A última coisa que o RIC disse, se foi uma das perguntas fixas."""
        ultima = self._history[-1]["content"] if self._history else None
        return ultima if ultima in _PERGUNTAS else None

    def _tirar_perguntas(self, perguntas: frozenset[str]) -> None:
        while self._pergunta_pendente() in perguntas:
            self._history.pop()
            self._history.pop()

    def _lembretes_ditos(self) -> list[Reminder]:
        """Lembretes que a pessoa nomeou agora, para apagar."""
        dito = self._turn_text
        if self._pergunta_pendente() == _PERGUNTA_APAGAR_HORA:
            # «O das 11 horas» só faz sentido com o título dito antes.
            dito = f"{self._history[-2]['content']} {dito}"
        return self.reminders.match_dito(dito)

    def _call_chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None,
    ) -> dict[str, Any]:
        if self._chat_fn is not None:
            return self._chat_fn(messages, tools)
        return ollama_chat(
            base_url=self.base_url,
            model=self.model,
            messages=messages,
            tools=tools,
            timeout=self.timeout,
        )

    def _run_tool(self, call: dict[str, Any]) -> str:
        name = _tool_name(call)
        args = _tool_args(call)
        if name == "listar_lembretes":
            return self._tool_listar()
        if name == "proximo_lembrete":
            return self._tool_proximo()
        if name == "criar_lembrete":
            return self._tool_criar(args)
        if name == "apagar_lembrete":
            return self._tool_apagar()
        if name == "guardar_gosto":
            return self._tool_guardar_gosto(args)
        if name == "listar_gostos":
            return self._tool_listar_gostos(args)
        return json.dumps({"erro": f"Ferramenta desconhecida: {name}"}, ensure_ascii=False)

    def _tool_listar(self) -> str:
        if self.reminders is None:
            return json.dumps({"lembretes": []}, ensure_ascii=False)
        items = [
            {
                "id": r.id,
                "titulo": r.titulo,
                "hora": r.hora,
                "proximo_em": r.proximo_em,
                "tipo": r.tipo,
                "estado": r.estado,
            }
            for r in self.reminders.list_active()
        ]
        return json.dumps({"lembretes": items}, ensure_ascii=False)

    def _tool_proximo(self) -> str:
        if self.reminders is None:
            return json.dumps({"proximo": None}, ensure_ascii=False)
        nxt = self.reminders.next_pending()
        if nxt is None:
            return json.dumps({"proximo": None}, ensure_ascii=False)
        return json.dumps(
            {
                "proximo": {
                    "id": nxt.id,
                    "titulo": nxt.titulo,
                    "hora": nxt.hora,
                    "tipo": nxt.tipo,
                }
            },
            ensure_ascii=False,
        )

    def _tool_criar(self, args: dict[str, Any]) -> str:
        if self.reminders is None:
            return json.dumps(
                {"erro": "Serviço de lembretes indisponível."},
                ensure_ascii=False,
            )
        # «De beber chá» → «beber chá» (senão: «lembro-te de de beber chá»).
        titulo = re.sub(
            r"^(?:de|do|da|para)\s+", "", str(args.get("titulo") or "").strip(),
            flags=re.IGNORECASE,
        )
        hora = _normalize_hora(str(args.get("hora") or ""))
        tipo = str(args.get("tipo") or "tarefa").strip().lower() or "tarefa"
        # Medicação primeiro: não faz sentido perguntar a hora e depois recusar.
        if (
            tipo == "medicamento"
            or tipo not in _ALLOWED_CREATE_TIPOS
            or parece_medicacao(titulo)
        ):
            return json.dumps(
                {
                    "erro": "Medicação e lembretes críticos só o cuidador pode criar.",
                    # Recusa de segurança: sempre a mesma frase, sem depender do 3b.
                    "dizer": "Lembretes de medicação só o teu cuidador pode marcar.",
                },
                ensure_ascii=False,
            )
        # O título tem de vir do que a pessoa disse (nesta frase ou na anterior);
        # sem isto o 3b inventava «Beber água» (exemplo da descrição da tool).
        anteriores = [m["content"] for m in self._history if m["role"] == "user"]
        dito = " ".join([self._turn_text, *anteriores[-1:]])
        if not titulo or not palavras(titulo) & palavras(dito):
            return json.dumps(
                {"erro": "Falta o que lembrar.", "dizer": _PERGUNTA_O_QUE},
                ensure_ascii=False,
            )
        # «daqui a uma hora»: hora calculada pelo relógio (o 3b erra contas)
        # e lembrete único — não faz sentido repetir todos os dias.
        relativa = _hora_relativa(self._turn_text)
        if relativa is None and not (hora and _menciona_hora(self._turn_text)):
            return json.dumps(
                {"erro": "Falta a hora.", "dizer": _PERGUNTA_HORA},
                ensure_ascii=False,
            )
        try:
            if relativa is not None:
                item = self.reminders.create_at(
                    titulo=titulo,
                    proximo=_proximo_relativo(self._clock(), relativa),
                    tipo=tipo,
                    diario=False,
                    criado_por="voz",
                    caregiver_authenticated=False,
                )
            else:
                # Por voz é único, salvo se a pessoa pedir «todos os dias».
                diario = _DIARIO_RE.search(self._turn_text.casefold()) is not None
                # «amanhã» dito agora, ou na frase antes de «A que horas…?».
                texto_dia = " ".join(
                    [self._turn_text, *(anteriores[-1:] if self._pergunta_pendente() else [])]
                )
                dias = _dias_a_frente(texto_dia)
                agora = self._clock()
                if dias:
                    h, m = (int(x) for x in hora.split(":"))
                    dia = (agora + timedelta(days=dias)).date()
                    item = self.reminders.create_at(
                        titulo=titulo,
                        proximo=datetime.combine(dia, dtime(h, m)),
                        tipo=tipo,
                        diario=diario,
                        criado_por="voz",
                        caregiver_authenticated=False,
                        hora=hora,
                    )
                else:
                    item = self.reminders.create(
                        titulo=titulo,
                        hora=hora,
                        tipo=tipo,
                        critico=False,
                        diario=diario,
                        criado_por="voz",
                        caregiver_authenticated=False,
                        agora=agora,
                    )
        except ReminderPermissionError as exc:
            return json.dumps({"erro": str(exc)}, ensure_ascii=False)
        except ValueError as exc:
            return json.dumps({"erro": str(exc)}, ensure_ascii=False)
        payload = {
            "ok": True,
            "lembrete": {
                "id": item.id,
                "titulo": item.titulo,
                "hora": item.hora,
                "tipo": item.tipo,
                "proximo_em": item.proximo_em,
            },
            # O 3b repetia a hora que inventou; com a frase pronta copia esta.
            "dizer": _frase_criado(item, self._clock(), relativa),
        }
        if self.on_reminders_changed is not None:
            try:
                self.on_reminders_changed(item.to_dict())
            except Exception as exc:  # noqa: BLE001
                _log(f"on_reminders_changed falhou: {exc}")
        _log(f"lembrete criado via voz: #{item.id}")
        return json.dumps(payload, ensure_ascii=False)

    def _tool_apagar(self) -> str:
        """Apaga o lembrete que a pessoa nomeou.

        Os argumentos do modelo não contam: o 3b às vezes dá o id de outro.
        """
        if self.reminders is None:
            return json.dumps(
                {"erro": "Serviço de lembretes indisponível."},
                ensure_ascii=False,
            )
        if self._apagou:
            return json.dumps({"erro": "Já apagaste um neste pedido."}, ensure_ascii=False)
        matches = self._lembretes_ditos()
        if not matches:
            return json.dumps(
                {"erro": "Falta saber qual.", "dizer": _PERGUNTA_APAGAR_QUAL},
                ensure_ascii=False,
            )
        # Iguais no título e na hora: a pergunta não os distinguia, sai o próximo.
        if len({(r.titulo.casefold(), r.hora) for r in matches}) > 1:
            return json.dumps(
                {"erro": "Há vários parecidos.", "dizer": _PERGUNTA_APAGAR_HORA},
                ensure_ascii=False,
            )
        try:
            item = self.reminders.delete(matches[0].id, caregiver_authenticated=False)
        except ReminderPermissionError as exc:
            return json.dumps(
                {
                    "erro": str(exc),
                    "dizer": "Lembretes de medicação só o teu cuidador pode apagar.",
                },
                ensure_ascii=False,
            )
        except LookupError as exc:
            return json.dumps({"erro": str(exc)}, ensure_ascii=False)

        self._apagou = True
        if self.on_reminders_changed is not None:
            try:
                self.on_reminders_changed(item.to_dict())
            except Exception as exc:  # noqa: BLE001
                _log(f"on_reminders_changed falhou: {exc}")
        _log(f"lembrete apagado via voz: #{item.id}")
        return json.dumps(
            {
                "ok": True,
                "dizer": f"Pronto, apaguei o lembrete de {_titulo_na_frase(item.titulo)} às {item.hora}.",
            },
            ensure_ascii=False,
        )

    def _tool_guardar_gosto(self, args: dict[str, Any]) -> str:
        if self.gostos is None:
            return json.dumps(
                {"erro": "Serviço de gostos indisponível."},
                ensure_ascii=False,
            )
        valor = str(args.get("valor") or "").strip()
        if not valor:
            return json.dumps({"erro": "Falta o valor do gosto."}, ensure_ascii=False)
        categoria = str(args.get("categoria") or "outro")
        try:
            g = self.gostos.add(categoria=categoria, valor=valor)
        except ValueError as exc:
            return json.dumps({"erro": str(exc)}, ensure_ascii=False)
        _log(f"gosto guardado: #{g.id}")
        return json.dumps(
            {
                "ok": True,
                "gosto": {
                    "id": g.id,
                    "categoria": g.categoria,
                    "valor": g.valor,
                },
                # Frase fixa: aqui o 3b dizia «você» quase sempre.
                "dizer": f"Que bom! Vou lembrar-me que gostas de {g.valor}.",
            },
            ensure_ascii=False,
        )

    def _tool_listar_gostos(self, args: dict[str, Any]) -> str:
        if self.gostos is None:
            return json.dumps({"gostos": []}, ensure_ascii=False)
        cat = args.get("categoria")
        items = self.gostos.listar(str(cat) if cat else None)
        return json.dumps(
            {
                "gostos": [
                    {"id": g.id, "categoria": g.categoria, "valor": g.valor}
                    for g in items
                ]
            },
            ensure_ascii=False,
        )


_DIARIO_RE = re.compile(
    r"\btodos\s+os\s+dias\b|\bdiariamente\b|\bcada\s+dia\b"
    r"|\btodas\s+as\s+(?:manhãs|tardes|noites)\b"
)


def _dias_a_frente(texto: str) -> int:
    """'depois de amanhã' → 2; 'amanhã' → 1; senão 0."""
    t = (texto or "").casefold()
    if re.search(r"\bdepois\s+de\s+amanh[ãa]\b", t):
        return 2
    return 1 if re.search(r"\bamanh[ãa]\b", t) else 0


def _proximo_relativo(agora: datetime, delta: timedelta) -> datetime:
    """Minutos = exacto (cronómetro); horas = arredonda ao minuto seguinte."""
    alvo = (agora + delta).replace(microsecond=0)
    if delta < timedelta(hours=1) or alvo.second == 0:
        return alvo
    return alvo.replace(second=0) + timedelta(minutes=1)


def _titulo_na_frase(titulo: str) -> str:
    return f"{titulo[:1].lower()}{titulo[1:]}"


def _frase_criado(item: Any, agora: datetime, relativa: timedelta | None = None) -> str:
    """«Combinado, lembro-te de jantar [todos os dias|amanhã] às 20:00.»"""
    titulo = _titulo_na_frase(item.titulo)
    if relativa is not None and relativa < timedelta(hours=1):
        # Exacto ao segundo: «às 19:53» enganava (tocava às 19:53:40).
        n = int(relativa.total_seconds() // 60)
        return f"Combinado, lembro-te de {titulo} daqui a {n} minuto{'s' if n != 1 else ''}."
    dias = (datetime.fromisoformat(item.proximo_em).date() - agora.date()).days
    if item.diario:
        quando = " todos os dias"
    elif dias == 1:
        quando = " amanhã"
    elif dias == 2:
        quando = " depois de amanhã"
    else:
        quando = ""
    return f"Combinado, lembro-te de {titulo}{quando} às {item.hora}."


def _campo_dizer(result: str) -> str | None:
    try:
        data = json.loads(result)
    except json.JSONDecodeError:
        return None
    dizer = data.get("dizer") if isinstance(data, dict) else None
    return str(dizer) if dizer else None


def _tool_name(call: dict[str, Any]) -> str:
    fn = call.get("function") or {}
    return str(fn.get("name") or call.get("name") or "")


def _tool_args(call: dict[str, Any]) -> dict[str, Any]:
    fn = call.get("function") or {}
    raw = fn.get("arguments", call.get("arguments", {}))
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            data = json.loads(raw)
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


_TEXT_CALL_RE = re.compile(
    r"([^\W\d]+(?:[_ ][^\W\d]+)?)\s*[.:]?\s*\(?\s*(\{.*\})?\s*\)?", re.DOTALL
)


def _text_tool_call(content: str, tools: list[dict[str, Any]]) -> dict[str, Any] | None:
    """'Guardar_gosto({"valor": "fado"})' / 'Guardar gosto. {…}' → tool call.

    Só para tools oferecidas; com espaço no nome exige JSON (senão é frase normal).
    """
    m = _TEXT_CALL_RE.fullmatch(content.strip())
    if not m:
        return None
    if " " in m.group(1) and not m.group(2):
        return None
    name = m.group(1).casefold().replace(" ", "_")
    offered = {str((t.get("function") or {}).get("name") or "") for t in tools}
    if name not in offered:
        return None
    try:
        args = json.loads(m.group(2)) if m.group(2) else {}
    except json.JSONDecodeError:
        return None
    if not isinstance(args, dict):
        return None
    return {"function": {"name": name, "arguments": args}}


def _normalize_hora(raw: str) -> str | None:
    """Aceita '18:30', '18h30', '18.30' → 'HH:MM'."""
    t = (raw or "").strip().casefold().replace(" ", "")
    if not t:
        return None
    m = re.fullmatch(r"(\d{1,2})[:hH\.](\d{2})", t)
    if not m:
        m = re.fullmatch(r"(\d{1,2})h?", t)
        if not m:
            return None
        hour = int(m.group(1))
        minute = 0
    else:
        hour = int(m.group(1))
        minute = int(m.group(2))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return f"{hour:02d}:{minute:02d}"
