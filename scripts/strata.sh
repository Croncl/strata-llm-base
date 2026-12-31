#!/usr/bin/env bash
# Inicia e controla o Strata sempre em 127.0.0.1 e com chave (plano, seções 4 e 10.1).
# Uso: scripts/strata.sh plano | iniciar | reiniciar | parar | estado | chave | comando
# shellcheck source=scripts/lib.sh
. "$(dirname "$0")/lib.sh"
carregar_conf
# Fora da NVIDIA o motor é o llama.cpp (ADRs 0015 e 0016)
[ "$(motor)" = llamacpp ] && exec bash "$(dirname "$0")/llamacpp.sh" "$@"
b=$(strata_bin) || morrer "Strata não instalado. Rode: ./instalar.sh strata"

args=(launch --family "$STRATA_FAMILY" --model "$STRATA_MODEL" --context "$STRATA_CONTEXT"
  --vision off --parallel 1 --access local --port "$STRATA_PORT" --api-key-env STRATA_API_KEY)
[ -n "$STRATA_DRAFTING" ] && args+=(--drafting "$STRATA_DRAFTING")
# STRATA_EXTRA é dividido em palavras de propósito (várias opções numa linha)
# shellcheck disable=SC2206
[ -n "$STRATA_EXTRA" ] && args+=($STRATA_EXTRA)

# Todo "launch" (até o --plan) exige a variável da chave
usar_chave() {
  garantir_chave
  STRATA_API_KEY=$(cat "$KEY_FILE")
  export STRATA_API_KEY
}

case "${1:-estado}" in
  plano)
    usar_chave
    info "Mostra arquivos, tamanhos e o que falta baixar, sem iniciar nada."
    "$b" "${args[@]}" --plan
    ;;
  iniciar | reiniciar)
    usar_chave
    [ "$1" = reiniciar ] && args+=(--restart)
    # --yes --no-tui: sem telas; baixa o que faltar, serve em segundo plano e volta ao terminal.
    # Para escolher pelas telas do Strata, rode: STRATA_TUI=1 ./instalar.sh iniciar
    [ -z "${STRATA_TUI:-}" ] && args+=(--yes --no-tui)
    info "$b ${args[*]}"
    "$b" "${args[@]}"
    # O launch pode sair com 0 sem subir o servidor (ex.: modelo baixado, mas sem motor para o driver).
    for _ in $(seq 1 30); do
      curl -fsS --max-time 5 "$STRATA_URL/health" >/dev/null 2>&1 && { ok "Respondendo em $STRATA_URL"; exit 0; }
      sleep 2
    done
    falha "O Strata não está respondendo em $STRATA_URL. Veja a mensagem acima."
    info "\"no engine for this computer\": driver antigo; rode 'strata update --check' e veja docs/DRIVER.md"
    exit 1
    ;;
  parar) "$b" launch --stop ;;
  estado)
    "$b" launch --status || true
    if curl -fsS --max-time 5 "$STRATA_URL/health" >/dev/null 2>&1; then ok "Respondendo em $STRATA_URL"
    else aviso "Nada respondendo em $STRATA_URL/health"
    fi
    ;;
  chave) garantir_chave; "$b" connect --show-key ;;
  comando) echo "STRATA_API_KEY=\$(cat $KEY_FILE) $b ${args[*]}" ;;
  *) morrer "Uso: $0 plano | iniciar | reiniciar | parar | estado | chave | comando" ;;
esac
