# AGENTS.md

Instruções para agentes de código (OpenCode, Claude Code, Cursor, Copilot) que trabalharem neste repositório.

## Comandos

```bash
pip install -e ".[dev]"   # instala com dependências de desenvolvimento
pytest                    # testes
ruff check .              # lint
ruff format .             # formata
python -m build           # gera dist/
```

## Regras do projeto

- **Zero dependências de runtime.** Não adicione bibliotecas ao pacote; se precisar, justifique em issue antes.
- Código, docstrings, mensagens de erro e documentação em **português**.
- Type hints em toda função pública; `from __future__ import annotations` no topo.
- Valores são imutáveis: `@dataclass(frozen=True, slots=True)`, `MappingProxyType` para mapeamentos expostos.
- Mudança de comportamento exige teste. Testes ficam em `tests/test_<modulo>.py`.
- Mantenha a API pública em `src/inspecao/__init__.py` sincronizada com `__all__`.

## Estrutura

```text
src/inspecao/
  criterios.py   # Faixa, Conjunto, Falha, protocolo Criterio
  peca.py        # Peca
  inspecao.py    # Inspecao, Resultado
  armazem.py     # Armazem, Caixa, Evento
  relatorio.py   # Relatorio
  cli.py         # argparse: avaliar, lote, validar
tests/           # pytest, sem mocks: valores reais
```

## Antes de concluir uma tarefa

Rode `pytest` e `ruff check .`. Se alterou comportamento documentado, atualize `README.md` e `CHANGELOG.md` na seção `[Não lançado]`.
