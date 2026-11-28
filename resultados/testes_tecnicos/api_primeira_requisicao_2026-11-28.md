# API Economiza Alagoas — primeira requisição (28/11/2026)

Notebook: `notebooks/con11_primeira_requisicao.ipynb` (executado). Card: CON-11. Teste técnico, sem coleta em volume.

## Fatos observados

- **Endpoint:** `POST https://api.sefaz.al.gov.br/sfz-economiza-alagoas-api/api/public/produto/pesquisa`, cabeçalho `appToken`. HTTPS funciona.
- **Filtro de estabelecimento obrigatório:** sem ele, a API responde 400 ("Critério de pesquisa de estabelecimento não informado"). Com `estabelecimento.municipio.codigoIBGE` funciona.
- **Campos:** `produto.{codigo, descricao, descricaoSefaz, gtin, ncm, gpc, unidadeMedida, venda.{dataVenda, valorDeclarado, valorVenda}}` e `estabelecimento.{cnpj, razaoSocial, nomeFantasia, telefone, endereco.{nomeLogradouro, numeroImovel, bairro, cep, municipio, codigoIBGE, latitude, longitude}}`. Paginação: `totalRegistros, totalPaginas, pagina, registrosPorPagina, registrosPagina, primeiraPagina, ultimaPagina`.
- **GTIN 7622300119652 (Fermento Royal 250 g), Maceió, 10 dias:** 16 lojas, 10 raízes de CNPJ, 7 descrições do estabelecimento distintas (no site, em 22/11: 15 lojas, 8 descrições). Diferenças incluem só caixa e espaços duplos ("Fermento Royal 250g", "FERMENTO ROYAL  250G"). Nenhum desses registros trouxe `descricaoSefaz`.
- **Busca "FERMENTO", Maceió, 10 dias:** 1.541 registros em 2 páginas de 1.000.
  - `descricao` do estabelecimento: 100%. `descricaoSefaz`: 80,9%. As duas iguais (ignorando caixa e espaços): 1,1%.
  - GTIN e `gpc`: 100%. O `gpc` é `50000000` em todos os registros da amostra: não serve para separar categorias.
  - `dataVenda` de 18/11 a 28/11: confirma a janela de cerca de 10 dias.
  - GTINs em 2 ou mais redes (na página 1): 28. Dos que têm `descricaoSefaz`, 23 de 23 têm uma só por GTIN; 26 de 28 têm duas ou mais descrições do estabelecimento.
- **Tempo:** cerca de 1,2 s por chamada pequena; 14,5 s e 636 KB para 1.000 registros.
- **Limites:** `registrosPorPagina` = 10 e 10.000 recusados ("fora do intervalo permitido"); 500 e 1.000 aceitos. O teste de `dias` = 30 ficou inconclusivo, porque foi enviado com `registrosPorPagina` = 10.

## Consequências para o desenho

1. **A coleta precisa iterar por município.** Maceió sozinha deu 1.541 registros de um termo em 10 dias. Decidir se a coleta fica em Maceió ou inclui outros municípios (segunda rodada testa Arapiraca).
2. **`descricaoSefaz` é um cadastro por GTIN**, não uma versão limpa da descrição de cada loja (igual em só 1,1% dos casos). Reforça a regra da proposta: fica fora dos métodos. Como auxílio à rotulação na coluna (a), tem ruído: o GTIN 7896005271964 aparece na Sefaz como "FERM FERMIX D BENTA MINI DISPLAY 22 X 10G" (embalagem de display), enquanto as lojas vendem a unidade de 10 g.
3. **Blocagem por categoria não pode usar `gpc`.** Opções: o termo de busca (como no v0) ou o `ncm`.
4. **Pares triviais:** descrições que só diferem em caixa e espaços existem entre redes. Contar e reportar à parte (já previsto para descrições idênticas).
5. **"Rede" pela raiz do CNPJ pode juntar ou separar errado.** Duas raízes diferentes trazem o mesmo código interno (2000) e a mesma descrição ("FERMENTO EM PO DONA BENTA 10G"), o que sugere o mesmo sistema ou grupo. Verificar antes de definir "redes diferentes".
6. **Descrições cortadas em 20 caracteres em pelo menos uma rede** ("FERMENTO BIOLOGICO D", "FERMENTO BIOLOGICO S").
7. **Descrição da loja pode contradizer o produto:** GTIN do Fermix (biológico) descrito como "FERMENTO EM PO DONA BENTA 10G" em duas raízes. Caso para o guia de rotulação.
8. **`unidadeMedida` sem padrão:** UN, UN0001, UNID.
9. **O coletor grava só** descrição do estabelecimento, GTIN, código interno, NCM, unidade, data e valor da venda, município e raiz do CNPJ (pseudonimizada na base derivada). Endereço, telefone, coordenadas, razão social e nome fantasia não são gravados.

## Segunda rodada

`notebooks/con11_testes_api_2.ipynb`: intervalo de `registrosPorPagina` (50, 100, 5.000, 5.001), limite de `dias` (1 e 30), página 2 sem repetição, chave `descricaoSefaz` ausente × nula, distribuição de `ncm` e `unidadeMedida`, comprimento das descrições e Arapiraca.
