# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Suíte de testes automatizados de segurança, contraste WCAG 2.1, prevenção de CSS Injection e chaveamento de visibilidade pública (Doc ① §22.1 itens 13, 14, 17 e §11.1).
POR QUE FAZ: Garante que as proteções arquiteturais e contratos visuais do ecossistema Django funcionem sem regressões.
"""

import json
import random
import shutil
import subprocess

from apps.core.testes_apoio import entrar
from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User

from . import temas
from .models import ConfigTema, ConfigSite
from .utils_tema import EIXOS_MODELO, gerar_css_tema, validar_cor_hex
from apps.catalogo.models import Categoria, Produto
from apps.marketplaces.models import LogAuditoria
from apps.tenancy.models import Loja, PerfilUsuario, PapelUsuarioEnum


class TemaContrasteESegurancaTests(TestCase):
    """Validações de contraste WCAG 2.1 e blindagem contra injeção de CSS (Doc ① §22.1 item 13)."""

    def test_todos_os_modelos_e_paletas_passam_no_contraste(self):
        casos = [(m, None) for m in temas.MODELOS] + [(temas.LIVRE, v[1:]) for v in temas.PALETAS.values()]
        casos += [(temas.LIVRE, c) for c in (('#FFFFFF', '#FFFFFF'), ('#000000', '#000000'), ('#FFFF00', '#FFD400'), ('#F0FDF4', '#059669'))]
        for modelo, livres in casos:
            for tom in temas.TONS:
                with self.subTest(modelo=modelo, tom=tom, livres=livres):
                    self.assertEqual(temas.reprovados(modelo, tom, livres), [])

    def test_previa_do_navegador_calcula_as_mesmas_cores_do_servidor(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('node não instalado')
        sorteio = random.Random(7)
        livres = [v[1:] for v in temas.PALETAS.values()] + [('#FFFFFF', '#000000'), ('#FF0000', '#FFD400'), ('#808080', '#808080')]
        livres += [tuple(f'#{sorteio.randrange(1 << 24):06X}' for _ in range(2)) for _ in range(40)]
        casos = [[tom, *par] for par in livres for tom in temas.TONS]
        codigo = ("const T=require(process.argv[1]);const c=JSON.parse(require('fs').readFileSync(0));"
                  "console.log(JSON.stringify(c.map(x=>T.cores(...x))))")
        js = str(settings.BASE_DIR / 'static/js/tema-calculo.js')
        saida = subprocess.run([node, '-e', codigo, js], input=json.dumps(casos), capture_output=True, text=True, check=True, timeout=60)
        for (tom, f, d), do_navegador in zip(casos, json.loads(saida.stdout), strict=True):
            self.assertEqual(do_navegador, temas.cores(temas.LIVRE, tom, (f, d)), (tom, f, d))

    def test_rejeicao_estrita_de_css_injection(self):
        """Valores que tentam injetar regras CSS arbitrárias devem ser sumariamente rejeitados."""
        payloads_maliciosos = [
            "#FFF; background: url('https://evil.com/leak');",
            "red; } body { display: none; } /*",
            "#123456; color: red;",
            "<script>alert(1)</script>",
            "#GGGGGG",
            "rgb(0,0,0)",
            "transparent",
        ]

        for payload in payloads_maliciosos:
            with self.subTest(payload=payload):
                with self.assertRaises(ValidationError):
                    validar_cor_hex(payload, "cor_teste")

    def test_endpoint_tema_css_retorna_200_e_content_type_correto(self):
        """A rota /tema.css deve ser pública, retornar 200, text/css e headers de cache (Doc ① §22.1 item 14)."""
        response = self.client.get(reverse('site:tema_css'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('text/css'))
        self.assertIn('max-age=31536000', response.get('Cache-Control', ''))
        self.assertIn('--tema-fundo:', response.content.decode('utf-8'))

    def test_context_processor_tema_resiliente(self):
        """O context processor deve fornecer tema padrão sem levantar exceção sob qualquer condição."""
        from .context_processors import tema
        request = self.client.get('/').wsgi_request
        ctx = tema(request)

        self.assertIn('tema', ctx)
        self.assertIn('tema_versao', ctx)
        self.assertIn('shell_template', ctx)
        self.assertIn('menu_grupos', ctx)
        self.assertEqual(ctx['shell_template'], 'layouts/shell/topo.html')


class VisibilidadePublicaTests(TestCase):
    """Testes de chaveamento de rota raiz e política anti-enumeração de rotas (Doc ① §11.1, §17.2 e §22.1 item 17)."""

    def setUp(self):
        self.client = Client()
        self.loja = Loja.objects.create(
            nome="Loja Matriz Teste",
            slug="loja-matriz-teste",
            cnpj="11.222.333/0001-44"
        )
        self.user = User.objects.create_user(
            username="operador_teste",
            password="Password123!"
        )
        self.perfil = PerfilUsuario.objects.create(
            usuario=self.user,
            loja=self.loja,
            papel=PapelUsuarioEnum.USUARIO
        )

    def test_visibilidade_ativa_serve_landing_page_para_anonimo(self):
        """Com visibilidade ativa, anônimo que acessa '/' recebe a Landing Page com status 200."""
        ConfigSite.objects.update_or_create(
            loja=None,
            defaults={'visibilidade_publica': True}
        )
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Fonte Única da Verdade")
        self.assertContains(response, reverse('login'))

    def test_visibilidade_desativada_serve_login_para_anonimo(self):
        """Com visibilidade desativada, anônimo que acessa '/' recebe a tela de login."""
        ConfigSite.objects.update_or_create(
            loja=None,
            defaults={'visibilidade_publica': False}
        )
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Acesso ao Sistema")
        self.assertContains(response, 'name="username"')
        self.assertContains(response, 'name="password"')

    def test_pagina_publica_controlavel_retorna_404_quando_desativada(self):
        """Quando a visibilidade estiver desativada, /apresentacao/ responde HTTP 404 estrito (anti-enumeração §17.2)."""
        ConfigSite.objects.update_or_create(
            loja=None,
            defaults={'visibilidade_publica': False}
        )
        response = self.client.get(reverse('site:landing'))
        self.assertEqual(response.status_code, 404)

    def test_usuario_autenticado_no_raiz_acessa_area_logada(self):
        """Usuário autenticado que acessa '/' vai diretamente para o Dashboard (área logada)."""
        entrar(self.client, username="operador_teste", password="Password123!")
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        # Deve exibir a navegação interna e a tela de visão geral/dashboard
        self.assertContains(response, "Visão geral")


class NavbarOperacionalTests(TestCase):
    """Testa se a barra de navegação completa e todos os módulos operacionais são renderizados no shell."""

    def setUp(self):
        self.client = Client()
        self.loja = Loja.objects.create(
            nome="Loja Teste Hub",
            slug="loja-teste-hub",
            cnpj="99.888.777/0001-66"
        )
        self.dev_user = User.objects.create_superuser(
            username="dev_admin",
            password="DevPassword123!",
            email="dev@hub.local"
        )
        self.perfil_dev = PerfilUsuario.objects.create(
            usuario=self.dev_user,
            loja=self.loja,
            papel=PapelUsuarioEnum.DEV
        )

    def test_navbar_completa_com_todos_modulos_para_usuario_logado(self):
        """A navbar deve exibir Catálogo, Marketplaces, Pedidos, Financeiro, Lojas, Simulador, Logs, Usuários e Tema."""
        entrar(self.client, username="dev_admin", password="DevPassword123!")
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

        # Módulos operacionais obrigatórios
        self.assertContains(response, 'Hub Marketplaces')
        self.assertContains(response, 'Início')
        self.assertContains(response, 'Lojas')
        self.assertContains(response, 'Catálogo')
        self.assertContains(response, 'Categorias')
        self.assertContains(response, 'Produtos')
        self.assertContains(response, 'Marketplaces')
        self.assertContains(response, 'Canais / Contas')
        self.assertContains(response, 'Anúncios')
        self.assertContains(response, 'Pedidos')
        self.assertContains(response, 'Simulador')
        self.assertContains(response, 'Logs')
        self.assertContains(response, 'Usuários')
        self.assertContains(response, 'Testes')

        # Controles de tema e ambiente
        self.assertContains(response, 'Tema')
        self.assertContains(response, 'Mockar dados')
        self.assertContains(response, 'Superusuário')
        self.assertContains(response, 'dev_admin')
        self.assertContains(response, 'Sair do Sistema')

    def test_arquivos_estaticos_admin_e_hub_respondem_200(self):
        """Verifica se os arquivos estáticos nativos do Django Admin e do Hub retornam 200."""
        entrar(self.client, username="dev_admin", password="DevPassword123!")
        resp_admin_css = self.client.get('/static/admin/css/base.css')
        self.assertEqual(resp_admin_css.status_code, 200)

        resp_base_css = self.client.get('/static/css/base.css')
        self.assertEqual(resp_base_css.status_code, 200)

        resp_app_js = self.client.get('/static/js/app.js')
        self.assertEqual(resp_app_js.status_code, 200)


class AparenciaTests(TestCase):
    """Tela de escolha do tema (Doc ① §11.12) e preferência de cada pessoa."""

    def setUp(self):
        self.url = reverse('site:aparencia')
        self.a = Loja.objects.create(nome='Loja A', slug='a', cnpj='11.111.111/0001-11')
        self.b = Loja.objects.create(nome='Loja B', slug='b', cnpj='22.222.222/0001-22')
        self.admin = self._pessoa('admin_a', 'ADMIN', self.a)
        entrar(self.client, self.admin)

    @staticmethod
    def _pessoa(nome, papel, loja):
        u = User.objects.create_user(nome, password='x')
        PerfilUsuario.objects.create(usuario=u, papel=papel, loja=loja)
        return u

    def css(self):
        return self.client.get(reverse('site:tema_css')).content.decode()

    def test_padrao_do_projeto_e_o_azul_no_escuro(self):
        tema = ConfigTema.get_tema_ativo(self.a)
        self.assertEqual((tema.modelo, tema.tom, tema.cor_fundos, tema.cor_destaques), ('T10', 'escuro', '#5E7FBF', '#2F7BFF'))
        self.assertIn('--tema-destaque: #3D84FF;', self.css())

    def test_tela_mostra_todos_os_temas_e_tons_e_o_menu_so_leva_a_ela(self):
        r = self.client.get(self.url)
        dados = r.context['dados']
        self.assertEqual((len(dados['prontos']), len(dados['tons']), len(dados['paletas'])), (9, 6, len(temas.PALETAS)))
        for trecho in ('Aplicar', 'Cancelar', 'Restaurar padrão', 'ap-personalizar', 'ap-previa', 'js/tema-calculo.js'):
            self.assertContains(r, trecho)
        self.assertNotContains(r, 'modalTemaPersonalizado')

    def test_aplicar_modelo_pronto_grava_eixos_audita_e_muda_o_css(self):
        versao = ConfigTema.get_tema_ativo(self.a).calcular_versao()
        self.assertRedirects(self.client.post(self.url, {'modelo': 'T01', 'tom': 'tom3'}), self.url)
        tema = ConfigTema.objects.get(loja=self.a)
        self.assertEqual((tema.modelo, tema.tom, tema.icones), ('T01', 'tom3', EIXOS_MODELO['T01'][-1]))
        self.assertNotEqual(tema.versao, versao)
        self.assertIn(f"--tema-fundo: {temas.cores('T01', 'tom3')['fundo']};", self.css())
        log = LogAuditoria.objects.filter(evento='TEMA_ALTERADO').get()
        self.assertIn('T10 Outro, Escuro', log.detalhes)
        self.assertIn('T01 Profissional, Tom 3', log.detalhes)

    def test_t10_guarda_as_cores_mesmo_passando_por_um_tema_pronto(self):
        self.client.post(self.url, {'modelo': 'T10', 'tom': 'claro', 'cor_fundos': '#fffbeb', 'cor_destaques': '#D97706'})
        self.client.post(self.url, {'modelo': 'T08', 'tom': 'escuro', 'cor_fundos': '#000000', 'cor_destaques': '#000000'})
        tema = ConfigTema.objects.get(loja=self.a)
        self.assertEqual((tema.modelo, tema.cor_fundos, tema.cor_destaques), ('T08', '#FFFBEB', '#D97706'))

    def test_restaurar_volta_ao_padrao_do_projeto(self):
        self.client.post(self.url, {'modelo': 'T10', 'tom': 'claro', 'cor_fundos': '#F0FDF4', 'cor_destaques': '#059669'})
        self.client.post(self.url, {'acao': 'restaurar'})
        self.assertEqual(ConfigTema.objects.get(loja=self.a).calcular_versao(), ConfigTema().calcular_versao())

    def test_valor_invalido_e_recusado_sem_gravar(self):
        for dados in ({'modelo': 'T99', 'tom': 'claro'}, {'modelo': 'T01', 'tom': 'x'}, {'modelo': 'T10', 'tom': 'claro'},
                      {'modelo': 'T10', 'tom': 'claro', 'cor_fundos': 'red;}', 'cor_destaques': '#2F7BFF'}, {}):
            with self.subTest(dados=dados):
                self.assertEqual(self.client.post(self.url, dados).status_code, 400)
        self.assertFalse(ConfigTema.objects.exists())

    def test_uma_loja_nunca_herda_nem_muda_o_tema_de_outra(self):
        self.client.post(self.url, {'modelo': 'T04', 'tom': 'claro'})
        self.assertEqual(ConfigTema.get_tema_ativo(self.b).modelo, 'T10')
        self.assertEqual(ConfigTema.get_tema_ativo(None).modelo, 'T10')
        entrar(self.client, self._pessoa('admin_b', 'ADMIN', self.b))
        self.client.post(self.url, {'modelo': 'T07', 'tom': 'claro'})
        self.assertEqual([ConfigTema.objects.get(loja=x).modelo for x in (self.a, self.b)], ['T04', 'T07'])
        sem_loja = self._pessoa('admin_sem_loja', 'ADMIN', None)
        entrar(self.client, sem_loja)
        self.assertEqual(self.client.post(self.url, {'modelo': 'T04', 'tom': 'claro'}).status_code, 403)
        self.assertFalse(ConfigTema.objects.filter(loja=None).exists())
        entrar(self.client, self._pessoa('dev', 'DEV', None))                   # DEV sem loja cuida do tema geral
        self.client.post(self.url, {'modelo': 'T02', 'tom': 'claro'})
        self.assertEqual(ConfigTema.objects.get(loja=None).modelo, 'T02')
        self.assertEqual(ConfigTema.objects.get(loja=self.a).modelo, 'T04')

    def test_avisos_do_topo_sao_so_da_propria_loja(self):
        for loja in (self.a, self.b):
            categoria = Categoria.objects.create(loja=loja, nome='Geral', slug='geral')
            Produto.objects.create(loja=loja, categoria=categoria, sku=f'SKU-{loja.slug}', nome=f'Produto da {loja.nome}', preco=10)
        entrar(self.client, self._pessoa('admin_b', 'ADMIN', self.b))
        r = self.client.get('/')
        avisos = str(r.context['notificacoes_sistema'])
        self.assertIn('Loja B', avisos)
        self.assertNotIn('Loja A', avisos)
        entrar(self.client, self._pessoa('admin_sem_loja', 'ADMIN', None))
        self.assertEqual(self.client.get(self.url).context['notificacoes_sistema'], [])

    def test_dev_sem_loja_ve_os_avisos_de_todas_com_o_nome(self):
        for loja in (self.a, self.b):
            categoria = Categoria.objects.create(loja=loja, nome='Geral', slug='geral')
            Produto.objects.create(loja=loja, categoria=categoria, sku='SKU-1', nome='Produto', preco=10, virtual_devido=2, virtual_ativo=True)
            loja.modulos.update_or_create(modulo='estoque_virtual', defaults={'ativo': True})
        entrar(self.client, self._pessoa('dev_geral', 'DEV', None))
        titulos = [n['titulo'] for n in self.client.get('/').context['notificacoes_sistema'] if 'virtual negativo' in n['titulo']]
        self.assertEqual(titulos, [f'{loja.nome}: 1 SKU(s) com estoque virtual negativo' for loja in (self.a, self.b)])
        entrar(self.client, self._pessoa('admin_a2', 'ADMIN', self.a))          # quem tem loja vê só a sua, sem o prefixo
        titulos = [n['titulo'] for n in self.client.get('/').context['notificacoes_sistema'] if 'virtual negativo' in n['titulo']]
        self.assertEqual(titulos, ['1 SKU(s) com estoque virtual negativo'])

    def test_claro_e_escuro_valem_so_para_a_pessoa(self):
        url = reverse('site:iluminacao')
        r = self.client.post(url, {'iluminacao': 'light'})
        self.assertEqual((r.status_code, r.cookies['hub_iluminacao'].value), (200, 'light'))
        self.assertContains(self.client.get('/'), 'data-tom="claro"')
        self.assertFalse(ConfigTema.objects.exists())
        self.assertEqual(self.client.post(url, {'iluminacao': 'x'}).status_code, 400)
        self.client.post(url, {'iluminacao': 'loja'})
        self.assertContains(self.client.get('/'), 'data-tom=""')
        self.client.post(url, {'iluminacao': 'light'})
        self.client.post(self.url, {'modelo': 'T01', 'tom': 'escuro'})          # aplicar mostra o tom aplicado
        self.assertContains(self.client.get('/'), 'data-tom=""')

    def test_css_traz_o_tom_da_loja_e_as_duas_preferencias(self):
        css = gerar_css_tema('T01', 'tom3')
        for seletor, tom in ((':root {', 'tom3'), (':root[data-tom="claro"] {', 'claro'), (':root[data-tom="escuro"] {', 'escuro')):
            self.assertIn(f"--tema-fundo: {temas.cores('T01', tom)['fundo']};", css.split(seletor)[1].split('}')[0])


class MigracaoDosTemasTests(TransactionTestCase):
    """T01 e T05 trocaram de lugar: cada loja precisa continuar com o tema que tinha."""

    def test_cada_loja_mantem_o_tema_escolhido(self):
        antes, depois = [('site', '0001_initial')], [('site', '0002_tema_quatro_cores')]
        ex = MigrationExecutor(connection)
        ex.migrate(antes)
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(depois))
        Antigo = ex.loader.project_state(antes).apps.get_model('site', 'ConfigTema')
        ids = {m: Antigo.objects.create(modelo=m, cor_fundos='#F0FDF4', cor_destaques='#059669').pk for m in ('T01', 'T05', 'T08', 'T10')}
        ex = MigrationExecutor(connection)
        ex.migrate(depois)
        Novo = ex.loader.project_state(depois).apps.get_model('site', 'ConfigTema')
        novos = {m: Novo.objects.get(pk=pk) for m, pk in ids.items()}
        self.assertEqual({m: n.modelo for m, n in novos.items()}, {'T01': 'T05', 'T05': 'T01', 'T08': 'T08', 'T10': 'T10'})
        self.assertEqual({n.tom for n in novos.values()}, {'escuro'})
        self.assertEqual((novos['T10'].cor_destaques, novos['T08'].cor_destaques), ('#059669', '#2F7BFF'))
