# Handoff: onde parou e como continuar

Atualizado em 28/12/2026. Leia este arquivo primeiro ao abrir o projeto em outra máquina ou sessão.

## Objetivo

Ter uma base de LLM local que outros projetos usam sem reinventar: um servidor por máquina (Strata com o
Qwen4-35B-A3B), só em `127.0.0.1`, com chave, pela API da OpenAI.

## O que está pronto

- Instalação em um comando (`bash instalar.sh tudo`), repetida com sucesso numa máquina **já instalada**.
- Servidor funcionando numa RTX 4050 de 6 GB, com 31 GB de RAM, Debian 13 e driver 620.70.10.
- Guia e cliente em Python para outros projetos: [CONECTAR.md](CONECTAR.md) e `exemplos/cliente.py`.
- VSCodium e VS Code pela extensão Cline: [EDITOR.md](EDITOR.md).
- Atalhos no menu e início automático opcional.
- Ícone na área de trabalho com janela para iniciar e encerrar (ADR 0013): [PAINEL.md](PAINEL.md).
- Diagnóstico (`bash instalar.sh diagnostico`, ADR 0014) e comparativo de motores: [COMPARATIVO.md](COMPARATIVO.md).
- Ideias para arquivos grandes, busca, grafo, Cognoia e Lapida: [IDEIAS.md](IDEIAS.md).

## O que aprendemos medindo

- **Raciocínio desligado erra contas** (0 de 4); em `low`, acerta (4 de 4) por cerca de 1 s a mais.
- **O raciocínio conta no `max_tokens`:** limite curto devolve resposta vazia.
- **Texto longo funciona:** achou um código escondido em 22.500 tokens, no começo, no meio e no fim.
- **DFlash2 é mais lento aqui** que o modo padrão: 23,5 contra 32,7 tok/s em conversa. Fique no padrão.
- **O modelo pode responder antes de ler o arquivo** no editor (1 vez em 7). Confira o resultado.
- O Strata atende um pedido por vez: projetos simultâneos entram em fila.

## Próximo passo combinado: máquina com Radeon 780M

Ryzen 7 255, Linux, 32 GB de RAM, SSD NVMe, sem NVIDIA. O kit não a instala (o `verificar` para e explica). O plano é
testar **nela**, seguindo [COMPARATIVO.md](COMPARATIVO.md):

1. Clonar este repositório e rodar `bash instalar.sh diagnostico`. Guardar a saída.
2. Etapa 1: llama.cpp com Vulkan e `UD-IQ3_XXS`. Etapa 2, só se precisar: aumentar a memória da placa. Etapa 3, opcional:
   Strata compilado.
3. Conferir `exemplos/cliente.py` contra esse servidor, inclusive a resposta em JSON.
4. Se funcionar bem, decidir se o kit passa a instalar o llama.cpp em máquinas AMD. Isso substitui a
   [ADR 0012](decisoes/0012-so-nvidia-rtx.md) por uma nova.

## Outras pendências

| O quê | Observação |
|---|---|
| T6: 30 minutos de uso contínuo | não feito |
| T7: medir DFlash2 em código e o modo sem rascunho | interrompido; ver se `STRATA_DRAFTING=off` desliga mesmo o MTP: o `--plan` sugere que é preciso `--mtp off` |
| T8 a T10: ajuste automático, P-cores, contexto de 64k | não feitos |
| Instalação do zero em outra máquina com RTX | não feita |
| Atalhos do menu | arquivos validados; falta clicar neles num ambiente gráfico |
| Painel | falta clicar em iniciar e encerrar com o modelo real, e testar em KDE e GNOME |
| Tela do Cline no editor | conexão confirmada no VSCodium em 24/12/2026; falta testar leitura e alteração de arquivos |
| S2 e S4 a S8, V1 a V7 | manuais, em [TESTES.md](TESTES.md) |

## Regras do projeto

- Toda decisão vira ADR em [decisoes/](decisoes/README.md), com README e arquitetura atualizados no mesmo commit.
- Nunca escutar fora de `127.0.0.1`, nem pôr a chave no Git.
- Só escrever que algo funciona depois de testar; o que não foi testado fica marcado.
- O voice2prompt tem repositório próprio e não é publicado a partir daqui.
- Antes de enviar: `shellcheck -x instalar.sh scripts/*.sh`, `python3 -m unittest discover -s tests` e `ruff check .`

## Para retomar com o Claude Code

Abra a pasta clonada e escreva: "Leia docs/HANDOFF.md e docs/PLACAS.md e vamos seguir o COMPARATIVO.md nesta máquina com a 780M".
