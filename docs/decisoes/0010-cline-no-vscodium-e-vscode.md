# 0010 — Cline como integração com o VSCodium e o VS Code

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
O usuário quer usar o Strata dentro do VSCodium e do VS Code. O VSCodium instala extensões pelo Open VSX, não
pelo Marketplace da Microsoft.

## Decisão
- Extensão Cline (`saoudrizwan.claude-dev`), ligada à API da OpenAI do Strata.
- Um passo opcional do kit, `bash instalar.sh editor`, instala a extensão (perguntando antes) e grava a
  configuração com `ferramentas/configurar_cline.py`.
- O script preserva outros provedores, guarda cópia do que altera e não troca o provedor em uso sem
  `--substituir`.

## Alternativas consideradas
- Roo Code: encerrado em 15/05/2026 (última versão, 3.54.0).
- Continue: encerrado em junho de 2026.
- `strata connect cline --write`: grava `~/.cline/strata-provider.json`, arquivo que não aparece no código do
  Cline 4.1.30.
- Só documentar a configuração manual: são sete campos, e errar o contexto só aparece no meio de uma tarefa.

## Consequências
- O kit depende do formato dos arquivos do Cline (`version: 1`). Se mudar, o script para sem alterar nada, e a
  configuração à mão continua valendo.
- A chave da API passa a existir também em `~/.cline` (permissão 600). Se trocar a chave, rode o passo de novo.
- A configuração pode ficar sem a chave: em 24/12/2026 o `providers.json` foi regravado depois do script, sem
  `apiKey` e com um cabeçalho extra, e o Strata respondia 401. O guia ensina a conferir os campos à mão.
- O agente altera arquivos e roda comandos: a aprovação automática deve ficar desligada (plano, seção 10.6).
