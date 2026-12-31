# strata-llm-base

Base para rodar uma **IA de texto no seu próprio computador**, num notebook com GPU de 6 GB e 32 GB de RAM,
e usá-la em vários projetos. O kit instala, inicia e testa o modelo **Qwen4-35B-A3B** (Compact v3) no motor
[Strata](https://github.com/Niko1221/Strata), sempre em `127.0.0.1` e com chave de API.

> Kit **não oficial**: não é feito nem mantido pelos autores do Strata ou do Qwen.

**Estado (24/12/2026):** funcionando num notebook com RTX 4050 de 6 GB, 32 GB de RAM e Debian 13, a cerca de **26 a
28 tokens por segundo**. Passaram os testes de servidor, velocidade, texto longo e segurança básica. Falta o teste de 30
minutos de uso e a instalação do zero em outra máquina.

**Vai continuar o projeto?** Comece por [docs/HANDOFF.md](docs/HANDOFF.md): o que está pronto, o que falta e o próximo
passo.

## Como funciona

Tudo o que você pergunta é processado dentro do computador. A internet serve para baixar e atualizar os
programas e o modelo.

```mermaid
flowchart TB
  subgraph PC["🔒 SEU COMPUTADOR: perguntas e respostas ficam aqui"]
    direction TB
    VOCE(["👤 Você<br/>digita ou fala"])

    subgraph TELAS["1. Telas e projetos"]
      direction LR
      CHAT["💬 Chat do Strata<br/>no navegador, porta 8080"]
      EDITOR["🧑‍💻 VSCodium ou VS Code<br/>com a extensão Cline"]
      V2P["🎙️ voice2prompt<br/>transforma fala<br/>em texto organizado"]
      OUTROS["🧩 Seus outros projetos<br/>docs/CONECTAR.md"]
    end

    PORTA["2. 🔑 Porta de entrada<br/>127.0.0.1:8080<br/>só este computador<br/>só com a chave<br/>um pedido por vez"]

    STRATA["3. ⚙️ Strata, o motor<br/>carrega o modelo<br/>e gera a resposta"]

    subgraph MODELO["4. 🧠 Qwen4-35B-A3B, dividido entre as peças"]
      direction LR
      GPU["Placa de vídeo<br/>6 GB, rápida<br/>partes mais usadas"]
      RAM["Memória RAM<br/>32 GB<br/>as demais partes"]
      SSD["Disco SSD<br/>31 GB<br/>arquivos do modelo"]
    end

    KIT["🛠️ Este kit<br/>instala, inicia,<br/>testa e para"]
  end

  NET["🌐 Internet<br/>Strata e modelo"]

  VOCE <--> CHAT & EDITOR & V2P & OUTROS
  CHAT & EDITOR & OUTROS <--> PORTA
  V2P <-->|"pergunta desce, resposta sobe"| PORTA
  PORTA <--> STRATA
  STRATA <--> GPU & RAM & SSD
  KIT -->|controla| STRATA
  NET -.->|"só para baixar e atualizar"| KIT

  classDef pessoa fill:#fff3cd,stroke:#9a5f0a,color:#3a2500
  classDef tela fill:#dbeafe,stroke:#1a6fce,color:#0d1a2e
  classDef chave fill:#fde2dc,stroke:#b8432c,color:#3a0f06
  classDef motor fill:#d5f5ef,stroke:#0b7a6f,color:#06302b
  classDef peca fill:#e8e3fb,stroke:#5b3fc4,color:#1d1147
  classDef fora fill:#eeeeee,stroke:#666666,color:#222222,stroke-dasharray:5 5
  class VOCE pessoa
  class CHAT,EDITOR,V2P,OUTROS tela
  class PORTA chave
  class STRATA,KIT motor
  class GPU,RAM,SSD peca
  class NET fora
```

**O caminho de uma pergunta:**

1. Você escreve no chat ou no editor de código, fala no voice2prompt ou usa outro projeto seu.
2. O pedido entra pela porta 8080, que só aceita este computador e exige a chave.
3. O Strata recebe o pedido. Se já houver outro em andamento, este espera a vez.
4. O modelo gera a resposta, palavra por palavra. Ele é grande demais para uma placa de 6 GB, então o Strata
   deixa as partes mais usadas na placa de vídeo e o resto na memória RAM.
5. A resposta volta para a tela de onde saiu a pergunta.

**Por que cabe:** o Qwen4-35B-A3B é um modelo MoE ("mistura de especialistas"). Ele é formado por muitos
blocos especialistas, mas usa só alguns a cada palavra. Os outros podem esperar na RAM.

Os detalhes técnicos estão em [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

## O que você precisa

| Item | Mínimo | Observação |
|---|---|---|
| Sistema | Linux x86-64 (feito e testado no Debian 13) | No Windows, use o instalador do próprio Strata |
| GPU | NVIDIA RTX com 6 GB, ou Radeon 780M | NVIDIA usa o Strata; as outras, o llama.cpp. Veja [docs/PLACAS.md](docs/PLACAS.md) |
| Driver NVIDIA | **580.65+** (ou 575.51+ com o motor CUDA 12) | O Debian 13 traz o 550: veja [docs/DRIVER.md](docs/DRIVER.md) |
| CPU | com AVX2, FMA e F16C | Intel de 4ª geração ou mais nova |
| RAM | 32 GB | 16 GB abre, mas fica lento |
| Disco | 60 GB livres em SSD | Modelo 15,3 GB + tabela de n-gramas ~11,5 GB + extras |
| Programas | `curl`, `openssl`, `python3`, `iproute2` | Docker só para o voice2prompt |

## Início rápido

```bash
git clone https://github.com/Croncl/strata-llm-base.git
cd strata-llm-base
bash instalar.sh tudo
```

O `tudo` confere o computador, instala o motor certo para a placa (Strata com NVIDIA, llama.cpp nas outras), baixa o modelo (cerca de 30 GB), inicia, testa e oferece criar ícones
na área de trabalho e no menu. Ele pergunta antes de executar o instalador do Strata e antes de baixar o modelo. Se parar no meio, rode de
novo: o que já está pronto é pulado.

O driver da NVIDIA fica por sua conta, porque a troca exige senha de administrador e reinício. Se faltar, o `tudo`
para, avisa e continua na próxima vez ([docs/DRIVER.md](docs/DRIVER.md)).

### Ícone na área de trabalho

<img src="docs/img/painel-escuro.png" alt="Janela IA local com o modelo ligado e os botões iniciar, abrir chat e encerrar" width="300">

```bash
bash instalar.sh atalhos area   # cria só o ícone "IA local" na área de trabalho
```

Um clique duplo abre uma janela que mostra se o modelo está ligado, com os botões **Iniciar modelo**, **Abrir chat** e
**Encerrar modelo**. A janela usa as cores do tema do sistema (claro ou escuro). Fechar a janela não encerra o modelo. Em outra máquina, rode o mesmo comando depois de instalar:
o ícone é gerado com o caminho daquela máquina, por isso não adianta copiar o arquivo de um computador para outro.

A janela usa o `tkinter` do Python (no Debian: `sudo apt install python3-tk`). Em alguns ambientes (GNOME), é preciso
clicar no ícone com o botão direito e escolher **Permitir execução**. Detalhes em [docs/PAINEL.md](docs/PAINEL.md).

### No dia a dia

| Quero | Comando | Ou no menu |
|---|---|---|
| Janela com iniciar, encerrar, chat e escolha do modelo | `bash instalar.sh painel` | IA local: painel |
| Instalar ou trocar o modelo (llama.cpp) | `bash instalar.sh modelo` | na janela: Escolher modelo |
| Ver os modelos, ou acrescentar um seu | `bash instalar.sh modelo listar` ou `modelo adicionar` | |
| Abrir o chat | | IA local: chat |
| Iniciar o modelo | `bash instalar.sh iniciar` | IA local: iniciar |
| Parar e liberar a placa de vídeo | `bash instalar.sh parar` | IA local: parar |
| Ver se está rodando | `bash instalar.sh estado` | |
| Iniciar sozinho ao entrar na sessão | `bash instalar.sh autoiniciar` | |
| Criar ou remover os ícones | `bash instalar.sh atalhos` ou `atalhos remover` | |

Depois de reiniciar o computador, o modelo não volta sozinho, a menos que você ligue o `autoiniciar`.

### Passo a passo

O `tudo` chama estes passos, que também funcionam separados. `bash instalar.sh` sem nada mostra um menu.

```bash
bash instalar.sh verificar  # 1. confere o computador; não muda nada
bash instalar.sh strata     # 2. instala o Strata: baixa, confere o sha256, mostra e pergunta antes de executar
bash instalar.sh plano      # 3. mostra o que será baixado, sem iniciar
bash instalar.sh iniciar    # 4. baixa o que faltar e inicia em 127.0.0.1:8080, com chave
bash instalar.sh testar     # 5. testes T1 a T3: servidor, primeira resposta, velocidade
bash instalar.sh seguranca  # 6. testes S1 e S3: portas só locais e API exige chave
```

### Conversar com o modelo

1. Abra http://127.0.0.1:8080.
2. Mostre a chave com `cat ~/.config/ia-local/strata.key` e copie.
3. Na página, abra **About**, cole em **API key** e clique em **Save key** (só na primeira vez).
4. Na mesma aba dá para escolher **Português** em **Language**. Depois, volte para **Chat**.

### Por que um script e não um executável?

Um executável fechado pediria confiança cega. O `instalar.sh` é texto curto, e cada passo chama
um script em [scripts/](scripts/) que dá para ler em poucos minutos. É a mesma regra que o kit aplica ao
instalador do Strata: ler antes de executar.

## Configuração

No primeiro uso o kit cria `~/.config/ia-local/` (permissão 700) com:

| Arquivo | Conteúdo |
|---|---|
| `ia-local.env` | modelo, contexto, porta, rascunho, portas dos seus projetos e opções extras (modelo em [config/ia-local.env.example](config/ia-local.env.example)) |
| `strata.key` | chave da API, gerada com `openssl rand -hex 32` (permissão 600). Nunca vai para o Git |

Para usar a chave em outro programa (voice2prompt, OpenCode, curl):

```bash
curl http://127.0.0.1:8080/v1/models -H "Authorization: Bearer $(cat ~/.config/ia-local/strata.key)"
```

## Usar nos seus projetos

Qualquer programa que fale a API da OpenAI pode usar este servidor: basta o endereço
`http://127.0.0.1:8080/v1`, o nome do modelo e a chave. Exemplos em Python, Docker e a migração do Ollama
estão em **[docs/CONECTAR.md](docs/CONECTAR.md)**.

Em Python, copie [exemplos/cliente.py](exemplos/cliente.py) para o seu projeto: é um arquivo só, sem dependências.

```python
from cliente import LLM
print(LLM().perguntar("Explique o que é um modelo MoE em 2 frases."))
```

## Usar no VSCodium e no VS Code

A extensão Cline é a tela dentro do editor. Quem responde é o Qwen4, no seu computador.

```mermaid
flowchart TB
  P1["Passo 1 ▶️ Ligue o modelo<br/>bash instalar.sh iniciar"]
  P2["Passo 2 🧩 Configure o Cline<br/>bash instalar.sh editor"]
  P3["Passo 3 🔄 Recarregue o editor<br/>Ctrl+Shift+P, Reload Window"]
  P4["Passo 4 💬 Abra o Cline<br/>e mande um oi"]
  Q{"Ele respondeu?"}
  OK["✅ Pronto!<br/>Peça uma tarefa pequena"]
  E1["🔌 Connection error<br/>O modelo está parado:<br/>volte ao passo 1"]
  E2["🔑 Erro 401<br/>Falta a chave:<br/>cole em API Key"]

  P1 --> P2 --> P3 --> P4 --> Q
  Q -->|Sim| OK
  Q -->|Não| E1 & E2

  classDef passo fill:#dbeafe,stroke:#1a6fce,color:#0d1a2e
  classDef pergunta fill:#fff3cd,stroke:#9a5f0a,color:#3a2500
  classDef certo fill:#d5f5ef,stroke:#0b7a6f,color:#06302b
  classDef erro fill:#fde2dc,stroke:#b8432c,color:#3a0f06
  class P1,P2,P3,P4 passo
  class Q pergunta
  class OK certo
  class E1,E2 erro
```

Os passos 2 e 3 são só na primeira vez. Nos outros dias, ligue o modelo e abra o Cline.

Para ver a chave: `cat ~/.config/ia-local/strata.key`. Não a publique nem a envie a ninguém.

Os campos do Cline, um por um, e os cuidados de uso estão em **[docs/EDITOR.md](docs/EDITOR.md)**.

## Delegar tarefas ao Cline (missões)

O Claude Code divide o trabalho em missões e revisa; o Cline, no terminal, executa. O quadro é do
[Cognoia](https://github.com/Croncl/cognoia), cujo README explica a configuração. Os executores ficam em
`[quest_agents]` no `.cognoia/config.toml`, e as regras de quem faz o quê, no [CLAUDE.md](CLAUDE.md).

| Executor | Modelo | Para quê |
|---|---|---|
| `cline` | Qwen4, local | código e dados que não podem sair do computador |
| `cline-nuvem` | DeepSeek Flash (OpenRouter, pago) | tarefas longas |
| `cline-free` | `openrouter/free` (cota diária) | missões pequenas, sem dado sensível |

**1. Ligue o modelo local** (só para o `cline`):

```bash
bash instalar.sh iniciar
```

**2. Abra um terminal para cada executor que for usar** e deixe aberto (Ctrl+C para parar):

```bash
cognoia quest run --to cline --watch
cognoia quest run --to cline-nuvem --watch
cognoia quest run --to cline-free --watch
```

Rode todos dentro da pasta do projeto. Eles só gastam recursos quando pegam uma missão.

**3. Peça ao Claude Code**, em outra janela, por exemplo:

> Divida esta tarefa em missões, poste para os executores conforme o CLAUDE.md e revise as entregas.

Para postar à mão:

```bash
cognoia quest post "Título claro do que fazer" --to cline --accept "Como saber que ficou pronto"
```

**4. Acompanhe e revise:**

```bash
cognoia quest board          # o quadro
cognoia quest show Q-007     # uma missão: histórico e resultado
cognoia quest approve Q-007  # aprovar não faz merge
git merge quest/Q-007
cognoia quest clean Q-007    # remove a cópia de trabalho
```

**Antes de postar:**

- Faça commit: o executor trabalha numa cópia do último commit e não vê o resto.
- Toda missão precisa gerar um commit; só ler ou listar não é entregue.
- Missões em paralelo devem mexer em arquivos diferentes.
- O executor aprova as próprias ações. Com `sandbox = true` ele só grava na cópia da missão e nas pastas
  liberadas, mas tem rede: pode enviar para fora o que consegue ler.
- O Cline nunca usa modelo Claude.
- Missão `blocked`: veja o motivo com `quest show`; depois `quest reopen` ou `quest cancel`.

## Usar com o voice2prompt

O voice2prompt fala com o Strata pela API da OpenAI (branch `strata` do voice2prompt, ADR 0010). Em
24/12/2026 esse branch ainda não estava publicado no GitHub.
Com o Strata rodando (`bash instalar.sh iniciar`), no voice2prompt:

```bash
cp .env.example .env     # LLM_BASE_URL=http://127.0.0.1:8080/v1 e a chave em ~/.config/ia-local/strata.key
docker compose up -d --build
```

Abra http://127.0.0.1:8000. O app usa a rede do host e também escuta só em `127.0.0.1`.
Depois rode `bash instalar.sh seguranca` aqui: o S1 confere a porta do Strata e as portas listadas em
`PORTAS_APPS` no `ia-local.env`.

## Que motor usar em outro computador

```bash
bash instalar.sh diagnostico
```

Olha o processador, a memória e a placa e diz o melhor caminho, inclusive em máquinas sem NVIDIA. Não muda nada. O
comparativo dos motores e o plano para a Radeon 780M estão em **[docs/COMPARATIVO.md](docs/COMPARATIVO.md)**.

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
| T1–T3 (motor) | `bash instalar.sh testar` | automático |
| S1, S3 (segurança) | `bash instalar.sh seguranca` | automático |
| T4–T10, S2, S4–S8, V1–V7 | à mão (T4, T5 e parte do T7 já feitos) | [docs/TESTES.md](docs/TESTES.md) |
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

- [docs/HANDOFF.md](docs/HANDOFF.md): onde o projeto parou e como continuar
- [docs/CONECTAR.md](docs/CONECTAR.md): como ligar outro projeto a este servidor
- [docs/PLACAS.md](docs/PLACAS.md): em que placas de vídeo funciona, e o caso da Radeon 780M
- [docs/COMPARATIVO.md](docs/COMPARATIVO.md): que motor usar em cada computador, e o plano para a 780M
- [docs/EDITOR.md](docs/EDITOR.md): usar no VSCodium e no VS Code
- [docs/PAINEL.md](docs/PAINEL.md): ícone na área de trabalho para iniciar e encerrar
- [docs/IDEIAS.md](docs/IDEIAS.md): o que construir em volta do modelo: arquivos grandes, busca, grafo, memória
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
| Download interrompido | rode `bash instalar.sh iniciar` de novo: o Strata continua de onde parou |
| `strata` não encontrado | abra um novo terminal, ou use `~/.local/bin/strata` |
| Falta de memória | `STRATA_DRAFTING=off`, `STRATA_CONTEXT=16k` ou `STRATA_EXTRA=--kv q4_0` no `ia-local.env`, depois `bash instalar.sh reiniciar` |
| Cline: "Connection error" | o modelo está parado: `bash instalar.sh iniciar` |
| Cline: erro 401 | falta a chave no campo **API Key**: veja [docs/EDITOR.md](docs/EDITOR.md#se-der-erro) |
| Porta ocupada | `STRATA_PORT=8081` no `ia-local.env` |
| Quero escolher pelas telas do Strata | `STRATA_TUI=1 bash instalar.sh iniciar` |

## Licença

[MIT](LICENSE) para o conteúdo deste repositório. O Strata e o modelo Qwen não são distribuídos aqui e têm
licenças próprias.
