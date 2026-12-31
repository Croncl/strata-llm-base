#!/usr/bin/env python3
"""Configura a extensão Cline (VSCodium e VS Code) para usar o Strata local.

Grava providers.json e models.json em ~/.cline/data/settings, preservando o que já existe e
guardando uma cópia do arquivo alterado. Só usa a biblioteca padrão. Nunca mostra a chave.
"""

import argparse
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

PROVEDOR = "openai-compatible"
CONTEXTO_PADRAO = 32768


class Erro(Exception):
    pass


def modelo_do_servidor(url: str, chave: str) -> tuple[str, int]:
    """Nome e contexto do modelo que o servidor está servindo."""
    pedido = urllib.request.Request(f"{url}/models", headers={"Authorization": f"Bearer {chave}"})
    try:
        with urllib.request.urlopen(pedido, timeout=10) as resposta:
            modelo = json.load(resposta)["data"][0]
    except urllib.error.HTTPError as exc:
        raise Erro(f"o servidor recusou o pedido (HTTP {exc.code}); confira a chave") from exc
    except OSError as exc:
        raise Erro(f"sem resposta em {url}; inicie com: ./instalar.sh iniciar") from exc
    except (KeyError, IndexError, ValueError) as exc:
        raise Erro(f"{url}/models não listou nenhum modelo") from exc
    return modelo["id"], int(modelo.get("max_model_len") or CONTEXTO_PADRAO)


def ler(caminho: Path, vazio: dict) -> dict:
    if not caminho.exists():
        return vazio
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise Erro(f"{caminho} não é um JSON válido; nada foi alterado") from exc
    if not isinstance(dados, dict) or dados.get("version") != 1:
        raise Erro(f"{caminho} tem um formato que este script não conhece; nada foi alterado")
    return dados


def gravar(caminho: Path, dados: dict) -> None:
    """Grava com permissão 600 (tem a chave) e troca o arquivo de uma vez."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if caminho.exists():
        copia = caminho.with_name(f"{caminho.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(caminho, copia)
        os.chmod(copia, 0o600)
    temporario = caminho.with_name(f"{caminho.name}.{os.getpid()}.tmp")
    fd = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        arquivo.write("\n")
    os.replace(temporario, caminho)


def configurar(
    pasta: Path, url: str, chave: str, modelo: str, contexto: int, substituir: bool = False
) -> bool:
    """Escreve os dois arquivos. Devolve True se o Strata ficou como o provedor em uso."""
    arq_provedores, arq_modelos = pasta / "providers.json", pasta / "models.json"
    provedores = ler(arq_provedores, {"version": 1, "modes": {}, "providers": {}})
    modelos = ler(arq_modelos, {"version": 1, "providers": {}})

    atual = provedores.setdefault("providers", {}).get(PROVEDOR, {}).get("settings", {})
    outro = atual.get("baseUrl")
    if outro and outro != url and not substituir:
        raise Erro(f"o Cline já usa outro servidor compatível ({outro}); para trocar: --substituir")

    provedores["providers"][PROVEDOR] = {
        "settings": {**atual, "provider": PROVEDOR, "apiKey": chave, "model": modelo, "baseUrl": url},
        "updatedAt": datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "tokenSource": "manual",
    }
    if substituir or not provedores.get("lastUsedProvider"):
        provedores["lastUsedProvider"] = PROVEDOR

    # Sem isto o Cline supõe 128 mil tokens e estoura o contexto do servidor.
    entrada = modelos.setdefault("providers", {}).setdefault(PROVEDOR, {})
    entrada["provider"] = {"name": "IA local", "baseUrl": url, "defaultModelId": modelo}
    entrada.setdefault("models", {})[modelo] = {
        "id": modelo,
        "name": modelo,
        "contextWindow": contexto,
        "maxInputTokens": contexto,
        "maxTokens": min(4096, contexto // 4),
        "capabilities": ["streaming", "tools"],
        "inputPrice": 0,
        "outputPrice": 0,
    }
    gravar(arq_modelos, modelos)
    gravar(arq_provedores, provedores)

    # A extensão guarda uma segunda cópia da chave em secrets.json, na pasta acima;
    # sem corrigi-la o Cline continua usando a chave velha em algumas telas.
    segredos = pasta.parent / "secrets.json"
    if segredos.exists():
        try:
            dados = json.loads(segredos.read_text(encoding="utf-8"))
        except ValueError:
            dados = None
        if isinstance(dados, dict) and "openAiApiKey" in dados and dados["openAiApiKey"] != chave:
            dados["openAiApiKey"] = chave
            gravar(segredos, dados)
    return provedores["lastUsedProvider"] == PROVEDOR


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default="http://127.0.0.1:8080/v1")
    p.add_argument("--key-file", type=Path, default=Path.home() / ".config/ia-local/strata.key")
    p.add_argument("--pasta", type=Path, default=Path.home() / ".cline/data/settings")
    p.add_argument("--substituir", action="store_true", help="usar o Strata mesmo que o Cline já use outro")
    a = p.parse_args()
    try:
        chave = a.key_file.read_text(encoding="utf-8").strip()
        modelo, contexto = modelo_do_servidor(a.url, chave)
        em_uso = configurar(a.pasta, a.url, chave, modelo, contexto, a.substituir)
    except (Erro, OSError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    print(f"Cline configurado: {modelo}, contexto de {contexto} tokens, em {a.url}")
    if not em_uso:
        print("O Cline já usava outro provedor, que foi mantido. Para trocar, escolha")
        print("'OpenAI Compatible' nas configurações do Cline ou rode de novo com --substituir.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
