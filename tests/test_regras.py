import json
import sys

import pytest

from inspecao import Conjunto, Faixa, Regex, carregar_regras


def escrever(tmp_path, nome: str, texto: str) -> str:
    caminho = tmp_path / nome
    caminho.write_text(texto, encoding="utf-8")
    return str(caminho)


class TestCarregarJson:
    def test_tres_tipos_de_criterio(self, tmp_path):
        caminho = escrever(
            tmp_path,
            "regras.json",
            json.dumps(
                {
                    "criterios": [
                        {"tipo": "faixa", "campo": "peso", "minimo": 95, "maximo": 105},
                        {"tipo": "conjunto", "campo": "cor", "permitidos": ["azul", "verde"]},
                        {"tipo": "regex", "campo": "lote", "padrao": r"LOT-\d{3}"},
                    ]
                }
            ),
        )
        criterios = carregar_regras(caminho)
        assert [type(criterio) for criterio in criterios] == [Faixa, Conjunto, Regex]
        assert criterios[0].avaliar(100) is None
        assert criterios[0].avaliar(80) is not None
        assert criterios[1].avaliar("AZUL") is None
        assert criterios[2].avaliar("LOT-001") is None

    def test_unidade_e_rotulo_opcionais(self, tmp_path):
        caminho = escrever(
            tmp_path,
            "regras.json",
            json.dumps(
                {"criterios": [{"tipo": "faixa", "campo": "peso", "minimo": 0, "maximo": 1}]}
            ),
        )
        criterio = carregar_regras(caminho)[0]
        assert criterio.unidade == ""
        assert criterio.rotulo is None

    def test_json_com_bom(self, tmp_path):
        caminho = tmp_path / "regras.json"
        conteudo = b'{"criterios": [{"tipo": "faixa", "campo": "p", "minimo": 0, "maximo": 1}]}'
        caminho.write_bytes(b"\xef\xbb\xbf" + conteudo)
        assert len(carregar_regras(caminho)) == 1


class TestCarregarToml:
    @pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib exige Python 3.11+")
    def test_tres_tipos_de_criterio(self, tmp_path):
        caminho = escrever(
            tmp_path,
            "regras.toml",
            '[[criterios]]\ntipo = "faixa"\ncampo = "peso"\nminimo = 95\nmaximo = 105\n\n'
            '[[criterios]]\ntipo = "conjunto"\ncampo = "cor"\npermitidos = ["azul"]\n',
        )
        criterios = carregar_regras(caminho)
        assert [type(criterio) for criterio in criterios] == [Faixa, Conjunto]

    @pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib exige Python 3.11+")
    def test_toml_invalido(self, tmp_path):
        caminho = escrever(tmp_path, "regras.toml", "criterios = [")
        with pytest.raises(ValueError, match="TOML inválido"):
            carregar_regras(caminho)


class TestErros:
    def test_extensao_desconhecida(self, tmp_path):
        caminho = escrever(tmp_path, "regras.yaml", "criterios: []")
        with pytest.raises(ValueError, match="não suportada"):
            carregar_regras(caminho)

    def test_json_invalido(self, tmp_path):
        caminho = escrever(tmp_path, "regras.json", "{")
        with pytest.raises(ValueError, match="JSON inválido"):
            carregar_regras(caminho)

    def test_sem_criterios(self, tmp_path):
        caminho = escrever(tmp_path, "regras.json", '{"criterios": []}')
        with pytest.raises(ValueError, match="não vazia"):
            carregar_regras(caminho)

    def test_raiz_nao_e_objeto(self, tmp_path):
        caminho = escrever(tmp_path, "regras.json", "[]")
        with pytest.raises(ValueError, match="raiz"):
            carregar_regras(caminho)

    def test_tipo_desconhecido(self, tmp_path):
        caminho = escrever(
            tmp_path, "regras.json", json.dumps({"criterios": [{"tipo": "media", "campo": "peso"}]})
        )
        with pytest.raises(ValueError, match="critério 1.*'tipo'"):
            carregar_regras(caminho)

    def test_campo_ausente(self, tmp_path):
        caminho = escrever(
            tmp_path, "regras.json", json.dumps({"criterios": [{"tipo": "faixa", "minimo": 0}]})
        )
        with pytest.raises(ValueError, match="'campo'"):
            carregar_regras(caminho)

    def test_minimo_maior_que_maximo_aponta_o_criterio(self, tmp_path):
        caminho = escrever(
            tmp_path,
            "regras.json",
            json.dumps(
                {"criterios": [{"tipo": "faixa", "campo": "peso", "minimo": 105, "maximo": 95}]}
            ),
        )
        with pytest.raises(ValueError, match="critério 1"):
            carregar_regras(caminho)

    def test_permitidos_nao_e_lista_de_texto(self, tmp_path):
        caminho = escrever(
            tmp_path,
            "regras.json",
            json.dumps({"criterios": [{"tipo": "conjunto", "campo": "cor", "permitidos": [1]}]}),
        )
        with pytest.raises(ValueError, match="'permitidos'"):
            carregar_regras(caminho)

    def test_booleano_nao_e_numero(self, tmp_path):
        caminho = escrever(
            tmp_path,
            "regras.json",
            json.dumps(
                {"criterios": [{"tipo": "faixa", "campo": "peso", "minimo": True, "maximo": 1}]}
            ),
        )
        with pytest.raises(ValueError, match="numérico"):
            carregar_regras(caminho)


class TestCliComRegras:
    def test_coluna_extra_alimenta_a_regra(self, tmp_path, capsys):
        from inspecao.cli import main

        regras = escrever(
            tmp_path,
            "regras.json",
            json.dumps({"criterios": [{"tipo": "regex", "campo": "lote", "padrao": r"LOT-\d{3}"}]}),
        )
        pecas = tmp_path / "pecas.csv"
        pecas.write_text("identificador,lote\nQL-001,LOT-042\nQL-002,LOT-42\n", encoding="utf-8")

        main(["lote", str(pecas), "--quieto", "--json", "--regras", regras])
        dados = json.loads(capsys.readouterr().out)
        assert dados["aprovadas"] == 1
        assert dados["por_motivo"] == {"lote": 1}

    def test_coluna_numerica_extra_vira_numero(self, tmp_path, capsys):
        from inspecao.cli import main

        regras = escrever(
            tmp_path,
            "regras.json",
            json.dumps(
                {"criterios": [{"tipo": "faixa", "campo": "dureza", "minimo": 50, "maximo": 60}]}
            ),
        )
        pecas = tmp_path / "pecas.csv"
        pecas.write_text("identificador,dureza\nQL-001,55\nQL-002,70\n", encoding="utf-8")

        main(["lote", str(pecas), "--quieto", "--json", "--regras", regras])
        dados = json.loads(capsys.readouterr().out)
        assert dados["aprovadas"] == 1
        assert dados["por_motivo"] == {"dureza": 1}

    def test_lote_usa_regras_do_arquivo(self, tmp_path, capsys):
        from inspecao.cli import main

        regras = escrever(
            tmp_path,
            "regras.json",
            json.dumps(
                {"criterios": [{"tipo": "faixa", "campo": "peso", "minimo": 0, "maximo": 50}]}
            ),
        )
        pecas = tmp_path / "pecas.csv"
        pecas.write_text(
            "identificador,peso,cor,comprimento\nQL-001,40,amarela,999\n", encoding="utf-8"
        )

        assert main(["lote", str(pecas), "--quieto", "--json", "--regras", regras]) == 0
        assert json.loads(capsys.readouterr().out)["aprovadas"] == 1

    def test_avaliar_com_regra_so_de_peso(self, tmp_path, capsys):
        from inspecao.cli import main

        regras = escrever(
            tmp_path,
            "regras.json",
            json.dumps(
                {"criterios": [{"tipo": "faixa", "campo": "peso", "minimo": 0, "maximo": 50}]}
            ),
        )
        codigo = main(
            ["avaliar", "--id", "X", "--peso", "40", "--comprimento", "999", "--regras", regras]
        )
        assert codigo == 0
        assert "X: aprovada" in capsys.readouterr().out

    def test_arquivo_de_regras_inexistente(self, tmp_path, capsys):
        from inspecao.cli import main

        assert main(["lote", str(tmp_path / "x.csv"), "--regras", str(tmp_path / "nao.json")]) == 2
        assert "erro" in capsys.readouterr().err
