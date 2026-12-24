# 0005 — Driver NVIDIA 580.65+, trocado à mão com volta atrás documentada

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
O Debian 13 traz o driver 550; a máquina tem o 550.163.01. O feed assinado do Strata (motor 0.1.93)
exige 580.65+ para o motor CUDA 13 e 575.51+ para o CUDA 12. Com o 550, o `strata update --check`
responde "the feed has no engine for this PC".

## Decisão
- Alvo: driver 580.65 ou mais novo, do repositório oficial da NVIDIA (`nvidia-open`).
- O kit não troca o driver sozinho: `scripts/verificar.sh` acusa a falha e [DRIVER.md](../DRIVER.md)
  explica a troca e a volta atrás.
- O modelo pode ser baixado antes da troca; o `launch` baixa e para sem motor. Foi o que aconteceu em
  24/12/2026: modelo pronto, motor ausente.
- O `launch` sai com código 0 mesmo sem subir o servidor; por isso `./instalar.sh iniciar` confere o
  `/health` depois e falha com a explicação.

## Alternativas consideradas
- Motor CUDA 12 (`--cuda 12`): também exige 575.51+, então não evita a troca.
- Automatizar com `sudo apt`: trocar driver pode deixar a sessão gráfica sem abrir; precisa de alguém
  na frente da máquina, com o console de texto à mão.

## Consequências
- Nenhum teste do motor (T1 a T10) roda antes da troca.
