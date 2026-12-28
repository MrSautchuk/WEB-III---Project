# Os códigos foram gerados com auxilio de I.A.
"""
Coerência do caderno de ADRs (Doc ① §7.9), com a adaptação deste projeto: a disciplina exige a seção
"Alternativa Descartada", e a "Implementação" do padrão é opcional.
"""
import re

from django.conf import settings
from django.test import SimpleTestCase

PASTA = settings.IDD_DIR / 'projeto' / 'design'
# Título de cada seção obrigatória, com ou sem número e no singular ou no plural
SECOES = {
    'Contexto': r'^## (\d\. )?Contexto',
    'Decisão': r'^## (\d\. )?Decisão',
    'Alternativa Descartada': r'^## .*Alternativas? Descartadas?',
    'Consequência': r'^## (\d\. )?Consequências?',
    'Commit': r'^(## (\d\. )?(Commit|Status)|\*\*Commit:\*\*)',
}


def adrs():
    return sorted(PASTA.glob('adr-[0-9][0-9][0-9]-*.md'))


class CadernoDesignTests(SimpleTestCase):
    def test_numeracao_unica_e_sem_falhas(self):
        numeros = [int(arquivo.name[4:7]) for arquivo in adrs()]
        self.assertEqual(numeros, list(range(1, len(numeros) + 1)), 'número de ADR repetido ou pulado')
        self.assertGreaterEqual(len(numeros), 28)

    def test_todo_arquivo_de_adr_segue_o_nome_padrao(self):
        fora = [a.name for a in PASTA.glob('*.md') if re.match(r'adr', a.name, re.I) and a not in adrs()]
        self.assertEqual(fora, [])

    def test_titulo_e_secoes_obrigatorias(self):
        for arquivo in adrs():
            texto = arquivo.read_text(encoding='utf-8')
            with self.subTest(adr=arquivo.name):
                self.assertRegex(texto.splitlines()[0], rf'^# ADR[ -]{arquivo.name[4:7]}\b', 'o título não tem o número do arquivo')
                for secao, padrao in SECOES.items():
                    self.assertRegex(texto, re.compile(padrao, re.M | re.I), f'falta a seção "{secao}"')

    def test_indice_lista_cada_adr_uma_vez_e_so_o_que_existe(self):
        linhas = re.findall(r'^\| \*\*ADR (\d{3})\*\* .*\]\(([^)]+)\) *\|', (PASTA / 'readme.md').read_text(encoding='utf-8'), re.M)
        self.assertEqual(linhas, [(a.name[4:7], a.name) for a in adrs()])

    def test_adr_citado_nas_configuracoes_e_no_codigo_existe(self):
        existentes = {arquivo.name[4:7] for arquivo in adrs()}
        self.assertTrue(settings.TENANCY_ADR, 'TENANCY_ADR é obrigatório no modo multi-tenant')
        for pasta in ('apps', 'hub', 'static/js', 'templates'):
            for arquivo in (settings.BASE_DIR / pasta).rglob('*.*'):
                if arquivo.suffix in ('.py', '.html', '.js'):
                    citados = set(re.findall(r'\bADRs?[ -]?(\d{3})\b', arquivo.read_text(encoding='utf-8')))
                    with self.subTest(arquivo=str(arquivo.relative_to(settings.BASE_DIR))):
                        self.assertLessEqual(citados, existentes, 'cita um ADR que não existe')
