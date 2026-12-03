# Lembretes

## O que é

O lembrete é algo que a pessoa precise lembrar, como o nome já diz.

Exemplo: um idoso que todos os dias tem de tomar um remédio a uma certa hora, e coisas desse tipo.

## Como a pessoa a usa (fala e ouve)

A voz (TTS e STT) é a forma principal. O RIC fala e a pessoa fala.

A pessoa fala à sua maneira. Não há comandos fixos. O RIC interpreta o pedido. O próprio utente poderia criar um novo lembrete. Há inúmeras formas de o pedir, e o RIC tem de perceber o pedido na mesma.

Botões grandes e texto são apoio. Não substituem a voz.

## Como o Pedro a idealiza

Quando a pessoa recebe o equipamento, este já é feito de forma personalizada à necessidade dela e já vem com os lembretes importantes para ela.

Através do BackOffice, os auxiliares de saúde, caso haja atualizações ou mudanças, conseguem modificar esses lembretes.

Isto é o ideal. O processo escolar (recolha, utentes reais, TAS) ainda não existe. A personalização na entrega e a edição pelos auxiliares no BackOffice não estão feitas.

Ainda por descrever pelo Pedro: som do aviso, ecrã, confirmar «já tomei», adiar, quem prepara os lembretes iniciais, o que acontece sem Internet no BackOffice.

## O que esta meta não faz

Não diagnostica nem prescreve.

## Offline ou só com Internet

Os lembretes não dependem da LLM nem da Internet para disparar.

A alteração pelos auxiliares de saúde é pelo BackOffice. O BackOffice ainda está por definir. O que acontece sem Internet no BackOffice: Ainda por descrever pelo Pedro.

## O que o protótipo já faz hoje

Confirmado no código e no `CONTEXTO-PAP.md`: criar, disparar, confirmar e adiar. Não dependem da LLM nem da Internet para disparar.

Desde 2026-12-03 o alerta também se responde **por voz** («já fiz», «já tomei» / «adia», «mais tarde»), com palavras-chave e sem LLM. Ver [`docs/CONVERSA-CONTINUA.md`](../CONVERSA-CONTINUA.md).

Não há lembretes já personalizados na entrega nem alteração pelo BackOffice.
