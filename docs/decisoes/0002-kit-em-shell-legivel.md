# 0002 — Kit em scripts shell legíveis, sem executável binário

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
O usuário pediu algo que facilitasse a instalação por outras pessoas, como um executável.

## Decisão
- Um ponto de entrada, `instalar.sh`, com menu e passos nomeados (`verificar`, `strata`, `plano`,
  `iniciar`, `testar`, `seguranca`).
- Cada passo é um script curto em `scripts/`, com funções comuns em `scripts/lib.sh`.
- O `instalar.sh` chama os sub-scripts com `bash`, para funcionar também em discos sem permissão de
  execução (exFAT, NTFS). O bit de execução fica registrado no Git (`git update-index --chmod=+x`).
- Nada pede `sudo` sem dizer; o que precisa de administrador (driver, firewall) fica documentado para
  a pessoa fazer.

## Alternativas consideradas
- Executável empacotado (PyInstaller, AppImage): esconderia o que faz. O kit exige ler o instalador do
  Strata antes de executar (ADR 0004); exigir menos do próprio kit seria incoerente.
- Ansible ou Makefile: mais uma dependência para quem só quer instalar.

## Consequências
- Só Linux. No Windows, a pessoa usa o instalador do próprio Strata.
- CI roda `shellcheck` em todos os scripts.
