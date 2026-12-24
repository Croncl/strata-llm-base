# 0001 — Strata como motor e Qwen4-35B-A3B Compact v3 como modelo

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
O notebook tem RTX 4050 com 6 GB de VRAM, 32 GB de RAM e um i5-13420H. Um modelo MoE grande só roda
se parte dos experts ficar na RAM. Avaliação completa: seções 1, 13, 14 e 18 do [PLANO](../PLANO.md).

## Decisão
- Motor: Strata (`Niko1221/Strata`), que divide os experts entre GPU e RAM.
- Modelo: `qwen4-35b-a3b`, pacote `Compact` (v3), contexto 32k, visão desligada, 1 requisição por vez,
  rascunho MTP (padrão do Strata).
- Um só LLM na memória: o Ollama sai da cadeia.

## Alternativas consideradas
- llama.cpp com GGUF (`UD-IQ3_XXS`): fica como plano B (seção 13). Num teste de terceiros o Strata foi
  de 1,3 a 2,3 vezes mais rápido com o mesmo arquivo.
- Modelos densos pequenos (Qwen3.5-4B): cabem inteiros na VRAM; ficam para comparar no ditado (seção 18.6).
- Reescrever o motor em Rust: não acelera; a velocidade depende dos kernels CUDA e da banda da RAM (seção 14).

## Consequências
- Download de cerca de 27,2 GB (o `--plan` do Strata 0.2.41 mediu) e necessidade de driver novo (ADR 0005).
- A velocidade nesta placa não foi medida por ninguém: o teste T3 decide se fica (meta 25 tok/s).
