"""Interface de linha de comando do pacote."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .armazem import Armazem
from .criterios import Conjunto, Faixa
from .inspecao import Inspecao, Resultado
from .peca import Peca
from .relatorio import Relatorio

REGRA_PADRAO = (
    Faixa("peso", 95, 105, unidade="g", rotulo="Peso"),
    Conjunto("cor", {"azul", "verde"}, rotulo="Cor"),
    Faixa("comprimento", 10, 20, unidade="cm", rotulo="Comprimento"),
)


def _num(texto: str) -> float:
    return float(texto.replace(",", "."))


def _peca_de_linha(linha: dict[str, str], numero: int) -> Peca:
    identificador = (linha.get("identificador") or "").strip() or f"linha-{numero}"
    atributos: dict[str, object] = {}
    for campo in ("peso", "comprimento"):
        bruto = (linha.get(campo) or "").strip()
        if bruto:
            atributos[campo] = _num(bruto)
    cor = (linha.get("cor") or "").strip()
    if cor:
        atributos["cor"] = cor
    return Peca(identificador, **atributos)


def _imprimir_resultado(resultado: Resultado, como_json: bool) -> None:
    if como_json:
        print(
            json.dumps(
                {
                    "identificador": resultado.peca.identificador,
                    "aprovado": resultado.aprovado,
                    "motivos": list(resultado.motivos),
                },
                ensure_ascii=False,
            )
        )
        return
    if resultado.aprovado:
        print(f"{resultado.peca.identificador}: aprovada")
    else:
        print(f"{resultado.peca.identificador}: reprovada")
        for motivo in resultado.motivos:
            print(f"  - {motivo}")


def _celula(valor: object) -> str:
    """Prepara um valor para uma célula de tabela Markdown."""
    return " ".join(str(valor).split()).replace("|", "\\|")


def _imprimir_relatorio_markdown(relatorio: Relatorio) -> None:
    dados = relatorio.como_dict()
    reprovadas = ", ".join(str(identificador) for identificador in dados["reprovadas_pecas"])
    print("| Métrica | Valor |")
    print("| --- | --- |")
    print(f"| Total | {dados['total']} |")
    print(f"| Aprovadas | {dados['aprovadas']} |")
    print(f"| Reprovadas | {dados['reprovadas']} |")
    print(f"| Peças reprovadas | {_celula(reprovadas) or '—'} |")
    print(f"| Caixas fechadas | {dados['caixas_fechadas']} |")
    print(f"| Caixas usadas | {dados['caixas_usadas']} |")
    motivos = relatorio.por_motivo
    if motivos:
        print()
        print("| Motivo | Peças |")
        print("| --- | --- |")
        for campo, quantidade in motivos.items():
            print(f"| {_celula(campo)} | {quantidade} |")


def _comando_avaliar(args: argparse.Namespace) -> int:
    atributos: dict[str, object] = {"peso": args.peso, "comprimento": args.comprimento}
    if args.cor:
        atributos["cor"] = args.cor
    resultado = Inspecao(REGRA_PADRAO).avaliar(Peca(args.id, **atributos))
    _imprimir_resultado(resultado, args.json)
    return 0 if resultado.aprovado else 1


def _comando_lote(args: argparse.Namespace) -> int:
    caminho = Path(args.arquivo)
    inspecao = Inspecao(REGRA_PADRAO)
    armazem = Armazem(capacidade=args.capacidade)
    resultados: list[Resultado] = []

    with caminho.open(encoding="utf-8", newline="") as arquivo:
        for numero, linha in enumerate(csv.DictReader(arquivo), start=1):
            peca = _peca_de_linha(linha, numero)
            resultado = inspecao.avaliar(peca)
            if resultado.aprovado:
                armazem.adicionar(peca)
            resultados.append(resultado)
            if not args.quieto:
                _imprimir_resultado(resultado, False)

    relatorio = Relatorio.de(resultados, armazem)
    formato = "json" if args.json else args.formato
    if formato == "json":
        print(json.dumps(relatorio.como_dict(), ensure_ascii=False, indent=2))
    elif formato == "markdown":
        _imprimir_relatorio_markdown(relatorio)
    else:
        print()
        print(f"Total: {relatorio.total}")
        print(f"Aprovadas: {relatorio.aprovadas}")
        print(f"Reprovadas: {relatorio.reprovadas}")
        if relatorio.por_motivo:
            print("Motivos:")
            for campo, quantidade in relatorio.por_motivo.items():
                print(f"  {campo}: {quantidade}")
        print(f"Caixas fechadas: {relatorio.caixas_fechadas}")
        print(f"Caixas usadas: {relatorio.caixas_usadas}")
    return 0


def _construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="inspecao",
        description="Inspeção de peças: peso 95-105 g, cor azul/verde, comprimento 10-20 cm.",
    )
    parser.add_argument(
        "--versao",
        action="version",
        version=f"%(prog)s {__version__}",
        help="Mostra a versão instalada e sai.",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    avaliar = sub.add_parser("avaliar", help="Inspeciona uma peça informada por flags.")
    avaliar.add_argument("--id", required=True, help="Identificador da peça.")
    avaliar.add_argument("--peso", required=True, type=_num, help="Peso em gramas.")
    avaliar.add_argument("--cor", help="Cor da peça.")
    avaliar.add_argument("--comprimento", required=True, type=_num, help="Comprimento em cm.")
    avaliar.add_argument("--json", action="store_true", help="Saída em JSON.")
    avaliar.set_defaults(func=_comando_avaliar)

    lote = sub.add_parser(
        "lote", help="Inspeciona um CSV com colunas identificador,peso,cor,comprimento."
    )
    lote.add_argument("arquivo", help="Caminho do CSV.")
    lote.add_argument("--capacidade", type=int, default=10, help="Peças por caixa (padrão: 10).")
    lote.add_argument(
        "--formato",
        choices=("texto", "json", "markdown"),
        default="texto",
        help="Formato do relatório (padrão: texto).",
    )
    lote.add_argument(
        "--json", action="store_true", help="Relatório em JSON (atalho de --formato json)."
    )
    lote.add_argument("--quieto", action="store_true", help="Não imprime cada peça.")
    lote.set_defaults(func=_comando_lote)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _construir_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as saida:
        return int(saida.code or 0)
    try:
        return int(args.func(args))
    except (ValueError, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
