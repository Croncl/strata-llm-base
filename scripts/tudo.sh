#!/usr/bin/env bash
# Instala e testa tudo, na ordem. Pode rodar de novo: o que já está pronto é pulado (ADR 0011).
# Uso: scripts/tudo.sh
# shellcheck source=scripts/lib.sh
. "$(dirname "$0")/lib.sh"
carregar_conf
S="$RAIZ/scripts"

no_ar() { curl -fsS --max-time 5 "$STRATA_URL/health" >/dev/null 2>&1; }

# Sem NVIDIA: llama.cpp, com o modelo que o diagnóstico recomenda (ADR 0016)
if [ "$(motor)" = llamacpp ]; then
  titulo "Passo 1 de 4: conferir o computador"
  python3 "$RAIZ/ferramentas/diagnostico.py"
  titulo "Passo 2 de 4: programa e modelo"
  if [ -f "${LLAMA_MODELO:-}" ] && [ -x "${LLAMA_BIN:-}" ]; then ok "Já instalado: $(basename "$LLAMA_MODELO")"
  else bash "$S/modelo.sh"
  fi
  titulo "Passo 3 de 4: iniciar e testar"
  bash "$S/strata.sh" iniciar
  bash "$S/testar.sh" motor
  bash "$S/testar.sh" seguranca
  titulo "Passo 4 de 4: atalhos"
  if confirmar "Criar o ícone na área de trabalho e os atalhos no menu?"; then bash "$S/atalhos.sh" criar; fi
  titulo "Pronto"
  info "Chat: $STRATA_URL   Editor de código: bash instalar.sh editor"
  exit 0
fi

titulo "Passo 1 de 5: conferir o computador"
bash "$S/verificar.sh" ||
  morrer "Corrija as falhas acima e rode de novo: bash instalar.sh tudo (driver: docs/DRIVER.md; placas: docs/PLACAS.md)"

titulo "Passo 2 de 5: Strata"
if b=$(strata_bin); then ok "Já instalado: $("$b" --version 2>/dev/null | head -1)"
else
  bash "$S/instalar_strata.sh"
  strata_bin >/dev/null || morrer "O Strata não foi instalado. Rode de novo quando quiser continuar."
fi

titulo "Passo 3 de 5: modelo e servidor"
if no_ar; then ok "O Strata já está rodando em $STRATA_URL"
else
  bash "$S/strata.sh" plano
  confirmar "Baixar o que falta (cerca de 30 GB na primeira vez) e iniciar?" ||
    morrer "Nada foi baixado. Rode de novo quando quiser continuar."
  bash "$S/strata.sh" iniciar
fi

titulo "Passo 4 de 5: testes"
bash "$S/testar.sh" motor
bash "$S/testar.sh" seguranca

titulo "Passo 5 de 5: atalhos"
if confirmar "Criar o ícone na área de trabalho e os atalhos no menu?"; then bash "$S/atalhos.sh" criar
else info "Para criar depois: bash instalar.sh atalhos"
fi

titulo "Pronto"
info "Chat:  $STRATA_URL"
info "Chave: cat $KEY_FILE   (na página: About > API key > Save key, só na primeira vez)"
info "Ligar outros projetos: docs/CONECTAR.md   Editor de código: bash instalar.sh editor"
