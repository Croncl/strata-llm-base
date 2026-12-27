# Handoff: onde parou e como continuar

Atualizado em 26/12/2026. Leia este arquivo primeiro ao abrir o projeto em outra máquina ou sessão.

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
- Ideias para arquivos grandes, busca, grafo, Cognoia e Lapida: [IDEIAS.md](IDEIAS.md).

## O que aprendemos medindo

- **Raciocínio desligado erra contas** (0 de 4); em `low`, acerta (4 de 4) por cerca de 1 s a mais.
- **O raciocínio conta no `max_tokens`:** limite curto devolve resposta vazia.
- **Texto longo funciona:** achou um código escondido em 22.500 tokens, no começo, no meio e no fim.
- **DFlash2 é mais lento aqui** que o modo padrão: 23,5 contra 32,7 tok/s em conversa. Fique no padrão.
- **O modelo pode responder antes de ler o arquivo** no editor (1 vez em 7). Confira o resultado.
- O Strata atende um pedido por vez: projetos simultâneos entram em fila.

## Próximo passo combinado: máquina com Radeon 780M

Linux, 32 GB de RAM, sem NVIDIA. O kit não a atende (o `verificar` para e explica). O plano é testar **nela**:

1. Clonar este repositório e ler [PLACAS.md](PLACAS.md), seção "Ponto de partida".
2. Anotar: distribuição e kernel, `free -h`, espaço em disco, `lspci | grep -i vga`, `vulkaninfo --summary`.
3. Rodar o llama.cpp com Vulkan, em `127.0.0.1` e com chave, começando por um modelo menor (3 bits ou IQ4_XS) e
   contexto de 16 mil tokens.
4. Medir: `python3 ferramentas/medir.py --url http://127.0.0.1:PORTA/v1 --key-file ARQUIVO --runs 3 --show`.
5. Conferir `exemplos/cliente.py` com `LLM_BASE_URL` e `LLM_API_KEY_FILE` apontando para esse servidor, inclusive a
   resposta em JSON.
6. Se funcionar bem, decidir se o kit passa a instalar o llama.cpp em máquinas AMD. Isso substitui a
   [ADR 0012](decisoes/0012-so-nvidia-rtx.md) por uma nova.

O Strata compilado para a 780M fica como segunda opção: é experimental e a placa pode reiniciar durante o uso.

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

Abra a pasta clonada e escreva: "Leia docs/HANDOFF.md e docs/PLACAS.md e vamos testar nesta máquina com a 780M".
