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


class TestCliLoteBom:
    def test_csv_do_excel_mantem_identificador(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_bytes(
            "\ufeffidentificador,peso,cor,comprimento\nQL-001,100,azul,15\n".encode("utf-8")
        )
        assert main(["lote", str(arquivo)]) == 0
        assert "QL-001: aprovada" in capsys.readouterr().out

    def test_csv_sem_bom_continua_funcionando(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_bytes(b"identificador,peso,cor,comprimento\nQL-002,100,azul,15\n")
        assert main(["lote", str(arquivo)]) == 0
        assert "QL-002: aprovada" in capsys.readouterr().out


class TestCliLoteDelimitador:
    def test_ponto_e_virgula_e_detectado(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_text(
            "identificador;peso;cor;comprimento\nQL-001;100;azul;15\n", encoding="utf-8"
        )
        assert main(["lote", str(arquivo)]) == 0
        assert "QL-001: aprovada" in capsys.readouterr().out

    def test_tabulacao_e_detectada(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.tsv.csv"
        arquivo.write_text(
            "identificador\tpeso\tcor\tcomprimento\nQL-002\t100\tverde\t15\n", encoding="utf-8"
        )
        assert main(["lote", str(arquivo)]) == 0
        assert "QL-002: aprovada" in capsys.readouterr().out

    def test_delimitador_forcado_vence_a_deteccao(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_text(
            "identificador;peso;cor;comprimento\nQL-003;100;azul;15\n", encoding="utf-8"
        )
        main(["lote", str(arquivo), "--delimitador", ",", "--quieto", "--json"])
        dados = json.loads(capsys.readouterr().out)
        assert dados["aprovadas"] == 0
        assert dados["por_motivo"] == {"peso": 1, "cor": 1, "comprimento": 1}

    def test_decimal_com_virgula_em_csv_com_ponto_e_virgula(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.csv"
        arquivo.write_text(
            "identificador;peso;cor;comprimento\nQL-004;96,5;azul;15\n", encoding="utf-8"
        )
        assert main(["lote", str(arquivo)]) == 0
        assert "QL-004: aprovada" in capsys.readouterr().out


class TestCliLoteSaida:
    def test_saida_em_arquivo_nao_imprime(self, tmp_path, capsys):
        pecas = tmp_path / "pecas.csv"
        pecas.write_text(
            "identificador,peso,cor,comprimento\nQL-001,100,azul,15\n", encoding="utf-8"
        )
        destino = tmp_path / "relatorio.md"

        codigo = main(
            ["lote", str(pecas), "--formato", "markdown", "--quieto", "--saida", str(destino)]
        )
        assert codigo == 0
        assert capsys.readouterr().out == ""
        assert "| Total | 1 |" in destino.read_text(encoding="utf-8")

    def test_formato_csv(self, tmp_path, capsys):
        pecas = tmp_path / "pecas.csv"
        pecas.write_text(
            "identificador,peso,cor,comprimento\nQL-001,100,azul,15\nQL-002,80,azul,15\n",
            encoding="utf-8",
        )
        main(["lote", str(pecas), "--formato", "csv", "--quieto"])
        saida = capsys.readouterr().out.splitlines()
        assert saida[0] == "tipo,chave,valor"
        assert "metrica,total,2" in saida
        assert "metrica,reprovadas,1" in saida
        assert "motivo,peso,1" in saida

    def test_csv_escapa_identificador_com_virgula(self, tmp_path, capsys):
        pecas = tmp_path / "pecas.csv"
        pecas.write_text('identificador,peso,cor,comprimento\n"A,B",80,azul,15\n', encoding="utf-8")
        main(["lote", str(pecas), "--formato", "csv", "--quieto"])
        assert 'metrica,pecas_reprovadas,"A,B"' in capsys.readouterr().out


class TestCliLoteFalhar:
    def test_sem_flag_sai_com_zero_com_reprovada(self, tmp_path):
        pecas = tmp_path / "pecas.csv"
        pecas.write_text(
            "identificador,peso,cor,comprimento\nQL-001,80,azul,15\n", encoding="utf-8"
        )
        assert main(["lote", str(pecas), "--quieto"]) == 0

    def test_com_flag_e_reprovada_sai_com_um(self, tmp_path):
        pecas = tmp_path / "pecas.csv"
        pecas.write_text(
            "identificador,peso,cor,comprimento\nQL-001,80,azul,15\n", encoding="utf-8"
        )
        assert main(["lote", str(pecas), "--quieto", "--falhar"]) == 1

    def test_com_flag_e_tudo_aprovado_sai_com_zero(self, tmp_path):
        pecas = tmp_path / "pecas.csv"
        pecas.write_text(
            "identificador,peso,cor,comprimento\nQL-001,100,azul,15\n", encoding="utf-8"
        )
        assert main(["lote", str(pecas), "--quieto", "--falhar"]) == 0


class TestCliValidar:
    def test_arquivo_completo_sai_com_zero(self, tmp_path, capsys):
        pecas = tmp_path / "pecas.csv"
        pecas.write_text(
            "identificador,peso,cor,comprimento\nQL-001,100,azul,15\nQL-002,80,verde,12\n",
            encoding="utf-8",
        )
        assert main(["validar", str(pecas)]) == 0
        saida = capsys.readouterr().out
        assert "Peças: 2" in saida
        assert "Colunas (4): comprimento, cor, identificador, peso" in saida
        assert "encontram seus campos" in saida

    def test_campo_ausente_sai_com_um(self, tmp_path, capsys):
        pecas = tmp_path / "pecas.csv"
        pecas.write_text(
            "identificador,peso,cor,comprimento\nQL-001,100,azul,15\nQL-002,80,azul,\n",
            encoding="utf-8",
        )
        assert main(["validar", str(pecas)]) == 1
        assert "comprimento: 1 peça(s)" in capsys.readouterr().out

    def test_saida_json(self, tmp_path, capsys):
        pecas = tmp_path / "pecas.csv"
        pecas.write_text("identificador,peso,cor\nQL-001,100,azul\n", encoding="utf-8")
        main(["validar", str(pecas), "--json"])
        dados = json.loads(capsys.readouterr().out)
        assert dados["pecas"] == 1
        assert dados["campos_ausentes"] == {"comprimento": 1}

    def test_regras_declarativas_so_exigem_seus_campos(self, tmp_path, capsys):
        regras = tmp_path / "regras.json"
        regras.write_text(
            json.dumps(
                {"criterios": [{"tipo": "conjunto", "campo": "cor", "permitidos": ["azul"]}]}
            ),
            encoding="utf-8",
        )
        pecas = tmp_path / "pecas.csv"
        pecas.write_text("identificador,cor\nQL-001,azul\n", encoding="utf-8")
        assert main(["validar", str(pecas), "--regras", str(regras)]) == 0

    def test_arquivo_inexistente_sai_com_dois(self, tmp_path, capsys):
        assert main(["validar", str(tmp_path / "nao.csv")]) == 2
        assert "erro" in capsys.readouterr().err


class TestCliLoteJson:
    def test_lista_valida(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.json"
        arquivo.write_text(
            json.dumps(
                [
                    {"identificador": "QL-001", "peso": 100, "cor": "azul", "comprimento": 15},
                    {"identificador": "QL-002", "peso": 80, "cor": "azul", "comprimento": 15},
                ]
            ),
            encoding="utf-8",
        )
        codigo = main(["lote", str(arquivo), "--quieto", "--json"])
        dados = json.loads(capsys.readouterr().out)
        assert codigo == 0
        assert dados["total"] == 2
        assert dados["aprovadas"] == 1
        assert dados["por_motivo"] == {"peso": 1}

    def test_saida_igual_ao_csv(self, tmp_path, capsys):
        conteudo = [{"identificador": "QL-001", "peso": 100, "cor": "azul", "comprimento": 15}]
        csv_json = tmp_path / "pecas.json"
        csv_json.write_text(json.dumps(conteudo), encoding="utf-8")
        csv_txt = tmp_path / "pecas.csv"
        csv_txt.write_text(
            "identificador,peso,cor,comprimento\nQL-001,100,azul,15\n", encoding="utf-8"
        )
        main(["lote", str(csv_json), "--quieto", "--json"])
        de_json = json.loads(capsys.readouterr().out)
        main(["lote", str(csv_txt), "--quieto", "--json"])
        de_csv = json.loads(capsys.readouterr().out)
        assert de_json == de_csv

    def test_campo_faltando_vira_peca_reprovada(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.json"
        arquivo.write_text(
            json.dumps([{"identificador": "QL-001", "cor": "azul", "comprimento": 15}]),
            encoding="utf-8",
        )
        main(["lote", str(arquivo), "--quieto", "--json"])
        dados = json.loads(capsys.readouterr().out)
        assert dados["reprovadas"] == 1
        assert dados["por_motivo"] == {"peso": 1}

    def test_json_malformado_retorna_erro(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.json"
        arquivo.write_text("[{", encoding="utf-8")
        assert main(["lote", str(arquivo)]) == 2
        assert "JSON inválido" in capsys.readouterr().err

    def test_json_sem_lista_retorna_erro(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.json"
        arquivo.write_text('{"identificador": "QL-001"}', encoding="utf-8")
        assert main(["lote", str(arquivo)]) == 2
        assert "lista de peças" in capsys.readouterr().err

    def test_item_que_nao_e_objeto_retorna_erro(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.json"
        arquivo.write_text('["QL-001"]', encoding="utf-8")
        assert main(["lote", str(arquivo)]) == 2
        assert "não é um objeto" in capsys.readouterr().err

    def test_extensao_desconhecida_retorna_erro(self, tmp_path, capsys):
        arquivo = tmp_path / "pecas.txt"
        arquivo.write_text("", encoding="utf-8")
        assert main(["lote", str(arquivo)]) == 2
        assert "não suportada" in capsys.readouterr().err
