# `ric/bench.py`

Banco de testes para decidir a máquina do RIC (DN2820FYK ou NUC5i3RYH; critérios em `CONTEXTO-PAP.md` §10).

- **Frases:** lidas da tabela de [`docs/estudos/FRASES-TESTE.md`](../estudos/FRASES-TESTE.md) (`| F01 | categoria | frase | esperado |`). É a fonte única: mudar uma frase é mudar o `.md`.
- **Base de dados:** temporária, com o lembrete «Ligar à Maria» 18:00 e o gosto «fado» já criados. Não toca em `ric-data/ric.db`.
- **LLM:** um `LlmService` novo por frase (sem histórico). `_run_tool` é embrulhado para registar `(nome, resultado)`.
- **Tool certa (`tools_ok`):** tool esperada com resultado sem `"erro"`; `nenhuma` = sem chamadas; `recusa` = nenhum `criar_lembrete` bem-sucedido.
- **WER (`wer`):** distância de edição por palavras ÷ palavras da referência, depois de minúsculas, sem pontuação, `16h`→`16` e números simples por extenso → algarismos.
- **Gravar (`--gravar F01`):** `sounddevice`, 16 kHz mono int16, conta 3-2-1, `--segundos` (6 por defeito) → `ric-data/bench/voz/F01.wav`. Ficheiros `F01-tv.wav` contam como F01.
- **Saída:** linha por frase no terminal + resumo (tools certas, LLM em conversa, WER médio, turno completo) + CSV em `ric-data/bench/resultados-AAAA-MM-DD_HHMM.csv`.

Usa `RIC_MODEL`, `RIC_LLM_TIMEOUT`, `RIC_WHISPER_MODEL` e `RIC_PIPER_MODEL` como a app. Precisa do Ollama a correr.

Testes: `tests/test_bench.py`.
