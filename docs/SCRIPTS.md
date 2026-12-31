# Scripts

- `scripts/instalar_strata.sh` — instala ou atualiza o Strata pela forma segura (baixa, mostra o sha256 e o conteúdo, e só executa com confirmação).
- `scripts/verificar.sh` — pré-verificação do computador (CPU, RAM, GPU etc.); não muda nada no sistema.
- `scripts/strata.sh` — inicia e controla o Strata em 127.0.0.1 e com chave: `plano | iniciar | reiniciar | parar | estado | chave | comando`.
- `scripts/testar.sh` — testes automáticos do plano: `motor | velocidade [rótulo] | seguranca | gpu-log`.
- `scripts/editor.sh` — liga o VSCodium ou o VS Code ao Strata pela extensão Cline (`--substituir` troca a configuração existente).
- `scripts/atalhos.sh` — cria atalhos no menu e na área de trabalho, painel e início automático: `criar | area | painel | remover | autoiniciar | nao-autoiniciar | abrir | iniciar | parar`.
- `scripts/tudo.sh` — instala e testa tudo, na ordem; pode rodar de novo, o que já está pronto é pulado.
- `scripts/lib.sh` — funções comuns (`ok`, `aviso`, `falha`, `morrer`, `carregar_conf` etc.), carregada pelos demais scripts com `. "$(dirname "$0")/lib.sh"`; não é executada diretamente.