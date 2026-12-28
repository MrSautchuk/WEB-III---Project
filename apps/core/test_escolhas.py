# Os códigos foram gerados com auxilio de I.A.
"""O número interno do banco não sai para a tela nem é aceito de volta (Doc ① §10.4)."""
import re
import uuid
from decimal import Decimal
from unittest import skipUnless

from django.apps import apps
from django.db import connection
from django.urls import reverse

from apps.anuncios.models import AnuncioComposicao
from apps.catalogo.models import HistoricoPreco
from apps.core import test_rotas                                  # o módulo, para não repetir os testes dele aqui
from apps.core.test_rotas import PUBLICAS, rotas
from apps.core.testes_apoio import entrar
from apps.marketplaces.models import LogAuditoria, LogSincronizacao

INTERNO = re.compile(r'(?<![\w.-])7[0-9]{2}00[0-9]{4}(?![\w-])')      # faixa reservada para os números internos do teste


@skipUnless(connection.vendor == 'sqlite', 'Ajusta o contador de números internos do SQLite')
class NumeroInternoTests(test_rotas.BaseDuasLojas):
    @classmethod
    def setUpTestData(cls):
        """Cada tabela começa em 7xx000000, para o número ser reconhecido no meio da página."""
        modelos = [m for m in apps.get_models() if m.__module__.startswith('apps.') or m._meta.label == 'auth.User']
        with connection.cursor() as c:
            for i, modelo in enumerate(modelos):
                c.execute('DELETE FROM sqlite_sequence WHERE name = %s', [modelo._meta.db_table])
                c.execute('INSERT INTO sqlite_sequence (name, seq) VALUES (%s, %s)',
                          [modelo._meta.db_table, (700 + i) * 1_000_000])
        super().setUpTestData()
        a = cls.a
        HistoricoPreco.objects.create(produto=a['produto'], loja=a['loja'], preco_anterior=1, preco_novo=2,
                                      estoque_anterior=1, estoque_novo=2, usuario=a['ADMIN'].usuario, motivo='x')
        LogSincronizacao.objects.create(loja=a['loja'], conta_marketplace=a['conta'], sucesso=True)
        LogAuditoria.objects.create(loja=a['loja'], autor=a['ADMIN'].usuario, detalhes='x')

    def test_nenhuma_tela_mostra_o_numero_interno(self):
        self.assertRegex(str(self.a['produto'].pk), INTERNO)
        catalogo = {**test_rotas.SeparacaoEntreLojasTests.CATALOGO, **dict.fromkeys(test_rotas.SeparacaoEntreLojasTests.SO_DEV, 'loja')}
        abertas = set()
        for usuario in (self.dev, self.a['ADMIN'].usuario):
            entrar(self.client, usuario)
            for nome, caminho, tem_uuid in rotas():
                if nome in PUBLICAS or nome in ('schema', 'swagger-ui', 'redoc') or '/2fa/' in caminho:
                    continue
                if tem_uuid:
                    if nome not in catalogo:
                        continue
                    caminho = reverse(nome, kwargs=test_rotas.SeparacaoEntreLojasTests.kwargs(self, nome, self.a[catalogo[nome]]))
                for params in ({}, {'aba': 'webhooks'}) if nome == 'log_sincronizacao_list' else ({},):
                    r = self.client.get(caminho, params)
                    if r.status_code != 200:
                        continue
                    abertas.add(nome)
                    achados = [r.content.decode()[max(0, m.start() - 60):m.end() + 10]
                               for m in INTERNO.finditer(r.content.decode())]
                    with self.subTest(rota=nome, usuario=usuario.username):
                        self.assertEqual(achados, [])
        self.assertLessEqual({'produto_list', 'produto_detail', 'produto_update', 'anuncio_detail', 'anuncio_update',
                              'anuncio_create', 'usuario_update', 'simulador_promocional', 'pedido_list'}, abertas)

    def test_composicao_edita_e_exclui_pelo_uuid(self):
        a = self.a
        entrar(self.client, a['ADMIN'].usuario)
        url = reverse('anuncio_update', kwargs={'public_id': a['anuncio'].public_id})
        pagina = self.client.get(url).content.decode()
        self.assertIn(f'value="{a["conta"].public_id}" selected', pagina)
        self.assertIn(f'value="{a["produto"].public_id}" selected', pagina)
        dados = {'conta': a['conta'].public_id, 'item_id_externo': 'MLB11', 'titulo': 'x', 'preco_venda': '60',
                 'status': 'active', 'itens_composicao-TOTAL_FORMS': 1, 'itens_composicao-INITIAL_FORMS': 1,
                 'itens_composicao-0-produto': a['produto'].public_id, 'itens_composicao-0-quantidade': 3}
        for recusado in (a['item'].pk, self.b['item'].public_id, 'abc', ''):
            self.client.post(url, {**dados, 'itens_composicao-0-id': recusado})
            self.assertEqual(AnuncioComposicao.objects.get(pk=a['item'].pk).quantidade, 1, recusado)
            self.assertEqual(AnuncioComposicao.objects.get(pk=self.b['item'].pk).quantidade, 1, recusado)
        dados['itens_composicao-0-id'] = a['item'].public_id
        self.assertEqual(self.client.post(url, dados).status_code, 302)
        self.assertEqual(AnuncioComposicao.objects.get(pk=a['item'].pk).quantidade, 3)
        self.client.post(url, {**dados, 'itens_composicao-0-DELETE': 'on'})
        self.assertFalse(AnuncioComposicao.objects.filter(pk=a['item'].pk).exists())


class FiltroPorUUIDTests(test_rotas.BaseDuasLojas):
    LISTAS = {'produto_list': ('loja', 'categoria'), 'categoria_list': ('loja',), 'anuncio_list': ('loja', 'conta'),
              'pedido_list': ('loja',), 'canal_list': ('loja',), 'usuario_list': ('loja',)}

    def test_filtro_aceita_uuid_e_recusa_o_resto(self):
        entrar(self.client, self.dev)
        for rota, filtros in self.LISTAS.items():
            for filtro in filtros:
                chave = next(iter(self.client.get(reverse(rota)).context['object_list']))._meta.model
                with self.subTest(rota=rota, filtro=filtro):
                    def itens(valor):
                        r = self.client.get(reverse(rota), {filtro: valor})
                        self.assertEqual(r.status_code, 200)
                        return r, list(r.context['object_list'])
                    r, certos = itens(self.a[filtro].public_id)
                    self.assertTrue(certos)
                    self.assertContains(r, f'value="{self.a[filtro].public_id}" selected')
                    self.assertLess(len(certos), chave.objects.count())
                    for errado in (self.a[filtro].pk, 'abc', uuid.uuid4()):
                        self.assertEqual(itens(errado)[1], [])

    def test_valor_invalido_nao_derruba_nenhuma_tela(self):
        entrar(self.client, self.dev)
        for nome, caminho, tem_uuid in rotas():
            if tem_uuid or nome in PUBLICAS or 'x/' in caminho or '/2fa/' in caminho:
                continue
            for params in ({'loja': 'abc', 'conta': 'abc', 'categoria': '1'}, {'loja': '1', 'aba': 'webhooks'}):
                with self.subTest(rota=nome, params=params):
                    self.assertLess(self.client.get(caminho, params).status_code, 500)

    def test_formularios_recusam_o_numero_interno(self):
        a = self.a
        entrar(self.client, self.dev)
        url = reverse('produto_update', kwargs={'public_id': a['produto'].public_id})
        dados = {'loja': a['loja'].public_id, 'categoria': a['categoria'].public_id, 'sku': 'NOVO', 'nome': 'Novo',
                 'preco': '50', 'estoque': 5, 'status': 'ATIVO'}
        for campo in ('loja', 'categoria'):
            r = self.client.post(url, {**dados, campo: a[campo].pk})
            self.assertIn(campo, r.context['form'].errors)
        for rota in ('calcular_margem', 'simulador_promocional'):
            self.assertEqual(self.client.post(reverse(rota), {'produto_id': a['produto'].pk}).status_code, 400)
        self.assertEqual(self.client.post(url, dados).status_code, 302)
        a['produto'].refresh_from_db()
        self.assertEqual((a['produto'].sku, a['produto'].preco), ('NOVO', Decimal('50')))
