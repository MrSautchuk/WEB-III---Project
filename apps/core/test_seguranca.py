# Os códigos foram gerados com auxilio de I.A.
"""Testes negativos: webhooks, retorno OAuth, dados em script, limite de login e IP do cliente."""
import json
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from apps.anuncios.models import Anuncio, AnuncioComposicao
from apps.catalogo.enums import StatusProdutoEnum
from apps.catalogo.models import Categoria, Produto
from apps.core.rede import ip_cliente
from apps.core.testes_apoio import SEGREDO_TESTE, post_assinado, entrar
from apps.marketplaces.connectors.mercadolivre import MercadoLivreConnector
from apps.marketplaces.enums import CanalMarketplaceEnum
from apps.marketplaces.models import ContaMarketplace, WebhookEventLog
from apps.marketplaces.services import MercadoLivreWebhookService
from apps.pedidos.models import PedidoVenda
from apps.tenancy.enums import PapelUsuarioEnum
from apps.tenancy.models import Loja, PerfilUsuario

SEM_SEGREDO = {'MELI_GLOBAL_WEBHOOK_SECRET': '', 'MERCADOLIVRE_CLIENT_SECRET': '',
               'SHOPEE_GLOBAL_WEBHOOK_SECRET': '', 'MAGALU_GLOBAL_WEBHOOK_SECRET': ''}


class BaseSeguranca(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.loja = Loja.objects.create(nome='Loja A', slug='loja-a', cnpj='11.111.111/0001-11')
        self.loja.garantir_modulos_padrao()
        self.admin = User.objects.create_user('admin_a', password='Senha-Forte-123')
        PerfilUsuario.objects.create(usuario=self.admin, papel=PapelUsuarioEnum.ADMIN, loja=self.loja)
        self.conta = self.criar_conta(self.loja, CanalMarketplaceEnum.MERCADOLIVRE, 'ml-1')
        self.produto = Produto.objects.create(
            loja=self.loja, categoria=Categoria.objects.create(loja=self.loja, nome='Geral', slug='geral'),
            sku='SKU-1', nome='Produto', preco=Decimal('50'), estoque=10, status=StatusProdutoEnum.ATIVO)
        anuncio = Anuncio.objects.create(conta=self.conta, item_id_externo='MLB1', titulo='Anúncio',
                                         preco_venda=Decimal('50'), estoque_publicado=10, status='active')
        AnuncioComposicao.objects.create(anuncio=anuncio, produto=self.produto, quantidade=1)

    def criar_conta(self, loja, canal, vendedor, **extra):
        return ContaMarketplace.objects.create(loja=loja, canal=canal, apelido_conta=vendedor,
                                               seller_id_externo=vendedor, **extra)

    def postar(self, url, payload):
        return self.client.post(url, data=json.dumps(payload), content_type='application/json')

    def estoque(self):
        self.produto.refresh_from_db()
        return self.produto.estoque


@override_settings(**SEM_SEGREDO)
class WebhookSemAssinaturaTestCase(BaseSeguranca):
    FORJADO = {'topic': 'orders_v2', 'resource': '/orders/900', 'id': '900', 'user_id': 'ml-1',
               'order_items': [{'item': {'id': 'MLB1'}, 'quantity': 9, 'unit_price': 1}],
               'order_data': {'id': '900', 'order_items': [{'item': {'id': 'MLB1'}, 'quantity': 9}]}}

    def rotas_ml(self):
        return (reverse('webhook_mercadolivre'), reverse('webhook_mercadolivre_slug', kwargs={'slug': 'loja-a'}),
                reverse('mercadolivre_webhook'), '/api/v1/webhooks/mercadolivre/',
                f'/api/v1/webhooks/mercadolivre/{self.conta.webhook_uuid}/')

    def test_conteudo_sem_assinatura_nao_baixa_estoque(self):
        for url in self.rotas_ml():
            with self.subTest(url=url), patch.object(
                    MercadoLivreConnector, 'obter_detalhes_pedido', return_value=(False, 'não existe', {})) as api:
                self.postar(url, self.FORJADO)
                api.assert_called_once()
                self.assertEqual(self.estoque(), 10)
                self.assertFalse(PedidoVenda.objects.exists())

    def test_sem_assinatura_vale_o_pedido_da_api(self):
        pedido = {'id': '900', 'status': 'paid', 'total_amount': 50,
                  'order_items': [{'item': {'id': 'MLB1'}, 'quantity': 1, 'unit_price': 50}]}
        with patch.object(MercadoLivreConnector, 'obter_detalhes_pedido', return_value=(True, 'ok', pedido)):
            self.assertEqual(self.postar(reverse('webhook_mercadolivre'), self.FORJADO).status_code, 200)
        self.assertEqual(self.estoque(), 9)

    def test_recurso_adulterado_e_recusado(self):
        with patch.object(MercadoLivreConnector, 'obter_detalhes_pedido') as api:
            res = self.postar(reverse('mercadolivre_webhook'), {**self.FORJADO, 'resource': '/orders/../users/me'})
            self.assertEqual(res.json(), MercadoLivreWebhookService.RECEBIDO)
            api.assert_not_called()
            self.assertFalse(WebhookEventLog.objects.exists())

    def test_conta_simulada_recusa_aviso_anonimo(self):
        ContaMarketplace.objects.filter(pk=self.conta.pk).update(is_mock=True)
        for url in self.rotas_ml():
            with self.subTest(url=url), patch.object(MercadoLivreConnector, 'obter_detalhes_pedido') as api:
                self.assertEqual(self.postar(url, self.FORJADO).json(), MercadoLivreWebhookService.RECEBIDO)
                api.assert_not_called()
        self.assertEqual(self.estoque(), 10)
        self.assertFalse(PedidoVenda.objects.exists())
        self.assertFalse(WebhookEventLog.objects.exists())

    def test_aviso_anonimo_recebe_sempre_a_mesma_resposta(self):
        PedidoVenda.objects.create(loja=self.loja, canal_origem=CanalMarketplaceEnum.MERCADOLIVRE, pedido_id_externo='900')
        inativa = self.criar_conta(Loja.objects.create(nome='B', slug='loja-b', cnpj='22'),
                                   CanalMarketplaceEnum.MERCADOLIVRE, 'ml-2', ativo=False)
        casos = {'pedido existente': {}, 'pedido inexistente': {'resource': '/orders/901'},
                 'vendedor inexistente': {'user_id': 'ninguem'}, 'conta inativa': {'user_id': inativa.seller_id_externo},
                 'outro assunto': {'topic': 'items', 'resource': '/items/MLB1'},
                 'recurso adulterado': {'resource': '/orders/../users/me'}}
        for url in self.rotas_ml()[:4]:
            for caso, muda in casos.items():
                WebhookEventLog.objects.all().delete()
                with self.subTest(url=url, caso=caso), patch.object(
                        MercadoLivreConnector, 'obter_detalhes_pedido', return_value=(False, 'não existe', {})):
                    res = self.postar(url, {**self.FORJADO, **muda})
                    self.assertEqual((res.status_code, res.json()), (200, MercadoLivreWebhookService.RECEBIDO))
                    if not caso.startswith('pedido'):
                        self.assertFalse(WebhookEventLog.objects.exists())
            for vendedor in ('ml-1', 'ninguem'):
                with self.subTest(url=url, sem_recurso=vendedor):
                    res = self.postar(url, {'topic': 'orders_v2', 'user_id': vendedor})
                    self.assertEqual(res.status_code, 400)

    def test_shopee_e_magalu_sem_assinatura(self):
        self.criar_conta(self.loja, CanalMarketplaceEnum.SHOPEE, 'shp-1')
        self.criar_conta(self.loja, CanalMarketplaceEnum.MAGALU, 'mag-1')
        for url, corpo in ((reverse('webhook_shopee'), {'order_sn': 'S1', 'shop_id': 'shp-1'}),
                           (reverse('webhook_magalu'), {'code': 'M1', 'seller_id': 'mag-1'}),
                           ('/api/v1/webhooks/shopee/', {'order_sn': 'S1'}),
                           ('/api/v1/webhooks/magalu/', {'code': 'M1'})):
            with self.subTest(url=url):
                self.assertEqual(self.postar(url, corpo).status_code, 401)
        self.assertFalse(PedidoVenda.objects.exists())

    @override_settings(SHOPEE_GLOBAL_WEBHOOK_SECRET=SEGREDO_TESTE)
    def test_vendedor_desconhecido_nao_cai_em_outra_loja(self):
        res = post_assinado(self.client, reverse('webhook_shopee'), {'order_sn': 'S1', 'shop_id': 'outro'})
        self.assertEqual(res.status_code, 404)
        self.assertFalse(PedidoVenda.objects.exists())


class RetornoOAuthTestCase(BaseSeguranca):
    def retorno(self, state):
        with patch.object(MercadoLivreConnector, 'trocar_code_por_token') as troca:
            res = self.client.get(reverse('mercadolivre_callback'), {'code': 'TEST_X', 'state': state})
            troca.assert_not_called()
        return res

    def test_exige_login(self):
        self.assertIn('login', self.retorno(f'conta_{self.conta.pk}').url)

    @override_settings(DEBUG=True)
    def test_state_previsivel_ou_vazio_e_recusado(self):
        entrar(self.client, self.admin)
        for state in (f'conta_{self.conta.pk}', '', 'qualquer', 'inválido-ç'):
            with self.subTest(state=state):
                self.assertEqual(self.retorno(state).status_code, 302)

    def test_conta_de_outra_loja_e_recusada(self):
        outra = Loja.objects.create(nome='Loja B', slug='loja-b', cnpj='22.222.222/0001-22')
        conta = self.criar_conta(outra, CanalMarketplaceEnum.MERCADOLIVRE, 'ml-2')
        entrar(self.client, self.admin)
        sessao = self.client.session
        sessao.update({'oauth_state': 'abc', 'oauth_conta_id': conta.pk})
        sessao.save()
        self.assertEqual(self.retorno('abc').status_code, 404)


class DadosEmScriptTestCase(BaseSeguranca):
    def test_nome_do_produto_nao_fecha_o_script(self):
        ataque = '</script><script>alert(1)</script>'
        Produto.objects.filter(pk=self.produto.pk).update(nome=ataque)
        entrar(self.client, self.admin)
        html = self.client.get(reverse('anuncio_create')).content.decode()
        self.assertIn('id="dados-produtos-lojas"', html)
        self.assertIn('SKU-1', html)
        self.assertNotIn(ataque, html)


class LimiteDeLoginTestCase(BaseSeguranca):
    URL = '/auth/login/'

    def entrar(self, senha, usuario='admin_a', url=None, **extra):
        return self.client.post(url or self.URL, {'username': usuario, 'password': senha}, **extra)

    def test_bloqueia_mesmo_com_a_senha_certa_em_todas_as_entradas(self):
        for _ in range(5):
            self.assertEqual(self.entrar('errada').status_code, 200)
        for url in (self.URL, '/admin/login/'):
            with self.subTest(url=url):
                res = self.entrar('Senha-Forte-123', url=url)
                self.assertEqual(res.status_code, 429)
                self.assertGreater(int(res['Retry-After']), 0)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_outra_rede_e_outra_conta_nao_sao_bloqueadas(self):
        for _ in range(5):
            self.entrar('errada')
        self.assertEqual(self.entrar('Senha-Forte-123', REMOTE_ADDR='203.0.113.9').status_code, 302)
        self.client.logout()
        self.assertEqual(self.entrar('errada', usuario='outra').status_code, 200)

    def test_acerto_zera_a_contagem(self):
        for _ in range(4):
            self.entrar('errada')
        self.assertEqual(self.entrar('Senha-Forte-123').status_code, 302)
        self.client.logout()
        for _ in range(4):
            self.assertEqual(self.entrar('errada').status_code, 200)
        self.assertEqual(self.entrar('Senha-Forte-123').status_code, 302)

    def test_cabecalho_forjado_nao_contorna_o_limite(self):
        for n in range(5):
            self.entrar('errada', HTTP_X_FORWARDED_FOR=f'198.51.{n}.1')
        self.assertEqual(self.entrar('Senha-Forte-123', HTTP_X_FORWARDED_FOR='192.0.2.1').status_code, 429)

    def test_cache_fora_do_ar_recusa(self):
        with patch('apps.core.ratelimit.get_usage', side_effect=ConnectionError):
            self.assertEqual(self.entrar('Senha-Forte-123').status_code, 429)


class IpClienteTestCase(TestCase):
    def ip(self, remoto, encaminhado):
        return ip_cliente(RequestFactory().get('/', REMOTE_ADDR=remoto, HTTP_X_FORWARDED_FOR=encaminhado))

    @override_settings(PROXIES_CONFIAVEIS=['127.0.0.1'])
    def test_so_o_proxy_declarado_informa_o_ip(self):
        self.assertEqual(self.ip('203.0.113.5', '1.1.1.1'), '203.0.113.5')
        self.assertEqual(self.ip('127.0.0.1', '1.1.1.1, 198.51.100.7'), '198.51.100.7')
