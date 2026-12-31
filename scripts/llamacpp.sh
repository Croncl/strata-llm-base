#!/usr/bin/env bash
# Motor llama.cpp (Vulkan) para placas que o kit não atende com o Strata, como a Radeon 780M (ADR 0015).
# É chamado por scripts/strata.sh quando MOTOR=llamacpp. Só 127.0.0.1 e com chave, como no Strata.
# Uso: scripts/llamacpp.sh plano | iniciar | reiniciar | parar | estado | chave | comando
# shellcheck source=scripts/lib.sh
. "$(dirname "$0")/lib.sh"
carregar_conf
: "${LLAMA_BIN:=}" "${LLAMA_MODELO:=}"
: "${LLAMA_CONTEXT:=32768}" "${LLAMA_EXTRA:=}"
# Conversas antigas guardadas na RAM. O padrão do llama.cpp é 8192 e, com 32 GB, deixou o sistema sem memória.
: "${LLAMA_CACHE_MB:=512}"
UNIDADE=ia-local-llm # serviço temporário do usuário; some ao parar ou reiniciar o computador

# LLAMA_ALIAS e LLAMA_ARGS vêm do catálogo. Sem elas (configuração antiga), o modelo é o Qwen4.
: "${LLAMA_ALIAS:=qwen4-35b-a3b}"
LLAMA_ARGS="${LLAMA_ARGS---lazy-mode on -ot per_layer_token_embd=CPU --reasoning-effort low}"

args=(-m "$LLAMA_MODELO" --alias "$LLAMA_ALIAS" --host 127.0.0.1 --port "$STRATA_PORT"
  --api-key-file "$KEY_FILE" -c "$LLAMA_CONTEXT" -np 1
  --load-mode mmap -ctk q8_0 -ctv q8_0 --cache-ram "$LLAMA_CACHE_MB")
# Divididos em palavras de propósito (várias opções numa linha); LLAMA_EXTRA, do usuário, vence por vir depois
# shellcheck disable=SC2206
args+=($LLAMA_ARGS $LLAMA_EXTRA)

responde() { curl -fsS --max-time 5 "$STRATA_URL/health" >/dev/null 2>&1; }
ativo() { systemctl --user is-active --quiet "$UNIDADE"; }

# Sem folga, o sistema pode fechar programas à força, sobretudo sem swap
memoria() {
  local livre
  livre=$(awk '/MemAvailable/ {printf "%d", $2 / 1024}' /proc/meminfo)
  [ "$livre" -ge 3000 ] || aviso "Só $livre MB de RAM livres. Feche programas ou escolha um modelo menor."
}

iniciar() {
  [ -x "$LLAMA_BIN" ] || morrer "O llama.cpp não está instalado. Rode: bash instalar.sh modelo"
  [ -f "$LLAMA_MODELO" ] || morrer "Modelo não encontrado ($LLAMA_MODELO). Rode: bash instalar.sh modelo"
  garantir_chave
  if ativo && responde; then ok "Já está respondendo em $STRATA_URL"; return 0; fi
  ! responde || morrer "A porta $STRATA_PORT já está em uso por outro programa"
  if tem ollama && [ "$(ollama ps 2>/dev/null | wc -l)" -gt 1 ]; then
    aviso "O Ollama está com um modelo na memória. Descarregue com: ollama stop NOME"
  fi
  systemctl --user reset-failed "$UNIDADE" 2>/dev/null || true
  ativo || systemd-run --user --quiet --collect --unit="$UNIDADE" "$LLAMA_BIN" "${args[@]}"
  info "Carregando o modelo..."
  for _ in $(seq 1 150); do
    responde && { ok "Respondendo em $STRATA_URL"; memoria; return 0; }
    ativo || break
    sleep 2
  done
  falha "O llama.cpp não subiu. Registro: journalctl --user -u $UNIDADE -n 50"
  return 1
}

parar() {
  if ativo; then systemctl --user stop "$UNIDADE"; ok "Modelo parado"
  else info "O modelo já estava parado"
  fi
}

case "${1:-estado}" in
  plano | comando) echo "$LLAMA_BIN ${args[*]}" ;;
  iniciar) iniciar ;;
  reiniciar) parar; iniciar ;;
  parar) parar ;;
  estado)
    if responde; then ok "Respondendo em $STRATA_URL"; else aviso "Nada respondendo em $STRATA_URL/health"; fi
    ;;
  chave) garantir_chave; cat "$KEY_FILE" ;;
  *) morrer "Uso: $0 plano | iniciar | reiniciar | parar | estado | chave | comando" ;;
esac
