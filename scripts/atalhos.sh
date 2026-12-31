#!/usr/bin/env bash
# Atalhos no menu e na área de trabalho, painel e início automático (ADRs 0011 e 0013). Só mexe na pasta pessoal.
# Uso: scripts/atalhos.sh criar | area | painel | remover | autoiniciar | nao-autoiniciar | abrir | iniciar | parar
# shellcheck source=scripts/lib.sh
. "$(dirname "$0")/lib.sh"
carregar_conf
MENU="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
AUTO="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
P=strata-llm-base
AREA=$(xdg-user-dir DESKTOP 2>/dev/null || true)
# xdg-user-dir devolve a própria HOME quando não há área de trabalho configurada
[ -n "$AREA" ] && [ "$AREA" != "$HOME" ] || AREA="$HOME/Desktop"

avisar() { if tem notify-send; then notify-send -a "IA local" "IA local" "$1" || true; fi; info "$1"; }

# atalho ARQUIVO NOME DESCRIÇÃO ÍCONE AÇÃO
atalho() {
  case "$RAIZ" in *[\"\`\$\\%]*) morrer "A pasta do kit tem caracteres que o menu não aceita: $RAIZ" ;; esac
  mkdir -p "$(dirname "$1")"
  cat >"$1" <<FIM
[Desktop Entry]
Type=Application
Name=$2
Comment=$3
Exec=bash "$RAIZ/scripts/atalhos.sh" $5
Icon=$4
Terminal=false
Categories=Utility;
FIM
  ok "$1"
}

icone_area() {
  atalho "$AREA/$P.desktop" "IA local" "Iniciar, encerrar e abrir o chat" utilities-system-monitor painel
  chmod +x "$AREA/$P.desktop"
  # Marca como confiável, para o ambiente gráfico não perguntar a cada clique (onde houver suporte)
  if tem gio; then gio set "$AREA/$P.desktop" metadata::trusted true 2>/dev/null || true; fi
}

painel() {
  python3 -c 'import tkinter' 2>/dev/null || { avisar "Falta a biblioteca da janela: sudo apt install python3-tk"; return 1; }
  exec python3 "$RAIZ/ferramentas/painel.py" "$STRATA_URL" "${LLAMA_PASTA:-$HOME/llm}"
}

ligar() {
  curl -fsS --max-time 5 "$STRATA_URL/health" >/dev/null 2>&1 && return 0
  avisar "Iniciando o modelo. Leva cerca de um minuto."
  bash "$RAIZ/scripts/strata.sh" iniciar || { avisar "Não iniciou. Rode no terminal: bash instalar.sh iniciar"; return 1; }
}

case "${1:-}" in
  criar)
    atalho "$MENU/$P-painel.desktop" "IA local: painel" "Iniciar, encerrar e abrir o chat" utilities-system-monitor painel
    atalho "$MENU/$P-chat.desktop" "IA local: chat" "Abre o chat (inicia o modelo se preciso)" internet-chat abrir
    atalho "$MENU/$P-iniciar.desktop" "IA local: iniciar" "Carrega o modelo na placa de vídeo" media-playback-start iniciar
    atalho "$MENU/$P-parar.desktop" "IA local: parar" "Descarrega o modelo e libera a placa de vídeo" media-playback-stop parar
    icone_area
    info "Se mudar a pasta do kit de lugar, rode este passo de novo."
    ;;
  area) icone_area ;;
  painel) painel ;;
  remover)
    rm -f "${MENU:?}/${P:?}-painel.desktop" "${AREA:?}/${P:?}.desktop"
    rm -f "${MENU:?}/${P:?}-chat.desktop" "${MENU:?}/${P:?}-iniciar.desktop" "${MENU:?}/${P:?}-parar.desktop"
    rm -f "${AUTO:?}/${P:?}.desktop"
    ok "Atalhos e início automático removidos"
    ;;
  autoiniciar)
    atalho "$AUTO/$P.desktop" "IA local: iniciar" "Carrega o modelo ao entrar na sessão" media-playback-start iniciar
    info "O modelo vai ocupar quase toda a placa de vídeo sempre que você entrar. Para desfazer: nao-autoiniciar"
    ;;
  nao-autoiniciar)
    rm -f "${AUTO:?}/${P:?}.desktop"
    ok "Início automático desligado"
    ;;
  abrir) ligar && xdg-open "$STRATA_URL" ;;
  iniciar) ligar && avisar "Pronto em $STRATA_URL" ;;
  parar) bash "$RAIZ/scripts/strata.sh" parar && avisar "Modelo parado. A placa de vídeo está livre." ;;
  *) morrer "Uso: $0 criar | area | painel | remover | autoiniciar | nao-autoiniciar | abrir | iniciar | parar" ;;
esac
