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

## Base do branch
O branch `strata` parte da cópia local mais atual do voice2prompt (`~/Documentos/Projetos/voice2prompt`,
`main` em `c2f8d5e`, 2 commits à frente do GitHub), escolhida pelo usuário em 24/12/2026. Ele fica num
worktree em `~/Documentos/Projetos/voice2prompt-strata`. Os commits locais tornavam o Ollama opcional
por perfil do Compose; com o Strata o Ollama sai, e o passo a passo do README foi mantido, adaptado.

## Consequências
- O voice2prompt depende de o Strata estar rodando (`./instalar.sh iniciar`).
- Trocar de motor (llama.cpp, Ollama) é mudar `LLM_BASE_URL`.
- Pendente: o botão "Fechar" (ainda não commitado na `main` local) descarrega o modelo pela API do Ollama
  (`/api/generate` com `keep_alive: 0`) e usa `config.OLLAMA_URL`, que não existe no branch `strata`. Ao
  juntar, ele precisa de outro jeito de liberar a memória (o container não controla o Strata; parar o
  motor é `./instalar.sh parar` no kit).
