#!/usr/bin/env bash
# Liga o VSCodium ou o VS Code ao Strata pela extensão Cline (docs/EDITOR.md, ADR 0010).
# Uso: scripts/editor.sh [--substituir]
# shellcheck source=scripts/lib.sh
. "$(dirname "$0")/lib.sh"
carregar_conf
EXTENSAO=saoudrizwan.claude-dev # Cline, publicado pelos autores no Open VSX e no Marketplace

titulo "Servidor"
[ -s "$KEY_FILE" ] || morrer "Sem chave em $KEY_FILE. Inicie com: ./instalar.sh iniciar"
curl -fsS --max-time 10 "$STRATA_URL/health" >/dev/null 2>&1 ||
  morrer "O Strata não responde em $STRATA_URL. Inicie com: ./instalar.sh iniciar"
ok "Strata respondendo em $STRATA_URL"

titulo "Extensão Cline"
achou=
for editor in codium code; do
  tem "$editor" || continue
  achou=1
  instaladas=$("$editor" --list-extensions 2>/dev/null || true)
  if grep -qix "$EXTENSAO" <<<"$instaladas"; then
    ok "$editor: Cline já instalado"
  elif confirmar "Instalar a extensão Cline ($EXTENSAO) no $editor?"; then
    if "$editor" --install-extension "$EXTENSAO"; then ok "$editor: Cline instalado"
    else falha "$editor: a instalação falhou"
    fi
  else
    info "$editor: não instalado. Para instalar depois: $editor --install-extension $EXTENSAO"
  fi
done
[ -n "$achou" ] || aviso "Nem codium nem code encontrados. A configuração vale quando você instalar um deles."

titulo "Configuração"
if python3 "$RAIZ/ferramentas/configurar_cline.py" --url "$STRATA_URL/v1" --key-file "$KEY_FILE" "$@"; then
  ok "Pronto. No editor: Ctrl+Shift+P, 'Reload Window', e clique no ícone do Cline na barra lateral"
else
  falha "O Cline não foi configurado"
fi
[ "$FALHAS" -eq 0 ]
