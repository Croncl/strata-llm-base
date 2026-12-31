# 0016 — O kit escolhe motor e modelo pela máquina, também na janela

- **Status:** Aceita (substitui a [0012](0012-so-nvidia-rtx.md))
- **Data:** 2026-12-28

## Contexto
O diagnóstico ([0014](0014-diagnostico-local.md)) só recomendava. Fora da NVIDIA, quem usa o kit ainda tinha de baixar e
configurar à mão. O usuário pediu que a janela mostre o que serve na máquina e deixe escolher.

## Decisão
- `diagnostico.opcoes()` lista motores e modelos com a situação em cada máquina: cabe, apertado ou não cabe.
- `bash instalar.sh modelo` baixa o llama.cpp e o modelo, confere o sha256 e troca o modelo em uso.
- O painel ganha **Escolher modelo**, que usa a mesma lista e chama o mesmo script.
- `config/modelos.json` guarda versão, tamanho e sha256 dos modelos que o kit oferece. Cada família traz as opções do
  llama.cpp só dela (o rascunho MTP, por exemplo, só serve para o Qwen4).
- Modelos do usuário ficam em `~/.config/ia-local/modelos.json`, no mesmo formato, fora do Git. Podem ser um GGUF do
  disco ou um modelo do Ollama. Um erro nesse arquivo gera aviso e não impede o kit de abrir.
- O cache de conversas do llama.cpp fica em 512 MB (`LLAMA_CACHE_MB`). O padrão, 8 GB, deixou 1 GB livre na 780M.
- `bash instalar.sh tudo` usa o Strata com NVIDIA e o llama.cpp nas outras placas. `MOTOR=` no `ia-local.env` muda isso.
- O download tenta o ModelScope e, se falhar, o Hugging Face, em 16 conexões, retomando de onde parou.

## Alternativas consideradas
- Mudar a GTT ou a BIOS pelo kit: exige senha e reinício; o diagnóstico só orienta.
- Instalar o Strata pela janela: ele mostra o instalador e pergunta no terminal ([0004](0004-instalador-oficial-conferido.md)).
- Lista de modelos dentro do código: cada modelo novo exigiria mudar programa e testes.
- Buscar a lista de modelos na internet: o que não foi conferido entraria sem revisão.

## Consequências
- O catálogo envelhece: ao trocar a versão ou um modelo, atualizar tamanho e sha256 juntos.
- Placas AMD dedicadas e Intel seguem o mesmo caminho, mas ninguém testou aqui.
