# Os códigos foram gerados com auxilio de I.A.
"""RN-05 / ADR-028: o saldo só conta como enviado quando o canal confirma; o resto é tentado de novo e avisado, em todos os canais."""
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

from apps.anuncios import envio_estoque
from apps.anuncios.models import Anuncio, EnvioEstoque, HistoricoSincronizacaoAnuncio
from apps.anuncios.services import AnuncioSincronizacaoService
from apps.catalogo.models import AnuncioMarketplace, Produto
from apps.core.testes_apoio import entrar
from apps.core.test_rotas import BaseDuasLojas
from apps.marketplaces.connectors.factory import CONNECTOR_REGISTRY, get_connector_for_conta
from apps.marketplaces.enums import CanalMarketplaceEnum
from apps.marketplaces.models import ContaMarketplace, LogSincronizacao
from apps.pedidos.services import ProcessamentoPedidoService
from apps.site.context_processors import _avisos_de_falta

RECUSA = (False, 'Canal fora do ar', None)
ACEITE = (True, 'ok', None)


class Base(BaseDuasLojas):
    def setUp(self):
        super().setUp()
        self.loja, self.produto, self.conta = self.a['loja'], self.a['produto'], self.a['conta']      # estoque real 5
        EnvioEstoque.objects.all().delete()
        Anuncio.objects.filter(conta=self.conta).delete()
        AnuncioMarketplace.objects.filter(produto=self.produto).delete()
        self.anuncio = self.anunciar(self.conta, 'MLB-1')
        canal = mock.patch('apps.marketplaces.connectors.mercadolivre.MercadoLivreConnector.atualizar_estoque', return_value=RECUSA)
        self.canal = canal.start()
        self.addCleanup(canal.stop)

    def anunciar(self, conta, item, por_venda=1):
        anuncio = Anuncio.objects.create(conta=conta, item_id_externo=item, titulo=item, preco_venda=60, estoque_publicado=5,
                                         status_sincronizacao='ENVIADO', status='active')
        anuncio.itens_composicao.create(produto=self.produto, quantidade=por_venda)
        return anuncio

    def vender(self, quantidade=5, numero='V1', item='MLB-1'):
        with self.captureOnCommitCallbacks(execute=True):
            return ProcessamentoPedidoService.processar_pedido_venda(
                self.loja, 'mercadolivre', numero, {'items': [{'item': {'id': item}, 'quantity': quantidade, 'unit_price': 60}]}, self.conta)[2]

    def linha(self, item='MLB-1'):
        return EnvioEstoque.objects.get(item_id_externo=item)

    def vencer(self):
        EnvioEstoque.objects.update(proxima_tentativa=timezone.now() - timedelta(seconds=1))


class EnvioTests(Base):
    def test_recusa_fica_pendente_e_nao_registra_envio(self):
        self.vender()
        self.anuncio.refresh_from_db()
        self.assertEqual((self.anuncio.status_sincronizacao, self.anuncio.estoque_publicado), ('PENDENTE', 5))
        self.assertEqual((self.linha().situacao, self.linha().saldo, self.linha().ultimo_erro), ('PENDENTE', 0, 'Canal fora do ar'))
        self.assertEqual(set(HistoricoSincronizacaoAnuncio.objects.filter(anuncio=self.anuncio).values_list('status_resultante', flat=True)), {'PENDENTE'})

    def test_aceite_confirma(self):
        self.canal.return_value = ACEITE
        self.vender()
        self.anuncio.refresh_from_db()
        self.assertEqual((self.anuncio.status_sincronizacao, self.anuncio.estoque_publicado, self.linha().situacao), ('ENVIADO', 0, 'CONFIRMADO'))
        self.canal.assert_called_once()

    def test_so_envia_depois_de_gravar_a_venda(self):
        with self.captureOnCommitCallbacks() as depois:
            ProcessamentoPedidoService.processar_pedido_venda(
                self.loja, 'mercadolivre', 'V9', {'items': [{'item': {'id': 'MLB-1'}, 'quantity': 1, 'unit_price': 60}]}, self.conta)
        self.canal.assert_not_called()
        self.assertTrue(depois)

    def test_erro_inesperado_nao_derruba_a_venda(self):
        self.canal.side_effect = RuntimeError('rede')
        self.assertEqual(self.vender().status, 'PAGO')
        self.assertEqual(self.linha().situacao, 'PENDENTE')

    def test_nova_tentativa_respeita_o_intervalo_crescente_e_confirma(self):
        self.vender()
        esperas = []
        for _ in range(7):
            esperas.append(round((self.linha().proxima_tentativa - timezone.now()).total_seconds() / 60))
            self.assertEqual(envio_estoque.reenviar_vencidos(), (0, 0))
            self.vencer()
            envio_estoque.reenviar_vencidos()
        self.assertEqual(esperas, [1, 2, 5, 15, 30, 60, 60])
        self.canal.return_value = ACEITE
        self.vencer()
        saida = StringIO()
        call_command('reenviar_estoque', stdout=saida)
        self.assertIn('1 confirmado(s)', saida.getvalue())
        self.assertEqual(self.linha().situacao, 'CONFIRMADO')

    def test_venda_durante_o_envio_manda_o_saldo_mais_novo(self):
        vezes = []

        def canal(item, saldo, usuario=None):
            vezes.append(saldo)
            if len(vezes) == 1:
                Produto.objects.filter(pk=self.produto.pk).update(estoque=1)
                envio_estoque.solicitar(Produto.objects.get(pk=self.produto.pk))
            return ACEITE
        self.canal.side_effect = canal
        self.vender(2)
        self.assertEqual(vezes, [3, 1])
        self.assertEqual((self.linha().situacao, self.linha().saldo), ('CONFIRMADO', 1))

    def test_dois_processos_nao_enviam_juntos(self):
        self.vender()
        self.canal.reset_mock()
        EnvioEstoque.objects.update(enviando_ate=timezone.now() + timedelta(minutes=1))
        self.assertFalse(envio_estoque.enviar(self.linha().pk))
        self.canal.assert_not_called()

    def test_kit_e_vinculo_antigo_tambem_recebem(self):
        self.anunciar(self.conta, 'KIT', por_venda=2)
        AnuncioMarketplace.objects.create(produto=self.produto, conta_marketplace=self.conta, item_id_externo='ANTIGO')
        self.vender(1)
        self.assertEqual({e.item_id_externo: e.saldo for e in EnvioEstoque.objects.all()}, {'MLB-1': 4, 'KIT': 2, 'ANTIGO': 4})

    def test_nova_tentativa_nunca_publica_mais_do_que_ha(self):
        self.vender(1)
        Produto.objects.filter(pk=self.produto.pk).update(estoque=2)
        self.vencer()
        envio_estoque.reenviar_vencidos()
        self.assertEqual(self.canal.call_args.args[1], 2)

    def test_envio_manual_aceito_encerra_a_pendencia(self):
        self.vender()
        Produto.objects.filter(pk=self.produto.pk).update(estoque=9)
        self.canal.return_value = ACEITE
        AnuncioSincronizacaoService.sincronizar_estoque_anuncio(Anuncio.objects.get(pk=self.anuncio.pk), forcar=True)
        self.vencer()
        self.assertEqual(envio_estoque.reenviar_vencidos(), (0, 0))
        self.assertEqual((self.linha().situacao, self.linha().saldo), ('CONFIRMADO', 9))

    def test_anuncio_cancelado_na_sincronizacao_recebe_o_zero_e_segue_cancelado(self):
        Anuncio.objects.filter(pk=self.anuncio.pk).update(status_sincronizacao='CANCELADO')
        self.canal.return_value = ACEITE
        self.vender()
        self.anuncio.refresh_from_db()
        self.assertEqual((self.anuncio.status_sincronizacao, self.linha().situacao), ('CANCELADO', 'CONFIRMADO'))


class TodosOsCanaisTests(Base):
    def test_todo_canal_que_falha_gera_aviso(self):
        """Percorre os canais registrados: canal novo entra aqui sozinho."""
        for canal in CONNECTOR_REGISTRY:
            if canal != 'mercadolivre':
                conta = ContaMarketplace.objects.create(loja=self.loja, canal=canal, apelido_conta=canal, access_token='REAL')
                self.anunciar(conta, f'ITEM-{canal}')
        self.vender()
        aviso = next(a for a in _avisos_de_falta(self.loja) if a['url'] == reverse('anuncio_envio_list'))
        for canal in CONNECTOR_REGISTRY:
            with self.subTest(canal=canal):
                self.assertIn(str(CanalMarketplaceEnum(canal).label), aviso['titulo'])
                self.assertEqual(self.linha('MLB-1' if canal == 'mercadolivre' else f'ITEM-{canal}').situacao,
                                 'PENDENTE' if canal == 'mercadolivre' else 'MANUAL')
        self.assertFalse(LogSincronizacao.objects.filter(loja=self.loja, sucesso=True, evento='SYNC_ESTOQUE').exists())

    def test_so_conta_ficticia_simula_o_envio(self):
        for canal in set(CONNECTOR_REGISTRY) - {'mercadolivre'}:
            conta = ContaMarketplace.objects.create(loja=self.loja, canal=canal, apelido_conta=canal, access_token='X')
            for ficticia in (False, True):
                conta.is_mock = ficticia
                with self.subTest(canal=canal, ficticia=ficticia):
                    self.assertEqual(get_connector_for_conta(conta).envia_estoque, ficticia)
                    self.assertEqual(get_connector_for_conta(conta).atualizar_estoque('I', 1)[0], ficticia)

    def test_sem_falha_nao_ha_aviso(self):
        self.canal.return_value = ACEITE
        self.vender()
        self.assertFalse([a for a in _avisos_de_falta(self.loja) if a['url'] == reverse('anuncio_envio_list')])


class TelaTests(Base):
    def setUp(self):
        super().setUp()
        self.vender()
        entrar(self.client, self.a['SUPERVISOR'].usuario)

    def resolver(self, **dados):
        return self.client.post(reverse('anuncio_envio_resolver', kwargs={'public_id': self.linha().public_id}), dados, follow=True)

    def test_lista_filtra_e_mostra_o_motivo(self):
        url = reverse('anuncio_envio_list')
        self.assertContains(self.client.get(url), 'Canal fora do ar')
        self.assertContains(self.client.get(url, {'q': self.produto.sku}), 'MLB-1')
        self.assertNotContains(self.client.get(url, {'canal': 'shopee'}), 'MLB-1')

    def test_tentar_agora(self):
        self.assertContains(self.resolver(acao='tentar'), 'Canal fora do ar')
        self.canal.return_value = ACEITE
        self.resolver(acao='tentar')
        self.assertEqual(self.linha().situacao, 'CONFIRMADO')

    def test_ja_ajustei_so_vale_para_o_saldo_que_a_pessoa_viu(self):
        antiga = self.linha().versao
        envio_estoque.solicitar(self.produto)
        self.resolver(acao='ajustei', versao=antiga)
        self.assertEqual(self.linha().situacao, 'PENDENTE')
        for invalida in ('', 'x', '9' * 40):
            self.resolver(acao='ajustei', versao=invalida)
        self.assertEqual(self.linha().situacao, 'PENDENTE')
        self.resolver(acao='ajustei', versao=self.linha().versao)
        self.assertEqual(self.linha().situacao, 'CONFIRMADO')
        self.anuncio.refresh_from_db()
        self.assertEqual(self.anuncio.estoque_publicado, 0)

    def test_usuario_sem_permissao_nao_ve_o_aviso_nem_a_tela(self):
        from apps.site.context_processors import _construir_notificacoes_sistema
        pedido = RequestFactory().get('/')
        pedido.user = self.a['USUARIO'].usuario
        url = reverse('anuncio_envio_list')
        self.assertFalse([n for n in _construir_notificacoes_sistema(pedido.user, self.loja) if n['url'] == url])
        self.assertTrue([n for n in _construir_notificacoes_sistema(self.a['SUPERVISOR'].usuario, self.loja) if n['url'] == url])
        entrar(self.client, pedido.user)
        self.assertEqual(self.client.get(url).status_code, 403)
