"""Modelo da peça inspecionada."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any


@dataclass(frozen=True, slots=True)
class Peca:
    """Uma peça com identificador e atributos medidos.

    Os atributos são livres: a inspeção decide quais campos importam.

        >>> peca = Peca("QL-001", peso=100, cor="azul", comprimento=15)
        >>> peca.valor("peso")
        100
    """

    identificador: str
    atributos: Mapping[str, Any]

    def __init__(self, identificador: str, /, **atributos: Any) -> None:
        texto = str(identificador).strip()
        if not texto:
            raise ValueError("O identificador da peça não pode ser vazio.")
        object.__setattr__(self, "identificador", texto)
        object.__setattr__(self, "atributos", MappingProxyType(dict(atributos)))

    def valor(self, campo: str) -> Any:
        """Devolve o valor do campo, ou ``None`` quando ausente.

        O identificador é campo de primeira classe: ``valor("identificador")``
        devolve o próprio identificador, e não o atributo de mesmo nome.
        """
        if campo == "identificador":
            return self.identificador
        return self.atributos.get(campo)

    def __repr__(self) -> str:
        campos = ", ".join(f"{chave}={valor!r}" for chave, valor in self.atributos.items())
        return (
            f"Peca({self.identificador!r}, {campos})" if campos else f"Peca({self.identificador!r})"
        )
