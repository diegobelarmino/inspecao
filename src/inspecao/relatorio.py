"""Relatório consolidado de uma sessão de inspeção."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from .armazem import Armazem
from .inspecao import Resultado
from .peca import Peca


@dataclass(frozen=True, slots=True)
class Relatorio:
    """Totais de aprovação, motivos de reprovação e uso de caixas."""

    total: int
    aprovadas: int
    reprovadas: int
    por_motivo: Mapping[str, int]
    reprovadas_pecas: tuple[Peca, ...]
    caixas_fechadas: int
    caixas_usadas: int

    @classmethod
    def de(cls, resultados: Iterable[Resultado], armazem: Armazem | None = None) -> Relatorio:
        lista = list(resultados)
        aprovadas = [item for item in lista if item.aprovado]
        reprovadas = [item for item in lista if not item.aprovado]
        motivos = Counter(falha.campo for item in reprovadas for falha in item.falhas)
        return cls(
            total=len(lista),
            aprovadas=len(aprovadas),
            reprovadas=len(reprovadas),
            por_motivo=MappingProxyType(dict(sorted(motivos.items()))),
            reprovadas_pecas=tuple(item.peca for item in reprovadas),
            caixas_fechadas=len(armazem.caixas_fechadas) if armazem else 0,
            caixas_usadas=armazem.caixas_usadas if armazem else 0,
        )

    def como_dict(self) -> dict[str, object]:
        return {
            "total": self.total,
            "aprovadas": self.aprovadas,
            "reprovadas": self.reprovadas,
            "por_motivo": dict(self.por_motivo),
            "reprovadas_pecas": [peca.identificador for peca in self.reprovadas_pecas],
            "caixas_fechadas": self.caixas_fechadas,
            "caixas_usadas": self.caixas_usadas,
        }
