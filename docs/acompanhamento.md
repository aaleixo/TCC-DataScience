# Acompanhamento do TCC

Atualizado em 13/12/2026. O status das tarefas fica no Linear (projeto P-CON-6, cards CON-5 a CON-37).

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
| 29/11/2026 | Orientador aprova a v2 e libera a coleta pela API (dispensa de CEP, Res. CNS 510/2016). Coleta 1 na configuração original (23 termos); CAFE e OLEO saem por passarem de 22 mil registros em Maceió; os termos acima de 5.000 registros passam a usar janela de 5 dias |
| 29/11–13/12/2026 | Coletas em 29/11, 02/12, 05/12, 08/12 (extra), 10/12 e 13/12, manuais no Colab (`coleta/coletor_economiza_al.ipynb`). Base consolidada (só no Drive): 384.747 vendas únicas, 19/11 a 13/12, 3.545 lojas, 3.044 raízes de CNPJ |
| 13/12/2026 | Conferência dos 11 arquivos (`scripts/con15_medicao_ncm.py`): mesmo formato em todos; 18.732 vendas vindas só de CAFE/OLEO (execução truncada de 29/11) saem da população |
| 13/12/2026 | A API busca nas duas descrições, de forma frouxa: em 38% das vendas só a descrição da Sefaz contém o termo (`scripts/con15_campo_da_busca.py`). O termo de busca não pode ser bloco |
| 13/12/2026 | NCM declarado pela loja tem muito ruído; bloquear por ele perde 15–21% dos pares positivos. Bloco decidido: NCM de 4 dígitos modal do GTIN (`scripts/con15_ncm_modal.py`) |

## Decisões de 13/12/2026 (montagem da população, CON-15)

- Bloco (categoria) = NCM de 4 dígitos modal do GTIN, calculado sobre todas as vendas do GTIN; desempate pelo menor código. Os positivos ficam no mesmo bloco por construção. 129 blocos; 117,8 milhões de pares entre redes. Concordância do NCM4 modal nos GTINs em 2+ redes: p10 = 84,6% (NCM8: 71,4%).
- O termo de busca é só o recorte da coleta: a API usa também a descrição da Sefaz, então ele não define bloco nem estrato.
- Exclusões: vendas vindas só de CAFE/OLEO; GTIN inválido; GTIN com prefixo 2 (uso interno); GTIN só com NCM zerado.
- Unidade: item = rede (raiz do CNPJ) × descrição × GTIN. 63.196 itens; 2.876 GTINs em 2+ redes; 2,8 milhões de pares positivos, concentrados em poucos GTINs → limite de pares por grupo e por GTIN.
- Amostragem: com limite por grupo, a amostra não é aleatória simples dentro do estrato; sorteio por estrato × grupo, com π = n/N guardado por par.
- Limitações a declarar: 44 GTINs com categoria decidida com menos de 50% de concordância no NCM8; 81 blocos com menos de 20 itens; só itens com GTIN válido (fora 34.675 linhas, 9,5%); o bloco usa o GTIN, que os métodos não veem; vendas de 19–23/11 de MACARRAO, LEITE EM PO, AMACIANTE e CREME DENTAL em Maceió vêm de recorte truncado.
- Em avaliação: grupo ("marca") pelo prefixo de 7 dígitos do GTIN × bloco, sem texto (`scripts/con15_grupo_marca.py`).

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

- Regra do grupo ("marca"): texto ou prefixo do GTIN (CON-13); bloqueia os negativos difíceis e a divisão.
- Estratos, divisão por grupo e sorteio com π por par (CON-15).
- Pré-registro: C, α, grade, número mínimo de grupos, limite por grupo e por GTIN, regra de blocagem (CON-18).
