# Os códigos foram gerados com auxilio de I.A.
"""Limites de entrada e de tentativas, páginas de erro e chave de criptografia (Doc ① §15.4, §18.1, §19.4 e §20)."""
import base64
import hashlib
import importlib
import json
import os
import subprocess
import sys
import time
from decimal import Decimal
from unittest import mock

from cryptography.fernet import Fernet
from django import forms
from django.apps import apps
from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.checks import run_checks
from django.core.management import CommandError, call_command
from django.core.validators import MaxLengthValidator, MaxValueValidator
from django.db import connection, models
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import ContaSeguranca
from apps.catalogo.models import Categoria, Produto
from apps.core.limites import JSONLimitado, TamanhoMaximoJSON, TextoDeSistema, numero
from apps.core.ratelimit import ESCOPO_DA_ROTA
from apps.core.security import EncryptedTextField
from apps.core.testes_apoio import entrar
from apps.marketplaces.models import ContaMarketplace, LogSincronizacao, WebhookEventLog
from apps.tenancy.models import Loja, PerfilUsuario

APPS_COM_FORMS = ('accounts', 'anuncios', 'catalogo', 'financeiro', 'marketplaces', 'tenancy')
WEBHOOKS = ('/api/v1/webhooks/mercadolivre/', '/marketplaces/webhooks/mercadolivre/',
            '/marketplaces/webhook/mercadolivre/', '/marketplaces/webhook/shopee/', '/marketplaces/webhook/magalu/')


class CamposTests(SimpleTestCase):
    def test_todo_campo_de_conteudo_do_banco_tem_limite(self):
        exigido = ((models.TextField, MaxLengthValidator), (models.JSONField, TamanhoMaximoJSON))
        for modelo in apps.get_models():
            if not modelo.__module__.startswith('apps.'):
                continue
            for campo in modelo._meta.local_fields:
                with self.subTest(campo=f'{modelo._meta.label}.{campo.name}'):
                    self.assertNotIsInstance(campo, (models.BinaryField, models.FileField), 'definir limite e tipo antes')
                    for classe, validador in exigido:
                        if isinstance(campo, classe):
                            self.assertTrue(any(isinstance(v, validador) for v in campo.validators))

    def test_todo_campo_de_formulario_tem_limite(self):
        vistos = 0
        for app in APPS_COM_FORMS:
            modulo = importlib.import_module(f'apps.{app}.forms')
            for form in vars(modulo).values():
                if not (isinstance(form, type) and issubclass(form, forms.BaseForm) and form.__module__ == modulo.__name__):
                    continue
                campos = form.base_fields
                try:
                    campos = (form(User()) if form.__name__ in ('TrocarSenhaForm', 'RedefinirPeloLinkForm') else form()).fields
                except (TypeError, AttributeError):       # exige outros argumentos: valem os campos declarados
                    pass
                for nome, campo in campos.items():
                    vistos += 1
                    with self.subTest(form=form.__name__, campo=nome):
                        if isinstance(campo, forms.DecimalField):
                            self.assertTrue(campo.max_digits)
                        elif isinstance(campo, forms.IntegerField):
                            self.assertTrue(any(isinstance(v, MaxValueValidator) for v in campo.validators))
                        elif type(campo) is not forms.UUIDField and isinstance(campo, forms.CharField):
                            self.assertTrue(campo.max_length)
        self.assertGreater(vistos, 60)

    def test_numero(self):
        self.assertEqual(numero(' 10.5 ', 0, 100), Decimal('10.5'))
        for ruim in ('', 'abc', 'NaN', 'Infinity', '1e999999', '-1', '101', None, [], {}):
            with self.subTest(ruim=ruim), self.assertRaises(ValueError):
                numero(ruim, 0, 100)

    def test_checks_do_projeto(self):
        self.assertFalse([e for e in run_checks() if e.id in ('core.E001', 'core.E002')])
        with override_settings(DATA_UPLOAD_MAX_MEMORY_SIZE=None):
            self.assertIn('core.E002', [e.id for e in run_checks()])
        for destino in ('pagina:nao_existe', 'https://mau.example/', 'outra:home'):
            with override_settings(ERROS_DESTINO={'anonimo': {404: destino}}):
                self.assertIn('core.E001', [e.id for e in run_checks()])


class BaseEntrada(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.loja = Loja.objects.create(nome='Loja', slug='loja', cnpj='11.111.111/0001-11')
        cls.loja.garantir_modulos_padrao()
        cls.loja.modulos.update(ativo=True)
        cls.admin = User.objects.create_user('chefe', password='x')
        PerfilUsuario.objects.create(usuario=cls.admin, papel='ADMIN', loja=cls.loja)
        categoria = Categoria.objects.create(loja=cls.loja, nome='Geral', slug='geral')
        cls.produto = Produto.objects.create(loja=cls.loja, categoria=categoria, sku='S1', nome='Produto',
                                             preco=Decimal('50'), estoque=5, status='ATIVO')
        cls.conta = ContaMarketplace.objects.create(loja=cls.loja, canal='mercadolivre', apelido_conta='ML',
                                                    seller_id_externo='11', access_token='TOKEN-SECRETO')

    def setUp(self):
        cache.clear()


class EntradaTests(BaseEntrada):
    def test_log_grande_e_resumido_sem_interromper(self):
        log = LogSincronizacao.objects.create(
            loja=self.loja, conta_marketplace=self.conta, canal='mercadolivre', evento='WEBHOOK_RECEBIDO',
            resposta_recebida={'x': 'a' * 100_000}, mensagem_erro='e' * 20_000)
        log.refresh_from_db()
        self.assertTrue(log.resposta_recebida['_resumido'])
        self.assertGreater(log.resposta_recebida['_bytes'], 100_000)
        self.assertEqual(len(log.mensagem_erro), 10_000)
        self.assertIsInstance(LogSincronizacao._meta.get_field('resposta_recebida'), JSONLimitado)
        self.assertIsInstance(LogSincronizacao._meta.get_field('mensagem_erro'), TextoDeSistema)

    def test_webhook_recusa_corpo_invalido_grande_ou_aninhado(self):
        aninhado = '[' * 5000 + ']' * 5000
        corpos = ('', 'x', '[]', '1', 'null', '\xff', '{"a":' + aninhado + '}', '{"a":' + '[' * 30 + ']' * 30 + '}',
                  json.dumps({'a': 'x' * 300_000}))
        for url in WEBHOOKS[1:3]:
            for corpo in corpos:
                with self.subTest(url=url, corpo=corpo[:20]):
                    r = self.client.post(url, corpo.encode('latin-1'), content_type='application/json')
                    self.assertEqual(r.status_code, 400)
        for url in WEBHOOKS:            # acima de 1 MiB nem é lido
            with self.subTest(url=url):
                r = self.client.post(url, b'x' * (1024 * 1024 + 1), content_type='application/json')
                self.assertIn(r.status_code, (400, 401))
        self.assertFalse(WebhookEventLog.objects.exists())

    def test_simulador_recusa_numeros_invalidos(self):
        entrar(self.client, self.admin)
        certo = {'produto_id': self.produto.public_id, 'desconto_pct': '10', 'volume_mensal': 100}
        for rota in ('calcular_margem', 'simulador_promocional'):
            for tipo in ({}, {'content_type': 'application/json'}):
                self.assertEqual(self.client.post(reverse(rota), certo, **tipo).status_code, 200)
                for ruim in ({'produto_id': 'abc'}, {'produto_id': '9' * 40}, {'desconto_pct': 'NaN'}, {'desconto_pct': '101'},
                             {'desconto_pct': '1e99999'}, {'volume_mensal': 'x'}, {'volume_mensal': 10**12}):
                    with self.subTest(rota=rota, ruim=ruim, tipo=tipo):
                        self.assertEqual(self.client.post(reverse(rota), {**certo, **ruim}, **tipo).status_code, 400)
            self.assertEqual(self.client.post(reverse(rota), '[1]', content_type='application/json').status_code, 400)

    def test_endereco_longo_ou_com_nulo(self):
        for url in ('/?q=' + 'a' * 5000, '/?q=%00', '/auth/login/?next=%00'):
            self.assertEqual(self.client.get(url).status_code, 400)
        self.assertEqual(self.client.get('/?q=' + 'a' * 500).status_code, 200)

    def test_formulario_com_campos_demais_ou_grande(self):
        self.assertEqual(self.client.post(reverse('login'), {f'c{i}': 1 for i in range(600)}).status_code, 400)
        r = self.client.post(reverse('login'), 'username=' + 'a' * 1_100_000, content_type='application/x-www-form-urlencoded')
        self.assertEqual(r.status_code, 400)

    def test_senha_enorme_nao_chega_ao_calculo(self):
        with mock.patch('django.contrib.auth.forms.authenticate') as autenticar:
            r = self.client.post(reverse('login'), {'username': 'chefe', 'password': 'a' * 5000})
        self.assertEqual(r.status_code, 200)
        autenticar.assert_not_called()
        self.assertContains(self.client.get(reverse('login')), 'maxlength="128"')

    def test_lote_tem_maximo(self):
        entrar(self.client, self.admin)
        with mock.patch('apps.catalogo.views.ProdutoSincronizarPrecoLoteView.form_valid') as executar:
            self.client.post(reverse('produto_sincronizar_lote'), {'produtos_ids': ','.join(['1'] * 101)})
            executar.assert_not_called()


@override_settings(LIMITES_ROTAS=settings.LIMITES_ROTAS_PADRAO)
class LimiteRotasTests(BaseEntrada):
    def setUp(self):
        super().setUp()
        fim = int(time.time()) + 50                     # janela fixa: a virada do minuto não zera a conta no meio do teste
        janela = mock.patch('django_ratelimit.core._get_window', return_value=fim)
        janela.start()
        self.addCleanup(janela.stop)

    def test_rotas_e_escopos_existem(self):
        from apps.core.test_rotas import rotas
        self.assertFalse(set(ESCOPO_DA_ROTA) - {nome for nome, _, _ in rotas()})
        self.assertFalse(set(ESCOPO_DA_ROTA.values()) - set(settings.LIMITES_ROTAS_PADRAO))

    def test_pagina_publica(self):
        for _ in range(120):
            self.assertEqual(self.client.get('/apresentacao/').status_code, 200)
        r = self.client.get('/apresentacao/')
        self.assertEqual(r.status_code, 429)
        self.assertTrue(1 <= int(r['Retry-After']) <= 60)
        self.assertEqual(self.client.get('/apresentacao/', REMOTE_ADDR='203.0.113.9').status_code, 200)
        entrar(self.client, self.admin)                 # quem entrou não divide o limite dos visitantes
        self.assertEqual(self.client.get('/dashboard/').status_code, 200)

    def test_webhook_responde_429_em_json(self):
        with override_settings(LIMITES_ROTAS={'webhook': ('rede', [(3, 60)])}):
            for _ in range(3):
                self.assertEqual(self.client.post(WEBHOOKS[1], 'x', content_type='application/json').status_code, 400)
            r = self.client.post(WEBHOOKS[1], 'x', content_type='application/json')
        self.assertEqual((r.status_code, r.json()), (429, {'erro': 'limite_excedido'}))

    def test_tarefa_pesada_e_por_usuario_e_abrir_a_tela_nao_conta(self):
        outro = User.objects.create_user('outra', password='x')
        PerfilUsuario.objects.create(usuario=outro, papel='ADMIN', loja=self.loja)
        entrar(self.client, self.admin)
        url = reverse('produto_sincronizar_lote')
        for _ in range(8):
            self.assertEqual(self.client.get(url).status_code, 405)
        for _ in range(5):
            self.assertEqual(self.client.post(url).status_code, 302)
        self.assertEqual(self.client.post(url).status_code, 429)
        segundo = Client()
        entrar(segundo, outro)
        self.assertEqual(segundo.post(url).status_code, 302)

    def test_retorno_oauth(self):
        entrar(self.client, self.admin)
        url = reverse('mercadolivre_callback')
        self.assertNotIn(429, [self.client.get(url).status_code for _ in range(20)])
        self.assertEqual(self.client.get(url).status_code, 429)

    def test_cache_fora_do_ar_nao_para_o_trabalho(self):
        with mock.patch('apps.core.ratelimit.get_usage', side_effect=ConnectionError), self.assertLogs('apps.core.ratelimit', 'ERROR'):
            self.assertEqual(self.client.get('/apresentacao/').status_code, 200)


class PaginasDeErroTests(BaseEntrada):
    def test_404_para_visitante_e_para_quem_entrou(self):
        r = self.client.get('/nao-existe/')
        self.assertContains(r, 'href="/"', status_code=404)
        entrar(self.client, self.admin)
        r = self.client.get('/nao-existe/')
        self.assertContains(r, f'href="{reverse("home")}"', status_code=404)
        self.assertIn('no-store', r['Cache-Control'])

    def test_api_responde_json(self):
        r = self.client.get('/api/nao-existe/')
        self.assertEqual((r.status_code, r.json()), (404, {'erro': 'nao_encontrado'}))
        r = self.client.get(reverse('produto_list'), headers={'Accept': 'application/json'})
        self.assertEqual((r.status_code, r.json()), (401, {'erro': 'nao_autenticado'}))
        self.assertEqual(r['WWW-Authenticate'], 'Session')

    def test_sem_login_vai_ao_login_e_volta(self):
        r = self.client.get('/produtos/?q=a')
        self.assertEqual((r.status_code, r['Location']), (302, reverse('login') + '?next=%2Fprodutos%2F%3Fq%3Da'))
        with override_settings(ERROS_DESTINO={'anonimo': {401: 'pagina:login'}}):
            self.assertContains(self.client.get('/produtos/'), 'Entre para continuar', status_code=401)

    def test_400_sem_endereco_valido(self):
        r = self.client.get('/', HTTP_HOST='mau.example')
        self.assertContains(r, 'Não foi possível entender o pedido', status_code=400)
        self.assertNotContains(r, 'mau.example', status_code=400)

    def test_500_nao_mostra_detalhes_nem_usa_o_banco(self):
        self.client.raise_request_exception = False
        entrar(self.client, self.admin)
        with mock.patch('apps.catalogo.views.ProdutoListView.get_queryset', side_effect=RuntimeError('segredo-interno')):
            r = self.client.get(reverse('produto_list'))
        self.assertContains(r, 'Algo deu errado', status_code=500)
        self.assertNotContains(r, 'segredo-interno', status_code=500)
        self.assertNotContains(r, 'RuntimeError', status_code=500)
        from apps.core.erros import erro_500
        with self.assertNumQueries(0):
            erro_500(r.wsgi_request)

    def test_csrf(self):
        r = Client(enforce_csrf_checks=True).post(reverse('login'), {'username': 'a', 'password': 'b'})
        self.assertContains(r, 'A página expirou', status_code=403)


class ChaveDeCriptografiaTests(BaseEntrada):
    def bruto(self):
        with connection.cursor() as c:
            c.execute('select access_token from marketplaces_contamarketplace where id=%s', [self.conta.pk])
            return c.fetchone()[0]

    def test_sem_chave_valida_o_sistema_nao_inicia(self):
        for chave, inicia in (('', False), ('exemplo_invalido', False), (Fernet.generate_key().decode(), True)):
            ambiente = {**os.environ, 'FIELD_ENCRYPTION_KEY': chave, 'SECRET_KEY': 'x' * 50, 'HMAC_KEY': 'h' * 40, 'DEBUG': 'False',
                        'ALLOWED_HOSTS': 'localhost', 'PASSWORD_PEPPERS': 'v1=' + 'p' * 40, 'LNLN_CHAVE': '0' * 64,
                        'DATABASE_URL': 'sqlite://:memory:'}
            ambiente.pop('TESTING', None)
            r = subprocess.run([sys.executable, '-c', 'import hub.settings'], cwd=settings.BASE_DIR, env=ambiente,
                               capture_output=True, text=True)
            with self.subTest(chave=chave[:8]):
                self.assertEqual(r.returncode == 0, inicia, r.stderr[-300:])
                if not inicia:
                    self.assertIn('FIELD_ENCRYPTION_KEY ausente ou inválida', r.stderr)

    def test_trocar_a_chave(self):
        antiga, nova = settings.FIELD_ENCRYPTION_KEYS[0], Fernet.generate_key().decode()
        with override_settings(FIELD_ENCRYPTION_KEYS=[nova, antiga]):
            call_command('recifrar_segredos', verbosity=0, stdout=open(os.devnull, 'w'))
        self.assertEqual(Fernet(nova).decrypt(self.bruto().encode()), b'TOKEN-SECRETO')

    def test_recupera_o_que_foi_cifrado_sem_chave_configurada(self):
        derivada = Fernet(base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode()).digest()))
        with connection.cursor() as c:
            c.execute('update marketplaces_contamarketplace set access_token=%s where id=%s',
                      [derivada.encrypt(b'LEGADO').decode(), self.conta.pk])
        ContaSeguranca.objects.update_or_create(usuario=self.admin, defaults={
            'mfa_segredo_cifrado': derivada.encrypt(b'SEGREDO2FA').decode()})
        call_command('recifrar_segredos', stdout=open(os.devnull, 'w'))
        self.conta.refresh_from_db()
        self.assertEqual(self.conta.access_token, 'LEGADO')
        atual = Fernet(settings.FIELD_ENCRYPTION_KEYS[0])
        self.assertEqual(atual.decrypt(ContaSeguranca.objects.get(usuario=self.admin).mfa_segredo_cifrado.encode()), b'SEGREDO2FA')

    def test_chave_desconhecida_nao_altera_nem_cifra_de_novo(self):
        alheio = Fernet(Fernet.generate_key()).encrypt(b'X').decode()
        with connection.cursor() as c:
            c.execute('update marketplaces_contamarketplace set access_token=%s where id=%s', [alheio, self.conta.pk])
        with self.assertRaises(CommandError):
            call_command('recifrar_segredos', stdout=open(os.devnull, 'w'))
        ContaMarketplace.objects.get(pk=self.conta.pk).save()
        self.assertEqual(self.bruto(), alheio)

    def test_falha_ao_cifrar_nao_grava_texto_puro(self):
        with mock.patch('apps.core.security.get_fernet_instance', side_effect=RuntimeError), self.assertRaises(RuntimeError):
            EncryptedTextField().get_prep_value('segredo')
