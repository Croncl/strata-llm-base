# Missões com Cline em outra máquina

Os repositórios levam o código e as regras. Caminhos, chaves e modelos são de cada máquina e não vão para o Git.

## 1. Instalar

```bash
# Cognoia
uv tool install "cognoia[mcp,viewer,onnx] @ git+https://github.com/Croncl/cognoia"
# Cline no terminal (precisa do Node)
npm install -g cline
# sandbox dos executores (Debian/Ubuntu)
sudo apt install bubblewrap
```

## 2. Configurar o Cline

Uma pasta de dados por executor. A chave fica nela, nunca no `config.toml` nem no repositório.

```bash
cline auth --data-dir ~/.local/share/cognoia/cline-nuvem   # OpenRouter e o modelo
cline auth --data-dir ~/.local/share/cognoia/cline-local   # só se houver modelo local
```

O Cline nunca usa modelo Claude. Sem `-P` e `-m` no comando, o padrão dele é um Claude.

## 3. Registrar os executores

Em `~/.config/cognoia/config.toml`, que vale para todos os projetos da máquina. Modelo de entrada
(troque o modelo pelo que escolheu; `<CLINE>` é a pasta do pacote, em `$(npm root -g)/cline`):

```toml
questboard = true

[quest_agents.cline-nuvem]
cmd = "cline --data-dir /home/SEU_USUARIO/.local/share/cognoia/cline-nuvem -P openrouter -m {model} -y"
model = "deepseek/deepseek-v4.1-flash-1214"
sandbox = true
read_dirs = ["<CLINE>"]
write_dirs = ["~/.local/share/cognoia/cline-nuvem"]
env = { CLINE_TRUST_WORKSPACE = "1" }
```

`CLINE_TRUST_WORKSPACE` desliga a confirmação de pasta confiável do Cline: poste só missões suas.
As demais opções estão no [README do Cognoia](https://github.com/Croncl/cognoia#readme).

## 4. Em cada projeto

```bash
cognoia init
cognoia quest run --to cline-nuvem --watch
```

Copie para o `CLAUDE.md` do projeto a seção "Missões (orquestração)" [deste](../CLAUDE.md) e ajuste os tipos de
missão. Para projeto com Blender, mande essas missões para o executor de nuvem e peça o script Python junto com
uma imagem renderizada.

Os comandos do dia a dia estão no [README](../README.md#delegar-tarefas-ao-cline-missões).
