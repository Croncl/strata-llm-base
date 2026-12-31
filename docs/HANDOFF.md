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
- Escolha do modelo pela máquina, no terminal (`bash instalar.sh modelo`) e na janela (ADR 0016). Modelo novo é uma
  entrada em `config/modelos.json`; os do usuário, em `~/.config/ia-local/modelos.json` ([PAINEL.md](PAINEL.md)).
- Diagnóstico (`bash instalar.sh diagnostico`, ADR 0014) e comparativo de motores: [COMPARATIVO.md](COMPARATIVO.md).
- Ideias para arquivos grandes, busca, grafo, Cognoia e Lapida: [IDEIAS.md](IDEIAS.md).

## O que aprendemos medindo

- **Raciocínio desligado erra contas** (0 de 4); em `low`, acerta (4 de 4) por cerca de 1 s a mais.
- **O raciocínio conta no `max_tokens`:** limite curto devolve resposta vazia.
- **Texto longo funciona:** achou um código escondido em 22.500 tokens, no começo, no meio e no fim.
- **DFlash2 é mais lento aqui** que o modo padrão: 23,5 contra 32,7 tok/s em conversa. Fique no padrão.
- **O modelo pode responder antes de ler o arquivo** no editor (1 vez em 7). Confira o resultado.
- **Delegar ao Cline na 780M funciona para tarefas pequenas, com revisão:** numa função de 40 linhas, o GLM-4.7-Flash
  levou 20 minutos e errou 1 de 7 testes; o Qwen4 achou a correção em 4 minutos, com um desvio da regra pedida.
- **O llama.cpp guarda até 8 GB de conversas na RAM** por padrão; na 780M sobrou 1 GB livre. O kit limita a 512 MB.
- O Strata atende um pedido por vez: projetos simultâneos entram em fila.

## Máquina com Radeon 780M: funcionando

Ryzen 7 H 255, 32 GB em **um pente**, Debian 13, sem NVIDIA. Qwen4 `UD-IQ3_XXS` no llama.cpp com Vulkan: 13,5 tok/s com
MTP de 1 rascunho ([COMPARATIVO.md](COMPARATIVO.md)). O modelo fica em `/mnt/dados/llm`. ADRs 0015 e 0016.

Falta nela:

1. Segundo pente de 32 GB (SO-DIMM DDR5-5600) e medir de novo: é o maior ganho esperado.
2. Teste T4, 30 minutos de uso e `exemplos/cliente.py` com resposta em JSON.
3. `bash instalar.sh tudo` do começo ao fim numa máquina AMD limpa (aqui as partes foram testadas separadas).
4. Decidir sobre o shifter-780m: lê 3 vezes mais rápido, mas só coube com o `UD-IQ2_S` e não tem chave de API
   ([medições](COMPARATIVO.md)). Reavaliar com o segundo pente. A cópia compilada está em `/mnt/dados/llm/teste-shifter`.
5. Instalar `python3-tk` e clicar nos botões do painel com o modelo real.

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
