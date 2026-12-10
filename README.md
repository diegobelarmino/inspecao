# inspecao

[![CI](https://github.com/diegobelarmino/inspecao/actions/workflows/ci.yml/badge.svg)](https://github.com/diegobelarmino/inspecao/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/inspecao.svg)](https://pypi.org/project/inspecao/)
[![Downloads](https://img.shields.io/pypi/dm/inspecao.svg)](https://pypi.org/project/inspecao/)
[![Python](https://img.shields.io/pypi/pyversions/inspecao.svg)](https://pypi.org/project/inspecao/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Inspeção de peças com regras declarativas, armazenamento em caixas e relatório — sem dependências.

A ideia é simples: você descreve o que é uma peça aprovada, o pacote aplica as regras, **coleta todos os motivos de reprovação** (não para no primeiro erro), guarda as aprovadas em caixas com capacidade fixa e fecha o relatório.

## Instalação

```bash
pip install inspecao
```

Requer Python 3.10+.

## Uso rápido

```python
from inspecao import Armazem, Conjunto, Faixa, Inspecao, Peca, Relatorio

inspecao = Inspecao(
    [
        Faixa("peso", 95, 105, unidade="g"),
        Conjunto("cor", {"azul", "verde"}),
        Faixa("comprimento", 10, 20, unidade="cm"),
    ]
)

peca = Peca("QL-001", peso=100, cor="Azul", comprimento=15)
resultado = inspecao.avaliar(peca)

resultado.aprovado  # True
resultado.motivos  # ()
```

Uma peça reprovada acumula todos os problemas:

```python
reprovada = inspecao.avaliar(Peca("QL-015", peso=110, cor="amarela", comprimento=25))
reprovada.campos_reprovados
# ('peso', 'cor', 'comprimento')
print("\n".join(reprovada.motivos))
# Peso de 110 g fora da faixa de 95 g a 105 g.
# Cor 'amarela' não permitido. Aceitos: azul, verde.
# Comprimento de 25 cm fora da faixa de 10 cm a 20 cm.
```

O identificador também é um campo avaliável: `Peca.valor("identificador")` devolve o identificador, o que permite critérios como `Regex("identificador", r"QL-\d{3}")`.

## Armazenamento em caixas

```python
armazem = Armazem(capacidade=10)

for numero in range(1, 13):
    evento = armazem.adicionar(Peca(f"QL-{numero:03d}", peso=100))
    if evento.fechou:
        print(f"caixa {evento.caixa.numero} fechou com {evento.caixa.ocupacao} peças")

armazem.caixas_fechadas  # (Caixa(numero=1, ...),)
armazem.caixa_aberta  # Caixa(numero=2, ocupacao=2)
armazem.caixas_usadas  # 2
```

## Relatório

```python
relatorio = Relatorio.de(inspecao.avaliar_lote(pecas), armazem)
relatorio.como_dict()
# {'total': 16, 'aprovadas': 12, 'reprovadas': 4,
#  'por_motivo': {'comprimento': 2, 'cor': 2, 'peso': 2},
#  'reprovadas_pecas': ['QL-016', 'QL-015', ...],
#  'caixas_fechadas': 1, 'caixas_usadas': 2}
```

## Linha de comando

```bash
inspecao avaliar --id QL-001 --peso 100 --cor azul --comprimento 15
# QL-001: aprovada

inspecao lote pecas.csv --capacidade 10
# Total: 3
# Aprovadas: 1
# ...
```

Para conferir a versão instalada (útil em bug report):

```bash
inspecao --versao
# inspecao 0.1.0
```

O comando `lote` aceita CSV (colunas `identificador,peso,cor,comprimento`) ou JSON — uma lista de objetos, escolhida pela extensão do arquivo. O separador do CSV é detectado pelo cabeçalho (`,` , `;` ou tabulação), e `--delimitador ,`/`--delimitador ";"` força um valor. O comando `avaliar` sai com código `1` quando a peça é reprovada, o que permite usar em pipeline.

```bash
inspecao lote pecas.csv --json --quieto | jq .reprovadas
```

```json
[
  { "identificador": "QL-001", "peso": 100, "cor": "azul", "comprimento": 15 },
  { "identificador": "QL-002", "peso": 80, "cor": "azul", "comprimento": 15 }
]
```

```bash
inspecao lote pecas.json --quieto
# Total: 2
# Aprovadas: 1
# ...
```

Para colar o resumo em issue, PR ou ata, use `--formato markdown` (identificadores com `|` são escapados):

```bash
inspecao lote pecas.csv --formato markdown --quieto
```

```markdown
| Métrica | Valor |
| --- | --- |
| Total | 3 |
| Aprovadas | 1 |
| Reprovadas | 2 |
| Peças reprovadas | A\|B, QL-003 |
| Caixas fechadas | 0 |
| Caixas usadas | 1 |

| Motivo | Peças |
| --- | --- |
| comprimento | 1 |
| peso | 1 |
```

Os formatos disponíveis são `texto` (padrão), `json`, `markdown` e `csv`; `--json` continua valendo como atalho de `--formato json`.

Para gravar em arquivo em vez de imprimir, use `--saida`:

```bash
inspecao lote pecas.csv --formato markdown --quieto --saida relatorio.md
```

O formato `csv` sai com as colunas `tipo,chave,valor`, uma linha por métrica e uma por motivo — direto para planilha:

```csv
tipo,chave,valor
metrica,total,3
metrica,aprovadas,1
metrica,reprovadas,2
metrica,pecas_reprovadas,QL-002
metrica,caixas_fechadas,0
metrica,caixas_usadas,1
motivo,peso,1
motivo,comprimento,1
```

Para usar em CI, `--falhar` sai com código `1` quando houver peça reprovada (sem a flag, o comando sempre sai com `0`):

```bash
inspecao lote pecas.csv --quieto --falhar
```

### Conferir o arquivo antes

`validar` é o dry-run: lê o arquivo, mostra as colunas e informa, para cada campo exigido pelas regras, quantas peças não têm o campo.

```bash
inspecao validar pecas.csv --regras regras.toml
# Arquivo: pecas.csv
# Peças: 3
# Colunas (5): comprimento, cor, identificador, lote, peso
# Todas as regras encontram seus campos em todas as peças.
```

Sai com `0` quando está tudo coberto, `1` quando falta campo em alguma peça e `2` em erro de leitura. `--json` devolve o mesmo resumo estruturado.

## Regras declarativas em arquivo

As regras embutidas (peso, cor e comprimento) são só o padrão. Para inspecionar outro domínio, aponte `--regras` para um JSON ou TOML:

```bash
inspecao lote pecas.csv --regras examples/regras.toml --quieto
inspecao avaliar --id QL-001 --peso 100 --cor azul --comprimento 15 --regras examples/regras.json
```

```toml
[[criterios]]
tipo = "faixa"
campo = "peso"
minimo = 95
maximo = 105
unidade = "g"
rotulo = "Peso"

[[criterios]]
tipo = "conjunto"
campo = "cor"
permitidos = ["azul", "verde"]

[[criterios]]
tipo = "regex"
campo = "lote"
padrao = "LOT-\\d{3}"
```

| `tipo` | Campos obrigatórios | Opcionais |
| --- | --- | --- |
| `faixa` | `campo`, `minimo`, `maximo` | `unidade`, `rotulo` |
| `conjunto` | `campo`, `permitidos` | `rotulo` |
| `regex` | `campo`, `padrao` | `rotulo` |

Toda coluna do CSV/JSON vira atributo da peça. Valores numéricos são convertidos automaticamente (`55` vira `55.0`, `1,5` vira `1.5`), então uma regra `faixa` funciona em qualquer coluna numérica. Arquivos `.toml` exigem Python 3.11+ (`tomllib`); `.json` funciona em todas as versões suportadas.

No código, o mesmo carregamento está disponível como `carregar_regras("regras.toml")`.

## Regras da CLI padrão

| Campo | Regra |
| --- | --- |
| `peso` | entre 95 g e 105 g (inclusive) |
| `cor` | `azul` ou `verde`, sem diferenciar maiúsculas |
| `comprimento` | entre 10 cm e 20 cm (inclusive) |

Na API Python as regras são suas: `Faixa`, `Conjunto`, `Regex` ou qualquer objeto que implemente o protocolo `Criterio`.

### Validar texto com expressões regulares

```python
from inspecao import Inspecao, Peca, Regex

inspecao = Inspecao([Regex("codigo", r"^QL-\d{3}$", rotulo="Código")])
inspecao.avaliar(Peca("P1", codigo="QL-001")).aprovado  # True
```

O padrão precisa corresponder ao campo inteiro. Valores ausentes, vazios ou não textuais são reprovados; um padrão inválido gera `ValueError` ao criar o critério.

## Critérios personalizados

O exemplo completo e executável está em [`examples/criterio_personalizado.py`](examples/criterio_personalizado.py):

```bash
python examples/criterio_personalizado.py
# QL-001: aprovada
# QL-002: reprovada
#   - peso precisa ser par, recebido 101.
```

```python
from inspecao import Falha


class Par:
    """Exige que o campo seja um número par."""

    def __init__(self, campo: str) -> None:
        self.campo = campo

    def avaliar(self, valor):
        if valor is None or valor % 2:
            return Falha(self.campo, valor, f"{self.campo} precisa ser par.")
        return None
```

Um critério precisa apenas de `campo` e `avaliar`: devolva `None` quando a peça passa e uma `Falha` com a mensagem em português quando não passa. A mensagem é o que aparece em `Resultado.motivos` e no relatório.

## GitHub Action

O repositório é também uma action composite: instala o pacote a partir do próprio repo e roda `lote --falhar`, publicando o relatório no *job summary*.

```yaml
jobs:
  inspecionar:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - uses: diegobelarmino/inspecao@main
        with:
          arquivo: pecas.csv
          regras: regras.toml
          formato: markdown
```

| Entrada | Obrigatória | Padrão |
| --- | --- | --- |
| `arquivo` | sim | — |
| `regras` | não | regras embutidas da CLI |
| `formato` | não | `markdown` |
| `saida` | não | arquivo temporário do runner |
| `delimitador` | não | detectado pelo cabeçalho |

O job falha quando alguma peça é reprovada. Como o exemplo fica no próprio repo, ele é usado como teste em [`.github/workflows/action.yml`](.github/workflows/action.yml).

## Documentação

- [CONTRIBUTING.md](CONTRIBUTING.md) — como rodar os testes e enviar mudanças
- [CHANGELOG.md](CHANGELOG.md) — histórico de versões
- [SECURITY.md](SECURITY.md) — como reportar vulnerabilidades

## Contribuindo

Projeto pequeno, contribuição bem-vinda. As tarefas abertas para começar estão em
[`good first issue`](https://github.com/diegobelarmino/inspecao/labels/good%20first%20issue).

Abra uma issue antes de mexer na API pública (`Peca`, `Inspecao`, `Armazem`, `Relatorio`).

## Licença

MIT — veja [LICENSE](LICENSE).
