# Os códigos foram gerados com auxilio de I.A.
"""Paridade da validação entre a tela e o servidor (Doc ① §15.2, §15.3 e §15.8)."""
import importlib
import inspect
import pkgutil
import re
from decimal import Decimal
from html import escape
from html.parser import HTMLParser
from pathlib import Path

from django import forms
from django.conf import settings
from django.db import transaction
from django.test import SimpleTestCase
from django.urls import reverse

import apps
from apps.accounts.forms import RecuperarSenhaForm, RedefinirPeloLinkForm, TrocarSenhaForm
from apps.anuncios.models import Anuncio
from apps.catalogo.models import Categoria, Produto
from apps.core import test_rotas                                  # o módulo, para não repetir os testes dele aqui
from apps.core.testes_apoio import entrar
from apps.core.validacao import EntradaMixin, normalizar_texto
from apps.financeiro.models import ParametroCanalMarketplace
from apps.tenancy.models import Loja, PerfilUsuario

ENTRE_CAMPOS = {'data-exigido-se', 'data-dispensado-se', 'data-nao-maior-que'}


class _Campos(HTMLParser):
    def __init__(self, pagina):
        super().__init__()
        self.attrs = {}
        self.feed(pagina)

    def handle_starttag(self, tag, attrs):
        dados = dict(attrs)
        if tag in ('input', 'select', 'textarea') and dados.get('name'):
            self.attrs.setdefault(dados['name'], dados)


class ParidadeTests(test_rotas.BaseDuasLojas):
    """Usa os limites escritos na página: além deles o servidor recusa, e até eles o servidor aceita."""

    # rota: (objeto da loja A, valores para completar o formulário)
    PAGINAS = {
        'produto_create': (None, {'sku': 'N1', 'nome': 'Novo', 'estoque': 1, 'status': 'RASCUNHO'}),
        'produto_update': ('produto', {}),
        'produto_baixa_avaria': ('produto', {'quantidade': 1, 'justificativa': 'x'}),
        'produto_ajuste_estoque': ('produto', {'novo_estoque': 1, 'justificativa': 'x'}),
        'categoria_create': (None, {'nome': 'Nova'}),
        'categoria_update': ('categoria', {}),
        'anuncio_marketplace_publicar': ('produto', {}),
        'anuncio_update': ('anuncio', {'itens_composicao-TOTAL_FORMS': 0, 'itens_composicao-INITIAL_FORMS': 0}),
        'loja_create': (None, {'nome': 'Nova', 'cnpj': '33.111.111/0001-11'}),
        'loja_update_uuid': ('loja', {}),
        'usuario_create': (None, {'username': 'novo', 'papel': 'USUARIO'}),
        'usuario_update': ('USUARIO', {}),
        'taxas_loja_update': ('taxas', {}),
        'parametro_canal_create': (None, {'marketplace': 'shopee'}),
        'parametro_canal_update': ('parametro', {}),
        'configuracao_taxas': (None, {}),
        'conta_marketplace_create': (None, {'canal': 'shopee', 'apelido_conta': 'Nova', 'tipo_aplicacao': 'GLOBAL'}),
        'conta_marketplace_update': ('conta', {}),
        'accounts:politica_acesso': (None, {}),
    }
    SEM_ENVIO_VALIDO = {'anuncio_marketplace_publicar'}           # o envio válido chamaria o marketplace

    def _violacoes(self, campo, attrs):
        if isinstance(campo.widget, forms.NumberInput):
            passo = Decimal(1).scaleb(-(getattr(campo, 'decimal_places', None) or 0))
            yield Decimal(attrs['min']) - passo
            yield Decimal(attrs['max']) + passo
            yield 'abc'
        elif 'maxlength' in attrs:
            yield 'x' * (int(attrs['maxlength']) + 1)
        if attrs.get('type') in ('email', 'url') or 'pattern' in attrs:
            yield 'com espaço'

    def test_tela_e_servidor_tem_as_mesmas_regras(self):
        entrar(self.client, self.dev)
        for rota, (chave, completar) in self.PAGINAS.items():
            alvo = self.a[chave] if chave else None
            url = reverse(rota, kwargs={'public_id': alvo.public_id} if alvo else None)
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, rota)
            form, html = r.context['form'], _Campos(r.content.decode()).attrs
            base = {}
            for b in form:
                valor = b.field.prepare_value(b.value())
                if valor not in (None, False):
                    base[b.html_name] = 'on' if valor is True else valor
            for nome, valor in (('loja', self.a['loja']), ('categoria', self.a['categoria']), ('conta_marketplace', self.a['conta'])):
                if nome in form.fields:
                    base[nome] = valor.public_id
            base |= completar

            def recusado(nome, valor, rota=rota, url=url, base=base):
                antes = self.retrato(self.a), Produto.objects.count(), Loja.objects.count(), PerfilUsuario.objects.count()
                r = self.client.post(url, {**base, nome: valor})
                self.assertIn(r.status_code, (200, 400))
                erros = r.context['form'].errors
                self.assertIn(nome, erros)
                self.assertIn(escape(erros[nome][0]), r.content.decode(), 'erro não aparece na tela')
                self.assertEqual(antes, (self.retrato(self.a), Produto.objects.count(), Loja.objects.count(),
                                         PerfilUsuario.objects.count()))

            for b in form:
                campo, attrs = b.field, html.get(b.html_name)
                if campo.widget.is_hidden or campo.disabled or isinstance(campo.widget, (forms.CheckboxInput, forms.RadioSelect)):
                    continue
                with self.subTest(rota=rota, campo=b.name):
                    self.assertIsNotNone(attrs, 'campo fora da página')
                    if isinstance(campo.widget, forms.NumberInput):
                        self.assertLessEqual({'min', 'max'}, attrs.keys())
                    elif not isinstance(campo.widget, forms.Select):
                        self.assertIn('maxlength', attrs)
                    if 'readonly' in attrs:
                        continue
                    for invalido in self._violacoes(campo, attrs):
                        with self.subTest(valor=str(invalido)[:20]):
                            recusado(b.name, invalido)
                    if 'required' in attrs:
                        recusado(b.name, '')
                    elif campo.required:
                        self.assertFalse(campo.widget.use_required_attribute(b.initial), 'obrigatório só no servidor')
                    if isinstance(campo.widget, forms.NumberInput) and rota not in self.SEM_ENVIO_VALIDO and not ENTRE_CAMPOS & attrs.keys():
                        for limite in (attrs['min'], attrs['max']):
                            with transaction.atomic():
                                r = self.client.post(url, {**base, b.name: limite})
                                if r.status_code == 200:
                                    self.assertNotIn(b.name, r.context['form'].errors, f'a tela aceita {limite} e o servidor não')
                                transaction.set_rollback(True)

    def test_taxas_por_canal_recusam_valor_invalido_e_nao_gravam_nada(self):
        entrar(self.client, self.a['ADMIN'].usuario)
        url = reverse('configuracao_taxas')
        campos = _Campos(self.client.get(url).content.decode()).attrs
        nome = 'canal_mercadolivre_classico_comissao'
        self.assertEqual((campos[nome]['min'], campos[nome]['max'], campos[nome].get('required', 'x')), ('0', '1', None))
        dados = {'aliquota_imposto': '0.09', 'custo_embalagem_padrao': '1', 'margem_minima_seguranca': '0.1', 'custos_fixos_mensais': '1'}
        for c in ('comissao', 'frete_piso', 'frete_acima', 'taxa_fixa'):
            dados[f'canal_mercadolivre_classico_{c}'] = '0.5'
        antes = self.retrato(self.a)
        for invalido in ('abc', '-1', '1.5', 'NaN', 'Infinity', ''):
            with self.subTest(valor=invalido):
                r = self.client.post(url, {**dados, nome: invalido})
                self.assertEqual(r.status_code, 200)
                self.assertContains(r, 'is-invalid')
                self.assertEqual(antes, self.retrato(self.a))
        self.assertRedirects(self.client.post(url, dados), url)
        self.assertEqual(ParametroCanalMarketplace.objects.get(
            loja=self.a['loja'], marketplace='mercadolivre_classico').comissao_padrao, Decimal('0.5'))

    def test_regras_entre_campos(self):
        senha = TrocarSenhaForm(self.dev)
        self.assertIn('minlength="10"', str(senha['new_password1']))
        self.assertIn('data-diferente-de="old_password"', str(senha['new_password1']))
        for form in (senha, RedefinirPeloLinkForm(self.dev)):
            self.assertIn('data-igual-a="new_password1"', str(form['new_password2']))
            self.assertIn('maxlength="128"', str(form['new_password1']))
        self.assertIn('maxlength="254"', str(RecuperarSenhaForm()['email']))
        entrar(self.client, self.dev)
        pagina = self.client.get(reverse('usuario_create')).content.decode()
        self.assertEqual(_Campos(pagina).attrs['loja']['data-dispensado-se'], 'papel=DEV')
        r = self.client.post(reverse('usuario_create'), {'username': 'novo', 'papel': 'USUARIO'})
        self.assertIn('loja', r.context['form'].errors)
        url = reverse('conta_marketplace_create')
        self.assertEqual(_Campos(self.client.get(url).content.decode()).attrs['app_secret']['data-exigido-se'], 'tipo_aplicacao=INDIVIDUAL')

    def test_texto_gravado_ja_normalizado(self):
        entrar(self.client, self.dev)
        sujo = '  Cafe\u0301\u200b  da\x07   Manha\u0303  '
        self.client.post(reverse('categoria_create'), {'loja': self.a['loja'].public_id, 'nome': sujo, 'ativo': 'on',
                                                       'descricao': 'linha 1\r\nlinha\u200b 2 '})
        nova = Categoria.objects.get(nome='Café da Manhã')
        self.assertEqual((nova.slug, nova.descricao), ('cafe-da-manha', 'linha 1\r\nlinha 2'))
        a = self.a['anuncio']
        self.client.post(reverse('anuncio_update', kwargs={'public_id': a.public_id}), {
            'conta': self.a['conta'].public_id, 'item_id_externo': ' MLB9 ', 'titulo': 'a \t b', 'preco_venda': '60', 'status': 'active',
            'itens_composicao-TOTAL_FORMS': 0, 'itens_composicao-INITIAL_FORMS': 0})
        a = Anuncio.objects.get(pk=a.pk)
        self.assertEqual((a.item_id_externo, a.titulo), ('MLB9', 'a b'))


class RegrasDosFormulariosTests(SimpleTestCase):
    def test_todo_formulario_usa_o_mixin(self):
        achados = 0
        for m in pkgutil.walk_packages(apps.__path__, 'apps.'):
            if '.test' in m.name or '.migrations' in m.name or '.management' in m.name:
                continue
            for nome, classe in inspect.getmembers(importlib.import_module(m.name), inspect.isclass):
                if issubclass(classe, forms.BaseForm) and classe.__module__ == m.name:
                    achados += 1
                    self.assertTrue(issubclass(classe, EntradaMixin), f'{m.name}.{nome} sem EntradaMixin')
        self.assertGreater(achados, 20)

    def test_campo_escrito_no_template_tem_limite(self):
        pasta = Path(settings.BASE_DIR, 'templates')
        for arquivo in pasta.rglob('*.html'):
            texto = re.sub(r'{%.*?%}|{{.*?}}', '', arquivo.read_text(encoding='utf-8'), flags=re.S)
            self.assertNotRegex(texto, r'<form\b[^>]*\bnovalidate', arquivo.name)
            for campo in re.findall(r'<(?:input|textarea)\b[^>]*>', texto):
                if 'name=' not in campo or 'readonly' in campo:
                    continue
                tipo = (re.search(r'type="(\w+)"', campo) or [0, 'text'])[1]
                with self.subTest(arquivo=str(arquivo.relative_to(pasta)), campo=campo[:80]):
                    if tipo in ('text', 'search', 'email', 'password', 'tel', 'url'):
                        self.assertIn('maxlength=', campo)
                    elif tipo == 'number':
                        self.assertRegex(campo, r'(?s)min=.*max=|max=.*min=')

    def test_normalizar_texto(self):
        self.assertEqual(normalizar_texto(' a\u200b\n b\x00 '), 'a b')
        self.assertEqual(normalizar_texto('a\n  b\x07', varias_linhas=True), 'a\n  b')
