"""Interface de linha de comando do pacote."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from . import __version__
from .armazem import Armazem
from .criterios import Conjunto, Faixa
from .inspecao import Inspecao, Resultado
from .peca import Peca
from .regras import carregar_regras
from .relatorio import Relatorio

REGRA_PADRAO = (
    Faixa("peso", 95, 105, unidade="g", rotulo="Peso"),
    Conjunto("cor", {"azul", "verde"}, rotulo="Cor"),
    Faixa("comprimento", 10, 20, unidade="cm", rotulo="Comprimento"),
)


def _num(texto: str) -> float:
    return float(texto.replace(",", "."))


def _texto(valor: object) -> str:
    """Normaliza um valor de CSV ou JSON para texto aparado."""
    if valor is None:
        return ""
    return str(valor).strip()


def _atributo(bruto: str) -> object:
    """Converte para número quando o texto é numérico finito; senão mantém texto."""
    try:
        numero = _num(bruto)
    except ValueError:
        return bruto
    return numero if math.isfinite(numero) else bruto


def _peca_de_registro(registro: Mapping[str, object], numero: int) -> Peca:
    """Converte um registro de CSV/JSON em peça, preservando todas as colunas."""
    identificador = _texto(registro.get("identificador")) or f"linha-{numero}"
    atributos: dict[str, object] = {}
    for chave, valor in registro.items():
        if not isinstance(chave, str) or chave == "identificador":
            continue
        bruto = _texto(valor)
        if bruto:
            atributos[chave] = _atributo(bruto)
    return Peca(identificador, **atributos)


DELIMITADORES = {"virgula": ",", "ponto-e-virgula": ";", "tab": "\t"}


def _detectar_delimitador(cabecalho: str) -> str:
    """Escolhe o separador com mais ocorrências no cabeçalho."""
    contagem = {delimitador: cabecalho.count(delimitador) for delimitador in ",;\t"}
    melhor = max(contagem, key=lambda delimitador: contagem[delimitador])
    return melhor if contagem[melhor] else ","


def _ler_csv(caminho: Path, delimitador: str | None = None) -> list[Peca]:
    # utf-8-sig aceita CSV com e sem BOM (Excel exporta com BOM).
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        cabecalho = arquivo.readline()
        arquivo.seek(0)
        separador = delimitador or _detectar_delimitador(cabecalho)
        leitor = csv.DictReader(arquivo, delimiter=separador)
        linhas = list(leitor)
    return [_peca_de_registro(linha, numero) for numero, linha in enumerate(linhas, start=1)]


def _ler_json(caminho: Path) -> list[Peca]:
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erro:
        raise ValueError(f"JSON inválido em {caminho.name}: {erro}") from erro
    if not isinstance(dados, list):
        raise ValueError(f"{caminho.name} precisa conter uma lista de peças.")
    pecas: list[Peca] = []
    for numero, registro in enumerate(dados, start=1):
        if not isinstance(registro, Mapping):
            raise ValueError(f"Item {numero} de {caminho.name} não é um objeto.")
        pecas.append(_peca_de_registro(registro, numero))
    return pecas


def _ler_pecas(caminho: Path, delimitador: str | None = None) -> list[Peca]:
    """Escolhe o leitor pela extensão do arquivo."""
    extensao = caminho.suffix.lower()
    if extensao == ".csv":
        return _ler_csv(caminho, delimitador)
    if extensao == ".json":
        return _ler_json(caminho)
    raise ValueError(
        f"Extensão {extensao or 'ausente'!r} não suportada em {caminho.name}: use .csv ou .json."
    )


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


def _relatorio_markdown(relatorio: Relatorio) -> str:
    dados = relatorio.como_dict()
    reprovadas = ", ".join(str(identificador) for identificador in dados["reprovadas_pecas"])
    linhas = [
        "| Métrica | Valor |",
        "| --- | --- |",
        f"| Total | {dados['total']} |",
        f"| Aprovadas | {dados['aprovadas']} |",
        f"| Reprovadas | {dados['reprovadas']} |",
        f"| Peças reprovadas | {_celula(reprovadas) or '—'} |",
        f"| Caixas fechadas | {dados['caixas_fechadas']} |",
        f"| Caixas usadas | {dados['caixas_usadas']} |",
    ]
    motivos = relatorio.por_motivo
    if motivos:
        linhas += ["", "| Motivo | Peças |", "| --- | --- |"]
        linhas += [f"| {_celula(campo)} | {quantidade} |" for campo, quantidade in motivos.items()]
    return "\n".join(linhas)


def _relatorio_csv(relatorio: Relatorio) -> str:
    dados = relatorio.como_dict()
    reprovadas = "; ".join(str(identificador) for identificador in dados["reprovadas_pecas"])
    linhas = [
        ("metrica", "total", dados["total"]),
        ("metrica", "aprovadas", dados["aprovadas"]),
        ("metrica", "reprovadas", dados["reprovadas"]),
        ("metrica", "pecas_reprovadas", reprovadas),
        ("metrica", "caixas_fechadas", dados["caixas_fechadas"]),
        ("metrica", "caixas_usadas", dados["caixas_usadas"]),
    ]
    linhas += [("motivo", campo, quantidade) for campo, quantidade in relatorio.por_motivo.items()]
    buffer = io.StringIO()
    escritor = csv.writer(buffer, lineterminator="\n")
    escritor.writerow(["tipo", "chave", "valor"])
    escritor.writerows(linhas)
    return buffer.getvalue().rstrip("\n")


def _relatorio_texto(relatorio: Relatorio) -> str:
    linhas = [
        f"Total: {relatorio.total}",
        f"Aprovadas: {relatorio.aprovadas}",
        f"Reprovadas: {relatorio.reprovadas}",
    ]
    if relatorio.por_motivo:
        linhas.append("Motivos:")
        linhas += [f"  {campo}: {quantidade}" for campo, quantidade in relatorio.por_motivo.items()]
    linhas += [
        f"Caixas fechadas: {relatorio.caixas_fechadas}",
        f"Caixas usadas: {relatorio.caixas_usadas}",
    ]
    return "\n".join(linhas)


def _relatorio_em(relatorio: Relatorio, formato: str) -> str:
    if formato == "json":
        return json.dumps(relatorio.como_dict(), ensure_ascii=False, indent=2)
    if formato == "markdown":
        return _relatorio_markdown(relatorio)
    if formato == "csv":
        return _relatorio_csv(relatorio)
    return _relatorio_texto(relatorio)


def _inspecao_de(args: argparse.Namespace) -> Inspecao:
    criterios = carregar_regras(args.regras) if args.regras else REGRA_PADRAO
    return Inspecao(criterios)


def _comando_validar(args: argparse.Namespace) -> int:
    caminho = Path(args.arquivo)
    pecas = _ler_pecas(caminho, args.delimitador)
    criterios = carregar_regras(args.regras) if args.regras else REGRA_PADRAO
    colunas = sorted({"identificador"} | {chave for peca in pecas for chave in peca.atributos})
    ausentes = {
        criterio.campo: sum(1 for peca in pecas if peca.valor(criterio.campo) is None)
        for criterio in criterios
    }
    ausentes = {campo: total for campo, total in ausentes.items() if total}

    if args.json:
        print(
            json.dumps(
                {
                    "arquivo": caminho.name,
                    "pecas": len(pecas),
                    "colunas": colunas,
                    "campos_ausentes": ausentes,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"Arquivo: {caminho.name}")
        print(f"Peças: {len(pecas)}")
        print(f"Colunas ({len(colunas)}): {', '.join(colunas) or '—'}")
        if ausentes:
            print("Campos exigidos pelas regras e ausentes:")
            for campo, total in ausentes.items():
                print(f"  {campo}: {total} peça(s)")
        else:
            print("Todas as regras encontram seus campos em todas as peças.")
    return 1 if ausentes else 0


def _comando_avaliar(args: argparse.Namespace) -> int:
    atributos: dict[str, object] = {"peso": args.peso, "comprimento": args.comprimento}
    if args.cor:
        atributos["cor"] = args.cor
    resultado = _inspecao_de(args).avaliar(Peca(args.id, **atributos))
    _imprimir_resultado(resultado, args.json)
    return 0 if resultado.aprovado else 1


def _comando_lote(args: argparse.Namespace) -> int:
    caminho = Path(args.arquivo)
    inspecao = _inspecao_de(args)
    armazem = Armazem(capacidade=args.capacidade)
    resultados: list[Resultado] = []

    for peca in _ler_pecas(caminho, args.delimitador):
        resultado = inspecao.avaliar(peca)
        if resultado.aprovado:
            armazem.adicionar(peca)
        resultados.append(resultado)
        if not args.quieto:
            _imprimir_resultado(resultado, False)

    relatorio = Relatorio.de(resultados, armazem)
    formato = "json" if args.json else args.formato
    texto = _relatorio_em(relatorio, formato)
    if args.saida:
        Path(args.saida).write_text(texto + "\n", encoding="utf-8")
    else:
        if formato == "texto":
            print()
        print(texto)
    if args.falhar and relatorio.reprovadas:
        return 1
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
    avaliar.add_argument(
        "--regras",
        metavar="ARQUIVO",
        help="Regras em JSON ou TOML (padrão: regras embutidas).",
    )
    avaliar.set_defaults(func=_comando_avaliar)

    lote = sub.add_parser(
        "lote",
        help="Inspeciona um arquivo .csv ou .json com peças.",
    )
    lote.add_argument("arquivo", help="Caminho do arquivo (.csv ou .json).")
    lote.add_argument(
        "--delimitador",
        choices=(",", ";", "\t"),
        help="Separador do CSV (padrão: detectado pelo cabeçalho).",
    )
    lote.add_argument("--capacidade", type=int, default=10, help="Peças por caixa (padrão: 10).")
    lote.add_argument(
        "--formato",
        choices=("texto", "json", "markdown", "csv"),
        default="texto",
        help="Formato do relatório (padrão: texto).",
    )
    lote.add_argument(
        "--json", action="store_true", help="Relatório em JSON (atalho de --formato json)."
    )
    lote.add_argument("--quieto", action="store_true", help="Não imprime cada peça.")
    lote.add_argument(
        "--saida",
        metavar="ARQUIVO",
        help="Grava o relatório no arquivo em vez de imprimir.",
    )
    lote.add_argument(
        "--falhar",
        action="store_true",
        help="Sai com código 1 quando alguma peça for reprovada (útil em CI).",
    )
    lote.add_argument(
        "--regras",
        metavar="ARQUIVO",
        help="Regras em JSON ou TOML (padrão: regras embutidas).",
    )
    lote.set_defaults(func=_comando_lote)

    validar = sub.add_parser(
        "validar",
        help="Confere o arquivo e a cobertura dos campos exigidos pelas regras.",
    )
    validar.add_argument("arquivo", help="Caminho do arquivo (.csv ou .json).")
    validar.add_argument(
        "--delimitador",
        choices=(",", ";", "\t"),
        help="Separador do CSV (padrão: detectado pelo cabeçalho).",
    )
    validar.add_argument(
        "--regras",
        metavar="ARQUIVO",
        help="Regras em JSON ou TOML (padrão: regras embutidas).",
    )
    validar.add_argument("--json", action="store_true", help="Saída em JSON.")
    validar.set_defaults(func=_comando_validar)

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
