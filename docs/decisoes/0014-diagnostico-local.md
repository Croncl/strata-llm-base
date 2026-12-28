# 0014 — Diagnóstico local que recomenda o motor, sem instalar

- **Status:** Aceita
- **Data:** 2026-12-28

## Contexto
O usuário tem um segundo computador (Ryzen 7 255, 32 GB, Radeon 780M) e pediu um jeito de o próprio computador dizer a
melhor forma de rodar o modelo. Os motores e suas exigências mudam muito de uma placa para outra.

## Decisão
- `ferramentas/diagnostico.py`, chamado por `bash instalar.sh diagnostico`: lê processador, RAM, disco e placas e mostra
  a recomendação, as alternativas, o que não usar e os avisos.
- Só lê. Não instala, não baixa e não muda nada.
- Só biblioteca padrão. Roda em qualquer Linux, com ou sem NVIDIA.
- As regras ficam no código, com testes; as fontes de cada número, em [COMPARATIVO.md](../COMPARATIVO.md).

## Alternativas consideradas
- Instalar automaticamente o motor indicado: fora da NVIDIA nada foi testado por nós (ADR 0012).
- Só um documento: quem lê teria de descobrir sozinho a placa, a memória que ela alcança e a reserva da BIOS.
- Medir cada motor na máquina e escolher o mais rápido: exigiria dezenas de GB de download antes de qualquer resposta.

## Consequências
- A [0012](0012-so-nvidia-rtx.md) continua: o kit só instala em NVIDIA RTX. O diagnóstico apenas orienta as outras.
- As regras envelhecem com os motores. Ao atualizar o comparativo, atualizar o código e os testes no mesmo commit.
