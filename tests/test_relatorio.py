from inspecao import Armazem, Conjunto, Faixa, Inspecao, Peca, Relatorio


def inspecionar(pecas, armazem=None):
    inspecao = Inspecao(
        [
            Faixa("peso", 95, 105),
            Conjunto("cor", {"azul", "verde"}),
        ]
    )
    resultados = inspecao.avaliar_lote(pecas)
    if armazem is not None:
        for resultado in resultados:
            if resultado.aprovado:
                armazem.adicionar(resultado.peca)
    return Relatorio.de(resultados, armazem)


class TestRelatorio:
    def test_totais_de_aprovadas_e_reprovadas(self):
        relatorio = inspecionar(
            [
                Peca("A", peso=100, cor="azul"),
                Peca("B", peso=80, cor="azul"),
                Peca("C", peso=100, cor="verde"),
            ]
        )
        assert relatorio.total == 3
        assert relatorio.aprovadas == 2
        assert relatorio.reprovadas == 1

    def test_uma_peca_conta_em_todos_os_motivos(self):
        relatorio = inspecionar([Peca("A", peso=110, cor="amarela")])
        assert relatorio.por_motivo == {"cor": 1, "peso": 1}

    def test_lista_de_reprovadas_preserva_ordem(self):
        relatorio = inspecionar(
            [
                Peca("A", peso=110, cor="azul"),
                Peca("B", peso=100, cor="azul"),
                Peca("C", peso=100, cor="vermelha"),
            ]
        )
        assert [peca.identificador for peca in relatorio.reprovadas_pecas] == ["A", "C"]

    def test_caixas(self):
        armazem = Armazem(capacidade=2)
        relatorio = inspecionar(
            [
                Peca("A", peso=100, cor="azul"),
                Peca("B", peso=100, cor="azul"),
                Peca("C", peso=100, cor="azul"),
            ],
            armazem,
        )
        assert relatorio.caixas_fechadas == 1
        assert relatorio.caixas_usadas == 2

    def test_sem_armazem_nao_ha_caixas(self):
        relatorio = inspecionar([Peca("A", peso=100, cor="azul")])
        assert relatorio.caixas_fechadas == 0
        assert relatorio.caixas_usadas == 0

    def test_como_dict(self):
        relatorio = inspecionar([Peca("A", peso=80, cor="amarela")])
        assert relatorio.como_dict() == {
            "total": 1,
            "aprovadas": 0,
            "reprovadas": 1,
            "por_motivo": {"cor": 1, "peso": 1},
            "reprovadas_pecas": ["A"],
            "caixas_fechadas": 0,
            "caixas_usadas": 0,
        }
