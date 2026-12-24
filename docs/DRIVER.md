# Driver NVIDIA no Debian 13

O Strata precisa de um driver NVIDIA recente:

| Motor do Strata | Driver mínimo | Como escolher |
|---|---|---|
| CUDA 13 (padrão para RTX) | 580 | automático |
| CUDA 12 | 575.51 | `STRATA_EXTRA=--cuda 12` no `~/.config/ia-local/ia-local.env` |

O Debian 13 traz a série 550 no repositório, e ela não serve para nenhum dos dois.
O `./instalar.sh verificar` mostra qual driver você tem.

Fonte: `docs/INSTALL.md` e `docs/OLDER_GPUS.md` do [Strata oficial](https://github.com/Niko1221/Strata).

## Antes de trocar

Trocar o driver pode deixar a sessão gráfica sem abrir. Prepare a volta antes:

1. Anote o que está instalado: `dpkg -l | grep -E 'nvidia|cuda' > ~/drivers-antes.txt`
2. Saiba entrar num console de texto: `Ctrl+Alt+F3`, ou o modo de recuperação no menu do GRUB.
3. Se o computador usa Secure Boot, o módulo novo precisa ser assinado (o DKMS pede uma senha
   de MOK e, no reinício seguinte, a tela azul do MOK pede essa senha).
4. Tenha o disco de dados com backup.

## Instalar o 580+ pelo repositório oficial da NVIDIA

Siga a página oficial do repositório CUDA para Debian 13 (developer.nvidia.com/cuda-downloads,
Linux > x86_64 > Debian > 13 > deb (network)). Em resumo, ela manda:

```bash
# 1. pacote que adiciona o repositório e a chave da NVIDIA (confira o nome atual na página)
wget https://developer.download.nvidia.com/compute/cuda/repos/debian13/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt update

# 2. remover o driver do Debian, para não misturar as duas origens
sudo apt purge 'nvidia-*' 'libnvidia-*'

# 3. instalar o driver da NVIDIA (o Strata traz o próprio CUDA; o toolkit não é necessário)
sudo apt install nvidia-open    # RTX 20 ou mais nova (a RTX 4050 é); ou cuda-drivers
sudo reboot
```

Depois do reinício: `nvidia-smi` deve mostrar 580 ou mais, e `./instalar.sh verificar` deve passar.

## Voltar atrás

Pelo console de texto (`Ctrl+Alt+F3`):

```bash
sudo apt purge 'nvidia-*' 'libnvidia-*'
sudo rm /etc/apt/sources.list.d/cuda-debian13-x86_64.list   # nome pode variar: ls /etc/apt/sources.list.d/
sudo apt update
sudo apt install nvidia-driver firmware-misc-nonfree       # driver 550 do Debian
sudo reboot
```

> Os nomes de pacote acima seguem a documentação da NVIDIA e do Debian, mas **não foram executados
> nesta máquina**. Confira cada comando na página oficial antes de rodar.
