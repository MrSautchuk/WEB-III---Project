# Os códigos foram gerados com auxilio de I.A.
"""ADR-015: a regra de cancelar e reativar a sincronização é testada direto no service, sem HTTP."""
from unittest import mock

from django.contrib.messages import get_messages
from django.urls import reverse

from apps.anuncios.models import HistoricoSincronizacaoAnuncio
from apps.anuncios.services import AnuncioCicloService
from apps.core.test_rotas import BaseDuasLojas
from apps.core.testes_apoio import entrar


class AnuncioCicloServiceTests(BaseDuasLojas):
    def setUp(self):
        super().setUp()
        self.anuncio, self.usuario = self.a['anuncio'], self.a['ADMIN'].usuario
        self.cota = self.anuncio.calcular_cota_disponivel()
        HistoricoSincronizacaoAnuncio.objects.filter(anuncio=self.anuncio).delete()

    def alternar(self, status, publicado):
        type(self.anuncio).objects.filter(pk=self.anuncio.pk).update(status_sincronizacao=status, estoque_publicado=publicado)
        self.anuncio.refresh_from_db()
        resposta = AnuncioCicloService.alternar_status_ignorar(self.anuncio, self.usuario)
        self.anuncio.refresh_from_db()
        self.assertEqual(self.anuncio.status_sincronizacao, resposta[0])
        return resposta

    def test_transicoes(self):
        casos = (
            ('ENVIADO', self.cota, 'CANCELADO', 'info'),
            ('PENDENTE', self.cota + 1, 'CANCELADO', 'info'),
            ('CANCELADO', self.cota, 'ENVIADO', 'success'),             # nada mudou enquanto esteve cancelado
            ('CANCELADO', self.cota + 1, 'PENDENTE', 'success'),        # o canal ainda precisa receber o saldo
        )
        for antes, publicado, depois, tipo in casos:
            with self.subTest(antes=antes, publicado=publicado):
                status, tipo_mensagem, texto = self.alternar(antes, publicado)
                self.assertEqual((status, tipo_mensagem), (depois, tipo))
                self.assertIn(self.anuncio.item_id_externo, texto)

    def test_historico_guarda_os_valores_e_quem_decidiu(self):
        self.alternar('CANCELADO', self.cota + 1)
        linha = HistoricoSincronizacaoAnuncio.objects.get(anuncio=self.anuncio)
        self.assertEqual((linha.status_resultante, linha.estoque_anterior, linha.estoque_proposto, linha.usuario),
                         ('PENDENTE', self.cota + 1, self.cota, self.usuario))
        self.assertEqual((linha.preco_anterior, linha.preco_proposto), (self.anuncio.preco_venda, self.anuncio.preco_venda))
        self.assertIn('Reativação', linha.motivo)

    def test_falha_no_historico_desfaz_a_mudanca(self):
        with mock.patch.object(HistoricoSincronizacaoAnuncio.objects, 'create', side_effect=RuntimeError), self.assertRaises(RuntimeError):
            self.alternar('ENVIADO', self.cota)
        self.anuncio.refresh_from_db()
        self.assertEqual(self.anuncio.status_sincronizacao, 'ENVIADO')

    def test_tela_delega_e_mostra_a_mensagem(self):
        entrar(self.client, self.usuario)
        url = reverse('anuncio_toggle_ignorar', kwargs={'public_id': self.anuncio.public_id})
        with mock.patch.object(AnuncioCicloService, 'alternar_status_ignorar', return_value=('CANCELADO', 'info', 'Texto do service')) as regra:
            r = self.client.post(url)
        regra.assert_called_once_with(self.anuncio, self.usuario)
        self.assertRedirects(r, reverse('anuncio_detail', kwargs={'public_id': self.anuncio.public_id}), fetch_redirect_response=False)
        self.assertEqual([str(m) for m in get_messages(r.wsgi_request)], ['Texto do service'])
