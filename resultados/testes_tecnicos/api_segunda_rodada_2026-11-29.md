# API Economiza Alagoas — segunda rodada de testes (29/11/2026)

Notebook: `notebooks/con11_testes_api_2.ipynb`. Card: CON-11. Na noite de 28/11 o DNS de todo o domínio sefaz.al.gov.br ficou fora do ar; voltou na manhã de 29/11.

## Fatos

- **registrosPorPagina:** 50, 100, 500, 1.000 e 5.000 aceitos; 10 e 5.001 recusados. Mínimo entre 11 e 50; máximo 5.000.
- **dias:** 1 e 10 aceitos; 30 recusado ("Período da pesquisa fora do intervalo permitido"). Com `dias` = 1, consultado às 11h49 de 29/11, as vendas iam de 28/11 16h20 a 29/11 05h05 (UTC).
- **Paginação instável:** "FERMENTO" em Maceió, 10 dias: `totalRegistros` = 1.542 nas duas páginas (1.000 + 542), mas 45 registros da página 2 repetem registros da página 1. Como o total não mudou entre as chamadas, a ordenação não é estável, e cerca de 45 registros não vieram em nenhuma das páginas.
- **`descricaoSefaz`:** a chave falta em 376 de 1.542 registros (24,4%); quando existe, nunca vem vazia.
- **`gpc`:** 50000000 em 1.499 registros; o resto se divide entre 0, 53000000, 47000000 e 79000000. Não serve para blocagem.
- **`ncm`:** 21023000 (776), 11010010 (363), 21021090 (305), 21069090 (11), 00000000 (10), 33043000 (8), 21069029 (5), 04061090 (4). A busca "FERMENTO" traz outra categoria (NCM 11010010, farinha de trigo, provavelmente "com fermento") em 24% dos registros.
- **`unidadeMedida`:** UN, UN0001, UND, UND9, UNID, CX, Un, PC.
- **Comprimento da descrição:** 20 caracteres é o mais comum (155 registros), sinal de corte fixo em pelo menos uma rede; 40 também aparece com frequência (73).
- **GTINs:** 77 distintos, 56 em 2 ou mais lojas.
- **Tempo:** 17 s por página de 1.000 registros; cerca de 2,5 s para chamadas pequenas.
- **Arapiraca, "FERMENTO", 10 dias:** 412 registros, 92 lojas, 72 raízes de CNPJ, 58 GTINs, 39 deles também vistos em Maceió.

## Consequências para o coletor e para a base

1. **Não paginar.** Pedir até 5.000 registros numa chamada. Se `totalRegistros` passar de 5.000, dividir a consulta (termo mais específico ou outro recorte) até caber numa página.
2. **Deduplicar** por (CNPJ, código interno, dataVenda, valorVenda) ao juntar coletas.
3. **Blocagem pelo NCM**, não pelo termo de busca: o termo mistura categorias. Registrar NCM 00000000 e casos sem NCM à parte.
4. **Tratar `descricaoSefaz` como chave opcional.** Ela continua fora dos métodos.
5. **Incluir Arapiraca** (2.700.300) além de Maceió: mais lojas e raízes de CNPJ por registro, e 67% dos GTINs aparecem nas duas cidades.
6. **Frequência:** rodar a cada 3 dias com `dias` = 10, com sobreposição, cobre a janela mesmo com falhas de um ou dois ciclos.
7. **Tolerar indisponibilidade:** registrar falha, tentar no ciclo seguinte e avisar se um dia inteiro passar sem chamada bem-sucedida.
