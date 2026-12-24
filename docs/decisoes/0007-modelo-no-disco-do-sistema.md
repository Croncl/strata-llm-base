# 0007 — Arquivos do modelo na pasta padrão do Strata, fora do disco exFAT

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
O projeto fica em `/mnt/MeuBox_XRay`, uma partição exFAT (sem permissões Unix nem links simbólicos).
A pasta pessoal fica em ext4 no mesmo SSD NVMe, com 186 GB livres.

## Decisão
- Modelo, motor e Terminal do Strata ficam no padrão: `~/.local/share/strata/` (`Strata-data/` para os
  modelos). O kit não passa `--data-dir`.

## Alternativas consideradas
- `--data-dir` no exFAT, que tem 509 GB livres: o Strata usa links e preparo de arquivos que dependem de
  um sistema de arquivos Unix; o ganho de espaço não compensa o risco.

## Consequências
- 31 GB na partição do sistema (medido em 24/12/2026: o `--plan` previa 27,2 GB; o Strata também baixa o
  leitor de imagens, 0,9 GB, mesmo com `--vision off`, e prepara os dados para o motor). Para mudar
  depois: `strata models move`.
