# Os códigos foram gerados com auxilio de I.A.

"""
O QUE FAZ: Comprova que as telas obedecem à matriz RBAC: retirar bloqueia, devolver libera e o teto fixo nunca é ampliado.
POR QUE FAZ: A chave salva na matriz só tem valor se o servidor a aplicar em todos os módulos.
"""

from apps.core.testes_apoio import entrar
import json
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import RegraRBAC
from apps.accounts.rbac import (
    MAPA_FUNCIONALIDADES, PAPEL_PARA_GRUPO, TETO_FUNCIONALIDADES, funcionalidades_do_usuario, pode_ser_concedida,
    tem_funcionalidade,
)
from apps.anuncios.forms import AnuncioForm
from apps.anuncios.models import Anuncio, AnuncioComposicao, EnvioEstoque
from apps.catalogo.forms import PublicarAnuncioForm
from apps.catalogo.models import AnuncioMarketplace, Categoria, Produto
from apps.financeiro.models import ConfiguracaoTaxasLoja
from apps.marketplaces.enums import CanalMarketplaceEnum
from apps.marketplaces.models import ContaMarketplace
from apps.pedidos.models import PedidoVenda
from apps.site.models import ConfigTema
from apps.tenancy.enums import PapelUsuarioEnum
from apps.tenancy.models import Loja, PerfilUsuario


class BaseMatrizTestCase(TestCase):
    """Duas lojas, um usuário de cada perfil e um registro de cada tipo na primeira loja."""

    @classmethod
    def setUpTestData(cls):
        cls.loja = Loja.objects.create(nome="Loja Matriz", slug="loja-m", cnpj="11.111.111/0001-11")
        cls.loja.garantir_modulos_padrao()
        cls.loja.modulos.update(ativo=True)
        cls.outra = Loja.objects.create(nome="Outra", slug="outra-m", cnpj="22.222.222/0001-22")
        cls.usuarios = {}
        for papel in PAPEL_PARA_GRUPO:
            usuario = User.objects.create_user(f"m_{papel.lower()}", password="password123")
            PerfilUsuario.objects.create(usuario=usuario, papel=papel, loja=None if papel == 'DEV' else cls.loja)
            cls.usuarios[papel] = usuario
        cls.categoria = Categoria.objects.create(loja=cls.loja, nome="Geral", slug="geral")
        cls.produto = Produto.objects.create(
            loja=cls.loja, categoria=cls.categoria, sku="M-1", nome="Produto", preco=Decimal("50.00"), estoque=5
        )
        cls.produto_outra = Produto.objects.create(
            loja=cls.outra, sku="O-1", nome="Alheio", preco=Decimal("50.00"), estoque=5,
            categoria=Categoria.objects.create(loja=cls.outra, nome="Geral", slug="geral"),
        )
        cls.conta = ContaMarketplace.objects.create(
            loja=cls.loja, canal=CanalMarketplaceEnum.SHOPEE, apelido_conta="Shopee",
            seller_id_externo="99", access_token="TOKEN_TESTE",
        )
        cls.anuncio = Anuncio.objects.create(
            conta=cls.conta, item_id_externo="A-1", titulo="Anúncio", preco_venda=Decimal("60.00"), estoque_publicado=1
        )
        cls.item = AnuncioComposicao.objects.create(anuncio=cls.anuncio, produto=cls.produto, quantidade=1)
        cls.envio = EnvioEstoque.objects.create(conta=cls.conta, item_id_externo="A-1", produto=cls.produto, tentativas=1)
        cls.vinculo = AnuncioMarketplace.objects.create(
            produto=cls.produto, conta_marketplace=cls.conta, item_id_externo="V-1"
        )
        cls.pedido = PedidoVenda.objects.create(loja=cls.loja, conta_marketplace=cls.conta, pedido_id_externo="P-1")
        cls.taxas = ConfiguracaoTaxasLoja.objects.get_or_create(loja=cls.loja)[0]

    def gravar(self, codigo, papel, concedido):
        RegraRBAC.objects.update_or_create(funcionalidade=codigo, papel=papel, defaults={'concedido': concedido})

    def entrar(self, papel):
        entrar(self.client, self.usuarios[papel])


class TelasObedecemMatrizTests(BaseMatrizTestCase):
    """GET basta: a permissão é conferida antes do método, então tela só de POST responde 405 quando liberada."""

    def telas(self):
        alvo = {'public_id': self.usuarios['USUARIO'].perfil.public_id}
        prod, cat = {'public_id': self.produto.public_id}, {'public_id': self.categoria.public_id}
        anun, conta = {'public_id': self.anuncio.public_id}, {'public_id': self.conta.public_id}
        return [
            ('catalogo.produto_ver', 'USUARIO', [('produto_list', {}), ('produto_detail', prod), ('categoria_list', {})]),
            ('catalogo.produto_criar', 'USUARIO', [('produto_create', {})]),
            ('catalogo.produto_editar', 'USUARIO', [('produto_update', prod)]),
            ('catalogo.produto_editar', 'SUPERVISOR', [('produto_ajuste_estoque', prod)]),
            ('catalogo.produto_excluir', 'SUPERVISOR', [('produto_delete', prod)]),
            ('catalogo.categoria_gerenciar', 'USUARIO', [('categoria_create', {}), ('categoria_update', cat)]),
            ('catalogo.categoria_gerenciar', 'SUPERVISOR', [('categoria_delete', cat)]),
            ('pedidos.pedido_baixar_estoque', 'USUARIO', [('produto_baixa_avaria', prod)]),
            ('pedidos.pedido_ver', 'USUARIO', [
                ('pedido_list', {}), ('pedido_detail', {'public_id': self.pedido.public_id})]),
            ('pedidos.retido_decidir', 'SUPERVISOR', [('pedido_decidir', {'public_id': self.pedido.public_id})]),
            ('catalogo.estoque_virtual', 'ADMIN', [('estoque_virtual_list', {}), ('estoque_virtual_salvar', prod)]),
            ('anuncios.anuncio_ver', 'USUARIO', [('anuncio_list', {}), ('anuncio_detail', anun)]),
            ('anuncios.anuncio_publicar', 'SUPERVISOR', [
                ('anuncio_create', {}), ('anuncio_update', anun), ('anuncio_composicao_add', anun),
                ('anuncio_composicao_delete', {'anuncio_public_id': self.anuncio.public_id, 'public_id': self.item.public_id}),
                ('anuncio_toggle_ignorar', anun), ('anuncio_marketplace_publicar', prod),
                ('anuncio_marketplace_create', prod), ('anuncio_marketplace_delete', {'public_id': self.vinculo.public_id})]),
            ('marketplaces.sincronizar_manual', 'SUPERVISOR', [
                ('produto_sincronizar_preco', prod), ('anuncio_importar', conta), ('anuncio_sincronizar', anun),
                ('anuncio_envio_list', {}), ('anuncio_envio_resolver', {'public_id': self.envio.public_id})]),
            ('marketplaces.conector_ver', 'SUPERVISOR', [('canal_list', {})]),
            ('marketplaces.conector_configurar', 'ADMIN', [
                ('conta_marketplace_create', {}), ('conta_marketplace_update', conta), ('conta_marketplace_delete', conta),
                ('conta_marketplace_testar', conta), ('conta_marketplace_desconectar', conta)]),
            ('financeiro.simulador_acessar', 'SUPERVISOR', [('simulador_promocional', {}), ('configuracao_taxas', {})]),
            ('financeiro.taxas_editar', 'ADMIN', [('taxas_loja_update', {'public_id': self.taxas.public_id})]),
            ('financeiro.parametros_canais', 'ADMIN', [('parametro_canal_create', {})]),
            ('core.logs_ver', 'USUARIO', [('log_sincronizacao_list', {})]),
            ('core.auditoria_ver', 'SUPERVISOR', [('log_auditoria_list', {})]),
            ('accounts.matriz', 'ADMIN', [('accounts:matriz', {})]),
            ('accounts.atribuir_perfis', 'ADMIN', [
                ('usuario_create', {}), ('usuario_update', alvo), ('usuario_toggle_status', alvo)]),
            ('accounts.alterar_senha', 'ADMIN', [('usuario_password_reset', alvo)]),
        ]

    def test_retirar_bloqueia_e_devolver_libera(self):
        for codigo, papel, rotas in self.telas():
            self.entrar(papel)
            for nome, kwargs in rotas:
                url = reverse(nome, kwargs=kwargs)
                with self.subTest(codigo=codigo, papel=papel, rota=nome):
                    RegraRBAC.objects.all().delete()
                    self.assertIn(self.client.get(url).status_code, (200, 405), "padrão deveria liberar")
                    self.gravar(codigo, papel, False)
                    self.assertEqual(self.client.get(url).status_code, 403)
                    self.gravar(codigo, papel, True)
                    self.assertIn(self.client.get(url).status_code, (200, 405))

    def test_toda_permissao_do_catalogo_tem_teste_ou_justificativa(self):
        """Uma permissão nova na matriz não pode ficar sem efeito em silêncio."""
        testadas = {codigo for codigo, _, _ in self.telas()}
        cobertas_a_parte = {
            'site.tema_editar', 'anuncios.preco_ajustar',  # testes próprios nesta suíte
            'site.visibilidade_publica',  # ainda sem tela: só o Django Admin altera
            'tenancy.loja_ver', 'tenancy.loja_criar', 'tenancy.loja_editar',  # exclusivas do DEV (teto)
            'core.mockar_dados', 'core.testes_executar',  # exclusivas do DEV (teto)
            'accounts.politica_acesso',  # exclusiva do DEV (teto); teste em test_conta.py
        }
        self.assertEqual(set(MAPA_FUNCIONALIDADES), testadas | cobertas_a_parte)

    def test_dev_nao_e_bloqueado_por_regra_gravada(self):
        self.gravar('catalogo.produto_ver', 'DEV', False)
        self.entrar('DEV')
        self.assertEqual(self.client.get(reverse('produto_list')).status_code, 200)

    def test_anonimo_vai_para_o_login(self):
        for nome in ('produto_list', 'anuncio_create', 'log_auditoria_list', 'canal_list'):
            self.assertEqual(self.client.get(reverse(nome)).status_code, 302, nome)


class LimitesFixosTests(BaseMatrizTestCase):
    def test_regra_gravada_nao_amplia_o_teto(self):
        for codigo in MAPA_FUNCIONALIDADES:
            for papel in ('USUARIO', 'SUPERVISOR', 'ADMIN'):
                self.gravar(codigo, papel, True)
                usuario = self.usuarios[papel]
                esperado = pode_ser_concedida(codigo, papel)
                with self.subTest(codigo=codigo, papel=papel):
                    self.assertEqual(tem_funcionalidade(usuario, codigo), esperado)
                    self.assertEqual(funcionalidades_do_usuario(usuario)[codigo], esperado)

    def test_com_tudo_concedido_o_usuario_continua_barrado(self):
        for codigo in MAPA_FUNCIONALIDADES:
            for papel in ('USUARIO', 'ADMIN'):
                self.gravar(codigo, papel, True)
        prod = {'public_id': self.produto.public_id}
        self.entrar('USUARIO')
        for nome, kwargs in [
            ('produto_delete', prod), ('produto_ajuste_estoque', prod), ('anuncio_marketplace_publicar', prod),
            ('categoria_delete', {'public_id': self.categoria.public_id}), ('conta_marketplace_create', {}),
            ('usuario_create', {}), ('accounts:matriz', {}), ('loja_create', {}), ('testes_dashboard', {}),
        ]:
            self.assertEqual(self.client.get(reverse(nome, kwargs=kwargs)).status_code, 403, nome)
        self.entrar('ADMIN')
        for nome in ('loja_list', 'loja_create', 'testes_dashboard', 'mockar_dados_dashboard'):
            self.assertEqual(self.client.get(reverse(nome)).status_code, 403, nome)

    def test_usuario_nao_altera_preco_mesmo_com_edicao_concedida(self):
        self.gravar('catalogo.produto_editar', 'USUARIO', True)
        self.entrar('USUARIO')
        self.client.post(reverse('produto_update', kwargs={'public_id': self.produto.public_id}), {
            'nome': 'Novo nome', 'sku': 'M-1', 'categoria': self.categoria.public_id, 'preco': '1.00', 'estoque': '999',
            'status': self.produto.status,
        })
        self.produto.refresh_from_db()
        self.assertEqual((self.produto.nome, self.produto.preco, self.produto.estoque), ('Novo nome', Decimal('50.00'), 5))

    def test_concessao_nao_abre_dados_de_outra_loja(self):
        self.gravar('catalogo.produto_ver', 'ADMIN', True)
        self.entrar('ADMIN')
        url = reverse('produto_detail', kwargs={'public_id': self.produto_outra.public_id})
        self.assertIn(self.client.get(url).status_code, (403, 404))

    def test_tela_da_matriz_recusa_conceder_acima_do_teto(self):
        self.entrar('DEV')
        resposta = self.client.post(
            reverse('accounts:matriz_toggle'), content_type='application/json',
            data=json.dumps({'funcionalidade': 'catalogo.produto_excluir', 'papel': 'USUARIO', 'concedido': True}),
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertFalse(RegraRBAC.objects.filter(funcionalidade='catalogo.produto_excluir').exists())


class EdicaoExclusivaDoDevTests(BaseMatrizTestCase):
    """A matriz é única para todas as lojas: o ADMIN consulta, só o DEV altera."""

    def alternar(self, codigo, papel, concedido):
        return self.client.post(
            reverse('accounts:matriz_toggle'), content_type='application/json',
            data=json.dumps({'funcionalidade': codigo, 'papel': papel, 'concedido': concedido}),
        )

    def test_admin_consulta_sem_nenhuma_chave_ativa(self):
        self.entrar('ADMIN')
        resposta = self.client.get(reverse('accounts:matriz'))
        self.assertContains(resposta, "Somente consulta.")
        colunas = [c for m in resposta.context['modulos'] for f in m['funcionalidades'] for c in f['colunas']]
        self.assertTrue(colunas and all(c['bloqueado'] for c in colunas))

    def test_admin_nao_altera_nem_religa_o_que_perdeu(self):
        self.gravar('accounts.atribuir_perfis', 'ADMIN', False)
        self.gravar('accounts.matriz', 'ADMIN', True)
        self.entrar('ADMIN')
        for codigo, papel, concedido in [
            ('accounts.atribuir_perfis', 'ADMIN', True), ('catalogo.produto_criar', 'USUARIO', False)
        ]:
            self.assertEqual(self.alternar(codigo, papel, concedido).status_code, 403)
        self.assertFalse(tem_funcionalidade(self.usuarios['ADMIN'], 'accounts.atribuir_perfis'))
        self.assertTrue(tem_funcionalidade(self.usuarios['USUARIO'], 'catalogo.produto_criar'))

    def test_dev_altera(self):
        self.entrar('DEV')
        self.assertNotContains(self.client.get(reverse('accounts:matriz')), "Somente consulta.")
        self.assertEqual(self.alternar('catalogo.produto_criar', 'USUARIO', False).status_code, 200)
        self.assertFalse(tem_funcionalidade(self.usuarios['USUARIO'], 'catalogo.produto_criar'))


class InterfaceSegueMatrizTests(BaseMatrizTestCase):
    def test_menu_e_botoes_somem_ao_retirar(self):
        self.entrar('SUPERVISOR')
        casos = [
            ('catalogo.produto_ver', 'home', reverse('categoria_list')),
            ('pedidos.pedido_ver', 'home', reverse('pedido_list')),
            ('marketplaces.conector_ver', 'home', reverse('canal_list')),
            ('anuncios.anuncio_ver', 'home', reverse('anuncio_list')),
            ('financeiro.simulador_acessar', 'home', reverse('simulador_promocional')),
            ('core.logs_ver', 'home', reverse('log_sincronizacao_list')),
            ('core.auditoria_ver', 'home', reverse('log_auditoria_list')),
            ('catalogo.produto_criar', 'produto_list', reverse('produto_create')),
            ('catalogo.produto_editar', 'produto_list', reverse('produto_update', kwargs={'public_id': self.produto.public_id})),
            ('catalogo.produto_excluir', 'produto_list', reverse('produto_delete', kwargs={'public_id': self.produto.public_id})),
            ('anuncios.anuncio_publicar', 'anuncio_list', reverse('anuncio_create')),
        ]
        for codigo, pagina, link in casos:
            with self.subTest(codigo=codigo):
                RegraRBAC.objects.all().delete()
                self.assertContains(self.client.get(reverse(pagina)), f'href="{link}"')
                self.gravar(codigo, 'SUPERVISOR', False)
                self.assertNotContains(self.client.get(reverse(pagina)), f'href="{link}"')

    def test_menu_de_usuario_so_aponta_para_telas_que_abrem(self):
        for papel in ('USUARIO', 'SUPERVISOR', 'ADMIN'):
            self.entrar(papel)
            html = self.client.get(reverse('home')).content.decode()
            for nome in ('produto_list', 'categoria_list', 'pedido_list', 'canal_list', 'anuncio_list', 'simulador_promocional',
                         'taxas_loja_list', 'parametro_canal_list', 'log_sincronizacao_list', 'log_auditoria_list',
                         'usuario_list', 'accounts:matriz', 'loja_list', 'testes_dashboard'):
                if f'href="{reverse(nome)}"' in html:
                    with self.subTest(papel=papel, rota=nome):
                        self.assertEqual(self.client.get(reverse(nome)).status_code, 200)


class PermissoesDeCampoTests(BaseMatrizTestCase):
    def test_preco_do_anuncio(self):
        supervisor = self.usuarios['SUPERVISOR']
        self.assertFalse(AnuncioForm(instance=self.anuncio, user=supervisor).fields['preco_venda'].disabled)
        self.assertFalse(PublicarAnuncioForm(produto=self.produto, autor=supervisor).fields['preco'].disabled)
        self.gravar('anuncios.preco_ajustar', 'SUPERVISOR', False)
        self.assertTrue(AnuncioForm(instance=self.anuncio, user=supervisor).fields['preco_venda'].disabled)
        self.assertTrue(PublicarAnuncioForm(produto=self.produto, autor=supervisor).fields['preco'].disabled)

    def test_o_que_e_geral_fica_so_com_o_dev(self):
        """Sem matriz por loja, o que vale para todas as lojas é do DEV, mesmo com registro antigo concedendo."""
        for codigo in ('site.visibilidade_publica', 'accounts.politica_acesso', 'tenancy.loja_editar', 'core.mockar_dados'):
            for papel in ('USUARIO', 'SUPERVISOR', 'ADMIN'):
                RegraRBAC.objects.update_or_create(funcionalidade=codigo, papel=papel, defaults={'concedido': True})
                self.assertFalse(tem_funcionalidade(self.usuarios[papel], codigo), (codigo, papel))

    def test_nem_o_dev_atribui_o_que_e_geral_a_outro_perfil(self):
        gerais = [codigo for codigo, teto in TETO_FUNCIONALIDADES.items() if teto == {'DEV'}]
        self.assertIn('site.visibilidade_publica', gerais)
        self.entrar('DEV')
        colunas = {f['codigo']: f['colunas'] for m in self.client.get(reverse('accounts:matriz')).context['modulos']
                   for f in m['funcionalidades']}
        for codigo in gerais:
            self.assertTrue(all(c['bloqueado'] for c in colunas[codigo]), codigo)
            for papel in ('USUARIO', 'SUPERVISOR', 'ADMIN'):
                r = self.client.post(reverse('accounts:matriz_toggle'), content_type='application/json',
                                     data=json.dumps({'funcionalidade': codigo, 'papel': papel, 'concedido': True}))
                self.assertEqual(r.status_code, 400, (codigo, papel))
        self.assertFalse(RegraRBAC.objects.filter(funcionalidade__in=gerais, concedido=True).exists())

    def test_permissao_nova_precisa_ter_o_alcance_decidido(self):
        """Só entra aqui o que grava ou mostra apenas a própria loja. O que é geral recebe _SO_DEV em TETO_FUNCIONALIDADES."""
        da_loja = {
            'site.tema_editar', 'accounts.matriz', 'accounts.atribuir_perfis', 'accounts.alterar_senha',   # matriz: só consulta
            'catalogo.categoria_gerenciar', 'catalogo.produto_ver', 'catalogo.produto_criar', 'catalogo.produto_editar',
            'catalogo.produto_excluir', 'catalogo.estoque_virtual', 'pedidos.retido_decidir', 'marketplaces.conector_ver', 'marketplaces.conector_configurar',
            'marketplaces.sincronizar_manual', 'anuncios.anuncio_ver', 'anuncios.anuncio_publicar', 'anuncios.preco_ajustar',
            'pedidos.pedido_ver', 'pedidos.pedido_baixar_estoque', 'financeiro.simulador_acessar', 'financeiro.taxas_editar',
            'financeiro.parametros_canais', 'core.logs_ver', 'core.auditoria_ver',
        }
        gerais = {codigo for codigo, teto in TETO_FUNCIONALIDADES.items() if teto == {'DEV'}}
        self.assertEqual(set(MAPA_FUNCIONALIDADES) - gerais, da_loja)

    def test_tema_exige_permissao_mas_claro_escuro_e_livre(self):
        url, escolha = reverse('site:aparencia'), {'modelo': 'T08', 'tom': 'escuro'}
        self.entrar('USUARIO')
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url, escolha).status_code, 403)
        self.assertFalse(ConfigTema.objects.filter(modelo='T08').exists())
        self.assertEqual(self.client.post(reverse('site:iluminacao'), {'iluminacao': 'dark'}).status_code, 200)
        self.entrar('ADMIN')
        self.assertEqual(self.client.post(url, escolha).status_code, 302)
        self.gravar('site.tema_editar', 'ADMIN', False)
        self.assertEqual(self.client.post(url, escolha).status_code, 403)

    def test_salvar_taxas_exige_taxas_editar(self):
        url = reverse('configuracao_taxas')
        self.gravar('financeiro.taxas_editar', 'ADMIN', False)
        self.entrar('ADMIN')
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_senha_e_cadastro_sao_permissoes_independentes(self):
        alvo = {'public_id': self.usuarios['USUARIO'].perfil.public_id}
        self.gravar('accounts.atribuir_perfis', 'ADMIN', False)
        self.entrar('ADMIN')
        self.assertEqual(self.client.get(reverse('usuario_password_reset', kwargs=alvo)).status_code, 200)
        self.assertEqual(self.client.get(reverse('usuario_update', kwargs=alvo)).status_code, 403)

    def test_papeis_do_enum_existem_na_matriz(self):
        self.assertEqual(set(PapelUsuarioEnum.values), set(PAPEL_PARA_GRUPO))
