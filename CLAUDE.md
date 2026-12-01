# CLAUDE.md — RIC (PAP)

Lê primeiro este ficheiro e depois [`CONTEXTO-PAP.md`](CONTEXTO-PAP.md).  
Handoff completo (estado recente + ideias + regras): [`docs/HANDOFF-CLAUDE.md`](docs/HANDOFF-CLAUDE.md).  
**Skills / hooks / setup do agente:** [`docs/CLAUDE-SETUP-SKILLS-HOOKS.md`](docs/CLAUDE-SETUP-SKILLS-HOOKS.md) — instalar Ponytail, Humanizer, Diagram Design, Impeccable, Learning; não copiar o ECC inteiro.  
Prompt curto para colar no 1.º chat: [`docs/PROMPT-INICIO-CLAUDE.md`](docs/PROMPT-INICIO-CLAUDE.md).  
*(Migração temporária: quando o Claude já tiver contexto + skills, apagar esses 3 docs e limpar estes links — ver nota no topo de cada um.)*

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
- Skills diárias: ver `docs/CLAUDE-SETUP-SKILLS-HOOKS.md`. Não carregar dezenas de skills ECC sem pedido.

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
| `docs/HANDOFF-CLAUDE.md` | Estado até à mudança Cursor→Claude |
| `docs/codigo/` | Explicações por módulo |
| `docs/estudos/` | Hardware NUC vs Pi, corpo, etc. |

## Arranque típico

```powershell
cd C:\Users\pedro\Desktop\PAP
py -m ric ui
py -m pytest tests/ -v
```
