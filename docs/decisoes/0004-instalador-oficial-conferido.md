# 0004 — Instalador só do repositório oficial, conferido e lido antes de executar

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
O comando de instalação do Strata baixa e já executa. Durante a implantação chegou um link para
`jheide44/Strata`: é um fork sem releases, parado na 0.2.27 e 2.393 commits atrás do oficial.

## Decisão
- Base fixa: `https://github.com/Niko1221/Strata/releases/latest/download` (oficial, não é fork).
- `scripts/instalar_strata.sh` baixa o `install.sh` sem executar, compara o sha256 com o `SHA256SUMS.txt`
  do mesmo release, mostra as linhas sensíveis, oferece a leitura completa e só executa com confirmação.
- Uma cópia de cada instalador executado fica em `~/.local/share/ia-local/instaladores/`.

## O que o instalador 0.2.41 faz (lido em 24/12/2026, sha256 `78dcd25f…`)
Instala só na pasta pessoal (`~/.local/share/strata/terminal/<versão>` e o link `~/.local/bin/strata`),
sem `sudo`. Confere o sha256 do pacote e a assinatura do feed de atualização. Não baixa motor nem modelo.

## Consequências
- Um release com sha256 diferente do `SHA256SUMS.txt` é recusado sem executar nada.
- O motor e o modelo vêm depois, pelo `strata launch`, também assinados.
