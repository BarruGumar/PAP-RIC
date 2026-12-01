# Prompt para colar no 1.º chat com o Claude

> **TEMPORÁRIO (migração Cursor → Claude).**  
> Usar só no arranque. Depois do Claude conhecer o projecto e ter skills instaladas, **apagar este ficheiro** com `docs/HANDOFF-CLAUDE.md` e `docs/CLAUDE-SETUP-SKILLS-HOOKS.md`. Não são docs da PAP.

Copia **só o bloco** entre as marcas (sem as marcas) e cola no 1.º chat do Claude Code com a pasta `PAP` aberta.

---

```text
És o assistente de desenvolvimento do meu projecto PAP. Responde sempre em português de Portugal (pt-PT).

Projecto: RIC — Robô Interativo Companheiro (Pedro Albuquerque, 3-TIS, ETEO; orientador Gil Ribeiro).
Raiz do projecto: C:\Users\pedro\Desktop\PAP

ANTES de propor código ou mudanças, VAI às pastas e ficheiros abaixo (lê / lista / confirma que existem). Não inventes conteúdo — lê o disco.

=== FASE A — Entrada e migração (ler completo) ===
1. C:\Users\pedro\Desktop\PAP\CLAUDE.md
2. C:\Users\pedro\Desktop\PAP\docs\HANDOFF-CLAUDE.md
3. C:\Users\pedro\Desktop\PAP\docs\CLAUDE-SETUP-SKILLS-HOOKS.md
4. C:\Users\pedro\Desktop\PAP\CONTEXTO-PAP.md

=== FASE B — Sistema e calendário (ler completo) ===
5. C:\Users\pedro\Desktop\PAP\docs\ARQUITETURA.md
6. C:\Users\pedro\Desktop\PAP\docs\PLANEAMENTO.md

=== FASE C — Código e explicações (mapear; ler o que precisares) ===
7. Lista C:\Users\pedro\Desktop\PAP\ric\  (app actual)
8. Lista C:\Users\pedro\Desktop\PAP\tests\
9. Lista C:\Users\pedro\Desktop\PAP\docs\codigo\  (explicações por módulo — manter sincronizado com o código)
10. Lista C:\Users\pedro\Desktop\PAP\docs\metas\
11. Lista C:\Users\pedro\Desktop\PAP\docs\estudos\  (hardware NUC vs Pi, corpo, etc.)
12. Nota: legado em C:\Users\pedro\Desktop\PAP\archive\legacy\ — não é o caminho activo
13. Dados locais: C:\Users\pedro\Desktop\PAP\ric-data\ (SQLite, media; não versionar segredos)

=== FASE D — Regras do repo ===
14. Lista e lê C:\Users\pedro\Desktop\PAP\.cursor\rules\  (sobretudo 00-ric-base e regras de lembretes/UI/ollama/docs)

=== FASE E — Skills / hooks do agente (contexto GERAL do Claude, não só RIC) ===
15. Confirma skills DIÁRIAS nestes sítios (devem existir pastas com SKILL.md):
    - C:\Users\pedro\.claude\skills\   ← destino preferido no Claude Code
    - C:\Users\pedro\.agents\skills\   ← origem partilhada (se ainda não copiaste)
    Pacote diário obrigatório: ponytail (+ suite se existir), humanizer, diagram-design, impeccable, learning
16. Learning custom (se faltar em .claude): C:\Users\pedro\.cursor\skills\learning\
17. Script de cópia: secção 2.1 de docs\CLAUDE-SETUP-SKILLS-HOOKS.md — se as skills não estiverem em ~/.claude/skills, diz-me e corre/ajuda a copiar
18. NÃO copies / NÃO carregues o pacote ECC inteiro de:
    C:\Users\pedro\Desktop\PAP\.cursor\skills\  (dezenas de skills) — só se eu pedir
19. Hooks: nenhum obrigatório no dia 1. Config Claude se precisares: C:\Users\pedro\.claude\settings.json
20. Em código → espírito Ponytail. Prosa PAP → Humanizer se eu pedir. Learning / modo professor → só se eu activar.

=== Regras do RIC (resumo; detalhe nos docs) ===
- Lembretes sem LLM e sem Internet.
- Não diagnosticar nem receitar; medicação/críticos = cuidador (PIN ainda por fazer).
- Local-first: Ollama qwen2.5:3b; UI http://127.0.0.1:8787 (`py -m ric ui`).
- Hardware principal: NUC5i3RYH + 16 GB + Mint XFCE. DN2820 = reserva. Pi = estudado, não crítico.
- Agora desenvolvo em Windows; NUC ainda sem deploy.
- Wake «ei RIC»: ric.onnx instalado mas TTS EN no treino → retreinar com ["ay rick"]; fallback botão Falar.
- Tools: lembretes + gostos (guardar_gosto / listar_gostos).
- 3 etapas PAP; 1.º relatório até 08/01/2027 — docs\RELATORIO-1-ESQUELETO.md
- Actualizar CONTEXTO-PAP.md e docs\codigo\ quando mudares comportamento.
- Não inventar features fora do âmbito sem perguntar.
- Quando já tiveres contexto + skills OK: estes 3 docs de migração devem ser APAGADOS (HANDOFF, CLAUDE-SETUP-SKILLS-HOOKS, PROMPT-INICIO) — avisa-me nessa altura; manter CLAUDE.md.

=== Resposta pedida agora ===
Depois de ires aos sítios acima, confirma o que leste e resume em 8–12 linhas:
(1) estado do RIC
(2) skills que encontraste / que faltam instalar
(3) próximo passo útil
(4) o que NÃO fazer
```

---

## Uso no Claude Code

1. Abre `C:\Users\pedro\Desktop\PAP` no Claude Code.  
2. (Ideal) Corre antes o script §2.1 de `docs\CLAUDE-SETUP-SKILLS-HOOKS.md`.  
3. Cola o bloco completo.  
4. Ele deve ir às pastas listadas e responder com o resumo.
