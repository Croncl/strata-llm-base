# Conectar outro projeto ao LLM local

Não copie este kit para dentro do seu projeto. O Strata roda **uma vez** na máquina e cada projeto se
conecta a ele pela API da OpenAI. O porquê está na [ADR 0009](decisoes/0009-base-compartilhada-por-varios-projetos.md).

## Os três dados

| O quê | Valor | De onde vem |
|---|---|---|
| Endereço | `http://127.0.0.1:8080/v1` | `STRATA_PORT` em `~/.config/ia-local/ia-local.env` |
| Modelo | `qwen4-35b-a3b-compact` | primeiro item de `GET /v1/models` |
| Chave | conteúdo de `~/.config/ia-local/strata.key` | criada pelo kit no primeiro uso |

No seu projeto, deixe os três configuráveis (por exemplo `LLM_BASE_URL`, `LLM_MODEL` e
`LLM_API_KEY_FILE`). Guarde o **caminho** do arquivo da chave, nunca a chave, no código ou no Git.

## Testar em um minuto

```bash
bash instalar.sh iniciar     # neste kit, se o Strata não estiver rodando

curl http://127.0.0.1:8080/v1/chat/completions \
  -H "Authorization: Bearer $(cat ~/.config/ia-local/strata.key)" \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen4-35b-a3b-compact","max_tokens":200,"reasoning_effort":"none",
       "messages":[{"role":"user","content":"Diga oi em uma frase."}]}'
```

## Python

```python
from pathlib import Path
from openai import OpenAI  # pip install openai

llm = OpenAI(
    base_url="http://127.0.0.1:8080/v1",
    api_key=(Path.home() / ".config/ia-local/strata.key").read_text().strip(),
    timeout=300,  # o pedido pode esperar na fila
)
modelo = llm.models.list().data[0].id

resposta = llm.chat.completions.create(
    model=modelo,
    max_tokens=500,
    reasoning_effort="none",
    messages=[{"role": "user", "content": "Explique o que é um modelo MoE em 2 frases."}],
)
print(resposta.choices[0].message.content)
```

## Cliente pronto para copiar

[exemplos/cliente.py](../exemplos/cliente.py) é um arquivo só, sem dependências. Ele lê a chave, descobre o modelo,
espera na fila, transforma falhas em mensagens claras e confere respostas em JSON. Copie-o para o seu projeto:

```python
from cliente import LLM, ErroLLM, citacao_existe

llm = LLM()                     # ou LLM_BASE_URL, LLM_MODEL e LLM_API_KEY_FILE no ambiente
try:
    print(llm.perguntar("Quanto é 17 x 23 + 144 / 12?"))
    pessoa = llm.json("Extraia: Ana, 31 anos.", {
        "type": "object",
        "properties": {"nome": {"type": "string"}, "idade": {"type": "integer"}},
        "required": ["nome", "idade"],
    })
except ErroLLM as erro:
    print(erro)                 # mensagem que pode ir para a tela
```

## Quanto raciocínio pedir

O campo `reasoning_effort` muda muito o resultado. A conta `17 x 23 + 144 / 12` (403), 4 vezes em cada modo:

| Valor | Acertos | Tempo médio | Use para |
|---|---|---|---|
| `none` | 0 de 4 | 0,3 s | reescrever, resumir e formatar um texto que você enviou |
| `low` | 4 de 4 | 1,4 s | padrão para perguntas, extração, contas e código simples |
| `medium` | 4 de 4 | 2,6 s | problemas com vários passos |

**O raciocínio conta no `max_tokens`.** Com limite de 300 num texto de 7.500 tokens, uma resposta voltou vazia; com
2000, deu certo. Use um limite folgado e trate `finish_reason: "length"` como erro.

## O que funciona

Conferido em 24/12/2026 com o Strata 0.2.41:

| Recurso | Situação |
|---|---|
| Conversa (`/v1/chat/completions`) | funciona |
| Resposta aos poucos (`stream: true`) | funciona |
| Resposta em JSON com formato fixo (`response_format` com `json_schema`) | funciona |
| Desligar o raciocínio (`reasoning_effort: "none"`) | funciona; sem esse campo, o modelo raciocina antes de responder e gasta mais tokens |
| Embeddings (`/v1/embeddings`) | **não funciona** (404): use outro serviço |
| API própria do Ollama (`/api/chat`) | **não funciona** (404): veja abaixo |

## Vindo do Ollama

| No Ollama | Aqui |
|---|---|
| `POST http://localhost:11434/api/chat` | `POST http://127.0.0.1:8080/v1/chat/completions` |
| sem chave | cabeçalho `Authorization: Bearer <chave>` |
| resposta em `message.content` | resposta em `choices[0].message.content` |
| `format: {esquema}` | `response_format: {"type": "json_schema", "json_schema": {"name": "...", "schema": {esquema}}}` |
| `options.num_predict` | `max_tokens` |
| `options.num_ctx` por pedido | fixo no servidor: `STRATA_CONTEXT` |

O Ollama também aceita a API da OpenAI (`http://localhost:11434/v1`). Um projeto que usa `/v1` troca de
um para o outro só mudando a configuração.

Os dois disputam a memória da placa de vídeo. Antes de iniciar o Strata, descarregue o modelo do Ollama
(`ollama stop NOME`).

## Projeto em Docker

Dentro de um container, `127.0.0.1` é o próprio container, não o computador. No Linux, use a rede do host
e monte a chave como segredo, sem abrir o Strata para a rede:

```yaml
services:
  app:
    network_mode: host        # faça o app escutar só em 127.0.0.1
    environment:
      LLM_BASE_URL: http://127.0.0.1:8080/v1
      LLM_API_KEY_FILE: /run/secrets/llm_api_key
    secrets: [llm_api_key]

secrets:
  llm_api_key:
    file: ${HOME}/.config/ia-local/strata.key
```

## Cuidados

- **Um pedido por vez.** O servidor sobe com `--parallel 1`. Se dois projetos pedirem juntos, o segundo
  espera. Use um tempo limite folgado (300 s) e mostre na tela que está processando.
- **Contexto de 32 mil tokens**, somando pergunta e resposta. Corte ou resuma textos maiores.
- **Texto de fora é dado, não ordem.** Páginas, e-mails e arquivos podem trazer instruções maliciosas.
  Separe-os das suas instruções e não execute o que o modelo devolver sem conferir.
- **Não chame o LLM direto do navegador.** A chave ficaria exposta na página. Passe pelo seu servidor.
- **O Strata pode estar desligado.** `GET http://127.0.0.1:8080/health` responde quando ele está pronto.

## Ir além de perguntas soltas

Arquivos maiores que o contexto, busca em documentos, memória e ferramentas: veja [IDEIAS.md](IDEIAS.md).

## Exemplo completo

Acrescente a porta do seu projeto em `PORTAS_APPS`, no `~/.config/ia-local/ia-local.env`, para o
`bash instalar.sh seguranca` conferir se ela só aceita conexões deste computador.

O [voice2prompt](https://github.com/Croncl/voice2prompt) foi adaptado seguindo este guia: configuração por
variáveis, chave lida de arquivo, resposta em JSON e aviso na tela quando o LLM não responde.
