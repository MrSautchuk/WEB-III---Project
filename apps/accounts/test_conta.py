# Os códigos foram gerados com auxilio de I.A.
"""Senhas, 2FA, troca obrigatória, expiração e recuperação (agent_instructions_django.md, testes 21 a 26 e 37)."""
import base64
import re
import time
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.hashers import check_password, identify_hasher, make_password
from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.db import IntegrityError, connection, transaction
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts import mfa, totp
from apps.accounts.models import ContaSeguranca, PoliticaAcesso
from apps.accounts.servicos import conta_de, marcar_senha_de_terceiro
from apps.core.testes_apoio import entrar
from apps.marketplaces.models import LogAuditoria
from apps.tenancy.models import Loja, PerfilUsuario

SENHA = 'Cavalo-Bateria-77'
ARGON = ['apps.accounts.hashers.Argon2PepperPasswordHasher', 'django.contrib.auth.hashers.PBKDF2PasswordHasher']


def texto_do_banco() -> str:
    partes = []
    with connection.cursor() as cursor:
        for tabela in connection.introspection.table_names():
            cursor.execute(f'SELECT * FROM {connection.ops.quote_name(tabela)}')
            partes += [str(v) for linha in cursor.fetchall() for v in linha if v is not None]
    return '\n'.join(partes).lower()


class TotpTests(SimpleTestCase):
    def test_vetores_rfc_6238(self):
        segredo = base64.b32encode(b'12345678901234567890').decode()
        for instante, esperado in ((59, '94287082'), (1111111109, '07081804'), (1234567890, '89005924'),
                                   (20000000000, '65353130')):
            self.assertEqual(totp.codigo(segredo, instante // 30, digitos=8), esperado)

    def test_tolerancia_de_um_passo(self):
        segredo = totp.novo_segredo()
        self.assertEqual(totp.verificar(segredo, totp.codigo(segredo, 99), agora=100 * 30), 99)
        self.assertIsNone(totp.verificar(segredo, totp.codigo(segredo, 97), agora=100 * 30))
        self.assertIsNone(totp.verificar(segredo, 'abc123', agora=100 * 30))


@override_settings(PASSWORD_HASHERS=ARGON)
class PepperTests(TestCase):
    def test_pepper_salt_e_troca_de_versao(self):
        gravado = make_password(SENHA)
        self.assertTrue(gravado.startswith('argon2_pepper$v1$argon2id$'))
        self.assertLessEqual(len(gravado), 128)
        self.assertNotEqual(gravado, make_password(SENHA))
        self.assertTrue(check_password(SENHA, gravado))
        with override_settings(PASSWORD_PEPPERS={'v1': 'x' * 40}):
            self.assertFalse(check_password(SENHA, gravado))
        with override_settings(PASSWORD_PEPPERS={'v1': 'pepper-usado-somente-nos-testes-automatizados', 'v2': 'y' * 40},
                               PEPPER_VERSAO='v2'):
            self.assertTrue(check_password(SENHA, gravado))
            self.assertTrue(identify_hasher(gravado).must_update(gravado))

    def test_senha_antiga_e_atualizada_no_login(self):
        u = User.objects.create(username='antigo', password=make_password(SENHA, hasher='pbkdf2_sha256'))
        self.client.post(reverse('login'), {'username': 'antigo', 'password': SENHA})
        u.refresh_from_db()
        self.assertTrue(u.password.startswith('argon2_pepper$'))

    @override_settings(PASSWORD_PEPPERS={})
    def test_pepper_fora_do_ar_responde_503(self):
        User.objects.create(username='u', password='argon2_pepper$v1$argon2id$v=19$m=8,t=1,p=1$YWFhYWFhYWE$YWFhYQ')
        self.assertEqual(self.client.post(reverse('login'), {'username': 'u', 'password': SENHA}).status_code, 503)


class ContaBase(TestCase):
    def setUp(self):
        cache.clear()
        self.loja = Loja.objects.create(nome='Loja A', slug='loja-a', cnpj='11111111000111')
        self.outra = Loja.objects.create(nome='Loja B', slug='loja-b', cnpj='22222222000122')
        self.dev = self._pessoa('dev', 'DEV', None)
        self.admin = self._pessoa('admin', 'ADMIN', self.loja)
        self.pessoa = self._pessoa('pessoa', 'USUARIO', self.loja)
        self.alheio = self._pessoa('alheio', 'USUARIO', self.outra)

    def _pessoa(self, nome, papel, loja):
        u = User.objects.create_user(nome, f'{nome}@teste.local', SENHA)
        PerfilUsuario.objects.create(usuario=u, papel=papel, loja=loja)
        return u

    def _login(self, nome='pessoa', senha=SENHA, **extra):
        return self.client.post(reverse('login'), {'username': nome, 'password': senha, **extra})

    def _cadastrar_2fa(self):
        """Percorre as telas reais. Devolve o segredo e os códigos exibidos."""
        pagina = self.client.get(reverse('accounts:mfa_cadastrar'))
        segredo = pagina.context['chave'].replace(' ', '')
        codigo = totp.codigo(segredo, int(time.time()) // 30)
        r = self.client.post(reverse('accounts:mfa_cadastrar'), {'codigo': codigo})
        self.assertRedirects(r, reverse('accounts:mfa_codigos'), fetch_redirect_response=False)
        return segredo, self.client.get(reverse('accounts:mfa_codigos')).context['codigos']

    def _alvo(self, usuario):
        return reverse('usuario_password_reset', kwargs={'public_id': usuario.perfil.public_id})


class FluxoLoginTests(ContaBase):
    def test_ordem_2fa_troca_e_home(self):
        marcar_senha_de_terceiro(self.pessoa)
        self._login()
        for rota in ('home', 'produto_list', 'accounts:senha_trocar', 'accounts:seguranca'):
            self.assertRedirects(self.client.get(reverse(rota)), reverse('accounts:mfa_cadastrar'),
                                 fetch_redirect_response=False)
        self._cadastrar_2fa()
        self.assertRedirects(self.client.get(reverse('home')), reverse('accounts:senha_trocar'),
                             fetch_redirect_response=False)
        trocar = reverse('accounts:senha_trocar')
        dados = {'old_password': SENHA, 'new_password1': SENHA, 'new_password2': SENHA}
        self.assertEqual(self.client.post(trocar, dados).status_code, 400)
        nova = 'Outra-Senha-Boa-88'
        r = self.client.post(trocar, {**dados, 'new_password1': nova, 'new_password2': nova})
        self.assertRedirects(r, reverse('home'), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)
        self.assertFalse(ContaSeguranca.objects.get(usuario=self.pessoa).deve_trocar_senha)

    def test_admin_e_api_tambem_esperam_a_2fa(self):
        User.objects.filter(pk=self.dev.pk).update(is_staff=True, is_superuser=True)
        self.client.post('/admin/login/', {'username': 'dev', 'password': SENHA})
        self.assertRedirects(self.client.get('/admin/'), reverse('accounts:mfa_cadastrar'), fetch_redirect_response=False)
        r = self.client.get('/api/schema/')
        self.assertEqual((r.status_code, r.json()['erro']), (403, 'etapa_pendente'))

    def test_senha_temporaria_vencida(self):
        marcar_senha_de_terceiro(self.pessoa)
        ContaSeguranca.objects.filter(usuario=self.pessoa).update(
            senha_temporaria_expira_em=timezone.now() - timedelta(minutes=1))
        self.assertContains(self._login(), 'temporária venceu')
        self.assertNotContains(self._login(senha='errada'), 'temporária venceu')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_lembrar_me(self):
        self._login()
        self.assertTrue(self.client.session.get_expire_at_browser_close())
        self.client.post(reverse('logout'))         # com etapa pendente, a tela de login desvia para a 2FA
        self._login(remember_me='on')
        self.assertFalse(self.client.session.get_expire_at_browser_close())


class DoisFatoresTests(ContaBase):
    def test_codigo_nao_se_repete_e_recuperacao_vale_uma_vez(self):
        self._login()
        segredo, codigos = self._cadastrar_2fa()
        verificar = reverse('accounts:mfa_verificar')
        usado = totp.codigo(segredo, ContaSeguranca.objects.get(usuario=self.pessoa).mfa_ultimo_passo)
        self._login()
        self.assertRedirects(self.client.get(reverse('home')), verificar, fetch_redirect_response=False)
        # quem só tem a senha não consegue cadastrar outro aparelho
        self.assertRedirects(self.client.get(reverse('accounts:mfa_cadastrar')), verificar, fetch_redirect_response=False)
        self.assertEqual(self.client.post(verificar, {'codigo': usado}).status_code, 400)
        self.assertEqual(self.client.post(verificar, {'codigo': codigos[0].lower()}).status_code, 302)
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)
        self._login()
        self.assertEqual(self.client.post(verificar, {'codigo': codigos[0]}).status_code, 400)

    def test_cinco_erros_bloqueiam(self):
        self._login()
        self._cadastrar_2fa()
        self._login()
        for _ in range(5):
            self.client.post(reverse('accounts:mfa_verificar'), {'codigo': '000000'})
        self.assertEqual(self.client.post(reverse('accounts:mfa_verificar'), {'codigo': '000000'}).status_code, 429)

    def test_nada_em_claro_no_banco_nem_reexibido(self):
        self._login()
        segredo, codigos = self._cadastrar_2fa()
        banco = texto_do_banco()
        for texto in [segredo, *codigos, *(c.replace('-', '') for c in codigos)]:
            self.assertNotIn(texto.lower(), banco)
        self.assertRedirects(self.client.get(reverse('accounts:mfa_codigos')), reverse('accounts:seguranca'),
                             fetch_redirect_response=False)

    def test_trocar_de_aparelho_exige_senha_e_codigo(self):
        self._login()
        antigo, codigos = self._cadastrar_2fa()
        url = reverse('accounts:mfa_trocar')
        self.assertEqual(self.client.post(url, {'senha': 'errada', 'codigo': codigos[0]}).status_code, 400)
        self.assertRedirects(self.client.post(url, {'senha': SENHA, 'codigo': codigos[0]}),
                             reverse('accounts:mfa_cadastrar'), fetch_redirect_response=False)
        novo, _ = self._cadastrar_2fa()
        self.assertNotEqual(antigo, novo)
        self.assertEqual(mfa.decifrar(ContaSeguranca.objects.get(usuario=self.pessoa).mfa_segredo_cifrado), novo)

    def test_desligar_so_vale_com_debug(self):
        with override_settings(MFA_OBRIGATORIA=False, DEBUG=False):
            self.assertTrue(mfa.mfa_exigida())
            self.assertEqual(mfa.checar_2fa(None)[0].id, 'accounts.E001')
        with override_settings(MFA_OBRIGATORIA=False, DEBUG=True):
            self.assertFalse(mfa.mfa_exigida())


class SessaoTests(ContaBase):
    def _voltar_no_tempo(self, **minutos):
        s = self.client.session
        for chave, m in minutos.items():
            s[chave] = int(time.time()) - m * 60
        s.save()

    def test_tempo_maximo_encerra(self):
        entrar(self.client, self.pessoa)
        self._voltar_no_tempo(login_em=481)
        self.assertIn(reverse('login'), self.client.get(reverse('home')).url)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_inatividade_bloqueia_e_a_senha_retoma(self):
        entrar(self.client, self.pessoa)
        self._voltar_no_tempo(ultima_atividade=61, login_em=100)
        inicio = self.client.session['login_em']
        self.assertIn(reverse('accounts:retomar'), self.client.get(reverse('home')).url)
        self.assertEqual(self.client.post(reverse('accounts:retomar'), {'senha': 'errada'}).status_code, 400)
        r = self.client.post(reverse('accounts:retomar'), {'senha': SENHA, 'next': 'https://malicioso.example/'})
        self.assertRedirects(r, reverse('home'), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)
        self.assertEqual(self.client.session['login_em'], inicio)

    def test_consulta_automatica_nao_e_atividade(self):
        entrar(self.client, self.pessoa)
        self._voltar_no_tempo(ultima_atividade=30)
        antes = self.client.session['ultima_atividade']
        self.client.get(reverse('home'), headers={'X-Consulta-Automatica': '1'})
        self.assertEqual(self.client.session['ultima_atividade'], antes)

    def test_mudar_papel_ou_encerrar_derruba_a_sessao(self):
        entrar(self.client, self.pessoa)
        self.pessoa.perfil.papel = 'SUPERVISOR'
        self.pessoa.perfil.save()
        self.assertIn(reverse('login'), self.client.get(reverse('home')).url)
        entrar(self.client, User.objects.get(pk=self.pessoa.pk))
        self.client.post(reverse('accounts:sessoes_encerrar'))
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)       # a sessão corrente continua

    def test_politica_so_o_dev_altera_e_o_banco_recusa_fora_da_faixa(self):
        url, dados = reverse('accounts:politica_acesso'), {'tempo_login_minutos': 120, 'inatividade_minutos': 15}
        entrar(self.client, self.admin)
        self.assertEqual(self.client.post(url, dados).status_code, 403)
        entrar(self.client, self.dev)
        self.assertEqual(self.client.post(url, {**dados, 'inatividade_minutos': 121}).status_code, 400)
        self.assertEqual(self.client.post(url, dados).status_code, 302)
        self._voltar_no_tempo(ultima_atividade=16)
        self.assertIn(reverse('accounts:retomar'), self.client.get(reverse('home')).url)
        with self.assertRaises(IntegrityError), transaction.atomic():
            PoliticaAcesso.objects.update(tempo_login_minutos=9000)


class RespostaDeQuemFoiBarradoTests(ContaBase):
    """Quem é barrado antes da view também recebe no-store e os cabeçalhos de segurança."""

    def _marcar(self, **marcas):
        agora = int(time.time())
        self.client.force_login(self.pessoa)
        s = self.client.session
        s.update({'sessao_versao': conta_de(self.pessoa).sessao_versao, 'login_em': agora, 'ultima_atividade': agora,
                  'mfa_ok': True, **marcas})
        s.save()

    def test_nao_fica_em_cache_e_leva_os_cabecalhos(self):
        politica = {'tempo_login_minutos': 60, 'inatividade_minutos': 10}
        casos = (('expirada', {'login_em': 1}, 401, 'sessao_expirada'),
                 ('bloqueada', {'ultima_atividade': 1}, 401, 'sessao_bloqueada'),
                 ('etapa', {'mfa_ok': False}, 403, 'etapa_pendente'))
        with patch('apps.accounts.middleware.politica_vigente', return_value=politica), \
                patch('apps.accounts.middleware.mfa_exigida', return_value=True):
            for nome, marcas, status, erro in casos:
                for url, esperado in (('/api/v1/qualquer/', status), ('/', 302)):
                    with self.subTest(caso=nome, url=url):
                        self._marcar(**marcas)
                        r = self.client.get(url)
                        self.assertEqual(r.status_code, esperado)
                        if esperado != 302:
                            self.assertEqual(r.json(), {'erro': erro})
                        self.assertIn('no-store', r['Cache-Control'])
                        for cabecalho in ('Permissions-Policy', 'Content-Security-Policy', 'X-Frame-Options'):
                            self.assertIn(cabecalho, r)


class SenhaTemporariaTests(ContaBase):
    def test_gera_mostra_uma_vez_e_exige_troca(self):
        entrar(self.client, self.admin)
        r = self.client.post(self._alvo(self.pessoa), {'acao': 'senha'})
        self.assertRedirects(r, reverse('usuario_senha_temporaria'), fetch_redirect_response=False)
        pagina = self.client.get(reverse('usuario_senha_temporaria'))
        self.assertIn('no-store', pagina['Cache-Control'])
        senha = pagina.context['dados']['senha']
        self.assertRedirects(self.client.get(reverse('usuario_senha_temporaria')), reverse('usuario_list'),
                             fetch_redirect_response=False)
        self.pessoa.refresh_from_db()
        self.assertTrue(self.pessoa.check_password(senha))
        self.assertTrue(ContaSeguranca.objects.get(usuario=self.pessoa).deve_trocar_senha)
        self.assertNotIn(senha.lower(), texto_do_banco())
        self.assertTrue(LogAuditoria.objects.filter(evento='SENHA_TEMPORARIA', autor=self.admin,
                                                    usuario_afetado=self.pessoa, loja=self.loja).exists())

    def test_quem_nao_pode(self):
        antes = User.objects.in_bulk()
        # 404 fora da loja, igual a usuário inexistente; 403 quando a pessoa é visível, mas a ação é proibida
        for operador, alvo, status in ((self.admin, self.alheio, 404), (self.admin, self.dev, 404),
                                       (self.admin, self.admin, 403), (self.pessoa, self.admin, 403),
                                       (self.dev, self.dev, 403)):
            entrar(self.client, operador)
            for acao in ('senha', '2fa'):
                self.assertEqual(self.client.post(self._alvo(alvo), {'acao': acao}).status_code, status)
        for pk, u in User.objects.in_bulk().items():
            self.assertEqual(u.password, antes[pk].password)

    def test_revogar_2fa_exige_novo_cadastro(self):
        self._login()
        self._cadastrar_2fa()
        entrar(self.client, self.admin)
        self.client.post(self._alvo(self.pessoa), {'acao': '2fa'})
        self._login()
        self.assertRedirects(self.client.get(reverse('home')), reverse('accounts:mfa_cadastrar'),
                             fetch_redirect_response=False)

    def test_usuario_novo_recebe_senha_temporaria(self):
        entrar(self.client, self.admin)
        r = self.client.post(reverse('usuario_create'), {'username': 'novo', 'papel': 'USUARIO', 'is_active': 'on'})
        self.assertRedirects(r, reverse('usuario_senha_temporaria'), fetch_redirect_response=False)
        self.assertTrue(conta_de(User.objects.get(username='novo')).deve_trocar_senha)

    def test_libera_o_login_bloqueado(self):
        for _ in range(5):
            self._login(senha='errada')
        self.assertEqual(self._login().status_code, 429)
        entrar(self.client, self.admin)
        self.client.post(self._alvo(self.pessoa), {'acao': 'senha'})
        senha = self.client.get(reverse('usuario_senha_temporaria')).context['dados']['senha']
        self.assertEqual(self._login(senha=senha).status_code, 302)

    def test_admin_do_django_leva_a_senha_temporaria(self):
        User.objects.filter(pk=self.dev.pk).update(is_staff=True, is_superuser=True)
        entrar(self.client, User.objects.get(pk=self.dev.pk))
        r = self.client.get(reverse('admin:auth_user_password_change', args=[self.pessoa.pk]))
        self.assertRedirects(r, self._alvo(self.pessoa), fetch_redirect_response=False)


@override_settings(SITE_DOMINIO='hub.exemplo.com')
class RecuperacaoPorEmailTests(ContaBase):
    def _pedir(self, email, **extra):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse('password_reset'), {'email': email}, **extra)

    def test_resposta_igual_e_link_de_uso_unico(self):
        marcar_senha_de_terceiro(self.pessoa)
        existe, nao_existe = self._pedir('pessoa@teste.local', headers={'Host': 'localhost'}), self._pedir('x@teste.local')
        self.assertEqual((existe.status_code, existe.url), (nao_existe.status_code, nao_existe.url))
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r'https://hub\.exemplo\.com(/\S+)', mail.outbox[0].body).group(1)
        formulario = self.client.get(link).url
        nova = 'Senha-Nova-Pelo-Link-9'
        self.client.post(formulario, {'new_password1': nova, 'new_password2': nova})
        self.pessoa.refresh_from_db()
        self.assertTrue(self.pessoa.check_password(nova))
        self.assertFalse(ContaSeguranca.objects.get(usuario=self.pessoa).deve_trocar_senha)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertContains(self.client.get(link), 'venceu ou já foi usado')

    def test_link_vence_em_15_minutos(self):
        self._pedir('pessoa@teste.local')
        link = re.search(r'https://hub\.exemplo\.com(/\S+)', mail.outbox[0].body).group(1)
        from datetime import datetime
        with patch('django.contrib.auth.tokens.PasswordResetTokenGenerator._now',
                   return_value=datetime.now() + timedelta(minutes=16)):
            self.assertContains(self.client.get(link), 'venceu')

    def test_limites(self):
        for _ in range(4):
            self.assertEqual(self._pedir('pessoa@teste.local').status_code, 302)
        self.assertEqual(len(mail.outbox), 3)
        for i in range(16):
            self._pedir(f'n{i}@teste.local')
        self.assertEqual(self._pedir('outro@teste.local').status_code, 429)

    @override_settings(ACCOUNTS_RECUPERACAO_EMAIL=False)
    def test_sem_email_mostra_instrucoes(self):
        self.assertContains(self.client.get(reverse('password_reset')), 'responsável pela sua loja')
        self._pedir('pessoa@teste.local')
        self.assertEqual(mail.outbox, [])
