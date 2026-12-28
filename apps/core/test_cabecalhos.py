# Os códigos foram gerados com auxilio de I.A.
"""Cabeçalhos, CSP, HTTPS, CORS e documentação da API (cabeçalho de segurança.md, §7)."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from wsgiref.headers import Headers

from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from apps.core.rede import checar_admin, checar_hsts
from apps.core.testes_apoio import entrar
from apps.tenancy.models import PerfilUsuario

OBRIGATORIOS = ('Content-Security-Policy', 'X-Content-Type-Options', 'X-Frame-Options', 'Referrer-Policy',
                'Permissions-Policy', 'Cross-Origin-Opener-Policy', 'Cross-Origin-Resource-Policy')


class CabecalhosTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_presentes_em_todas_as_respostas(self):
        for url in (reverse('login'), '/nao-existe/', '/admin/login/'):
            r = self.client.get(url)
            for nome in OBRIGATORIOS:
                self.assertIn(nome, r.headers, f'{url} {nome}')
            for nome in ('X-XSS-Protection', 'X-Powered-By', 'Access-Control-Allow-Origin'):
                self.assertNotIn(nome, r.headers)
            self.assertEqual(r['X-Frame-Options'], 'DENY')

    def test_csp_sem_brecha_e_nonce_novo_a_cada_resposta(self):
        nonces = set()
        for _ in range(2):
            r = self.client.get(reverse('login'))
            csp = r['Content-Security-Policy']
            for proibido in ("'unsafe-inline'", "'unsafe-eval'", "'unsafe-hashes'", ' *', ' https: ', ' http:'):
                self.assertNotIn(proibido, csp)
            nonce = re.search(r"'nonce-([^']+)'", csp).group(1)
            self.assertContains(r, f'nonce="{nonce}"')
            nonces.add(nonce)
        self.assertEqual(len(nonces), 2)

    def test_pagina_com_login_nao_fica_em_cache(self):
        u = User.objects.create_user('dev', password='x')
        PerfilUsuario.objects.create(usuario=u, papel='DEV')
        entrar(self.client, u)
        self.assertIn('no-store', self.client.get(reverse('home'))['Cache-Control'])
        self.assertIn('"storage"', self.client.post(reverse('logout'))['Clear-Site-Data'])

    def test_documentacao_da_api_exige_login(self):
        for nome in ('schema', 'swagger-ui', 'redoc'):
            self.assertIn(self.client.get(reverse(nome)).status_code, (401, 403), nome)
        entrar(self.client, User.objects.create_user('u', password='x'))
        for nome in ('schema', 'swagger-ui', 'redoc'):
            self.assertEqual(self.client.get(reverse(nome)).status_code, 200, nome)

    def test_cors_fechado(self):
        r = self.client.get(reverse('schema'), headers={'Origin': 'http://localhost:3000'})
        self.assertNotIn('Access-Control-Allow-Origin', r.headers)
        self.assertFalse(getattr(settings, 'CORS_ALLOW_ALL_ORIGINS', False))

    def test_relatorio_de_csp(self):
        url, tipo = reverse('relatorio_csp'), 'application/csp-report'
        corpo = json.dumps({'csp-report': {'violated-directive': 'script-src', 'blocked-uri': 'https://mau.example/x.js?t=1',
                                           'document-uri': 'https://hub.example/produtos/?q=segredo\nFORJADO'}})
        with self.assertLogs('apps.core.relatorios', 'WARNING') as log:
            self.assertEqual(self.client.post(url, corpo, content_type=tipo).status_code, 204)
            self.assertEqual(self.client.post(url, '{ruim', content_type=tipo).status_code, 204)
            self.assertEqual(self.client.post(url, '[1, {"body": 2}]', content_type=tipo).status_code, 204)
        self.assertIn('mau.example/x.js', log.output[0])
        self.assertNotIn('segredo', log.output[0])
        self.assertEqual(self.client.post(url, corpo, content_type='application/json').status_code, 415)
        self.assertEqual(self.client.post(url, 'x' * 17000, content_type=tipo).status_code, 413)
        self.assertEqual(self.client.get(url).status_code, 405)


class TemplatesCompativeisComCspTests(SimpleTestCase):
    """Nada embutido. Exceção exige registro no Doc ② §10.3, entrada aqui e nonce."""
    EXCECOES_COM_NONCE = ()

    def test_sem_nada_embutido_e_com_nonce(self):
        base = Path(settings.BASE_DIR, 'templates')
        for arquivo in base.rglob('*.html'):
            if 'emails' in arquivo.parts:
                continue
            texto = arquivo.read_text(encoding='utf-8')
            with self.subTest(arquivo=str(arquivo.relative_to(base))):
                self.assertNotRegex(texto, r'<[^<>]*\sstyle\s*=', 'use uma classe CSS')
                self.assertNotRegex(texto, r'\son[a-z]+\s*=\s*["\']|javascript:', 'use addEventListener')
                for tag in re.findall(r'<(?:script|style)\b[^>]*>', texto):
                    if 'application/json' in tag:
                        continue
                    self.assertIn('nonce="{{ csp_nonce }}"', tag)
                    if str(arquivo.relative_to(base)) not in self.EXCECOES_COM_NONCE:
                        self.assertIn(' src="', tag, 'mova o código para static/')

    def test_arquivo_de_cdn_tem_integridade(self):
        for arquivo in Path(settings.BASE_DIR, 'templates').rglob('*.html'):
            for tag in re.findall(r'<(?:script|link)\b[^>]*cdn\.jsdelivr[^>]*>', arquivo.read_text(encoding='utf-8')):
                with self.subTest(arquivo=arquivo.name):
                    self.assertIn('integrity="sha384-', tag)
                    self.assertIn('crossorigin="anonymous"', tag)


class NotaAMaisTests(TestCase):
    """O que securityheaders.com e o Observatory cobram, na página pública e no login."""

    def setUp(self):
        cache.clear()

    @override_settings(SECURE_HSTS_SECONDS=31536000, SECURE_HSTS_INCLUDE_SUBDOMAINS=True, SECURE_SSL_REDIRECT=True)
    def test_paginas_publicas_em_https(self):
        for url in ('/', reverse('login')):
            with self.subTest(url=url):
                r = self.client.get(url, secure=True)
                self.assertEqual(r.status_code, 200)
                for nome in OBRIGATORIOS:
                    self.assertIn(nome, r.headers)
                self.assertEqual(r['Strict-Transport-Security'], 'max-age=31536000; includeSubDomains')
                self.assertIn("default-src 'self'", r['Content-Security-Policy'])
                self.assertRegex(r['Cache-Control'], 'private|no-store')          # o nonce não vai para CDN
                self.assertNotIn('Access-Control-Allow-Origin', r.headers)
        r = self.client.get('/')
        self.assertEqual((r.status_code, r['Location']), (301, 'https://testserver/'))

    def test_estatico_sem_cors_aberto(self):
        from whitenoise.middleware import WhiteNoiseMiddleware
        ouvinte = WhiteNoiseMiddleware(lambda r: None)
        cabecalhos = Headers()
        ouvinte.add_headers_function(cabecalhos, 'x.css', '/static/x.css')
        self.assertFalse(ouvinte.allow_all_origins)
        self.assertEqual(cabecalhos['Cross-Origin-Resource-Policy'], 'same-origin')

    def test_aviso_de_hsts_curto(self):
        for https, segundos, avisos in ((True, 3600, 1), (True, 31536000, 0), (False, 0, 0)):
            with self.settings(HTTPS_OBRIGATORIO=https, SECURE_HSTS_SECONDS=segundos):
                self.assertEqual(len(checar_hsts(None)), avisos)

    def test_navegacao_interna_nao_reenvia_nem_expoe_o_token(self):
        codigo = Path(settings.BASE_DIR, 'static/js/app.js').read_text(encoding='utf-8')
        self.assertIn('evento.defaultPrevented ||', codigo)
        self.assertIn("delete('csrfmiddlewaretoken')", codigo)
        self.assertIn('|| !oldScript.src', codigo)

    def test_ficha_do_anuncio_nao_interpreta_o_nome_do_produto(self):
        self.assertNotIn('innerHTML = `', Path(settings.BASE_DIR, 'static/js/telas/anuncio-detail.js').read_text())


class HttpsTests(SimpleTestCase):
    def test_aviso_de_admin_no_endereco_padrao(self):
        for https, url, avisos in ((True, 'admin', 1), (True, 'painel-x', 0), (False, 'admin', 0)):
            with self.settings(HTTPS_OBRIGATORIO=https, ADMIN_URL=url):
                self.assertEqual(len(checar_admin(None)), avisos)

    def _settings(self, hosts, **extra):
        codigo = ('import django; django.setup(); from django.conf import settings as s; import json; '
                  'print(json.dumps([s.SECURE_SSL_REDIRECT, s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_HTTPONLY, '
                  's.SESSION_COOKIE_NAME, s.SECURE_HSTS_SECONDS, s.SECURE_CSP["upgrade-insecure-requests"], s.ADMIN_URL]))')
        ambiente = {**os.environ, 'DEBUG': 'False', 'TESTING': 'False', 'ALLOWED_HOSTS': hosts,
                    'DJANGO_SETTINGS_MODULE': 'hub.settings', 'REDIS_URL': 'redis://127.0.0.1:6379/1',
                    'PASSWORD_PEPPERS': 'v1=' + 'p' * 40, 'HMAC_KEY': 'h' * 40,
                    'FIELD_ENCRYPTION_KEY': 'A' * 43 + '=', 'LNLN_CHAVE': '0' * 64, **extra}
        r = subprocess.run([sys.executable, '-c', codigo], cwd=settings.BASE_DIR, env=ambiente,
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout.splitlines()[-1])

    def test_endereco_externo_exige_https(self):
        self.assertEqual(self._settings('hub.exemplo.com', ADMIN_URL='painel-x/', SECURE_SSL_REDIRECT='False'),
                         [True, True, True, '__Host-sessionid', 3600, True, 'painel-x'])

    def test_na_propria_maquina_usa_http(self):
        self.assertEqual(self._settings('localhost,127.0.0.1', ADMIN_URL=''),
                         [False, False, True, 'sessionid', 0, False, 'admin'])
