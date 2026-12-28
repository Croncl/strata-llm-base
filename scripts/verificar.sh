#!/usr/bin/env bash
# Pré-verificação do computador (plano, seções 2 e 3). Não muda nada no sistema.
# Uso: scripts/verificar.sh [--sudo]   (--sudo também lê os pentes de RAM e o firewall)
# shellcheck source=scripts/lib.sh
. "$(dirname "$0")/lib.sh"
# Sem criar a configuração: este passo não muda nada
if [ -f "$CONF_FILE" ]; then carregar_conf; else STRATA_URL="http://127.0.0.1:8080"; fi

USAR_SUDO=0
[ "${1:-}" = "--sudo" ] && USAR_SUDO=1

titulo "GPU e driver"
if tem nvidia-smi && linha=$(nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used \
  --format=csv,noheader,nounits 2>/dev/null | head -1) && [ -n "$linha" ]; then
  IFS=',' read -r gpu driver vram usada <<<"$linha"
  gpu=$(echo "$gpu" | xargs) driver=$(echo "$driver" | xargs)
  vram=$(echo "$vram" | xargs) usada=$(echo "$usada" | xargs)
  ok "GPU: $gpu, ${vram} MiB de VRAM"
  # CUDA 13 exige 580.65+ (feed assinado do Strata 0.1.93); o motor CUDA 12 (--cuda 12) exige 575.51+ (docs/OLDER_GPUS.md do Strata)
  if versao_ge "$driver" 580.65; then
    ok "Driver NVIDIA $driver (CUDA 13 precisa de 580.65 ou mais novo)"
  elif versao_ge "$driver" 575.51; then
    aviso "Driver NVIDIA $driver: serve só para o motor CUDA 12 (STRATA_EXTRA=--cuda 12). O ideal é 580.65+"
  else
    falha "Driver NVIDIA $driver: o Strata precisa de 580.65+ (ou 575.51+ com o motor CUDA 12)"
    info "Veja docs/DRIVER.md antes de trocar: saiba como voltar atrás."
  fi
  if [ "$vram" -lt 5500 ]; then aviso "Menos de 6 GB de VRAM: o Compact pode não abrir"; fi
  saude=$(curl -fsS --max-time 3 "$STRATA_URL/health" 2>/dev/null || true)
  if [[ "$saude" == *'"strata"'* ]]; then
    ok "O Strata já está rodando e usa a GPU (${usada} MiB)"
  elif [ "$usada" -gt 300 ]; then
    aviso "A GPU já usa ${usada} MiB em repouso. Ideal: perto de zero (só um LLM na memória)"
    nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv,noheader 2>/dev/null |
      sed 's/^/         usando a GPU: /' || true
    info "Feche esses programas (ex.: Ollama: sudo systemctl stop ollama) e deixe a tela na GPU integrada."
  else
    ok "GPU livre em repouso (${usada} MiB usados)"
  fi
else
  falha "nvidia-smi não encontrado ou sem GPU NVIDIA visível"
  outras=$(lspci 2>/dev/null | grep -iE 'vga|3d|display' | cut -d' ' -f2- | paste -sd';' - || true)
  [ -n "$outras" ] && info "Placas encontradas: $outras"
  info "Este kit só foi feito para NVIDIA RTX. Para AMD Radeon, veja docs/PLACAS.md"
  info "Para saber o melhor caminho neste computador: bash instalar.sh diagnostico"
fi

titulo "CPU"
modelo=$(lscpu | awk -F: '/Model name/ {gsub(/^ +/, "", $2); print $2; exit}')
ok "CPU: ${modelo:-desconhecida}"
faltam=""
for f in avx2 fma f16c; do grep -qw "$f" /proc/cpuinfo || faltam="$faltam $f"; done
if [ -z "$faltam" ]; then ok "Instruções AVX2, FMA e F16C presentes (exigidas pelo motor)"
else falha "Faltam instruções da CPU:$faltam (o motor pronto do Strata não inicia)"
fi
pc=$(p_cores)
[ -n "$pc" ] && info "Núcleos de maior frequência (P-cores, para o teste T9): $pc"

titulo "Memória e disco"
ram_gb=$(awk '/MemTotal/ {printf "%d", $2/1024/1024 + 0.5}' /proc/meminfo)
if [ "$ram_gb" -ge 30 ]; then ok "RAM: ${ram_gb} GB"
elif [ "$ram_gb" -ge 15 ]; then aviso "RAM: ${ram_gb} GB. Dá para tentar, mas fica apertado e mais lento"
else falha "RAM: ${ram_gb} GB. O plano pede 32 GB"
fi
swap_mb=$(awk '/SwapTotal/ {printf "%d", $2/1024}' /proc/meminfo)
if [ "$swap_mb" -gt 0 ]; then ok "Swap ativo (${swap_mb} MiB)"; else aviso "Swap desligado (recomendado ligar)"; fi

livre_gb=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc '0-9')
modelos="${XDG_DATA_HOME:-$HOME/.local/share}/strata/Strata-data/models"
baixado_gb=$(du -s -BG "$modelos" 2>/dev/null | tr -dc '0-9\t' | cut -f1 || true)
if [ "${baixado_gb:-0}" -ge 25 ] && [ "$livre_gb" -ge 5 ]; then ok "Disco: modelo já baixado (${baixado_gb} GB); ${livre_gb} GB livres"
elif [ "$livre_gb" -ge 60 ]; then ok "Disco: ${livre_gb} GB livres em $HOME (precisa de 60)"
else falha "Disco: ${livre_gb} GB livres em $HOME; o plano pede 60 GB"
fi
disco=$(df --output=source "$HOME" | tail -1)
case "$disco" in */nvme*) ok "Pasta pessoal em SSD NVMe ($disco)" ;; *) aviso "Pasta pessoal em $disco: confira se é SSD NVMe" ;; esac

titulo "Energia"
if tem powerprofilesctl; then
  perfil=$(powerprofilesctl get 2>/dev/null || echo "?")
  if [ "$perfil" = "performance" ]; then ok "Perfil de energia: performance"
  else aviso "Perfil de energia: $perfil (use: powerprofilesctl set performance)"
  fi
else
  info "powerprofilesctl não instalado: use o modo de desempenho do seu ambiente gráfico"
fi
for ac in /sys/class/power_supply/A*/online; do
  [ -r "$ac" ] || continue
  if [ "$(cat "$ac")" = "1" ]; then ok "Na tomada"; else aviso "Na bateria: ligue na tomada para os testes"; fi
done

titulo "Programas"
for p in curl openssl python3 ss; do
  if tem "$p"; then ok "$p"; else falha "$p não encontrado (sudo apt install ${p/ss/iproute2})"; fi
done
for p in docker git; do
  if tem "$p"; then ok "$p"; else aviso "$p não encontrado (precisa para o voice2prompt)"; fi
done
if b=$(strata_bin); then ok "Strata: $("$b" --version 2>/dev/null | head -1)"
else info "Strata ainda não instalado (próximo passo: ./instalar.sh strata)"
fi

if [ "$USAR_SUDO" = 1 ]; then
  titulo "Pentes de RAM e firewall (sudo)"
  pentes=$(sudo dmidecode -t memory | grep -cE '^\s+Size: [0-9]+ (GB|MB)' || true)
  if [ "$pentes" -ge 2 ]; then ok "$pentes pentes de RAM (dual channel provável)"
  else aviso "$pentes pente de RAM: dual channel acelera os experts na CPU"
  fi
  if tem ufw; then
    estado=$(sudo ufw status | head -1)
    case "$estado" in *inactive*|*inativo*) aviso "Firewall: $estado (plano 10.1: sudo ufw default deny incoming && sudo ufw enable)" ;;
      *active*|*ativo*) ok "Firewall: $estado" ;; *) aviso "Firewall: $estado (plano 10.1: negar toda entrada)" ;; esac
  else
    aviso "ufw não instalado (plano 10.1: sudo apt install ufw && sudo ufw default deny incoming && sudo ufw enable)"
  fi
else
  info ""
  info "Para conferir pentes de RAM e firewall: scripts/verificar.sh --sudo"
fi

titulo "Resumo"
echo "Falhas: $FALHAS   Avisos: $AVISOS"
[ "$FALHAS" -eq 0 ]
