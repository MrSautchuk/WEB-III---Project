# Os códigos foram gerados com auxilio de I.A.
"""RN-05 / ADR-027: venda sem saldo, estoque virtual, retenção, entrada, bloqueios e tela."""
import importlib
from unittest import mock

from django.apps import apps as registro_apps
from django.db import IntegrityError, transaction
from django.urls import reverse

from apps.core.testes_apoio import entrar
from apps.anuncios.models import AnuncioComposicao
from apps.catalogo.models import Produto
from apps.catalogo.services import executar_ajuste_geral_estoque
from apps.core.test_rotas import BaseDuasLojas
from apps.marketplaces.models import LogAuditoria
from apps.marketplaces.services import MercadoLivreWebhookService
from apps.pedidos import retencao
from apps.pedidos.models import BaixaItemPedido, PedidoVenda
from apps.pedidos.services import ProcessamentoPedidoService


class Base(BaseDuasLojas):
    def setUp(self):
        super().setUp()
        self.loja, self.produto = self.a['loja'], self.a['produto']          # estoque real 5
        envio = mock.patch('apps.marketplaces.connectors.mercadolivre.MercadoLivreConnector.atualizar_estoque', return_value=(True, 'ok', None))
        self.envio = envio.start()
        self.addCleanup(envio.stop)
        entrar(self.client, self.a['ADMIN'].usuario)

    def virtual(self, ativo=True, estoque=5, produto=None):
        Produto.objects.filter(pk=(produto or self.produto).pk).update(virtual_ativo=ativo, estoque=estoque)

    def vender(self, quantidade, numero='V1', item='MLB11'):
        with self.captureOnCommitCallbacks(execute=True):                 # o envio ao canal só sai depois de gravar a venda
            return ProcessamentoPedidoService.processar_pedido_venda(
                self.loja, 'mercadolivre', numero, {'items': [{'item': {'id': item}, 'quantity': quantidade, 'unit_price': 60}]}, self.a['conta'])[2]

    def ajustar(self, saldo):
        return executar_ajuste_geral_estoque(self.produto.pk, self.loja, saldo, 'ENTRADA', 'nota', self.a['ADMIN'].usuario)

    def conferir(self, real, virtual, produto=None):
        p = Produto.objects.get(pk=(produto or self.produto).pk)
        self.assertEqual((p.estoque, p.virtual_devido), (real, virtual))

    def decidir(self, pedido, acao):
        self.client.post(reverse('pedido_decidir', kwargs={'public_id': pedido.public_id}), {'acao': acao})
        pedido.refresh_from_db()
        return pedido.status


class VendaTests(Base):
    def test_venda_com_saldo_so_baixa_o_real(self):
        self.virtual()
        self.assertEqual(self.vender(5).status, 'PAGO')
        self.conferir(0, 0)

    def test_exemplo_da_regra_venda_e_duas_entradas(self):
        self.virtual(estoque=1)
        pedido = self.vender(5)
        self.assertEqual(pedido.status, 'PAGO')
        self.conferir(0, 4)
        self.ajustar(3)
        self.conferir(0, 1)
        self.ajustar(10)
        self.conferir(9, 0)
        baixa = BaixaItemPedido.objects.get(item__pedido=pedido)
        self.assertEqual((baixa.quantidade_real, baixa.quantidade_virtual), (5, 0))

    def test_aceita_qualquer_falta_e_o_canal_so_recebe_o_real(self):
        self.virtual(estoque=0)
        self.assertEqual(self.vender(700).status, 'PAGO')
        self.conferir(0, 700)
        self.assertTrue(self.envio.called)
        self.assertEqual({c.args[1] for c in self.envio.call_args_list}, {0})

    def test_desligado_retem_a_falta_inteira(self):
        self.virtual(ativo=False, estoque=1)
        self.assertEqual(self.vender(5).status, 'RETIDO')
        self.conferir(0, 0)
        self.assertEqual(BaixaItemPedido.objects.get(quantidade_retida=4).quantidade_real, 1)
        self.assertTrue(LogAuditoria.objects.filter(loja=self.loja, evento='PEDIDO_RETIDO').exists())

    def test_todas_as_vendas_que_escaparem_entram(self):
        self.virtual(estoque=0)
        self.assertEqual([self.vender(n, f'S{n}').status for n in (3, 2, 1)], ['PAGO', 'PAGO', 'PAGO'])
        self.conferir(0, 6)

    def test_desligado_no_sku_ou_na_loja_retem(self):
        self.virtual(ativo=False, estoque=0)
        self.assertEqual(self.vender(1, 'D1').status, 'RETIDO')
        self.virtual(estoque=0)
        self.loja.modulos.filter(modulo='estoque_virtual').update(ativo=False)
        self.assertEqual(self.vender(1, 'D2').status, 'RETIDO')
        self.conferir(0, 0)

    def test_a_loja_nasce_com_o_modulo_ligado_e_o_sku_desativado(self):
        self.assertFalse(Produto._meta.get_field('virtual_ativo').default)
        self.loja.modulos.all().delete()
        self.loja.garantir_modulos_padrao()
        self.assertTrue(self.loja.tem_modulo_ativo('estoque_virtual'))
        novo = Produto.objects.create(loja=self.loja, categoria=self.a['categoria'], sku='NOVO', nome='N', preco=1)
        self.assertFalse(novo.virtual_ativo)
        self.virtual(ativo=False)
        self.assertEqual(self.vender(6).status, 'RETIDO')    # ninguém ativou o SKU: a falta espera decisão

    def test_kit_decide_por_sku(self):
        outro = Produto.objects.create(loja=self.loja, categoria=self.a['categoria'], sku='K2', nome='K2', preco=1, estoque=1)
        AnuncioComposicao.objects.create(anuncio=self.a['anuncio'], produto=outro, quantidade=2)
        self.virtual(estoque=1)
        pedido = self.vender(2)
        self.assertEqual(pedido.status, 'RETIDO')
        self.conferir(0, 1)
        self.conferir(0, 0, outro)
        self.assertEqual(self.decidir(pedido, 'cancelar'), 'CANCELADO')
        self.conferir(1, 0)
        self.conferir(1, 0, outro)

    def test_webhook_do_mercado_livre_usa_a_mesma_regra(self):
        self.virtual(estoque=1)
        pedido = {'id': '777', 'order_items': [{'item': {'id': 'MLB11'}, 'quantity': 4, 'unit_price': 1}]}
        with mock.patch('apps.marketplaces.connectors.mercadolivre.MercadoLivreConnector.obter_detalhes_pedido', return_value=(True, '', pedido)):
            for _ in range(2):                               # o canal repete o aviso: a baixa é uma só
                MercadoLivreWebhookService.processar_notificacao(
                    {'topic': 'orders_v2', 'resource': '/orders/777', 'user_id': '11'}, conta=self.a['conta'])
        self.assertEqual(PedidoVenda.objects.get(pedido_id_externo='777').status, 'PAGO')
        self.conferir(0, 3)

    def test_anuncio_de_outra_loja_nao_baixa_estoque(self):
        pedido = self.vender(1, item='MLB22')
        self.assertEqual(pedido.itens.get().status_integracao, 'pendente_vinculo')
        self.conferir(5, 0, self.b['produto'])

    def test_o_banco_recusa_real_negativo_e_virtual_com_saldo(self):
        for campos in ({'estoque': -1}, {'virtual_devido': 1}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Produto.objects.filter(pk=self.produto.pk).update(**campos)


class DecisaoTests(Base):
    def retido(self):
        self.virtual(ativo=False, estoque=1)
        return self.vender(5)

    def test_aceitar_depois_de_ativar_o_sku_leva_ao_virtual(self):
        pedido = self.retido()
        self.assertEqual(self.decidir(pedido, 'aceitar'), 'RETIDO')      # desligado: não aceita
        self.conferir(0, 0)
        self.virtual(estoque=0)
        self.assertEqual(self.decidir(pedido, 'aceitar'), 'PAGO')
        self.conferir(0, 4)
        self.decidir(pedido, 'aceitar')                      # repetir não conta duas vezes
        self.conferir(0, 4)

    def test_atender_nao_usa_o_virtual_ligado(self):
        pedido = self.retido()
        self.virtual(estoque=0)
        self.assertEqual(self.decidir(pedido, 'atender'), 'RETIDO')
        self.conferir(0, 0)

    def test_atender_so_quando_o_real_cobre(self):
        pedido = self.retido()
        self.ajustar(3)
        self.assertEqual(self.decidir(pedido, 'atender'), 'RETIDO')
        self.conferir(3, 0)
        self.ajustar(6)
        self.assertEqual(self.decidir(pedido, 'atender'), 'PAGO')
        self.conferir(2, 0)

    def test_cancelar_retido_devolve_o_que_saiu_do_real(self):
        self.assertEqual(self.decidir(self.retido(), 'cancelar'), 'CANCELADO')
        self.conferir(1, 0)

    def test_cancelar_abate_o_proprio_negativo_e_cobre_o_outro_pedido(self):
        self.virtual(estoque=2)
        primeiro, segundo = self.vender(3, 'C1'), self.vender(1, 'C2')
        self.conferir(0, 2)
        self.assertEqual(self.decidir(primeiro, 'cancelar'), 'CANCELADO')
        self.conferir(1, 0)
        self.assertEqual(BaixaItemPedido.objects.get(item__pedido=segundo).quantidade_real, 1)
        self.decidir(primeiro, 'cancelar')
        self.conferir(1, 0)

    def test_pedido_comum_nao_se_cancela_por_aqui_nem_acao_inventada(self):
        pedido = self.vender(1)
        self.assertEqual(self.decidir(pedido, 'cancelar'), 'PAGO')
        self.assertEqual(self.decidir(pedido, 'x'), 'PAGO')
        self.conferir(4, 0)

    def test_usuario_ve_o_pedido_mas_nao_decide(self):
        pedido = self.retido()
        entrar(self.client, self.a['USUARIO'].usuario)
        url = reverse('pedido_decidir', kwargs={'public_id': pedido.public_id})
        self.assertEqual(self.client.post(url, {'acao': 'aceitar'}).status_code, 403)
        self.assertNotContains(self.client.get(reverse('pedido_detail', kwargs={'public_id': pedido.public_id})), 'value="cancelar"')

    def test_aviso_no_topo_so_para_a_propria_loja(self):
        self.retido()
        self.assertContains(self.client.get(reverse('pedido_list')), 'aguardando sua decisão')
        self.assertEqual(retencao.situacao(PedidoVenda.objects.get(pedido_id_externo='V1'))['faltas'][0]['falta'], 4)
        entrar(self.client, self.b['ADMIN'].usuario)
        self.assertNotContains(self.client.get(reverse('pedido_list')), 'aguardando sua decisão')


class TelaTests(Base):
    def salvar(self, **dados):
        self.client.post(reverse('estoque_virtual_salvar', kwargs={'public_id': self.produto.public_id}), dados)
        return Produto.objects.get(pk=self.produto.pk).virtual_ativo

    def test_ativar_e_desativar_com_auditoria_so_quando_muda(self):
        self.virtual(ativo=False)
        self.assertEqual([self.salvar(ativo='on'), self.salvar(ativo='on'), self.salvar()], [True, True, False])
        self.assertEqual(LogAuditoria.objects.filter(evento='ESTOQUE_VIRTUAL', loja=self.loja).count(), 2)

    def test_com_negativo_nao_desativa_ate_o_balanco_zerar(self):
        self.virtual(estoque=1)
        self.vender(5)                                       # virtual -4
        self.assertTrue(self.salvar())
        self.ajustar(4)
        self.conferir(0, 0)
        self.assertFalse(self.salvar())

    def test_com_negativo_a_loja_nao_desliga_nem_exclui_o_produto(self):
        self.virtual(estoque=0)
        self.vender(1)
        entrar(self.client, self.dev)
        self.client.post(reverse('loja_modulos_uuid', kwargs={'public_id': self.loja.public_id}), {'modulo_catalogo': 'on'})
        self.assertTrue(self.loja.tem_modulo_ativo('estoque_virtual'))
        self.client.post(reverse('produto_delete', kwargs={'public_id': self.produto.public_id}))
        self.conferir(0, 1)

    def test_supervisor_nao_ativa_sku(self):
        entrar(self.client, self.a['SUPERVISOR'].usuario)
        self.virtual(ativo=False)
        self.assertFalse(self.salvar(ativo='on'))

    def test_filtros(self):
        def novo(sku, **campos):
            return Produto.objects.create(loja=self.loja, categoria=self.a['categoria'], sku=sku, nome=f'nome {sku}', preco=1, **campos)
        self.virtual(ativo=False)
        novo('LIVRE', virtual_ativo=True)
        novo('CHEIO', virtual_ativo=True, virtual_devido=2)
        url = reverse('estoque_virtual_list')
        for filtro, esperado in (
            ({}, {'LIVRE', 'CHEIO'}), ({'situacao': 'desativados'}, {'SKU-PROPRIO'}),
            ({'situacao': 'todos'}, {'LIVRE', 'CHEIO', 'SKU-PROPRIO'}), ({'saldo': 'negativo'}, {'CHEIO'}),
            ({'saldo': 'sem_negativo'}, {'LIVRE'}), ({'q': 'nome LIV'}, {'LIVRE'}), ({'q': 'liv', 'saldo': 'negativo'}, set()),
            ({'categoria': self.a['categoria'].public_id}, {'LIVRE', 'CHEIO'}), ({'categoria': '1'}, set()),
        ):
            with self.subTest(filtro=filtro):
                self.assertEqual({p.sku for p in self.client.get(url, filtro).context['produtos']}, esperado)

    def test_salvar_volta_para_a_lista_filtrada_e_nunca_para_outro_site(self):
        url = reverse('estoque_virtual_salvar', kwargs={'public_id': self.produto.public_id})
        r = self.client.post(url, {'ativo': 'on', 'voltar': 'situacao=todos&q=SKU'})
        self.assertRedirects(r, reverse('estoque_virtual_list') + '?situacao=todos&q=SKU')
        r = self.client.post(url, {'ativo': 'on', 'voltar': 'https://mau.example/'})
        self.assertTrue(r['Location'].startswith(reverse('estoque_virtual_list') + '?'))

    def test_quem_acessa(self):
        for papel, esperado in (('USUARIO', 403), ('SUPERVISOR', 403), ('ADMIN', 200)):
            entrar(self.client, self.a[papel].usuario)
            self.assertEqual(self.client.get(reverse('estoque_virtual_list')).status_code, esperado)
        self.loja.modulos.filter(modulo='estoque_virtual').update(ativo=False)
        self.assertEqual(self.client.get(reverse('estoque_virtual_list')).status_code, 403)

    def test_edicao_do_produto_nao_sobrescreve_venda_feita_com_a_tela_aberta(self):
        from apps.catalogo.forms import ProdutoForm
        self.virtual(estoque=1)
        dados = {'loja': self.loja.public_id, 'categoria': self.a['categoria'].public_id, 'sku': self.produto.sku, 'nome': 'Outro nome',
                 'preco': '50', 'estoque': 1, 'status': 'ATIVO', 'custo_aquisicao': 0, 'custo_embalagem': 0}
        validar = ProdutoForm.is_valid

        def vende_no_meio(form):
            valido = validar(form)
            self.vender(3)
            return valido
        with mock.patch.object(ProdutoForm, 'is_valid', vende_no_meio):
            self.client.post(reverse('produto_update', kwargs={'public_id': self.produto.public_id}), dados)
        self.assertEqual(Produto.objects.get(pk=self.produto.pk).nome, 'Outro nome')
        self.conferir(0, 2)


class MigracaoTests(Base):
    def test_negativo_antigo_vira_devido(self):
        migracao = importlib.import_module('apps.catalogo.migrations.0014_estoque_virtual')
        falso = mock.MagicMock()
        falso.get_model.return_value.objects.filter.return_value.values_list.return_value = [(1, -3)]
        migracao.negativo_vai_para_o_virtual(falso, None)
        falso.get_model.return_value.objects.filter.return_value.update.assert_called_once_with(
            estoque=0, virtual_devido=3, virtual_ativo=True)
        self.assertTrue(registro_apps.is_installed('apps.catalogo'))
