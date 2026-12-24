# Driver NVIDIA no Debian 13

O Strata precisa de um driver NVIDIA recente:

| Motor do Strata | Driver mínimo | Como escolher |
|---|---|---|
| CUDA 13 (padrão para RTX) | 580.65 | automático |
| CUDA 12 | 575.51 | `STRATA_EXTRA=--cuda 12` no `~/.config/ia-local/ia-local.env` |

O Debian 13 traz a série 550 no repositório, e ela não serve para nenhum dos dois.
O `./instalar.sh verificar` mostra qual driver você tem.

Fonte: `docs/INSTALL.md` e `docs/OLDER_GPUS.md` do [Strata oficial](https://github.com/Niko1221/Strata).
Os números exatos vêm do feed assinado do Strata; confira na sua máquina com `strata update --check`.
Em 24/12/2026 (Strata 0.2.41, motor 0.1.93) ele respondeu:

```text
0.1.93 linux-x86_64-cuda-cuda12 needs NVIDIA driver 575.51 or newer, this PC has 550.163.01
0.1.93 linux-x86_64-cuda-cuda13 needs NVIDIA driver 580.65 or newer, this PC has 550.163.01
```

Depois da troca, com o driver 620.70.10, o motor CUDA 13 foi instalado e iniciou.

Sem o driver certo, o `strata launch` ainda baixa o modelo, mas avisa que não há motor e não inicia.

## Antes de trocar

Trocar o driver pode deixar a sessão gráfica sem abrir. Prepare a volta antes:

1. Anote o que está instalado: `dpkg -l | grep -E 'nvidia|cuda' > ~/drivers-antes.txt`
2. Saiba entrar num console de texto: `Ctrl+Alt+F3`, ou o modo de recuperação no menu do GRUB.
3. Se o computador usa Secure Boot, o módulo novo precisa ser assinado (o DKMS pede uma senha
   de MOK e, no reinício seguinte, a tela azul do MOK pede essa senha).
4. Tenha o disco de dados com backup.

## Instalar o 580.65+ pelo repositório oficial da NVIDIA

Siga a página oficial do repositório CUDA para Debian 13 (developer.nvidia.com/cuda-downloads,
Linux > x86_64 > Debian > 13 > deb (network)). Em resumo, ela manda:

```bash
# 1. pacote que adiciona o repositório e a chave da NVIDIA (confira o nome atual na página)
wget https://developer.download.nvidia.com/compute/cuda/repos/debian13/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt update

# 2. remover o driver do Debian, para não misturar as duas origens
#    (firmware-nvidia-gsp, xserver-xorg-video-nvidia e glx-alternative-nvidia não casam
#    com 'nvidia-*' e são da série 550: o GSP antigo conflita com o driver novo)
sudo apt purge 'nvidia-*' 'libnvidia-*' firmware-nvidia-gsp xserver-xorg-video-nvidia glx-alternative-nvidia

# 3. instalar o driver da NVIDIA (o Strata traz o próprio CUDA; o toolkit não é necessário)
sudo apt install nvidia-open    # RTX 20 ou mais nova (a RTX 4050 é); ou cuda-drivers
sudo reboot
```

Depois do reinício: `nvidia-smi` deve mostrar 580.65 ou mais, e `./instalar.sh verificar` deve passar.

## Voltar atrás

Pelo console de texto (`Ctrl+Alt+F3`):

```bash
sudo apt purge 'nvidia-*' 'libnvidia-*'
sudo rm /etc/apt/sources.list.d/cuda-debian13-x86_64.list   # nome pode variar: ls /etc/apt/sources.list.d/
sudo apt update
sudo apt install nvidia-driver firmware-misc-nonfree       # driver 550 do Debian
sudo reboot
```

> Conferido em 24/12/2026 nesta máquina (RTX 4050 Mobile, kernel 6.12.121, Secure Boot desligado,
> `linux-headers` do kernel instalados): o repositório `debian13/x86_64` existe, o `cuda-keyring_1.1-1_all.deb`
> está lá e o `nvidia-open` vai até 620.70.10. Os comandos de instalação ainda **não foram executados**.
