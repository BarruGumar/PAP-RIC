from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta

from ric.config import Settings
from ric.db.connection import Database
from ric.reminders.models import ESTADOS_ATIVOS, TIPOS_VALIDOS, Reminder


_PALAVRAS_MEDICACAO = (
    "comprimid", "medica", "remédio", "remedio",
    "pastilha", "xarope", "insulina", "gotas",
)


def parece_medicacao(titulo: str) -> bool:
    t = titulo.casefold()
    return any(p in t for p in _PALAVRAS_MEDICACAO)


_PALAVRAS_VAZIAS = frozenset(
    "o a os as de do da dos das um uma e no na nos nas ao aos para por com que me te se meu minha lembrete".split()
)


def palavras(texto: str) -> set[str]:
    """'Regar as Plantas' → {'regar', 'planta'} (sem acentos, artigos nem plural)."""
    sem_acentos = unicodedata.normalize("NFKD", texto.casefold())
    sem_acentos = "".join(c for c in sem_acentos if not unicodedata.combining(c))
    return {
        w[:-1] if len(w) > 3 and w.endswith("s") else w
        for w in re.findall(r"\w+", sem_acentos)
        if w not in _PALAVRAS_VAZIAS
    }


class ReminderPermissionError(PermissionError):
    """Criação de lembrete crítico/medicamento sem cuidador autenticado."""


class ReminderService:
    def __init__(self, db: Database, settings: Settings) -> None:
        self._db = db
        self._settings = settings

    def create(
        self,
        *,
        titulo: str,
        hora: str,
        tipo: str = "tarefa",
        critico: bool = False,
        diario: bool = True,
        criado_por: str = "idoso",
        caregiver_authenticated: bool = False,
        agora: datetime | None = None,
    ) -> Reminder:
        proximo = self._next_for_time(hora, agora)
        return self.create_at(
            titulo=titulo,
            proximo=proximo,
            tipo=tipo,
            critico=critico,
            diario=diario,
            criado_por=criado_por,
            caregiver_authenticated=caregiver_authenticated,
            hora=hora,
        )

    def create_at(
        self,
        *,
        titulo: str,
        proximo: datetime,
        tipo: str = "tarefa",
        critico: bool = False,
        diario: bool = True,
        criado_por: str = "idoso",
        caregiver_authenticated: bool = False,
        hora: str | None = None,
    ) -> Reminder:
        tipo = tipo.lower().strip()
        if tipo not in TIPOS_VALIDOS:
            raise ValueError(f"Tipo inválido. Usa: {', '.join(TIPOS_VALIDOS)}")
        titulo = titulo.strip()
        if not titulo:
            raise ValueError("O título não pode estar vazio.")

        needs_caregiver = (
            critico or tipo == "medicamento" or parece_medicacao(titulo)
        )
        if needs_caregiver and not caregiver_authenticated:
            raise ReminderPermissionError(
                "Lembretes de medicação/críticos só o cuidador pode criar (PIN)."
            )

        if proximo.tzinfo is not None:
            proximo = proximo.replace(tzinfo=None)
        agora = datetime.now()
        hora_val = hora or proximo.strftime("%H:%M")
        criado = agora.isoformat(timespec="seconds")
        criado_por = "cuidador" if caregiver_authenticated else criado_por

        with self._db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO lembretes (
                    titulo, tipo, critico, hora, diario, estado,
                    proximo_em, criado_por, avisos_feitos, criado_em
                ) VALUES (?, ?, ?, ?, ?, 'pendente', ?, ?, 0, ?)
                """,
                (
                    titulo,
                    tipo,
                    1 if (critico or tipo == "medicamento") else 0,
                    hora_val,
                    1 if diario else 0,
                    proximo.isoformat(timespec="seconds"),
                    criado_por,
                    criado,
                ),
            )
            conn.commit()
            row_id = int(cur.lastrowid)
        return self.get(row_id)

    def get(self, reminder_id: int) -> Reminder:
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM lembretes WHERE id = ?", (reminder_id,)
            ).fetchone()
        if row is None:
            raise LookupError(f"Lembrete #{reminder_id} não encontrado.")
        return self._row(row)

    def find_by_titulo(self, titulo: str) -> list[Reminder]:
        """Procura por título: substring; senão, todas as palavras do pedido no título."""
        needle = (titulo or "").strip().casefold()
        if not needle:
            return []
        todos = self.list_all()
        hits = [r for r in todos if needle in (r.titulo or "").casefold()]
        if hits:
            return hits
        pedido = palavras(needle)
        if not pedido:
            return []
        return [r for r in todos if pedido <= palavras(r.titulo or "")]

    def delete(
        self,
        reminder_id: int,
        *,
        caregiver_authenticated: bool = False,
    ) -> Reminder:
        """Apaga lembrete. Medicação/críticos só com cuidador autenticado."""
        item = self.get(reminder_id)
        needs_caregiver = item.critico or item.tipo == "medicamento"
        if needs_caregiver and not caregiver_authenticated:
            raise ReminderPermissionError(
                "Lembretes de medicação/críticos só o cuidador pode apagar (PIN)."
            )
        with self._db.connect() as conn:
            conn.execute("DELETE FROM lembretes WHERE id = ?", (reminder_id,))
            conn.commit()
        return item

    def list_all(self) -> list[Reminder]:
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM lembretes ORDER BY proximo_em ASC, id ASC"
            ).fetchall()
        return [self._row(r) for r in rows]

    def list_active(self) -> list[Reminder]:
        placeholders = ",".join("?" * len(ESTADOS_ATIVOS))
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT * FROM lembretes
                WHERE estado IN ({placeholders})
                ORDER BY proximo_em ASC, id ASC
                """,
                ESTADOS_ATIVOS,
            ).fetchall()
        return [self._row(r) for r in rows]

    def next_pending(self) -> Reminder | None:
        active = self.list_active()
        return active[0] if active else None

    def due_alert(self) -> Reminder | None:
        """O lembrete a avisar agora, um de cada vez.

        Um `disparado` está no ecrã à espera de resposta: vem primeiro e, até
        ser respondido ou expirar, os outros esperam.
        """
        with self._db.connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM lembretes
                WHERE estado IN ('pendente', 'adiado', 'disparado')
                ORDER BY estado = 'disparado' DESC, proximo_em ASC, id ASC
                LIMIT 1
                """
            ).fetchone()
        if row is None or row["proximo_em"] > datetime.now().isoformat(timespec="seconds"):
            return None
        return self._row(row)

    def mark_fired(self, reminder_id: int) -> Reminder | None:
        """Marca disparado só se ainda estiver devido (evita corrida com confirm)."""
        agora = datetime.now().isoformat(timespec="seconds")
        with self._db.connect() as conn:
            cur = conn.execute(
                """
                UPDATE lembretes
                SET estado = 'disparado'
                WHERE id = ?
                  AND estado IN ('pendente', 'adiado', 'disparado')
                  AND proximo_em <= ?
                """,
                (reminder_id, agora),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get(reminder_id)

    def register_alert(self, reminder_id: int) -> Reminder | None:
        """Conta mais um aviso, ou expira o lembrete se já tocaram todos.

        `disparado`: tocar este aviso. Outro estado: expirou. None: já resolvido.
        """
        item = self.get(reminder_id)
        if item.estado not in ESTADOS_ATIVOS:
            return None
        agora = datetime.now()
        expirou = item.avisos_feitos >= self._settings.reminder_max_alerts
        if not expirou:
            estado, avisos = "disparado", item.avisos_feitos + 1
            proximo = agora + timedelta(minutes=self._settings.reminder_retry_minutes)
        elif item.diario:
            # Diário ignorado volta amanhã à mesma hora.
            estado, avisos = "pendente", 0
            proximo = self._next_for_time(item.hora, agora)
        else:
            estado, avisos, proximo = "expirado", item.avisos_feitos, agora
        with self._db.connect() as conn:
            # Só muda se ninguém respondeu entretanto (um diário confirmado
            # continua ativo, por isso o estado sozinho não chega).
            cur = conn.execute(
                """
                UPDATE lembretes
                SET avisos_feitos = ?, estado = ?, proximo_em = ?
                WHERE id = ? AND estado = ? AND avisos_feitos = ? AND proximo_em = ?
                """,
                (
                    avisos,
                    estado,
                    proximo.isoformat(timespec="seconds"),
                    reminder_id,
                    item.estado,
                    item.avisos_feitos,
                    item.proximo_em,
                ),
            )
            if cur.rowcount == 0:
                return None
            if expirou:
                conn.execute(
                    """
                    INSERT INTO confirmacoes (lembrete_id, titulo, acao, em)
                    VALUES (?, ?, 'expirado', ?)
                    """,
                    (reminder_id, item.titulo, agora.isoformat(timespec="seconds")),
                )
            conn.commit()
        return self.get(reminder_id)

    def confirm(
        self, reminder_id: int, *, agora: datetime | None = None
    ) -> Reminder:
        item = self.get(reminder_id)
        agora = agora or datetime.now()
        if item.diario:
            # Diário: volta a pendente na próxima ocorrência da hora.
            nxt = self._next_for_time(item.hora, agora)
            with self._db.connect() as conn:
                conn.execute(
                    """
                    UPDATE lembretes
                    SET estado = 'pendente', avisos_feitos = 0, proximo_em = ?
                    WHERE id = ?
                    """,
                    (nxt.isoformat(timespec="seconds"), reminder_id),
                )
                conn.execute(
                    """
                    INSERT INTO confirmacoes (lembrete_id, titulo, acao, em)
                    VALUES (?, ?, 'confirmar', ?)
                    """,
                    (
                        reminder_id,
                        item.titulo,
                        agora.isoformat(timespec="seconds"),
                    ),
                )
                conn.commit()
            return self.get(reminder_id)

        with self._db.connect() as conn:
            conn.execute(
                "UPDATE lembretes SET estado = 'confirmado' WHERE id = ?",
                (reminder_id,),
            )
            conn.execute(
                """
                INSERT INTO confirmacoes (lembrete_id, titulo, acao, em)
                VALUES (?, ?, 'confirmar', ?)
                """,
                (
                    reminder_id,
                    item.titulo,
                    agora.isoformat(timespec="seconds"),
                ),
            )
            conn.commit()
        return self.get(reminder_id)

    def snooze(self, reminder_id: int, minutes: int = 10) -> Reminder:
        if minutes < 1:
            raise ValueError("Os minutos de adiamento têm de ser >= 1.")
        item = self.get(reminder_id)
        novo = datetime.now() + timedelta(minutes=minutes)
        with self._db.connect() as conn:
            conn.execute(
                """
                UPDATE lembretes
                SET estado = 'adiado', avisos_feitos = 0, proximo_em = ?
                WHERE id = ?
                """,
                (novo.isoformat(timespec="seconds"), reminder_id),
            )
            conn.execute(
                """
                INSERT INTO confirmacoes (lembrete_id, titulo, acao, em)
                VALUES (?, ?, 'adiar', ?)
                """,
                (
                    reminder_id,
                    item.titulo,
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            conn.commit()
        return self.get(reminder_id)

    @staticmethod
    def _next_for_time(hora: str, agora: datetime | None = None) -> datetime:
        agora = agora or datetime.now()
        try:
            h, m = map(int, hora.split(":"))
        except ValueError as exc:
            raise ValueError("Hora inválida. Usa HH:MM.") from exc
        if not (0 <= h <= 23 and 0 <= m <= 59):
            raise ValueError("Hora inválida. Usa HH:MM.")
        alvo = agora.replace(hour=h, minute=m, second=0, microsecond=0)
        if alvo <= agora:
            alvo += timedelta(days=1)
        return alvo

    @staticmethod
    def _row(row) -> Reminder:
        return Reminder(
            id=int(row["id"]),
            titulo=row["titulo"],
            tipo=row["tipo"],
            critico=bool(row["critico"]),
            hora=row["hora"],
            diario=bool(row["diario"]),
            estado=row["estado"],
            proximo_em=row["proximo_em"],
            criado_por=row["criado_por"],
            avisos_feitos=int(row["avisos_feitos"]),
            criado_em=row["criado_em"],
        )
