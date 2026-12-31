#!/usr/bin/env python3
"""Catálogo de modelos do llama.cpp (ADR 0016).

Lê config/modelos.json, conferido pelo kit, e depois ~/.config/ia-local/modelos.json, que é seu. Para um
modelo novo basta uma entrada no JSON: a janela, o diagnóstico e "instalar.sh modelo" passam a oferecê-lo.

Exemplos:
    python3 ferramentas/catalogo.py listar
    python3 ferramentas/catalogo.py adicionar /pasta/modelo.gguf
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

OFICIAL = Path(__file__).resolve().parent.parent / "config" / "modelos.json"
FOLGA_GIB = 2.5  # contexto de 32 mil e buffers, além do modelo


class Erro(Exception):
    pass


def pessoal() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "ia-local" / "modelos.json"


@dataclass(frozen=True)
class Arquivo:
    caminho: str  # dentro do repositório
    bytes: int
    sha256: str
    no_disco: bool = False  # lido do SSD sob demanda: não conta na memória

    @property
    def nome(self) -> str:
        return self.caminho.rsplit("/", 1)[-1]


@dataclass(frozen=True)
class Modelo:
    id: str
    titulo: str
    alias: str  # nome que a API mostra
    qualidade: str = "não avaliada"
    nota: str = ""
    argumentos: str = ""  # opções do llama-server só deste modelo
    recomendar_gib: float = 0.0  # memória total a partir da qual é o indicado; 0: nunca é
    fontes: tuple[str, ...] = ()
    arquivos: tuple[Arquivo, ...] = ()
    local: str = ""  # GGUF que já está no computador: nada a baixar
    local_bytes: int = 0

    @property
    def nucleo_gib(self) -> float:
        """Parte que precisa caber na memória."""
        return (self.local_bytes or sum(a.bytes for a in self.arquivos if not a.no_disco)) / 2**30

    @property
    def memoria_gib(self) -> float:
        return self.nucleo_gib + FOLGA_GIB

    @property
    def baixar_gib(self) -> float:
        return sum(a.bytes for a in self.arquivos) / 2**30

    def principal(self, pasta: Path) -> Path:
        """Arquivo que o llama-server abre."""
        return Path(self.local) if self.local else pasta / "modelos" / self.arquivos[0].nome

    def pronto(self, pasta: Path) -> bool:
        if self.local:
            return Path(self.local).is_file()
        locais = ((pasta / "modelos" / a.nome, a.bytes) for a in self.arquivos)
        return all(p.is_file() and p.stat().st_size == n for p, n in locais)


def _modelo(dados: dict, familias: dict) -> Modelo:
    ident = dados["id"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", ident):
        raise Erro(f'id inválido: "{ident}" (use letras, números, ponto, hífen e _)')
    familia = familias.get(dados.get("familia"), {})
    arquivos = tuple(Arquivo(**a) for a in dados.get("arquivos", ()))
    fontes = tuple(dados.get("fontes") or familia.get("fontes", ()))
    local = dados.get("local", "")
    if not local:
        if not arquivos or not fontes:
            raise Erro(f'{ident}: informe "local" ou "arquivos" com "fontes"')
        if any(not f.startswith("https://") for f in fontes):
            raise Erro(f"{ident}: as fontes precisam ser https")
        if any(not re.fullmatch(r"[0-9a-f]{64}", a.sha256) or a.nome in ("", "..") for a in arquivos):
            raise Erro(f"{ident}: arquivo sem nome ou sha256 válido")
    alias = dados.get("alias") or familia.get("alias") or ident
    argumentos = dados.get("argumentos", familia.get("argumentos", ""))
    if "\n" in f"{alias}{argumentos}{local}{dados.get('titulo', '')}":
        raise Erro(f"{ident}: quebra de linha não é permitida")
    return Modelo(
        id=ident,
        titulo=dados.get("titulo") or ident,
        alias=alias,
        qualidade=dados.get("qualidade", "não avaliada"),
        nota=dados.get("nota", ""),
        argumentos=argumentos,
        recomendar_gib=float(dados.get("recomendar_a_partir_gib", 0)),
        fontes=fontes,
        arquivos=arquivos,
        local=local,
        local_bytes=Path(local).stat().st_size if local and Path(local).is_file() else 0,
    )


def _ler(caminho: Path) -> dict:
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    if not isinstance(dados, dict) or dados.get("versao") != 1:
        raise Erro('formato desconhecido (esperado "versao": 1)')
    return dados


def carregar(seu: Path | None = None) -> list[Modelo]:
    """Modelos do kit e os seus. Um id repetido no seu arquivo substitui o do kit."""
    oficial = _ler(OFICIAL)
    familias = dict(oficial["familias"])
    modelos = {m["id"]: _modelo(m, familias) for m in oficial["modelos"]}
    seu = seu or pessoal()
    if seu.exists():
        try:
            dados = _ler(seu)
            familias |= dados.get("familias", {})
            modelos |= {m["id"]: _modelo(m, familias) for m in dados.get("modelos", [])}
        except (Erro, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            # Um erro no arquivo pessoal não pode impedir o kit de abrir
            print(f"Aviso: {seu} foi ignorado: {exc}", file=sys.stderr)
    return list(modelos.values())


def achar(ident: str) -> Modelo:
    for m in carregar():
        if m.id == ident:
            return m
    raise Erro(f'modelo "{ident}" não está no catálogo. Veja: bash instalar.sh modelo listar')


def indicado(memoria_gib: float, modelos: list[Modelo] | None = None) -> Modelo | None:
    """O modelo indicado para a memória total, ou None se nenhum cabe com folga."""
    servem = [m for m in modelos or carregar() if 0 < m.recomendar_gib <= memoria_gib]
    return max(servem, key=lambda m: m.recomendar_gib, default=None)


def _do_ollama(nome: str) -> str:
    """Caminho do GGUF de um modelo do Ollama. Vazio se não achar."""
    try:
        saida = subprocess.run(
            ["ollama", "show", nome, "--modelfile"], capture_output=True, text=True, timeout=20, check=True
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    achado = re.search(r"^FROM (/.+)$", saida, re.MULTILINE)
    return achado[1] if achado else ""


def adicionar(origem: str, ident: str = "", seu: Path | None = None) -> str:
    """Põe no seu catálogo um GGUF do disco ou um modelo do Ollama, sem copiar. Devolve o id."""
    arquivo = Path(origem).expanduser()
    if not arquivo.is_file():
        arquivo = Path(_do_ollama(origem) or arquivo)
    if not arquivo.is_file():
        raise Erro(f'"{origem}" não é um arquivo nem um modelo do Ollama')
    with arquivo.open("rb") as f:
        if f.read(4) != b"GGUF":
            raise Erro(f"{arquivo} não é um arquivo GGUF")
    base = origem if not Path(origem).suffix == ".gguf" else Path(origem).stem
    ident = ident or re.sub(r"[^A-Za-z0-9._-]+", "-", base.removeprefix("hf.co/")).strip("-.")
    entrada = {"id": ident, "titulo": ident, "local": str(arquivo.resolve())}
    _modelo(entrada, {})  # valida antes de gravar

    seu = seu or pessoal()
    dados = _ler(seu) if seu.exists() else {"versao": 1, "modelos": []}
    dados["modelos"] = [m for m in dados.get("modelos", []) if m.get("id") != ident] + [entrada]
    seu.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporario = seu.with_name(f"{seu.name}.{os.getpid()}.tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporario.replace(seu)
    return ident


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="acao", required=True)
    sub.add_parser("listar", help="mostra os modelos e se cabem neste computador")
    p = sub.add_parser("adicionar", help="usa um GGUF do disco ou um modelo do Ollama")
    p.add_argument("origem")
    p.add_argument("id", nargs="?", default="")
    p = sub.add_parser("dados", help="uma linha por dado, para os scripts")
    p.add_argument("id")
    p.add_argument("pasta", type=Path)
    sub.add_parser("motor", help="versão, endereço e sha256 do llama.cpp")
    a = ap.parse_args(argv)
    try:
        if a.acao == "motor":
            motor = _ler(OFICIAL)["llamacpp"]
            print(motor["versao"], motor["url"], motor["sha256"], sep="\n")
        elif a.acao == "dados":
            m = achar(a.id)
            pronto = "sim" if m.pronto(a.pasta) else ""
            print(m.titulo, m.principal(a.pasta), m.alias, m.argumentos, pronto, sep="\n")
        elif a.acao == "adicionar":
            ident = adicionar(a.origem, a.id)
            print(f"Adicionado: {ident}\nPara usar: bash instalar.sh modelo {ident}")
        else:
            import diagnostico

            for o in diagnostico.opcoes(diagnostico.coletar()):
                marca = "*" if o.recomendado else " "
                linha = f"{marca} {o.modelo:<30} {o.situacao:<9} {o.memoria_gib:5.1f} GB  "
                linha += f"{o.qualidade:<13} {o.nota}"
                print(linha.rstrip())
            print("\n* recomendado. A memória inclui 32 mil tokens de contexto.")
    except (Erro, OSError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
