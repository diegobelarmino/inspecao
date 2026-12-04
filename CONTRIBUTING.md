# Contribuindo

Obrigado pelo interesse. Este projeto é pequeno de propósito e aceita contribuições de qualquer tamanho — inclusive correções de texto.

## Ambiente

```bash
git clone https://github.com/diegobelarmino/inspecao
cd inspecao
python -m venv .venv
```

Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

```bash
pip install -e ".[dev]"
```

## Antes de abrir o PR

```bash
ruff check .
ruff format --check .
pytest
```

Os três rodam na CI em Python 3.10 a 3.13, e também no Windows. Se algo passar localmente e falhar na CI, abra uma issue.

## O que tem mais chance de ser aceito

- Correção de bug com teste que reproduz o problema
- Melhoria de mensagem de erro ou de documentação
- Novo `Criterio` que resolva um caso real (diga qual)
- Suporte a formatos de entrada além de CSV

## O que conversar antes

Abra uma issue antes de trabalhar em:

- mudança na API pública (`Peca`, `Inspecao`, `Armazem`, `Relatorio`)
- novas dependências (a meta é continuar sem nenhuma em runtime)
- renomear conceitos do domínio (peça, caixa, critério)

## Estilo

- Código, docstrings e mensagens em português
- Type hints em toda função pública
- Dataclasses `frozen` para valores
- Mensagens de erro que dizem o que aconteceu e qual era o esperado
- Sem dependências de runtime

## Commits

Use mensagens curtas no imperativo, com prefixo quando ajudar:

```text
corrige contagem de caixas usadas
adiciona criterio de peso minimo
docs: explica formato do CSV
```

## Licença

Ao contribuir você concorda que sua contribuição é licenciada sob a MIT, como o restante do projeto.
