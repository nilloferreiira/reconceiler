# core/parsers

## Propósito
Detectar estruturas tabulares dentro de uma `Sheet` — cabeçalhos, limites e múltiplas tabelas por aba.

## Responsabilidades
- `header_detector.py` — heurísticas para encontrar a linha de cabeçalho; retorna índice ou `None`.
- `table_parser.py` — implementa `TableParser`; extrai lista de `Table` de uma `Sheet`.

## Não-responsabilidades
- Leitura de XLSX → `core/excel/`.
- Validação do conteúdo das tabelas → `core/validators/`.

## API pública
- `HeaderDetector`
- `ExcelTableParser` (implementa `TableParser`)

## Padrões
- `header_detector` usa heurísticas: primeira linha não-vazia com maioria texto, sem numéricos puros.
- `table_parser` delimita tabela até primeira linha totalmente vazia; suporta múltiplas tabelas por aba.
- Nunca lança exceção por sheet sem tabela — retorna lista vazia.

## Dependências permitidas
`core/domain/*` e stdlib. Proibido: pandas, openpyxl diretamente (recebe entidades já convertidas).

## Testes
`tests/unit/core/parsers/`. Cobertura mínima: 85%.
