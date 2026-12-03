# Identidade visual do RIC (decidida a 2026-12-03)

Fonte: tela «RIC — identidade visual e UI» no Claude Design (https://claude.ai/artifact/Xmn71HLe6kMnH8pKjuihep).
Cópia dos ficheiros da tela em [`canvas/`](canvas/) — só referência, não é código da app.

## Decisões

| Tema | Escolha |
|---|---|
| Versão | **B — com boca**. Cores, letra, botões e layout iguais à versão A (a actual); a boca é a única diferença. |
| Ecrã | Tablet / ecrã tactile **horizontal** (referência 1280×800). |
| Olhos | Ovais com **anel claro + íris + pupila oval vertical + ponto de brilho**. Inspiração ligeira e genérica; não copiar personagens. |
| Efeito | **Píxeis tipo LED só nos olhos e na boca** (nunca no fundo nem no resto do ecrã). Píxeis pequenos e suaves + brilho difuso por trás. |
| Letra | **Atkinson Hyperlegible** (400/700) — feita para baixa visão. Tem de ir **local** em `ric/web/static/fonts/` (OFL), sem CDN: o RIC funciona offline. |
| Cantos | Finos e rectos (raio 4 px), contornos 1,5 px. |

## Cores

| Token | Valor | Uso |
|---|---|---|
| `--bg` | `#0b1018` | Fundo |
| `--text` | `#f0f4f8` | Texto |
| `--muted` | `rgba(240,244,248,0.72–0.78)` | Legendas |
| `--line` | `rgba(255,255,255,0.7)` | Contorno dos botões |
| `--eye` / `--eye-ring` / `--eye-pupil` | `#6ee9ff` / `#2bb8d6` / `#0b3d52` | Olhos e boca (normal) |
| `--alert` / `--alert-ring` / `--alert-pupil` | `#ffb35c` / `#e5862a` / `#4a2405` | Olhos, boca e borda do cartão no alerta |
| `--highlight` | `#f4ffff` | Ponto de brilho do olho |
| `--blush` | `#ff9ec0` | Bochechas (só «Ternura») |
| `--primary` / `--on-primary` | `#6ee9ff` / `#06202a` | Botões principais (Falar, Já fiz) |

## Tamanhos

- Marca «RIC» 30 px bold; relógio 40 px bold; pill «Próximo» 24 px.
- Botões: altura **≥ 88 px** (biblioteca) e **96 px** (Falar, Lembrete, Já fiz, Adiar); texto 26–32 px.
- Título do alerta 48 px; hora 26 px; badge «Lembrete agora» 20 px bold laranja.
- Legendas 20–24 px.

## Ecrãs (ver `canvas/B-*.dc.html`)

1. **Repouso:** topo = RIC · pill «Próximo: …» · relógio. Cara grande ao centro (~640 px de largura). Em baixo: «Diz «ei RIC» ou toca no ecrã».
2. **Aberto ao toque:** mesmo topo. Biblioteca (Música, Histórias, Livros) em coluna à esquerda, **sem empurrar a cara**: a cara fica **centrada no eixo horizontal do ecrã** (~500 px). Em baixo, centrado: legenda «Toca na cara para fechar» **por cima** dos botões Falar (preenchido) e + Lembrete (contorno).
3. **Alerta:** cara em expressão Alerta (~340 px) por cima de um cartão modal centrado (borda laranja 2 px): badge «Lembrete agora», título, «Marcado para as HH:MM», botões **Já fiz** (preenchido) e **Adiar 10 min** (contorno).

## Cara — geometria (viewBox `0 0 200 120`)

Olhos base: esquerdo `cx=62`, direito `cx=138`, `cy≈54`, `rx≈19`, `ry≈26`.
Olho oval = 4 camadas: elipse exterior (cor `--eye`), íris (74% × 78%, `--eye-ring`), pupila (20% × 56% do olho, `--eye-pupil`, deslocável), brilho (raio 18% de `rx`, em cima à esquerda).
Píxeis: `<pattern>` 1,8 × 1,8 unidades com quadrado 1,64 e raio 0,55; o mesmo padrão preenche olhos e contorna a boca. Por trás, a mesma forma com `feGaussianBlur stdDeviation=6` e opacidade 0,7.
A geometria exacta de cada expressão está em `canvas/Face.dc.html` (objectos `E` e `M`).

### Formas de olho
`o` (oval com pupila) · `up` (arco de alegria) · `down` (fechado relaxado) · `half` (meio fechado) · `sad` (pálpebra descaída para fora).

### As 16 expressões

| id | Nome | Olhos | Boca | Quando aparece |
|---|---|---|---|---|
| `calm` | Calmo | oval | sorriso leve | Repouso |
| `hello` | Olá | oval ligeiramente maior | sorriso aberto | Chegada / bom dia |
| `curious` | A ouvir | ovais maiores, pupila maior | «o» | Depois de «ei RIC» / Falar |
| `think` | A pensar | ovais menores, pupila acima e à direita | traço inclinado | À espera do LLM |
| `talk` | A falar | ovais um pouco baixos | boca aberta preenchida | TTS a tocar |
| `focus` | Focado | ovais estreitos | traço recto | A criar/ler lembrete |
| `happy` | Contente | arcos de alegria | sorriso aberto | Depois de «Já fiz» |
| `laugh` | A rir | arcos mais altos | sorriso muito aberto | Piada / história engraçada |
| `wink` | A piscar o olho | esquerdo oval, direito arco | sorriso leve | Despedida |
| `tender` | Ternura | arcos pequenos + bochechas | sorriso leve | Agradecimento / gosto partilhado |
| `music` | A ouvir música | fechados relaxados | «o» pequeno | Música a tocar |
| `surprised` | Surpreso | ovais grandes, pupila pequena | «O» grande | Algo inesperado |
| `confused` | Confuso | um olho menor | boca ondulada | «Não percebi» |
| `sad` | Triste | descaídos | boca para baixo (discreta) | Algo correu mal |
| `sleepy` | Com sono | meio fechados | «o» pequeno | Muito tempo sem interacção |
| `alert` | Alerta | ovais grandes, pupila pequena, **laranja** | «o» | Lembrete a disparar |

## Regras que se mantêm

- O alerta fica sempre por cima de tudo; «Já fiz» é sempre o botão mais forte.
- Sem dashboards; botões só quando são precisos.
- Contraste de texto ≥ 4,5:1; foco visível; `lang="pt-PT"`.
- Sem copiar personagens existentes.
