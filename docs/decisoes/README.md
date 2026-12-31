# Registros de decisão (ADR)

Uma decisão por arquivo: contexto, decisão, alternativas e consequências. Para mudar uma decisão, crie
uma ADR nova que **substitui** a antiga e marque a antiga como `Substituída por NNNN`. Não reescreva a história.

| # | Decisão | Status |
|---|---|---|
| [0001](0001-strata-com-qwen4-compact.md) | Strata como motor e Qwen4-35B-A3B Compact v3 como modelo | Aceita |
| [0002](0002-kit-em-shell-legivel.md) | Kit em scripts shell legíveis, sem executável binário | Aceita |
| [0003](0003-so-localhost-e-chave.md) | Servidor só em 127.0.0.1, sempre com chave em arquivo fora do repositório | Aceita |
| [0004](0004-instalador-oficial-conferido.md) | Instalador só do repositório oficial, conferido e lido antes de executar | Aceita |
| [0005](0005-driver-580-troca-manual.md) | Driver NVIDIA 580.65+, trocado à mão com volta atrás documentada | Aceita |
| [0006](0006-medicao-stdlib-csv.md) | Medição de velocidade só com a biblioteca padrão, gravada em CSV | Aceita |
| [0007](0007-modelo-no-disco-do-sistema.md) | Arquivos do modelo na pasta padrão do Strata, fora do disco exFAT | Aceita |
| [0008](0008-voice2prompt-pela-api-openai.md) | voice2prompt fala com o Strata pela API da OpenAI | Aceita |
| [0009](0009-base-compartilhada-por-varios-projetos.md) | Kit como base compartilhada: um servidor, vários projetos | Aceita |
| [0010](0010-cline-no-vscodium-e-vscode.md) | Cline como integração com o VSCodium e o VS Code | Aceita |
| [0011](0011-instalador-unico-e-atalhos.md) | Um comando para tudo, atalhos no menu e início automático opcional | Aceita |
| [0012](0012-so-nvidia-rtx.md) | O kit atende só NVIDIA RTX | Substituída pela 0016 |
| [0013](0013-painel-na-area-de-trabalho.md) | Ícone na área de trabalho com janela em tkinter | Aceita |
| [0014](0014-diagnostico-local.md) | Diagnóstico local que recomenda o motor, sem instalar | Aceita |
| [0015](0015-llamacpp-em-placa-amd.md) | llama.cpp como segundo motor, para a Radeon 780M | Aceita |
| [0016](0016-escolha-do-modelo-pela-maquina.md) | O kit escolhe motor e modelo pela máquina, também na janela | Aceita |
