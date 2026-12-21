"""Testes do case ADTIS. Rodar com: python -m unittest discover -s tests -v

Os testes de contagem usam db/adtis.sqlite, gerado por `python src/etl.py`.
"""
import pathlib
import sqlite3
import sys
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import analise as A  # noqa: E402
import etl  # noqa: E402


class CnpjTest(unittest.TestCase):
    def test_cnpj_valido_conhecido(self):
        self.assertTrue(etl.cnpj_valido("11222333000181"))

    def test_digito_verificador_errado(self):
        self.assertFalse(etl.cnpj_valido("11222333000180"))

    def test_sequencia_repetida_invalida(self):
        self.assertFalse(etl.cnpj_valido("00000000000000"))


class TaxaTest(unittest.TestCase):
    def test_taxa_usa_so_aprovadas_e_reprovadas(self):
        # 46 aprovadas, 80 reprovadas; indeferidas e em análise ficam fora (enunciado)
        self.assertAlmostEqual(A.taxa(46, 46 + 80), 46 / 126)

    def test_taxa_sem_decisoes(self):
        self.assertIsNone(A.taxa(0, 0))


class BaseLimpaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.banco = RAIZ / "db" / "adtis.sqlite"
        if not cls.banco.exists():
            raise unittest.SkipTest("Rode `python src/etl.py` antes dos testes.")
        cls.con = sqlite3.connect(cls.banco)

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "con"):
            cls.con.close()

    def conta(self, tabela):
        return self.con.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]

    def test_startups_sem_duplicados(self):
        self.assertEqual(self.conta("startups"), 110)

    def test_participacoes_limpas(self):
        self.assertEqual(self.conta("participacoes"), 155)

    def test_participacoes_apontam_para_startups_existentes(self):
        orfas = self.con.execute(
            "SELECT COUNT(*) FROM participacoes p LEFT JOIN startups s "
            "ON s.id_startup = p.id_startup WHERE s.id_startup IS NULL").fetchone()[0]
        self.assertEqual(orfas, 0)

    def test_trl_dentro_da_faixa(self):
        fora = self.con.execute(
            "SELECT COUNT(*) FROM startups WHERE trl IS NOT NULL AND (trl < 1 OR trl > 9)").fetchone()[0]
        self.assertEqual(fora, 0)


if __name__ == "__main__":
    unittest.main()
