# shellcheck shell=bash disable=SC2034  # variáveis usadas pelos scripts que carregam este arquivo
# Funções comuns aos scripts. Use com: . "$(dirname "$0")/lib.sh"

set -euo pipefail
export LC_ALL=C.UTF-8 # números com ponto (lscpu, nvidia-smi) e mensagens previsíveis

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONF_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/ia-local"
CONF_FILE="$CONF_DIR/ia-local.env"
KEY_FILE="$CONF_DIR/strata.key"
DADOS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/ia-local"
RESULTADOS_DIR="$RAIZ/resultados"

FALHAS=0
AVISOS=0

# Sinais em texto (não dependem de cor: plano, seção 6.2)
if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then
  _verde=$'\e[32m' _amarelo=$'\e[33m' _vermelho=$'\e[31m' _negrito=$'\e[1m' _fim=$'\e[0m'
else
  _verde='' _amarelo='' _vermelho='' _negrito='' _fim=''
fi

ok()     { printf '%s[ OK ]%s %s\n' "$_verde" "$_fim" "$*"; }
aviso()  { printf '%s[AVISO]%s %s\n' "$_amarelo" "$_fim" "$*"; AVISOS=$((AVISOS + 1)); }
falha()  { printf '%s[FALHA]%s %s\n' "$_vermelho" "$_fim" "$*"; FALHAS=$((FALHAS + 1)); }
info()   { printf '       %s\n' "$*"; }
titulo() { printf '\n%s== %s ==%s\n' "$_negrito" "$*" "$_fim"; }
morrer() { printf '%s[ERRO]%s %s\n' "$_vermelho" "$_fim" "$*" >&2; exit 1; }

# confirmar "Pergunta" -> 0 se a resposta for s/sim. Sem terminal, responde não.
confirmar() {
  local resp
  [ -t 0 ] || return 1
  read -r -p "$1 [s/N] " resp
  case "${resp,,}" in s | sim | y | yes) return 0 ;; *) return 1 ;; esac
}

tem() { command -v "$1" >/dev/null 2>&1; }

# versao_ge A B -> 0 se a versão A for maior ou igual a B (ex.: versao_ge 550.163.01 580)
versao_ge() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" = "$2" ]; }

# Carrega a configuração do usuário (criada a partir de config/ia-local.env.example).
carregar_conf() {
  if [ ! -f "$CONF_FILE" ]; then
    mkdir -p "$CONF_DIR"
    chmod 700 "$CONF_DIR"
    cp "$RAIZ/config/ia-local.env.example" "$CONF_FILE"
    chmod 600 "$CONF_FILE"
    info "Configuração criada em $CONF_FILE (edite se quiser mudar porta, contexto etc.)"
  fi
  # shellcheck disable=SC1090
  . "$CONF_FILE"
  : "${STRATA_FAMILY:=qwen4-35b-a3b}" "${STRATA_MODEL:=Compact}" "${STRATA_CONTEXT:=32k}"
  : "${STRATA_PORT:=8080}" "${STRATA_DRAFTING:=}" "${STRATA_EXTRA:=}"
  : "${PORTAS_APPS:=8000}"
  STRATA_URL="http://127.0.0.1:${STRATA_PORT}"
}

# gravar_conf CHAVE VALOR -> troca (ou acrescenta) uma linha da configuração do usuário
gravar_conf() {
  local tmp
  tmp=$(mktemp "$CONF_DIR/env.XXXXXX") # nasce com permissão 600
  grep -v "^$1=" "$CONF_FILE" >"$tmp" || true
  printf '%s=%q\n' "$1" "$2" >>"$tmp"
  mv "$tmp" "$CONF_FILE"
}

# Motor desta máquina: o da configuração ou, sem ela, strata com NVIDIA e llamacpp sem
motor() {
  if [ -n "${MOTOR:-}" ]; then echo "$MOTOR"
  elif cat /sys/class/drm/card*/device/vendor 2>/dev/null | grep -c 0x10de >/dev/null; then echo strata
  else echo llamacpp
  fi
}

strata_bin() {
  if tem strata; then command -v strata
  elif [ -x "$HOME/.local/bin/strata" ]; then echo "$HOME/.local/bin/strata"
  else return 1
  fi
}

# Cria a chave da API (só uma vez), legível apenas pelo usuário.
garantir_chave() {
  mkdir -p "$CONF_DIR"
  chmod 700 "$CONF_DIR"
  if [ ! -s "$KEY_FILE" ]; then
    tem openssl || morrer "openssl não encontrado (sudo apt install openssl)"
    (umask 077 && openssl rand -hex 32 >"$KEY_FILE")
    ok "Chave da API criada em $KEY_FILE (permissão 600)"
  fi
  chmod 600 "$KEY_FILE"
}

# Lista de P-cores (núcleos de maior frequência máxima), no formato "0,1,2,..."
p_cores() {
  lscpu -e=CPU,MAXMHZ 2>/dev/null | awk 'NR>1 {mhz[$1]=$2; if ($2>max) max=$2}
    END {for (c in mhz) if (mhz[c]==max) print c}' | sort -n | paste -sd, -
}
