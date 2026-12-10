"""Receita de critério personalizado.

Qualquer objeto com o atributo ``campo`` e o método ``avaliar`` serve como
critério: não é preciso herdar de nada nem registrar nada.

Rode a partir da raiz do projeto:

    python examples/criterio_personalizado.py
"""

from __future__ import annotations

from typing import Any

from inspecao import Falha, Inspecao, Peca


class Par:
    """Exige que o campo seja um número inteiro par."""

    def __init__(self, campo: str) -> None:
        self.campo = campo

    def avaliar(self, valor: Any) -> Falha | None:
        """Devolve ``None`` quando passa, ou a falha encontrada."""
        if valor is None:
            return Falha(self.campo, valor, f"{self.campo} não informado.")
        if isinstance(valor, bool) or not isinstance(valor, int):
            return Falha(
                self.campo, valor, f"{self.campo} precisa ser inteiro, recebido {valor!r}."
            )
        if valor % 2:
            return Falha(self.campo, valor, f"{self.campo} precisa ser par, recebido {valor}.")
        return None


def principal() -> None:
    inspecao = Inspecao([Par("peso")])
    for peca in (Peca("QL-001", peso=100), Peca("QL-002", peso=101)):
        resultado = inspecao.avaliar(peca)
        print(f"{peca.identificador}: {'aprovada' if resultado.aprovado else 'reprovada'}")
        for motivo in resultado.motivos:
            print(f"  - {motivo}")


if __name__ == "__main__":
    principal()
