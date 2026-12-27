# Os códigos foram gerados com auxilio de I.A.

"""
O QUE FAZ: Testa o preço "a definir" (RN-06) e a confirmação de preço abaixo do custo de aquisição.
POR QUE FAZ: A regra só pode constar como vigente se cada bloqueio for comprovado, inclusive no banco.
"""

from apps.core.testes_apoio import entrar
import json
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.anuncios.models import Anuncio, AnuncioComposicao
from apps.anuncios.services import AnuncioSincronizacaoService
from apps.catalogo.models import AnuncioMarketplace, Categoria, HistoricoPreco, Produto
from apps.marketplaces.connectors.factory import get_connector_for_conta
from apps.marketplaces.enums import CanalMarketplaceEnum, EventoAuditoriaEnum
from apps.marketplaces.models import ContaMarketplace, LogAuditoria
from apps.tenancy.enums import PapelUsuarioEnum
from apps.tenancy.models import Loja, PerfilUsuario


class BasePrecoTestCase(TestCase):
    """Loja com um administrador, um operador e uma conta por canal."""

    @classmethod
    def setUpTestData(cls):
        cls.loja = Loja.objects.create(nome="Loja Preço", slug="loja-preco", cnpj="55.555.555/0001-55")
        cls.loja.garantir_modulos_padrao()
        cls.categoria = Categoria.objects.create(loja=cls.loja, nome="Geral", slug="geral")
        cls.admin = User.objects.create_user("admin_preco", password="password123")
        PerfilUsuario.objects.create(usuario=cls.admin, papel=PapelUsuarioEnum.ADMIN, loja=cls.loja)
        cls.operador = User.objects.create_user("operador_preco", password="password123")
        PerfilUsuario.objects.create(usuario=cls.operador, papel=PapelUsuarioEnum.USUARIO, loja=cls.loja)
        cls.conta = ContaMarketplace.objects.create(
            loja=cls.loja,
            canal=CanalMarketplaceEnum.SHOPEE,
            apelido_conta="Shopee",
            seller_id_externo="99",
            access_token="TOKEN_TESTE",
        )

    def criar(self, **kw):
        dados = {
            "loja": self.loja,
            "categoria": self.categoria,
            "sku": "SEM-PRECO",
            "nome": "Produto",
            "preco": None,
            "status": "RASCUNHO",
            "estoque": 5,
        }
        return Produto.objects.create(**{**dados, **kw})

    def dados(self, **kw):
        base = {
            "loja": self.loja.public_id,
            "categoria": self.categoria.public_id,
            "sku": "NOVO-1",
            "nome": "Novo",
            "descricao": "",
            "preco": "",
            "estoque": "3",
            "status": "RASCUNHO",
            "custo_aquisicao": "0",
            "custo_embalagem": "0",
        }
        return {**base, **kw}

    def textos(self, resposta):
        return " ".join(str(m) for m in get_messages(resposta.wsgi_request))


class PrecoADefinirTestCase(BasePrecoTestCase):
    def test_model_recusa_zero_negativo_e_ativo_sem_preco(self):
        for campos in ({"preco": Decimal("0")}, {"preco": Decimal("-1")}, {"preco": None, "status": "ATIVO"}):
            with self.subTest(campos=campos):
                produto = self.criar(sku="VALIDO")
                for campo, valor in campos.items():
                    setattr(produto, campo, valor)
                with self.assertRaises(ValidationError):
                    produto.full_clean()
                produto.delete()

    def test_banco_recusa_o_que_nao_passa_pelo_formulario(self):
        produto = self.criar()
        for campos in ({"preco": 0}, {"preco": -1}, {"status": "ATIVO"}):
            with self.subTest(campos=campos), self.assertRaises(IntegrityError), transaction.atomic():
                Produto.objects.filter(pk=produto.pk).update(**campos)

    def test_operador_cadastra_rascunho_sem_preco(self):
        entrar(self.client, self.operador)
        tela = self.client.get(reverse("produto_create"))
        self.assertEqual(tela.context["form"]["status"].value(), "RASCUNHO")
        self.client.post(reverse("produto_create"), self.dados(preco="0.01"))
        produto = Produto.objects.get(sku="NOVO-1")
        self.assertIsNone(produto.preco, "O preço digitado pelo USUARIO deve ser ignorado (RN-09)")
        self.assertEqual(produto.status, "RASCUNHO")

    def test_operador_nao_cadastra_produto_ativo(self):
        entrar(self.client, self.operador)
        resposta = self.client.post(reverse("produto_create"), self.dados(status="ATIVO"))
        self.assertIn("status", resposta.context["form"].errors)
        self.assertFalse(Produto.objects.filter(sku="NOVO-1").exists())

    def test_gestor_nao_salva_preco_zero(self):
        entrar(self.client, self.admin)
        resposta = self.client.post(reverse("produto_create"), self.dados(preco="0.00"))
        self.assertIn("preco", resposta.context["form"].errors)
        self.assertFalse(Produto.objects.filter(sku="NOVO-1").exists())

    def test_definir_preco_permite_ativar_e_grava_historico(self):
        produto = self.criar()
        entrar(self.client, self.admin)
        url = reverse("produto_update", args=[produto.public_id])
        self.client.post(url, self.dados(sku=produto.sku, preco="50.00", status="ATIVO"))
        produto.refresh_from_db()
        self.assertEqual((produto.preco, produto.status), (Decimal("50.00"), "ATIVO"))
        historico = HistoricoPreco.objects.filter(produto=produto).latest("pk")
        self.assertIsNone(historico.preco_anterior)
        self.assertEqual(historico.preco_novo, Decimal("50.00"))

    def test_nao_retira_preco_de_produto_ativo(self):
        produto = self.criar(preco=Decimal("10"), status="ATIVO")
        entrar(self.client, self.admin)
        url = reverse("produto_update", args=[produto.public_id])
        resposta = self.client.post(url, self.dados(sku=produto.sku, preco="", status="ATIVO"))
        self.assertIn("status", resposta.context["form"].errors)
        produto.refresh_from_db()
        self.assertEqual(produto.preco, Decimal("10"))

    def test_telas_exibem_a_definir(self):
        produto = self.criar()
        entrar(self.client, self.admin)
        for url in (reverse("produto_list"), reverse("produto_detail", args=[produto.public_id])):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), "A definir")

    def test_publicacao_bloqueada_na_tela_e_no_envio(self):
        produto = self.criar()
        entrar(self.client, self.admin)
        url = reverse("anuncio_marketplace_publicar", args=[produto.public_id])
        dados = {"conta_marketplace": self.conta.public_id, "listing_type_id": "gold_special", "preco": "99.90"}
        for resposta in (self.client.get(url), self.client.post(url, dados)):
            self.assertRedirects(
                resposta, reverse("produto_detail", args=[produto.public_id]), fetch_redirect_response=False
            )
        self.assertFalse(AnuncioMarketplace.objects.exists())

    def test_sincronizacao_individual_bloqueada(self):
        produto = self.criar()
        anuncio = AnuncioMarketplace.objects.create(produto=produto, conta_marketplace=self.conta, item_id_externo="S1")
        entrar(self.client, self.admin)
        url = reverse("produto_sincronizar_preco", args=[produto.public_id])
        with patch("apps.catalogo.views.get_connector_for_conta") as conector:
            resposta = self.client.post(url, {"anuncios_selecionados": [anuncio.public_id], "acao": "enviar"})
        conector.assert_not_called()
        self.assertIn("Defina o preço", self.textos(resposta))

    def test_sincronizacao_em_lote_envia_so_quem_tem_preco(self):
        sem = self.criar()
        com = self.criar(sku="COM-PRECO", preco=Decimal("20"), status="ATIVO")
        for i, produto in enumerate((sem, com)):
            AnuncioMarketplace.objects.create(produto=produto, conta_marketplace=self.conta, item_id_externo=f"S{i}")
        entrar(self.client, self.admin)
        with patch("apps.catalogo.views.get_connector_for_conta") as conector:
            conector.return_value.atualizar_preco.return_value = (True, "ok", None)
            resposta = self.client.post(reverse("produto_sincronizar_lote"), {"produtos_ids": f"{sem.public_id},{com.public_id}"})
        self.assertEqual([c.args[0] for c in conector.return_value.atualizar_preco.call_args_list], ["S1"])
        self.assertIn("SEM-PRECO", self.textos(resposta))

    def test_servico_de_anuncio_recusa_preco_vazio(self):
        produto = self.criar()
        anuncio = Anuncio.objects.create(
            conta=self.conta,
            item_id_externo="A1",
            titulo="Anúncio",
            preco_venda=Decimal("30"),
            estoque_publicado=5,
        )
        AnuncioComposicao.objects.create(anuncio=anuncio, produto=produto, quantidade=1)
        resultado = AnuncioSincronizacaoService.sincronizar_preco_anuncio(
            anuncio, None, usuario=self.admin, forcar=True
        )
        self.assertFalse(resultado["sucesso"])
        anuncio.refresh_from_db()
        self.assertEqual(anuncio.preco_venda, Decimal("30"))

    def test_nenhum_canal_envia_sem_preco_nem_inventa_valor(self):
        produto = self.criar()
        for canal in (
            CanalMarketplaceEnum.MERCADOLIVRE,
            CanalMarketplaceEnum.SHOPEE,
            CanalMarketplaceEnum.MAGALU,
            CanalMarketplaceEnum.AMAZON,
        ):
            conta = ContaMarketplace(loja=self.loja, canal=canal, apelido_conta=canal, access_token="APP_USR_MOCK_1")
            conector = get_connector_for_conta(conta)
            with self.subTest(canal=canal):
                self.assertFalse(conector.publicar_anuncio(produto, conta=conta, dados_extras={"preco": "99.90"})[0])
                self.assertFalse(conector.publicar_anuncio({"nome": "X", "sku": "X"}, conta=conta)[0])
                self.assertFalse(conector.atualizar_preco("ID1", None)[0])
                self.assertFalse(conector.atualizar_preco("ID1", Decimal("0"))[0])

    def test_simulador_pede_preco(self):
        produto = self.criar()
        entrar(self.client, self.admin)
        for rota in ("simulador_promocional", "calcular_margem"):
            with self.subTest(rota=rota):
                resposta = self.client.post(
                    reverse(rota), json.dumps({"produto_id": str(produto.public_id)}), content_type="application/json"
                )
                self.assertEqual(resposta.status_code, 400)
                self.assertIn("preço", resposta.json()["erro"])


class PrecoAbaixoDoCustoTestCase(BasePrecoTestCase):
    def setUp(self):
        entrar(self.client, self.admin)
        self.url = reverse("produto_create")
        self.abaixo = self.dados(preco="0.01", custo_aquisicao="80.00", status="ATIVO")
        self.alertas = LogAuditoria.objects.filter(evento=EventoAuditoriaEnum.ALERTA_PRECO_ABAIXO_CUSTO)

    def test_sem_confirmacao_adverte_e_nao_salva(self):
        resposta = self.client.post(self.url, self.abaixo)
        self.assertContains(resposta, "Preço abaixo do custo de aquisição")
        self.assertContains(resposta, 'name="confirmar_preco_abaixo_custo" value="0.01|80.00"')
        self.assertNotContains(
            resposta, 'checked>\n                            <label class="form-check-label" for="id_confirmar'
        )
        self.assertFalse(Produto.objects.filter(sku="NOVO-1").exists())
        self.assertFalse(self.alertas.exists())

    def test_com_confirmacao_salva_e_audita(self):
        self.client.post(self.url, {**self.abaixo, "confirmar_preco_abaixo_custo": "0.01|80.00"})
        self.assertEqual(Produto.objects.get(sku="NOVO-1").preco, Decimal("0.01"))
        alerta = self.alertas.get()
        self.assertEqual((alerta.autor, alerta.loja), (self.admin, self.loja))
        self.assertIn("0.01", alerta.detalhes)
        self.assertIn("80.00", alerta.detalhes)

    def test_confirmacao_de_outros_valores_nao_serve(self):
        for codigo in ("on", "70.00|80.00"):
            with self.subTest(codigo=codigo):
                self.client.post(self.url, {**self.abaixo, "confirmar_preco_abaixo_custo": codigo})
                self.assertFalse(Produto.objects.filter(sku="NOVO-1").exists())

    def test_preco_igual_ou_custo_nao_informado_nao_pede(self):
        for i, (preco, custo) in enumerate((("80.00", "80.00"), ("5.00", "0"))):
            with self.subTest(preco=preco, custo=custo):
                self.client.post(self.url, self.dados(sku=f"OK-{i}", preco=preco, custo_aquisicao=custo))
                self.assertTrue(Produto.objects.filter(sku=f"OK-{i}").exists())
        self.assertFalse(self.alertas.exists())

    def test_edicao_pede_so_quando_preco_ou_custo_muda(self):
        produto = self.criar(preco=Decimal("10"), custo_aquisicao=Decimal("80"), status="ATIVO")
        url = reverse("produto_update", args=[produto.public_id])
        dados = self.dados(sku=produto.sku, preco="10.00", custo_aquisicao="80.00", status="ATIVO", estoque="5")
        self.client.post(url, {**dados, "nome": "Outro nome"})
        produto.refresh_from_db()
        self.assertEqual(produto.nome, "Outro nome")
        self.client.post(url, {**dados, "preco": "9.00"})
        produto.refresh_from_db()
        self.assertEqual(produto.preco, Decimal("10"))
