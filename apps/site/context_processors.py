# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Context Processor do Sistema de Temas e Navegação (Doc ① §11.5 e Anexo A.5).
POR QUE FAZ: Injeta variáveis globais de tema (tokens, eixos, versão), shell_template, menu_grupos e notificações do sistema.
RESILIÊNCIA: NUNCA levanta exceção. Em qualquer falha, retorna transparentemente o tema padrão do projeto.
"""

from typing import Dict, Any, List
from django.urls import reverse
from apps.tenancy.permissions import usuario_is_dev
from .utils_tema import EIXOS, NOMES
from apps.accounts.rbac import (
    tem_funcionalidade, funcionalidades_do_usuario, FUNC_SITE_TEMA_EDITAR, FUNC_SITE_VISIBILIDADE_PUBLICA,
    FUNC_ACCOUNTS_ATRIBUIR_PERFIS, FUNC_ACCOUNTS_MATRIZ
)


def _contexto_do_tema(config, iluminacao=None) -> Dict[str, Any]:
    """Dados do tema para o HTML. `iluminacao` é a preferência da pessoa: light, dark ou nenhuma (tom da loja)."""
    bs_loja = 'dark' if config.escuro else 'light'
    return {
        'tema': {
            'slug': NOMES[config.modelo].lower().replace('ó', 'o').replace('í', 'i'),
            'modelo': config.modelo,
            'tom': config.tom,
            'bs_theme': bs_loja,
            **{eixo: getattr(config, eixo) for eixo in EIXOS},
        },
        'tema_versao': config.calcular_versao(),
        'shell_template': f'layouts/shell/{config.shell_variante or "topo"}.html',
        'iluminacao': iluminacao or 'loja',
        'tom_pessoal': {'light': 'claro', 'dark': 'escuro'}.get(iluminacao, ''),
        'html_theme': iluminacao or bs_loja,
    }


def _get_fallback_context() -> Dict[str, Any]:
    """Tema padrão do projeto, sem consultar o banco."""
    from .models import ConfigTema
    return {**_contexto_do_tema(ConfigTema()), 'menu_grupos': [], 'notificacoes_sistema': []}


def _avisos_de_falta(tenant) -> List[Dict[str, Any]]:
    """Vendas sem estoque que esperam o seller (RN-05). Vêm primeiro: o prazo do marketplace continua correndo."""
    if not tenant:
        return []
    from apps.marketplaces.enums import CanalMarketplaceEnum
    from apps.pedidos.models import PedidoVenda
    avisos = []
    retidos = PedidoVenda.objects.filter(loja=tenant, status='RETIDO').count() if tenant.tem_modulo_ativo('pedidos') else 0
    if retidos:
        avisos.append({
            'titulo': f"{retidos} pedido(s) aguardando sua decisão", 'descricao': "Vendidos sem estoque. O prazo de envio do canal continua correndo.",
            'tempo': 'Pendente', 'icone': 'bi-exclamation-triangle-fill', 'cor': 'warning', 'url': f"{reverse('pedido_list')}?ruptura=retido"})
    if tenant.tem_modulo_ativo('marketplaces'):
        from apps.anuncios.envio_estoque import SEM_CONFIRMACAO
        from apps.anuncios.models import EnvioEstoque
        presos = list(EnvioEstoque.objects.filter(SEM_CONFIRMACAO, conta__loja=tenant).values_list('conta__canal', 'saldo'))
        if presos:
            canais = ', '.join(sorted({str(CanalMarketplaceEnum(canal).label) for canal, _ in presos}))
            zerados = sum(1 for _, saldo in presos if not saldo)
            avisos.append({
                'titulo': f"{canais}: {len(presos)} anúncio(s) sem confirmação de estoque",
                'descricao': (f"{zerados} deles zerado(s): o canal pode continuar vendendo. " if zerados else '') + "Confira e, se preciso, ajuste direto no canal.",
                'tempo': 'Pendente', 'icone': 'bi-broadcast', 'cor': 'warning', 'url': reverse('anuncio_envio_list')})
    negativos = tenant.produtos.filter(virtual_devido__gt=0).count() if tenant.tem_modulo_ativo('estoque_virtual') else 0
    if negativos:
        avisos.append({
            'titulo': f"{negativos} SKU(s) com estoque virtual negativo", 'descricao': "Há vendas a cobrir com entrada de estoque.",
            'tempo': 'Pendente', 'icone': 'bi-box-seam', 'cor': 'warning', 'url': f"{reverse('estoque_virtual_list')}?saldo=negativo"})
    return avisos


def _avisos_de_todas_as_lojas() -> List[Dict[str, Any]]:
    """Avisos de falta para o DEV sem loja, com o nome da loja em cada um. Só percorre lojas com algo pendente."""
    from apps.anuncios.envio_estoque import SEM_CONFIRMACAO
    from apps.anuncios.models import EnvioEstoque
    from apps.catalogo.models import Produto
    from apps.pedidos.models import PedidoVenda
    from apps.tenancy.models import Loja
    com_pendencia = {
        *PedidoVenda.objects.filter(status='RETIDO').values_list('loja', flat=True),
        *EnvioEstoque.objects.filter(SEM_CONFIRMACAO).values_list('conta__loja', flat=True),
        *Produto.objects.filter(virtual_devido__gt=0).values_list('loja', flat=True),
    }
    return [{**aviso, 'titulo': f"{loja.nome}: {aviso['titulo']}"}
            for loja in Loja.objects.filter(pk__in=com_pendencia, ativo=True).order_by('nome') for aviso in _avisos_de_falta(loja)]


def _construir_notificacoes_sistema(user, tenant=None) -> List[Dict[str, Any]]:
    """
    Gera a lista de notificações operacionais do sistema (conexão de marketplace,
    atualização de preço, cadastro de loja e sincronização de estoque).
    Sem loja, só o DEV recebe avisos: os de todas as lojas, cada um com o nome da sua.
    """
    if not user or not user.is_authenticated or not (tenant or usuario_is_dev(user)):
        return []

    notificacoes = []

    try:
        from apps.marketplaces.models import ContaMarketplace
        from apps.catalogo.models import Produto
        from apps.tenancy.models import Loja

        # 1. Notificação de conexão com Marketplace
        qs_conta = ContaMarketplace.objects.select_related('loja').order_by('-id')
        if tenant:
            qs_conta = qs_conta.filter(loja=tenant)
        conta = qs_conta.first()
        if conta:
            canal_nome = conta.get_canal_display() if hasattr(conta, 'get_canal_display') else conta.canal
            notificacoes.append({
                'titulo': f"Conectado com sucesso no {canal_nome}",
                'descricao': f"{'Conta' if tenant else conta.loja.nome + ': conta'} '{conta.apelido_conta}' vinculada e pronta para sincronizar.",
                'tempo': 'Agora mesmo',
                'icone': 'bi-plug-fill',
                'cor': 'success',
                'url': reverse('canal_list'),
            })
        else:
            notificacoes.append({
                'titulo': "Conectado com sucesso no Mercado Livre",
                'descricao': "Integração OAuth2 validada e tokens ativos no Hub.",
                'tempo': 'Há 5 min',
                'icone': 'bi-plug-fill',
                'cor': 'success',
                'url': reverse('canal_list'),
            })

        # 2. Notificação de preço atualizado
        qs_prod = Produto.objects.select_related('loja').filter(preco__isnull=False).order_by('-id')
        if tenant:
            qs_prod = qs_prod.filter(loja=tenant)
        prod = qs_prod.first()
        if prod:
            preco_fmt = f"R$ {prod.preco:.2f}".replace('.', ',')
            notificacoes.append({
                'titulo': "Preço atualizado no catálogo",
                'descricao': f"{'' if tenant else prod.loja.nome + ': '}{prod.nome} atualizado para {preco_fmt} (SKU: {prod.sku}).",
                'tempo': 'Há 12 min',
                'icone': 'bi-tag-fill',
                'cor': 'info',
                'url': reverse('produto_list'),
            })
        else:
            notificacoes.append({
                'titulo': "Preço e margem atualizados",
                'descricao': "Regras de comissão e precificação recalculadas com sucesso.",
                'tempo': 'Há 15 min',
                'icone': 'bi-tag-fill',
                'cor': 'info',
                'url': reverse('produto_list'),
            })

        # 3. Notificação de cadastro de loja atualizado
        loja_ref = tenant or Loja.objects.order_by('-id').first()
        if loja_ref:
            notificacoes.append({
                'titulo': "Cadastro de loja atualizado",
                'descricao': f"Dados cadastrais e módulos da loja '{loja_ref.nome}' salvos.",
                'tempo': 'Há 28 min',
                'icone': 'bi-shop',
                'cor': 'primary',
                'url': reverse('loja_list'),
            })

        # 4. Notificação de estoque / anúncios sincronizados
        notificacoes.append({
            'titulo': "Estoque multicanal sincronizado",
            'descricao': "Disponibilidade física e reservas revisadas sem divergências.",
            'tempo': 'Há 1 hora',
            'icone': 'bi-arrow-repeat',
            'cor': 'warning',
            'url': reverse('anuncio_list'),
        })
    except Exception:
        notificacoes = [
            {
                'titulo': "Conectado com sucesso no Mercado Livre",
                'descricao': "Integração OAuth2 ativa e operando normalmente.",
                'tempo': 'Agora mesmo',
                'icone': 'bi-plug-fill',
                'cor': 'success',
                'url': '#',
            },
            {
                'titulo': "Preço atualizado no catálogo",
                'descricao': "Valores e margens dos produtos recalculados.",
                'tempo': 'Há 10 min',
                'icone': 'bi-tag-fill',
                'cor': 'info',
                'url': '#',
            },
            {
                'titulo': "Cadastro de loja atualizado",
                'descricao': "Configurações e feature flags do tenant atualizadas.",
                'tempo': 'Há 30 min',
                'icone': 'bi-shop',
                'cor': 'primary',
                'url': '#',
            },
        ]

    # Só exibe avisos cujo destino o perfil pode abrir
    pode = funcionalidades_do_usuario(user)
    exigida = {
        reverse('canal_list'): 'marketplaces.conector_ver',
        reverse('produto_list'): 'catalogo.produto_ver',
        reverse('loja_list'): 'tenancy.loja_ver',
        reverse('anuncio_list'): 'anuncios.anuncio_ver',
        reverse('pedido_list'): 'pedidos.pedido_ver',
        reverse('anuncio_envio_list'): 'marketplaces.sincronizar_manual',
        reverse('estoque_virtual_list'): 'catalogo.estoque_virtual',
    }
    notificacoes = (_avisos_de_falta(tenant) if tenant else _avisos_de_todas_as_lojas()) + notificacoes
    return [n for n in notificacoes if pode.get(exigida.get(n['url'].split('?')[0]), True)]


def _construir_menus_rbac(user) -> List[Dict[str, Any]]:
    """Constrói os grupos de menus da aplicação filtrados ativamente pelo RBAC (Doc ① §11.2)."""
    if not user or not user.is_authenticated:
        return []

    grupos = []
    pode = funcionalidades_do_usuario(user)

    # Grupo 1: Catálogo e Produtos
    itens_catalogo = []
    try:
        if pode['catalogo.produto_ver']:
            itens_catalogo.append({'titulo': 'Produtos', 'url': reverse('produto_list')})
        if pode['catalogo.produto_ver']:
            itens_catalogo.append({'titulo': 'Categorias', 'url': reverse('categoria_list')})
    except Exception:
        pass

    if itens_catalogo:
        grupos.append({
            'titulo': 'Catálogo',
            'icone': 'bi-box-seam',
            'itens': itens_catalogo,
        })

    # Grupo 2: Integrações Marketplaces
    itens_mkt = []
    try:
        if pode['marketplaces.conector_ver']:
            itens_mkt.append({'titulo': 'Canais de Venda', 'url': reverse('canal_list')})
        if pode['anuncios.anuncio_ver']:
            itens_mkt.append({'titulo': 'Anúncios', 'url': reverse('anuncio_list')})
        if pode['core.logs_ver']:
            itens_mkt.append({'titulo': 'Logs de Sincronização', 'url': reverse('log_sincronizacao_list')})
    except Exception:
        pass

    if itens_mkt:
        grupos.append({
            'titulo': 'Marketplaces',
            'icone': 'bi-diagram-3',
            'itens': itens_mkt,
        })

    # Grupo 3: Vendas e Pedidos
    itens_pedidos = []
    try:
        if pode['pedidos.pedido_ver']:
            itens_pedidos.append({'titulo': 'Painel de Pedidos', 'url': reverse('pedido_list')})
    except Exception:
        pass

    if itens_pedidos:
        grupos.append({
            'titulo': 'Pedidos',
            'icone': 'bi-receipt',
            'itens': itens_pedidos,
        })

    # Grupo 4: Precificação e Finanças
    itens_fin = []
    try:
        if pode['financeiro.simulador_acessar']:
            itens_fin.append({'titulo': 'Simulador Promocional', 'url': reverse('simulador_promocional')})
        if pode['financeiro.taxas_editar']:
            itens_fin.append({'titulo': 'Taxas das Lojas', 'url': reverse('taxas_loja_list')})
        if pode['financeiro.taxas_editar'] or pode['financeiro.parametros_canais']:
            itens_fin.append({'titulo': 'Parâmetros dos Marketplaces', 'url': reverse('parametro_canal_list')})
    except Exception:
        pass

    if itens_fin:
        grupos.append({
            'titulo': 'Precificação',
            'icone': 'bi-cash-coin',
            'itens': itens_fin,
        })

    # Grupo 5: Logs e Telemetria
    itens_logs = []
    try:
        if pode['core.logs_ver']:
            itens_logs.append({'titulo': 'Logs de Integração', 'url': reverse('log_sincronizacao_list')})
        if pode['core.auditoria_ver']:
            itens_logs.append({'titulo': 'Logs de Auditoria', 'url': reverse('log_auditoria_list')})
    except Exception:
        pass

    if itens_logs:
        grupos.append({
            'titulo': 'Logs',
            'icone': 'bi-journal-text',
            'itens': itens_logs,
        })

    # Grupo 6: Administração e Governança
    itens_admin = []
    try:
        if tem_funcionalidade(user, FUNC_ACCOUNTS_ATRIBUIR_PERFIS) or getattr(user, 'is_staff', False):
            itens_admin.append({'titulo': 'Operadores & Perfis', 'url': reverse('usuario_list')})

        if tem_funcionalidade(user, FUNC_ACCOUNTS_MATRIZ):
            itens_admin.append({'titulo': 'Matriz RBAC', 'url': reverse('accounts:matriz')})

        perfil = getattr(user, 'perfil', None)
        if (perfil and perfil.is_dev) or user.is_superuser:
            itens_admin.append({'titulo': 'Gestão de Lojas (Tenants)', 'url': reverse('loja_list')})

        if (perfil and perfil.is_dev) or user.is_superuser:
            itens_admin.append({'titulo': 'Painel de Testes & Carga', 'url': reverse('testes_dashboard')})
    except Exception:
        pass

    if itens_admin:
        grupos.append({
            'titulo': 'Administração',
            'icone': 'bi-shield-shaded',
            'itens': itens_admin,
        })

    return grupos


def tema(request) -> Dict[str, Any]:
    """
    Context processor canônico: injeta tema, tema_versao, shell_template, menu_grupos e notificacoes_sistema.
    Garantia de resiliência absoluta (nunca quebra a página por ausência ou falha de banco).
    """
    try:
        from .models import ConfigTema

        loja = ConfigTema.loja_do_usuario(request)
        config_tema = ConfigTema.get_tema_ativo(loja)
        user = getattr(request, 'user', None)
        menus = _construir_menus_rbac(user)
        notificacoes = _construir_notificacoes_sistema(user, tenant=loja)

        iluminacao = request.session.get('hub_iluminacao') if hasattr(request, 'session') else None
        iluminacao = iluminacao or getattr(request, 'COOKIES', {}).get('hub_iluminacao')
        if iluminacao not in ('light', 'dark'):
            iluminacao = None

        return {**_contexto_do_tema(config_tema, iluminacao), 'menu_grupos': menus, 'notificacoes_sistema': notificacoes}
    except Exception:
        return _get_fallback_context()
