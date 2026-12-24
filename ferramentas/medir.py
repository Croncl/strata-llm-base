#!/usr/bin/env python3
"""Mede um servidor compatível com a API da OpenAI (Strata, llama.cpp).

Mede o tempo até o primeiro token, o tempo total e a velocidade de leitura e de geração,
e acrescenta uma linha por execução a um CSV (plano, testes T2, T3, V7 e M2).
Só usa a biblioteca padrão: roda sem instalar nada.

Exemplo:
    python3 ferramentas/medir.py --url http://127.0.0.1:8080/v1 \
        --key-file ~/.config/ia-local/strata.key --runs 3 --csv resultados/medicoes.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

PROMPT_PADRAO = "Explique em 3 frases o que é um modelo MoE."


@dataclass
class Medicao:
    quando: str
    modelo: str
    rotulo: str
    ttft_s: float  # tempo até o primeiro token (resposta ou raciocínio)
    total_s: float
    tokens_prompt: int | None
    tokens_saida: int
    tokens_exatos: bool  # False: contados por pedaço recebido (aproximado)
    leitura_tok_s: float | None
    geracao_tok_s: float | None
    texto: str


def _req(url: str, chave: str | None, corpo: dict | None = None) -> urllib.request.Request:
    cab = {"Content-Type": "application/json", "Accept": "application/json"}
    if chave:
        cab["Authorization"] = f"Bearer {chave}"
    dados = json.dumps(corpo).encode() if corpo is not None else None
    return urllib.request.Request(url, data=dados, headers=cab, method="POST" if dados else "GET")


def descobrir_modelo(base: str, chave: str | None, timeout: float = 15) -> str:
    with urllib.request.urlopen(_req(f"{base}/models", chave), timeout=timeout) as r:
        modelos = json.load(r).get("data", [])
    if not modelos:
        raise RuntimeError("O servidor não listou nenhum modelo em /models")
    return modelos[0]["id"]


def medir(
    base: str,
    chave: str | None,
    modelo: str,
    prompt: str,
    max_tokens: int = 2048,
    reasoning_effort: str | None = None,
    rotulo: str = "",
    timeout: float = 900,
) -> Medicao:
    corpo: dict = {
        "model": modelo,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if reasoning_effort:
        corpo["reasoning_effort"] = reasoning_effort

    inicio = time.perf_counter()
    primeiro: float | None = None
    pedacos = 0
    uso: dict | None = None
    partes: list[str] = []

    with urllib.request.urlopen(_req(f"{base}/chat/completions", chave, corpo), timeout=timeout) as r:
        for bruta in r:
            linha = bruta.decode("utf-8", "replace").strip()
            if not linha.startswith("data:"):
                continue
            dado = linha[5:].strip()
            if dado == "[DONE]":
                break
            evento = json.loads(dado)
            if evento.get("usage"):
                uso = evento["usage"]
            for escolha in evento.get("choices") or []:
                delta = escolha.get("delta") or {}
                texto = delta.get("content") or ""
                raciocinio = delta.get("reasoning_content") or delta.get("reasoning") or ""
                if texto or raciocinio:
                    if primeiro is None:
                        primeiro = time.perf_counter()
                    pedacos += 1
                    partes.append(texto)
    fim = time.perf_counter()

    ttft = (primeiro or fim) - inicio
    total = fim - inicio
    exatos = bool(uso and uso.get("completion_tokens") is not None)
    saida = int(uso["completion_tokens"]) if exatos else pedacos
    t_prompt = int(uso["prompt_tokens"]) if uso and uso.get("prompt_tokens") is not None else None
    geracao = total - ttft
    return Medicao(
        quando=datetime.now().isoformat(timespec="seconds"),
        modelo=modelo,
        rotulo=rotulo,
        ttft_s=round(ttft, 3),
        total_s=round(total, 3),
        tokens_prompt=t_prompt,
        tokens_saida=saida,
        tokens_exatos=exatos,
        # aproximação: o tempo até o 1º token inclui a leitura do prompt
        leitura_tok_s=round(t_prompt / ttft, 1) if t_prompt and ttft > 0 else None,
        geracao_tok_s=round((saida - 1) / geracao, 1) if saida > 1 and geracao > 0 else None,
        texto="".join(partes),
    )


def gravar_csv(caminho: Path, medicoes: list[Medicao]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    novo = not caminho.exists()
    campos = [c for c in asdict(medicoes[0]) if c != "texto"]
    with caminho.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        if novo:
            w.writeheader()
        for m in medicoes:
            w.writerow(asdict(m))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--url", default="http://127.0.0.1:8080/v1", help="base da API (termina em /v1)")
    p.add_argument("--key-file", type=Path, help="arquivo com a chave da API")
    p.add_argument("--model", help="nome do modelo (padrão: o primeiro de /models)")
    p.add_argument("--prompt", default=PROMPT_PADRAO)
    p.add_argument("--prompt-file", type=Path, help="lê o prompt de um arquivo (teste T5)")
    p.add_argument("--runs", type=int, default=1)
    p.add_argument("--max-tokens", type=int, default=2048)
    p.add_argument("--reasoning-effort", help="none, low, high... (confirme o que o motor aceita)")
    p.add_argument("--label", default="", help="rótulo livre no CSV, ex.: 'T7 mtp 32k'")
    p.add_argument("--csv", type=Path, help="acrescenta os resultados a este CSV")
    p.add_argument("--show", action="store_true", help="mostra o texto da resposta")
    a = p.parse_args(argv)

    base = a.url.rstrip("/")
    chave = a.key_file.expanduser().read_text().strip() if a.key_file else None
    prompt = a.prompt_file.read_text(encoding="utf-8") if a.prompt_file else a.prompt

    try:
        modelo = a.model or descobrir_modelo(base, chave)
        resultados = []
        for i in range(1, a.runs + 1):
            m = medir(base, chave, modelo, prompt, a.max_tokens, a.reasoning_effort, a.label)
            resultados.append(m)
            aprox = "" if m.tokens_exatos else " (aprox.)"
            print(
                f"[{i}/{a.runs}] 1º token {m.ttft_s:.2f} s | total {m.total_s:.2f} s | "
                f"saída {m.tokens_saida} tokens{aprox} | geração {m.geracao_tok_s} tok/s | "
                f"leitura {m.leitura_tok_s} tok/s"
            )
            if a.show:
                print(m.texto.strip(), end="\n\n")
    except urllib.error.HTTPError as e:
        print(f"[FALHA] HTTP {e.code}: {e.read()[:300].decode('utf-8', 'replace')}", file=sys.stderr)
        return 2
    except (urllib.error.URLError, OSError, RuntimeError) as e:
        print(f"[FALHA] Não consegui falar com {base}: {e}", file=sys.stderr)
        return 2

    velocidades = [m.geracao_tok_s for m in resultados if m.geracao_tok_s]
    if len(resultados) > 1 and velocidades:
        print(f"Média de geração: {statistics.mean(velocidades):.1f} tok/s (meta 25; mínimo 10)")
    if a.csv:
        gravar_csv(a.csv, resultados)
        print(f"Gravado em {a.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
