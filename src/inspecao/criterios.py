"""Critérios de inspeção reutilizáveis."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True, slots=True)
class Falha:
    """Um critério que a peça não atendeu."""

    campo: str
    valor: Any
    mensagem: str

    def __str__(self) -> str:
        return self.mensagem


@runtime_checkable
class Criterio(Protocol):
    """Contrato mínimo de um critério de inspeção."""

    campo: str

    def avaliar(self, valor: Any) -> Falha | None:
        """Devolve ``None`` quando o valor passa, ou a falha encontrada."""


def _numero(valor: float) -> str:
    """Formata um número sem casas decimais inúteis."""
    if float(valor).is_integer():
        return str(int(valor))
    return f"{valor:g}"


@dataclass(frozen=True, slots=True)
class Faixa:
    """Exige um valor numérico entre ``minimo`` e ``maximo``, inclusive.

    Exemplo:
        >>> Faixa("peso", 95, 105, unidade="g").avaliar(100)
        >>> Faixa("peso", 95, 105, unidade="g").avaliar(80)
        Falha(campo='peso', valor=80, mensagem='Peso de 80 g fora da faixa de 95 g a 105 g.')
    """

    campo: str
    minimo: float
    maximo: float
    unidade: str = ""
    rotulo: str | None = None

    def __post_init__(self) -> None:
        if self.minimo > self.maximo:
            raise ValueError(
                f"Faixa inválida para {self.campo!r}: "
                f"mínimo {self.minimo} maior que máximo {self.maximo}."
            )

    def avaliar(self, valor: Any) -> Falha | None:
        rotulo = self.rotulo or self.campo.capitalize()
        if valor is None:
            return Falha(self.campo, valor, f"{rotulo} não informado.")
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            return Falha(self.campo, valor, f"{rotulo} deve ser numérico, recebido {valor!r}.")
        if self.minimo <= valor <= self.maximo:
            return None
        unidade = f" {self.unidade}" if self.unidade else ""
        valor_txt = _numero(float(valor))
        return Falha(
            self.campo,
            valor,
            f"{rotulo} de {valor_txt}{unidade} fora da faixa de "
            f"{_numero(self.minimo)}{unidade} a {_numero(self.maximo)}{unidade}.",
        )


@dataclass(frozen=True, slots=True)
class Conjunto:
    """Exige que o valor pertença a um conjunto de opções permitidas.

    A comparação ignora espaços nas pontas e diferenças de maiúsculas/minúsculas.
    """

    campo: str
    permitidos: frozenset[str] | set[str] | tuple[str, ...]
    rotulo: str | None = None

    def __post_init__(self) -> None:
        normalizados = frozenset(str(opcao).strip().casefold() for opcao in self.permitidos)
        if not normalizados:
            raise ValueError(f"Conjunto vazio para {self.campo!r}.")
        object.__setattr__(self, "permitidos", normalizados)

    def avaliar(self, valor: Any) -> Falha | None:
        rotulo = self.rotulo or self.campo.capitalize()
        if valor is None:
            return Falha(self.campo, valor, f"{rotulo} não informado.")
        normalizado = str(valor).strip().casefold()
        if not normalizado:
            return Falha(self.campo, valor, f"{rotulo} não informado.")
        if normalizado in self.permitidos:
            return None
        opcoes = ", ".join(sorted(self.permitidos))
        return Falha(
            self.campo,
            valor,
            f"{rotulo} {normalizado!r} não permitido. Aceitos: {opcoes}.",
        )


@dataclass(frozen=True, slots=True)
class Regex:
    """Exige que um campo textual corresponda inteiramente a uma expressão regular."""

    campo: str
    padrao: str
    rotulo: str | None = None
    _padrao_compilado: re.Pattern[str] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        try:
            compilado = re.compile(self.padrao)
        except re.error as erro:
            raise ValueError(
                f"Padrão regex inválido para {self.campo!r}: {self.padrao!r} ({erro})."
            ) from erro
        object.__setattr__(self, "_padrao_compilado", compilado)

    def avaliar(self, valor: Any) -> Falha | None:
        rotulo = self.rotulo or self.campo.capitalize()
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            return Falha(self.campo, valor, f"{rotulo} não informado.")
        if not isinstance(valor, str):
            return Falha(self.campo, valor, f"{rotulo} deve ser texto, recebido {valor!r}.")
        if self._padrao_compilado.fullmatch(valor) is not None:
            return None
        return Falha(
            self.campo,
            valor,
            f"{rotulo} {valor!r} não corresponde ao padrão {self.padrao}.",
        )
