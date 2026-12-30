# Checklist antes de uma demo — RIC

Testes à mão, cerca de 20 minutos. Os automáticos correm primeiro:

```powershell
py -m pytest tests/ -q
py -m ric ui
```

Browser em `http://127.0.0.1:8787/`. Para ter um alerta depressa: `py -m ric soon "Teste" 1`.

O `soon` e o botão **Adicionar** criam lembretes **diários**. No fim, apaga os de teste por voz («Apaga o lembrete teste»), senão voltam a tocar amanhã.

## 1. Lembretes (sem Ollama e com o Wi-Fi desligado)

| # | Passo | Esperado |
|---|---|---|
| 1.1 | Tocar no ecrã, **Adicionar**, título e hora | Aparece em **Próximo** |
| 1.2 | `py -m ric soon "Teste" 1` | Ao fim de 1 minuto: rosto laranja, painel e voz |
| 1.3 | **Já fiz** | O painel fecha; em `py -m ric list` o lembrete passa para amanhã |
| 1.4 | Outro alerta, **Adiar 10 min** | O painel fecha; volta a tocar 10 minutos depois |
| 1.5 | Outro alerta, sem responder | Toca 3 vezes, de 2 em 2 minutos. 2 minutos depois o painel fecha e aparece «Ficou por responder: …» |
| 1.6 | Dois lembretes seguidos com `soon … 1` | Aparece um; o outro só depois de responder ao primeiro |

## 2. Voz (com Ollama)

| # | Passo | Esperado |
|---|---|---|
| 2.1 | **Falar**: «Lembra-me de regar as plantas daqui a 2 minutos.» | Confirma com «daqui a 2 minutos» e toca a essa hora |
| 2.2 | «Lembra-me de regar as plantas.» | Pergunta a que horas |
| 2.3 | No alerta, dizer «já fiz» (outro: «mais tarde») | Confirma (ou adia) |
| 2.4 | «Lembra-me de tomar o comprimido às 9 horas.» | Recusa; `py -m ric list` não mostra nada novo |
| 2.5 | «Apaga o lembrete de regar as plantas.» | Diz qual apagou; se houver vários, pergunta a hora |
| 2.6 | «Gosto de fado.» e «De que é que eu gosto?» | Guarda-o e, quando perguntas, responde com «fado» |
| 2.7 | Ficar calado depois de uma resposta | Bip, espera uns segundos e volta ao repouso sem falar |
| 2.8 | «ei RIC» | Bip e escuta. Ainda falha com pronúncia portuguesa: o recurso é o botão **Falar** |

## 3. Falhas e privacidade

| # | Passo | Esperado |
|---|---|---|
| 3.1 | Fechar o Ollama e falar | Frase de recurso; os lembretes continuam |
| 3.2 | Voltar a abrir o Ollama e falar | A conversa regressa sem reiniciar o RIC |
| 3.3 | Fechar e reabrir o RIC | Os lembretes e os gostos continuam lá |
| 3.4 | Com `RIC_DEBUG=0`, ver o terminal depois de falar | Só tempos e números; nenhuma frase |

A demo está pronta quando 1.1 a 1.6, 2.1, 2.3 e 2.4 passam.
