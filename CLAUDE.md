# CLAUDE.md — RIC (PAP)

Lê primeiro este ficheiro e depois [`CONTEXTO-PAP.md`](CONTEXTO-PAP.md).  

## Quem e o quê

- **Aluno:** Pedro Albuquerque (3-TIS, ETEO). **Orientador:** Gil Ribeiro.
- **RIC** = Robô Interativo Companheiro — protótipo local para idosos: lembretes, voz, privacidade, hardware reaproveitado.
- Pasta do projeto: `C:\Users\pedro\Desktop\PAP` (Windows no PC de desenvolvimento).

## Regras obrigatórias

- Responder em **português de Portugal** (pt-PT).
- **Não** diagnosticar nem prescrever medicação.
- Lembretes = backend fiável **sem** LLM e **sem** Internet.
- LLM = conversa/companhia; local-first (Ollama); cloud só se explícito.
- Não inventar features fora do âmbito sem perguntar ao Pedro.
- Código: **Ponytail** (mudanças pequenas e completas); prosa PAP com **Humanizer** quando pedir; **Learning** só se o Pedro activar modo professor.
- Actualizar `CONTEXTO-PAP.md` e `docs/codigo/` quando mudarem decisões ou comportamento.
- Skills diárias (em `~/.claude/skills`): Ponytail, Humanizer, Diagram Design, Impeccable, Learning. Não carregar dezenas de skills ECC sem pedido.

## Stack (app nova)

- Python: `py -m ric ui` → `http://127.0.0.1:8787`
- SQLite em `ric-data/`; código em `ric/`; legado em `archive/legacy/`
- Ollama `qwen2.5:3b` + tools; Piper tugão; faster-whisper; openWakeWord
- SO alvo da demo: **Linux Mint XFCE** no **NUC5i3RYH** (16 GB). PC Windows = só desenvolvimento.

## Mapas essenciais

| Doc | Para quê |
|---|---|
| `CONTEXTO-PAP.md` | Fonte de verdade |
| `docs/ARQUITETURA.md` | Sistema (níveis 0–5) |
| `docs/PLANEAMENTO.md` | 3 etapas + subfases |
| `docs/codigo/` | Explicações por módulo |
| `docs/estudos/` | Hardware NUC vs Pi, corpo, etc. |

## Arranque típico

```powershell
cd C:\Users\pedro\Desktop\PAP
py -m ric ui
py -m pytest tests/ -v
```
