#!/usr/bin/env python3
"""Janela para iniciar e encerrar o modelo (ADR 0013). Só biblioteca padrão.

Abra com: bash instalar.sh painel
A janela não repete a lógica do kit: cada botão chama scripts/atalhos.sh.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path

ATALHOS = Path(__file__).resolve().parent.parent / "scripts" / "atalhos.sh"
LOG = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "ia-local" / "painel.log"


def no_ar(url: str, espera: float = 2) -> bool:
    """True se o servidor responde em /health."""
    # Sem proxy: o endereço é sempre deste computador.
    abrir = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
    try:
        with abrir(f"{url}/health", timeout=espera) as resposta:
            return resposta.status == 200
    except (OSError, ValueError):
        return False


def fim_do_log(caminho: Path, linhas: int = 8) -> str:
    try:
        texto = caminho.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return "\n".join(texto.strip().splitlines()[-linhas:])


def main(url: str) -> None:
    import tkinter as tk
    from tkinter import messagebox, ttk

    janela = tk.Tk(className="ia-local")
    janela.title("IA local")
    janela.resizable(False, False)
    quadro = ttk.Frame(janela, padding=20)
    quadro.grid()

    estado = tk.StringVar(value="Verificando...")
    rotulo = ttk.Label(quadro, textvariable=estado, anchor="center", width=34)
    rotulo.grid(row=0, column=0, pady=(0, 12))

    processo: subprocess.Popen | None = None
    ligado: bool | None = None

    def executar(acao: str, aviso: str) -> None:
        nonlocal processo
        LOG.parent.mkdir(parents=True, exist_ok=True)
        # Saída num arquivo, não num pipe: o servidor fica em segundo plano e manteria o pipe aberto.
        with LOG.open("w") as saida:
            processo = subprocess.Popen(
                ["bash", str(ATALHOS), acao], stdin=subprocess.DEVNULL, stdout=saida, stderr=saida
            )
        estado.set(aviso)
        atualizar_botoes()
        acompanhar(acao)

    def acompanhar(acao: str) -> None:
        nonlocal processo
        if processo is None:
            return
        codigo = processo.poll()
        if codigo is None:
            janela.after(500, acompanhar, acao)
            return
        processo = None
        atualizar_botoes()
        if codigo != 0:
            messagebox.showerror("IA local", f"Não deu certo.\n\n{fim_do_log(LOG)}\n\nRegistro completo: {LOG}")

    botoes = {}
    for linha, (chave, texto, comando) in enumerate(
        (
            ("iniciar", "Iniciar modelo", lambda: executar("iniciar", "Iniciando... cerca de um minuto")),
            ("abrir", "Abrir chat", lambda: executar("abrir", "Abrindo o chat...")),
            ("parar", "Encerrar modelo", lambda: executar("parar", "Encerrando...")),
            ("sair", "Fechar janela", janela.destroy),
        ),
        start=1,
    ):
        botoes[chave] = ttk.Button(quadro, text=texto, command=comando)
        botoes[chave].grid(row=linha, column=0, sticky="ew", pady=3)

    ttk.Label(quadro, text="Fechar a janela não encerra o modelo.").grid(row=5, column=0, pady=(10, 0))

    def atualizar_botoes() -> None:
        ocupado = processo is not None
        for chave, desligado in (("iniciar", ligado is True), ("abrir", False), ("parar", ligado is False)):
            botoes[chave].state(["disabled" if ocupado or desligado else "!disabled"])

    # A consulta roda em outra linha de execução para a janela não travar.
    resposta: list[bool] = []
    consultas: list[threading.Thread] = []

    def consultar() -> None:
        nonlocal ligado
        if resposta:
            ligado = resposta.pop()
            if processo is None:
                estado.set("● Modelo ligado" if ligado else "○ Modelo desligado")
                atualizar_botoes()
            proxima = 3000
        else:
            proxima = 200
        if not consultas or not consultas[-1].is_alive():
            consultas[:] = [threading.Thread(target=lambda: resposta.append(no_ar(url)), daemon=True)]
            consultas[0].start()
        janela.after(proxima, consultar)

    consultar()
    janela.mainloop()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080")
