# Acompanhamento do TCC

Atualizado em 28/11/2026. O status das tarefas fica no Linear (projeto P-CON-6, cards CON-5 a CON-31).

## Linha do tempo

| Data | O que aconteceu |
|---|---|
| 19/11/2026 | O Prof. Rangel recomendou o tema de normalização de produtos de cupons fiscais (origem: projeto PreçoBom) |
| 21/11/2026 | Proposta v1 enviada ao orientador (`docs/proposta/proposta_v1_enviada_2026-11-21.pdf`) |
| 21/11/2026 | Primeira revisão adversarial (Fable) → rascunho da v2 |
| 22/11/2026 | Teste do site Economiza Alagoas: descrições são as originais de cada loja (Fermento Royal 250g: 15 lojas, 8 descrições). Pedido de token enviado a api@sefaz.al.gov.br |
| 22–23/11/2026 | Teste com 6 cupons de SP (4 redes): EAN só aparece em 1 rede; nenhum produto idêntico entre redes |
| 23/11/2026 | Testes do LLM no Colab (v1 a v3); segunda revisão adversarial (Fable); v2 atualizada |
| 23/11/2026 | Coleta pelo site (8 buscas, 13.694 linhas) e conjunto de desenvolvimento v0 (380 pares) |
| 24/11/2026 | Resposta do orientador à v1. Token da API recebido; a Sefaz-AL confirma que os dados são públicos e podem ser usados para fins acadêmicos e comerciais, que a API traz a descrição do estabelecimento e, quando existe, a da Sefaz, e que os preços cobrem os últimos 10 dias. Terceira revisão adversarial (Fable). O v0 passa a ser só piloto |
| 28/11/2026 | 7º cupom de SP (5ª rede): a consulta pública da NFC-e mostra o CPF do consumidor sem máscara |
| 28/11/2026 | Formulação da abstenção invertida (cobertura fixa, ver abaixo); quarta revisão adversarial (Fable); proposta v2 enviada ao orientador |
| 28/11/2026 | Proposta v2 enviada: `docs/proposta/proposta_v2_enviada_2026-11-28.pdf` |
| 28/11/2026 | Primeira requisição à API (CON-11): filtro de município obrigatório; `descricaoSefaz` em 80,9% e igual à da loja em 1,1%; `gpc` não separa categorias; 1.541 registros de "FERMENTO" em Maceió em 10 dias. Detalhes em `resultados/testes_tecnicos/api_primeira_requisicao_2026-11-28.md` |
| 28–29/11/2026 | DNS do domínio sefaz.al.gov.br fora do ar na noite de 28/11. Segunda rodada em 29/11: máximo de 5.000 registros por página, `dias` até 10, paginação instável (45 repetidos entre as páginas), NCM separa categorias e o termo não, Arapiraca acrescenta 72 raízes de CNPJ. Detalhes em `resultados/testes_tecnicos/api_segunda_rodada_2026-11-29.md` |

## Decisões fechadas (proposta v2, enviada em 28/11/2026)

Substituem as decisões de 23/11.

- Fonte única: API pública do Economiza Alagoas. Coleta em volume só depois da confirmação do orientador sobre o CEP (CON-31). Os métodos usam só a descrição do estabelecimento; a descrição da Sefaz não entra em blocagem, candidatos, atributos, prompts nem exemplos.
- Três famílias de métodos nas hipóteses (textual com regras, embeddings, LLM local); regressão logística como método secundário, fora das hipóteses confirmatórias.
- LLM: Qwen2.5 3B float16 e 7B 4 bits na T4 do Colab gratuito, prompt binário "Sim"/"Não", média das log-odds nas duas ordens, até duas variantes de prompt. Configurações em GPU paga ficam fora.
- Política com um único limiar: aceitar como mesmo produto ou enviar para revisão. Sem limiar baixo, função de custo nem decisão automática de "diferente".
- H1: F1 de embeddings e LLM maior que o do textual; limiar que maximiza F1 no desenvolvimento.
- H2: com a cobertura dos positivos fixada em C no pré-registro, taxa de aceitação indevida nos negativos difíceis de embeddings e LLM menor que a do textual. O limiar confirmatório é o quantil dos escores dos positivos do teste, recalculado em cada réplica do bootstrap; o limiar do desenvolvimento é análise de transferência.
- Critério: quatro comparações (H1a, H1b, H2a, H2b), valor-p bilateral por bootstrap pareado por grupo, Holm a 5%, com o sinal previsto.
- E3 (descritiva): risco fixo α de 5% e 10% sobre a taxa de aceitação indevida, limite superior unilateral de Clopper-Pearson com a grade dividida.
- Grupo = marca, em todas as categorias (divisão, limite de pares e bootstrap).
- Estratos: positivos pelo código de barras, negativos difíceis com mesma marca e categoria e códigos diferentes, negativos aleatórios. Negativo difícil rotulado como mesmo produto sai do estrato.
- Segundo avaliador e re-rotulação em 150 pares do desenvolvimento, com kappa de Cohen.
- A rotulação é feita pela autora, não por um modelo.
- Orçamento zero; ambiente de experimentos: Google Colab.

## Pendências

- Resposta do orientador à v2, sobretudo o CEP, até 04/12 (CON-31).
- 50 pares do piloto v0 com tempo cronometrado (CON-26).
- Primeira requisição à API e coletor (CON-11); definir onde o coletor roda durante a viagem (06–09/12).
- Pré-registro: valor de C, α, grade, número mínimo de grupos (CON-18).
