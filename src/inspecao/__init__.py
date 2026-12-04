"""Inspeção e armazenamento de peças com regras declarativas."""

from .armazem import Armazem, Caixa, Evento
from .criterios import Conjunto, Criterio, Faixa, Falha
from .inspecao import Inspecao, Resultado
from .peca import Peca
from .relatorio import Relatorio

__version__ = "0.1.0"

__all__ = [
    "Armazem",
    "Caixa",
    "Conjunto",
    "Criterio",
    "Evento",
    "Faixa",
    "Falha",
    "Inspecao",
    "Peca",
    "Relatorio",
    "Resultado",
    "__version__",
]
