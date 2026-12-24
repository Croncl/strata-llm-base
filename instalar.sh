#!/usr/bin/env bash
# Ponto de entrada do kit. Sem argumentos, mostra um menu.
# Cada passo é um script curto em scripts/: leia antes de rodar, se quiser.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)/scripts"

ajuda() {
  cat <<'EOF'
Uso: ./instalar.sh PASSO

Passos, na ordem:
  verificar     confere GPU, driver, CPU, RAM, disco e programas (não muda nada)
  strata        instala o Strata pela forma segura (baixa, confere sha256, mostra, pergunta)
  plano         mostra o que o Strata vai baixar, sem iniciar (--plan)
  iniciar       inicia o Strata em 127.0.0.1, com chave de API
  testar        testes T1 a T3 (servidor, primeira resposta, velocidade)
  seguranca     testes S1 e S3 (portas locais, API exige chave)
  editor        liga o VSCodium ou o VS Code ao Strata, pela extensão Cline (opcional)

Outros:
  estado | parar | reiniciar | chave | comando
  gpu-log       grava uso da GPU num CSV (rode em outro terminal durante os testes)
  ajuda

Configuração: ~/.config/ia-local/ia-local.env (criada no primeiro uso).
EOF
}

menu() {
  echo "Kit IA local: Qwen4-35B-A3B no Strata"
  PS3="Escolha o número do passo (Ctrl+D sai): "
  select passo in verificar strata plano iniciar testar seguranca editor estado parar ajuda; do
    [ -n "${passo:-}" ] && { executar "$passo" || true; echo; }
  done
}

executar() {
  case "$1" in
    verificar) bash "$D/verificar.sh" "${@:2}" ;;
    strata) bash "$D/instalar_strata.sh" ;;
    plano | iniciar | reiniciar | parar | estado | chave | comando) bash "$D/strata.sh" "$1" ;;
    testar) bash "$D/testar.sh" motor ;;
    seguranca) bash "$D/testar.sh" seguranca ;;
    gpu-log) bash "$D/testar.sh" gpu-log ;;
    editor) bash "$D/editor.sh" "${@:2}" ;;
    ajuda | -h | --help) ajuda ;;
    *) echo "Passo desconhecido: $1" >&2; ajuda; return 1 ;;
  esac
}

if [ $# -eq 0 ]; then menu; else executar "$@"; fi
