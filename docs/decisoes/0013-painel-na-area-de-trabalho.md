# 0013 — Ícone na área de trabalho com janela para iniciar e encerrar

- **Status:** Aceita
- **Data:** 2026-12-26

## Contexto
Os atalhos da ADR 0011 ficam no menu, um por ação, e não mostram se o modelo está ligado. O usuário pediu um único
ícone na área de trabalho, com a escolha de iniciar ou encerrar, fácil de reproduzir em outras máquinas.

## Decisão
- `ferramentas/painel.py`: janela em `tkinter` com o estado do modelo e os botões iniciar, abrir chat e encerrar.
- As cores vêm do tema do usuário (paleta do LXQt ou do KDE); sem paleta, claro ou escuro conforme o GNOME/GTK.
- Os botões chamam `scripts/atalhos.sh`: a lógica continua num lugar só.
- O arquivo `.desktop` não é versionado; `bash instalar.sh atalhos area` o gera com o caminho de cada máquina.

## Alternativas consideradas
- `zenity`, `kdialog` ou `yad`: nenhum vem instalado no LXQt da máquina de referência.
- Menu no terminal (`whiptail`): exige abrir um terminal e não atualiza o estado sozinho.
- Um `.desktop` pronto no repositório: o caminho do kit muda de máquina para máquina.

## Consequências
- Precisa do pacote `python3-tk`; sem ele, o ícone avisa o que instalar.
- Se a pasta do kit mudar de lugar, é preciso criar o ícone de novo.
