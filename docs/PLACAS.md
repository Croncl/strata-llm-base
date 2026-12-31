# Em que placas funciona

Resumo da documentação oficial do Strata 0.2.41, lida em 24/12/2026. **Este kit só foi testado numa RTX 4050 de
6 GB, no Linux.** O resto vem do Strata, não de testes nossos.

| Placa | Strata | Este kit |
|---|---|---|
| NVIDIA RTX 20, 30, 40 e 50 | suportada, no Linux e no Windows | Linux: sim (6 GB ou mais de VRAM e 32 GB de RAM) |
| NVIDIA GTX 10 | experimental, com o motor CUDA 12 | não testado |
| Radeon RX 7900, 7800, 7700, 9070 e 9060 XT | suportada | pelo llama.cpp, não testado |
| Radeon RX 6600 a 6900 | tem motor pronto, não validado | não |
| Ryzen AI Max (Strix Halo) | suportada | não |
| **Radeon 780M e 760M** (Ryzen 7040 e 8040) | **experimental, só no Linux, compilando o motor** | **sim, pelo llama.cpp** ([ADR 0016](decisoes/0016-escolha-do-modelo-pela-maquina.md)) |

Fontes: [AMD_HIP.md](https://github.com/Niko1221/Strata/blob/main/docs/AMD_HIP.md),
[RADEON_780M.md](https://github.com/Niko1221/Strata/blob/main/docs/RADEON_780M.md) e
[OLDER_GPUS.md](https://github.com/Niko1221/Strata/blob/main/docs/OLDER_GPUS.md).

## Radeon 780M, em detalhe

É a placa integrada dos Ryzen 7040 e 8040. Ela não tem memória própria: usa a RAM do computador. Por isso a RAM
importa mais do que a placa.

- **Funciona?** Sim, segundo relatos da comunidade no próprio Strata. Num Ryzen 7 255 com 64 GB de RAM, este modelo
  (em outra compactação, IQ3_XXS) gerou cerca de 25 a 29 tokens por segundo, perto do que medimos na RTX 4050. Os
  autores do Strata não testaram essa placa.
- **O que exige:** Linux, ROCm, compilar o motor do Strata e aumentar a memória que a placa pode usar
  (`ttm.pages_limit`). No Windows não é suportada.
- **Risco conhecido:** com o firmware atual do Ubuntu, a placa pode reiniciar durante o uso e perder a resposta em
  andamento.
- **RAM:** os testes publicados foram com 60 e 64 GB. Com 32 GB, divididos entre o sistema, a placa e o modelo, não
  achamos teste publicado.

### Ponto de partida para uma máquina com 780M, Linux e 32 GB

O plano completo, com comandos, está em [COMPARATIVO.md](COMPARATIVO.md), de 28/12/2026. Ele traz também um relato com
780M e 32 GB que não existia quando esta página foi escrita.

**Testado em 28/12/2026 num Ryzen 7 H 255:** `bash instalar.sh tudo` usa o llama.cpp com Vulkan, que dispensa compilar o
Strata e o ROCm. À mão, o caminho é este:

| Relato publicado | Configuração | Geração |
|---|---|---|
| [mini PC com 780M](https://www.alonsoruibal.com/qwen4-35b-a3b-my-local-code-reviews-are-finally-good/) | Vulkan, UD-Q4_K_XL | 20 tok/s; 29 a 30 com MTP |
| [notebook 7840U](https://github.com/ggml-org/llama.cpp/discussions/33994) | Vulkan, IQ4_XS | 24 tok/s; 27 com MTP |

Nenhum dos dois informa 32 GB de RAM. Um [teste só no processador](https://jacar.es/en/run-qwen4-35b-a3b-ollama-llama-cpp-ram-no-gpu/)
rodou o modelo em 4 bits com limite de 21 GiB, então 32 GB deve dar, mas apertado: comece por uma versão menor (3 bits ou
IQ4_XS), com contexto de 16 mil tokens, e feche outros programas.

Ao testar, anote a versão do llama.cpp, o arquivo do modelo, a RAM usada e o resultado de `ferramentas/medir.py`, que
funciona com qualquer servidor compatível com a API da OpenAI. Mantenha o servidor em `127.0.0.1` e com chave
(`--host 127.0.0.1 --api-key-file ARQUIVO`).

Os projetos feitos com o [CONECTAR.md](CONECTAR.md) continuam valendo: mudam só o `LLM_BASE_URL`, o `LLM_MODEL` e a
chave.

**Outra opção:** usar a máquina com RTX como servidor da outra. O kit só aceita conexões do próprio computador, de
propósito ([ADR 0003](decisoes/0003-so-localhost-e-chave.md)), e um túnel SSH mantém essa proteção:
`ssh -N -L 8080:127.0.0.1:8080 usuario@maquina-com-rtx`. Não testamos.

## Se for comprar

Uma NVIDIA RTX é a escolha com menos trabalho: motor pronto, testado pelos autores e atendido por este kit. Com 8 GB
ou mais de VRAM cabem mais partes do modelo na placa. Os 32 GB de RAM continuam necessários.
