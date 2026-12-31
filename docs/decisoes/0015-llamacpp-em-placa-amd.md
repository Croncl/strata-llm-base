# 0015 — llama.cpp como segundo motor, para a Radeon 780M

- **Status:** Aceita
- **Data:** 2026-12-28

## Contexto
O segundo computador do usuário (Ryzen 7 H 255, Radeon 780M) precisa rodar o mesmo modelo, ligado e desligado do mesmo
jeito. O Strata nessa placa é experimental ([COMPARATIVO.md](../COMPARATIVO.md)).

## Decisão
- `MOTOR=llamacpp` no `ia-local.env` faz o `strata.sh` chamar o `scripts/llamacpp.sh`. Painel, atalhos e Cline não mudam.
- O servidor roda como serviço temporário do usuário (`systemd-run --user`, `ia-local-llm`), em 127.0.0.1 e com chave.
- O programa e o modelo são baixados à mão, com hash conferido, pelos passos do COMPARATIVO.md.

## Alternativas consideradas
- Strata compilado com ROCm: experimental nesta placa.
- Ollama: sem chave e sem o controle do engram no SSD.

## Consequências
- Revê a [0012](0012-so-nvidia-rtx.md) só para ligar e desligar: a instalação automática continua só em NVIDIA RTX.
