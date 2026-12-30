# Correções antes do 1.º relatório — desenho

**Data:** 2026-12-30 · **Branch:** `revisao/arquitetura` · **Prazo:** 08/01/2027
**Origem:** revisão de arquitetura de 30/12/2026, pontos 7 a 15 (aprovados pelo Pedro).

## Intenção

Os lembretes são a função que se mostra ao júri e a parte em que o RIC não pode falhar. A revisão encontrou falhas no ciclo dos alertas, na privacidade e na segurança que os 165 testes não apanhavam. Corrigem-se antes do relatório para que o que lá está escrito seja verdade.

## Objetivos

1. **Todos os avisos tocam.** Com o valor por defeito tocam 3, com 2 minutos de intervalo. Um lembrete diário toca todos os dias à hora certa.
2. **Um lembrete ignorado não prende o RIC.** Passados 2 minutos do último aviso, o painel fecha, o ecrã mostra «Ficou por responder: {título}, das {hora}.», a falha fica no histórico e o RIC volta a ouvir «ei RIC».
3. **Um alerta de cada vez.** O segundo lembrete espera que o primeiro seja respondido ou expire (no máximo cerca de 6 minutos).
4. **«Adiar» recomeça a contagem** dos avisos.
5. **Nada do que a pessoa diz fica gravado por defeito.** Áudio em disco e frases no registo só com `RIC_DEBUG=1`.
6. **A LLM volta sozinha** quando o Ollama arranca depois do RIC.
7. **Só o cuidador cria medicação.** A API deixa de aceitar «sou o cuidador» vindo do pedido. Até haver PIN (etapa 2) não se criam lembretes de medicação por nenhum caminho.
8. **Apagar por voz só apaga o que a pessoa disse.** O programa escolhe o lembrete pelas palavras ditas, pergunta se houver dúvida e diz o que apagou. A regra de medicação passa a ser a mesma ao criar e ao apagar.
9. **Os documentos dizem o mesmo que o código e a decisão D8.**

## Fora deste trabalho

Pontos 16 a 27 da revisão (rapidez, hardware, limpeza, etapa 2). Não se mexe no `SYSTEM_PROMPT` nem nas `TOOLS`: qualquer alteração aí muda o comportamento do `qwen2.5:3b`.

## O que faria isto falhar

- Um aviso de medicação perdido sem ninguém dar por isso.
- Confirmar ou apagar o lembrete errado.
- Partir a demonstração que já funciona a nove dias da entrega.

## Abordagens

| Abordagem | Vantagem | Desvantagem |
|---|---|---|
| **A. Corrigir no sítio, uma falha por commit** (escolhida) | Pouco código, cada passo pode ser desfeito | As rotas e o servidor continuam grandes |
| B. Reescrever o ciclo dos alertas como máquina de estados própria | Mais limpo para a etapa 2 | Risco alto a nove dias da entrega |
| C. Só documentar as falhas no relatório | Sem risco no código | O RIC continua a falhar um lembrete diário |

## Decisões deixadas a quem implementa

- O vigilante passa a ter um passo isolado (`_watchdog_tick`) para se poder testar sem esperar minutos.
- Os filtros `_last_alert_key` e `_alert_lock` saem: só há um vigilante e cada aviso já conta uma vez. Era o primeiro que calava o lembrete diário no segundo dia.
- `find_by_titulo` é substituída pela escolha a partir do que foi dito.
