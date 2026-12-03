# Conversa contínua e resposta a alertas por voz

Planeado e implementado a 2026-12-03. Detalhe técnico em [`codigo/ric_voice.md`](codigo/ric_voice.md) e [`codigo/ric_web_ui.md`](codigo/ric_web_ui.md).

## O problema

Antes, cada frase precisava da wake word. Se o RIC perguntava «A que horas queres que te lembre?», a pessoa tinha de dizer «ei RIC» outra vez antes de responder. Numa conversa isso corta o ritmo e não é natural, sobretudo para um idoso.

## Decisões (Pedro, 2026-12-03)

| Pergunta | Decisão |
|---|---|
| Quando fica à escuta sem wake word? | **Híbrido:** ~8 s depois de uma pergunta, ~4 s depois de uma resposta normal. Silêncio → volta à wake word. |
| Como se percebe que está à escuta? | **Bip curto + rosto «A ouvir».** Funciona sem olhar para o ecrã. |
| Responder a alertas por voz? | **Sim, numa 2.ª fase**, com palavras-chave e **sem LLM**. |

## Como funciona

```
«ei RIC» → «Lembra-me de ligar à Rosa» → RIC: «A que horas queres que te lembre?»
   → bip + «A ouvir» (8 s) → «Às 16h» → RIC: «Combinado, lembro-te de ligar à Rosa às 16:00.»
   → bip (4 s) → silêncio → volta a esperar pela wake word
```

```
Alerta: «Atenção, é a hora de beber água.» → bip (8 s) → «Já fiz.»
   → confirmado, painel fecha → RIC: «Muito bem, fica registado.»
```

- **Quem decide** é o servidor (Python, com testes): cada resposta leva `follow_up_s`. O browser só obedece.
- **Quando começa:** no fim da reprodução do áudio (o browser é o único que sabe), + 250 ms para não apanhar o eco, + bip.
- **Quando não continua:** despedida («obrigado», «é tudo», «até logo»…), LLM em baixo, ou 6 turnos seguidos sem wake word (protege contra a TV manter a conversa viva).
- **Sem ciclos:** silêncio na escuta contínua não gera «Não percebi. Podes repetir?» (seria outra pergunta → outra escuta → …).
- **O alerta manda:** um lembrete a disparar cancela a escuta em curso.
- **Alertas sem LLM:** «já fiz», «já tomei», «feito» → confirma; «adia», «mais tarde», «daqui a pouco», «ainda não» → adia 10 min. «Sim»/«ok» soltos **não** confirmam: num lembrete de medicação, confirmar por engano é pior do que não perceber. Os botões continuam lá.

Tempos configuráveis: `RIC_FOLLOWUP_QUESTION_S`, `RIC_FOLLOWUP_S`, `RIC_FOLLOWUP_MAX_TURNS` (ver `config.example.env`).

## Como foi testado

- **Testes automáticos** (`tests/test_voice_session.py`, `tests/test_alert_voice.py`, `tests/test_api.py`): tempos de escuta, despedida, silêncio sem ciclo, limite de turnos, LLM em baixo, interpretação «já fiz»/«adia», endpoint do alerta.
- **Ponta a ponta** no PC de desenvolvimento: Chrome automático (Playwright) com **microfone falso** (frases geradas pelo Piper), servidor real, Whisper, Ollama e Piper reais:

| Cenário | Resultado |
|---|---|
| Resposta → escuta contínua → nova frase sem wake word | OK (vários turnos seguidos) |
| Resposta com pergunta → ninguém fala | Escuta abre e fecha 8 s depois; volta a «À espera» |
| «Muito obrigado.» | «De nada!» e **não** volta a ouvir |
| Alerta «beber água» → «Já fiz.» | Confirmado, painel fecha, «Muito bem, fica registado.» |

## Lista de verificação manual (com microfone a sério)

| # | Passo | Esperado |
|---|---|---|
| 1 | «ei RIC» → «Lembra-me de ligar à Rosa» | Pergunta a hora; bip; «A ouvir… podes responder» |
| 2 | Responder «Às 16h» **sem** wake word | Cria o lembrete |
| 3 | Depois do bip, ficar calado | Ao fim de ~4–8 s volta a «À espera» |
| 4 | «Obrigado» | Responde e **não** faz bip |
| 5 | Conversa com a TV ligada | Não fica preso a ouvir (máx. 6 turnos) |
| 6 | Lembrete a disparar → «Já tomei» | Confirma e fecha o painel |
| 7 | Lembrete a disparar → «Mais tarde» | Adia 10 min |
| 8 | Lembrete a disparar → «Sim» | Nada muda; «Não percebi. Toca em…» |
| 9 | Lembrete a disparar durante a escuta contínua | Escuta pára; alerta toca |

## Limitações conhecidas

- **Ruído e TV:** o Whisper às vezes «inventa» frases a partir de ruído, e o RIC responde-lhes. As janelas curtas e o limite de turnos reduzem isto, mas só se mede com testes em casa.
- **Velocidade:** neste PC o Whisper `small` demora ~4–8 s por frase. No NUC pode ser mais. Medir no deploy.
- **Dois programas no microfone:** o openWakeWord (Python) e o browser usam o microfone ao mesmo tempo. Funciona no Windows; validar no Linux Mint do NUC.
- **Sem TTS não há escuta contínua:** se o Piper falhar e não houver áudio, o browser não abre a escuta (é o fim do áudio que a dispara).
- **Interromper o RIC a meio da fala** não é suportado (ver meta [conversação e voz](metas/conversacao-e-voz.md)).
