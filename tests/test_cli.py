import json

import inspecao
from inspecao.cli import main


class TestCliVersao:
    def test_mostra_versao_instalada(self, capsys):
        assert main(["--versao"]) == 0
        assert capsys.readouterr().out.strip() == f"inspecao {inspecao.__version__}"


class TestCliAvaliar:
    def test_peca_aprovada(self, capsys):
        codigo = main(
            ["avaliar", "--id", "QL-001", "--peso", "100", "--cor", "azul", "--comprimento", "15"]
        )
        assert codigo == 0
        assert capsys.readouterr().out.strip() == "QL-001: aprovada"

    def test_peca_reprovada_lista_motivos(self, capsys):
        codigo = main(
            [
                "avaliar",
                "--id",
                "QL-015",
                "--peso",
                "110",
                "--cor",
                "amarela",
                "--comprimento",
                "25",
            ]
        )
        saida = capsys.readouterr().out.splitlines()
        assert codigo == 1
        assert saida[0] == "QL-015: reprovada"
        assert len(saida) == 4

    def test_json(self, capsys):
        main(
            [
                "avaliar",
                "--id",
                "QL-001",
                "--peso",
                "100",
                "--cor",
                "azul",
                "--comprimento",
                "15",
                "--json",
            ]
        )
        dados = json.loads(capsys.readouterr().out)
        assert dados == {"identificador": "QL-001", "aprovado": True, "motivos": []}

    def test_peso_com_virgula(self, capsys):
        assert (
            main(
                ["avaliar", "--id", "X", "--peso", "96,5", "--cor", "verde", "--comprimento", "13"]
            )
            == 0
        )

    def test_entrada_invalida_retorna_erro(self, capsys):
        assert main(["avaliar", "--id", "X", "--peso", "abc", "--comprimento", "15"]) == 2
        assert "erro" in capsys.readouterr().err


class TestCliLote:
    def test_relatorio_de_csv(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_text(
            "identificador,peso,cor,comprimento\n"
            "QL-001,100,azul,15\n"
            "QL-002,80,azul,15\n"
            "QL-003,100,verde,25\n",
            encoding="utf-8",
        )
        codigo = main(["lote", str(arquivo), "--capacidade", "2"])
        saida = capsys.readouterr().out
        assert codigo == 0
        assert "Total: 3" in saida
        assert "Aprovadas: 1" in saida
        assert "Reprovadas: 2" in saida
        assert "Caixas usadas: 1" in saida

    def test_relatorio_json(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_text(
            "identificador,peso,cor,comprimento\nQL-001,100,azul,15\nQL-002,90,verde,15\n",
            encoding="utf-8",
        )
        main(["lote", str(arquivo), "--json", "--quieto"])
        dados = json.loads(capsys.readouterr().out)
        assert dados["total"] == 2
        assert dados["aprovadas"] == 1
        assert dados["por_motivo"] == {"peso": 1}

    def test_arquivo_inexistente(self, tmp_path, capsys):
        assert main(["lote", str(tmp_path / "nao_existe.csv")]) == 2
        assert "erro" in capsys.readouterr().err


class TestCliLoteMarkdown:
    def test_tabela_com_escape_de_pipe(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_text(
            "identificador,peso,cor,comprimento\nA|B,80,azul,15\nQL-002,100,verde,15\n",
            encoding="utf-8",
        )
        codigo = main(["lote", str(arquivo), "--formato", "markdown", "--quieto"])
        saida = capsys.readouterr().out
        assert codigo == 0
        assert "| Métrica | Valor |" in saida
        assert "| --- | --- |" in saida
        assert "| Total | 2 |" in saida
        assert "| Aprovadas | 1 |" in saida
        assert "| Reprovadas | 1 |" in saida
        assert r"| Peças reprovadas | A\|B |" in saida
        assert "| Motivo | Peças |" in saida
        assert "| peso | 1 |" in saida

    def test_colunas_alinhadas_em_todas_as_linhas(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_text(
            "identificador,peso,cor,comprimento\nQL-001,80,amarela,15\n",
            encoding="utf-8",
        )
        main(["lote", str(arquivo), "--formato", "markdown", "--quieto"])
        linhas = [linha for linha in capsys.readouterr().out.splitlines() if linha.startswith("|")]
        colunas = {linha.count("|") for linha in linhas}
        assert colunas == {3}

    def test_formato_json_equivale_ao_atalho(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_text(
            "identificador,peso,cor,comprimento\nQL-001,90,verde,15\n", encoding="utf-8"
        )
        main(["lote", str(arquivo), "--formato", "json", "--quieto"])
        com_formato = json.loads(capsys.readouterr().out)
        main(["lote", str(arquivo), "--json", "--quieto"])
        com_atalho = json.loads(capsys.readouterr().out)
        assert com_formato == com_atalho

    def test_formato_invalido_retorna_erro(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_text(
            "identificador,peso,cor,comprimento\nQL-001,90,verde,15\n", encoding="utf-8"
        )
        assert main(["lote", str(arquivo), "--formato", "xtable"]) == 2
        assert "invalid choice" in capsys.readouterr().err
