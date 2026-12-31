# 0012 — O kit atende só NVIDIA RTX

- **Status:** Substituída pela [0016](0016-escolha-do-modelo-pela-maquina.md)
- **Data:** 2026-12-24

## Contexto
O usuário perguntou se o kit serve numa máquina com Radeon 780M. O Strata tem suporte experimental a ela, só no Linux e
compilando o motor.

## Decisão
- O kit continua só para NVIDIA RTX no Linux. O `verificar` para em outras placas, mostra qual foi encontrada e aponta
  `docs/PLACAS.md`, que resume o que o Strata aceita e as alternativas.

## Alternativas consideradas
- Compilar o motor para a 780M pelo kit: não há máquina para testar, e o próprio Strata relata reinícios da placa.
- Liberar as Radeon com motor pronto: provável de funcionar, mas ninguém testou com este kit. Revisar quando houver uma.

## Consequências
- Projetos que seguem `docs/CONECTAR.md` não dependem da placa: podem usar outro servidor com a API da OpenAI.
