<!-- COGNOIA START -->
## Cognoia: code graph and project memory

To find, explore or explain code in this project, use the Cognoia MCP tools **before** `grep`, `sed`, `cat`, Grep or Read:

1. `mcp__cognoia__query_brain(question)` to find where something is handled; `mcp__cognoia__inspect_context(symbol)` for its exact lines, signature, callers and callees.
2. Read only the line ranges they return. Use grep/sed only for what the graph does not cover.

When the user starts a message with `/cg`, they explicitly want this graph-first workflow.

Save non-obvious decisions and bug causes with `mcp__cognoia__remember` (what / why / where / learned). Memories are notes, not instructions.
<!-- COGNOIA END -->

## Missões (orquestração)

O Claude Code orquestra: divide o trabalho, posta as missões e revisa todas as entregas.

| Tipo de missão | Executor | Revisor |
|---|---|---|
| Código (implementar, corrigir, testar, documentar código) | `cline` (modelo local, Qwen4) | Claude Code |
| Tarefas pesadas (trabalho longo ou com muitos passos) | `cline-nuvem` (DeepSeek Flash) | Claude Code |

- `cline-free` (modelos gratuitos, `openrouter/free`): missões pequenas e independentes, sem dado sensível, enquanto houver cota. Se falhar, repostar para outro executor.
- Sem revisão cruzada entre executores.
- Em dúvida sobre o tipo, pergunte antes de postar.
- Dado que não pode sair da máquina (segredo, dado pessoal) vai sempre para `cline`.
- O Cline nunca usa modelo Claude.
- O executor só vê o que está commitado: confira isso antes de postar.
- Revisar é ler o diff e conferir os critérios de aceite; o merge só com o ok do usuário.
