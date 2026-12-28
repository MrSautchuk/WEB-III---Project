# Copyright (c) 2026 Oscar Neris (https://github.com/osnrjr)
# SPDX-License-Identifier: MIT
"""Testes da implementação de referência LNLN 1.0.2.  Rodar:  python -m unittest test_lnln.py

Cópia local: sem a classe EntradasTests, que confere arquivos mantidos só no repositório de origem.
"""
import contextlib
import io
import json
import logging
import os
import random
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from itertools import combinations
from pathlib import Path
from unittest import mock

import lnln
import registro

logging.getLogger('lnln').addHandler(logging.NullHandler())      # os avisos esperados não poluem a saída

VETORES = json.loads((Path(__file__).resolve().parents[2] / 'vetores-teste.json').read_text(encoding='utf-8'))
EXEMPLO = VETORES['validos'][0]['canonico']
CHAVE = VETORES['chave_de_teste']


class VetoresTests(unittest.TestCase):
    def test_constantes_normativas(self):
        self.assertEqual(lnln.VERSAO, VETORES['versao_especificacao'])
        self.assertEqual(list(lnln.PESOS), VETORES['pesos'])
        self.assertEqual(lnln.MODULO, VETORES['modulo'])
        self.assertEqual(list(lnln.TIPOS_RESERVADOS), VETORES['tipos_reservados'])

    def test_validos(self):
        for v in VETORES['validos']:
            with self.subTest(dados=v['dados_14']):
                self.assertEqual(lnln.montar(v['dados_14']), v['canonico'])
                self.assertEqual(lnln.formatar(v['canonico']), v['formatado'])
                self.assertEqual(lnln.extrair_tipo(v['formatado']), v['tipo'])
                self.assertEqual(lnln.extrair_dados(v['formatado']), v['dados_14'])
                self.assertTrue(lnln.validar(v['formatado']))
                self.assertEqual(str(lnln.para_inteiro(v['formatado'])), v['inteiro'])
                self.assertEqual(lnln.de_inteiro(int(v['inteiro'])), v['canonico'])

    def test_invalidos_com_codigo_de_erro(self):
        for v in VETORES['invalidos']:
            with self.subTest(entrada=v['entrada']):
                self.assertEqual(lnln.validar(v['entrada']).erro, v['erro'])

    def test_normalizacao_e_tipo_esperado(self):
        for v in VETORES['normalizacao']:
            self.assertEqual(lnln.validar(v['entrada']).canonico, v['canonico'])
        for v in VETORES['tipo_esperado']:
            r = lnln.validar(v['entrada'], v['tipo_esperado'])
            self.assertEqual((r.valido, r.aviso), (True, v['aviso']))         # o tipo avisa, mas não invalida


    def test_derivacao_pela_chave(self):
        for v in VETORES['derivacao_tipo']:
            self.assertEqual(registro.sortear_tipo(v['classe'], v['usados'], CHAVE), v['tipo'])
        outra = VETORES['derivacao_tipo_outra_chave']
        for v in outra['tipos']:
            self.assertEqual(registro.sortear_tipo(v['classe'], [], outra['chave']), v['tipo'])
        for v in VETORES['derivacao_id']:
            self.assertEqual(lnln.gerar(v['tipo'], CHAVE, bytes.fromhex(v['sorteio_hex'])), v['canonico'])

    def test_registros(self):
        for v in VETORES['registros']:
            with self.subTest(registro=v['registro']):
                self.assertEqual([erro for erro, _ in registro.conferir(v['registro'])], v['erros'])


class GarantiasMatematicasTests(unittest.TestCase):
    def setUp(self):
        rng = random.Random(1)
        self.ids = [lnln.gerar(rng.choice(lnln.tipos_sorteaveis()), CHAVE, rng.randbytes(16)) for _ in range(60)]

    def test_pesos_distintos_nao_nulos_e_fora_dos_implicitos(self):
        self.assertEqual(len(set(lnln.PESOS)), 14)
        self.assertTrue(all(0 < p < lnln.MODULO for p in lnln.PESOS))
        # 224 = −9 e 232 = −1 (mód. 233) são os pesos implícitos do par verificador (Apêndice A).
        self.assertFalse({224, 232} & set(lnln.PESOS))

    def test_toda_troca_de_um_caractere_e_detectada(self):
        for s in [EXEMPLO, *self.ids]:
            for i in range(16):
                for ch in lnln.LETRAS + lnln.DIGITOS + '0':
                    if ch != s[i]:
                        self.assertFalse(lnln.validar(s[:i] + ch + s[i + 1:]), (s, i, ch))

    def test_toda_transposicao_e_detectada(self):
        for s in self.ids:
            for i, j in combinations(range(16), 2):
                if s[i] != s[j]:
                    t = list(s)
                    t[i], t[j] = t[j], t[i]
                    self.assertFalse(lnln.validar(''.join(t)), (s, i, j))

    def test_vizinhos_trocados_param_no_formato(self):
        for s in self.ids:
            for i in range(15):
                t = s[:i] + s[i + 1] + s[i] + s[i + 2:]
                self.assertEqual(lnln.validar(t).erro, lnln.FORMATO_INVALIDO)

    def test_conferencia_por_soma_unica_equivale_ao_validador(self):
        """A forma usada no SQL: Σ dos 16 pesos (224 e 232 no par) + 10 ≡ 0, com par ≠ Z9."""
        pesos = (*lnln.PESOS[:2], 224, 232, *lnln.PESOS[2:])
        pares = [a + b for a in lnln.LETRAS for b in lnln.DIGITOS]
        for s in self.ids:
            for par in pares:
                t = s[:2] + par + s[4:]
                soma = sum(p * lnln.valor_caractere(c) for p, c in zip(pesos, t)) + 10
                self.assertEqual(soma % 233 == 0 and par != 'Z9', bool(lnln.validar(t)), t)


class GeracaoTests(unittest.TestCase):
    def test_gera_validos_do_tipo(self):
        for tipo in ('R1', 'A1', 'Z5', 'Z9'):
            ident = lnln.gerar(tipo, CHAVE)
            self.assertTrue(lnln.validar(ident, tipo))
            self.assertEqual(lnln.extrair_tipo(ident), tipo)

    def test_recusa_tipo_malformado(self):
        for tipo in ('R0', '1R', 'r1', 'R', 'R11', '11', '', 11, None):
            with self.subTest(tipo=tipo), self.assertRaises(ValueError):
                lnln.gerar(tipo, CHAVE)

    def test_chave_obrigatoria_e_nunca_mostrada(self):
        ruim = 'segredo-curto'
        with mock.patch.dict(os.environ, clear=True), self.assertRaises(lnln.ChaveInvalida):
            lnln.gerar('R1')
        for chave in ('', ruim, CHAVE[1:], CHAVE[1:] + 'g', CHAVE + '\n'):
            with self.assertRaises(lnln.ChaveInvalida) as erro:
                lnln.gerar('R1', chave)
            self.assertNotIn(ruim, str(erro.exception))
        with mock.patch.dict(os.environ, {'LNLN_CHAVE': CHAVE}):
            self.assertTrue(lnln.validar(lnln.gerar('R1'), 'R1'))
        self.assertRegex(lnln.nova_chave(), '^[0-9a-f]{64}$')

    def test_sorteio_muda_a_cada_geracao(self):
        self.assertEqual(len({lnln.gerar('R1', CHAVE) for _ in range(2000)}), 2000)

    def test_forma_compacta_cabe_em_56_bits(self):
        maior = 234 * lnln.POR_TIPO - 1
        self.assertLess(maior, 2 ** 56)
        self.assertEqual(lnln.extrair_dados(lnln.de_inteiro(maior)), 'Z9' * 7)
        for n in (-1, maior + 1):
            with self.assertRaises(ValueError):
                lnln.de_inteiro(n)
        with self.assertRaises(ValueError):
            lnln.para_inteiro(EXEMPLO[:-1])

    def test_230_tipos_sorteaveis_e_4_reservados(self):
        tipos = lnln.tipos_sorteaveis()
        self.assertEqual((tipos[0], tipos[-1], len(set(tipos))), ('A1', 'Z5', 230))
        self.assertEqual(len({*tipos, *lnln.TIPOS_RESERVADOS}), 234)

    def test_candidatos_de_correcao_incluem_o_original(self):
        errado = EXEMPLO[:-1] + ('1' if EXEMPLO[-1] != '1' else '2')
        candidatos = lnln.candidatos_correcao(errado)
        self.assertIn(EXEMPLO, candidatos)
        self.assertTrue(all(lnln.validar(c) for c in candidatos))
        self.assertEqual(lnln.candidatos_correcao(EXEMPLO), [])


class RegistroTests(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.arquivo = Path(pasta.name) / 'tipos.json'

    def test_registrar_e_estavel_e_nao_repete(self):
        r = registro.Registro.criar(self.arquivo, CHAVE)
        tipos = [r.registrar(f'classe_{i}') for i in range(230)]
        self.assertEqual(set(tipos), set(lnln.tipos_sorteaveis()))      # todos os sorteáveis, sem repetir nem usar reservado
        with self.assertRaisesRegex(ValueError, 'cheio'):
            r.registrar('mais_uma')
        reaberto = registro.Registro(self.arquivo, lnln.nova_chave())   # outra chave não muda o que já existe
        self.assertEqual(list(reaberto.tipos.values()), tipos)
        self.assertEqual(reaberto.registrar('classe_7'), tipos[7])

    def test_trocar_a_chave_nao_afeta_o_que_ja_foi_distribuido(self):
        antes = registro.Registro.criar(self.arquivo, CHAVE)
        tipos = {n: antes.registrar(n) for n in (f'classe_{i}' for i in range(100))}
        ids = {n: antes.gerar(n) for n in tipos}
        depois = registro.Registro(self.arquivo, lnln.nova_chave())
        for i in range(100):
            depois.registrar(f'nova_{i}')
        self.assertEqual({n: depois.tipo(n) for n in tipos}, tipos)
        self.assertEqual(len(set(depois.tipos.values())), 200)          # as novas não repetem nenhuma antiga
        self.assertTrue(all(depois.validar(ident, n) for n, ident in ids.items()))
        sem_chave = registro.Registro(self.arquivo, '')
        self.assertTrue(sem_chave.validar(ids['classe_0'], 'classe_0'))
        self.assertEqual(sem_chave.registrar('classe_0'), tipos['classe_0'])

    def test_tipo_com_dono_avisa_e_sorteia_o_proximo(self):
        primeiro, segundo = (v['tipo'] for v in VETORES['derivacao_tipo'] if v['classe'] == 'pedido')
        self.arquivo.write_text(json.dumps({'versao': lnln.VERSAO, 'tipos': [{'classe': 'antiga', 'tipo': primeiro}]}), encoding='utf-8')
        r = registro.Registro(self.arquivo, CHAVE)
        with self.assertLogs('lnln', 'WARNING') as avisos:
            self.assertEqual(r.registrar('pedido'), segundo)
        self.assertIn(f'{primeiro} já pertence a antiga', avisos.output[0])
        self.assertEqual(r.tipos, {'antiga': primeiro, 'pedido': segundo})

    def test_reservado_so_por_escolha_e_serve_a_varias_classes(self):
        r = registro.Registro.criar(self.arquivo, '')                         # escolher não sorteia, então não usa a chave
        self.assertEqual(r.registrar('sistema', reservado='Z9'), 'Z9')
        self.assertIn('"reservado": true', self.arquivo.read_text(encoding='utf-8'))
        self.assertEqual(r.registrar('sistema'), 'Z9')
        for classe, tipo in (('sistema', 'Z8'), ('outra', 'A1'), ('outra', 'Z5')):
            with self.subTest(classe=classe, tipo=tipo), self.assertRaises(ValueError):
                r.registrar(classe, reservado=tipo)
        with self.assertLogs('lnln', 'WARNING') as avisos:
            r.registrar('auditoria', reservado='Z9')
        self.assertRegex(avisos.output[0], 'Z9 também é o tipo de sistema.*tabela única')
        reaberto = registro.Registro(self.arquivo, CHAVE)
        self.assertEqual(reaberto.tipos, {'sistema': 'Z9', 'auditoria': 'Z9'})
        ident = reaberto.gerar('sistema')
        self.assertEqual(reaberto.classes(ident), ['sistema', 'auditoria'])
        self.assertIsNone(reaberto.validar(ident, 'auditoria').aviso)

    def test_id_de_reservado_tambem_depende_da_chave(self):
        sem_chave = registro.Registro.criar(self.arquivo, '')
        sem_chave.registrar('sistema', reservado='Z9')                   # o tipo não é sorteado
        with self.assertRaises(lnln.ChaveInvalida):
            sem_chave.gerar('sistema')                                   # o ID é
        self.assertTrue(lnln.validar(registro.Registro(self.arquivo, CHAVE).gerar('sistema'), 'Z9'))
        acaso, outra = bytes(16), VETORES['derivacao_tipo_outra_chave']['chave']
        for tipo in lnln.TIPOS_RESERVADOS:
            self.assertNotEqual(lnln.gerar(tipo, CHAVE, acaso), lnln.gerar(tipo, outra, acaso))

    def test_esgotado_o_sorteio_os_reservados_ainda_atendem(self):
        itens = [{'classe': f'classe_{i}', 'tipo': t} for i, t in enumerate(lnln.tipos_sorteaveis())]
        self.arquivo.write_text(json.dumps({'versao': lnln.VERSAO, 'tipos': itens}), encoding='utf-8')
        r = registro.Registro(self.arquivo, CHAVE)
        with self.assertRaisesRegex(ValueError, 'cheio.*escolha um reservado'):
            r.registrar('mais_uma')                                      # nunca usa um reservado por conta própria
        for i in range(10):
            self.assertEqual(r.registrar(f'extra_{i}', reservado='Z6'), 'Z6')
        self.assertEqual(len(registro.Registro(self.arquivo).tipos), 240)

    def test_registros_simultaneos_nao_se_perdem(self):
        codigo = ('import sys, registro\nr = registro.Registro(sys.argv[1], sys.argv[2])\nsys.stdin.readline()\n'
                  'for i in range(15): r.registrar(f"p{sys.argv[3]}_{i}")')
        registro.Registro.criar(self.arquivo)
        processos = [subprocess.Popen([sys.executable, '-c', codigo, str(self.arquivo), CHAVE, str(n)], stdin=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, cwd=Path(registro.__file__).parent, text=True) for n in range(4)]
        for p in processos:
            p.stdin.write('\n')                                         # todos abriram o arquivo ainda vazio
            p.stdin.close()
        self.assertEqual([p.wait(30) for p in processos], [0] * 4)
        tipos = registro.Registro(self.arquivo).tipos
        self.assertEqual((len(tipos), len(set(tipos.values()))), (60, 60))
        self.assertEqual([p.name for p in self.arquivo.parent.iterdir()], [self.arquivo.name])

    def test_trava_abandonada_e_apontada(self):
        registro.Registro.criar(self.arquivo)
        self.arquivo.with_name('tipos.json.trava').touch()
        with mock.patch.object(registro, 'ESPERA_TRAVA', 0), self.assertRaisesRegex(TimeoutError, 'apague .*trava'):
            registro.Registro(self.arquivo, CHAVE).registrar('pedido')
        self.assertEqual(registro.Registro(self.arquivo).tipos, {})

    def test_chaves_diferentes_dao_registros_diferentes(self):
        nomes = [f'classe_{i}' for i in range(30)]
        a, b = ([registro.sortear_tipo(n, [], c) for n in nomes] for c in (CHAVE, VETORES['derivacao_tipo_outra_chave']['chave']))
        self.assertLess(sum(x == y for x, y in zip(a, b)), 5)

    def test_gerar_e_validar_por_classe(self):
        r = registro.Registro.criar(self.arquivo, CHAVE)
        r.registrar('pedido')
        r.registrar('cliente')
        ident = r.gerar('pedido')
        self.assertTrue(r.validar(ident) and r.validar(ident, 'pedido'))
        self.assertEqual(r.classes(ident), ['pedido'])
        self.assertIsNone(r.validar(ident, 'pedido').aviso)
        outra = r.validar(ident, 'cliente')
        self.assertEqual((outra.valido, outra.aviso), (True, lnln.TIPO_DIFERENTE))
        with self.assertRaises(KeyError):
            r.gerar('nao_registrada')

    def test_registro_ausente_para_e_orienta(self):
        with self.assertRaisesRegex(registro.RegistroAusente, 'git.*refazer.*novo'):
            registro.Registro(self.arquivo, CHAVE)
        self.assertFalse(self.arquivo.exists())
        r = registro.Registro.criar(self.arquivo, CHAVE)
        r.registrar('pedido')
        self.arquivo.unlink()                                            # sumiu com o sistema aberto
        with self.assertRaises(registro.RegistroAusente):
            r.registrar('cliente')
        self.assertEqual(list(self.arquivo.parent.iterdir()), [])
        registro.Registro.criar(self.arquivo)
        with self.assertRaises(FileExistsError):
            registro.Registro.criar(self.arquivo)

    def test_refazer_pelos_codigos_gravados(self):
        original = registro.Registro.criar(self.arquivo, CHAVE)
        for i in range(40):
            original.registrar(f'classe_{i}')
        original.registrar('sistema', reservado='Z9')
        original.registrar('auditoria', reservado='Z9')
        gravados = [(c, original.gerar(c)) for c in original.tipos for _ in range(3)]
        self.arquivo.unlink()
        refeito = registro.Registro.refazer(self.arquivo, gravados)      # sem a chave
        self.assertEqual(refeito.tipos, original.tipos)
        self.assertEqual(registro.Registro(self.arquivo).tipos, original.tipos)
        nova = registro.Registro(self.arquivo, lnln.nova_chave()).registrar('nova')
        self.assertNotIn(nova, original.tipos.values())
        with self.assertRaises(FileExistsError):
            registro.Registro.refazer(self.arquivo, gravados)

    def test_refazer_so_grava_depois_das_decisoes(self):
        gravados = [('pedido', 'Q9'), ('pedido', 'B3'), ('cliente', 'B3'), ('produto', 'E5')]
        with self.assertRaisesRegex(ValueError, 'pedido tem os tipos Q9, B3.*B3 está em pedido, cliente'):
            registro.Registro.refazer(self.arquivo, gravados)
        for atuais in ({'pedido': 'A1'}, {'nao_existe': 'Q9', 'pedido': 'Q9'}):
            with self.assertRaisesRegex(ValueError, 'não é um tipo de'):
                registro.Registro.refazer(self.arquivo, gravados, atuais, True)
        for ruim in ('Q9N5-S3F4-V6F3-Z3K6', 'K12WF22MT5RQ7L', ''):
            with self.assertRaisesRegex(ValueError, 'Código inválido em pedido'):
                registro.Registro.refazer(self.arquivo, [('pedido', ruim)])
        self.assertFalse(self.arquivo.exists())
        r = registro.Registro.refazer(self.arquivo, gravados, {'pedido': 'Q9'}, True, CHAVE)
        self.assertEqual((r.tipos, r.anteriores('pedido')), ({'pedido': 'Q9', 'cliente': 'B3', 'produto': 'E5'}, ['B3']))
        self.assertEqual([r.usa_tabela_unica(c) for c in r.tipos], [True, True, False])
        self.assertIsNone(r.validar('B3' + lnln.montar('B3' + 'A1' * 6)[2:], 'pedido').aviso)      # tipo antigo segue reconhecido
        for i in range(227):                                             # Q9, B3 e E5 nunca voltam ao sorteio
            r.registrar(f'classe_{i}')
        self.assertEqual(list(r.tipos.values()).count('Q9'), 1)
        self.assertEqual(list(r.tipos.values()).count('B3'), 1)
        self.assertTrue(registro.Registro(self.arquivo).usa_tabela_unica('cliente'))

    def test_tabela_unica_impede_um_codigo_para_duas_classes(self):
        r = registro.Registro.criar(self.arquivo, CHAVE)
        r.registrar('pedido')
        r.registrar('sistema', reservado='Z9')
        r.registrar('auditoria', reservado='Z9')
        banco = sqlite3.connect(':memory:')
        banco.execute('CREATE TABLE lnln_emitido (id_interno TEXT PRIMARY KEY, classe TEXT NOT NULL)')
        for c in r.tipos:
            banco.execute(f'CREATE TABLE {c} (id_interno TEXT UNIQUE)')

        def gravar_em(classe):
            def gravar(codigo, na_tabela_unica):
                try:
                    with banco:                                          # uma transação: ou tudo, ou nada
                        if na_tabela_unica:
                            banco.execute('INSERT INTO lnln_emitido VALUES (?, ?)', (codigo, classe))
                        banco.execute(f'INSERT INTO {classe} VALUES (?)', (codigo,))
                    return True
                except sqlite3.IntegrityError:
                    return False
            return gravar
        um, dois = (lnln.gerar('Z9', CHAVE, bytes([n] * 16)) for n in (1, 2))
        with mock.patch.object(r, 'gerar', side_effect=[um, um, dois]):   # o segundo sorteio repete o primeiro
            self.assertEqual(r.emitir('sistema', gravar_em('sistema')), um)
            self.assertEqual(r.emitir('auditoria', gravar_em('auditoria')), dois)
        r.emitir('pedido', gravar_em('pedido'))
        self.assertEqual(banco.execute('SELECT * FROM lnln_emitido ORDER BY classe').fetchall(), [(dois, 'auditoria'), (um, 'sistema')])
        self.assertEqual(banco.execute('SELECT * FROM auditoria').fetchall(), [(dois,)])
        with mock.patch.object(r, 'gerar', return_value=um), self.assertRaisesRegex(RuntimeError, '5 códigos seguidos'):
            r.emitir('auditoria', gravar_em('auditoria'))
        falha = mock.Mock(side_effect=sqlite3.OperationalError('banco fora do ar'))
        with self.assertRaises(sqlite3.OperationalError):
            r.emitir('pedido', falha)
        self.assertEqual(falha.call_count, 1)                            # não é colisão: não tenta de novo

    def test_exibicao_com_ou_sem_hifen(self):
        for v in VETORES['exibicao']:
            self.arquivo.write_text(json.dumps(v['registro']), encoding='utf-8')
            r = registro.Registro(self.arquivo)
            self.assertEqual(r.exibir(v['entrada'], v['classe']), v['exibido'], v)
            self.assertEqual(lnln.normalizar(v['exibido']), lnln.normalizar(v['entrada']))      # só muda a aparência

    def test_configurar_hifen_geral_e_por_classe(self):
        r = registro.Registro.criar(self.arquivo, CHAVE)
        r.registrar('pedido')
        r.registrar('cliente')
        r.definir_hifen(False)
        r.definir_hifen(True, 'pedido')
        r.registrar('produto')                                           # registrar não apaga a configuração
        r.registrar('sistema', reservado='Z9')
        r = registro.Registro(self.arquivo, CHAVE)
        self.assertEqual([r.mostra_hifen(c) for c in ('pedido', 'cliente', 'produto', 'sistema', None)], [True, False, False, False, False])
        ident = r.gerar('pedido')
        self.assertRegex(ident, lnln.REGEX_CANONICA)                     # o que se grava nunca tem hífen
        self.assertEqual(r.exibir(ident), lnln.formatar(ident))
        self.assertTrue(r.validar(r.exibir(ident)) and r.validar(ident))  # a entrada aceita as duas formas
        r.definir_hifen(None, 'pedido')
        self.assertEqual(r.exibir(ident), ident)
        with self.assertRaises(KeyError):
            r.definir_hifen(True, 'nao_registrada')
        with self.assertRaises(ValueError):
            r.definir_hifen(None)

    def test_recusa_abrir_arquivo_com_conflito(self):
        ruim = next(v['registro'] for v in VETORES['registros'] if v['erros'] == ['TIPO_DUPLICADO'])
        self.arquivo.write_text(json.dumps(ruim), encoding='utf-8')
        with self.assertRaises(registro.RegistroInvalido):
            registro.Registro(self.arquivo, CHAVE)

    def test_linha_de_comando(self):
        env = self.arquivo.with_name('.env')
        env.write_text(f'OUTRA=1\nLNLN_CHAVE="{CHAVE}"\n', encoding='utf-8')

        def rodar(*args):
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(saida):
                return registro.main([str(a) for a in args]), saida.getvalue()
        self.assertIn('Registro não encontrado', rodar('registrar', self.arquivo, 'pedido', '--env', env)[1])
        self.assertEqual(rodar('novo', self.arquivo)[0], 0)
        self.assertEqual(rodar('novo', self.arquivo)[0], 1)
        self.assertEqual(rodar('registrar', self.arquivo, 'pedido', 'cliente', '--env', env)[0], 0)
        self.assertIn('2 de 230 tipos sorteáveis em uso; classes que usam a tabela única: nenhuma', rodar('conferir', self.arquivo)[1])
        self.assertEqual(rodar('registrar', self.arquivo, 'um', 'dois', '--reservado', 'Z7')[0], 1)
        self.assertIn('Z7 sistema (reservado; tabela única)', rodar('registrar', self.arquivo, 'sistema', '--reservado', 'Z7')[1])
        self.assertIn('tabela única: sistema', rodar('conferir', self.arquivo)[1])
        self.assertIn(VETORES['derivacao_tipo'][0]['tipo'] + ' pedido', rodar('listar', self.arquivo)[1])
        self.assertEqual(rodar('hifen', self.arquivo, 'nao')[0], 0)
        self.assertRegex(rodar('hifen', self.arquivo, 'sim', 'pedido')[1], r'pedido com hífen\n.. cliente sem hífen')
        self.assertEqual(rodar('hifen', self.arquivo, 'sim', 'nao_existe')[0], 1)
        self.assertRegex(rodar('chave')[1], '^LNLN_CHAVE=[0-9a-f]{64}$')
        self.arquivo.write_text(self.arquivo.read_text().replace('cliente', 'pedido'), encoding='utf-8')
        self.assertEqual(rodar('conferir', self.arquivo)[0], 1)
        self.assertEqual(rodar('conferir', self.arquivo.with_name('nao_existe.json'))[0], 1)
        self.arquivo.unlink()
        csv = self.arquivo.with_name('codigos.csv')
        csv.write_text('pedido,Q9\npedido, B3\ncliente,B3\n', encoding='utf-8')
        self.assertEqual(rodar('refazer', self.arquivo, csv)[0], 1)
        self.assertIn('Q9 pedido (tabela única; antes: B3)', rodar('refazer', self.arquivo, csv, '--atual', 'pedido=Q9', '--compartilhar')[1])
        self.arquivo.unlink()
        for ruim in ('', 'pedido\n', 'classe,codigo\n'):
            csv.write_text(ruim, encoding='utf-8')
            self.assertEqual(rodar('refazer', self.arquivo, csv)[0], 1)
        self.assertFalse(self.arquivo.exists())


if __name__ == '__main__':
    unittest.main()
