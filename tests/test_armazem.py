import pytest

from inspecao import Armazem, Caixa, Peca


def peca(numero: int) -> Peca:
    return Peca(f"QL-{numero:03d}", peso=100)


class TestArmazem:
    def test_primeira_peca_abre_caixa_um(self):
        armazem = Armazem()
        evento = armazem.adicionar(peca(1))
        assert evento.caixa.numero == 1
        assert evento.caixa.ocupacao == 1
        assert not evento.fechou
        assert armazem.caixa_aberta is not None
        assert armazem.caixa_aberta.numero == 1

    def test_decima_peca_fecha_a_caixa(self):
        armazem = Armazem(capacidade=10)
        for numero in range(1, 11):
            evento = armazem.adicionar(peca(numero))
        assert evento.fechou
        assert evento.caixa.fechada
        assert armazem.caixa_aberta is None
        assert len(armazem.caixas_fechadas) == 1

    def test_proxima_peca_abre_caixa_dois(self):
        armazem = Armazem(capacidade=2)
        armazem.adicionar(peca(1))
        armazem.adicionar(peca(2))
        evento = armazem.adicionar(peca(3))
        assert evento.caixa.numero == 2
        assert evento.caixa.ocupacao == 1

    def test_totais(self):
        armazem = Armazem(capacidade=2)
        for numero in range(1, 4):
            armazem.adicionar(peca(numero))
        assert armazem.total_armazenadas == 3
        assert armazem.caixas_usadas == 2
        assert len(armazem.caixas) == 2

    def test_caixa_vazia(self):
        assert Caixa(numero=1, capacidade=10, pecas=()).vazia

    def test_capacidade_invalida(self):
        with pytest.raises(ValueError):
            Armazem(capacidade=0)

    def test_capacidade_precisa_ser_inteira(self):
        with pytest.raises(TypeError):
            Armazem(capacidade=2.5)  # type: ignore[arg-type]
