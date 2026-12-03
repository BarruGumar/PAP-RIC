# Explicação: interface web (`ric/web/`)

## Ficheiros

| Ficheiro | Função |
|---|---|
| `index.html` | Layout kiosk: RIC + horas + cara SVG (olhos + boca) + controlos + alerta + Lab PAP |
| `style.css` | Tokens da identidade, letra, cara (píxeis, brilho, transições), aberto, alerta, Lab |
| `app.js` | Estados, geometria das 16 expressões (`FACES`/`MOUTHS`), STT, TTS, biblioteca local, laboratório |
| `fonts/` | Atkinson Hyperlegible 400/700 (`.woff2`, só latin) + `OFL.txt`. Local: funciona sem Internet |

## Cara (identidade 2026-12-03, versão B — com boca)

Especificação: [`docs/design/identidade-visual/IDENTIDADE.md`](../design/identidade-visual/IDENTIDADE.md). Geometria copiada das tabelas `E` e `M` de `canvas/Face.dc.html`.

- **Olho oval** = 4 camadas (exterior, íris 74 %×78 %, pupila vertical, brilho) + a mesma forma desfocada por trás (`#face-glow`, opacidade 0,7). Outras formas: `up` (arco de alegria), `down` (fechado relaxado), `half` (meio fechado), `sad` (pálpebra descaída).
- **Píxeis tipo LED só nos olhos e na boca:** `<pattern>` de 1,8 unidades com quadrado de 1,64 e raio 0,55. O resto do ecrã não tem grelha nem scanlines.
- **Boca** com o mesmo padrão (traço 4,8); preenchida em `talk`, `hello`, `happy`, `laugh`. Bochechas só em `tender`.
- **Cor:** ciano; no `alert` olhos e boca passam a laranja (variáveis `--f-o/--f-i/--f-p` no `.face`).
- **Transições:** a geometria vai em CSS (`cx`, `cy`, `rx`, `ry`, `d`), por isso o browser anima entre expressões. Oval ↔ arco faz fade; bocas com comandos SVG diferentes trocam entre duas camadas com fade.
- **Vida:** pisca sozinho de 3–8 s (só com os dois olhos ovais), olhar (gaze) a cada 2,5–6,5 s com parallax (íris/pupila/brilho mexem mais do que o olho), expressões de repouso (idle ambient), brilho a respirar. Tudo parado com `prefers-reduced-motion`.
- **Cada expressão tem movimento próprio** (`@keyframes m-*` em `style.css`): calmo flutua, contente salta, a rir salta e abana, a ouvir música dança, ternura balança (bochechas a pulsar), confuso inclina de um lado para o outro (boca torce), com sono cabeceia, triste descai, alerta pulsa, a falar sobe e desce com a boca. Anima-se o `<svg>` inteiro (uma camada na GPU), para não voltar a desenhar o brilho desfocado em cada imagem.
- **Troca de expressão:** a cara cresce um pouco (`.is-popping`) e as formas mudam com abrandamento suave no fim (sem efeito elástico).
- O toggle anel/pupila saiu: a decisão está tomada (os dois).

### Estados → expressões

| Evento (já existente) | Expressão |
|---|---|
| `idle` | `calm` |
| `listening` | `curious` |
| `thinking` | `think` |
| `speaking` | `talk` |
| `alert` | `alert` |
| `reminder_confirmed` («Já fiz», botão ou voz) | `happy` ~2 s, depois `calm` |
| `transcript` vazio («Não percebi») | `confused` ~2 s quando volta ao repouso |

A reacção curta (`react()` em `app.js`) espera pelo próximo `idle`, porque o servidor manda `idle` antes de `reminder_confirmed` e depois da resposta «Não percebi?» falada. `music`/`story` ficam como estavam (`happy`/`sleepy`).

As outras expressões (`hello`, `focus`, `laugh`, `wink`, `tender`, `music`, `surprised`, `sad`, `sleepy`) ficam no **Lab PAP** (tecla `D`), com os 16 nomes em pt-PT. Ainda não têm gatilho.

## Design / layout

O kiosk **não** inclui editor de layout.  
Prototipar: [`docs/design/ui-board.html`](../design/ui-board.html) — ver [`docs/design/README.md`](../design/README.md).

**Ecrã actual:** tablet horizontal (referência 1280×800). Fundo `#0b1018`, letra **Atkinson Hyperlegible**, cantos de 4 px, contornos de 1,5 px, botões de 88 px (biblioteca) e 96 px (Falar, Lembrete, Já fiz, Adiar). Cara ~640 px em repouso, ~500 px aberto, ~340 px no alerta.

## Ecrã — 3 estados

1. **Repouso (idle):** RIC + horas + pill **«Próximo: …»** no topo; cara ao centro; legenda em baixo (`#heard`) + «Diz «ei RIC» ou toca no ecrã». Sem botões.
2. **Aberto (toque):** à esquerda Música / Histórias / Livros (com ícones; widget por baixo) **sem empurrar a cara**, que fica no centro do ecrã. Em baixo, centrado: «Toca na cara para fechar» **por cima** de **Falar** (preenchido) e **+ Lembrete** (contorno). Fecha ao toque na cara ou aos 8 s sem uso.
3. **Alerta:** cara em `alert` (laranja) **por cima** de um cartão centrado com borda laranja de 2 px: «Lembrete agora», título, «Marcado para as HH:MM», **Já fiz** (ciano) e **Adiar 10 min** (contorno). O topo e os controlos do aberto escondem-se.

## Layout (público mais velho)

- **Marca RIC**, relógio e **próximo lembrete** sempre visíveis (não dependem do toque)  
- Botões outline grandes; **Já fiz** preenchido (ciano sólido) no alerta  
- Textos em frase normal (sem `uppercase`); `lang="pt-PT"`; foco visível no teclado  
- Alerta: `role="dialog"` + `aria-modal`; foco em **Já fiz**; fundo `inert` + sem pointer-events; erros em `#alert-msg`  
- Formulário «+ Lembrete» aberto: auto-fecho (8 s) **pausa**; wake-word **não** fecha o formulário  
- Lab PAP só para demonstração / júri (não é UI do idoso)

## Voz (wake + botão Falar)

- Hint idle: frase do health (`ei RIC` se `ric.onnx` instalado; senão temporário `hey jarvis`).
- Evento WS `wake_detected` → a UI começa a gravar **sem** novo `POST /voice/wake`.
- Botão **Falar**: microfone abre logo; `POST /voice/wake` em paralelo.
- Envia **sozinho** após ~0,9 s de silêncio (mín. ~0,35 s de fala); **Parar** força o envio; máximo ~15 s.
- PCM a 16 kHz com silêncio à cabeça/cauda cortado antes do STT.
- **Conversa contínua:** quando acaba de tocar a resposta (`ended` do `#tts-player`, mesmo `play_id`), espera 250 ms, toca um **bip** (WebAudio, sem ficheiro) e grava de novo com `POST /voice/wake {"follow_up": true}`. Se ninguém falar em `follow_up_s` segundos (vem no `assistant_reply`), cancela em silêncio e limpa o texto. Ruído curto não mostra «Fala um pouco mais». Ver [`docs/CONVERSA-CONTINUA.md`](../CONVERSA-CONTINUA.md).
- **Resposta a alertas por voz:** quando acaba o áudio do alerta → bip → grava 8 s → `POST /voice/alert-reply`. «Já fiz»/«adia» fecham o painel (via WS); sem acção mostra «Não percebi. Toca em «Já fiz» ou «Adiar».». Um alerta novo ou um toque nos botões cancela a gravação.

## Como abrir

```powershell
py -m ric ui
```

Reiniciar o processo após alterações de código.  
Ver também `docs/CHECKLIST-REGRESSAO.md` e `docs/GUIAO-DEMO.md`.
