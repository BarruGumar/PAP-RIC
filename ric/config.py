from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8787
    data_dir: Path = Path("./ric-data")
    debug: bool = False
    reminder_max_alerts: int = 3
    reminder_retry_minutes: int = 2
    piper_model: Path | None = None
    piper_bin: str | None = None
    piper_length_scale: float = 1.35
    tts_engine: str = "piper"
    whisper_model: str = "small"
    stt_language: str = "pt"
    ollama_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen2.5:3b"
    llm_timeout: float = 20.0
    wake_enabled: bool = True
    wake_model: Path | None = None
    wake_threshold: float = 0.5
    wake_debounce_s: float = 1.5
    # Conversa contínua (escuta sem wake word depois da resposta).
    follow_up_question_s: float = 8.0
    follow_up_s: float = 4.0
    follow_up_max_turns: int = 6

    @property
    def db_path(self) -> Path:
        return self.data_dir / "ric.db"

    @classmethod
    def from_env(cls, env_file: Path | None = None) -> Settings:
        root = Path(__file__).resolve().parent.parent
        _load_dotenv(env_file or (root / ".env"))
        data = Path(os.environ.get("RIC_DATA_DIR", "./ric-data"))
        if not data.is_absolute():
            data = (root / data).resolve()

        model_raw = os.environ.get("RIC_PIPER_MODEL", "").strip()
        if model_raw:
            model = Path(model_raw)
            if not model.is_absolute():
                model = (root / model).resolve()
        else:
            candidates = [
                data / "vozes" / "pt_PT-tugao-medium.onnx",
                root / "voz-teste" / "vozes" / "pt_PT-tugao-medium.onnx",
            ]
            model = next((p for p in candidates if p.is_file()), None)

        piper_bin = os.environ.get("RIC_PIPER_BIN", "").strip() or None
        length_scale = float(os.environ.get("RIC_PIPER_LENGTH_SCALE", "1.35"))

        wake_raw = os.environ.get("RIC_WAKE_MODEL", "").strip()
        wake_model: Path | None = None
        if wake_raw:
            wake_path = Path(wake_raw)
            if not wake_path.is_absolute():
                wake_path = (root / wake_path).resolve()
            if wake_path.is_file():
                wake_model = wake_path
            else:
                print(
                    f"[RIC] RIC_WAKE_MODEL não encontrado: {wake_path}",
                    flush=True,
                )

        wake_off = os.environ.get("RIC_WAKE_ENABLED", "1").strip().lower()
        wake_enabled = wake_off not in ("0", "false", "no", "off")

        return cls(
            host=os.environ.get("RIC_HOST", "127.0.0.1"),
            port=int(os.environ.get("RIC_PORT", "8787")),
            data_dir=data,
            debug=os.environ.get("RIC_DEBUG", "0") in ("1", "true", "True"),
            reminder_max_alerts=int(os.environ.get("RIC_REMINDER_MAX_ALERTS", "3")),
            reminder_retry_minutes=int(os.environ.get("RIC_REMINDER_RETRY_MINUTES", "2")),
            piper_model=model,
            piper_bin=piper_bin,
            piper_length_scale=length_scale,
            tts_engine="piper",
            whisper_model=os.environ.get("RIC_WHISPER_MODEL", "small").strip()
            or "small",
            stt_language=os.environ.get("RIC_STT_LANGUAGE", "pt").strip() or "pt",
            ollama_url=os.environ.get("RIC_OLLAMA_URL", "http://127.0.0.1:11434").strip()
            or "http://127.0.0.1:11434",
            llm_model=(
                os.environ.get("RIC_MODEL")
                or os.environ.get("RIC_LLM_MODEL")
                or "qwen2.5:3b"
            ).strip()
            or "qwen2.5:3b",
            llm_timeout=float(os.environ.get("RIC_LLM_TIMEOUT", "20")),
            wake_enabled=wake_enabled,
            wake_model=wake_model,
            wake_threshold=float(os.environ.get("RIC_WAKE_THRESHOLD", "0.5")),
            wake_debounce_s=float(os.environ.get("RIC_WAKE_DEBOUNCE_S", "1.5")),
            follow_up_question_s=float(os.environ.get("RIC_FOLLOWUP_QUESTION_S", "8")),
            follow_up_s=float(os.environ.get("RIC_FOLLOWUP_S", "4")),
            follow_up_max_turns=int(os.environ.get("RIC_FOLLOWUP_MAX_TURNS", "6")),
        )
