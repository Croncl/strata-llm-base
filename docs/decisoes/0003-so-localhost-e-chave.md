# 0003 — Servidor só em 127.0.0.1, sempre com chave em arquivo fora do repositório

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
Seção 10.1 do plano: qualquer programa ou site aberto no navegador pode tentar falar com uma API local.

## Decisão
- `strata launch` sempre com `--access local` e `--api-key-env STRATA_API_KEY`.
- A chave é gerada uma vez (`openssl rand -hex 32`) em `~/.config/ia-local/strata.key`, com permissão
  600 e pasta 700. Ela nunca fica no repositório nem no `.env`.
- O script carrega a chave na variável só no momento do `launch` (o próprio `--plan` exige a variável).
- O teste S1 confere as portas 8080 e 8000; o S3 confere que a API recusa pedidos sem chave.

## Alternativas consideradas
- Sem chave no uso local: qualquer processo do usuário leria e usaria o modelo.
- Chave no `.env` do voice2prompt: o `.env` costuma ser copiado e exibido; um arquivo separado vira
  secret do Docker (ADR 0008).

## Consequências
- Todo cliente (voice2prompt, OpenCode, curl) precisa ler o arquivo da chave.
- Para usar do celular: `tailscale serve`, nunca `--access lan` sem necessidade.
