# 0008 — voice2prompt fala com o Strata pela API da OpenAI

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
O voice2prompt usava a API própria do Ollama (`/api/chat`) com o Ollama dentro do Compose.

## Decisão
Registrada no próprio voice2prompt: ADR 0010 (`docs/adr/0010-llm-por-api-openai-no-strata.md`), no
branch `strata`. Em resumo:
- `/v1/chat/completions` com `LLM_BASE_URL`, chave lida de arquivo (secret do Compose) e modelo
  descoberto em `/v1/models`;
- app com `network_mode: host`, escutando só em `127.0.0.1`, validando `Host` e `Origin`, com CSP;
- texto falado enviado ao LLM entre marcadores, como dado.

## Consequências
- O voice2prompt depende de o Strata estar rodando (`./instalar.sh iniciar`).
- Trocar de motor (llama.cpp, Ollama) é mudar `LLM_BASE_URL`.
