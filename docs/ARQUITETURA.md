# Arquitetura

Visão técnica de como as peças se ligam (a versão simples está no [README](../README.md)). O porquê de cada escolha está nas
[decisões](decisoes/README.md); o plano completo, em [PLANO.md](PLANO.md).

## Visão geral

```mermaid
flowchart LR
  subgraph Navegador
    UI[Página do voice2prompt<br/>digitar ou falar]
  end
  subgraph Docker["Container voice2prompt (rede do host)"]
    APP[FastAPI 127.0.0.1:8000]
    STT[faster-whisper<br/>CPU, int8]
  end
  subgraph Host["Pasta pessoal (~/.local/share/strata)"]
    STRATA[Strata 127.0.0.1:8080/v1<br/>--access local, chave]
    MODEL[(Qwen4-35B-A3B Compact v3<br/>+ n-gramas + MTP)]
  end
  KEY[[~/.config/ia-local/strata.key<br/>600]]
  KIT[Kit strata-llm-base<br/>instalar.sh, testes, medir.py]

  UI -- áudio e texto --> APP
  APP --> STT
  APP -- /v1/chat/completions + Bearer --> STRATA
  STRATA --- MODEL
  KEY -. secret do Compose .-> APP
  KEY -. STRATA_API_KEY .-> STRATA
  KIT -- instala, inicia, mede --> STRATA
```

```text
Navegador (digitar ou falar)
   -> voice2prompt :8000 (127.0.0.1) -> faster-whisper (CPU)
   -> Strata :8080/v1 (127.0.0.1, chave) -> Qwen4-35B-A3B
      GPU (6 GB): camadas comuns e experts mais usados
      RAM (32 GB): os demais experts
      SSD: tabela de n-gramas (PLE)
```

## Componentes

| Componente | Onde fica | Quem cuida | Estado (24/12/2026) |
|---|---|---|---|
| Kit (`instalar.sh`, `scripts/`) | este repositório | este repositório | pronto; T1 a T3, S1 e S3 passaram |
| Strata Terminal 0.2.41 | `~/.local/share/strata/terminal/`, link em `~/.local/bin/strata` | `./instalar.sh strata` | instalado |
| Motor do Strata (CUDA 13) | `~/.local/share/strata/components/` | `strata launch` | 0.1.93 instalado (648 MB), com o driver 620.70.10 |
| Modelo Compact v3 (31 GB no disco) | `~/.local/share/strata/Strata-data/models/` | `strata launch` | baixado, conferido e preparado (24/12/2026) |
| Configuração do kit | `~/.config/ia-local/ia-local.env` (600) | criado no 1º uso | criado |
| Chave da API | `~/.config/ia-local/strata.key` (600) | criada no 1º `plano`/`iniciar` | criada |
| Cópias dos instaladores | `~/.local/share/ia-local/instaladores/` | `scripts/instalar_strata.sh` | 0.2.41 guardado |
| Logs do kit | `~/.local/share/ia-local/logs/` | quem roda em segundo plano | — |
| Medições | `resultados/medicoes.csv` (fora do Git) | `ferramentas/medir.py` | T2 e T3: média de 27,9 tok/s |
| voice2prompt | `~/Documentos/Projetos/voice2prompt-strata` (branch `strata`, ADR 0008) | `docker compose` | rodando; rascunho gerado pelo Strata; não publicada |
| Cline (extensão do VSCodium e do VS Code, ADR 0010) | configuração em `~/.cline/data/settings/` (600) | `bash instalar.sh editor` | opcional; ver [EDITOR.md](EDITOR.md) |
| Whisper `small` e `large-v3-turbo` (2,1 GB) | volume Docker `voice2prompt_models` | 1º uso do app; `large-v3-turbo` baixado à mão (revisão `0a363e91`) | os dois carregam sem internet (24/12/2026) |
| Atalhos, painel e início automático (ADRs 0011 e 0013) | `strata-llm-base.desktop` na área de trabalho, `~/.local/share/applications/strata-llm-base-*.desktop`, `~/.config/autostart/strata-llm-base.desktop` | `bash instalar.sh atalhos`, `autoiniciar` | opcionais |
| Cliente de exemplo | `exemplos/cliente.py` | cada projeto copia o seu | testado com o servidor real |

## Portas e limites de confiança

| Porta | Processo | Escuta em | Proteção |
|---|---|---|---|
| 8080 | Strata (API e monitor) | 127.0.0.1 | chave obrigatória (`--api-key-env`) |
| 8000 | voice2prompt (`PORT` no `.env`) | 127.0.0.1 | `Host` e `Origin` validados, CSP, sem login (por isso só local) |

- Nada escuta em `0.0.0.0`. O teste S1 (`./instalar.sh seguranca`) confere.
- O texto ditado ou colado é **dado**: vai ao LLM entre marcadores e volta à tela por `textContent`.
- O modelo não tem ferramentas no ditado. No editor, o Cline lê e altera arquivos e roda comandos:
  a aprovação automática deve ficar desligada (seção 10.6 do plano).

## Vários projetos, um servidor

Cada projeto se conecta ao mesmo Strata pela API da OpenAI ([CONECTAR.md](CONECTAR.md),
[ADR 0009](decisoes/0009-base-compartilhada-por-varios-projetos.md)). O servidor atende um pedido por vez
(`--parallel 1`): os outros esperam na fila.

## Peças do kit

```mermaid
flowchart LR
  I[instalar.sh<br/>menu e passos] --> V[verificar.sh<br/>confere o computador]
  I --> D[ferramentas/diagnostico.py<br/>recomenda o motor,<br/>só lê]
  I --> S[instalar_strata.sh<br/>baixa e confere o Strata]
  I --> C[strata.sh<br/>plano, iniciar, parar, estado]
  I --> T[testar.sh<br/>motor e segurança]
  I --> E[editor.sh<br/>VSCodium e VS Code]
  I --> A[atalhos.sh<br/>menu, área de trabalho e início automático]
  A --> P[ferramentas/painel.py<br/>janela iniciar e encerrar,<br/>cores do tema do sistema]
  I --> X[tudo.sh<br/>chama os passos na ordem]
  A --> C
  V & S & C & T & E & A & X -. usam .-> L[lib.sh<br/>funções comuns]
  T --> M[medir.py<br/>tokens por segundo]
  E --> CC[configurar_cline.py<br/>extensão Cline]
  C --> ST[(Strata)]
  CC --> ST
  M --> ST
```

## Fluxo de instalação

`bash instalar.sh tudo` percorre este caminho e pula o que já está pronto (ADR 0011).

```text
verificar ──► strata ──► plano ──► iniciar ──► testar ──► seguranca
 (só lê)     (sha256,    (o que    (baixa motor  (T1–T3)    (S1, S3)
             lê, pede)   baixa)    e modelo, sobe)
                                   ▲
                    driver 580.65+ (manual, docs/DRIVER.md)
```

## Configuração que o `strata launch` recebe

Montada por [scripts/strata.sh](../scripts/strata.sh) a partir do `ia-local.env`:

```text
strata launch --family qwen4-35b-a3b --model Compact --context 32k --vision off --parallel 1
              --access local --port 8080 --api-key-env STRATA_API_KEY [--drafting X] [extras]
              --yes --no-tui
```

`./instalar.sh comando` mostra a linha exata, sem executar.

## Whisper e o volume do Docker

O Compose dá nome ao projeto, ao container e à imagem pela pasta. Duas cópias do voice2prompt precisam de
nomes de projeto **diferentes**: com o mesmo nome (`-p voice2prompt`), subir uma apaga o container e troca a
imagem da outra. Para usar o worktree `voice2prompt-strata` ao lado da cópia da `main`, sem baixar o Whisper
de novo, crie nele dois arquivos locais, fora do Git:

```bash
# .env
COMPOSE_PROJECT_NAME=voice2prompt-strata
PORT=8001
```

```yaml
# docker-compose.override.yml
volumes:
  models:
    name: voice2prompt_models   # volume que já tem o Whisper
    external: true
```

Depois, `docker compose up -d --build` e http://127.0.0.1:8001.

Para testar o `large-v3-turbo` (plano, seção 18.3), basta `WHISPER_MODEL=large-v3-turbo` no `.env` do
voice2prompt. Ele já está em cache. Depois de escolher, `HF_HUB_OFFLINE=1` impede novos downloads
(plano, seção 10.4).
