# Tools — site privado de provas da PAP

Ferramenta de documentação (não faz parte do RIC). Gera um site com palavra-passe que mostra as provas do projeto: **Início, Funcionalidades, Diário, Decisões, Fotos, Commits, Agenda e Feedback**. Fica alojado de graça no Cloudflare Workers; o feedback vive numa base de dados D1 do Cloudflare.

Adaptado de um kit feito por um colega para um jogo (áreas, textos e caminhos trocados para o RIC).

**Identidade visual:** a do ecrã do RIC (`ric/web/static/style.css`). Fundo azul-noite (`#0b1018` → `#111a28`), ciano dos olhos (`#6ee9ff`) como destaque e botão principal, laranja de alerta (`#ffb35c`) para entregas e erros, cantos de 4–6 px. Marca: os dois olhos ovais (SVG com o mesmo gradiente do rosto) + «RIC» em 800 com tracking largo. Cores em `:root` do `indice_modelo.html`; a página da palavra-passe (`worker.js`) usa as mesmas.

## Onde está cada coisa

| Sítio | O quê |
|---|---|
| `Tools/site/indice_modelo.html` | Aspeto do site; os dados entram no lugar de `/*DADOS*/` |
| `Tools/site/worker.js` | Porta do site: pede a palavra-passe (segredo `SITE_PASSWORD` no Cloudflare) |
| `Tools/site/feedback.js` | API do separador Feedback (D1). Áreas = `FB_AREAS` do modelo |
| `Tools/site/wrangler.jsonc` | Nome do Worker (`provas-ric`) e id da base de dados |
| `Tools/scripts/AutoTeste.ps1` | Corre `py -m pytest tests/ -q` e grava `Provas\AutoTeste\AAAA-MM-DD\pytest.log` |
| `Tools/scripts/GerarIndice.ps1` | Junta tudo e gera `Indice.html` na pasta das provas |
| `Tools/scripts/PublicarSite.ps1` | Copia a pasta das provas e publica no Cloudflare |
| `docs/relatorio/diario/AAAA-MM.md` | Diário: `## AAAA-MM-DD — título` … termina com `---` |
| `docs/relatorio/decisoes.md` | Decisões: `## Dn — título (AAAA-MM-DD)` … `---` |
| `docs/PLANEAMENTO.md` | Subfases das 3 etapas e o estado de cada uma (linhas `\| **1.1** \| Foco \| Estado \|`). O site mostra-as no Início e na Agenda: **atualiza o estado lá**, não no site |

Pasta das provas (fora do git, no OneDrive): `C:\Users\pedro\OneDrive\Documentos\PAP_RIC`

```
agenda.txt               AAAA-MM-DD | texto   ou   AAAA-MM-DD..AAAA-MM-DD | fase   (! = entrega)
funcionalidades.json     pasta, titulo, areas, subfase (ex.: "1.2"), descricao, porque, codigo (relativo a ric/)
Provas/Fotos/AAAA-MM-DD_HH-mm_Nome.png
Provas/Videos/<pasta da funcionalidade>/AAAA-MM-DD_HH-mm_Nome_Limpo.mp4   (ou _Debug.mp4)
Provas/AutoTeste/AAAA-MM-DD/pytest.log
Provas/novidades.txt     (opcional) AAAA-MM-DD HH:mm | commit | resumo
Indice.html              gerado (abre-se com duplo clique)
```

## Depois de cada sessão de trabalho

Na pasta do projeto (`C:\Users\pedro\Desktop\PAP`):

```powershell
$P = "C:\Users\pedro\OneDrive\Documentos\PAP_RIC"
powershell -File Tools\scripts\AutoTeste.ps1   -Pasta $P
powershell -File Tools\scripts\GerarIndice.ps1 -Pasta $P -Projeto .
powershell -File Tools\scripts\PublicarSite.ps1 -Pasta $P
```

Antes: escrever o dia em `docs/relatorio/diario/AAAA-MM.md`, decisões novas em `decisoes.md`, e meter fotos/vídeos em `Provas\`. O site mostra os commits já feitos (fazer commit antes de gerar).

Primeira vez (ou para mudar a palavra-passe): `npx wrangler login` e depois `PublicarSite.ps1 -Pasta $P -NovaPalavraPasse` numa janela do PowerShell. Mínimo 12 caracteres: o site não limita tentativas.

## Regras

- Na pasta das provas e no site **nunca** entram `ric-data/`, `.env`, `ric.db` nem áudio de pessoas. O `PublicarSite.ps1` publica **tudo** o que está na pasta das provas.
- A palavra-passe fica só no Cloudflare (segredo), nunca em ficheiros nem no git.
- Os `.ps1` estão em UTF-8 **com BOM** (PowerShell 5.1). Se os editares, mantém assim.
- Vídeos com mais de 25 MB são recomprimidos com o ffmpeg só na cópia publicada (se o ffmpeg existir); senão ficam de fora.
- O Feedback só funciona no site online; aberto com duplo clique mostra um aviso.
