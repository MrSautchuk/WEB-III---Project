# Os códigos foram gerados com auxilio de I.A.
"""Varredura de todas as rotas: login por padrão, permissão e separação entre lojas (Doc ① §17.2 e §17.7).

Rota nova entra sozinha na varredura. Se for pública, só exigir login ou receber UUID, precisa entrar nas listas abaixo.
"""
import re
import uuid
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.cache import cache
from django.db.models import Model
from django.forms.models import model_to_dict
from django.test import TestCase
from django.urls import URLResolver, get_resolver, reverse
from django.urls.converters import UUIDConverter

from apps.accounts.models import RegraRBAC
from apps.accounts.rbac import MAPA_FUNCIONALIDADES
from apps.anuncios.models import Anuncio, AnuncioComposicao, EnvioEstoque
from apps.catalogo.models import AnuncioMarketplace, Categoria, Produto
from apps.core.testes_apoio import entrar
from apps.financeiro.models import ConfiguracaoTaxasLoja, ParametroCanalMarketplace
from apps.marketplaces.models import ContaMarketplace, WebhookEventLog
from apps.pedidos.models import PedidoVenda
from apps.site.models import ConfigTema
from apps.tenancy.models import Loja, PerfilUsuario

PUBLICAS = {
    'site:raiz', 'site:landing',                                     # LP
    'site:tema_css', 'estaticos',                                    # visual da LP e do login
    'login', 'logout', 'password_reset', 'password_reset_done',
    'password_reset_confirm', 'password_reset_complete',             # a pessoa ainda não entrou
    'webhook_global', 'webhook_individual', 'mercadolivre_webhook', 'webhook_mercadolivre',
    'webhook_mercadolivre_slug', 'webhook_shopee', 'webhook_magalu',  # quem chama é o marketplace; vale a assinatura
    'relatorio_csp',                                                 # o navegador envia sem login
}
SO_LOGIN = {                                                         # sem permissão na matriz: valem para qualquer perfil
    'schema', 'swagger-ui', 'redoc', 'home',
    'password_change', 'admin_password_change', 'site:iluminacao',  # claro/escuro é preferência de cada pessoa
    'accounts:seguranca', 'accounts:senha_trocar', 'accounts:sessoes_encerrar', 'accounts:retomar',
    'accounts:mfa_verificar', 'accounts:mfa_cadastrar', 'accounts:mfa_codigos', 'accounts:mfa_codigos_novos',
    'accounts:mfa_trocar',                                           # a própria conta
    'buscar_codigo',                                                 # cada entidade confere a própria permissão (test_codigos.py)
    'usuario_senha_temporaria',                                      # só mostra o que a própria sessão gerou
    'mercadolivre_callback', 'mercadolivre_callback_v1', 'mercadolivre_callback_pstmn',  # exige o state da própria sessão
}
EXEMPLOS = {'uuid': uuid.UUID(int=7), 'slug': 'x', 'str': 'x', 'path': 'x'}
VOLATEIS = re.compile(rb'nonce="[^"]*"|name="csrfmiddlewaretoken" value="[^"]*"|[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}')


def rotas(resolver=None, prefixo='', ns=''):
    """(nome, caminho, tem_uuid) de todas as rotas, menos as internas do Django Admin."""
    for p in (resolver or get_resolver()).url_patterns:
        if isinstance(p, URLResolver):
            if p.namespace == 'admin' or p.app_name == 'admin':
                continue
            yield from rotas(p, prefixo + str(p.pattern), f'{ns}{p.namespace}:' if p.namespace else ns)
            continue
        bruto = prefixo + str(p.pattern)
        nome = f'{ns}{p.name}' if p.name else 'estaticos' if 'static' in bruto else 'admin_password_change'
        if bruto.startswith('^') or '(?P' in bruto:
            caminho = 'static/images/fokus-logo.png'
        else:
            caminho = re.sub(r'<(?:(\w+):)?\w+>', lambda m: str(EXEMPLOS[m[1] or 'str']), bruto)
        yield nome.removeprefix('core:'), '/' + caminho, any(
            isinstance(c, UUIDConverter) for c in getattr(p.pattern, 'converters', {}).values())


class LoginPorPadraoTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_anonimo_so_abre_as_rotas_publicas(self):
        vistas = set()
        for nome, caminho, _ in rotas():
            vistas.add(nome)
            for metodo in ('get', 'post'):
                r = getattr(self.client, metodo)(caminho)
                pede_login = r.status_code in (401, 403) or (
                    r.status_code == 302 and r['Location'].startswith(reverse('login')))
                with self.subTest(rota=nome, metodo=metodo):
                    if nome not in PUBLICAS:
                        self.assertTrue(pede_login, f'{caminho} abre sem login ({r.status_code})')
                    elif metodo == 'get':
                        self.assertFalse(r.status_code == 302 and '?next=' in r['Location'], f'{caminho} pede login')
        self.assertFalse((PUBLICAS | SO_LOGIN) - vistas, 'Rota listada que não existe mais')

    def test_landing_e_recuperacao_de_senha_abrem_sem_login(self):
        for url in ('/', reverse('site:landing')):
            self.assertTemplateUsed(self.client.get(url), 'site/landing.html')
        self.assertEqual(self.client.get(reverse('password_reset')).status_code, 200)
        self.assertEqual(self.client.get(reverse('site:tema_css')).status_code, 200)


class BaseDuasLojas(TestCase):
    """Loja A ataca; loja B tem os mesmos nomes e códigos, com a marca ALHEIO onde aparece na tela."""

    @classmethod
    def setUpTestData(cls):
        cls.a, cls.b = cls._loja('A', '11'), cls._loja('B', '22')
        cls.dev = User.objects.create_user('dev', password='x')
        PerfilUsuario.objects.create(usuario=cls.dev, papel='DEV')

    @staticmethod
    def _loja(letra, cnpj):
        marca = 'ALHEIO' if letra == 'B' else 'PROPRIO'
        d = {'loja': Loja.objects.create(nome=f'{marca}-loja', slug=f'loja-{letra.lower()}', cnpj=f'{cnpj}.111.111/0001-11')}
        loja = d['loja']
        loja.garantir_modulos_padrao()
        loja.modulos.update(ativo=True)
        for papel in ('ADMIN', 'SUPERVISOR', 'USUARIO'):
            u = User.objects.create_user(f'{marca}-{papel}'.lower(), password='x', first_name=marca)
            d[papel] = PerfilUsuario.objects.create(usuario=u, papel=papel, loja=loja)
        d['categoria'] = Categoria.objects.create(loja=loja, nome=f'{marca}-cat', slug='geral')
        d['produto'] = Produto.objects.create(loja=loja, categoria=d['categoria'], sku=f'SKU-{marca}', nome=f'{marca}-prod', virtual_ativo=True,
                                              preco=Decimal('50'), estoque=5, status='ATIVO')
        d['conta'] = ContaMarketplace.objects.create(loja=loja, canal='mercadolivre', apelido_conta=f'{marca}-conta',
                                                     seller_id_externo=cnpj, access_token='TOKEN')
        d['anuncio'] = Anuncio.objects.create(conta=d['conta'], item_id_externo=f'MLB{cnpj}', titulo=f'{marca}-anuncio',
                                              preco_venda=Decimal('60'), estoque_publicado=1)
        d['item'] = AnuncioComposicao.objects.create(anuncio=d['anuncio'], produto=d['produto'], quantidade=1)
        d['vinculo'] = AnuncioMarketplace.objects.create(produto=d['produto'], conta_marketplace=d['conta'],
                                                         item_id_externo=f'MLV{cnpj}')
        d['pedido'] = PedidoVenda.objects.create(loja=loja, conta_marketplace=d['conta'], pedido_id_externo=f'P{cnpj}',
                                                 comprador_nome=f'{marca}-comprador')
        d['taxas'] = ConfiguracaoTaxasLoja.objects.get_or_create(loja=loja)[0]
        d['parametro'] = ParametroCanalMarketplace.objects.filter(loja=loja).first() or (
            ParametroCanalMarketplace.objects.create(loja=loja, marketplace='mercadolivre_classico'))
        d['envio'] = EnvioEstoque.objects.create(conta=d['conta'], item_id_externo=f'ENV-{marca}', produto=d['produto'], tentativas=1)
        d['evento'] = WebhookEventLog.objects.create(topic='orders_v2', resource=f'/orders/{marca}', user_id=cnpj)
        return d

    def setUp(self):
        cache.clear()

    def retrato(self, dados):
        """Estado gravado de todos os objetos da loja. DoesNotExist aqui significa objeto excluído."""
        return {k: model_to_dict(type(o).objects.get(pk=o.pk)) for k, o in dados.items() if isinstance(o, Model)}


class PermissaoTests(BaseDuasLojas):
    def test_sem_nenhuma_permissao_toda_rota_responde_403(self):
        for codigo in MAPA_FUNCIONALIDADES:
            RegraRBAC.objects.create(funcionalidade=codigo, papel='USUARIO', concedido=False)
        entrar(self.client, self.a['USUARIO'].usuario)
        for nome, caminho, _ in rotas():
            if nome in PUBLICAS | SO_LOGIN:
                continue
            respostas = [getattr(self.client, metodo)(caminho).status_code for metodo in ('get', 'post')]
            with self.subTest(rota=nome):
                self.assertIn(403, respostas)
                self.assertFalse(set(respostas) - {403, 405})


class SeparacaoEntreLojasTests(BaseDuasLojas):
    CATALOGO = {                                                      # rota com UUID -> objeto da outra loja
        'usuario_update': 'USUARIO', 'usuario_toggle_status': 'USUARIO', 'usuario_password_reset': 'USUARIO',
        'conta_marketplace_update': 'conta', 'conta_marketplace_delete': 'conta', 'conta_marketplace_testar': 'conta',
        'conta_marketplace_desconectar': 'conta', 'mercadolivre_autorizar': 'conta', 'anuncio_importar': 'conta',
        'webhook_event_replay': 'evento',
        'produto_detail': 'produto', 'produto_update': 'produto', 'produto_delete': 'produto',
        'produto_baixa_avaria': 'produto', 'produto_baixa_estoque': 'produto', 'produto_ajuste_estoque': 'produto',
        'produto_sincronizar_preco': 'produto', 'produto_sincronizar_preco_meli': 'produto',
        'anuncio_marketplace_publicar': 'produto', 'anuncio_marketplace_create': 'produto',
        'anuncio_marketplace_delete': 'vinculo',
        'categoria_update': 'categoria', 'categoria_delete': 'categoria',
        'anuncio_detail': 'anuncio', 'anuncio_update': 'anuncio', 'anuncio_composicao_add': 'anuncio',
        'anuncio_sincronizar': 'anuncio', 'anuncio_envio_resolver': 'envio', 'anuncio_toggle_ignorar': 'anuncio',
        'anuncio_composicao_delete': 'item', 'anuncio_composicao_delete_legacy': 'item',
        'pedido_detail': 'pedido', 'pedido_decidir': 'pedido', 'estoque_virtual_salvar': 'produto', 'taxas_loja_update': 'taxas', 'parametro_canal_update': 'parametro',
    }
    SO_DEV = {'loja_detail_uuid', 'loja_update_uuid', 'loja_modulos_uuid'}      # 403 antes de consultar o objeto
    SEM_LOGIN = {'webhook_individual'}

    def kwargs(self, rota, objeto):
        extra = {'anuncio_public_id': objeto.anuncio.public_id} if rota == 'anuncio_composicao_delete' else {}
        return {'public_id': objeto.public_id, **extra}

    def test_toda_rota_com_uuid_esta_na_varredura(self):
        com_uuid = {nome for nome, _, tem in rotas() if tem}
        self.assertEqual(com_uuid, set(self.CATALOGO) | self.SO_DEV | self.SEM_LOGIN)

    def test_registro_de_outra_loja_responde_igual_a_inexistente(self):
        entrar(self.client, self.a['ADMIN'].usuario)
        antes = self.retrato(self.b)
        for rota, chave in self.CATALOGO.items():
            kwargs = self.kwargs(rota, self.b[chave])
            for metodo in ('get', 'post'):
                with self.subTest(rota=rota, metodo=metodo):
                    alheio = getattr(self.client, metodo)(reverse(rota, kwargs=kwargs))
                    falso = getattr(self.client, metodo)(reverse(rota, kwargs={k: uuid.uuid4() for k in kwargs}))
                    self.assertEqual(alheio.status_code, falso.status_code)
                    self.assertIn(alheio.status_code, (404, 405))
                    self.assertEqual(VOLATEIS.sub(b'', alheio.content), VOLATEIS.sub(b'', falso.content))
        self.assertEqual(self.retrato(self.b), antes)

    def test_rotas_do_dev_nao_revelam_se_a_loja_existe(self):
        entrar(self.client, self.a['ADMIN'].usuario)
        for rota in self.SO_DEV:
            for codigo in (self.b['loja'].public_id, uuid.uuid4()):
                self.assertEqual(self.client.get(reverse(rota, kwargs={'public_id': codigo})).status_code, 403)

    def test_telas_e_filtros_nao_mostram_dados_de_outra_loja(self):
        b = self.b
        filtros = {'loja': b['loja'].public_id, 'conta': b['conta'].public_id, 'categoria': b['categoria'].public_id, 'produto': b['produto'].public_id}
        tentativas = [{}, *({k: v} for k, v in filtros.items()), {'q': 'ALHEI'}, {'aba': 'webhooks'}]
        for papel in ('ADMIN', 'SUPERVISOR', 'USUARIO'):
            entrar(self.client, self.a[papel].usuario)
            for nome, caminho, _ in rotas():
                if '<' in caminho or 'x/' in caminho.split('/') or nome in PUBLICAS or caminho.startswith('/accounts/2fa'):
                    continue
                # o ADMIN tenta todos os filtros; os demais perfis usam as mesmas consultas, então basta a loja
                for params in tentativas if papel == 'ADMIN' else tentativas[:2]:
                    r = self.client.get(caminho, params)
                    with self.subTest(papel=papel, rota=nome, params=params):
                        self.assertNotContains(r, 'ALHEIO', status_code=r.status_code)
                        self.assertNotContains(r, 'alheio-', status_code=r.status_code)

    def test_listagens_mostram_os_proprios_dados(self):
        """Garante que o teste anterior não passa por tela vazia."""
        entrar(self.client, self.a['ADMIN'].usuario)
        for rota in ('produto_list', 'categoria_list', 'anuncio_list', 'pedido_list', 'canal_list', 'estoque_virtual_list', 'anuncio_envio_list'):
            self.assertContains(self.client.get(reverse(rota)), 'PROPRIO')
        self.assertContains(self.client.get(reverse('usuario_list')), 'proprio-supervisor')

    def test_codigo_de_outra_loja_no_corpo_e_recusado(self):
        a, b = self.a, self.b
        entrar(self.client, a['ADMIN'].usuario)
        antes = self.retrato(b)
        for rota in ('calcular_margem', 'simulador_promocional'):
            for codigo in (b['produto'].public_id, uuid.uuid4()):
                self.assertEqual(self.client.post(reverse(rota), {'produto_id': codigo}).status_code, 404, rota)
        self.client.post(reverse('produto_sincronizar_lote'), {'produtos_ids': b['produto'].public_id})
        self.client.post(reverse('produto_update', kwargs={'public_id': a['produto'].public_id}), {
            'loja': b['loja'].public_id, 'categoria': b['categoria'].public_id, 'sku': 'NOVO', 'nome': 'Novo', 'preco': '50', 'estoque': 5,
            'status': 'ATIVO'})
        for rota in ('anuncio_marketplace_publicar', 'anuncio_marketplace_create'):
            self.client.post(reverse(rota, kwargs={'public_id': a['produto'].public_id}), {
                'conta': b['conta'].public_id, 'conta_marketplace': b['conta'].public_id, 'item_id_externo': 'MLBX', 'titulo': 'x',
                'preco_venda': '50', 'preco': '50', 'status_anuncio': 'ATIVO', 'quantidade': 1})
        self.client.post(reverse('anuncio_update', kwargs={'public_id': a['anuncio'].public_id}), {
            'conta': b['conta'].public_id, 'item_id_externo': 'MLB11', 'titulo': 'x', 'preco_venda': '60', 'status': 'active',
            'itens_composicao-TOTAL_FORMS': 1, 'itens_composicao-INITIAL_FORMS': 0,
            'itens_composicao-0-produto': b['produto'].public_id, 'itens_composicao-0-quantidade': 1})
        self.client.post(reverse('anuncio_composicao_add', kwargs={'public_id': a['anuncio'].public_id}), {
            'produto': b['produto'].public_id, 'quantidade': 1})
        self.assertEqual(self.retrato(b), antes)
        self.assertEqual(Produto.objects.get(pk=a['produto'].pk).categoria, a['categoria'])
        self.assertEqual(Anuncio.objects.get(pk=a['anuncio'].pk).conta, a['conta'])
        self.assertFalse(AnuncioComposicao.objects.filter(anuncio=a['anuncio'], produto=b['produto']).exists())
        self.assertFalse(AnuncioMarketplace.objects.filter(produto=a['produto'], conta_marketplace=b['conta']).exists())

    def test_loja_enviada_no_formulario_e_ignorada(self):
        b = self.b
        entrar(self.client, self.a['ADMIN'].usuario)
        antes = {m: m.objects.filter(**{campo: b['loja']}).count() for m, campo in self.POR_LOJA.items()}
        comum = {'loja': b['loja'].public_id, 'nome': 'Novo', 'slug': 'novo', 'ativo': 'on'}
        self.client.post(reverse('categoria_create'), comum)
        self.client.post(reverse('produto_create'), {**comum, 'sku': 'N1', 'estoque': 1, 'status': 'RASCUNHO'})
        self.client.post(reverse('usuario_create'), {**comum, 'username': 'novo', 'papel': 'USUARIO', 'email': 'n@x.com',
                                                     'first_name': 'N', 'last_name': 'N'})
        self.client.post(reverse('conta_marketplace_create'), {**comum, 'canal': 'shopee', 'apelido_conta': 'n',
                                                               'tipo_aplicacao': 'GLOBAL'})
        self.client.post(reverse('parametro_canal_create'), {**comum, 'marketplace': 'shopee', 'comissao_padrao': '0.1'})
        self.assertEqual({m: m.objects.filter(**{campo: b['loja']}).count() for m, campo in self.POR_LOJA.items()}, antes)
        self.assertTrue(Categoria.objects.filter(loja=self.a['loja'], nome='Novo').exists())

    POR_LOJA = {Categoria: 'loja', Produto: 'loja', PerfilUsuario: 'loja', ContaMarketplace: 'loja',
                ParametroCanalMarketplace: 'loja'}

    def test_admin_nao_altera_o_tema_das_outras_lojas(self):
        ConfigTema.objects.all().delete()
        geral = ConfigTema.objects.create(loja=None, modelo='T01')
        entrar(self.client, self.a['ADMIN'].usuario)
        self.client.post(reverse('site:aparencia'), {'modelo': 'T05', 'tom': 'claro'})
        geral.refresh_from_db()
        self.assertEqual(geral.modelo, 'T01')
        self.assertEqual(ConfigTema.get_tema_ativo(self.a['loja']).modelo, 'T05')
        self.assertEqual(ConfigTema.get_tema_ativo(self.b['loja']).modelo, 'T01')

    def test_aba_de_webhooks_lista_os_proprios_eventos(self):
        entrar(self.client, self.a['ADMIN'].usuario)
        r = self.client.get(reverse('log_sincronizacao_list'), {'aba': 'webhooks'})
        self.assertContains(r, reverse('webhook_event_replay', kwargs={'public_id': self.a['evento'].public_id}))

    def test_sincronizar_lote_sem_selecao_volta_para_a_lista(self):
        entrar(self.client, self.a['ADMIN'].usuario)
        self.assertRedirects(self.client.post(reverse('produto_sincronizar_lote')), reverse('produto_list'))
        self.assertEqual(self.client.get(reverse('produto_sincronizar_lote')).status_code, 405)

    def test_dev_alcanca_as_duas_lojas(self):
        entrar(self.client, self.dev)
        for dados in (self.a, self.b):
            self.assertEqual(self.client.get(reverse('produto_detail', kwargs={'public_id': dados['produto'].public_id})).status_code, 200)

    def test_retorno_do_dev_nao_leva_a_outro_site(self):
        entrar(self.client, self.dev)
        r = self.client.post(reverse('alternar_simulacao_mock'), {'next': 'https://mau.example/'})
        self.assertRedirects(r, reverse('mockar_dados_dashboard'), fetch_redirect_response=False)
