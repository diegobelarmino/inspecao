"""Armazenamento das peças aprovadas em caixas com capacidade fixa."""

from __future__ import annotations

from dataclasses import dataclass

from .peca import Peca


@dataclass(frozen=True, slots=True)
class Caixa:
    """Uma caixa com as peças armazenadas."""

    numero: int
    capacidade: int
    pecas: tuple[Peca, ...]

    @property
    def ocupacao(self) -> int:
        return len(self.pecas)

    @property
    def fechada(self) -> bool:
        return self.ocupacao >= self.capacidade

    @property
    def vazia(self) -> bool:
        return not self.pecas

    def __len__(self) -> int:
        return len(self.pecas)


@dataclass(frozen=True, slots=True)
class Evento:
    """Resultado de uma tentativa de armazenamento."""

    caixa: Caixa
    fechou: bool


class Armazem:
    """Distribui peças aprovadas na caixa aberta e abre a próxima ao lotar.

    A caixa só é considerada fechada quando atinge a capacidade; uma caixa
    aberta com peças conta como usada, mas não como fechada.
    """

    def __init__(self, capacidade: int = 10) -> None:
        if not isinstance(capacidade, int) or isinstance(capacidade, bool):
            raise TypeError("A capacidade precisa ser um número inteiro.")
        if capacidade < 1:
            raise ValueError("A capacidade precisa ser pelo menos 1.")
        self._capacidade = capacidade
        self._pecas: list[list[Peca]] = []

    @property
    def capacidade(self) -> int:
        return self._capacidade

    def adicionar(self, peca: Peca) -> Evento:
        if not self._pecas or len(self._pecas[-1]) >= self._capacidade:
            self._pecas.append([])
        self._pecas[-1].append(peca)
        caixa = self._caixa(len(self._pecas))
        return Evento(caixa=caixa, fechou=caixa.fechada)

    def _caixa(self, numero: int) -> Caixa:
        return Caixa(
            numero=numero,
            capacidade=self._capacidade,
            pecas=tuple(self._pecas[numero - 1]),
        )

    @property
    def caixas(self) -> tuple[Caixa, ...]:
        return tuple(self._caixa(numero) for numero in range(1, len(self._pecas) + 1))

    @property
    def caixas_fechadas(self) -> tuple[Caixa, ...]:
        return tuple(caixa for caixa in self.caixas if caixa.fechada)

    @property
    def caixa_aberta(self) -> Caixa | None:
        if not self._pecas:
            return None
        ultima = self._caixa(len(self._pecas))
        return None if ultima.fechada else ultima

    @property
    def total_armazenadas(self) -> int:
        return sum(len(pecas) for pecas in self._pecas)

    @property
    def caixas_usadas(self) -> int:
        """Caixas fechadas mais a caixa aberta, se ela já tiver peças."""
        return sum(1 for pecas in self._pecas if pecas)
