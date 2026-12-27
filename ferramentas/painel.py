#!/usr/bin/env python3
"""Janela para iniciar e encerrar o modelo (ADR 0013). Só biblioteca padrão.

Abra com: bash instalar.sh painel
A janela não repete a lógica do kit: cada botão chama scripts/atalhos.sh.
"""

from __future__ import annotations

import configparser
import os
import re
import subprocess
import sys
import threading
import time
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


CLARO = {"fundo": "#f4f5f7", "texto": "#1e2127", "destaque": "#2f6fde", "sobre_destaque": "#ffffff"}
ESCURO = {"fundo": "#2b2d31", "texto": "#f1f2f4", "destaque": "#4a78d6", "sobre_destaque": "#ffffff"}


def misturar(cor: str, outra: str, parte: float) -> str:
    """Mistura duas cores #rrggbb; parte=0 devolve a primeira."""
    a, b = (bytes.fromhex(c[1:]) for c in (cor, outra))
    return "#" + bytes(round(x + (y - x) * parte) for x, y in zip(a, b)).hex()


def luz(cor: str) -> float:
    r, g, b = bytes.fromhex(cor[1:])
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


def prefere_escuro(config: Path) -> bool:
    """Para ambientes sem paleta legível: pergunta ao GNOME e olha o tema GTK."""
    try:
        esquema = subprocess.run(
            ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
            capture_output=True, text=True, timeout=2,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        esquema = ""
    if "dark" in esquema:
        return True
    try:
        gtk = (config / "gtk-3.0" / "settings.ini").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return bool(re.search(r"gtk-theme-name\s*=.*dark|prefer-dark-theme\s*=\s*(1|true)", gtk, re.IGNORECASE))


def cores_do_sistema(config: Path | None = None) -> dict[str, str]:
    """Cores do tema do usuário (LXQt ou KDE); sem elas, claro ou escuro padrão."""
    config = config or Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")

    def ler(arquivo: Path) -> configparser.ConfigParser:
        ini = configparser.ConfigParser(interpolation=None, strict=False)
        try:
            ini.read(arquivo, encoding="utf-8")
        except (configparser.Error, UnicodeDecodeError):
            pass
        return ini

    def hexa(valor: str | None) -> str | None:
        """Aceita "#rrggbb" (LXQt) e "r,g,b" (KDE)."""
        valor = (valor or "").strip().strip('"')
        if re.fullmatch(r"#[0-9a-fA-F]{6}", valor):
            return valor.lower()
        if re.fullmatch(r"\d{1,3},\d{1,3},\d{1,3}", valor):
            return "#" + bytes(min(int(n), 255) for n in valor.split(",")).hex()
        return None

    lxqt, kde = ler(config / "lxqt" / "lxqt.conf"), ler(config / "kdeglobals")
    for ini, campos in (
        (lxqt, (("Palette", "window_color"), ("Palette", "window_text_color"),
                ("Palette", "highlight_color"), ("Palette", "highlighted_text_color"))),
        (kde, (("Colors:Window", "BackgroundNormal"), ("Colors:Window", "ForegroundNormal"),
               ("Colors:Selection", "BackgroundNormal"), ("Colors:Selection", "ForegroundNormal"))),
    ):
        cores = [hexa(ini.get(secao, chave, fallback=None)) for secao, chave in campos]
        if all(cores):
            return dict(zip(CLARO, cores))
    return dict(ESCURO if prefere_escuro(config) else CLARO)


def main(url: str) -> None:
    import tkinter as tk
    from tkinter import messagebox, ttk

    cores = cores_do_sistema()
    fundo, texto, destaque = cores["fundo"], cores["texto"], cores["destaque"]
    escuro = luz(fundo) < 0.5
    cartao = misturar(fundo, "#ffffff", 0.06 if escuro else 0.7)
    borda = misturar(fundo, texto, 0.18)
    apagado = misturar(texto, fundo, 0.35)
    verde, amarelo, vermelho = ("#4cc38a", "#f0b429", "#ff7b72") if escuro else ("#1a7f4b", "#9a6700", "#c4322b")

    janela = tk.Tk(className="ia-local")
    janela.title("IA local")
    janela.resizable(False, False)
    janela.configure(bg=fundo)

    def fonte(tamanho: int, peso: str = "normal") -> tuple[str, int, str]:
        return ("Sans", tamanho, peso)

    def rotulo(pai: tk.Misc, tamanho: int = 10, peso: str = "normal", cor: str = texto, **opcoes) -> tk.Label:
        return tk.Label(pai, font=fonte(tamanho, peso), fg=cor, bg=pai["bg"], **opcoes)

    quadro = tk.Frame(janela, bg=fundo, padx=22, pady=20)
    quadro.grid()
    quadro.columnconfigure(0, weight=1)

    topo = tk.Frame(quadro, bg=fundo)
    topo.grid(row=0, column=0, sticky="w")
    rotulo(topo, 17, "bold", text="IA local").pack(anchor="w")
    rotulo(topo, 10, cor=apagado, text="Qwen4 no seu computador").pack(anchor="w")

    painel_estado = tk.Frame(
        quadro, bg=cartao, padx=14, pady=12, highlightthickness=1, highlightbackground=borda
    )
    painel_estado.grid(row=1, column=0, sticky="ew", pady=(16, 14))
    bolinha = tk.Canvas(painel_estado, width=14, height=14, bg=cartao, highlightthickness=0)
    bolinha.grid(row=0, column=0, rowspan=2, padx=(0, 12))
    ponto = bolinha.create_oval(1, 1, 13, 13, fill=apagado, outline="")
    estado = tk.StringVar(value="Verificando...")
    detalhe = tk.StringVar(value=url.removeprefix("http://"))
    rotulo(painel_estado, 12, "bold", textvariable=estado, anchor="w", width=24).grid(row=0, column=1, sticky="w")
    rotulo(painel_estado, 9, cor=apagado, textvariable=detalhe).grid(row=1, column=1, sticky="w")

    estilo = ttk.Style(janela)
    estilo.theme_use("clam")
    estilo.configure(
        "IA.Horizontal.TProgressbar", background=destaque, troughcolor=borda,
        bordercolor=cartao, lightcolor=destaque, darkcolor=destaque, thickness=4,
    )
    progresso = ttk.Progressbar(painel_estado, mode="indeterminate", style="IA.Horizontal.TProgressbar")

    def mostrar_estado(nome: str, cor: str) -> None:
        estado.set(nome)
        bolinha.itemconfigure(ponto, fill=cor)

    def botao(linha: int, nome: str, comando, base: str, frente: str, contorno: str) -> tk.Button:
        b = tk.Button(
            quadro, text=nome, command=comando, font=fonte(11, "bold"), bg=base, fg=frente,
            activebackground=misturar(base, frente, 0.14), activeforeground=frente,
            disabledforeground=misturar(apagado, fundo, 0.35), relief="flat", bd=0, pady=9, cursor="hand2",
            highlightthickness=2, highlightbackground=contorno, highlightcolor=texto,
        )
        b.grid(row=linha, column=0, sticky="ew", pady=4)

        def passar(_evento, dentro: bool) -> None:
            if str(b["state"]) != "disabled":
                b.configure(bg=misturar(base, frente, 0.08) if dentro else base)

        b.bind("<Enter>", lambda e: passar(e, True))
        b.bind("<Leave>", lambda e: passar(e, False))
        b.bind("<Return>", lambda _e: b.invoke())
        b.cores = (base, frente, contorno)
        return b

    def habilitar(b: tk.Button, sim: bool) -> None:
        base, _, contorno = b.cores
        apagada = misturar(fundo, texto, 0.05)
        b.configure(
            state="normal" if sim else "disabled", cursor="hand2" if sim else "",
            bg=base if sim else apagada, highlightbackground=contorno if sim else apagada,
        )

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
        mostrar_estado(aviso, amarelo)
        progresso.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        progresso.start(12)
        atualizar_botoes()
        acompanhar(acao, time.monotonic())

    def acompanhar(acao: str, inicio: float) -> None:
        nonlocal processo
        if processo is None:
            return
        codigo = processo.poll()
        if codigo is None:
            detalhe.set(f"Aguarde... {time.monotonic() - inicio:.0f} s")
            janela.after(500, acompanhar, acao, inicio)
            return
        processo = None
        progresso.stop()
        progresso.grid_remove()
        detalhe.set(url.removeprefix("http://"))
        atualizar_botoes()
        if codigo != 0:
            messagebox.showerror("IA local", f"Não deu certo.\n\n{fim_do_log(LOG)}\n\nRegistro completo: {LOG}")

    neutro = misturar(fundo, texto, 0.09)
    botoes = {
        "iniciar": botao(
            2, "▶  Iniciar modelo", lambda: executar("iniciar", "Iniciando o modelo"),
            destaque, cores["sobre_destaque"], destaque,
        ),
        "abrir": botao(3, "Abrir chat no navegador", lambda: executar("abrir", "Abrindo o chat"), neutro, texto, borda),
        "parar": botao(4, "■  Encerrar modelo", lambda: executar("parar", "Encerrando"), fundo, vermelho, vermelho),
    }

    rodape = tk.Frame(quadro, bg=fundo)
    rodape.grid(row=5, column=0, sticky="ew", pady=(12, 0))
    rotulo(rodape, 9, cor=apagado, text="Fechar a janela não encerra o modelo.").pack(side="left")
    janela.bind("<Escape>", lambda _e: janela.destroy())

    def atualizar_botoes() -> None:
        ocupado = processo is not None
        for chave, inutil in (("iniciar", ligado is True), ("abrir", False), ("parar", ligado is False)):
            habilitar(botoes[chave], not (ocupado or inutil))

    # A consulta roda em outra linha de execução para a janela não travar.
    resposta: list[bool] = []
    consultas: list[threading.Thread] = []

    def consultar() -> None:
        nonlocal ligado
        if resposta:
            ligado = resposta.pop()
            if processo is None:
                mostrar_estado("Modelo ligado" if ligado else "Modelo desligado", verde if ligado else apagado)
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
