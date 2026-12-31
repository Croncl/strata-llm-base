#!/usr/bin/env python3
"""Baixa um modelo do catálogo em várias conexões e confere o sha256 (ADR 0016).

Se for interrompido, rode de novo: continua dos blocos que faltam. Só usa a biblioteca padrão.

Exemplo:
    python3 ferramentas/baixar_modelo.py UD-IQ3_XXS /mnt/dados/llm/modelos
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import threading
import time
import urllib.request
from concurrent.futures import FIRST_EXCEPTION, ThreadPoolExecutor, wait
from pathlib import Path

import catalogo

BLOCO = 16 * 2**20
CONEXOES = 16
TENTATIVAS = 20
ESPERA = 5.0  # segundos entre tentativas


class Erro(Exception):
    pass


class Progresso:
    """Soma os bytes de todas as conexões e imprime uma linha que o painel sabe ler."""

    def __init__(self, total: int, feitos: int = 0) -> None:
        self.total, self.feitos = total, feitos
        self._trava = threading.Lock()
        self._marco = (time.monotonic(), feitos)

    def somar(self, n: int) -> None:
        with self._trava:
            self.feitos += n

    def imprimir(self) -> None:
        agora, antes = time.monotonic(), self._marco
        taxa = (self.feitos - antes[1]) / max(agora - antes[0], 0.001)
        self._marco = (agora, self.feitos)
        falta = f"{(self.total - self.feitos) / taxa / 60:.0f}" if taxa > 0 else "?"
        print(
            f"PROGRESSO {100 * self.feitos / self.total:.1f}% de {self.total / 2**30:.1f} GiB, "
            f"{taxa / 1e6:.1f} MB/s, faltam {falta} min",
            flush=True,
        )


def baixar_bloco(
    fontes: tuple[str, ...], caminho: str, fd: int, inicio: int, fim: int,
    prog: Progresso, parar: threading.Event,
) -> int:
    """Baixa os bytes inicio..fim (inclusive). A cada falha, tenta a próxima fonte."""
    pos, falhas = inicio, 0
    while pos <= fim:
        if parar.is_set():
            raise Erro("interrompido")
        pedido = urllib.request.Request(
            f"{fontes[falhas % len(fontes)]}/{caminho}", headers={"Range": f"bytes={pos}-{fim}"}
        )
        try:
            with urllib.request.urlopen(pedido, timeout=60) as resposta:
                if resposta.status != 206:
                    raise OSError(f"HTTP {resposta.status}")
                while pos <= fim and (dados := resposta.read(min(2**16, fim - pos + 1))):
                    if parar.is_set():
                        raise Erro("interrompido")
                    os.pwrite(fd, dados, pos)
                    pos += len(dados)
                    prog.somar(len(dados))
            if pos <= fim:
                raise OSError("a conexão terminou antes da hora")
        except OSError as exc:
            falhas += 1
            if falhas >= TENTATIVAS:
                raise Erro(f"sem resposta depois de {TENTATIVAS} tentativas: {exc}") from exc
            parar.wait(ESPERA)
    return inicio


def blocos_prontos(marca: Path) -> set[int]:
    try:
        return {int(x) for x in marca.read_text().split()}
    except OSError:
        return set()


def conferir(arquivo: Path, sha: str) -> bool:
    with arquivo.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == sha


def baixar_arquivo(fontes: tuple[str, ...], caminho: str, destino: Path, tamanho: int, sha: str) -> None:
    if destino.exists() and destino.stat().st_size == tamanho:
        print(f"Já baixado: {destino.name}", flush=True)
        return
    parcial = destino.with_name(destino.name + ".parcial")
    marca = destino.with_name(destino.name + ".blocos")
    prontos = blocos_prontos(marca) if parcial.exists() else set()
    if not prontos:
        marca.unlink(missing_ok=True)
    livre = shutil.disk_usage(destino.parent).free
    ocupado = parcial.stat().st_blocks * 512 if parcial.exists() else 0
    if livre + ocupado < tamanho + 2**30:
        raise Erro(f"faltam {(tamanho + 2**30 - livre - ocupado) / 2**30:.0f} GB livres em {destino.parent}")

    faltam = [i for i in range(0, tamanho, BLOCO) if i not in prontos]
    prog = Progresso(tamanho, tamanho - sum(min(BLOCO, tamanho - i) for i in faltam))
    parar = threading.Event()
    print(f"Baixando {destino.name}", flush=True)
    fd = os.open(parcial, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        os.ftruncate(fd, tamanho)
        with marca.open("a") as marcas, ThreadPoolExecutor(CONEXOES) as fila:
            pendentes = {
                fila.submit(baixar_bloco, fontes, caminho, fd, i, min(i + BLOCO, tamanho) - 1, prog, parar)
                for i in faltam
            }
            try:
                while pendentes:
                    feitas, pendentes = wait(pendentes, timeout=5, return_when=FIRST_EXCEPTION)
                    for tarefa in feitas:
                        marcas.write(f"{tarefa.result()}\n")
                    marcas.flush()
                    prog.imprimir()
            except BaseException:
                parar.set()
                fila.shutdown(wait=True, cancel_futures=True)
                raise
    finally:
        os.close(fd)

    print(f"Conferindo {destino.name}", flush=True)
    if not conferir(parcial, sha):
        parcial.unlink()
        marca.unlink(missing_ok=True)
        raise Erro(f"{destino.name}: o sha256 não confere. O arquivo foi apagado; rode de novo.")
    parcial.replace(destino)
    marca.unlink(missing_ok=True)


def aproveitar(pasta: Path, arquivo: catalogo.Arquivo, modelos: list[catalogo.Modelo]) -> bool:
    """Liga a um arquivo igual (mesmo sha256) que outro modelo já baixou, sem baixar nem ocupar disco."""
    destino = pasta / arquivo.nome
    if destino.exists():
        return False
    iguais = (a for m in modelos for a in m.arquivos if a.sha256 == arquivo.sha256)
    for outro in iguais:
        origem = pasta / outro.nome
        if origem.is_file() and origem.stat().st_size == arquivo.bytes:
            try:
                os.link(origem, destino)
            except OSError:  # sistema de arquivos sem ligações (exFAT)
                return False
            print(f"Aproveitando {outro.nome}", flush=True)
            return True
    return False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("modelo", help="id do catálogo (veja: bash instalar.sh modelo listar)")
    ap.add_argument("pasta", type=Path)
    a = ap.parse_args(argv)
    try:
        modelo = catalogo.achar(a.modelo)
        if modelo.local and not Path(modelo.local).is_file():
            raise Erro(f"o arquivo sumiu: {modelo.local}")
        for arquivo in modelo.arquivos:
            a.pasta.mkdir(parents=True, exist_ok=True)
            aproveitar(a.pasta, arquivo, catalogo.carregar())
            destino = a.pasta / arquivo.nome
            baixar_arquivo(modelo.fontes, arquivo.caminho, destino, arquivo.bytes, arquivo.sha256)
    except (Erro, catalogo.Erro, OSError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrompido. Rode de novo para continuar.", file=sys.stderr)
        return 130
    print("Modelo pronto", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
