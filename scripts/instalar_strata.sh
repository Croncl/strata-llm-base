#!/usr/bin/env bash
# Instala ou atualiza o Strata pela forma segura (plano, seções 4 e 10.4):
# baixa o instalador, mostra o sha256 e o conteúdo, e só executa se você confirmar.
# shellcheck source=scripts/lib.sh
. "$(dirname "$0")/lib.sh"

# Repositório oficial (não é fork): github.com/Niko1221/Strata
BASE="${STRATA_RELEASE_URL:-https://github.com/Niko1221/Strata/releases/latest/download}"
URL="$BASE/install.sh"

if b=$(strata_bin); then
  ok "Strata já instalado: $("$b" --version 2>/dev/null | head -1)"
  if confirmar "Procurar atualização (strata update --check)?"; then
    "$b" update --check || true
    confirmar "Atualizar agora (strata update)?" && "$b" update
  fi
  exit 0
fi

tem curl || morrer "curl não encontrado (sudo apt install curl)"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

titulo "Baixando o instalador (sem executar)"
info "$URL"
curl -fsSL --connect-timeout 15 --max-time 120 "$URL" -o "$tmp/install.sh" || morrer "Falha no download"
soma=$(sha256sum "$tmp/install.sh" | cut -d' ' -f1)
ok "Baixado: $(wc -l <"$tmp/install.sh") linhas, sha256 $soma"
if curl -fsSL --connect-timeout 15 --max-time 60 "$BASE/SHA256SUMS.txt" -o "$tmp/SHA256SUMS.txt"; then
  esperado=$(awk '$2 ~ /(^|\*|\/)install\.sh$/ {print $1; exit}' "$tmp/SHA256SUMS.txt")
  if [ -z "$esperado" ]; then aviso "SHA256SUMS.txt não lista o install.sh: confira à mão"
  elif [ "$esperado" = "$soma" ]; then ok "Confere com o SHA256SUMS.txt do release"
  else morrer "sha256 diferente do SHA256SUMS.txt do release ($esperado). Nada foi executado."
  fi
else
  aviso "Não consegui baixar o SHA256SUMS.txt do release para conferir"
fi

titulo "O que o instalador faz (resumo automático; leia o arquivo inteiro)"
info "Linhas com sudo, downloads ou alteração de arquivos do sistema:"
grep -nE 'sudo|curl|wget|chmod|/etc/|/usr/|rm -' "$tmp/install.sh" | head -40 | sed 's/^/         /' || true

if [ -t 0 ] && confirmar "Abrir o instalador para leitura (${PAGER:-less})?"; then
  "${PAGER:-less}" "$tmp/install.sh"
fi

mkdir -p "$DADOS_DIR/instaladores"
copia="$DADOS_DIR/instaladores/strata-install-${soma:0:12}.sh"
cp "$tmp/install.sh" "$copia"
info "Cópia guardada para auditoria: $copia"

confirmar "Executar este instalador agora?" || { info "Nada foi executado."; exit 0; }
sh "$tmp/install.sh"

if b=$(strata_bin); then
  ok "Instalado: $("$b" --version 2>/dev/null | head -1)"
  case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) aviso "Abra um novo terminal ou acrescente ~/.local/bin ao PATH" ;; esac
  info "Próximo passo: ./instalar.sh plano"
else
  falha "O comando strata não apareceu. Veja a saída do instalador acima."
  exit 1
fi
