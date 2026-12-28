# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Suíte de testes do módulo raiz 'hub' (Configurações, Roteamento Global e ASGI/WSGI).
POR QUE FAZ: Garante cobertura de QA para o entrypoint do sistema, verificando resolução das URLs mestres,
             segurança das configurações defensivas e conformidade do roteamento sem gerar overhead.
PERMISSÕES: DEV, ADMIN, SUPERVISOR, USUARIO e anônimos (conforme a rota raiz).
"""

import json
import os
import subprocess
import sys

from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse, resolve
from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.test.client import RequestFactory


class HubConfiguracoesERotasTestCase(TestCase):
    """
    Testes de integridade das configurações e resolução de rotas globais do Hub.
    Execução ultrarrápida em memória para evitar lentidão ou travamentos.
    """

    def setUp(self):
        self.factory = RequestFactory()

    def test_settings_seguranca_defensiva(self):
        """Valida que configurações essenciais de segurança do Hub estão definidas."""
        self.assertTrue(hasattr(settings, 'SECRET_KEY'))
        self.assertTrue(bool(settings.SECRET_KEY))
        self.assertTrue(hasattr(settings, 'LOGIN_DEBUG'))
        self.assertTrue(hasattr(settings, 'TENANCY_MODE'))
        self.assertEqual(settings.TENANCY_MODE, 'row')

    def test_resolucao_rotas_principais_sem_travar(self):
        """Valida se as URLs mestres da aplicação resolvem corretamente."""
        # Rota de login
        url_login = reverse('login')
        self.assertEqual(url_login, '/auth/login/')

        # Rota raiz (landing / home)
        match_root = resolve('/')
        self.assertIsNotNone(match_root)

        # Rota do painel de testes de concorrência
        url_testes = reverse('testes_dashboard')
        self.assertEqual(url_testes, '/testes/')

        # Rota de simulação de concorrência de estoque
        url_estoque_conc = reverse('teste_concorrencia_estoque')
        self.assertEqual(url_estoque_conc, '/testes/concorrencia/estoque/')

        # Rota de concorrência OAuth
        url_oauth_conc = reverse('teste_concorrencia_oauth')
        self.assertEqual(url_oauth_conc, '/testes/concorrencia/oauth/')

    def test_wsgi_and_asgi_applications_instantiation(self):
        """Garante que as aplicações WSGI e ASGI são importadas sem erros de bootstrapping."""
        from hub.wsgi import application as wsgi_app
        from hub.asgi import application as asgi_app
        self.assertIsNotNone(wsgi_app)
        self.assertIsNotNone(asgi_app)


class PadroesSemEnvTestCase(SimpleTestCase):
    """O que vale quando a variável é esquecida: o lado seguro."""

    def test_sem_declarar_hosts_nem_simulacao(self):
        codigo = ('import environ, json; environ.Env.read_env = lambda *a, **k: None; import hub.settings as s; '
                  'print(json.dumps([s.ALLOWED_HOSTS, s.SIMULAR_ROTAS_MOCK, s.DEBUG]))')
        ambiente = {k: v for k, v in os.environ.items() if k in ('PATH', 'HOME', 'LANG', 'SYSTEMROOT')}
        ambiente |= {'SECRET_KEY': 'x' * 50, 'HMAC_KEY': 'h' * 40, 'PASSWORD_PEPPERS': 'v1=' + 'p' * 40,
                     'FIELD_ENCRYPTION_KEY': 'A' * 43 + '=', 'LNLN_CHAVE': '0' * 64}
        r = subprocess.run([sys.executable, '-c', codigo], cwd=settings.BASE_DIR, env=ambiente,
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        hosts, simular, debug = json.loads(r.stdout.splitlines()[-1])
        self.assertEqual(set(hosts), {'127.0.0.1', 'localhost', 'testserver'})
        self.assertFalse(simular)
        self.assertFalse(debug)


class TravaDebugTestCase(SimpleTestCase):
    """DEBUG=True só pode iniciar com endereços locais."""

    def iniciar(self, debug, hosts):
        ambiente = {**os.environ, 'DEBUG': debug, 'ALLOWED_HOSTS': hosts, 'DJANGO_SETTINGS_MODULE': 'hub.settings',
                    'PASSWORD_PEPPERS': 'v1=' + 'p' * 40, 'HMAC_KEY': 'h' * 40}
        return subprocess.run([sys.executable, '-c', 'import django; django.setup()'], cwd=settings.BASE_DIR,
                              env=ambiente, capture_output=True, text=True, timeout=60)

    def test_debug_com_endereco_externo_nao_inicia(self):
        for hosts in ('loja.exemplo.com.br', 'localhost,.ngrok-free.dev', '*'):
            with self.subTest(hosts=hosts):
                resultado = self.iniciar('True', hosts)
                self.assertNotEqual(resultado.returncode, 0)
                self.assertIn('DEBUG=True não é permitido', resultado.stderr)

    def test_combinacoes_corretas_iniciam(self):
        for debug, hosts in (('True', 'localhost,127.0.0.1'), ('False', 'loja.exemplo.com.br')):
            with self.subTest(debug=debug, hosts=hosts):
                resultado = self.iniciar(debug, hosts)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
