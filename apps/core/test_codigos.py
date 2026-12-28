# Os códigos foram gerados com auxilio de I.A.
"""LNLN: banco, busca, limites e resposta que não revela se o código existe (Doc ① §17.7 e §22.1, testes 39 a 41)."""
import re
import time
from datetime import timedelta
from unittest import mock

from django.apps import apps
from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import URLResolver, get_resolver, reverse
from django.urls.resolvers import RegexPattern
from django.utils import timezone

from apps.accounts.models import PoliticaAcesso, RegraRBAC
from apps.accounts.rbac import FUNC_PEDIDOS_VER
from apps.accounts.servicos import conta_de
from apps.anuncios.models import HistoricoSincronizacaoAnuncio
from apps.catalogo.models import Categoria, HistoricoPreco, Produto
from apps.core import busca_codigo
from apps.core.codigos import LNLNModel, lnln, registro
from apps.core.models import EventoCodigo, somar_evento
from apps.core.testes_apoio import entrar
from apps.core.views_codigo import ENTRADAS
from apps.marketplaces.models import LogAuditoria, LogSincronizacao
from apps.pedidos.models import BaixaItemPedido, ItemPedidoVenda
from apps.site.models import ConfigSite, ConfigTema

from .test_rotas import VOLATEIS, BaseDuasLojas

URL = '/codigos/buscar/'
AMOSTRA = 'Q9N5S3F4V6F3Z3K5'
ROTAS_DE_TEXTO = {                                           # parâmetro de texto que não é LNLN (project_spec §6.6)
    'loja_detail', 'loja_update', 'loja_modulos',            # slug da loja
    'password_reset_confirm',                                # token do link de recuperação
    'webhook_individual', 'webhook_global', 'webhook_mercadolivre_slug',   # canal do marketplace
    'estaticos',                                             # caminho do arquivo
}


def modelos():
    return [m for m in apps.get_models() if issubclass(m, LNLNModel)]


def com_erro(codigo):
    """Troca o último número: o verificador deixa de conferir."""
    return codigo[:-1] + ('1' if codigo[-1] != '1' else '2')


def rotas_com_texto(resolver=None, ns='', herdou=False):
    """Rotas com parâmetro que aceitaria um LNLN (str, slug, path ou re_path). int e uuid não aceitam."""
    for p in (resolver or get_resolver()).url_patterns:
        if isinstance(p.pattern, RegexPattern):
            aceita = herdou or p.pattern.regex.groups > 0
        else:
            aceita = herdou or any(re.fullmatch(c.regex, AMOSTRA) for c in p.pattern.converters.values())
        if isinstance(p, URLResolver):
            if p.app_name != 'admin':
                yield from rotas_com_texto(p, f'{ns}{p.namespace}:' if p.namespace else ns, aceita)
        elif aceita:
            yield f"{ns}{p.name or 'estaticos'}".removeprefix('core:')


class EstruturaTests(TestCase):
    def test_toda_tabela_do_projeto_tem_codigo_tipo_check_e_busca(self):
        do_projeto = {m for m in apps.get_models() if m.__module__.startswith('apps.')}
        self.assertEqual(do_projeto, set(modelos()))
        self.assertEqual({m.LNLN_CLASSE: m for m in modelos()}, {c: e.modelo for c, e in ENTRADAS.items()})
        self.assertEqual(set(registro().tipos), set(ENTRADAS))
        for m in modelos():
            self.assertIn(f'{m.LNLN_CLASSE}_lnln', [c.name for c in m._meta.constraints], m)
            self.assertFalse(registro().usa_tabela_unica(m.LNLN_CLASSE), m)

    def test_nenhuma_rota_recebe_lnln(self):
        self.assertEqual(set(rotas_com_texto()), ROTAS_DE_TEXTO)


class BaseBusca(BaseDuasLojas):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        for d in (cls.a, cls.b):
            d['item_pedido'] = ItemPedidoVenda.objects.create(pedido=d['pedido'], quantidade=1, preco_unitario=1)
            d['baixa'] = BaixaItemPedido.objects.create(item=d['item_pedido'], produto=d['produto'], quantidade_real=1)
            d['log'] = LogAuditoria.objects.create(loja=d['loja'], evento='LOGIN', detalhes='x')
            d['sinc'] = LogSincronizacao.objects.create(loja=d['loja'], evento='LOGIN')
            d['h_preco'] = HistoricoPreco.objects.create(loja=d['loja'], produto=d['produto'], preco_novo=1)
            d['h_anuncio'] = HistoricoSincronizacaoAnuncio.objects.create(anuncio=d['anuncio'], status_resultante='ENVIADO')
            d['modulo'] = d['loja'].modulos.first()
            d['tema'] = ConfigTema.objects.filter(loja=d['loja']).first() or ConfigTema.objects.create(loja=d['loja'])
            d['site'] = ConfigSite.objects.create(loja=d['loja'])
            d['seguranca'] = conta_de(d['ADMIN'].usuario)
        # Valem para o sistema inteiro: não são de nenhuma loja
        cls.gerais = [RegraRBAC.objects.create(funcionalidade=FUNC_PEDIDOS_VER, papel='SUPERVISOR', concedido=True),
                      PoliticaAcesso.objects.create()]

    def setUp(self):
        super().setUp()
        fim = int(time.time()) + 50                          # janela fixa: a virada do minuto não zera a conta no meio do teste
        janela = mock.patch('django_ratelimit.core._get_window', return_value=fim)
        janela.start()
        self.addCleanup(janela.stop)

    def buscar(self, codigo, cliente=None, **extra):
        return (cliente or self.client).post(URL, {'codigo': codigo}, **extra)

    def por_classe(self, d):
        return {o.LNLN_CLASSE: o for o in d.values() if isinstance(o, LNLNModel)}

    def limpo(self, r, codigo):
        corpo = VOLATEIS.sub(b'', r.content)
        return r.status_code, r.headers.get('Location'), corpo.replace(codigo.encode(), b'')


class BancoTests(BaseBusca):
    def test_todo_registro_nasce_com_codigo_do_seu_tipo(self):
        somar_evento('INVALIDO', '1', 'r', 'x')
        for m in modelos():
            codigos = list(m.objects.values_list('codigo', flat=True))
            self.assertTrue(codigos, m)
            for codigo in codigos:
                r = registro().validar(codigo, m.LNLN_CLASSE)
                self.assertTrue(r and r.aviso is None and r.canonico == codigo, (m, codigo))

    def test_salvar_de_novo_nao_troca_o_codigo(self):
        p = self.a['produto']
        antes = p.codigo
        p.nome = 'outro'
        p.save()
        p.refresh_from_db()
        self.assertEqual(p.codigo, antes)

    def test_o_banco_recusa_codigo_malformado(self):
        for nome in ('loja', 'USUARIO', 'produto', 'conta', 'pedido', 'taxas', 'anuncio', 'evento'):
            o = self.a[nome]
            for ruim in ('', o.codigo.lower(), lnln.formatar(o.codigo), o.codigo[:15], com_erro(o.codigo), o.codigo + 'A'):
                with self.subTest(modelo=nome, ruim=ruim), self.assertRaises(IntegrityError), transaction.atomic():
                    type(o).objects.filter(pk=o.pk).update(codigo=ruim)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Produto.objects.bulk_create([Produto(loja=self.a['loja'], categoria=self.a['categoria'], sku='LOTE', nome='x')])

    def test_codigo_repetido_e_sorteado_de_novo_sem_desfazer_a_transacao(self):
        repetido, novo = self.a['categoria'].codigo, registro().gerar('categoria')
        with transaction.atomic():
            antes = Categoria.objects.create(loja=self.a['loja'], nome='antes')
            with mock.patch('registro.Registro.gerar', side_effect=[repetido, novo]):
                criada = Categoria.objects.create(loja=self.a['loja'], nome='nova')
        self.assertEqual(criada.codigo, novo)
        self.assertTrue(Categoria.objects.filter(pk=antes.pk).exists())

    def test_outra_recusa_do_banco_nao_e_escondida(self):
        nova = Categoria(loja=self.a['loja'], nome='x', slug='geral')          # slug repetido na loja
        with self.assertRaises(IntegrityError), transaction.atomic():
            nova.save()
        self.assertEqual(nova.codigo, '')

    def test_validacao_antes_de_salvar_aceita_registro_sem_codigo(self):
        Categoria(loja=self.a['loja'], nome='nova', slug='nova').full_clean()
        with self.assertRaises(ValidationError):
            Categoria(loja=self.a['loja'], nome='nova', slug='nova', codigo='ERRADO').full_clean()


class BuscaTests(BaseBusca):
    def test_dono_encontra_e_a_pagina_abre(self):
        somar_evento('INVALIDO', '1', 'r', 'x')
        objetos = self.por_classe(self.a) | {o.LNLN_CLASSE: o for o in (*self.gerais, EventoCodigo.objects.get())}
        self.assertEqual(set(objetos), set(ENTRADAS))
        so_dev = {'loja', 'modulo_loja', 'politica_acesso', 'config_site', 'evento_codigo'}
        for usuario, sem in ((self.a['ADMIN'].usuario, so_dev), (self.dev, set())):
            entrar(self.client, usuario)
            for classe, o in objetos.items():
                if classe == 'perfil_usuario':
                    o = self.a['USUARIO']
                with self.subTest(usuario=usuario.username, classe=classe):
                    r = self.buscar(o.codigo_exibicao.lower())           # com hífen e em minúsculas também vale
                    if classe in sem:
                        self.assertEqual(r.status_code, 404)
                        cache.clear()
                        continue
                    if ENTRADAS[classe].destino is None:                 # sem tela própria: a ficha vem na resposta
                        self.assertContains(r, o.codigo_exibicao)
                        self.assertIn('no-store', r['Cache-Control'])
                        continue
                    self.assertEqual(r.status_code, 302, r.content[:200])
                    self.assertNotIn(o.codigo, r['Location'])
                    pagina = self.client.get(r['Location'])
                    self.assertEqual(pagina.status_code, 200)
                    if classe != 'anuncio_marketplace' and not (classe == 'conta_seguranca' and usuario == self.dev):
                        self.assertContains(pagina, o.codigo_exibicao)

    def test_quem_so_consulta_vai_para_a_lista(self):
        for papel in ('SUPERVISOR', 'USUARIO'):
            entrar(self.client, self.a[papel].usuario)
            for classe, o in self.por_classe(self.a).items():
                cache.clear()
                r = self.buscar(o.codigo)
                with self.subTest(papel=papel, classe=classe):
                    self.assertIn(r.status_code, (302, 404))
                    if r.status_code == 302:                             # nunca leva a uma página recusada
                        self.assertEqual(self.client.get(r['Location']).status_code, 200)

    def test_codigo_alheio_responde_igual_a_inexistente(self):
        self.assertEqual(set(settings.LNLN_ENTRADAS), {'buscar_codigo'})
        for papel in ('ADMIN', 'SUPERVISOR', 'USUARIO'):
            entrar(self.client, self.a[papel].usuario)
            for classe, o in self.por_classe(self.b).items():
                cache.clear()
                falso = registro().gerar(classe)
                with self.subTest(papel=papel, classe=classe):
                    alheio = self.limpo(self.buscar(o.codigo), o.codigo)
                    self.assertEqual(alheio, self.limpo(self.buscar(falso), falso))
                    self.assertEqual(alheio[0], 404)
                    e1, e2 = com_erro(o.codigo), com_erro(falso)
                    digitacao = self.limpo(self.buscar(e1), e1)
                    self.assertEqual(digitacao, self.limpo(self.buscar(e2), e2))
                    self.assertEqual(digitacao[0], 400)
                    self.assertIn('Confira o código digitado.'.encode(), digitacao[2])

    def test_sem_permissao_ou_modulo_nao_encontra(self):
        pedido = self.a['pedido']
        entrar(self.client, self.a['ADMIN'].usuario)
        self.assertEqual(self.buscar(pedido.codigo).status_code, 302)
        regra = RegraRBAC.objects.create(funcionalidade=FUNC_PEDIDOS_VER, papel='ADMIN', concedido=False)
        self.assertEqual(self.buscar(pedido.codigo).status_code, 404)
        regra.delete()
        self.assertEqual(self.buscar(pedido.codigo).status_code, 302)
        self.a['loja'].modulos.filter(modulo='pedidos').update(ativo=False)
        self.assertEqual(self.buscar(pedido.codigo).status_code, 404)

    def test_so_por_post_e_com_login(self):
        self.assertEqual(reverse('buscar_codigo'), URL)
        r = self.buscar(self.a['pedido'].codigo)
        self.assertTrue(r['Location'].startswith(reverse('login')))
        entrar(self.client, self.a['ADMIN'].usuario)
        self.assertEqual(self.client.get(URL, {'codigo': self.a['pedido'].codigo}).status_code, 405)

    def test_texto_digitado_volta_escapado(self):
        entrar(self.client, self.a['ADMIN'].usuario)
        for texto in ('', '"><script>x', 'A' * 5000, '\x00'):
            r = self.buscar(texto)
            self.assertEqual(r.status_code, 400)
            self.assertNotContains(r, '<script>x', status_code=400)

    def test_listas_mostram_o_codigo(self):
        entrar(self.client, self.dev)
        a = self.a
        for rota, o in (('produto_list', a['produto']), ('categoria_list', a['categoria']), ('anuncio_list', a['anuncio']),
                        ('canal_list', a['conta']), ('pedido_list', a['pedido']), ('usuario_list', a['ADMIN']),
                        ('loja_list', a['loja']), ('taxas_loja_list', a['taxas']), ('parametro_canal_list', a['parametro'])):
            with self.subTest(rota=rota):
                self.assertContains(self.client.get(reverse(rota)), o.codigo_exibicao)

    def test_filtro_por_registro_nas_listas_de_log(self):
        entrar(self.client, self.a['ADMIN'].usuario)
        for rota, meu, alheio in (('log_auditoria_list', self.a['log'], self.b['log']),
                                  ('log_sincronizacao_list', self.a['evento'], self.b['evento'])):
            self._so_o_registro(rota, meu, alheio, 'webhooks')
        self._so_o_registro('log_sincronizacao_list', self.a['sinc'], self.b['sinc'], 'telemetria')

    def test_historico_antigo_aparece_na_ficha(self):
        entrar(self.client, self.a['ADMIN'].usuario)
        for _ in range(31):
            HistoricoPreco.objects.create(loja=self.a['loja'], produto=self.a['produto'], preco_novo=2)
            HistoricoSincronizacaoAnuncio.objects.create(anuncio=self.a['anuncio'], status_resultante='ENVIADO')
        for o in (self.a['h_preco'], self.a['h_anuncio']):
            destino = self.buscar(o.codigo)['Location']
            self.assertContains(self.client.get(destino), o.codigo_exibicao)
            self.assertNotContains(self.client.get(destino.split('?')[0]), o.codigo_exibicao)

    def test_politica_mantem_o_codigo(self):
        antes = PoliticaAcesso.objects.get().codigo
        PoliticaAcesso(inatividade_minutos=30).save()
        self.assertEqual(PoliticaAcesso.objects.get().codigo, antes)

    def _so_o_registro(self, rota, meu, alheio, aba):
        for valor, mostra in ((meu.public_id, True), (alheio.public_id, False), ('invalido', False)):
            r = self.client.get(reverse(rota), {'aba': aba, 'registro': valor})
            self.assertEqual(r.status_code, 200)
            (self.assertContains if mostra else self.assertNotContains)(r, meu.codigo_exibicao)
            self.assertNotContains(r, alheio.codigo_exibicao)


class LimiteBuscaTests(BaseBusca):
    def setUp(self):
        super().setUp()
        entrar(self.client, self.a['ADMIN'].usuario)

    def test_inexistente_e_alheio_bloqueiam_no_mesmo_ponto(self):
        for codigos in ([registro().gerar('pedido') for _ in range(5)], [self.b['pedido'].codigo] * 5,
                        [self.b['pedido'].codigo, registro().gerar('pedido')] * 2 + [registro().gerar('pedido')]):
            cache.clear()
            self.assertEqual([self.buscar(c).status_code for c in codigos], [404] * 5)
            r = self.buscar(self.a['pedido'].codigo)                     # nem o código certo passa durante o bloqueio
            self.assertEqual(r.status_code, 429)
            self.assertGreater(int(r['Retry-After']), 0)

    def test_erro_de_digitacao_bloqueia_apos_vinte_sem_consultar_registros(self):
        ruim = com_erro(self.b['pedido'].codigo)
        with mock.patch('apps.core.views_codigo.escopo_da_classe', side_effect=AssertionError('consultou o banco')):
            self.assertEqual({self.buscar(ruim).status_code for _ in range(20)}, {400})
        self.assertEqual(self.buscar(ruim).status_code, 429)

    def test_colega_na_mesma_rede_nao_e_bloqueado(self):
        for _ in range(6):
            self.buscar(registro().gerar('pedido'))
        colega = self.client_class()
        entrar(colega, self.a['SUPERVISOR'].usuario)
        self.assertEqual(self.buscar(self.a['pedido'].codigo, colega).status_code, 302)

    def test_rede_bloqueia_contra_volume(self):
        limites = [(n, e, p, 3 if n == 'codigo_rede' else m, j, b) for n, e, p, m, j, b in busca_codigo.LIMITES_CODIGO]
        with mock.patch.object(busca_codigo, 'LIMITES_CODIGO', limites):
            for _ in range(3):
                self.buscar(registro().gerar('pedido'))
            colega = self.client_class()
            entrar(colega, self.a['SUPERVISOR'].usuario)
            self.assertEqual(self.buscar(self.a['pedido'].codigo, colega).status_code, 429)
            self.assertEqual(self.buscar(self.a['pedido'].codigo, colega, REMOTE_ADDR='203.0.113.9').status_code, 302)

    @override_settings(LNLN_BUSCA_MODO='observar')
    def test_modo_observar_registra_sem_bloquear(self):
        self.assertEqual({self.buscar(registro().gerar('pedido')).status_code for _ in range(8)}, {404})
        self.assertEqual(sum(EventoCodigo.objects.filter(evento='INEXISTENTE').values_list('total', flat=True)), 8)     # a hora pode virar no meio

    def test_registro_e_alerta_sem_o_codigo(self):
        alheio, falso = self.b['pedido'].codigo, registro().gerar('pedido')
        with self.assertLogs('apps.core.busca_codigo', 'WARNING') as logs:
            for codigo in (alheio, alheio, alheio, alheio, com_erro(alheio), falso):
                self.buscar(codigo)
        self.assertEqual(sum('codigo_sem_permissao' in m for m in logs.output), 1)       # um alerta por período
        self.assertEqual(dict(EventoCodigo.objects.values_list('evento', 'total')), {'SEM_PERMISSAO': 4, 'INVALIDO': 1, 'INEXISTENTE': 1})
        guardado = ' '.join(logs.output) + str(list(EventoCodigo.objects.values()))
        for codigo in (alheio, falso):
            self.assertNotIn(codigo, guardado)
            self.assertNotIn(lnln.formatar(codigo), guardado)

    def test_falha_no_registro_nao_derruba_a_busca(self):
        with mock.patch.object(EventoCodigo.objects, 'get_or_create', side_effect=RuntimeError), self.assertLogs('apps.core.models', 'ERROR'):
            self.assertEqual(self.buscar(registro().gerar('pedido')).status_code, 404)

    def test_eventos_antigos_sao_apagados(self):
        velho = EventoCodigo.objects.create(hora=timezone.now() - timedelta(days=settings.LNLN_EVENTOS_DIAS + 1),
                                            evento='INVALIDO', usuario='1', rede='r', rota='x', total=1)
        somar_evento('INVALIDO', '1', 'r', 'x')
        self.assertFalse(EventoCodigo.objects.filter(pk=velho.pk).exists())
        self.assertEqual(EventoCodigo.objects.count(), 1)
