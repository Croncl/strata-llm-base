# Usar o Strata no VSCodium e no VS Code

A extensão [Cline](https://github.com/cline/cline) coloca o Qwen4 local dentro do editor: ele conversa sobre
o código, lê e altera arquivos e roda comandos, pedindo sua aprovação. Funciona igual no VSCodium e no VS Code.
O porquê da escolha está na [ADR 0010](decisoes/0010-cline-no-vscodium-e-vscode.md).

Na Radeon 780M o motor é o llama.cpp (`MOTOR=llamacpp`, [ADR 0015](decisoes/0015-llamacpp-em-placa-amd.md)): os passos
são os mesmos e o Model ID é `qwen4-35b-a3b`.

## Configurar em 4 passos

Rode os comandos na pasta deste projeto, **sem `sudo`**.

1. **Ligue o modelo.** Leva cerca de 1 minuto:

   ```bash
   bash instalar.sh iniciar
   ```

2. **Configure o Cline.** O comando pergunta antes de instalar a extensão e preenche os campos para você:

   ```bash
   bash instalar.sh editor
   ```

3. **Recarregue o editor:** aperte **Ctrl+Shift+P**, digite **Reload Window** e tecle Enter.
4. **Teste:** clique no ícone do Cline na barra lateral e mande "oi". Se ele responder, está pronto.

Se o Cline já usava outro serviço, ele é mantido. Para trocar pelo modelo local, rode
`bash instalar.sh editor --substituir` no passo 2.

## Conferir ou preencher à mão

No Cline, clique na engrenagem ⚙️. Os campos devem ficar assim:

| Campo | O que colocar |
|---|---|
| API Provider | `IA local` (é o `OpenAI Compatible`, com o nome que o kit grava; antes era `Strata local`) |
| Base URL | `http://127.0.0.1:8080/v1` |
| API Key | a sua chave (veja abaixo) |
| Model ID | `qwen4-35b-a3b-compact` |
| Custom Headers | nada, deixe vazio |
| Context Window Size | `32768` |
| Max Output Tokens | `4096` |
| Supports Images | desligado |

**Onde está a chave?** Rode o comando abaixo e copie o resultado para **API Key**. Não a publique nem a envie a ninguém.

```bash
cat ~/.config/ia-local/strata.key
```

O tamanho do contexto importa: sem ele o Cline supõe 128 mil tokens e manda mais texto do que o servidor aceita.

## Se der erro

| O que aparece | O que houve | O que fazer |
|---|---|---|
| `Connection error` | O modelo está parado, ou a Base URL está errada | Rode `bash instalar.sh iniciar` e confira a Base URL |
| `Invalid API Key` ou `401` | A chave falta ou está errada | Rode `bash instalar.sh editor`, que grava a chave certa, e recarregue o editor. À mão: cole em **API Key** o resultado do comando `cat`, não o comando |
| `Permissão negada` ao rodar `./instalar.sh` | O disco não guarda a permissão de execução (exFAT, por exemplo) | Use `bash instalar.sh`, sem `sudo` |
| O Qwen4 não aparece no `ollama list` | É normal: ele roda no Strata, não no Ollama | Use `bash instalar.sh estado` |

Depois de reiniciar o computador, o modelo fica parado. Para ele voltar sozinho: `bash instalar.sh autoiniciar`.

**Usava o Roo Code?** Ele foi encerrado em 15/05/2026 e não recebe mais correções. Use o Cline. Para remover o Roo:
`codium --uninstall-extension rooveterinaryinc.roo-cline`.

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

As instruções do Cline ocupam cerca de 3 mil dos 32 mil tokens. Na tela da extensão, no VSCodium,
a conexão funcionou; alterar arquivos por ela ainda não foi testado.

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
