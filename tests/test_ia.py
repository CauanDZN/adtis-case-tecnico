"""Testes das verificações e do catálogo de consultas da seção de IA (sem chamar a API)."""
import os
import pathlib
import sys
import unittest
from unittest import mock

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import ia_recursos as IR  # noqa: E402


class VerificaNumeros(unittest.TestCase):
    def test_numero_que_esta_nos_fatos_passa(self):
        self.assertEqual(IR.numeros_nao_conferidos("há 332 oportunidades", ["332"]), [])

    def test_numero_inventado_aparece(self):
        self.assertEqual(IR.numeros_nao_conferidos("há 999 startups", ["110"]), ["999"])

    def test_formato_brasileiro_e_comparado_so_por_digitos(self):
        self.assertEqual(IR.numeros_nao_conferidos("R$ 4.590.000 aprovados", ["R$ 4.590.000"]), [])


class CatalogoDeConsultas(unittest.TestCase):
    def test_consulta_fora_do_catalogo_e_rejeitada(self):
        self.assertIsNone(IR.valida_consulta({"consulta": "DROP TABLE startups", "parametros": {}}))

    def test_parametros_sao_normalizados(self):
        r = IR.valida_consulta({"consulta": "oportunidades_por_edital", "parametros": {"id_edital": " ed03 "}})
        self.assertEqual(r["parametros"], {"id_edital": "ED03"})

    def test_parametro_invalido_e_rejeitado(self):
        self.assertIsNone(IR.valida_consulta({"consulta": "oportunidades_com_prazo", "parametros": {"dias": "x"}}))

    def test_top_prioridade_tem_limite(self):
        r = IR.valida_consulta({"consulta": "top_prioridade", "parametros": {"n": 9999}})
        self.assertEqual(r["parametros"]["n"], 50)

    def test_fallback_offline_entende_trl_e_municipio(self):
        r = IR.interpreta_offline("startups com TRL de 4 a 6", ["Telemedicina"])
        self.assertEqual(r["consulta"], "startups_por_faixa_trl")
        self.assertEqual((r["parametros"]["trl_min"], r["parametros"]["trl_max"]), (4, 6))

    def test_fallback_offline_entende_edital(self):
        r = IR.interpreta_offline("oportunidades do ed03", [])
        self.assertEqual(r, {"consulta": "oportunidades_por_edital", "parametros": {"id_edital": "ED03"}})

    def test_executa_filtra_por_segmento_sem_sql(self):
        ops = [{"segmento": "Telemedicina", "id_edital": "ED01"}, {"segmento": "Biotecnologia", "id_edital": "ED02"}]
        c = {"consulta": "oportunidades_por_segmento", "parametros": {"segmento": "telemedicina"}}
        self.assertEqual(len(IR.executa_consulta(c, ops, [])), 1)


class ModoOffline(unittest.TestCase):
    def test_resumo_sem_chave_usa_texto_local_e_passa_verificacao(self):
        m = {"startups": "110", "recurso_aprovado": "R$ 4.590.000", "taxa_geral": "36,5%",
             "oportunidades": "332", "maior_edital": "ED01", "maior_valor": "R$ 10.146.450"}
        with mock.patch.dict(os.environ, {}, clear=True):
            r = IR.resumo_executivo(m)
        self.assertEqual(r["origem"], "offline")
        self.assertEqual(r["verificacao"], "ok")

    def test_padronizacao_sem_chave_so_limpa_espacos(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            linhas = IR.propoe_padronizacao("segmento", ["  telemedicina "])
        self.assertEqual(linhas[0][2], "Telemedicina")
        self.assertEqual(linhas[0][4], "pendente")

    def test_pares_parecidos_ordenados(self):
        pares = IR.pares_parecidos({"ST1": "ImunoScan", "ST2": "Imunoscan", "ST3": "Zeta Health"})
        self.assertEqual([(a, b) for a, b, _ in pares], [("ST1", "ST2")])


if __name__ == "__main__":
    unittest.main()
