# 0006 — Medição de velocidade só com a biblioteca padrão, gravada em CSV

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
Os testes T2, T3, T7, V7 e M2 pedem o tempo até o 1º token, o tempo total e os tok/s, comparando
configurações e motores (Strata x llama.cpp).

## Decisão
- `ferramentas/medir.py` usa só a biblioteca padrão do Python (urllib), com streaming e
  `stream_options.include_usage` para ter tokens exatos. Sem `usage`, conta os pedaços e marca "aprox.".
- Conta também o raciocínio (`reasoning_content`) como saída, para o 1º token não esconder o "pensamento".
- Cada execução vira uma linha em `resultados/medicoes.csv` (fora do Git), com um rótulo livre.

## Alternativas consideradas
- `strata` ou benchmarks do próprio motor: não servem para comparar com o llama.cpp do mesmo jeito.
- Biblioteca `openai`: mais uma dependência para um script de 200 linhas.

## Consequências
- Funciona com qualquer servidor compatível com a API da OpenAI.
- A leitura do prompt (tok/s) é aproximada: o tempo até o 1º token inclui a fila e a rede local.
