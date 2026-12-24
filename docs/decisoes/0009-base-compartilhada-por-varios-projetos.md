# 0009 — Kit como base compartilhada: um servidor, vários projetos

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
O kit nasceu para o voice2prompt. O usuário quer usá-lo como base para outros projetos que usam LLM local
e publicá-lo no GitHub.

## Decisão
- O repositório se chama `strata-llm-base` (antes, `ia_local_moe_strata`).
- O kit cuida de um único servidor por máquina. Os projetos se conectam a ele pela API da OpenAI, com
  endereço, modelo e caminho da chave configuráveis. O passo a passo fica em `docs/CONECTAR.md`.
- Licença MIT para o conteúdo deste repositório. O Strata e o modelo não são distribuídos aqui e seguem
  as licenças deles.
- O README diz na abertura que o kit não é oficial do Strata.

## Alternativas consideradas
- Copiar o kit para dentro de cada projeto: várias cópias para manter, e uma GPU de 6 GB não comporta dois
  servidores.
- Nome sem o motor (`llm-local-base`): sobreviveria a uma troca de motor, mas não ajuda quem procura por
  Strata. O GitHub redireciona os links se for preciso renomear.

## Consequências
- Os projetos dividem uma fila: o servidor atende um pedido por vez (`--parallel 1`).
- Mudar porta, modelo ou contexto aqui afeta todos os projetos conectados.
- Os caminhos locais (`~/.config/ia-local`, `~/.local/share/ia-local`) não mudam de nome, para não quebrar
  instalações existentes.
