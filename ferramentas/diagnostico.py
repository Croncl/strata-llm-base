#!/usr/bin/env python3
"""Olha o computador e diz como rodar o Qwen4-35B-A3B nele.

Só lê: não instala, não baixa e não muda nada. Só usa a biblioteca padrão.
As regras e as fontes de cada número estão em docs/COMPARATIVO.md.

Exemplos:
    python3 ferramentas/diagnostico.py
    python3 ferramentas/diagnostico.py --json > maquina.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

import catalogo

# Ryzen 7040 e 8040 (780M, 760M e 740M), para quando o kernel não informa a arquitetura
APU_GFX1103 = {"0x15bf", "0x15c8", "0x1900", "0x1901"}
APUS_GFX = {"gfx902", "gfx90c", "gfx1033", "gfx1035", "gfx1036", "gfx1103", "gfx1150", "gfx1151", "gfx1152"}


@dataclass
class Placa:
    fabricante: str  # nvidia | amd | intel | outro
    nome: str
    vram_gib: float = 0.0
    gtt_gib: float = 0.0  # AMD: quanto da RAM a placa pode usar
    cuda: float = 0.0  # NVIDIA: geração (7.5, 8.6, 8.9, 12.0)
    driver: str = ""
    gfx: str = ""  # AMD: arquitetura (gfx1103...)

    @property
    def integrada_amd(self) -> bool:
        return self.fabricante == "amd" and self.gfx in APUS_GFX


@dataclass
class Maquina:
    cpu: str
    nucleos: int
    avx2: bool
    ram_gib: float
    livre_gib: float  # disco livre na pasta pessoal
    sistema: str
    placas: list[Placa] = field(default_factory=list)


@dataclass
class Parecer:
    recomendado: str
    porque: str
    passos: list[str]
    alternativas: list[str]
    evitar: list[str]
    atencao: list[str]


def _ler(caminho: Path) -> str:
    try:
        return caminho.read_text(errors="replace").strip()
    except OSError:
        return ""


def _gib(caminho: Path) -> float:
    texto = _ler(caminho)
    return int(texto) / 2**30 if texto.isdigit() else 0.0


def nome_gfx(versao: int) -> str:
    """110003 (formato do kernel) -> gfx1103."""
    return f"gfx{versao // 10000}{versao // 100 % 100}{versao % 100:x}" if versao else ""


def _gfx_do_kernel(sys_dir: Path) -> list[str]:
    achados = []
    for prop in sorted(sys_dir.glob("class/kfd/kfd/topology/nodes/*/properties")):
        for linha in _ler(prop).splitlines():
            chave, _, valor = linha.partition(" ")
            if chave == "gfx_target_version" and valor.isdigit() and int(valor):
                achados.append(nome_gfx(int(valor)))
    return achados


def _nvidia() -> list[Placa]:
    if not shutil.which("nvidia-smi"):
        return []
    consulta = "--query-gpu=name,compute_cap,memory.total,driver_version"
    try:
        saida = subprocess.run(
            ["nvidia-smi", consulta, "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=20, check=True,
        ).stdout  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return []
    placas = []
    for linha in saida.splitlines():
        partes = [p.strip() for p in linha.split(",")]
        if len(partes) != 4:
            continue
        nome, cuda, vram, driver = partes
        try:
            placas.append(Placa("nvidia", nome, vram_gib=int(vram) / 1024, cuda=float(cuda), driver=driver))
        except ValueError:
            continue
    return placas


def placas_do_sistema(sys_dir: Path = Path("/sys"), nvidia: list[Placa] | None = None) -> list[Placa]:
    nvidia = _nvidia() if nvidia is None else nvidia
    placas = list(nvidia)
    gfx = _gfx_do_kernel(sys_dir)
    for cartao in sorted(sys_dir.glob("class/drm/card[0-9]*")):
        if "-" in cartao.name:  # conectores de tela, não placas
            continue
        dev = cartao / "device"
        vendor, device = _ler(dev / "vendor"), _ler(dev / "device")
        if vendor == "0x1002":
            arq = gfx.pop(0) if gfx else ("gfx1103" if device in APU_GFX1103 else "")
            placas.append(
                Placa(
                    "amd",
                    f"AMD Radeon ({arq or device})",
                    vram_gib=_gib(dev / "mem_info_vram_total"),
                    gtt_gib=_gib(dev / "mem_info_gtt_total"),
                    gfx=arq,
                )
            )
        elif vendor == "0x8086":
            placas.append(Placa("intel", "Intel (integrada ou Arc)"))
        elif vendor == "0x10de" and not nvidia:
            placas.append(Placa("nvidia", "NVIDIA sem driver proprietário"))
    return placas


def coletar(sys_dir: Path = Path("/sys"), proc_dir: Path = Path("/proc")) -> Maquina:
    cpuinfo = _ler(proc_dir / "cpuinfo")
    cpu = next(
        (ln.split(":", 1)[1].strip() for ln in cpuinfo.splitlines() if ln.startswith("model name")),
        platform.processor() or "desconhecida",
    )
    ram_kb = next(
        (int(ln.split()[1]) for ln in _ler(proc_dir / "meminfo").splitlines() if ln.startswith("MemTotal")),
        0,
    )
    so = next(
        (ln.split("=", 1)[1].strip('"') for ln in _ler(Path("/etc/os-release")).splitlines()
         if ln.startswith("PRETTY_NAME=")),
        platform.system(),
    )  # fmt: skip
    return Maquina(
        cpu=cpu,
        nucleos=os.cpu_count() or 0,
        avx2=" avx2 " in f" {cpuinfo} ".replace("\n", " "),
        ram_gib=ram_kb / 2**20,
        livre_gib=shutil.disk_usage(Path.home()).free / 2**30,
        sistema=f"{so}, kernel {platform.release()}",
        placas=placas_do_sistema(sys_dir),
    )


def _versao(texto: str) -> tuple[int, ...]:
    return tuple(int(p) for p in texto.split(".") if p.isdigit())


def _parecer_nvidia(m: Maquina, p: Placa) -> Parecer:
    r = Parecer(
        recomendado="Strata com o Qwen4 Compact (este kit)",
        porque="É o caminho que o kit instala e testa. Divide o modelo entre a placa e a RAM.",
        passos=["bash instalar.sh tudo"],
        alternativas=[],
        evitar=[],
        atencao=[],
    )
    if p.cuda and p.cuda < 7.5:
        r.recomendado = "llama.cpp (placa anterior à série RTX)"
        r.porque = "O motor pronto do Strata para essa geração é experimental."
        r.passos = ["Ver docs/COMPARATIVO.md, plano do llama.cpp"]
    elif p.cuda == 8.9 and p.vram_gib < 7:
        r.porque += " Medido numa RTX 4050 de 6 GB com 31 GB de RAM: cerca de 28 tokens por segundo."
    if p.driver and _versao(p.driver) < (580, 65):
        r.atencao.append(f"Driver {p.driver}: o Strata pede 580.65 ou mais novo (docs/DRIVER.md).")
    if m.ram_gib < 28:
        r.atencao.append("Menos de 32 GB de RAM: o kit foi planejado para 32 GB. Pode faltar memória.")

    if m.ram_gib >= 28 and p.vram_gib >= 5.5 and p.cuda >= 7.5:
        r.alternativas.append(
            "Strata com GSQ-RCO-IQ3_XXS: baixa 37 GB. Há um relato de 58 tok/s numa RTX 4050, "
            "mas com 64 GB de RAM. Testar antes de adotar."
        )
    r.alternativas.append("llama.cpp com CUDA e UD-IQ4_XS: menos compactado. Um relato em 6 GB: 21 tok/s.")
    if p.cuda >= 12:
        r.alternativas.append("Basalt: feito para RTX 50. Vale o teste, sobretudo com 12 GB de VRAM ou mais.")
    elif p.cuda == 8.9:
        r.alternativas.append(
            "Basalt-Ada (fork para RTX 40): experimental. Não achei medição numa placa de 6 GB."
        )
    if p.vram_gib >= 11.5:
        r.alternativas.append("qwen4_fast ou NInfer: motores para 12 GB de VRAM ou mais. Não testados aqui.")
    if p.vram_gib < 40:
        r.evitar.append("vLLM: a receita oficial pede cerca de 40 GB de VRAM.")
    if m.ram_gib < 60:
        r.evitar.append("SGLang com KTransformers: usa os pesos oficiais (BF16 ou FP8), grandes demais aqui.")
    return r


def _parecer_llamacpp(m: Maquina, p: Placa | None) -> Parecer:
    carve = p.vram_gib if p and p.integrada_amd else 0.0
    total = m.ram_gib + carve
    indicado = catalogo.indicado(total)
    quant = indicado.id if indicado else ""
    vulkan = p is not None
    motor = "llama.cpp com Vulkan" if vulkan else "llama.cpp só no processador"
    r = Parecer(
        recomendado=f"{motor}, modelo {quant}" if quant else "Um modelo menor que o Qwen4-35B-A3B",
        porque="Roda com o pacote pronto do llama.cpp, sem compilar e sem mudar o sistema."
        if quant
        else "A memória não basta para o Qwen4-35B-A3B com folga.",
        passos=["bash instalar.sh tudo   (ou, na janela: Escolher modelo)"] if quant else [],
        alternativas=[],
        evitar=["vLLM e SGLang: feitos para placas com muito mais memória.", "Basalt: só NVIDIA."],
        atencao=[],
    )
    if indicado:
        precisa = indicado.baixar_gib + 5
        if m.livre_gib < precisa:
            r.atencao.append(f"Disco: {m.livre_gib:.0f} GB livres. Deixe pelo menos {precisa:.0f} GB.")
    if p is None:
        r.atencao.append("Sem placa de vídeo utilizável: espere poucos tokens por segundo.")
        return r
    if p.fabricante == "intel":
        r.atencao.append("Placa Intel: não achei medição deste modelo. Compare com e sem a placa.")
        return r

    if p.gfx == "gfx1103":
        r.porque += " Medido numa 780M com um pente de RAM: 13,5 tok/s. Com dois, há relatos de 24 a 27."
        r.alternativas.append(
            "Strata compilado para a 780M: experimental, usa Docker e ROCm. Um relato com 32 GB: "
            "25,6 tok/s na resposta e 458 tok/s na leitura."
        )
    else:
        r.alternativas.append("Strata para Radeon: ver se a sua placa está em docs/AMD_HIP.md do Strata.")

    if p.integrada_amd:
        if carve > 4.5:
            r.atencao.append(
                f"A BIOS reserva {carve:.0f} GB para a placa. Em geral é melhor deixar em automático ou 4 GB."
            )
        if indicado:
            falta = indicado.nucleo_gib + 3.5
            if p.gtt_gib and p.gtt_gib + carve < falta:
                alvo = math.ceil(min(falta, total - 8))
                r.atencao.append(
                    f"A placa alcança {p.gtt_gib + carve:.1f} GB e o modelo pede cerca de {falta:.0f} GB. "
                    f"Primeiro tente assim. Se faltar memória ou ficar lento, aumente para {alvo} GB "
                    f"com o parâmetro ttm.pages_limit={alvo * 262144} (docs/COMPARATIVO.md)."
                )
        r.atencao.append(
            "A velocidade depende da RAM: confira se são 2 pentes (sudo dmidecode -t memory | grep Size)."
        )
    return r


def recomendar(m: Maquina) -> Parecer:
    nvidias = [p for p in m.placas if p.fabricante == "nvidia" and p.vram_gib >= 5.5]
    if nvidias:
        r = _parecer_nvidia(m, max(nvidias, key=lambda p: p.vram_gib))
    else:
        ordem = {"amd": 0, "intel": 1}
        outras = sorted((p for p in m.placas if p.fabricante in ordem), key=lambda p: ordem[p.fabricante])
        r = _parecer_llamacpp(m, outras[0] if outras else None)
        for p in m.placas:
            if p.fabricante == "nvidia":
                r.atencao.append(f"{p.nome}: sem driver ou com menos de 6 GB de VRAM. Não foi considerada.")
    if not m.avx2:
        r.atencao.append("Processador sem AVX2: os motores prontos podem não abrir.")
    return r


@dataclass
class Opcao:
    """Um motor com um modelo, e se cabe nesta máquina."""

    motor: str  # strata | llamacpp
    modelo: str
    baixar_gib: float
    memoria_gib: float  # modelo, contexto de 32 mil e buffers
    situacao: str  # cabe | apertado | não cabe
    qualidade: str
    recomendado: bool = False
    titulo: str = ""
    nota: str = ""


def opcoes(m: Maquina, modelos: list[catalogo.Modelo] | None = None) -> list[Opcao]:
    """O que dá para escolher nesta máquina (painel e "instalar.sh modelo"). No máximo uma é recomendada."""
    modelos = catalogo.carregar() if modelos is None else modelos
    resultado: list[Opcao] = []
    nvidia = any(p.fabricante == "nvidia" and p.vram_gib >= 5.5 and p.cuda >= 7.5 for p in m.placas)
    amd = next((p for p in m.placas if p.integrada_amd), None)
    total = m.ram_gib + (amd.vram_gib if amd else 0.0)
    alcance = amd.vram_gib + amd.gtt_gib if amd else m.ram_gib
    # Com uma NVIDIA que atende, só o Compact do Strata é recomendado
    indicado = None if nvidia else catalogo.indicado(total, modelos)

    if nvidia:
        situacao = "cabe" if m.ram_gib >= 28 else "apertado"
        resultado.append(Opcao("strata", "Compact", 30.0, 28.0, situacao, "boa", True, "Qwen4 35B, Compact"))

    for modelo in modelos:
        memoria = modelo.memoria_gib
        if memoria + 4 > total:
            situacao = "não cabe"
        elif memoria + 1 <= alcance:
            situacao = "cabe"
        elif memoria <= total - 6:
            situacao = "apertado"
        else:
            situacao = "não cabe"
        recomendado = modelo == indicado and situacao != "não cabe"
        resultado.append(
            Opcao(
                "llamacpp", modelo.id, modelo.baixar_gib, memoria, situacao, modelo.qualidade, recomendado,
                modelo.titulo, modelo.nota,
            )
        )
    return resultado


def texto(m: Maquina, r: Parecer) -> str:
    linhas = [
        "O QUE ENCONTREI",
        f"  Processador: {m.cpu} ({m.nucleos} threads)",
        f"  RAM: {m.ram_gib:.0f} GB   Disco livre: {m.livre_gib:.0f} GB",
        f"  Sistema: {m.sistema}",
    ]
    for p in m.placas:
        extra = f", {p.vram_gib:.1f} GB próprios" if p.vram_gib else ""
        extra += f", até {p.gtt_gib:.1f} GB da RAM" if p.gtt_gib else ""
        linhas.append(f"  Placa: {p.nome}{extra}")
    linhas += ["", "RECOMENDAÇÃO", f"  {r.recomendado}", f"  {r.porque}"]
    for titulo, itens in (
        ("PRÓXIMO PASSO", r.passos),
        ("SE QUISER COMPARAR", r.alternativas),
        ("NÃO USE AQUI", r.evitar),
        ("ATENÇÃO", r.atencao),
    ):
        if itens:
            linhas += ["", titulo, *(f"  - {i}" for i in itens)]
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true", help="saída em JSON, para guardar ou comparar")
    ap.add_argument("--modelo", action="store_true", help="só o nome do modelo recomendado")
    args = ap.parse_args(argv)
    if platform.system() != "Linux":
        print("Este diagnóstico só funciona no Linux. Veja docs/COMPARATIVO.md.", file=sys.stderr)
        return 1
    m = coletar()
    if args.modelo:
        nome = next((o.modelo for o in opcoes(m) if o.recomendado), "")
        print(nome)
        return 0 if nome else 1
    r = recomendar(m)
    if args.json:
        dados = {"maquina": asdict(m), "parecer": asdict(r), "opcoes": [asdict(o) for o in opcoes(m)]}
        print(json.dumps(dados, ensure_ascii=False, indent=2))
    else:
        print(texto(m, r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
