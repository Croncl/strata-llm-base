# IA local: Qwen4-35B-A3B no Strata

Kit para instalar, iniciar e testar um LLM local num notebook com **GPU de 6 GB e 32 GB de RAM**.
Ele roda o modelo MoE **Qwen4-35B-A3B** (Compact v3) no motor [Strata](https://github.com/Niko1221/Strata),
sempre em `127.0.0.1` e com chave de API. O servidor serve de motor para o
[voice2prompt](https://github.com/Croncl/voice2prompt) (ditado por voz) e para agentes de código.

> **Estado (24/12/2026):** Strata 0.2.41 instalado e modelo baixado (31 GB) nesta máquina. O motor não
> inicia até o driver NVIDIA ser trocado para 580.65+ ([docs/DRIVER.md](docs/DRIVER.md)). Os scripts
> foram testados sem o motor (pré-verificação, testes automáticos, servidor falso); as medições reais
> ainda não foram feitas. Detalhes em [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

## O que você precisa

| Item | Mínimo | Observação |
|---|---|---|
| Sistema | Linux x86-64 (feito e testado no Debian 13) | No Windows, use o instalador do próprio Strata |
| GPU | NVIDIA RTX com 6 GB | Parte do modelo fica na RAM |
| Driver NVIDIA | **580.65+** (ou 575.51+ com o motor CUDA 12) | O Debian 13 traz o 550: veja [docs/DRIVER.md](docs/DRIVER.md) |
| CPU | com AVX2, FMA e F16C | Intel de 4ª geração ou mais nova |
| RAM | 32 GB | 16 GB abre, mas fica lento |
| Disco | 60 GB livres em SSD | Modelo 15,3 GB + tabela de n-gramas ~11,5 GB + extras |
| Programas | `curl`, `openssl`, `python3`, `iproute2` | Docker só para o voice2prompt |

## Início rápido

```bash
git clone https://github.com/SEU_USUARIO/ia_local_moe_strata.git
cd ia_local_moe_strata
./instalar.sh            # menu com os passos
```

> Se a pasta estiver num disco exFAT ou NTFS (sem permissão de execução), use `bash instalar.sh`
> no lugar de `./instalar.sh`.

Ou passo a passo:

```bash
./instalar.sh verificar  # 1. confere o computador; não muda nada
./instalar.sh strata     # 2. instala o Strata: baixa, confere o sha256, mostra e pergunta antes de executar
./instalar.sh plano      # 3. mostra o que será baixado (~30 GB), sem iniciar
./instalar.sh iniciar    # 4. baixa o que faltar e inicia em 127.0.0.1:8080, com chave
./instalar.sh testar     # 5. testes T1 a T3: servidor, primeira resposta, velocidade
./instalar.sh seguranca  # 6. testes S1 e S3: portas só locais e API exige chave
```

Para parar: `./instalar.sh parar`. Para ver o estado: `./instalar.sh estado`.

### Por que um script e não um executável?

Um executável fechado pediria confiança cega. O `instalar.sh` é texto curto, e cada passo chama
um script em [scripts/](scripts/) que dá para ler em poucos minutos. É a mesma regra que o kit aplica ao
instalador do Strata: ler antes de executar.

## Configuração

No primeiro uso o kit cria `~/.config/ia-local/` (permissão 700) com:

| Arquivo | Conteúdo |
|---|---|
| `ia-local.env` | modelo, contexto, porta, rascunho e opções extras (modelo em [config/ia-local.env.example](config/ia-local.env.example)) |
| `strata.key` | chave da API, gerada com `openssl rand -hex 32` (permissão 600). Nunca vai para o Git |

Para usar a chave em outro programa (voice2prompt, OpenCode, curl):

```bash
curl http://127.0.0.1:8080/v1/models -H "Authorization: Bearer $(cat ~/.config/ia-local/strata.key)"
```

## Usar com o voice2prompt

O voice2prompt fala com o Strata pela API da OpenAI (branch `strata` do voice2prompt, ADR 0010).
Com o Strata rodando (`./instalar.sh iniciar`), no voice2prompt:

```bash
cp .env.example .env     # LLM_BASE_URL=http://127.0.0.1:8080/v1 e a chave em ~/.config/ia-local/strata.key
docker compose up -d --build
```

Abra http://127.0.0.1:8000. O app usa a rede do host e também escuta só em `127.0.0.1`.
Depois rode `./instalar.sh seguranca` aqui: o S1 confere as portas 8000 e 8080.

## Medir velocidade

[ferramentas/medir.py](ferramentas/medir.py) funciona com qualquer servidor compatível com a API da OpenAI
(Strata, llama.cpp). Mede o tempo até o 1º token, o tempo total e os tok/s, e grava num CSV.
Só usa a biblioteca padrão do Python.

```bash
python3 ferramentas/medir.py --key-file ~/.config/ia-local/strata.key --runs 3 \
  --label "T7 mtp" --csv resultados/medicoes.csv
```

`resultados/` fica fora do Git.

## Testes

| Grupo | Como rodar | Onde |
|---|---|---|
| T1–T3 (motor) | `./instalar.sh testar` | automático |
| S1, S3 (segurança) | `./instalar.sh seguranca` | automático |
| T4–T10, S2, S4–S8, V1–V7 | à mão | [docs/TESTES.md](docs/TESTES.md) |
| Testes do próprio kit | `python3 -m unittest discover -s tests` e `shellcheck instalar.sh scripts/*.sh` | rodam no CI |

## Segurança

- Strata com `--access local` e `--api-key-env`: só esta máquina acessa, e com chave.
- O instalador do Strata é baixado do **repositório oficial** (`Niko1221/Strata`), conferido com o
  `SHA256SUMS.txt` do release, mostrado a você e só executado se você confirmar. Uma cópia fica em
  `~/.local/share/ia-local/instaladores/`.
- Cuidado com forks: existem cópias do Strata com documentação desatualizada (por exemplo, paradas
  na 0.2.27). Use o oficial.
- Regras completas: seção 10 do [plano](docs/PLANO.md).

## Documentos

- [docs/ARQUITETURA.md](docs/ARQUITETURA.md): como as peças se ligam, portas, onde fica cada arquivo
- [docs/decisoes/](docs/decisoes/README.md): registros de decisão (ADR), um por escolha
- [docs/PLANO.md](docs/PLANO.md): plano completo (decisões, hardware, segurança, testes, avaliação de modelos)
- [docs/DRIVER.md](docs/DRIVER.md): atualizar o driver NVIDIA no Debian 13, com volta atrás
- [docs/TESTES.md](docs/TESTES.md): roteiro dos testes manuais e tabela de resultados

## Problemas comuns

| Situação | O que fazer |
|---|---|
| `verificar` falha no driver | [docs/DRIVER.md](docs/DRIVER.md) |
| "the feed has no engine for this PC" | driver antigo: `strata update --check` diz o mínimo; veja [docs/DRIVER.md](docs/DRIVER.md) |
| Download interrompido | rode `./instalar.sh iniciar` de novo: o Strata continua de onde parou |
| `strata` não encontrado | abra um novo terminal, ou use `~/.local/bin/strata` |
| Falta de memória | `STRATA_DRAFTING=off`, `STRATA_CONTEXT=16k` ou `STRATA_EXTRA=--kv q4_0` no `ia-local.env`, depois `./instalar.sh reiniciar` |
| Porta ocupada | `STRATA_PORT=8081` no `ia-local.env` |
| Quero escolher pelas telas do Strata | `STRATA_TUI=1 ./instalar.sh iniciar` |
