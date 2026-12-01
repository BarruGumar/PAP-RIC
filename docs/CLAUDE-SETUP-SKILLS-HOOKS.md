# Setup Claude Code — skills, regras, hooks e extras (fora só do código RIC)

> **TEMPORÁRIO (migração Cursor → Claude).**  
> Depois do Claude ter skills instaladas + contexto do projeto absorvido (`CONTEXTO-PAP.md`, `docs/ARQUITETURA.md`, `docs/PLANEAMENTO.md`, código), **apagar este ficheiro** e os outros de migração:
> - `docs/CLAUDE-SETUP-SKILLS-HOOKS.md` (este)
> - `docs/HANDOFF-CLAUDE.md`
> - `docs/PROMPT-INICIO-CLAUDE.md`  
> Manter `CLAUDE.md` (entrada permanente do agente). Tirar links a estes docs em `CLAUDE.md` e `CONTEXTO-PAP.md` quando apagares.

**Data:** 2026-12-01  
**Para:** Pedro, ao mudar Cursor → Claude Code (ou Claude no browser + project knowledge).

Isto **não** é o contexto do RIC (isso está em `HANDOFF-CLAUDE.md`).  
Isto é o **ambiente de trabalho do agente**: skills, regras do repo, e o que vale a pena instalar no Claude para não perder o que tinhas no Cursor.

---

## 0. Ordem recomendada (30–60 min)

1. Instalar **Claude Code** e abrir a pasta `C:\Users\pedro\Desktop\PAP`.  
2. Confirmar que lê `CLAUDE.md` + `docs/HANDOFF-CLAUDE.md`.  
3. Instalar o **pacote diário de skills** (secção 2) em `~/.agents/skills/` **ou** `~/.claude/skills/`.  
4. Copiar a skill **learning** (secção 2.2) — é custom do Pedro.  
5. (Opcional) Ligar **ECC** só se quiseres o pacote grande; senão **não** copies as 50+ skills do `.cursor/skills` do PAP.  
6. Colar o prompt de [`PROMPT-INICIO-CLAUDE.md`](PROMPT-INICIO-CLAUDE.md).

Caminhos Windows típicos:

| O quê | Onde |
|---|---|
| Skills partilhadas (Cursor + Claude) | `C:\Users\pedro\.agents\skills\` |
| Skills só Claude Code | `C:\Users\pedro\.claude\skills\` |
| Skills Cursor (user) | `C:\Users\pedro\.cursor\skills\` |
| Skills ECC no PAP (muitas) | `C:\Users\pedro\Desktop\PAP\.cursor\skills\` |
| Regras do RIC | `C:\Users\pedro\Desktop\PAP\.cursor\rules\` |
| Config Claude | `C:\Users\pedro\.claude\settings.json` |

No Claude Code, uma skill = pasta com `SKILL.md` (Agent Skills Standard).  
Podes **copiar** pastas de `~/.agents/skills\` para `~/.claude\skills\` se o runtime só olhar para a pasta Claude.

---

## 1. O que tinhas no Cursor (inventário)

### 1.1 Pacote diário (obrigatório para o fluxo PAP)

Já instalado em `~/.agents/skills\` (global):

| Skill | Pasta | Origem / notas | Quando usar |
|---|---|---|---|
| **Ponytail** | `ponytail` (+ `ponytail-help`, `ponytail-review`, `ponytail-audit`, `ponytail-debt`, `ponytail-gain`) | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | Quase todo o código: mudança mínima e completa |
| **Humanizer** | `humanizer` | [blader/humanizer](https://github.com/blader/humanizer) | Textos PAP, e-mails ao professor, relatório |
| **Diagram Design** | `diagram-design` | skill de diagramas HTML/SVG (editorial) | Novos diagramas em `docs/design/` |
| **Impeccable** | `impeccable` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | UI kiosk / a11y / polish visual |

### 1.2 Skills Cursor user (copiar para Claude)

Em `~/.cursor/skills\`:

| Skill | Pasta | Notas |
|---|---|---|
| **Learning** (`/learning`) | `learning` | **Custom** — modo professor + `TODO(human)`. Criada para a PAP. **Tem de ser copiada** (não está no GitHub público como as outras). |
| **Grill Me** | `grill-me-cursor` | Entrevista dura a planos; opcional |

### 1.3 Pacote ECC / marketplace no projecto PAP (opcional, pesado)

Em `PAP\.cursor\skills\` há **dezenas** de skills (tdd-workflow, verification-loop, ecc-guide, council, eval-harness, …).  
Vieram do ecossistema **ECC / Cursor skills** no repo.

**Recomendação:** no Claude **não instales tudo**. Context window explode.  
Se quiseres ECC no Claude Code, usa o instalador oficial ECC / profile mínimo — não copies a pasta inteira à mão.

Só vale a pena trazer para o dia a dia RIC se fores usar de verdade:

- `tdd-workflow` / testes  
- `verification-loop`  
- `documentation-lookup`  
- `git-workflow`  

O resto fica em **biblioteca** (instalar quando precisares).

### 1.4 Regras do repo (não são “skills”, mas o Claude deve respeitar)

Em `PAP\.cursor\rules\` — no Claude Code podes espelhar como instruções em `CLAUDE.md` (já resumido) ou `.claude/rules` se o teu setup o suportar:

| Ficheiro | Tema |
|---|---|
| `00-ric-base.mdc` | pt-PT, CONTEXTO, local-first, ética, Mint, paths |
| `10-backend-lembretes.mdc` | SQLite, lembretes offline |
| `20-llm-ollama.mdc` | Ollama / tools / sem médico |
| `30-ui-tablet.mdc` | UI kiosk / touch |
| `40-documentacao-pap.mdc` | Docs PAP |
| `50-explicacoes-codigo.mdc` | Manter `docs/codigo/` |
| `front-end-cursor-rules.mdc` | Front (menos crítico: UI é HTML/CSS, não React) |
| + regras ECC comuns | testing 80%, security, git, agents — usar com critério |

### 1.5 Hooks

No setup actual do Pedro **não há** `hooks.json` do projecto PAP a forçar qualidade no Cursor.  
No Claude Code podes acrescentar depois (ex. format on save, bloquear commit com segredos). **Não é obrigatório** no dia 1.

Há `~/.claude/settings.json` com permissões/histórico de outros projectos — não misturar com o RIC sem rever.

### 1.6 Outras skills que viste na lista Instagram (e o que ficou de fora)

Avaliadas na altura; **não** entraram no pacote diário:

| Skill | Veredicto para o RIC |
|---|---|
| Hallmark, Taste, UI/UX Pro Max | Sobreposição com Impeccable; não instalar todas |
| Last 30 Days, Scrapling | Pesquisa/web — só se precisares |
| REA | Niche |

---

## 2. Como instalar no Claude Code

### 2.1 Atalho: reutilizar o que já tens

No PowerShell:

```powershell
# Criar pasta de skills do Claude Code
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null

# Copiar pacote diário já instalado
$src = "$env:USERPROFILE\.agents\skills"
$dst = "$env:USERPROFILE\.claude\skills"
foreach ($name in @(
  "ponytail","ponytail-help","ponytail-review","ponytail-audit","ponytail-debt","ponytail-gain",
  "humanizer","diagram-design","impeccable"
)) {
  if (Test-Path "$src\$name") {
    Copy-Item -Recurse -Force "$src\$name" "$dst\$name"
    Write-Host "OK $name"
  } else {
    Write-Host "FALTA $name em .agents\skills — clonar do GitHub"
  }
}

# Learning (custom Cursor)
Copy-Item -Recurse -Force "$env:USERPROFILE\.cursor\skills\learning" "$dst\learning"
Write-Host "OK learning"

# Opcional
if (Test-Path "$env:USERPROFILE\.cursor\skills\grill-me-cursor") {
  Copy-Item -Recurse -Force "$env:USERPROFILE\.cursor\skills\grill-me-cursor" "$dst\grill-me-cursor"
}
```

Se `~/.agents/skills` estiver vazio noutra máquina, clona:

```powershell
cd $env:USERPROFILE\.claude\skills
git clone https://github.com/DietrichGebert/ponytail.git ponytail-tmp
# Mover só as pastas de skill necessárias para fora do clone, ou seguir o README do repo

git clone https://github.com/blader/humanizer.git humanizer
git clone https://github.com/pbakaus/impeccable.git impeccable
# diagram-design: copiar de outra máquina ou do backup PAP / .agents
```

**Learning:** se não tiveres `~\.cursor\skills\learning`, copia do backup ou pede ao Claude para recriar a partir de `docs/CLAUDE-SETUP-SKILLS-HOOKS.md` §2.2 (resumo) + o ficheiro antigo se existir no OneDrive/git.

### 2.2 Learning — o que a skill faz (para recriar se precisares)

- Modo professor: boilerplate pela IA; decisões com `TODO(human)`.  
- Uma pergunta de cada vez; só corrige depois do aluno tentar.  
- Combinar com Ponytail.  
- Desligar com «faz tu» quando quiseres velocidade.  
- Ficheiro completo actual: `C:\Users\pedro\.cursor\skills\learning\SKILL.md` — **copia essa pasta**.

### 2.3 Verificar

No Claude Code, pede:

> Lista as skills disponíveis. Confirma ponytail, humanizer, diagram-design, impeccable, learning.

Ou inspecciona `~/.claude/skills/*/SKILL.md`.

---

## 3. Como pedir ao Claude (equivalente aos /comandos)

| No Cursor | No Claude (pedido em linguagem natural) |
|---|---|
| `/ponytail` | «Usa Ponytail: mudança mínima e completa.» |
| `/learning` | «Modo learning/professor: eu faço os TODO(human).» |
| Humanizer | «Humaniza este texto (sem mudar o conteúdo).» |
| Diagram Design | «Faz um diagrama HTML/SVG em docs/design/…» |
| Impeccable | «Audita/polir a UI kiosk com Impeccable.» |

Podes também dizer no arranque da sessão:

> Skills activas por defeito neste projecto: Ponytail em código; Humanizer em prosa PAP; Learning só se eu pedir.

---

## 4. Project knowledge (Claude.ai / Projects)

Se usares **Claude Projects** (web) em vez de Claude Code:

1. Faz upload (ou cola) destes ficheiros:  
   `CLAUDE.md`, `docs/HANDOFF-CLAUDE.md`, `CONTEXTO-PAP.md`, `docs/PLANEAMENTO.md`, `docs/ARQUITETURA.md`, este ficheiro.  
2. Custom instructions = bloco de [`PROMPT-INICIO-CLAUDE.md`](PROMPT-INICIO-CLAUDE.md).  
3. Skills de código (Ponytail, etc.) **só funcionam bem no Claude Code** com pastas `SKILL.md`; no web resume o espírito nas instructions.

---

## 5. Checklist «já tenho o mesmo poder»

- [ ] Claude Code abre `PAP` e vê `CLAUDE.md`  
- [ ] Leu `HANDOFF-CLAUDE.md`  
- [ ] Skills em `~/.claude/skills\`: ponytail*, humanizer, diagram-design, impeccable, learning  
- [ ] Sabe que ECC completo é opcional  
- [ ] Sabe regras RIC (pt-PT, lembretes offline, ética, NUC, wake `ay rick`)  
- [ ] Não inventa BackOffice/locomoção sem perguntar  

---

## 6. Manutenção

Quando instalares uma skill nova no Claude, anota aqui uma linha (data + nome + para quê).  
Actualiza também `CONTEXTO-PAP.md` §3.1 se o workflow mudar.
