import pytest

from inspecao import Conjunto, Faixa, Inspecao, Peca, Regex


def regra_padrao() -> Inspecao:
    return Inspecao(
        [
            Faixa("peso", 95, 105, unidade="g"),
            Conjunto("cor", {"azul", "verde"}),
            Faixa("comprimento", 10, 20, unidade="cm"),
        ]
    )


class TestPeca:
    def test_identificador_e_atributos(self):
        peca = Peca("QL-001", peso=100, cor="azul")
        assert peca.identificador == "QL-001"
        assert peca.valor("peso") == 100
        assert peca.valor("inexistente") is None

    def test_valor_do_identificador(self):
        assert Peca("QL-001").valor("identificador") == "QL-001"

    def test_identificador_tem_prioridade_sobre_atributo_de_mesmo_nome(self):
        assert Peca("QL-001", identificador="outro").valor("identificador") == "QL-001"

    def test_criterio_pode_validar_o_identificador(self):
        resultado = Inspecao([Regex("identificador", r"QL-\d{3}")]).avaliar(Peca("XX-1"))
        assert resultado.campos_reprovados == ("identificador",)
        assert Inspecao([Regex("identificador", r"QL-\d{3}")]).avaliar(Peca("QL-001")).aprovado

    def test_atributos_sao_imutaveis(self):
        peca = Peca("QL-001", peso=100)
        with pytest.raises(TypeError):
            peca.atributos["peso"] = 90  # type: ignore[index]

    def test_identificador_vazio_e_invalido(self):
        with pytest.raises(ValueError):
            Peca("   ")

    def test_representacao_lista_os_atributos(self):
        assert repr(Peca("QL-001", peso=100)) == "Peca('QL-001', peso=100)"


class TestInspecao:
    def test_peca_valida_e_aprovada(self):
        resultado = regra_padrao().avaliar(Peca("QL-001", peso=100, cor="Azul", comprimento=15))
        assert resultado.aprovado
        assert resultado.falhas == ()

    def test_todos_os_criterios_sao_avaliados(self):
        resultado = regra_padrao().avaliar(Peca("QL-015", peso=110, cor="amarela", comprimento=25))
        assert not resultado.aprovado
        assert resultado.campos_reprovados == ("peso", "cor", "comprimento")
        assert len(resultado.motivos) == 3

    def test_um_motivo_de_cada_tipo(self):
        resultado = regra_padrao().avaliar(Peca("QL-013", peso=80, cor="azul", comprimento=15))
        assert resultado.campos_reprovados == ("peso",)
        assert resultado.motivos == ("Peso de 80 g fora da faixa de 95 g a 105 g.",)

    def test_campo_ausente_reprova(self):
        resultado = regra_padrao().avaliar(Peca("QL-002", cor="azul"))
        assert resultado.campos_reprovados == ("peso", "comprimento")

    def test_avaliar_lote(self):
        resultados = regra_padrao().avaliar_lote(
            [
                Peca("A", peso=100, cor="azul", comprimento=15),
                Peca("B", peso=10, cor="azul", comprimento=15),
            ]
        )
        assert [item.aprovado for item in resultados] == [True, False]

    def test_inspecao_sem_criterios_e_invalida(self):
        with pytest.raises(ValueError):
            Inspecao([])

    def test_campos_duplicados_sao_rejeitados(self):
        with pytest.raises(ValueError, match="duplicados"):
            Inspecao([Faixa("peso", 0, 1), Faixa("peso", 0, 2)])
