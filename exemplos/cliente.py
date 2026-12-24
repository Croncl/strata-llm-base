#!/usr/bin/env python3
"""Cliente mínimo do LLM local, para copiar para o seu projeto. Só usa a biblioteca padrão.

    from cliente import LLM
    llm = LLM()
    print(llm.perguntar("Explique o que é um modelo MoE em 2 frases."))
    dados = llm.json("Extraia: Ana, 31 anos.", {"type": "object", "properties": {...}})

Configuração por variáveis de ambiente: LLM_BASE_URL, LLM_MODEL e LLM_API_KEY_FILE.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


class ErroLLM(RuntimeError):
    """Falha com uma mensagem que pode ser mostrada ao usuário."""


class LLM:
    def __init__(
        self,
        url: str | None = None,
        arquivo_chave: str | None = None,
        modelo: str | None = None,
        espera: float = 300,
    ):
        self.url = (url or os.getenv("LLM_BASE_URL") or "http://127.0.0.1:8080/v1").rstrip("/")
        padrao = Path.home() / ".config/ia-local/strata.key"
        self.arquivo_chave = Path(arquivo_chave or os.getenv("LLM_API_KEY_FILE") or padrao)
        self._modelo = modelo or os.getenv("LLM_MODEL")
        self.espera = espera  # inclui a fila: o servidor atende um pedido por vez

    def _pedir(self, caminho: str, corpo: dict | None = None) -> dict:
        try:
            chave = self.arquivo_chave.read_text(encoding="utf-8").strip()
        except OSError as exc:
            raise ErroLLM(f"Não consegui ler a chave em {self.arquivo_chave}.") from exc
        pedido = urllib.request.Request(
            self.url + caminho,
            data=None if corpo is None else json.dumps(corpo).encode(),
            headers={"Authorization": f"Bearer {chave}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(pedido, timeout=self.espera) as resposta:
                return json.load(resposta)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise ErroLLM("O LLM recusou a chave da API.") from exc
            detalhe = exc.read(300).decode(errors="replace")
            raise ErroLLM(f"O LLM respondeu HTTP {exc.code}: {detalhe}") from exc
        except TimeoutError as exc:
            raise ErroLLM(f"O LLM não respondeu em {self.espera:.0f} s. Pode estar ocupado.") from exc
        except OSError as exc:
            raise ErroLLM(f"O LLM não está rodando em {self.url}.") from exc
        except ValueError as exc:
            raise ErroLLM("O LLM devolveu uma resposta que não é JSON.") from exc

    @property
    def modelo(self) -> str:
        if not self._modelo:
            modelos = self._pedir("/models").get("data") or []
            if not modelos:
                raise ErroLLM("O servidor não listou nenhum modelo.")
            self._modelo = modelos[0]["id"]
        return self._modelo

    def perguntar(
        self, pergunta: str, sistema: str = "", raciocinio: str = "low", limite: int = 2000, **extras
    ) -> str:
        """raciocinio: "none" (rápido, para reescrever texto), "low" (padrão), "medium" ou "high"."""
        mensagens = [{"role": "system", "content": sistema}] if sistema else []
        mensagens.append({"role": "user", "content": pergunta})
        corpo = {
            "model": self.modelo,
            "messages": mensagens,
            "max_tokens": limite,
            "reasoning_effort": raciocinio,
            **extras,
        }
        dados = self._pedir("/chat/completions", corpo)
        try:
            escolha = dados["choices"][0]
            texto = (escolha["message"].get("content") or "").strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise ErroLLM("O LLM devolveu uma resposta inesperada.") from exc
        # O raciocínio conta no limite: se ele gastar tudo, a resposta vem vazia ou cortada.
        if escolha.get("finish_reason") == "length":
            raise ErroLLM(f"A resposta passou do limite de {limite} tokens. Aumente-o ou divida o pedido.")
        if not texto:
            raise ErroLLM("O LLM devolveu uma resposta vazia.")
        return texto

    def json(self, pergunta: str, esquema: dict, **opcoes) -> dict:
        """Resposta no formato do esquema. Se os dados são verdadeiros, confira no seu código."""
        formato = {"type": "json_schema", "json_schema": {"name": "resposta", "schema": esquema}}
        texto = self.perguntar(pergunta, response_format=formato, **opcoes)
        try:
            return json.loads(texto)
        except ValueError as exc:
            raise ErroLLM("O LLM não devolveu um JSON válido.") from exc


def citacao_existe(citacao: str, trecho: str) -> bool:
    """Confere se o texto citado está no trecho, sem ligar para maiúsculas e espaços."""

    def limpo(s: str) -> str:
        return " ".join(s.split()).casefold()

    return bool(limpo(citacao)) and limpo(citacao) in limpo(trecho)


if __name__ == "__main__":
    try:
        print(LLM().perguntar(" ".join(sys.argv[1:]) or "Diga oi em uma frase."))
    except ErroLLM as erro:
        sys.exit(f"Erro: {erro}")
