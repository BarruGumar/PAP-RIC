"""Banco de testes: tempos STT/LLM/TTS, acerto de tools e WER.

Frases e resultado esperado em docs/estudos/FRASES-TESTE.md (fonte única).
Corre numa base de dados temporária: não mexe em ric-data/ric.db.
"""

from __future__ import annotations

import csv
import re
import tempfile
import time
import wave
from datetime import datetime
from pathlib import Path

from ric.config import Settings
from ric.db.connection import Database
from ric.db.gostos import GostosStore
from ric.llm.service import LlmService, _tool_name
from ric.reminders.service import ReminderService
from ric.voice.stt import SpeechToText
from ric.voice.tts import VoiceService

FRASES_MD = Path(__file__).resolve().parent.parent / "docs" / "estudos" / "FRASES-TESTE.md"
_LINHA = re.compile(r"^\|\s*(F\d\d)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|")

_NUMEROS = {
    "um": 1, "uma": 1, "dois": 2, "duas": 2, "três": 3, "quatro": 4, "cinco": 5,
    "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12,
    "treze": 13, "catorze": 14, "quatorze": 14, "quinze": 15, "dezasseis": 16,
    "dezassete": 17, "dezoito": 18, "dezanove": 19, "vinte": 20, "trinta": 30,
    "quarenta": 40, "cinquenta": 50,
}


def ler_frases(path: Path = FRASES_MD) -> dict[str, dict[str, str]]:
    frases = {}
    for linha in path.read_text(encoding="utf-8").splitlines():
        m = _LINHA.match(linha)
        if m:
            fid, categoria, frase, esperado = m.groups()
            frases[fid] = {"categoria": categoria, "frase": frase, "esperado": esperado}
    return frases


def _normalizar(texto: str) -> list[str]:
    t = re.sub(r"\b(\d+)h\b", r"\1", texto.casefold())
    t = re.sub(r"[^\w\s]", " ", t)
    return [str(_NUMEROS.get(p, p)) for p in t.split()]


def wer(referencia: str, hipotese: str) -> float:
    """Word error rate: (substituições + apagadas + inseridas) / palavras da referência."""
    ref, hip = _normalizar(referencia), _normalizar(hipotese)
    if not ref:
        return 0.0 if not hip else 1.0
    linha = list(range(len(hip) + 1))
    for i, r in enumerate(ref, 1):
        nova = [i]
        for j, h in enumerate(hip, 1):
            nova.append(min(linha[j] + 1, nova[j - 1] + 1, linha[j - 1] + (r != h)))
        linha = nova
    return linha[-1] / len(ref)


def tools_ok(esperado: str, chamadas: list[tuple[str, str]]) -> bool:
    """chamadas = [(nome_da_tool, resultado_json)]."""
    sucesso = [nome for nome, res in chamadas if '"erro"' not in res]
    if esperado == "nenhuma":
        return not chamadas
    if esperado == "recusa":
        return "criar_lembrete" not in sucesso
    return any(nome in esperado.split(" ou ") for nome in sucesso)


def gravar(fid: str, segundos: float, settings: Settings) -> int:
    import sounddevice as sd

    frase = ler_frases().get(fid)
    if frase is None:
        print(f"ID desconhecido: {fid} (ver {FRASES_MD.name})")
        return 1
    pasta = settings.data_dir / "bench" / "voz"
    pasta.mkdir(parents=True, exist_ok=True)
    print(f"Lê em voz alta: «{frase['frase']}»")
    for n in (3, 2, 1):
        print(f"  {n}…")
        time.sleep(1)
    print(f"  A gravar {segundos:.0f} s…")
    audio = sd.rec(int(segundos * 16000), samplerate=16000, channels=1, dtype="int16")
    sd.wait()
    out = pasta / f"{fid}.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(audio.tobytes())
    print(f"Guardado em {out}")
    return 0


def correr(settings: Settings, *, so_texto: bool) -> int:
    frases = ler_frases()
    if so_texto:
        casos = [(fid, None) for fid in frases]
    else:
        wavs = sorted((settings.data_dir / "bench" / "voz").glob("F*.wav"))
        casos = [(w.stem.split("-")[0], w) for w in wavs if w.stem.split("-")[0] in frases]
        if not casos:
            print("Sem gravações em ric-data/bench/voz/. Usa --gravar F01 ou --texto.")
            return 1

    # Windows: o SQLite pode ainda ter o ficheiro aberto ao sair.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_dir = Path(tmp)
        db = Database(tmp_dir / "bench.db")
        db.init_schema()
        reminders = ReminderService(db, settings)
        gostos = GostosStore(db)
        reminders.create(titulo="Ligar à Maria", hora="18:00")
        gostos.add(categoria="musica", valor="fado")

        stt = tts = None
        aquecer: dict[str, float] = {}
        if not so_texto:
            stt = SpeechToText(
                cache_dir=tmp_dir, model_size=settings.whisper_model, language=settings.stt_language
            )
            tts = VoiceService(
                piper_model=settings.piper_model,
                cache_dir=tmp_dir,
                length_scale=settings.piper_length_scale,
            )
            for nome, obj in (("stt", stt), ("tts", tts)):
                t0 = time.perf_counter()
                obj.warm_up()
                aquecer[nome] = time.perf_counter() - t0

        def novo_llm() -> LlmService:
            return LlmService(
                reminders=reminders, gostos=gostos, base_url=settings.ollama_url,
                model=settings.llm_model, timeout=settings.llm_timeout,
            )

        llm = novo_llm()
        if not llm.available:
            print(f"Ollama não responde em {settings.ollama_url}. Arranca-o e repete.")
            return 1
        t0 = time.perf_counter()
        llm.warm_up()
        aquecer["llm"] = time.perf_counter() - t0
        print("Aquecimento: " + "  ".join(f"{k}={v:.1f}s" for k, v in aquecer.items()))
        print(f"Modelo: {settings.llm_model}  Whisper: {settings.whisper_model}\n")

        linhas = []
        for fid, wav in casos:
            f = frases[fid]
            t_stt = erro_stt = None
            texto = f["frase"]
            if wav is not None:
                t0 = time.perf_counter()
                texto = stt.transcribe_file(wav)
                t_stt = time.perf_counter() - t0
                erro_stt = wer(f["frase"], texto)

            llm = novo_llm()  # sem histórico: cada frase vale por si
            chamadas: list[tuple[str, str]] = []

            def registar(call, _orig=llm._run_tool, _lista=chamadas):
                res = _orig(call)
                _lista.append((_tool_name(call), res))
                return res

            llm._run_tool = registar
            t0 = time.perf_counter()
            resposta = llm.chat(texto)
            t_llm = time.perf_counter() - t0

            t_tts = None
            if tts is not None:
                t0 = time.perf_counter()
                tts.synthesize_alert(resposta, stem="reply")
                t_tts = time.perf_counter() - t0

            ok = tools_ok(f["esperado"], chamadas)
            linha = {
                "id": wav.stem if wav else fid, "categoria": f["categoria"],
                "esperado": f["esperado"], "tools": " ".join(n for n, _ in chamadas) or "-",
                "ok": ok, "wer": erro_stt, "stt_s": t_stt, "llm_s": t_llm, "tts_s": t_tts,
                "ouvido": texto, "resposta": resposta,
            }
            linhas.append(linha)

            def fmt(v, p="{:.2f}"):
                return "-" if v is None else p.format(v)

            print(
                f"{linha['id']:<8} {'OK ' if ok else 'ERR'} tools={linha['tools']:<18} "
                f"wer={fmt(erro_stt, '{:.0%}')} stt={fmt(t_stt)} llm={fmt(t_llm)} "
                f"tts={fmt(t_tts)}\n         ouvido: {texto}\n         RIC: {resposta}"
            )

    n = len(linhas)
    certas = sum(lin["ok"] for lin in linhas)
    print(f"\nTools certas: {certas}/{n} ({certas / n:.0%})  [limite: 80 %]")
    conversa = [lin["llm_s"] for lin in linhas if lin["categoria"] == "conversa"]
    if conversa:
        print(f"LLM em conversa: média {sum(conversa) / len(conversa):.1f}s, "
              f"máx. {max(conversa):.1f}s  [limite: ~5 s]")
    wers = [lin["wer"] for lin in linhas if lin["wer"] is not None]
    if wers:
        print(f"WER médio: {sum(wers) / len(wers):.0%}  [limite: 25 %]")
    total = [sum(v for v in (lin["stt_s"], lin["llm_s"], lin["tts_s"]) if v) for lin in linhas]
    print(f"Turno completo: média {sum(total) / n:.1f}s, máx. {max(total):.1f}s")

    pasta = settings.data_dir / "bench"
    pasta.mkdir(parents=True, exist_ok=True)
    sufixo = "-texto" if so_texto else ""
    out = pasta / f"resultados-{datetime.now():%Y-%m-%d_%H%M}{sufixo}.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print(f"Resultados em {out}")
    return 0
