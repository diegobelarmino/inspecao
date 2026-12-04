import pytest

from inspecao import Conjunto, Faixa


class TestFaixa:
    def test_valor_dentro_da_faixa_passa(self):
        assert Faixa("peso", 95, 105).avaliar(100) is None

    def test_limites_sao_inclusivos(self):
        faixa = Faixa("peso", 95, 105)
        assert faixa.avaliar(95) is None
        assert faixa.avaliar(105) is None

    def test_abaixo_do_minimo_reprova(self):
        falha = Faixa("peso", 95, 105, unidade="g").avaliar(80)
        assert falha is not None
        assert falha.campo == "peso"
        assert falha.mensagem == "Peso de 80 g fora da faixa de 95 g a 105 g."

    def test_acima_do_maximo_reprova(self):
        falha = Faixa("comprimento", 10, 20, unidade="cm").avaliar(25)
        assert falha is not None
        assert falha.mensagem == "Comprimento de 25 cm fora da faixa de 10 cm a 20 cm."

    def test_valor_ausente_reprova(self):
        falha = Faixa("peso", 95, 105).avaliar(None)
        assert falha is not None
        assert falha.mensagem == "Peso não informado."

    def test_valor_nao_numerico_reprova(self):
        falha = Faixa("peso", 95, 105).avaliar("cem")
        assert falha is not None
        assert "deve ser numérico" in falha.mensagem

    def test_booleano_nao_conta_como_numero(self):
        assert Faixa("peso", 0, 2).avaliar(True) is not None

    def test_faixa_invertida_e_invalida(self):
        with pytest.raises(ValueError):
            Faixa("peso", 105, 95)

    def test_falha_exibe_a_mensagem(self):
        falha = Faixa("peso", 95, 105).avaliar(10)
        assert str(falha) == falha.mensagem


class TestConjunto:
    def test_opcao_permitida_passa(self):
        conjunto = Conjunto("cor", {"azul", "verde"})
        assert conjunto.avaliar("azul") is None

    def test_comparacao_ignora_caixa_e_espacos(self):
        conjunto = Conjunto("cor", {"azul", "verde"})
        assert conjunto.avaliar("  VERDE ") is None

    def test_opcao_invalida_reprova(self):
        falha = Conjunto("cor", {"azul", "verde"}).avaliar("vermelha")
        assert falha is not None
        assert falha.mensagem == "Cor 'vermelha' não permitido. Aceitos: azul, verde."

    def test_valor_ausente_reprova(self):
        falha = Conjunto("cor", {"azul"}).avaliar(None)
        assert falha is not None
        assert falha.mensagem == "Cor não informado."

    def test_texto_vazio_reprova(self):
        assert Conjunto("cor", {"azul"}).avaliar("   ") is not None

    def test_lista_de_opcoes_vazia_e_invalida(self):
        with pytest.raises(ValueError):
            Conjunto("cor", set())
