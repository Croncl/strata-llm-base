# 0011 — Um comando para tudo, atalhos no menu e início automático opcional

- **Status:** Aceita
- **Data:** 2026-12-24

## Contexto
Instalar exigia seis passos na ordem certa, e abrir o chat exigia um terminal. O usuário pediu um instalador que faça
tudo.

## Decisão
- `bash instalar.sh tudo` chama os scripts que já existem, na ordem, e pula o que está pronto. Interrompido, é só rodar
  de novo.
- Continua perguntando antes de executar o instalador do Strata (ADR 0004) e antes de baixar o modelo.
- `atalhos` cria três ícones no menu (chat, iniciar, parar) na pasta pessoal, sem `sudo`.
- `autoiniciar` é opcional e desligado por padrão, porque o modelo ocupa quase toda a placa de vídeo.

## Alternativas consideradas
- Instalar também o driver NVIDIA: exige `sudo` e reinício, e pode deixar o computador sem tela (ADR 0005).
- Serviço do systemd: o `strata launch` já roda em segundo plano, e o início pela sessão gráfica é mais fácil de
  desfazer.
- Executável fechado: recusado na ADR 0002.

## Consequências
- Os atalhos guardam o caminho do kit: se a pasta mudar de lugar, é preciso criá-los de novo.
- Só para ambientes gráficos que seguem o padrão freedesktop (GNOME, KDE, LXQt, XFCE e outros).
