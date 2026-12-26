import unittest
from datetime import datetime, timedelta

from modelo import (Chamado, FilaDeAtendimento, Prioridade, Solicitante,
                    Status, Tecnico, TransicaoInvalida)


def novo_chamado(prioridade=Prioridade.MEDIA, criado_em=None):
    return Chamado("Impressora nao imprime", "Erro na fila de impressao",
                   Solicitante("Ana", "ana@exemplo.com", "Financeiro"),
                   prioridade, criado_em)


class TestChamado(unittest.TestCase):
    def test_fluxo_feliz(self):
        c = novo_chamado()
        t = Tecnico("Bruno", "bruno@exemplo.com", "infra")
        c.atribuir(t)
        self.assertEqual(c.status, Status.EM_ATENDIMENTO)
        self.assertEqual(t.chamados_ativos, 1)
        c.aguardar_solicitante()
        c.retomar()
        c.resolver()
        self.assertEqual(t.chamados_ativos, 0)
        c.fechar()
        self.assertEqual(c.status, Status.FECHADO)

    def test_transicao_invalida(self):
        c = novo_chamado()
        with self.assertRaises(TransicaoInvalida):
            c.resolver()  # aberto nao resolve direto

    def test_polimorfismo_papel(self):
        pessoas = [Solicitante("Ana", "a@exemplo.com"),
                   Tecnico("Bruno", "b@exemplo.com")]
        self.assertEqual([p.papel() for p in pessoas],
                         ["solicitante", "tecnico"])

    def test_sla(self):
        antigo = datetime.now() - timedelta(hours=30)
        c = novo_chamado(Prioridade.ALTA, criado_em=antigo)  # SLA 24h
        self.assertTrue(c.sla_estourado())
        c.atribuir(Tecnico("Bruno", "b@exemplo.com"))
        c.resolver()
        self.assertFalse(c.sla_estourado())

    def test_comentarios_imutaveis_por_fora(self):
        c = novo_chamado()
        c.comentar(c.solicitante, "Segue print do erro")
        self.assertEqual(len(c.comentarios), 1)
        with self.assertRaises(AttributeError):
            c.comentarios.append("hack")  # tupla, nao lista


class TestFila(unittest.TestCase):
    def test_despacho_balanceado_e_prioridade(self):
        fila = FilaDeAtendimento()
        for p in (Prioridade.BAIXA, Prioridade.CRITICA,
                  Prioridade.MEDIA, Prioridade.ALTA):
            fila.adicionar(novo_chamado(p))
        self.assertEqual(fila.pendentes()[0].prioridade, Prioridade.CRITICA)
        tecnicos = [Tecnico("T1", "t1@exemplo.com"),
                    Tecnico("T2", "t2@exemplo.com")]
        self.assertEqual(fila.despachar(tecnicos), 4)
        self.assertEqual([t.chamados_ativos for t in tecnicos], [2, 2])
        self.assertEqual(fila.pendentes(), [])


if __name__ == "__main__":
    unittest.main()
