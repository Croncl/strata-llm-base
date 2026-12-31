#!/usr/bin/env bash
# Ponto de entrada do kit. Sem argumentos, mostra um menu.
# Cada passo é um script curto em scripts/: leia antes de rodar, se quiser.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)/scripts"

ajuda() {
  cat <<'EOF'
Uso: ./instalar.sh PASSO

Para fazer tudo de uma vez:
  tudo          confere, instala, baixa, inicia, testa e cria atalhos (pode repetir)

Passos, na ordem:
  diagnostico   olha este computador e diz a melhor forma de rodar o modelo (não muda nada)
  verificar     confere GPU, driver, CPU, RAM, disco e programas (não muda nada)
  strata        instala o Strata pela forma segura (baixa, confere sha256, mostra, pergunta)
  modelo        instala o llama.cpp e um modelo, ou troca o modelo em uso (placas que não são NVIDIA)
  plano         mostra o que o Strata vai baixar, sem iniciar (--plan)
  iniciar       inicia o Strata em 127.0.0.1, com chave de API
  testar        testes T1 a T3 (servidor, primeira resposta, velocidade)
  seguranca     testes S1 e S3 (portas locais, API exige chave)
  atalhos       cria ícones no menu e na área de trabalho (desfazer: atalhos remover)
  painel        abre a janela para iniciar, encerrar, abrir o chat e escolher o modelo
  autoiniciar   inicia o modelo ao entrar na sessão (desfazer: nao-autoiniciar)
  editor        liga o VSCodium ou o VS Code ao Strata, pela extensão Cline (opcional)

Outros:
  estado | parar | reiniciar | chave | comando
  gpu-log       grava uso da GPU num CSV (rode em outro terminal durante os testes)
  ajuda

Configuração: ~/.config/ia-local/ia-local.env (criada no primeiro uso).
EOF
}

menu() {
  echo "Kit IA local: Qwen4-35B-A3B"
  PS3="Escolha o número do passo (Ctrl+D sai): "
  select passo in diagnostico tudo verificar strata modelo plano iniciar testar seguranca atalhos painel editor estado parar ajuda; do
    [ -n "${passo:-}" ] && { executar "$passo" || true; echo; }
  done
}

executar() {
  case "$1" in
    diagnostico) python3 "$D/../ferramentas/diagnostico.py" "${@:2}" ;;
    verificar) bash "$D/verificar.sh" "${@:2}" ;;
    strata) bash "$D/instalar_strata.sh" ;;
    modelo) bash "$D/modelo.sh" "${@:2}" ;;
    plano | iniciar | reiniciar | parar | estado | chave | comando) bash "$D/strata.sh" "$1" ;;
    testar) bash "$D/testar.sh" motor ;;
    seguranca) bash "$D/testar.sh" seguranca ;;
    gpu-log) bash "$D/testar.sh" gpu-log ;;
    tudo) bash "$D/tudo.sh" ;;
    atalhos) bash "$D/atalhos.sh" "${2:-criar}" ;;
    painel) bash "$D/atalhos.sh" painel ;;
    autoiniciar | nao-autoiniciar) bash "$D/atalhos.sh" "$1" ;;
    editor) bash "$D/editor.sh" "${@:2}" ;;
    ajuda | -h | --help) ajuda ;;
    *) echo "Passo desconhecido: $1" >&2; ajuda; return 1 ;;
  esac
}

if [ $# -eq 0 ]; then menu; else executar "$@"; fi
