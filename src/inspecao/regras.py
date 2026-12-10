"""Carregamento de regras declarativas a partir de arquivo JSON ou TOML.

Formato (os mesmos campos dos critérios em Python):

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
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .criterios import Conjunto, Criterio, Faixa, Regex

TIPOS = ("faixa", "conjunto", "regex")

FORMATO_JSON = ".json"
FORMATO_TOML = ".toml"


def _texto(dados: Mapping[str, Any], chave: str) -> str:
    valor = dados.get(chave)
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"'{chave}' precisa ser texto não vazio.")
    return valor.strip()


def _opcional(dados: Mapping[str, Any], chave: str) -> str | None:
    valor = dados.get(chave)
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise ValueError(f"'{chave}' precisa ser texto.")
    return valor


def _numero(dados: Mapping[str, Any], chave: str) -> float:
    valor = dados.get(chave)
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"'{chave}' precisa ser numérico.")
    return float(valor)


def _criterio_de_dict(dados: Any) -> Criterio:
    if not isinstance(dados, Mapping):
        raise ValueError("precisa ser um objeto.")
    tipo = str(dados.get("tipo") or "").strip().casefold()
    if tipo not in TIPOS:
        raise ValueError(f"'tipo' precisa ser um de: {', '.join(TIPOS)}.")
    campo = _texto(dados, "campo")
    rotulo = _opcional(dados, "rotulo")

    if tipo == "faixa":
        return Faixa(
            campo,
            _numero(dados, "minimo"),
            _numero(dados, "maximo"),
            unidade=_opcional(dados, "unidade") or "",
            rotulo=rotulo,
        )
    if tipo == "conjunto":
        permitidos = dados.get("permitidos")
        if (
            not isinstance(permitidos, Sequence)
            or isinstance(permitidos, str)
            or not permitidos
            or not all(isinstance(opcao, str) for opcao in permitidos)
        ):
            raise ValueError("'permitidos' precisa ser uma lista de textos não vazia.")
        return Conjunto(campo, tuple(permitidos), rotulo=rotulo)
    return Regex(campo, _texto(dados, "padrao"), rotulo=rotulo)


def _ler_json(caminho: Path) -> Any:
    texto = caminho.read_text(encoding="utf-8-sig")
    try:
        return json.loads(texto)
    except json.JSONDecodeError as erro:
        raise ValueError(f"JSON inválido em {caminho.name}: {erro}") from erro


def _ler_toml(caminho: Path) -> Any:
    if sys.version_info < (3, 11):
        raise ValueError(
            "Arquivo .toml requer Python 3.11+ (tomllib); use .json ou atualize o Python."
        )
    import tomllib

    texto = caminho.read_text(encoding="utf-8-sig")
    try:
        return tomllib.loads(texto)
    except tomllib.TOMLDecodeError as erro:
        raise ValueError(f"TOML inválido em {caminho.name}: {erro}") from erro


def carregar_regras(caminho: str | Path) -> tuple[Criterio, ...]:
    """Lê um arquivo de regras e devolve os critérios na ordem declarada.

    Aceita ``.json`` e ``.toml``. A chave ``criterios`` precisa existir e conter
    pelo menos um critério.
    """
    arquivo = Path(caminho)
    extensao = arquivo.suffix.casefold()
    if extensao == FORMATO_JSON:
        dados = _ler_json(arquivo)
    elif extensao == FORMATO_TOML:
        dados = _ler_toml(arquivo)
    else:
        raise ValueError(
            f"Extensão {extensao or 'ausente'!r} não suportada em {arquivo.name}: "
            "use .json ou .toml."
        )

    if not isinstance(dados, Mapping):
        raise ValueError(f"{arquivo.name}: a raiz precisa ser um objeto.")
    lista = dados.get("criterios")
    if not isinstance(lista, Sequence) or isinstance(lista, str) or not lista:
        raise ValueError(f"{arquivo.name}: 'criterios' precisa ser uma lista não vazia.")

    criterios: list[Criterio] = []
    for indice, item in enumerate(lista, start=1):
        try:
            criterios.append(_criterio_de_dict(item))
        except (TypeError, ValueError) as erro:
            raise ValueError(f"{arquivo.name}: critério {indice}: {erro}") from erro
    return tuple(criterios)
