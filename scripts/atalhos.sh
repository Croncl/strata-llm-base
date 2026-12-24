#!/usr/bin/env bash
# Atalhos no menu do sistema e início automático (ADR 0011). Só mexe na pasta pessoal.
# Uso: scripts/atalhos.sh criar | remover | autoiniciar | nao-autoiniciar | abrir | iniciar | parar
# shellcheck source=scripts/lib.sh
. "$(dirname "$0")/lib.sh"
carregar_conf
MENU="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
AUTO="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
P=strata-llm-base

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

ligar() {
  curl -fsS --max-time 5 "$STRATA_URL/health" >/dev/null 2>&1 && return 0
  avisar "Iniciando o modelo. Leva cerca de um minuto."
  bash "$RAIZ/scripts/strata.sh" iniciar || { avisar "Não iniciou. Rode no terminal: bash instalar.sh iniciar"; return 1; }
}

case "${1:-}" in
  criar)
    atalho "$MENU/$P-chat.desktop" "IA local: chat" "Abre o chat (inicia o modelo se preciso)" internet-chat abrir
    atalho "$MENU/$P-iniciar.desktop" "IA local: iniciar" "Carrega o modelo na placa de vídeo" media-playback-start iniciar
    atalho "$MENU/$P-parar.desktop" "IA local: parar" "Descarrega o modelo e libera a placa de vídeo" media-playback-stop parar
    info "Se mudar a pasta do kit de lugar, rode este passo de novo."
    ;;
  remover)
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
  *) morrer "Uso: $0 criar | remover | autoiniciar | nao-autoiniciar | abrir | iniciar | parar" ;;
esac
