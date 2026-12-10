# Changelog

Todas as mudanças relevantes deste projeto são registradas aqui.
O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/)
e o projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

### Adicionado

- Exemplo executável `examples/criterio_personalizado.py` com um critério próprio (`Par`), rodado na CI.
- Regras declarativas em JSON ou TOML via `--regras` e `carregar_regras()`, com exemplos em `examples/regras.toml` e `examples/regras.json`.
- Critério `Regex` para validar campos textuais com expressões regulares, incluindo validação do padrão na criação e mensagens de falha em português.
- Opção `--versao` na CLI, que imprime a versão instalada a partir de `__version__`.
- Opção `--formato {texto,json,markdown,csv}` no comando `lote`, com tabela Markdown pronta para colar, escape de `|` nos identificadores e CSV no formato `tipo,chave,valor`; `--json` segue como atalho.
- Opção `--saida` no comando `lote` para gravar o relatório em arquivo.
- `action.yml`: action composite que roda a inspeção no CI e publica o relatório no job summary, com workflow de exemplo usando `uses: ./`.
- Comando `validar` (`--regras`, `--delimitador`, `--json`) para conferir colunas e campos ausentes antes de rodar o lote.
- Opção `--falhar` no comando `lote`, que sai com código `1` quando há peça reprovada.
- Comando `lote` aceita JSON (lista de objetos) além de CSV, escolhido pela extensão do arquivo, com erro claro para extensão desconhecida ou JSON inválido.

### Corrigido

- CSV com ponto e vírgula (padrão do Excel em português) é lido corretamente: o separador é detectado pelo cabeçalho e pode ser forçado com `--delimitador`.
- CSV exportado do Excel (UTF-8 com BOM) mantém a coluna `identificador`; antes toda peça virava `linha-N`.
- `Peca.valor("identificador")` devolve o identificador, permitindo critérios sobre esse campo; antes devolvia `None` e reprovava toda peça.
- Comando `lote` preserva **todas** as colunas do arquivo como atributos da peça (antes só `peso`, `cor` e `comprimento` chegavam às regras), convertendo valores numéricos automaticamente.

## [0.1.0] - 2026-12-04

### Adicionado

- `Peca` com identificador e atributos livres.
- Critérios `Faixa` (numérico inclusivo) e `Conjunto` (opções permitidas).
- Protocolo `Criterio` para regras personalizadas.
- `Inspecao` que avalia todos os critérios e acumula os motivos de reprovação.
- `Armazem` com caixas de capacidade fixa, caixa aberta e caixas fechadas.
- `Relatorio` com totais, motivos por campo e uso de caixas.
- CLI `inspecao avaliar` e `inspecao lote` com saída em texto ou JSON.
- Suíte de testes com pytest e CI no GitHub Actions.

[Não lançado]: https://github.com/diegobelarmino/inspecao/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/diegobelarmino/inspecao/releases/tag/v0.1.0
