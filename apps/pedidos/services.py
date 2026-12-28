# Os códigos foram gerados com auxilio de I.A.

# Importa o tipo Decimal para tratamento financeiro e monetário preciso sem erros de arredondamento
import logging
from decimal import Decimal

# Importa tipagens estáticas da biblioteca typing para assinaturas formais de métodos
from typing import Dict, Any, Tuple, Optional

# Importa o gerenciador de transações atômicas e a exceção de integridade única do Django ORM
from django.db import transaction, IntegrityError

# Importa o modelo Loja para contextualização e isolamento estrito de tenant
from apps.tenancy.models import Loja

# Importa os modelos de Conta de integração e Log de Auditoria para rastreabilidade de eventos
from apps.marketplaces.models import ContaMarketplace, LogAuditoria

# Importa as enumerações de canais de venda parceiros e tipos de eventos auditáveis
from apps.marketplaces.enums import CanalMarketplaceEnum, EventoAuditoriaEnum

# Importa a fábrica (Factory) responsável por instanciar o conector HTTP do respectivo canal
from apps.marketplaces.connectors.factory import get_connector_for_conta

# Importa funções auxiliares de conversão segura para Decimal e Inteiro prevenindo falhas por dados nulos ou inválidos
from apps.marketplaces.utils import safe_decimal, safe_int

# Importa as entidades de catálogo: Produto (estoque físico) e AnuncioMarketplace (anúncio legado)
from apps.catalogo import estoque
from apps.catalogo.models import Produto, AnuncioMarketplace

# Importa os modelos de persistência de pedidos e seus itens vendidos
from .models import BaixaItemPedido, ItemPedidoVenda, PedidoVenda

# Importa o enum com as constantes de status de pedidos no Hub
from .enums import StatusPedidoEnum

logger = logging.getLogger(__name__)


# Declaração da classe do serviço que orquestra a ingestão de pedidos, dedução atômica de estoque e broadcast multicanal
class ProcessamentoPedidoService:
    # Início do bloco de docstring estrutural documentando os pilares de consistência ACID, RBAC e isolamento multi-tenant
    """
    O QUE FAZ: Serviço central de processamento atômico de pedidos de venda recebidos via Webhook ou conciliação (RF-06 / RN-05).
    POR QUE FAZ:
      1. Garante isolamento concorrente com lock pessimista (select_for_update) em transação atômica (ACID).
      2. Deduz estoque físico de forma segura, detectando e alertando sobre eventuais rupturas (saldo negativo).
      3. Propaga o novo saldo atualizado para todos os outros canais integrados (Broadcast Multicanal de Estoque).
    PERMISSÕES RBAC: Executado de forma automatizada por endpoints de webhooks e rotinas de conciliação.
    MULTI-TENANCY: Processa pedidos estritamente no escopo da Loja (Tenant) identificada no webhook.
    """
    # Fim do bloco descritivo da classe de serviço

    # Método de classe que processa o payload do pedido, grava o cabeçalho, os itens e debita o estoque
    @classmethod
    def processar_pedido_venda(
        cls,
        loja: Loja,
        canal: str,
        pedido_id_externo: str,
        dados_pedido: Dict[str, Any],
        conta: Optional[ContaMarketplace] = None
    ) -> Tuple[bool, str, Optional[PedidoVenda]]:
        # Início da docstring descritiva do método
        """
        O QUE FAZ: Cria ou atualiza o PedidoVenda, processa seus itens e debita o estoque com lock atômico.
        """
        # Fim da docstring explicativa

        # Validação defensiva: exige que a organização tenant (loja) seja explicitamente informada
        if not loja:
            return False, "Loja não informada para o processamento.", None

        # Validação defensiva: exige que o identificador externo do pedido seja fornecido
        if not pedido_id_externo:
            return False, "Identificador externo de pedido não informado.", None

        # Idempotência: verifica se o pedido já foi recebido e processado
        # Consulta prévia no banco para garantir que requisições duplicadas do webhook não reprocessam o estoque
        pedido_existente = PedidoVenda.objects.filter(
            loja=loja, canal_origem=canal, pedido_id_externo=pedido_id_externo
        ).first()

        # Caso o pedido já exista, retorna com sucesso indicando a existência prévia sem executar novas baixas
        if pedido_existente:
            return True, f"Pedido #{pedido_id_externo} já processado anteriormente.", pedido_existente

        # Extrai a lista de itens vendidos navegando por chaves alternativas comuns em APIs de e-commerce
        itens_payload = dados_pedido.get('items', dados_pedido.get('order_items', []))

        # Tenta resolver o montante financeiro total do pedido em diferentes atributos suportados
        total_val = dados_pedido.get('total_amount')
        if total_val is None:
            total_val = dados_pedido.get('valor_total')
        if total_val is None:
            total_val = dados_pedido.get('paid_amount')
        # Sanitiza e converte o valor total para Decimal seguro
        valor_total = safe_decimal(total_val, Decimal('0.00'))

        # Trata a seção de entrega/frete assegurando que seja um dicionário válido
        shipping_data = dados_pedido.get('shipping')
        if not isinstance(shipping_data, dict):
            shipping_data = {}

        # Tenta extrair o valor cobrado de frete a partir de múltiplos nós possíveis
        frete_val = dados_pedido.get('shipping_cost')
        if frete_val is None:
            frete_val = shipping_data.get('cost')
        if frete_val is None:
            frete_val = dados_pedido.get('valor_frete')
        # Converte o valor de frete em Decimal seguro
        valor_frete = safe_decimal(frete_val, Decimal('0.00'))

        # Trata o objeto contendo as informações cadastrais do comprador
        comprador = dados_pedido.get('buyer', {})
        if not isinstance(comprador, dict):
            comprador = {}

        # Constrói o nome completo do comprador recorrendo a fallbacks sucessivos
        comprador_nome = (
            f"{comprador.get('first_name', '')} {comprador.get('last_name', '')}".strip()
            or comprador.get('name')
            or comprador.get('nickname')
            or "Comprador Marketplace"
        )

        # Abre o bloco de transação atômica do banco de dados para garantir integridade ACID
        with transaction.atomic():
            # Bloco protegido para capturar eventuais colisões de concorrência com chave única duplicada
            try:
                # Instancia e persiste o registro consolidado do pedido de venda
                pedido = PedidoVenda.objects.create(
                    loja=loja,
                    conta_marketplace=conta,
                    canal_origem=canal,
                    pedido_id_externo=pedido_id_externo,
                    status_externo=dados_pedido.get('status', 'paid'),
                    status=StatusPedidoEnum.PAGO,
                    comprador_nome=comprador_nome,
                    valor_total=valor_total,
                    valor_frete=valor_frete,
                    payload_original=dados_pedido
                )
            # Trata concorrência no nível de banco de dados caso outro worker tenha gravado simultaneamente
            except IntegrityError:
                # Recupera o registro que acabou de ser persistido concorrentemente
                pedido_existente = PedidoVenda.objects.filter(
                    canal_origem=canal, pedido_id_externo=pedido_id_externo
                ).first()
                # Retorna idempotência positiva informando o processamento prévio
                return True, f"Pedido #{pedido_id_externo} já processado anteriormente.", pedido_existente

            cls.registrar_itens(pedido, itens_payload)

        # Retorna tupla de sucesso com a instância persistida do pedido
        return True, f"Pedido #{pedido_id_externo} processado com sucesso!", pedido

    @classmethod
    def registrar_itens(cls, pedido: PedidoVenda, itens: list) -> None:
        """
        O QUE FAZ: Grava os itens da venda e retira as unidades do estoque. É a única baixa por venda do sistema (RN-05).
        POR QUE FAZ: Com duas baixas diferentes, uma deixava o saldo negativo e a outra perdia a quantidade que faltou.
        MULTI-TENANCY: Anúncio e produto são procurados só na loja do pedido; sem vínculo, o item fica pendente.
        """
        with transaction.atomic():
            for item in itens:
                if isinstance(item, dict):
                    cls._registrar_item(pedido, item)
            baixas = BaixaItemPedido.objects.filter(item__pedido=pedido)
            if baixas.filter(quantidade_retida__gt=0).exists():
                pedido.status = StatusPedidoEnum.RETIDO
            pedido.teve_ruptura_estoque = pedido.itens.filter(ruptura_estoque=True).exists()
            pedido.save(update_fields=['status', 'teve_ruptura_estoque', 'atualizado_em'])

    @staticmethod
    def _componentes(pedido, item_info, item_id):
        """Produtos que a venda consome: [(produto_id, unidades por venda)], o anúncio e o vínculo do cadastro antigo."""
        from apps.anuncios.models import Anuncio
        da_loja = Anuncio.objects.filter(conta__loja=pedido.loja, conta__canal=pedido.canal_origem, item_id_externo=item_id)
        anuncio = da_loja.filter(conta=pedido.conta_marketplace).first() or da_loja.first()
        vinculos = AnuncioMarketplace.objects.filter(
            conta_marketplace__loja=pedido.loja, conta_marketplace__canal=pedido.canal_origem, item_id_externo=item_id)
        vinculo = vinculos.filter(conta_marketplace=pedido.conta_marketplace).first() or vinculos.first()
        if anuncio:
            composicao = list(anuncio.itens_composicao.filter(produto__loja=pedido.loja).order_by('produto_id')
                              .values_list('produto_id', 'quantidade'))
            if composicao:
                return composicao, anuncio, vinculo
        for sku in (anuncio and anuncio.sku_vendedor, None if vinculo else item_info.get('seller_sku') or item_info.get('seller_custom_field')):
            produto = Produto.objects.filter(loja=pedido.loja, sku=str(sku).strip().upper()).first() if sku else None
            if produto:
                return [(produto.pk, 1)], anuncio, vinculo
        return ([(vinculo.produto_id, 1)] if vinculo else []), anuncio, vinculo

    @classmethod
    def _registrar_item(cls, pedido: PedidoVenda, dados: dict) -> None:
        item_info = dados['item'] if isinstance(dados.get('item'), dict) else dados
        item_id = str(item_info.get('id') or dados.get('item_id') or dados.get('id') or '').strip()
        quantidade = max(1, safe_int(dados.get('quantity'), default=1))
        preco = next((dados[c] for c in ('unit_price', 'full_unit_price', 'preco_unitario', 'price') if dados.get(c) is not None), None)
        componentes, anuncio, vinculo = cls._componentes(pedido, item_info, item_id)
        titulo = item_info.get('title') or dados.get('title') or dados.get('titulo') or (anuncio.titulo if anuncio else '')

        item = ItemPedidoVenda.objects.create(
            pedido=pedido, anuncio_marketplace=vinculo, item_id_externo=item_id, titulo_anuncio=titulo or f'Item {item_id}',
            quantidade=quantidade, preco_unitario=safe_decimal(preco, Decimal('0.00')),
            status_integracao='vinculado' if componentes else 'pendente_vinculo',
        )
        if not componentes:
            LogAuditoria.objects.create(
                loja=pedido.loja, evento=EventoAuditoriaEnum.ALERTA_RUPTURA_ESTOQUE,
                detalhes=(f"AVISO DE RECONCILIAÇÃO: Item '{item_id}' ({titulo}) do pedido #{pedido.pedido_id_externo} "
                          f"não possui anúncio ou produto vinculado no catálogo da loja '{pedido.loja.nome}'. "
                          f"Item gravado com status 'pendente_vinculo' para reconciliação manual posterior."))
            return

        # Sempre na ordem do produto_id: dois pedidos simultâneos nunca travam os mesmos SKUs em ordem trocada (ADR-008)
        for produto_id, por_venda in componentes:
            produto = Produto.objects.select_for_update().select_related('loja').get(pk=produto_id, loja=pedido.loja)
            anterior, pedida = produto.estoque, quantidade * por_venda
            baixa = estoque.retirar(produto, pedida)
            estoque.gravar(produto, anterior, f'Baixa por venda via {pedido.get_canal_origem_display()} - Pedido #{pedido.pedido_id_externo}',
                           venda=True)
            BaixaItemPedido.objects.create(item=item, produto=produto, quantidade_real=baixa.real, quantidade_virtual=baixa.virtual,
                                           quantidade_retida=baixa.retida)
            cls._auditar_baixa(pedido, produto, anterior, pedida, baixa)
            if item.produto_id is None:
                item.produto, item.estoque_anterior, item.estoque_posterior = produto, anterior, produto.estoque
            item.ruptura_estoque = item.ruptura_estoque or bool(baixa.virtual or baixa.retida)
            if produto.estoque == anterior:                  # nada saiu do real, mas o canal vendeu: reenvia o saldo certo
                cls.propagar_estoque_multicanal(produto)
        item.estoque_baixado = not item.baixas.filter(quantidade_retida__gt=0).exists()
        item.save()
        if anuncio:
            anuncio.estoque_publicado = anuncio.calcular_cota_disponivel() if anuncio.itens_composicao.exists() else item.produto.estoque
            anuncio.status_sincronizacao = 'ENVIADO'
            anuncio.save(update_fields=['estoque_publicado', 'status_sincronizacao', 'atualizado_em'])

    @staticmethod
    def _auditar_baixa(pedido, produto, anterior, pedida, baixa) -> None:
        LogAuditoria.objects.create(
            loja=pedido.loja, evento=EventoAuditoriaEnum.BAIXA_ESTOQUE_VENDA,
            detalhes=(f"Baixa automática por venda: pedido #{pedido.pedido_id_externo}, SKU '{produto.sku}', {pedida} un. vendidas. "
                      f"Estoque real: {anterior} -> {produto.estoque}."))
        if baixa.virtual:
            LogAuditoria.objects.create(
                loja=pedido.loja, evento=EventoAuditoriaEnum.ALERTA_RUPTURA_ESTOQUE,
                detalhes=(f"ESTOQUE VIRTUAL: o pedido #{pedido.pedido_id_externo} vendeu {baixa.virtual} un. do SKU '{produto.sku}' sem saldo real. "
                          f"Negativo no virtual: {produto.virtual_devido} un."))
        if baixa.retida:
            LogAuditoria.objects.create(
                loja=pedido.loja, evento=EventoAuditoriaEnum.PEDIDO_RETIDO,
                detalhes=(f"O pedido #{pedido.pedido_id_externo} ficou retido: faltam {baixa.retida} un. do SKU '{produto.sku}' "
                          f"e o estoque virtual não cobre. Aguarda a decisão do seller."))

    # Método de classe responsável por broadcast do saldo de estoque para outros marketplaces
    @classmethod
    def propagar_estoque_multicanal(cls, produto: Produto, canal_origem: Optional[str] = None):
        # Início da docstring descritiva do método de broadcast
        """
        O QUE FAZ: Envia o saldo atualizado do produto para todas as contas e canais vinculados aos anúncios do produto.
        POR QUE FAZ: Mantém a paridade de estoque em tempo real em todas as plataformas onde o lojista opera (Mercado Livre, Shopee, Magalu).
        """
        # Fim da docstring explicativa

        from apps.anuncios.models import Anuncio
        envios = [(a.conta_marketplace, a.item_id_externo, produto.estoque)
                  for a in produto.anuncios.select_related('conta_marketplace')]
        envios += [(a.conta, a.item_id_externo, a.calcular_cota_disponivel())
                   for a in Anuncio.objects.filter(composicoes__produto=produto).select_related('conta').distinct()]
        for conta, item_id, saldo in envios:
            try:
                get_connector_for_conta(conta).atualizar_estoque(item_id, saldo)
            except Exception:
                logger.warning('Falha ao enviar o estoque do anúncio %s', item_id, exc_info=True)
