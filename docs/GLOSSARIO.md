# Glossário

- **Strata** — motor de inferência usado nas placas NVIDIA; divide o modelo entre a VRAM e a RAM e é o motor padrão em máquinas com RTX.
- **llama.cpp** — motor de inferência usado nas demais placas (como as AMD/Intel, com Vulkan); é o mais simples de instalar e o que está em uso hoje nas Radeon.
- **tok/s** — tokens por segundo; métrica de velocidade do motor, medida pelo script de benchmark junto com o tempo até o primeiro token.
- **VRAM** — memória da placa de vídeo; quanto maior, maior o modelo que o Strata ou o llama.cpp consegue carregar sem dividir com a RAM.
- **tudo** — script do projeto que confere o computador, instala o motor certo para a placa (Strata em NVIDIA, llama.cpp nas outras), baixa o modelo, inicia e testa.