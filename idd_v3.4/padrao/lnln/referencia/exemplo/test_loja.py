# Copyright (c) 2026 Oscar Neris (https://github.com/osnrjr)
# SPDX-License-Identifier: MIT
"""Teste com dois usuários (especificação, seção 10.6).  Rodar:  python3 -m unittest test_loja.py"""
import json
import sqlite3
import unittest
from unittest import mock

import loja

CHAVE = json.loads((loja.AQUI.parents[1] / 'vetores-teste.json').read_text(encoding='utf-8'))['chave_de_teste']


class DoisUsuarios(unittest.TestCase):
    def setUp(self):
        self.bd = loja.abrir_banco()
        self.addCleanup(self.bd.close)
        self.uuid, self.codigo = loja.criar_pedido(self.bd, 'bruno', 'pedido de Bruno', CHAVE)

    def eventos(self):
        return [e for (e,) in self.bd.execute('SELECT evento FROM evento ORDER BY rowid')]

    def test_ana_nao_ve_nem_muda_o_pedido_de_bruno(self):
        """Ana usa os identificadores VERDADEIROS: o teste supõe que eles já vazaram."""
        self.assertIsNone(loja.buscar(self.bd, 'ana', self.codigo, '198.51.100.7'))
        self.assertIsNone(loja.ver(self.bd, 'ana', self.uuid))
        self.assertFalse(loja.alterar(self.bd, 'ana', self.uuid, 'trocado'))
        self.assertFalse(loja.excluir(self.bd, 'ana', self.uuid))
        self.assertEqual(loja.ver(self.bd, 'bruno', self.uuid), 'pedido de Bruno')

    def test_bruno_consegue_tudo(self):
        """Confirma que a recusa a Ana veio da permissão, e não de algo quebrado."""
        self.assertEqual(loja.buscar(self.bd, 'bruno', self.codigo.lower(), '203.0.113.9'), self.uuid)
        self.assertTrue(loja.alterar(self.bd, 'bruno', self.uuid, 'novo'))
        self.assertEqual(loja.ver(self.bd, 'bruno', self.uuid), 'novo')
        self.assertTrue(loja.excluir(self.bd, 'bruno', self.uuid))

    def test_sem_o_dono_na_consulta_o_uuid_nao_protege(self):
        self.assertEqual(loja.ver_ERRADO(self.bd, 'ana', self.uuid), 'pedido de Bruno')      # IDOR

    def test_so_o_erro_de_digitacao_tem_aviso_e_os_registros_sao_diferentes(self):
        inexistente = loja.lnln.gerar('Q9', CHAVE)
        errado = self.codigo[:-1] + ('1' if self.codigo[-1] != '1' else '2')
        for digitado in (self.codigo, inexistente):             # de Bruno e inexistente: a mesma resposta
            self.assertIsNone(loja.buscar(self.bd, 'ana', digitado, '198.51.100.7'))
        for digitado in (errado, 'abc'):                        # erro de digitação: aviso próprio
            with self.assertRaises(loja.CodigoInvalido):
                loja.buscar(self.bd, 'ana', digitado, '198.51.100.7')
        self.assertEqual(self.eventos(), ['SEM_PERMISSAO', 'INEXISTENTE', 'VERIFICADOR_INVALIDO', 'TAMANHO_INVALIDO'])
        gravado = str(self.bd.execute('SELECT * FROM evento').fetchall())
        self.assertNotIn(self.codigo, gravado)

    def test_limite_por_usuario(self):
        for _ in range(loja.MAXIMO):
            loja.buscar(self.bd, 'ana', loja.lnln.gerar('Q9', CHAVE), '198.51.100.7')
        with self.assertRaises(loja.MuitasTentativas):
            loja.buscar(self.bd, 'ana', self.codigo, '198.51.100.7')
        self.assertEqual(loja.buscar(self.bd, 'bruno', self.codigo, '198.51.100.7'), self.uuid)   # mesma rede

    def test_erro_de_digitacao_tambem_conta_no_limite(self):
        for _ in range(loja.MAXIMO):
            with self.assertRaises(loja.CodigoInvalido):
                loja.buscar(self.bd, 'ana', 'abc', '198.51.100.7')
        with self.assertRaises(loja.MuitasTentativas):
            loja.buscar(self.bd, 'ana', 'abc', '198.51.100.7')

    def test_colisao_sorteia_outro_codigo(self):
        outro = loja.lnln.gerar('Q9', CHAVE)
        with mock.patch.object(loja.lnln, 'gerar', side_effect=[self.codigo, outro]):
            self.assertEqual(loja.criar_pedido(self.bd, 'ana', 'x')[1], outro)
        with mock.patch.object(loja.lnln, 'gerar', return_value='A1A1A1A1A1A1A1A1'), self.assertRaises(sqlite3.IntegrityError):
            loja.criar_pedido(self.bd, 'ana', 'x')          # CHECK não é colisão: o erro aparece


if __name__ == '__main__':
    unittest.main()
