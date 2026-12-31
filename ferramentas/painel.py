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

import catalogo
import diagnostico

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
ATALHOS = SCRIPTS / "atalhos.sh"
MODELO = SCRIPTS / "modelo.sh"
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


def progresso_do_log(caminho: Path) -> tuple[float, str] | None:
    """Último "PROGRESSO 37.5% de ..." do baixador: (porcentagem, texto). None se não há download."""
    ultima = fim_do_log(caminho, 1)
    achado = re.fullmatch(r"PROGRESSO (([\d.]+)% .*)", ultima)
    return (float(achado[2]), achado[1]) if achado else None


def linha_da_tabela(o: diagnostico.Opcao, pronto: bool) -> tuple[str, str, str, str, str]:
    """Colunas da lista de modelos: modelo, neste computador, qualidade, memória, download."""
    return (
        (o.titulo or o.modelo) + ("  (recomendado)" if o.recomendado else ""),
        o.situacao,
        o.qualidade,
        f"{o.memoria_gib:.0f} GB",
        "já está aqui" if pronto else f"{o.baixar_gib:.0f} GB",
    )


CLARO = {"fundo": "#f4f5f7", "texto": "#1e2127", "destaque": "#2f6fde", "sobre_destaque": "#ffffff"}
ESCURO = {"fundo": "#2b2d31", "texto": "#f1f2f4", "destaque": "#4a78d6", "sobre_destaque": "#ffffff"}


def misturar(cor: str, outra: str, parte: float) -> str:
    """Mistura duas cores #rrggbb; parte=0 devolve a primeira."""
    a, b = (bytes.fromhex(c[1:]) for c in (cor, outra))
    return "#" + bytes(round(x + (y - x) * parte) for x, y in zip(a, b, strict=True)).hex()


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
            return dict(zip(CLARO, cores, strict=True))
    return dict(ESCURO if prefere_escuro(config) else CLARO)


def main(url: str, pasta: str) -> None:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    cores = cores_do_sistema()
    fundo, texto, destaque = cores["fundo"], cores["texto"], cores["destaque"]
    escuro = luz(fundo) < 0.5
    cartao = misturar(fundo, "#ffffff", 0.06 if escuro else 0.7)
    borda = misturar(fundo, texto, 0.18)
    apagado = misturar(texto, fundo, 0.35)
    verde, amarelo, vermelho = (
        ("#4cc38a", "#f0b429", "#ff7b72") if escuro else ("#1a7f4b", "#9a6700", "#c4322b")
    )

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
    rotulo(topo, 10, cor=apagado, text="Modelos no seu computador").pack(anchor="w")

    painel_estado = tk.Frame(
        quadro, bg=cartao, padx=14, pady=12, highlightthickness=1, highlightbackground=borda
    )
    painel_estado.grid(row=1, column=0, sticky="ew", pady=(16, 14))
    bolinha = tk.Canvas(painel_estado, width=14, height=14, bg=cartao, highlightthickness=0)
    bolinha.grid(row=0, column=0, rowspan=2, padx=(0, 12))
    ponto = bolinha.create_oval(1, 1, 13, 13, fill=apagado, outline="")
    estado = tk.StringVar(value="Verificando...")
    detalhe = tk.StringVar(value=url.removeprefix("http://"))
    rotulo(painel_estado, 12, "bold", textvariable=estado, anchor="w", width=24).grid(
        row=0, column=1, sticky="w"
    )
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

    def executar(comando: list[str], aviso: str) -> None:
        nonlocal processo
        LOG.parent.mkdir(parents=True, exist_ok=True)
        # Saída num arquivo, não num pipe: o servidor fica em segundo plano e manteria o pipe aberto.
        with LOG.open("w") as saida:
            processo = subprocess.Popen(
                ["bash", *comando], stdin=subprocess.DEVNULL, stdout=saida, stderr=saida
            )
        mostrar_estado(aviso, amarelo)
        progresso.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        progresso.configure(mode="indeterminate")
        progresso.start(12)
        atualizar_botoes()
        acompanhar(time.monotonic())

    def acompanhar(inicio: float) -> None:
        nonlocal processo
        if processo is None:
            return
        codigo = processo.poll()
        if codigo is None:
            baixado = progresso_do_log(LOG)
            if baixado:
                progresso.stop()
                progresso.configure(mode="determinate", value=baixado[0])
                detalhe.set(baixado[1])
            else:
                if str(progresso["mode"]) == "determinate":
                    progresso.configure(mode="indeterminate")
                    progresso.start(12)
                detalhe.set(f"Aguarde... {time.monotonic() - inicio:.0f} s")
            janela.after(500, acompanhar, inicio)
            return
        processo = None
        progresso.stop()
        progresso.grid_remove()
        detalhe.set(url.removeprefix("http://"))
        atualizar_botoes()
        if codigo != 0:
            messagebox.showerror(
                "IA local",
                f"Não deu certo.\n\n{fim_do_log(LOG)}\n\nRegistro completo: {LOG}",
            )

    neutro = misturar(fundo, texto, 0.09)
    botoes = {
        "iniciar": botao(
            2, "▶  Iniciar modelo", lambda: executar([str(ATALHOS), "iniciar"], "Iniciando o modelo"),
            destaque, cores["sobre_destaque"], destaque,
        ),
        "abrir": botao(
            3, "Abrir chat no navegador", lambda: executar([str(ATALHOS), "abrir"], "Abrindo o chat"),
            neutro, texto, borda,
        ),
        "modelo": botao(4, "Escolher modelo...", lambda: escolher_modelo(), neutro, texto, borda),
        "parar": botao(
            5, "■  Encerrar modelo", lambda: executar([str(ATALHOS), "parar"], "Encerrando"),
            fundo, vermelho, vermelho,
        ),
    }

    rodape = tk.Frame(quadro, bg=fundo)
    rodape.grid(row=6, column=0, sticky="ew", pady=(12, 0))
    rotulo(rodape, 9, cor=apagado, text="Fechar a janela não encerra o modelo.").pack(side="left")
    janela.bind("<Escape>", lambda _e: janela.destroy())

    def escolher_modelo() -> None:
        """Mostra o que o diagnóstico achou e as opções para esta máquina; nada muda até confirmar."""
        maquina = diagnostico.coletar()
        opcoes = diagnostico.opcoes(maquina)
        tela = tk.Toplevel(janela, bg=fundo, padx=22, pady=18)
        tela.title("Escolher modelo")
        tela.resizable(False, False)
        tela.transient(janela)
        tela.bind("<Escape>", lambda _e: tela.destroy())

        rotulo(tela, 14, "bold", text="Modelo para este computador").pack(anchor="w")
        placas = ", ".join(p.nome for p in maquina.placas) or "sem placa de vídeo"
        rotulo(tela, 9, cor=apagado, text=f"{maquina.cpu}\n{maquina.ram_gib:.0f} GB de RAM, {placas}",
               justify="left").pack(anchor="w", pady=(2, 10))

        caminho = tk.StringVar(value=pasta)
        catalogados = {m.id: m for m in catalogo.carregar()}
        estilo.configure(
            "IA.Treeview", background=cartao, fieldbackground=cartao, foreground=texto, font=fonte(10),
            rowheight=30, bordercolor=borda, borderwidth=1,
        )
        estilo.configure("IA.Treeview.Heading", background=neutro, foreground=texto, font=fonte(9, "bold"))
        estilo.map(
            "IA.Treeview", background=[("selected", destaque)],
            foreground=[("selected", cores["sobre_destaque"])],
        )
        area = tk.Frame(tela, bg=fundo)
        area.pack(fill="both")
        colunas = (
            ("Modelo", 270), ("Neste computador", 130), ("Qualidade", 110), ("Memória", 75), ("Baixar", 95),
        )
        tabela = ttk.Treeview(
            area, columns=[c for c, _ in colunas], show="headings", style="IA.Treeview",
            height=min(len(opcoes), 9), selectmode="browse",
        )
        for nome, largura in colunas:
            tabela.heading(nome, text=nome, anchor="w")
            tabela.column(nome, width=largura, anchor="w", stretch=False)
        tabela.tag_configure("nao", foreground=misturar(apagado, fundo, 0.35))
        tabela.pack(side="left")
        if len(opcoes) > 9:
            barra = ttk.Scrollbar(area, command=tabela.yview)
            barra.pack(side="left", fill="y")
            tabela.configure(yscrollcommand=barra.set)
        por_id = {o.modelo: o for o in opcoes}

        def preencher(*_evento) -> None:
            """Refeita quando a pasta muda, porque "já está aqui" depende dela."""
            marcado = tabela.selection() or tuple(o.modelo for o in opcoes if o.recomendado)
            tabela.delete(*tabela.get_children())
            for o in opcoes:
                m = catalogados.get(o.modelo)
                pronto = m is not None and m.pronto(Path(caminho.get()))
                tabela.insert(
                    "", "end", iid=o.modelo, values=linha_da_tabela(o, pronto),
                    tags=("nao",) if o.situacao == "não cabe" else (),
                )
            tabela.selection_set(marcado)
            if marcado:
                tabela.focus(marcado[0])

        nota = tk.StringVar()

        def ao_escolher(_evento=None) -> None:
            o = por_id.get(next(iter(tabela.selection()), ""))
            partes = [o.nota] if o and o.nota else []
            if o and o.situacao == "apertado":
                partes.append("apertado: feche outros programas antes de iniciar")
            elif o and o.situacao == "não cabe":
                partes.append("precisa de mais memória do que este computador tem")
            nota.set(". ".join(p[0].upper() + p[1:] for p in partes))

        tabela.bind("<<TreeviewSelect>>", ao_escolher)
        rotulo(tela, 9, cor=apagado, textvariable=nota).pack(anchor="w", pady=(6, 0))
        rotulo(tela, 9, cor=apagado, text="Pasta dos arquivos").pack(anchor="w", pady=(10, 2))
        linha_pasta = tk.Frame(tela, bg=fundo)
        linha_pasta.pack(fill="x")
        tk.Entry(
            linha_pasta, textvariable=caminho, font=fonte(10), bg=cartao, fg=texto, insertbackground=texto,
            relief="flat", highlightthickness=1, highlightbackground=borda, highlightcolor=destaque,
        ).pack(side="left", fill="x", expand=True, ipady=4)

        def simples(pai: tk.Misc, nome: str, comando, base: str, frente: str) -> tk.Button:
            return tk.Button(
                pai, text=nome, command=comando, font=fonte(10, "bold"), bg=base, fg=frente, relief="flat",
                bd=0, activebackground=misturar(base, frente, 0.14), activeforeground=frente, padx=12, pady=6,
                highlightthickness=1, highlightbackground=borda, cursor="hand2",
            )

        def procurar() -> None:
            nova = filedialog.askdirectory(parent=tela, initialdir=caminho.get(), title="Pasta dos arquivos")
            if nova:
                caminho.set(nova)
                preencher()

        simples(linha_pasta, "Procurar", procurar, neutro, texto).pack(side="left", padx=(6, 0))

        def confirmar() -> None:
            nonlocal pasta
            escolhido = next(iter(tabela.selection()), "")
            if not escolhido or por_id[escolhido].situacao == "não cabe":
                messagebox.showinfo("IA local", "Escolha um modelo que caiba neste computador.", parent=tela)
                return
            pasta = caminho.get().strip() or pasta
            tela.destroy()
            executar([str(MODELO), escolhido, pasta, "--sim"], "Preparando o modelo")

        acoes = tk.Frame(tela, bg=fundo)
        acoes.pack(fill="x", pady=(14, 0))
        simples(acoes, "Usar este modelo", confirmar, destaque, cores["sobre_destaque"]).pack(side="right")
        simples(acoes, "Cancelar", tela.destroy, neutro, texto).pack(side="right", padx=(0, 6))
        preencher()
        tabela.bind("<Return>", lambda _e: confirmar())
        tabela.focus_set()
        tela.grab_set()

    def atualizar_botoes() -> None:
        ocupado = processo is not None
        for chave, inutil in (
            ("iniciar", ligado is True), ("abrir", False), ("modelo", False), ("parar", ligado is False),
        ):
            habilitar(botoes[chave], not (ocupado or inutil))

    # A consulta roda em outra linha de execução para a janela não travar.
    resposta: list[bool] = []
    consultas: list[threading.Thread] = []

    def consultar() -> None:
        nonlocal ligado
        if resposta:
            ligado = resposta.pop()
            if processo is None:
                mostrar_estado(
                    "Modelo ligado" if ligado else "Modelo desligado",
                    verde if ligado else apagado,
                )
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
    main(
        sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080",
        sys.argv[2] if len(sys.argv) > 2 else str(Path.home() / "llm"),
    )
