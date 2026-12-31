# Painel: ícone para iniciar e encerrar o modelo

Uma janela pequena para quem não quer usar o terminal no dia a dia. A decisão está na
[ADR 0013](decisoes/0013-painel-na-area-de-trabalho.md).

| Tema escuro | Tema claro |
|---|---|
| ![Painel no tema escuro](img/painel-escuro.png) | ![Painel no tema claro](img/painel-claro.png) |

## Criar o ícone

Instale o kit primeiro (`bash instalar.sh tudo`). O `tudo` já oferece criar o ícone. Para criar só ele:

```bash
sudo apt install python3-tk      # só se faltar (Debian e Ubuntu)
bash instalar.sh atalhos area    # ícone "IA local" na área de trabalho
```

`bash instalar.sh atalhos` cria o ícone e também os atalhos do menu. `bash instalar.sh painel` abre a janela direto.
`bash instalar.sh atalhos remover` apaga o ícone e os atalhos.

**Em outra máquina**, rode os mesmos comandos lá. O ícone guarda o caminho da pasta do kit, então copiar o arquivo
`.desktop` de um computador para outro não funciona. Se a pasta mudar de lugar, crie o ícone de novo.

## O que a janela faz

| Parte | Significado |
|---|---|
| Ponto verde | o modelo responde no endereço mostrado |
| Ponto cinza | o modelo está desligado |
| Ponto amarelo e barra | um comando está em andamento; os botões esperam |
| Iniciar modelo | o mesmo que o atalho "iniciar"; leva cerca de um minuto |
| Abrir chat no navegador | inicia o modelo se preciso e abre o chat |
| Escolher modelo | mostra o que cabe neste computador, baixa e passa a usar (veja abaixo) |
| Encerrar modelo | para o servidor e libera a placa de vídeo |

Fechar a janela (X ou Esc) **não** encerra o modelo. Tab troca de botão; Enter ou espaço aciona.

## Escolher o modelo

A janela mostra o processador, a memória e a placa, e uma tabela com a recomendação já marcada
([ADR 0016](decisoes/0016-escolha-do-modelo-pela-maquina.md)). Cada modelo diz se **cabe**, se fica **apertado** ou se
**não cabe**, quanta memória usa e quanto falta baixar.

1. Escolha o modelo e a pasta. Prefira um SSD com 40 GB livres.
2. Clique em **Usar este modelo**. Se precisar baixar, a janela mostra a porcentagem, a velocidade e o tempo que falta.
3. Se o modelo estava ligado, ele reinicia já com a escolha nova. Senão, clique em **Iniciar modelo**.
4. Se usa o Cline e trocou de família (Qwen4 para GLM, por exemplo), rode `bash instalar.sh editor`.

Se a internet cair ou o computador desligar, escolha o mesmo modelo de novo: o download continua de onde parou. O que já
foi baixado não é baixado outra vez, então voltar a um modelo anterior é rápido.

No terminal: `bash instalar.sh modelo listar` e `bash instalar.sh modelo UD-IQ3_XXS /pasta`.

## Acrescentar um modelo

**Que já está no computador** (um arquivo GGUF ou um modelo do Ollama). Nada é copiado:

```bash
bash instalar.sh modelo adicionar /pasta/modelo.gguf
bash instalar.sh modelo adicionar gpt-oss:20b MeuGptOss    # nome no Ollama e, se quiser, um nome seu
```

**Para baixar da internet:** crie a entrada em `~/.config/ia-local/modelos.json`. Ele aparece na janela na próxima vez:

```json
{
  "versao": 1,
  "modelos": [
    {
      "id": "Modelo-Q4",
      "titulo": "Nome na janela",
      "qualidade": "boa",
      "nota": "frase que aparece ao escolher",
      "argumentos": "",
      "fontes": ["https://huggingface.co/DONO/REPOSITORIO/resolve/main"],
      "arquivos": [{"caminho": "modelo-Q4_K_M.gguf", "bytes": 123, "sha256": "64 letras e números"}]
    }
  ]
}
```

O tamanho e o sha256 estão na página do arquivo no Hugging Face. `argumentos` são opções do `llama-server` só desse
modelo. Para oferecer um modelo a todos que usam o kit, a mesma entrada vai em `config/modelos.json`; com
`recomendar_a_partir_gib`, ele passa a ser o recomendado a partir daquela memória.

Só use modelos de fontes em que você confia.

## Cores

A janela lê a paleta do LXQt (`~/.config/lxqt/lxqt.conf`) ou do KDE (`~/.config/kdeglobals`). Nos demais ambientes,
usa tema claro ou escuro conforme o GNOME ou o GTK. As cores são lidas ao abrir: depois de trocar o tema, feche e
abra a janela.

## Se algo der errado

| Situação | O que fazer |
|---|---|
| Nada abre e aparece o aviso "Falta a biblioteca da janela" | `sudo apt install python3-tk` |
| O ambiente pergunta o que fazer com o arquivo | escolha **Executar** (no GNOME: botão direito, **Permitir execução**) |
| "Não deu certo" ao iniciar | leia o final do registro em `~/.local/share/ia-local/painel.log` |

Testado em 26/12/2026 no LXQt (Debian 13): abertura, temas e estados por captura de tela. KDE e GNOME não foram
testados numa máquina real.
