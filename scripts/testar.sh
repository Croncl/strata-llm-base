#!/usr/bin/env bash
# Testes automáticos do plano (seção 11). Os de qualidade (T4) e de interface (V*) são manuais.
# Uso: scripts/testar.sh motor | velocidade [rótulo] | seguranca | gpu-log
# shellcheck source=scripts/lib.sh
. "$(dirname "$0")/lib.sh"
carregar_conf
mkdir -p "$RESULTADOS_DIR"
API="$STRATA_URL/v1"
MEDIR=(python3 "$RAIZ/ferramentas/medir.py" --url "$API" --key-file "$KEY_FILE")

exigir_chave() { [ -s "$KEY_FILE" ] || morrer "Sem chave em $KEY_FILE. Inicie com: ./instalar.sh iniciar"; }

t1() {
  titulo "T1. Servidor"
  if curl -fsS --max-time 10 "$STRATA_URL/health" >/dev/null; then ok "/health responde em $STRATA_URL"
  else falha "/health não responde em $STRATA_URL (o Strata está rodando? ./instalar.sh estado)"
  fi
}

t2() {
  titulo "T2. Primeira resposta (confira: coerente, completa e em português)"
  exigir_chave
  "${MEDIR[@]}" --show --label T2 --csv "$RESULTADOS_DIR/medicoes.csv" || falha "T2 sem resposta"
}

t3() {
  titulo "T3. Velocidade, 3 execuções (mínimo 10 tok/s; meta 25)"
  exigir_chave
  "${MEDIR[@]}" --runs 3 --label "${1:-T3} ctx=$STRATA_CONTEXT draft=${STRATA_DRAFTING:-padrão}" \
    --csv "$RESULTADOS_DIR/medicoes.csv" || falha "T3 falhou"
}

seguranca() {
  titulo "S1. Portas só em 127.0.0.1"
  for porta in "$STRATA_PORT" $PORTAS_APPS; do
    linhas=$(ss -ltnH "sport = :$porta" 2>/dev/null || true)
    if [ -z "$linhas" ]; then info "porta $porta: nada escutando"
    elif grep -qvE '^(127\.0\.0\.1|\[::1\]):' <<<"$(awk '{print $4}' <<<"$linhas")"; then
      falha "porta $porta aberta para a rede: $(echo "$linhas" | awk '{print $4}' | paste -sd' ' -)"
    else ok "porta $porta só em localhost"
    fi
  done

  titulo "S3. API recusa pedido sem chave"
  codigo=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$API/models" || true)
  case "$codigo" in
    401 | 403) ok "sem chave: HTTP $codigo (recusado)" ;;
    000) aviso "o Strata não respondeu; inicie-o e repita" ;;
    *) falha "sem chave: HTTP $codigo (deveria recusar; inicie pelo ./instalar.sh iniciar)" ;;
  esac
  if [ -s "$KEY_FILE" ]; then
    codigo=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 \
      -H "Authorization: Bearer $(cat "$KEY_FILE")" "$API/models" || true)
    if [ "$codigo" = 200 ]; then ok "com a chave: HTTP 200"; else aviso "com a chave: HTTP $codigo"; fi
  fi

  titulo "Arquivos de configuração"
  for f in "$CONF_DIR" "$KEY_FILE"; do
    [ -e "$f" ] || continue
    perm=$(stat -c '%a' "$f")
    case "$perm" in 700 | 600) ok "$f com permissão $perm" ;; *) falha "$f com permissão $perm (use chmod 600/700)" ;; esac
  done
  info "S2 (acessar de outro aparelho) e S4 a S8 são manuais: veja docs/TESTES.md"
}

gpu_log() {
  arq="$RESULTADOS_DIR/gpu_$(date +%Y%m%d_%H%M%S).csv"
  info "Gravando em $arq a cada 2 s. Ctrl+C para parar."
  nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu,temperature.gpu,power.draw \
    --format=csv -l 2 >"$arq"
}

case "${1:-motor}" in
  motor) t1; t2; t3 ;;
  velocidade) t3 "${2:-}" ;;
  seguranca) seguranca ;;
  gpu-log) gpu_log ;;
  *) morrer "Uso: $0 motor | velocidade [rótulo] | seguranca | gpu-log" ;;
esac

titulo "Resumo"
echo "Falhas: $FALHAS   Avisos: $AVISOS   Medições: $RESULTADOS_DIR/medicoes.csv"
[ "$FALHAS" -eq 0 ]
