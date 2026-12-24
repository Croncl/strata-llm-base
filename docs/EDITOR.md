# Usar o Strata no VSCodium e no VS Code

A extensão [Cline](https://github.com/cline/cline) coloca o Qwen4 local dentro do editor: ele conversa sobre
o código, lê e altera arquivos e roda comandos, pedindo sua aprovação. Funciona igual no VSCodium e no VS Code.
O porquê da escolha está na [ADR 0010](decisoes/0010-cline-no-vscodium-e-vscode.md).

## Instalar

Com o Strata rodando (`./instalar.sh iniciar`):

```bash
./instalar.sh editor
```

O passo encontra o editor, pergunta antes de instalar a extensão e grava endereço, modelo, chave e contexto na
configuração do Cline. Se o Cline já usava outro provedor, ele é mantido; para trocar, rode
`./instalar.sh editor --substituir`.

Depois, no editor: **Ctrl+Shift+P**, **Reload Window**, e clique no ícone do Cline na barra lateral.

### À mão

Instale "Cline" (`saoudrizwan.claude-dev`) pela aba de extensões. Nas configurações dele:

| Campo | Valor |
|---|---|
| API Provider | OpenAI Compatible |
| Base URL | `http://127.0.0.1:8080/v1` |
| API Key | resultado de `cat ~/.config/ia-local/strata.key` |
| Model ID | `qwen4-35b-a3b-compact` |
| Context Window Size | `32768` |
| Max Output Tokens | `4096` |
| Supports Images | desligado |

O tamanho do contexto importa: sem ele o Cline supõe 128 mil tokens e manda mais texto do que o servidor aceita.

### Se você já usa o Roo Code

Também funciona pela mesma API, mas o Roo Code foi encerrado em 15/05/2026 e não recebe mais correções. Para o dia a
dia, prefira o Cline. Nas configurações do Roo, crie um **Perfil de configuração** novo e preencha:

| Campo | Valor |
|---|---|
| Provedor de API | OpenAI Compatible |
| URL Base | `http://127.0.0.1:8080/v1` |
| Chave de API | resultado de `cat ~/.config/ia-local/strata.key` |
| Modelo | `qwen4-35b-a3b-compact` |
| Máximo de Tokens de Saída | `4096` |
| Tamanho da Janela de Contexto | `32768` |
| Suporte a Imagens | desligado |

Os nomes foram conferidos na versão 3.54.0; a ligação com o Strata não foi testada. Use um agente por vez: o servidor
atende um pedido por vez.

## Primeiro uso

1. Abra uma pasta que esteja no Git, para poder desfazer.
2. Comece em **Plan** (só conversa e planeja): "Explique o que este projeto faz".
3. Passe para **Act** quando quiser que ele altere arquivos. Leia cada alteração antes de aprovar.

Peça uma coisa por vez, citando o arquivo: "Em `media.py`, trate a lista vazia e rode os testes".

## O que esperar

Testes de 24/12/2026 com o Cline em linha de comando (3.0.77), que usa os mesmos arquivos de configuração da
extensão, num projeto de dois arquivos:

- Corrigir uma função com bug e rodar os testes: certo, em 41 segundos.
- Explicar uma função em uma frase, 7 vezes, com o raciocínio desligado: 6 certas. Na outra, o modelo respondeu
  errado **antes** de ler o arquivo e repetiu a mesma leitura até o Cline interromper.

As instruções do Cline ocupam cerca de 3 mil dos 32 mil tokens. A tela da extensão ainda não foi testada.

Se ele repetir o mesmo passo ou responder algo que não bate com o código, cancele, abra uma tarefa nova e ligue o
raciocínio (*thinking*) no Cline. Confira sempre as alterações e os testes: 1 erro em 7 não é raro.


- **Bom para:** funções, scripts, testes, explicações e correções em poucos arquivos.
- **Fraco para:** mudanças grandes em muitos arquivos. O contexto enche e o modelo perde detalhes.
- **Não faz:** completar código enquanto você digita.
- O Strata atende um pedido por vez: se o chat ou o voice2prompt estiver respondendo, o Cline espera.

## Segurança

- Quando não acha o que procura, o modelo pode sair da pasta do projeto: num teste, ele listou outras pastas do
  disco. Leia o comando antes de aprovar.
- Não ligue a aprovação automática de comandos. Um arquivo do projeto pode conter instruções maliciosas que o
  modelo obedeça.
- A chave fica em `~/.cline/data/settings/providers.json` (permissão 600), fora do projeto.
- O código vai só para o Strata, na sua máquina. O Cline envia dados de uso e de erros aos autores dele: para
  desligar, desmarque **Allow error and usage reporting** nas configurações. Se você escolher outro provedor nele, o código passa a ir para esse serviço.

## Desfazer

Desinstale a extensão (`codium --uninstall-extension saoudrizwan.claude-dev`). As configurações ficam em
`~/.cline`; quando o passo altera um arquivo que já existia, guarda uma cópia `.bak-DATA` ao lado.
