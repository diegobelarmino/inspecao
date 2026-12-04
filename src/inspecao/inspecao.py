"""Motor de inspeção: aplica critérios e devolve o resultado."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .criterios import Criterio, Falha
from .peca import Peca


@dataclass(frozen=True, slots=True)
class Resultado:
    """Resultado da inspeção de uma peça."""

    peca: Peca
    falhas: tuple[Falha, ...]

    @property
    def aprovado(self) -> bool:
        return not self.falhas

    @property
    def motivos(self) -> tuple[str, ...]:
        """Mensagens das falhas, na ordem dos critérios."""
        return tuple(str(falha) for falha in self.falhas)

    @property
    def campos_reprovados(self) -> tuple[str, ...]:
        return tuple(falha.campo for falha in self.falhas)


class Inspecao:
    """Conjunto de critérios aplicados a cada peça.

    Todos os critérios são avaliados, mesmo depois da primeira falha.
    """

    def __init__(self, criterios: Iterable[Criterio]) -> None:
        self._criterios: tuple[Criterio, ...] = tuple(criterios)
        if not self._criterios:
            raise ValueError("A inspeção precisa de pelo menos um critério.")
        campos = [criterio.campo for criterio in self._criterios]
        repetidos = {campo for campo in campos if campos.count(campo) > 1}
        if repetidos:
            raise ValueError(
                f"Critérios duplicados para os campos: {', '.join(sorted(repetidos))}."
            )

    @property
    def criterios(self) -> tuple[Criterio, ...]:
        return self._criterios

    def avaliar(self, peca: Peca) -> Resultado:
        falhas = []
        for criterio in self._criterios:
            falha = criterio.avaliar(peca.valor(criterio.campo))
            if falha is not None:
                falhas.append(falha)
        return Resultado(peca=peca, falhas=tuple(falhas))

    def avaliar_lote(self, pecas: Iterable[Peca]) -> list[Resultado]:
        return [self.avaliar(peca) for peca in pecas]
