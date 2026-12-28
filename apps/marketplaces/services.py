# Os códigos foram gerados com auxilio de I.A.

# Importa o módulo padrão de logging para registro de eventos operacionais, avisos e erros
import re
import logging

# Importa traceback para formatação completa de rastros de pilha de exceções
import traceback

# Importa Decimal para precisão matemática exata em valores monetários e financeiros
from decimal import Decimal

# Importa tipagens estruturadas da biblioteca typing
from typing import Dict, Any, Tuple, Optional

# Importa o gerenciador de transações atômicas e exceção de violação de constraints do banco
from django.db import transaction, IntegrityError

# Importa timezone para manipulação de carimbos temporais cientes de fuso horário
from django.utils import timezone
from django.conf import settings

# Importa o modelo Loja para contextualização e vinculação multi-tenant
from apps.tenancy.models import Loja

# Importa modelos de credenciais de contas, telemetria de webhooks e trilha de auditoria
from apps.marketplaces.models import ContaMarketplace, WebhookEventLog, LogAuditoria

# Importa enums com os canais suportados, categorias de eventos auditáveis e estados de ciclo de vida de webhooks
from apps.marketplaces.enums import CanalMarketplaceEnum, EventoAuditoriaEnum, WebhookStatusEnum

# Importa helpers para coerção e parsing defensivo de números inteiros e decimais
from apps.marketplaces.utils import safe_decimal, safe_int

# Importa o modelo central de anúncios de marketplace da aplicação dedicada de anúncios
from apps.anuncios.models import Anuncio

# Importa as entidades Produto físico e AnuncioMarketplace do catálogo base
from apps.catalogo.models import Produto, AnuncioMarketplace

# Importa entidades de pedidos de venda e itens de pedidos para baixa e reconciliação comercial
from apps.pedidos.models import PedidoVenda, ItemPedidoVenda

# Importa enumeração de status do ciclo de vida dos pedidos
from apps.pedidos.enums import StatusPedidoEnum
from apps.pedidos.services import ProcessamentoPedidoService

# Instancia o logger específico deste módulo
logger = logging.getLogger(__name__)


# Serviço especialista responsável pelo ciclo de vida, integridade transacional e idempotência de webhooks do Mercado Livre
class MercadoLivreWebhookService:
    # Início do bloco de docstring documentando a orquestração do serviço
    """
    O QUE FAZ: Serviço central de recepção, validação, idempotência estrita e baixa de estoque para webhooks do Mercado Livre.
    POR QUE FAZ:
      1. Garante que notificações duplicadas (retentativas de rede, atualizações intermediárias de status) sejam registradas como IGNORADO e NÃO debitem estoque mais de uma vez.
      2. Executa a baixa atômica de estoque físico em Produto com lock pessimista (select_for_update), cobrindo anúncios unitários e kits com multiplicadores via AnuncioComposicao.
      3. Dispara automaticamente recálculo e broadcast de cotas através dos sinais post_save da Fase 2.
    """
    # Fim da docstring informativa da classe

    # Resposta única a quem não assina: não conta se o pedido, o vendedor ou a conta existem
    RECEBIDO = {"status": "received", "message": "Aviso recebido."}

    @classmethod
    def processar_notificacao(cls, payload: Dict[str, Any], conta: Optional[ContaMarketplace] = None,
                              confiavel: bool = False, replay: bool = False) -> Tuple[int, Dict[str, Any]]:
        """
        O QUE FAZ: Porta de entrada da notificação. Sem assinatura, só segue o aviso de pedido de conta real e ativa.
        POR QUE FAZ: O aviso anônimo descartado não grava nada no banco, e a resposta é sempre a mesma.
        RETORNO: (status_code_http: int, resposta_json: dict)
        """
        anonimo = not confiavel and not replay
        completo = isinstance(payload, dict) and all(str(payload.get(c, '')).strip() for c in ('topic', 'resource'))
        if anonimo and completo:       # faltando campo, é 400 para todos, sem consultar o vendedor
            conta = conta or cls._conta_do_vendedor(str(payload.get('user_id', '')).strip())
            if str(payload.get('topic', '')).strip() != 'orders_v2' or not conta or not conta.ativo or cls._simulada(conta):
                return 200, cls.RECEBIDO
        status_code, resposta = cls._processar(payload, conta, confiavel, replay)
        return (200, cls.RECEBIDO) if anonimo and completo else (status_code, resposta)

    @staticmethod
    def _conta_do_vendedor(user_id):
        return ContaMarketplace.objects.filter(
            canal=CanalMarketplaceEnum.MERCADOLIVRE, seller_id_externo=user_id
        ).select_related('loja').first() if user_id else None

    @staticmethod
    def _simulada(conta) -> bool:
        """Conta simulada não tem API que confirme o pedido: aviso anônimo não pode mexer no estoque dela."""
        return conta.is_mock or (conta.access_token or '').startswith(('APP_USR_MOCK_', 'TEST_'))

    # Método que processa o payload JSON da notificação já aceita
    @classmethod
    def _processar(cls, payload: Dict[str, Any], conta: Optional[ContaMarketplace],
                   confiavel: bool, replay: bool) -> Tuple[int, Dict[str, Any]]:
        # Início da docstring do método de processamento
        """
        O QUE FAZ: Valida, evita repetição e processa a notificação do webhook.
        RETORNO: (status_code_http: int, resposta_json: dict)
        """
        # Fim da docstring explicativa

        # Validação estrutural do payload: deve ser um dicionário não vazio
        if not isinstance(payload, dict) or not payload:
            return 400, {"error": "Payload JSON inválido ou vazio."}

        # Extrai e sanitiza os campos obrigatórios do cabeçalho da notificação
        topic = str(payload.get('topic', '')).strip()
        resource = str(payload.get('resource', '')).strip()
        user_id = str(payload.get('user_id', '')).strip()

        # Rejeita requisição se os metadados vitais topic ou resource estiverem ausentes
        if not topic or not resource:
            return 400, {"error": "Campos obrigatórios 'topic' e 'resource' não informados no payload."}

        # Sem assinatura válida, só o aviso é aproveitado: o pedido é sempre buscado na API do canal
        if not confiavel:
            payload = {campo: payload[campo] for campo in ('topic', 'resource', 'user_id') if campo in payload}
            if topic == 'orders_v2' and not re.fullmatch(r'/?orders/[\w-]+', resource):
                return 400, {"error": "Campo 'resource' inválido."}

        # 1. Tópicos não relacionados a pedidos (ex: items, questions, etc.)
        # Filtra e ignora eventos que não pertencem ao tópico de ordens de venda (orders_v2)
        if topic != 'orders_v2':
            # Registra o descarte deliberado no log de eventos com status IGNORADO
            WebhookEventLog.objects.create(
                marketplace='mercadolivre',
                topic=topic,
                resource=resource,
                user_id=user_id,
                payload_raw=payload,
                status=WebhookStatusEnum.IGNORADO,
                error_log=f"Tópico '{topic}' ignorado. Apenas 'orders_v2' dispara movimentação de estoque.",
                processed_at=timezone.now()
            )
            # Retorna 200 OK ao webhook para confirmar recebimento e evitar retentativas inúteis do parceiro
            return 200, {
                "status": "ignored",
                "message": f"Tópico '{topic}' recebido e ignorado com sucesso (sem impacto em estoque)."
            }

        # 2. Idempotência Estrita e Concorrência para 'orders_v2':
        # Extrai o ID externo do pedido a partir de múltiplas propriedades possíveis no payload ou da URI do resource
        pedido_id_ext = str(
            payload.get('id')
            or (payload.get('order_data') or {}).get('id')
            or (resource.split('/orders/')[-1] if '/orders/' in resource else resource)
        ).strip()

        # Abre bloco transacional atômico para verificar concorrência e travar registros
        with transaction.atomic():
            # A. Idempotência por PedidoVenda: se já persistido com sucesso, bloqueia reprocessamento
            if pedido_id_ext:
                # Aplica lock pessimista (select_for_update) na consulta para verificar se o pedido já existe
                pedido_existente = PedidoVenda.objects.select_for_update().filter(
                    canal_origem=CanalMarketplaceEnum.MERCADOLIVRE,
                    pedido_id_externo=pedido_id_ext
                ).first()

                # Se o pedido já tiver sido registrado anteriormente no sistema
                if pedido_existente:
                    # Registra log de duplicidade com status IGNORADO
                    WebhookEventLog.objects.create(
                        marketplace='mercadolivre',
                        topic=topic,
                        resource=resource,
                        user_id=user_id,
                        payload_raw=payload,
                        status=WebhookStatusEnum.IGNORADO,
                        error_log=f"Notificação duplicada ignorada: PedidoVenda #{pedido_id_ext} já persistido anteriormente no Hub.",
                        processed_at=timezone.now()
                    )
                    logger.info(f"[Webhook Meli] Pedido '{pedido_id_ext}' duplicado recebido e ignorado.")
                    # Retorna 200 OK informando que o pedido já foi processado anteriormente
                    return 200, {
                        "status": "ignored",
                        "message": f"Notificação duplicada para '{resource}'. Pedido #{pedido_id_ext} já existente no Hub."
                    }

            # B. Concorrência: Verifica se há requisição simultânea ATIVAMENTE em processamento
            # Aplica lock pessimista buscando evento com mesmo recurso e estado PROCESSANDO
            log_processando = WebhookEventLog.objects.select_for_update().filter(
                marketplace='mercadolivre',
                resource=resource,
                status=WebhookStatusEnum.PROCESSANDO
            ).first()

            # Se houver outro worker processando a mesma notificação no mesmo milissegundo
            if log_processando:
                # Descarta a requisição concorrente duplicada
                WebhookEventLog.objects.create(
                    marketplace='mercadolivre',
                    topic=topic,
                    resource=resource,
                    user_id=user_id,
                    payload_raw=payload,
                    status=WebhookStatusEnum.IGNORADO,
                    error_log="Notificação concorrente ignorada: pedido já está em processamento.",
                    processed_at=timezone.now()
                )
                logger.info(f"[Webhook Meli] Pedido '{resource}' em processamento concorrente ignorado.")
                return 200, {
                    "status": "ignored",
                    "message": f"Pedido '{resource}' já em processamento por outra requisição concorrente."
                }

            # Reivindica o processamento registrando o log inicial como PROCESSANDO
            event_log = WebhookEventLog.objects.create(
                marketplace='mercadolivre',
                topic=topic,
                resource=resource,
                user_id=user_id,
                payload_raw=payload,
                status=WebhookStatusEnum.PROCESSANDO
            )

        # 3. Execução da busca dos dados do pedido e baixa atômica
        try:
            # Resolução de conta: usa conta fornecida (fluxo individual) ou busca por seller_id (fluxo global)
            conta = conta or cls._conta_do_vendedor(user_id)

            # Se a conta correspondente não existir na base do sistema
            if not conta:
                msg_erro = f"ContaMarketplace não localizada para o seller_id {user_id}"
                logger.error(f"[Webhook Meli] {msg_erro} (resource: {resource})")
                event_log.status = WebhookStatusEnum.ERRO
                event_log.error_log = msg_erro
                event_log.processed_at = timezone.now()
                event_log.save(update_fields=['status', 'error_log', 'processed_at'])
                return 200, {
                    "status": "error",
                    "message": msg_erro
                }

            # Se a conta de integração estiver marcada como inativa
            if not conta.ativo:
                msg_erro = f"ContaMarketplace encontrada para o seller_id {user_id}, mas está inativa"
                logger.error(f"[Webhook Meli] {msg_erro} (resource: {resource})")
                event_log.status = WebhookStatusEnum.ERRO
                event_log.error_log = msg_erro
                event_log.processed_at = timezone.now()
                event_log.save(update_fields=['status', 'error_log', 'processed_at'])
                return 200, {
                    "status": "error",
                    "message": msg_erro
                }

            # Obtém os detalhes do pedido garantindo integridade contra injeção arbitrária (US #13 / CWE-20)
            from apps.mockar_dados.services import is_simular_rotas_mock_ativo
            order_data = None
            if confiavel and is_simular_rotas_mock_ativo() and (getattr(settings, 'DEBUG', False) or getattr(conta, 'is_mock', False)):
                order_data = payload.get('order_data')

            # Caso não esteja em modo mock local ou payload não tenha mock, consome obrigatoriamente da API oficial
            if not order_data:
                connector = conta.get_connector()
                sucesso, msg_ped, order_data = connector.obter_detalhes_pedido(resource)
                if not sucesso:
                    raise RuntimeError(f"Falha ao obter detalhes do pedido na API: {msg_ped}")

            # Extrai os itens do pedido com fallback para chaves alternativas
            order_items = order_data.get('order_items', order_data.get('items', []))
            if not order_items:
                raise ValueError(f"Pedido '{resource}' retornado sem itens em 'order_items'.")

            # Identificação da Loja rigorosamente a partir da ContaMarketplace
            loja_pedido = conta.loja

            # Baixa atômica de estoque por produto e persistência do Pedido (RF-06 / RN-05 / Tarefa 2)
            # Inicia bloco transacional estrito para as mutações de estoque e gravação do pedido
            with transaction.atomic():
                pedido_id_ext = str(
                    order_data.get('id')
                    or (resource.split('/orders/')[-1] if '/orders/' in resource else resource)
                ).strip()

                # Extração defensiva dos dados do comprador
                buyer = order_data.get('buyer')
                if not isinstance(buyer, dict):
                    buyer = {}
                comprador_nome = (
                    f"{buyer.get('first_name', '')} {buyer.get('last_name', '')}".strip()
                    or buyer.get('nickname')
                    or buyer.get('name')
                    or "Comprador Mercado Livre"
                )
                billing = buyer.get('billing_info')
                if not isinstance(billing, dict):
                    billing = {}
                comprador_doc = str(billing.get('doc_number') or buyer.get('document') or '').strip()

                # Extração e conversão segura do valor financeiro total do pedido
                total_val = order_data.get('total_amount')
                if total_val is None:
                    total_val = order_data.get('valor_total')
                if total_val is None:
                    total_val = order_data.get('paid_amount')
                valor_total = safe_decimal(total_val, Decimal('0.00'))

                # Extração do valor de frete
                shipping_data = order_data.get('shipping')
                if not isinstance(shipping_data, dict):
                    shipping_data = {}
                frete_val = order_data.get('shipping_cost')
                if frete_val is None:
                    frete_val = shipping_data.get('cost')
                if frete_val is None:
                    frete_val = order_data.get('valor_frete')
                valor_frete = safe_decimal(frete_val, Decimal('0.00'))

                # Ajuste 2: Proteção de concorrência com captura de IntegrityError no banco
                # Atualiza ou cria a entidade PedidoVenda vinculando loja, conta e comprador
                try:
                    pedido = PedidoVenda.objects.create(
                        canal_origem=CanalMarketplaceEnum.MERCADOLIVRE,
                        pedido_id_externo=pedido_id_ext,
                        loja=loja_pedido,
                        conta_marketplace=conta,
                        status_externo=str(order_data.get('status', 'paid')),
                        status=StatusPedidoEnum.PAGO,
                        comprador_nome=comprador_nome,
                        comprador_documento=comprador_doc,
                        valor_total=valor_total,
                        valor_frete=valor_frete,
                        payload_original=order_data,
                        processado_com_sucesso=True,
                    )
                # Captura colisão de concorrência detectada pela constraint única do banco
                except IntegrityError as ie:
                    logger.warning(f"[Webhook Meli] Colisão concorrente capturada por constraint de banco para pedido #{pedido_id_ext}: {ie}")
                    event_log.status = WebhookStatusEnum.IGNORADO
                    event_log.error_log = f"Notificação concorrente bloqueada por constraint de banco: Pedido #{pedido_id_ext} gravado simultaneamente."
                    event_log.processed_at = timezone.now()
                    event_log.save(update_fields=['status', 'error_log', 'processed_at'])
                    return 200, {
                        "status": "ignored",
                        "message": f"Notificação duplicada/concorrente para '{resource}'. Pedido #{pedido_id_ext} já gravado por transação concorrente."
                    }

                # Itens e baixa pela regra única de estoque (RN-05 / ADR-027)
                ProcessamentoPedidoService.registrar_itens(pedido, order_items)

                # Sucesso: atualiza log para PROCESSADO
                event_log.status = WebhookStatusEnum.PROCESSADO
                event_log.processed_at = timezone.now()
                event_log.save(update_fields=['status', 'processed_at'])

            logger.info(f"[Webhook Meli] Pedido '{resource}' processado com sucesso!")
            # Retorna 200 confirmando a conclusão do processamento
            return 200, {
                "status": "ok",
                "message": f"Pedido '{resource}' processado com sucesso com baixa atômica de estoque."
            }

        # Trata exceções não mapeadas durante a execução
        except Exception as exc:
            logger.exception(f"[Webhook Meli] Erro ao processar pedido '{resource}': {exc}")
            erro_str = f"{str(exc)}\n\nTraceback completo:\n{traceback.format_exc()}"
            # Marca o log do evento como ERRO persistindo o stack trace completo
            event_log.status = WebhookStatusEnum.ERRO
            event_log.error_log = erro_str
            event_log.processed_at = timezone.now()
            event_log.save(update_fields=['status', 'error_log', 'processed_at'])

            # Retorna status 200 com payload de erro (evita retry loops infinitos do webhook externo)
            return 200, {
                "status": "error",
                "message": f"Falha no processamento interno do pedido '{resource}'. Evento registrado como ERRO."
            }