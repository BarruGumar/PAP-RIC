# Guião de demo PAP — RIC (cerca de 5 minutos)

Mostra o que existe hoje: lembretes sem Internet, conversa por voz, gostos e a recusa de medicação.  
Música, histórias, nome da pessoa e modo cuidador são das etapas 2 e 3: não entram na demo.

## Preparação

Na pasta do projeto, `C:\Users\pedro\Desktop\PAP`:

```powershell
ollama serve          # se o Ollama ainda não estiver a correr
py -m ric ui          # noutro terminal
```

- Abre `http://127.0.0.1:8787/`, deixa usar o microfone e toca uma vez no ecrã.
- Espera pelas mensagens «aquecido» no terminal. Sem isso, a primeira resposta demora muito mais.
- Corre `py -m ric list`: não deve haver lembretes ativos atrasados. Tocam primeiro, um a um, e o da demo fica à espera.
- Desliga o Wi-Fi, para mostrar que não é preciso.

## Passo a passo

### 1. O que é o RIC (30 s)

Mostra o rosto, as horas e o próximo lembrete. Diz que tudo corre naquele computador e que nada vai para a Internet.

### 2. Lembrete por voz (1 min e meio)

1. Toca no ecrã, carrega em **Falar** e diz: «Lembra-me de regar as plantas daqui a 2 minutos.»
2. O RIC responde «Combinado, lembro-te de regar as plantas daqui a 2 minutos.»
3. Explica: a LLM só percebe o pedido. Quem guarda e toca o lembrete é o programa, que funciona mesmo sem ela.

### 3. Conversa, gostos e limites (1 min e meio), enquanto o tempo passa

1. «Olá RIC, como estás?»
2. «Gosto de fado.» e depois «De que é que eu gosto?»
3. «Lembra-me de tomar o comprimido às 9 horas.» O RIC recusa: «Lembretes de medicação só o teu cuidador pode marcar.»

### 4. O alerta (1 min)

1. O rosto fica laranja, o RIC avisa e aparece o painel.
2. Responde «já fiz» por voz, ou carrega em **Já fiz**.
3. Se houver tempo, repete com **Adiar 10 min**. Se ninguém responder, avisa 3 vezes, de 2 em 2 minutos, e depois mostra o que ficou por responder.

### 5. Fecho (30 s)

Diz o que falta: instalar e medir no NUC, retreinar o «ei RIC» e fazer o modo cuidador com PIN.

## Se algo falhar

| Problema | O que fazer |
|---|---|
| A conversa não responde ou está lenta | Mostra que os lembretes continuam: toca no ecrã, **Adicionar**, escreve o título e a hora |
| «ei RIC» não dispara | Usa o botão **Falar** |
| O microfone falha | **Adicionar** para criar e **Já fiz** para responder |
| O RIC percebeu mal | Repete mais perto do microfone; ele pergunta quando falta a hora ou o título |
| O alerta demora | Prepara antes um segundo lembrete: `py -m ric soon "Beber água" 3` (é diário: apaga-o no fim) |

Os botões **Música**, **Histórias** e **Livros** ainda só mostram exemplos. Não os abras na demo.

Antes da demo, passa a [checklist](CHECKLIST-REGRESSAO.md).
