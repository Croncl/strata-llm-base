# Qual motor usar em cada computador

Levantamento de 28/12/2026 para o **Qwen4-35B-A3B**. Para saber o que serve num computador:

```bash
bash instalar.sh diagnostico
```

Ele só lê a máquina. Não instala, não baixa e não muda nada.

Em cada número está a origem: **medido aqui** (por nós), **relato** (outra pessoa, outra máquina) ou **oficial** (o
autor do programa). Relato não é promessa.

## Resposta curta

| Computador | Use | Por quê |
|---|---|---|
| Notebook RTX 4050 (6 GB) + 32 GB | **Strata Compact**, como está | 27,9 tok/s (medido aqui) |
| Ryzen 7 255 + Radeon 780M + 32 GB | **llama.cpp com Vulkan**, modelo `UD-IQ3_XXS` | pacote pronto, sem compilar; relatos de 24 a 27 tok/s |

Não há um motor melhor em tudo. A placa e a memória decidem.

## Os motores

| Motor | Precisa de | RTX 4050 6 GB | 780M 32 GB |
|---|---|---|---|
| [Strata](https://github.com/Niko1221/Strata) | NVIDIA ou AMD; divide entre placa e RAM | **sim, em uso** | experimental: compilar com Docker e ROCm |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | quase qualquer máquina | sim | **sim, o mais simples** |
| [Basalt](https://github.com/jesdga95/basalt) | NVIDIA RTX 50 (Blackwell) | não | não |
| [Basalt-Ada](https://github.com/KurrynDev13/Basalt-Ada) (fork) | NVIDIA RTX 40 | talvez: experimental | não |
| [qwen4_fast](https://github.com/boxabirds/qwen4_fast) | NVIDIA de 12 a 32 GB ou Mac | não | não |
| [vLLM](https://recipes.vllm.ai/Qwen/Qwen4-35B-A3B) | cerca de 40 GB de VRAM (oficial) | não | não |
| [SGLang + KTransformers](https://github.com/kvcache-ai/ktransformers/pull/2335) | pesos oficiais BF16 ou FP8 (mais de 30 GB) | não: não cabe | não |
| Ollama, LM Studio | usam o llama.cpp por baixo | não avaliados | não avaliados |

## Neste notebook (RTX 4050): o que ainda vale testar

Nada obriga a mudar. Se quiser procurar ganho, nesta ordem (um modelo por vez na memória):

| # | Teste | Custo | O que se espera | Ressalva |
|---|---|---|---|---|
| A | Strata Compact com e sem rascunho (T7, pendente) | nenhum download | saber se o MTP ajuda | — |
| B | Strata `GSQ-RCO-IQ3_XXS` | 37,3 GB; há 91 GB livres | um [relato](https://github.com/Niko1221/Strata/issues/11881) de 58 tok/s numa RTX 4050 | o relato é em Windows, com 64 GB de RAM; aqui o Strata avisa "may run slower" |
| C | llama.cpp CUDA com `UD-IQ4_XS` | cerca de 30 GB | respostas com menos compactação | um [relato](https://turiloop.com/blog/qwen4-35b-a3b-local-vram-vs-api) em 6 GB: 21 tok/s, mais lento que hoje |
| D | Basalt-Ada, pacote de 6 GB | 23 GB | desconhecido | projeto de um mês; não achei medição em 6 GB |

Para o teste B: em `~/.config/ia-local/ia-local.env`, troque para `STRATA_MODEL=GSQ-RCO-IQ3_XXS`, rode
`bash instalar.sh plano` e depois `bash instalar.sh reiniciar`. Para voltar, `STRATA_MODEL=Compact` e reiniciar.

**Só troque se** a geração subir ao menos 20% **e** as respostas do teste T4 continuarem certas **e** sobrarem 2 GB de
RAM.

## Na outra máquina (780M, 32 GB): plano de implantação

Suposto: Linux (Debian, Ubuntu ou parecido), SSD NVMe. **Ainda não testado por nós.**

O ponto apertado é a memória da placa integrada. Por padrão ela alcança cerca de metade da RAM (15 a 16 GB), e o
modelo `UD-IQ3_XXS` pede perto de 20 GB com o contexto. Por isso o plano tem três etapas, e você para na primeira que
atender.

### Antes: olhar a máquina

```bash
sudo apt install git curl openssl python3 libvulkan1 mesa-vulkan-drivers vulkan-tools
git clone https://github.com/Croncl/strata-llm-base && cd strata-llm-base
bash instalar.sh diagnostico
sudo dmidecode -t memory | grep Size     # 2 pentes dobram a banda da memória
```

Na BIOS, deixe a memória reservada da placa (UMA) em automático ou 4 GB.

### Etapa 1: llama.cpp pronto, sem mudar o sistema

Baixar o programa (28 MB) e conferir:

```bash
mkdir -p ~/llm/llama.cpp ~/llm/modelos && cd ~/llm
curl -L -o llama.tgz https://github.com/ggml-org/llama.cpp/releases/download/b13748/llama-b13748-bin-ubuntu-vulkan-x64.tar.gz
echo "cefae02b52b757b9d72c4120b84236c7787bf6a163cd272f4c2b0962ebcd015f  llama.tgz" | sha256sum -c \
  && tar -xzf llama.tgz -C llama.cpp
llama.cpp/llama-b13748/llama-server --list-devices    # deve mostrar a Radeon
```

Baixar o modelo (28,7 GB; se cair, repita que continua) e conferir:

```bash
cd ~/llm/modelos
B=https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/UD-IQ3_XXS
for n in 1 2; do curl -L -C - -O "$B/Qwen4-35B-A3B-UD-IQ3_XXS-0000$n-of-00002.gguf"; done
sha256sum -c <<'EOF'
baf836c679dd4613b4a91948a70e9aa7ca7ce4f5195083f9e46b60b6c0cd9f30  Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf
419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4  Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf
EOF
```

Criar a chave e ligar o servidor, só neste computador:

```bash
mkdir -p ~/.config/ia-local && chmod 700 ~/.config/ia-local
[ -s ~/.config/ia-local/strata.key ] || (umask 077; openssl rand -hex 32 > ~/.config/ia-local/strata.key)

~/llm/llama.cpp/llama-b13748/llama-server \
  -m ~/llm/modelos/Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf \
  --host 127.0.0.1 --port 8080 --api-key-file ~/.config/ia-local/strata.key \
  --alias qwen4-35b-a3b -c 16384 -np 1 \
  --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU \
  -ctk q8_0 -ctv q8_0 --reasoning-effort low
```

O nome `strata.key` é de propósito: o `exemplos/cliente.py` e os seus projetos funcionam sem mudar nada. Para encerrar,
`Ctrl+C`.

Em outro terminal, na pasta do repositório, medir e anotar o uso de memória:

```bash
python3 ferramentas/medir.py --url http://127.0.0.1:8080/v1 --key-file ~/.config/ia-local/strata.key \
  --runs 3 --label "780M etapa1" --csv resultados/medicoes.csv --show
free -h
cat /sys/class/drm/card*/device/mem_info_gtt_used
```

Depois repita com o rascunho, parando o servidor e acrescentando `--spec-type draft-mtp --spec-draft-n-max 2`. Fique
com o mais rápido.

### Quando parar

| Critério | Mínimo | Meta |
|---|---|---|
| Geração | 15 tok/s | 25 tok/s |
| RAM disponível durante o uso (`free -h`) | 2 GB | 4 GB |
| 30 minutos de uso | sem queda | sem queda |
| Teste T4 ([TESTES.md](TESTES.md)) | 3 de 3 | 3 de 3 |

Atendeu o mínimo: pode parar, subir o contexto para `-c 32768` (o editor precisa) e medir de novo.

### Etapa 2: dar mais memória à placa

Só se faltar memória ao iniciar ou a geração ficar abaixo de 15 tok/s. Muda a inicialização do Linux (GRUB):

1. Em `/etc/default/grub`, acrescente `ttm.pages_limit=5242880` (20 GB) à linha `GRUB_CMDLINE_LINUX_DEFAULT`.
2. `sudo update-grub` e reinicie.
3. Confira: `cat /sys/class/drm/card*/device/mem_info_gtt_total` deve dar perto de 21474836480.

Para desfazer, apague o trecho, rode `sudo update-grub` e reinicie. Não passe de 24 GB: o sistema precisa do resto.

Se ainda não couber, troque o modelo por `UD-IQ2_XS` (22,8 GB de download). Ele erra um pouco mais.

### Etapa 3: Strata compilado para a 780M

Só se quiser leitura de texto longo mais rápida e aceitar um caminho experimental. Um
[relato](https://github.com/Niko1221/Strata/issues/12001) de 27/12/2026, com **780M e 32 GB**, o mesmo caso: 25,6 tok/s
na resposta, 458 tok/s na leitura, 65 mil de contexto, sem queda da placa e sem mudar a memória da placa.

Custo: Docker com a imagem do ROCm (vários GB), compilar o motor e preparar arquivos do modelo à mão
([receita](https://github.com/Niko1221/Strata/tree/main/tools/docker/gfx1103-qwen4-gguf)). O próprio Strata registra que
a placa pode [reiniciar durante o uso](https://github.com/Niko1221/Strata/blob/main/docs/RADEON_780M.md) com certos
firmwares.

### Depois

Anotar em [HANDOFF.md](HANDOFF.md): versão, modelo, tok/s, RAM usada e o que falhou. Se a etapa 1 servir, decidir se o
kit passa a instalar o llama.cpp em máquinas AMD (nova decisão no lugar da [0012](decisoes/0012-so-nvidia-rtx.md)).

## Sobre as tabelas de "13 vezes mais rápido"

Publicações comparando qwen4_fast, Basalt, vLLM, SGLang e Strata com o llama.cpp costumam usar RTX 5090 ou PRO 6000 e
**16 conversas ao mesmo tempo**. Nenhum dos dois casos é o seu: as placas são outras e você usa uma conversa por vez. Os
números não foram conferidos aqui.

## Limites deste levantamento

- Os motores mudam toda semana. Refaça a consulta antes de decidir uma compra ou uma troca grande.
- Velocidade não é qualidade: compactações diferentes (Compact, IQ3, IQ4) dão respostas diferentes. Compare com o T4 e
  com textos seus.
- Evite versões "uncensored" ou "abliterated" que aparecem em vários relatos ([plano](PLANO.md), 10.4).

## Outras fontes

- [Modelos e flags do llama.cpp (Unsloth)](https://unsloth.ai/docs/models/qwen4)
- [Arquivos GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)
- [Discussão do llama.cpp com relatos em 780M](https://github.com/ggml-org/llama.cpp/discussions/33994)
