# Arquitetura

Visão de como as peças se ligam nesta máquina. O porquê de cada escolha está nas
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
  KIT[Kit ia_local_moe_strata<br/>instalar.sh, testes, medir.py]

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
| Kit (`instalar.sh`, `scripts/`) | este repositório | este repositório | pronto; testado sem o motor |
| Strata Terminal 0.2.41 | `~/.local/share/strata/terminal/`, link em `~/.local/bin/strata` | `./instalar.sh strata` | instalado |
| Motor do Strata (CUDA 13) | `~/.local/share/strata/components/` | `strata launch` | **bloqueado**: driver 550 (ADR 0005) |
| Modelo Compact v3 (31 GB no disco) | `~/.local/share/strata/Strata-data/models/` | `strata launch` | baixado, conferido e preparado (24/12/2026) |
| Configuração do kit | `~/.config/ia-local/ia-local.env` (600) | criado no 1º uso | criado |
| Chave da API | `~/.config/ia-local/strata.key` (600) | criada no 1º `plano`/`iniciar` | criada |
| Cópias dos instaladores | `~/.local/share/ia-local/instaladores/` | `scripts/instalar_strata.sh` | 0.2.41 guardado |
| Logs do kit | `~/.local/share/ia-local/logs/` | quem roda em segundo plano | — |
| Medições | `resultados/medicoes.csv` (fora do Git) | `ferramentas/medir.py` | vazio |
| voice2prompt | `~/Documentos/Projetos/voice2prompt-strata` (branch `strata`, ADR 0008) | `docker compose` | integração pronta, 89 testes; não publicada |
| Whisper `small` e `large-v3-turbo` (2,1 GB) | volume Docker `voice2prompt_models` | 1º uso do app; `large-v3-turbo` baixado à mão (revisão `0a363e91`) | os dois carregam sem internet (24/12/2026) |

## Portas e limites de confiança

| Porta | Processo | Escuta em | Proteção |
|---|---|---|---|
| 8080 | Strata (API e monitor) | 127.0.0.1 | chave obrigatória (`--api-key-env`) |
| 8000 | voice2prompt | 127.0.0.1 | `Host` e `Origin` validados, CSP, sem login (por isso só local) |

- Nada escuta em `0.0.0.0`. O teste S1 (`./instalar.sh seguranca`) confere.
- O texto ditado ou colado é **dado**: vai ao LLM entre marcadores e volta à tela por `textContent`.
- O modelo não tem ferramentas no ditado. O agente de código (OpenCode) fica para depois, com
  permissões fechadas (seção 10.6 do plano).

## Fluxo de instalação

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

O Compose dá nome ao volume pela pasta do projeto: na pasta `voice2prompt` o volume é
`voice2prompt_models`, onde os modelos do Whisper já estão. Para subir a partir do worktree
`voice2prompt-strata` sem baixar tudo de novo, use o mesmo nome de projeto:

```bash
docker compose -p voice2prompt up -d --build
```

Para testar o `large-v3-turbo` (plano, seção 18.3), basta `WHISPER_MODEL=large-v3-turbo` no `.env` do
voice2prompt. Ele já está em cache. Depois de escolher, `HF_HUB_OFFLINE=1` impede novos downloads
(plano, seção 10.4).
