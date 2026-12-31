#!/usr/bin/env bash
# Baixa o llama.cpp e um modelo, conferindo o sha256, e passa a usá-los (ADR 0016). Não usa sudo.
# Uso: scripts/modelo.sh [MODELO] [PASTA] [--sim]
#      scripts/modelo.sh listar | adicionar ARQUIVO.gguf|NOME_NO_OLLAMA [ID]
#   MODELO  id do catálogo (ex.: UD-IQ3_XXS). Sem ele, usa o que o diagnóstico recomenda.
#           "Compact" volta para o Strata, se ele estiver instalado (placas NVIDIA).
#   PASTA   onde guardar tudo. Padrão: a pasta já em uso ou ~/llm
#   --sim   não pergunta (usado pelo painel)
# Rodar de novo com outro modelo troca o modelo em uso. O que já foi baixado não é baixado outra vez.
# shellcheck source=scripts/lib.sh
. "$(dirname "$0")/lib.sh"
CATALOGO="$RAIZ/ferramentas/catalogo.py"
case "${1:-}" in listar | adicionar) exec python3 "$CATALOGO" "$@" ;; esac
carregar_conf

sim='' posicionais=()
for a in "$@"; do
  case "$a" in --sim) sim=1 ;; -*) morrer "Opção desconhecida: $a" ;; *) posicionais+=("$a") ;; esac
done
modelo="${posicionais[0]:-}"
pasta="${posicionais[1]:-${LLAMA_PASTA:-$HOME/llm}}"
case "$pasta" in /*) ;; *) morrer "Informe a pasta pelo caminho completo: $pasta" ;; esac

apelido='' apelido_antes="${LLAMA_ALIAS:-qwen4-35b-a3b}"
no_ar() { curl -fsS --max-time 5 "$STRATA_URL/health" >/dev/null 2>&1; }
# usar CHAVE VALOR...: grava a configuração; se o servidor estava ligado, reinicia já com ela
usar() {
  local ligado=''
  if no_ar; then ligado=1; bash "$RAIZ/scripts/strata.sh" parar; fi
  while [ $# -gt 1 ]; do gravar_conf "$1" "$2"; shift 2; done
  ok "Em uso: $modelo"
  [ "$apelido_antes" = "$apelido" ] || info "Se usa o Cline, atualize o nome do modelo: bash instalar.sh editor"
  if [ -n "$ligado" ]; then bash "$RAIZ/scripts/strata.sh" iniciar
  else info "Para ligar: bash instalar.sh iniciar"
  fi
}

if [ "$modelo" = Compact ]; then
  apelido=qwen4-35b-a3b-compact
  strata_bin >/dev/null || morrer "O Strata não está instalado. Rode no terminal: bash instalar.sh tudo"
  usar MOTOR strata
  exit 0
fi

[ "$(uname -m)" = x86_64 ] || morrer "O pacote pronto do llama.cpp usado aqui é só para x86_64"
tem curl || morrer "curl não encontrado (sudo apt install curl)"

if [ -z "$modelo" ]; then
  modelo=$(python3 "$RAIZ/ferramentas/diagnostico.py" --modelo) ||
    morrer "Nenhum modelo cabe com folga neste computador. Veja: bash instalar.sh diagnostico"
fi
dados=$(python3 "$CATALOGO" dados "$modelo" "$pasta") || exit 1
{ read -r nome; read -r arquivo; read -r apelido; read -r argumentos; read -r pronto; } <<<"$dados" || true
motor=$(python3 "$CATALOGO" motor) || exit 1
{ read -r versao; read -r url; read -r sha; } <<<"$motor"
bin="$pasta/llama.cpp/llama-$versao/llama-server"

titulo "Instalar"
info "Modelo: $nome"
info "Pasta:  $pasta"
[ -n "$pronto" ] || info "O download tem dezenas de GB. Se cair, rode de novo: ele continua."
[ -n "$sim" ] || confirmar "Continuar?" || morrer "Nada foi alterado."

titulo "Programa (llama.cpp $versao)"
if [ -x "$bin" ]; then ok "Já instalado: $bin"
else
  mkdir -p "$pasta/llama.cpp"
  pacote=$(mktemp "$pasta/llama.cpp/pacote.XXXXXX")
  trap 'rm -f "$pacote"' EXIT
  curl -fL --no-progress-meter --retry 5 -o "$pacote" "$url"
  echo "$sha  $pacote" | sha256sum -c --quiet - || morrer "O sha256 do llama.cpp não confere"
  tar -xzf "$pacote" -C "$pasta/llama.cpp"
  [ -x "$bin" ] || morrer "O pacote não trouxe o llama-server esperado em $bin"
  ok "Instalado e conferido: $bin"
fi
placas=$("$bin" --list-devices 2>/dev/null | grep -E '^ +[A-Za-z]+[0-9]+:' || true)
if [ -n "$placas" ]; then ok "Placa encontrada:$placas"
else aviso "O llama.cpp não achou placa de vídeo (sudo apt install libvulkan1 mesa-vulkan-drivers). Vai usar o processador."
fi

titulo "Modelo"
python3 "$RAIZ/ferramentas/baixar_modelo.py" "$modelo" "$pasta/modelos" || morrer "O download não terminou"

titulo "Configuração"
# Até 28/12/2026 o rascunho do Qwen4 ficava em LLAMA_EXTRA; agora vem do catálogo, porque só serve para ele
[ "${LLAMA_EXTRA:-}" != "--spec-type draft-mtp --spec-draft-n-max 1" ] || LLAMA_EXTRA=''
usar MOTOR llamacpp LLAMA_PASTA "$pasta" LLAMA_BIN "$bin" LLAMA_MODELO "$arquivo" \
  LLAMA_ALIAS "$apelido" LLAMA_ARGS "$argumentos" LLAMA_EXTRA "${LLAMA_EXTRA:-}"
