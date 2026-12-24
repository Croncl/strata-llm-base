# Ideias para os projetos que usam este servidor

O Qwen4 local conversa, escreve e programa bem, mas sozinho não lê arquivos grandes, não lembra de conversas
anteriores e não consulta a internet. Este documento reúne formas de contornar isso **em volta** do modelo.

Nada aqui está implementado no kit, exceto onde indicado. Cada ideia aceita vira uma ADR no projeto que a usar.

## A regra que organiza tudo

> O modelo lê e escreve. Quem guarda é o seu programa.

O servidor aceita 32 mil tokens por pedido, somando pergunta e resposta, e esquece tudo ao terminar. Documentos,
índices, grafos e memórias ficam em disco (SQLite, JSON). A cada pergunta, o programa escolhe o pouco que
interessa e envia só isso.

```mermaid
flowchart LR
  DOC[Documentos] --> PARTES[Partes com metadados<br/>origem, página, data]
  PARTES --> IDX[(Índice em disco<br/>palavras, vetores, relações)]
  P([Pergunta]) --> BUSCA[Busca]
  IDX --> BUSCA
  BUSCA -->|só os melhores trechos| LLM[Qwen4 no Strata]
  LLM --> CONF{A citação existe<br/>nos trechos?}
  CONF -->|sim| R([Resposta com fonte])
  CONF -->|não| N([Tenta de novo<br/>ou diz que não achou])
```

## Resumo e ordem sugerida

| # | Ideia | Resolve | Esforço |
|---|---|---|---|
| 1 | Conferir citações por código | resposta com fonte inventada | baixo |
| 2 | Processar arquivo grande em partes | arquivo que não cabe no contexto | baixo |
| 3 | Metadados em cada parte | trecho sem origem, data ou página | baixo |
| 4 | Busca por palavras e por sentido | achar o trecho certo | médio |
| 5 | Perguntas de teste com gabarito | saber se uma mudança melhorou | médio |
| 6 | Cognoia no editor | código e decisões do projeto | baixo |
| 7 | Datas de vigência | regra que mudou ou foi revogada | médio |
| 8 | Grafo de relações | ligação entre documentos diferentes | alto |
| 9 | Ferramentas no chat (MCP) | chat sem acesso a arquivos ou busca | médio |
| 10 | Aprender com o uso (como o Lapida) | instruções que falham sempre do mesmo jeito | alto |

Faça a 5 antes da 7 e da 8. Sem um gabarito não dá para saber se o trabalho maior valeu a pena.

## 1. Conferir citações por código

Numere os trechos enviados, peça a resposta em JSON com o número da fonte e o texto copiado dela, e confira no
programa se esse texto está mesmo no trecho. Se não estiver, tente mais uma vez ou responda "não encontrei".

O Strata aceita `response_format` com `json_schema` ([CONECTAR.md](CONECTAR.md)), o que garante o formato, mas
**não** que o conteúdo seja verdadeiro. Por isso a conferência fica no código. Ela prova que o trecho existe; não
prova que ele sustenta a conclusão.

## 2. Processar arquivo grande em partes

1. Extraia o texto e divida em partes que façam sentido sozinhas (seção, artigo, função).
2. Para cada parte, peça um JSON curto: resumo, nomes citados, datas, relações.
3. Grave em SQLite assim que cada parte terminar, com o hash do texto. Se parar no meio, continua de onde parou, e
   um arquivo alterado só reprocessa o que mudou.
4. Junte os resumos em níveis: partes, seções, documento.

**Tempo estimado neste notebook:** com as velocidades medidas (cerca de 350 tokens/s de leitura e 28 de geração),
uma parte de 600 tokens com resposta de 200 leva uns 9 segundos. Mil partes são perto de 2 horas e meia, com o
servidor ocupado para os outros projetos. Rode à noite e só sobre o que precisa do modelo: dividir, contar e
buscar não precisam.

Cada resumo perde informação. Guarde sempre o texto original e responda a partir dele, não do resumo.

## 3. Metadados em cada parte

Grave com o trecho: documento, versão, página, seção e data. Sem isso, "art. 21, § 2º" não diz de qual lei é. Inclua
também uma linha de contexto no próprio texto ("Trecho do capítulo 3, sobre prazos") antes de indexar.

## 4. Busca por palavras e por sentido

| Busca | Acha | Ferramenta leve |
|---|---|---|
| Por palavras (BM25) | termos exatos: "art. 642", códigos, siglas | SQLite FTS5 |
| Por sentido (embeddings) | a mesma ideia com outras palavras | modelo pequeno de embeddings, no processador |

Junte as duas listas por posição (RRF: soma de `1 / (60 + posição)`), que dispensa calibrar pesos. Um reordenador
(*reranker*) pode vir depois, se o teste mostrar ganho.

**Atenção:** o Strata não oferece `/v1/embeddings` (404 no teste). Rode o modelo de embeddings na CPU: a placa de
vídeo já está quase toda ocupada pelo Qwen4.

## 5. Perguntas de teste com gabarito

Monte 50 ou mais perguntas com a resposta e a fonte certas, revisadas por uma pessoa. Com 16 perguntas, cada erro
muda o resultado em 6 pontos, e quase toda comparação vira ruído. Inclua:

- perguntas que o acervo **não** responde (o certo é dizer "não encontrei");
- perguntas que dependem de dois documentos;
- nomes diferentes para a mesma coisa;
- perguntas com data ("o que valia em 2010?").

Meça separado: a busca trouxe o trecho certo? A resposta está certa? São problemas diferentes.

## 6. Cognoia no editor

O Cognoia monta um grafo do código e guarda decisões do projeto em disco, e responde por MCP. É a regra deste
documento aplicada a código: em vez de ler arquivos inteiros, o modelo pergunta onde algo está e lê só as linhas.
Isso importa mais aqui do que em modelos na nuvem, porque o contexto é pequeno.

**Testado em 24/12/2026** com o Qwen4, o Cline em linha de comando e uma cópia deste repositório: à pergunta "onde a
chave da API é criada?", ele consultou o Cognoia e respondeu o arquivo, a função e as linhas certas, em 69 segundos.
Foi um teste só. Custo: o primeiro pedido subiu de cerca de 3 mil para quase 8 mil tokens, um quarto do contexto,
com as instruções e ferramentas do Cognoia. O índice precisa estar em dia (`cognoia index`): com ele vazio, o modelo se
perdeu procurando em outras pastas.

Como ligar ao Cline, em cada projeto que já usa o Cognoia:

```bash
cognoia setup cline     # grava as instruções em .clinerules/cognoia.md
```

Depois, no Cline, abra **MCP Servers**, escolha configurar e acrescente:

```json
{
  "mcpServers": {
    "cognoia": {
      "command": "cognoia",
      "args": ["mcp", "--path", "/caminho/do/projeto"]
    }
  }
}
```

Essa lista do Cline vale para todos os projetos, e o caminho aponta para um só: troque-o ao mudar de projeto, ou dê
um nome a cada um (`cognoia-projeto-a`) e deixe ligado só o que estiver usando.

**Próximo passo possível:** o Cognoia também indexa documentos (`cognoia digest`, `cognoia ingest`). Vale testar se
ele já atende as ideias 2 a 4 antes de construir algo novo.

## 7. Datas de vigência

Para leis, normas, contratos e políticas: grave em cada trecho desde quando e até quando ele vale. Toda pergunta tem
uma data de referência (hoje, se não for dita), e a busca descarta o que não valia nela. Assim, "foi revogado"
vira uma resposta correta em vez de um erro.

## 8. Grafo de relações

Entidades (lei, artigo, pessoa, sistema) ligadas por relações com tipo (altera, revoga, regulamenta, depende de).
Responde o que a busca não alcança: ligações entre documentos distantes.

- Defina os tipos **antes** de extrair. Sem isso o grafo vira uma lista solta.
- Guarde em cada relação o trecho de onde ela saiu, para poder conferir.
- Relações que seguem um padrão de texto ("fica revogado o art. ...") saem melhor por regra do que pelo modelo.
- SQLite com duas tabelas (nós e relações) basta para começar.
- Um grafo com erros é pior que nenhum, porque passa confiança. Revise uma amostra.

## 9. Ferramentas no chat (MCP)

O servidor do Strata sabe usar ferramentas MCP no chat do navegador: há a opção **Use tools from MCP servers** nas
configurações do chat, e o `strata serve` aceita `--mcp-config ARQUIVO`, no formato `{"mcpServers": {...}}`. Com
isso o chat poderia consultar o Cognoia, uma pasta de documentos ou uma busca na internet.

**Não testado neste kit.** Falta descobrir como passar essa opção pelo `strata launch`, que é o que o kit usa.
Cuidados:

- as ferramentas rodam com as permissões do seu usuário: comece por ferramentas só de leitura e de uma pasta só;
- uma busca na internet envia o texto da pesquisa para fora do computador;
- cada ferramenta ocupa contexto, mesmo sem uso.

## 10. Aprender com o uso (como o Lapida)

O Lapida registra quando uma *skill* do Claude Code funciona, falha ou é corrigida, propõe mudanças e testa antes de
aplicar, sempre com aprovação. Hoje ele é feito para o Claude Code e **não** funciona direto com o Strata ou o Cline.
Há dois usos possíveis:

- **O método, em qualquer projeto:** registre o tipo de falha (JSON inválido, fonte errada, resposta corrigida pelo
  usuário), guarde exemplos sintéticos, mude a instrução e só troque se ela passar nos testes da ideia 5.
- **O Qwen4 como avaliador:** estudar se o Lapida poderia usar a API local para rodar os casos de teste sem custo.
  Exige mudança no Lapida, e um modelo menor julga pior: compare com avaliações humanas antes de confiar.

Registre só a categoria da falha e uma nota curta. Não guarde trechos de conversa nem dados pessoais.

## Memória de conversa: com cuidado

Guardar preferências ajuda num assistente pessoal. Num assistente que responde com base em documentos, use o
histórico só para entender a pergunta ("e o prazo?" vira "qual o prazo do benefício X?"), nunca como fonte.

## Por onde começar

1. Escolha **um** projeto e escreva as 10 primeiras perguntas de teste.
2. Faça as ideias 1, 2 e 3 com SQLite e a API do Strata.
3. Meça, amplie o gabarito e só então decida entre 4, 7 e 8.
