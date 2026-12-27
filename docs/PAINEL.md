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
| Encerrar modelo | para o servidor e libera a placa de vídeo |

Fechar a janela (X ou Esc) **não** encerra o modelo. Tab troca de botão; Enter ou espaço aciona.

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
