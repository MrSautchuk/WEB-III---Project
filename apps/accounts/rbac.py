# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Módulo central de RBAC com mapeamento de todas as funcionalidades granulares do ecossistema,
          verificação de permissões persistidas em banco de dados e salvaguardas mandatórias (Doc ① §17.4 e §17.5).
POR QUE FAZ: Padroniza os papéis hierárquicos e o controle de acesso com a Matriz Funcionalidade × Perfil
             gerenciada como dado persistido e auditável.
PERMISSÕES RBAC:
  - accounts.matriz: consultar a matriz RBAC (Grupos 3 e 4, não delegável a 0 e 1); alterar é exclusivo do DEV.
  - accounts.atribuir_perfis: atribuir perfis com regras de elevação (exclusivo Grupos 3 e 4, não delegável).
  - site.tema_editar: configurar tema visual (Grupos 3 e 4 por padrão, delegável).
  - site.visibilidade_publica: alternar visibilidade pública de páginas (Grupos 3 e 4 por padrão, delegável).
MULTI-TENANCY: Matriz com escopo global por padrão (§17.6).
"""

import logging
from functools import wraps
from typing import Dict, Any, List, Optional
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.contrib.auth.mixins import AccessMixin

# Chaves das Funcionalidades Reservadas do Ecossistema (Doc ① §17.5)
logger = logging.getLogger(__name__)

FUNC_ACCOUNTS_MATRIZ = 'accounts.matriz'
FUNC_ACCOUNTS_ATRIBUIR_PERFIS = 'accounts.atribuir_perfis'
FUNC_ACCOUNTS_ALTERAR_SENHA = 'accounts.alterar_senha'
FUNC_ACCOUNTS_POLITICA_ACESSO = 'accounts.politica_acesso'
FUNC_SITE_TEMA_EDITAR = 'site.tema_editar'
FUNC_SITE_VISIBILIDADE_PUBLICA = 'site.visibilidade_publica'
FUNC_FINANCEIRO_SIMULADOR = 'financeiro.simulador_acessar'
FUNC_FINANCEIRO_TAXAS_EDITAR = 'financeiro.taxas_editar'
FUNC_FINANCEIRO_PARAMETROS_CANAIS = 'financeiro.parametros_canais'
FUNC_CORE_LOGS_VER = 'core.logs_ver'
FUNC_CORE_AUDITORIA_VER = 'core.auditoria_ver'
FUNC_CATALOGO_CATEGORIA_GERENCIAR = 'catalogo.categoria_gerenciar'
FUNC_CATALOGO_PRODUTO_VER = 'catalogo.produto_ver'
FUNC_CATALOGO_PRODUTO_CRIAR = 'catalogo.produto_criar'
FUNC_CATALOGO_PRODUTO_EDITAR = 'catalogo.produto_editar'
FUNC_CATALOGO_PRODUTO_EXCLUIR = 'catalogo.produto_excluir'
FUNC_MARKETPLACES_CONECTOR_VER = 'marketplaces.conector_ver'
FUNC_MARKETPLACES_CONECTOR_CONFIGURAR = 'marketplaces.conector_configurar'
FUNC_MARKETPLACES_SINCRONIZAR = 'marketplaces.sincronizar_manual'
FUNC_ANUNCIOS_VER = 'anuncios.anuncio_ver'
FUNC_ANUNCIOS_PUBLICAR = 'anuncios.anuncio_publicar'
FUNC_ANUNCIOS_PRECO_AJUSTAR = 'anuncios.preco_ajustar'
FUNC_PEDIDOS_VER = 'pedidos.pedido_ver'
FUNC_PEDIDOS_BAIXAR_ESTOQUE = 'pedidos.pedido_baixar_estoque'
FUNC_PEDIDOS_DECIDIR_RETIDO = 'pedidos.retido_decidir'
FUNC_CATALOGO_ESTOQUE_VIRTUAL = 'catalogo.estoque_virtual'

# Mapeamento canônico dos papéis para os números de grupos canônicos (Doc ① §17.4)
PAPEL_PARA_GRUPO = {
    'DEV': 4,
    'ADMIN': 3,
    'SUPERVISOR': 1,
    'USUARIO': 0,
}

GRUPO_PARA_PAPEL = {
    4: 'DEV',
    3: 'ADMIN',
    1: 'SUPERVISOR',
    0: 'USUARIO',
}

PAPEIS_SISTEMA = [
    {
        'codigo': 'USUARIO',
        'grupo': 0,
        'nome': 'Usuário',
        'rotulo_completo': 'Usuário (Grupo 0 / USUÁRIO)',
        'badge': 'secondary',
    },
    {
        'codigo': 'SUPERVISOR',
        'grupo': 1,
        'nome': 'Supervisor',
        'rotulo_completo': 'Supervisor (Grupo 1 / SUPERVISOR)',
        'badge': 'info',
    },
    {
        'codigo': 'ADMIN',
        'grupo': 3,
        'nome': 'Administrador',
        'rotulo_completo': 'Administrador (Grupo 3 / ADMIN)',
        'badge': 'primary',
    },
    {
        'codigo': 'DEV',
        'grupo': 4,
        'nome': 'Desenvolvedor',
        'rotulo_completo': 'Desenvolvedor (Grupo 4 / DEV / SUPERUSER)',
        'badge': 'danger',
    },
]

# Catálogo completo e granular das 26 funcionalidades agrupadas por blocos temáticos correlatos
CATALOGO_FUNCIONALIDADES_RBAC: List[Dict[str, Any]] = [
    {
        'modulo': 'Aparência & Identidade Visual',
        'slug_modulo': 'aparencia',
        'icone': 'bi-palette',
        'funcionalidades': [
            {
                'codigo': 'site.tema_editar',
                'nome': 'Personalizar Tema & Cores',
                'descricao': 'Alternar presets e personalizar as 3 cores no modelo T10.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'site.visibilidade_publica',
                'nome': 'Visibilidade Pública',
                'descricao': 'Alternar entre Landing Page e Login na rota raiz /. Vale para o sistema inteiro.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': False, 'DEV': True},
                'delegavel': False,
            },
        ]
    },
    {
        'modulo': 'Governança & Identidade',
        'slug_modulo': 'governanca',
        'icone': 'bi-shield-lock',
        'funcionalidades': [
            {
                'codigo': 'accounts.matriz',
                'nome': 'Matriz RBAC',
                'descricao': 'Consultar a Matriz RBAC. Alterar é exclusivo do Desenvolvedor.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': True, 'DEV': True},
                'delegavel': False,  # Salvaguarda: NUNCA delegável a perfis operacionais (Grupos 0 e 1)
            },
            {
                'codigo': 'accounts.atribuir_perfis',
                'nome': 'Atribuir Perfis Hierárquicos',
                'descricao': 'Criar/editar usuários e definir papéis hierárquicos.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': True, 'DEV': True},
                'delegavel': False,  # Salvaguarda: NUNCA delegável a perfis operacionais (Grupos 0 e 1)
            },
            {
                'codigo': 'accounts.alterar_senha',
                'nome': 'Redefinir Credenciais de Acesso',
                'descricao': 'Gerar senha temporária e revogar a 2FA de usuários subordinados.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'accounts.politica_acesso',
                'nome': 'Segurança do Acesso',
                'descricao': 'Definir o tempo máximo de login e de inatividade de todas as lojas.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': False, 'DEV': True},
                'delegavel': False,
            },
        ]
    },
    {
        'modulo': 'Tenancy (Lojas)',
        'slug_modulo': 'tenancy',
        'icone': 'bi-shop',
        'funcionalidades': [
            {
                'codigo': 'tenancy.loja_ver',
                'nome': 'Consultar Lojas',
                'descricao': 'Consultar lista e detalhes de lojas/tenants.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': False, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'tenancy.loja_criar',
                'nome': 'Cadastrar Novas Lojas',
                'descricao': 'Cadastrar novas lojas/tenants.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': False, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'tenancy.loja_editar',
                'nome': 'Configurar Parâmetros de Lojas',
                'descricao': 'Configurar parâmetros de lojas existentes.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': False, 'DEV': True},
                'delegavel': True,
            },
        ]
    },
    {
        'modulo': 'Catálogo & Estoque',
        'slug_modulo': 'catalogo',
        'icone': 'bi-boxes',
        'funcionalidades': [
            {
                'codigo': 'catalogo.categoria_gerenciar',
                'nome': 'Gerenciar Categorias',
                'descricao': 'Criar e editar categorias. Excluir é restrito a gestores (RN-09).',
                'padrao': {'USUARIO': True, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'catalogo.produto_ver',
                'nome': 'Visualizar Produtos & Custos',
                'descricao': 'Listar categorias e produtos e ver seus detalhes.',
                'padrao': {'USUARIO': True, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'catalogo.produto_criar',
                'nome': 'Cadastrar Produtos',
                'descricao': 'Cadastrar produtos. O Usuário cadastra sem preço e sem estoque (RN-09).',
                'padrao': {'USUARIO': True, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'catalogo.produto_editar',
                'nome': 'Editar Produtos & Preços',
                'descricao': 'Editar dados do produto e ajustar estoque. O Usuário não altera preço nem ajusta estoque (RN-09).',
                'padrao': {'USUARIO': True, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'catalogo.produto_excluir',
                'nome': 'Excluir Produtos',
                'descricao': 'Remover produtos do catálogo.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'catalogo.estoque_virtual',
                'nome': 'Definir Estoque Virtual',
                'descricao': 'Escolher os SKUs que aceitam a venda feita antes de o canal encerrar. Decisão do ADMIN da loja.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
        ]
    },
    {
        'modulo': 'Marketplaces & Conectores',
        'slug_modulo': 'marketplaces',
        'icone': 'bi-diagram-3',
        'funcionalidades': [
            {
                'codigo': 'marketplaces.conector_ver',
                'nome': 'Visualizar Canais Integrados',
                'descricao': 'Visualizar canais integrados (Mercado Livre, etc.).',
                'padrao': {'USUARIO': False, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'marketplaces.conector_configurar',
                'nome': 'Configurar Credenciais & Conectores',
                'descricao': 'Gerenciar credenciais OAuth2, segredos e webhooks.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'marketplaces.sincronizar_manual',
                'nome': 'Disparar Sincronização Manual',
                'descricao': 'Disparar rotinas manuais de sincronização de catálogo/estoque.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
        ]
    },
    {
        'modulo': 'Anúncios',
        'slug_modulo': 'anuncios',
        'icone': 'bi-megaphone',
        'funcionalidades': [
            {
                'codigo': 'anuncios.anuncio_ver',
                'nome': 'Consultar Anúncios & SKUs',
                'descricao': 'Consultar anúncios e mapeamentos de SKUs.',
                'padrao': {'USUARIO': True, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'anuncios.anuncio_publicar',
                'nome': 'Publicar e Gerenciar Anúncios',
                'descricao': 'Publicar, pausar ou reativar anúncios.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'anuncios.preco_ajustar',
                'nome': 'Ajustar Precificação nos Canais',
                'descricao': 'Alterar o preço de um anúncio ou publicá-lo com preço diferente do produto.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
        ]
    },
    {
        'modulo': 'Pedidos & Expedição',
        'slug_modulo': 'pedidos',
        'icone': 'bi-receipt',
        'funcionalidades': [
            {
                'codigo': 'pedidos.pedido_ver',
                'nome': 'Visualizar Pedidos & Vendas',
                'descricao': 'Visualizar lista de pedidos e histórico de vendas.',
                'padrao': {'USUARIO': True, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'pedidos.pedido_baixar_estoque',
                'nome': 'Registrar Baixa Pontual de Estoque',
                'descricao': 'Registrar baixa pontual de estoque, como avaria ou perda.',
                'padrao': {'USUARIO': True, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'pedidos.retido_decidir',
                'nome': 'Decidir Pedidos Retidos',
                'descricao': 'Aceitar, atender ou cancelar o pedido vendido sem estoque.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
        ]
    },
    {
        'modulo': 'Precificação & Parâmetros Financeiros',
        'slug_modulo': 'financeiro',
        'icone': 'bi-calculator',
        'funcionalidades': [
            {
                'codigo': 'financeiro.simulador_acessar',
                'nome': 'Acessar Simulador Financeiro',
                'descricao': 'Acessar calculadora de margens, markups e ponto de equilíbrio.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'financeiro.taxas_editar',
                'nome': 'Configurar Taxas das Lojas',
                'descricao': 'Configurar alíquotas fiscais, custo de embalagem, margem mínima e custos fixos.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'financeiro.parametros_canais',
                'nome': 'Configurar Parâmetros dos Marketplaces',
                'descricao': 'Configurar tabelas de comissões, piso de frete grátis e tarifas por canal.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
        ]
    },
    {
        'modulo': 'Telemetria, Logs e Ferramentas',
        'slug_modulo': 'core',
        'icone': 'bi-cpu',
        'funcionalidades': [
            {
                'codigo': 'core.logs_ver',
                'nome': 'Consultar Logs de Integração',
                'descricao': 'Consultar telemetria e sincronização multicanal de estoque e preços.',
                'padrao': {'USUARIO': True, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'core.auditoria_ver',
                'nome': 'Consultar Logs de Auditoria',
                'descricao': 'Consultar histórico de eventos, alterações cadastrais e governança RBAC.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': True, 'ADMIN': True, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'core.mockar_dados',
                'nome': 'Gerador de Dados Mock',
                'descricao': 'Executar gerador de dados mock (restrito a ambientes de desenvolvimento/teste).',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': False, 'DEV': True},
                'delegavel': True,
            },
            {
                'codigo': 'core.testes_executar',
                'nome': 'Painel e Execução de Testes',
                'descricao': 'Visualizar status e disparar testes de integração.',
                'padrao': {'USUARIO': False, 'SUPERVISOR': False, 'ADMIN': False, 'DEV': True},
                'delegavel': True,
            },
        ]
    },
]

# Dicionário indexado de funcionalidades para busca O(1)
# Teto por funcionalidade: papéis que PODEM receber a permissão. A matriz restringe qualquer perfil, mas não concede acima do teto.
# Funcionalidade ausente deste mapa pode ser concedida a qualquer perfil.
_SO_DEV = frozenset({'DEV'})
_ADMINISTRACAO = frozenset({'ADMIN', 'DEV'})
_GESTAO = frozenset({'SUPERVISOR', 'ADMIN', 'DEV'})
TETO_FUNCIONALIDADES: Dict[str, frozenset] = {
    # Governança e contas: SUPERVISOR e USUARIO nunca administram outros usuários (regras §3.4)
    'accounts.matriz': _ADMINISTRACAO,
    'accounts.atribuir_perfis': _ADMINISTRACAO,
    'accounts.alterar_senha': _ADMINISTRACAO,
    'accounts.politica_acesso': _SO_DEV,         # vale para todas as lojas
    'site.visibilidade_publica': _SO_DEV,         # vale para todas as lojas
    # Lojas: operação exclusiva do DEV (RN-07); a listagem mostra todas as lojas
    'tenancy.loja_ver': _SO_DEV,
    'tenancy.loja_criar': _SO_DEV,
    'tenancy.loja_editar': _SO_DEV,
    # Ações vedadas ao USUARIO pela matriz de regras de negócio (§3.3 e RN-09)
    'catalogo.produto_excluir': _GESTAO,
    'catalogo.estoque_virtual': _ADMINISTRACAO,   # quais SKUs vendem sem saldo é decisão do ADMIN da loja (ADR-027)
    'pedidos.retido_decidir': _GESTAO,
    'anuncios.anuncio_publicar': _GESTAO,
    'anuncios.preco_ajustar': _GESTAO,
    'marketplaces.sincronizar_manual': _GESTAO,
    # Credenciais de integração (regras §3.3)
    'marketplaces.conector_configurar': _ADMINISTRACAO,
    # Ferramentas de desenvolvimento
    'core.mockar_dados': _SO_DEV,
    'core.testes_executar': _SO_DEV,
}


def pode_ser_concedida(codigo_funcionalidade: str, papel: str) -> bool:
    """Informa se a matriz pode conceder a funcionalidade ao papel, respeitando o teto fixo."""
    teto = TETO_FUNCIONALIDADES.get(codigo_funcionalidade)
    return teto is None or papel in teto


MAPA_FUNCIONALIDADES: Dict[str, Dict[str, Any]] = {}
for _bloco in CATALOGO_FUNCIONALIDADES_RBAC:
    for _func in _bloco['funcionalidades']:
        MAPA_FUNCIONALIDADES[_func['codigo']] = {
            'nome': _func['nome'],
            'descricao': _func['descricao'],
            'modulo': _bloco['modulo'],
            'slug_modulo': _bloco['slug_modulo'],
            'padrao': _func['padrao'],
            'delegavel': _func['delegavel'],
        }

# Retrocompatibilidade com FUNCIONALIDADES_RESERVADAS legadas
FUNCIONALIDADES_RESERVADAS = {
    FUNC_ACCOUNTS_MATRIZ: {
        'nome': 'Ver e editar a matriz RBAC',
        'padrao_grupos': [3, 4],
        'delegavel': False,
    },
    FUNC_ACCOUNTS_ATRIBUIR_PERFIS: {
        'nome': 'Atribuir perfis hierárquicos',
        'padrao_grupos': [3, 4],
        'delegavel': False,
    },
    FUNC_SITE_TEMA_EDITAR: {
        'nome': 'Alterar o tema do sistema',
        'padrao_grupos': [3, 4],
        'delegavel': True,
    },
    FUNC_SITE_VISIBILIDADE_PUBLICA: {
        'nome': 'Ativar/desativar as páginas públicas',
        'padrao_grupos': [4],
        'delegavel': False,
    },
}

# Cache local em memória para minimizar consultas repetitivas de banco na mesma requisição
_CACHE_REGRAS_RBAC: Optional[Dict[str, bool]] = None


def invalidar_cache_rbac():
    """Invalida o cache em memória das regras RBAC após alterações na matriz."""
    global _CACHE_REGRAS_RBAC
    _CACHE_REGRAS_RBAC = None


def get_grupo_usuario(user) -> int:
    """Retorna o nível de grupo numérico do usuário (0 a 4) conforme Doc ① §17.4."""
    if not user or not user.is_authenticated:
        return -1
    if user.is_superuser:
        return 4
    perfil = getattr(user, 'perfil', None)
    if perfil:
        papel = getattr(perfil, 'papel', None)
        return PAPEL_PARA_GRUPO.get(papel, 0)
    return 0


def get_padrao_funcionalidade(codigo_funcionalidade: str, papel: str) -> bool:
    """Retorna a concessão padrão canônica definida no catálogo para o papel."""
    if papel == 'DEV':
        return True
    func_meta = MAPA_FUNCIONALIDADES.get(codigo_funcionalidade)
    if func_meta:
        return bool(func_meta['padrao'].get(papel, False))
    return False


def tem_funcionalidade(user, codigo_funcionalidade: str) -> bool:
    """
    O QUE FAZ: Avalia se o usuário possui acesso à funcionalidade solicitada.
    POR QUE FAZ: Fonte única para checagem no backend, visibilidade de menus e templates (Doc ① §17.4 e §17.5).
    FONTE DE DADOS: Consulta RegraRBAC persistida no banco; se não cadastrada, utiliza o padrão canônico do catálogo.
    """
    if not user or not user.is_authenticated:
        return False

    # Superusuários nativos e perfil DEV (Grupo 4) possuem acesso total
    if user.is_superuser:
        return True

    grupo = get_grupo_usuario(user)
    if grupo == 4:
        return True

    perfil = getattr(user, 'perfil', None)
    papel = getattr(perfil, 'papel', 'USUARIO') if perfil else 'USUARIO'

    # Teto fixo: nenhum valor gravado na matriz concede acima dele
    if not pode_ser_concedida(codigo_funcionalidade, papel):
        return False

    # Consulta a regra gravada; em falha de leitura, nega (não supõe um acesso que pode ter sido retirado)
    try:
        from apps.accounts.models import RegraRBAC
        regra = RegraRBAC.objects.filter(funcionalidade=codigo_funcionalidade, papel=papel).first()
    except DatabaseError:
        logger.exception("Falha ao ler a matriz RBAC; acesso negado a %s", codigo_funcionalidade)
        return False
    if regra is not None:
        return regra.concedido

    # Sem regra gravada, vale o padrão do catálogo
    return get_padrao_funcionalidade(codigo_funcionalidade, papel)


def funcionalidades_do_usuario(user) -> Dict[str, bool]:
    """
    O QUE FAZ: Devolve todas as funcionalidades do catálogo e se o usuário possui cada uma, com uma só consulta ao banco.
    POR QUE FAZ: Menus e botões usam a mesma decisão de `tem_funcionalidade`, sem uma consulta por item.
    """
    if not user or not user.is_authenticated:
        return {codigo: False for codigo in MAPA_FUNCIONALIDADES}
    if get_grupo_usuario(user) == 4:
        return {codigo: True for codigo in MAPA_FUNCIONALIDADES}

    perfil = getattr(user, 'perfil', None)
    papel = getattr(perfil, 'papel', 'USUARIO') if perfil else 'USUARIO'
    try:
        from apps.accounts.models import RegraRBAC
        gravadas = dict(RegraRBAC.objects.filter(papel=papel).values_list('funcionalidade', 'concedido'))
    except DatabaseError:
        logger.exception("Falha ao ler a matriz RBAC; menus e botões ocultos")
        return {codigo: False for codigo in MAPA_FUNCIONALIDADES}
    return {
        codigo: pode_ser_concedida(codigo, papel)
        and gravadas.get(codigo, get_padrao_funcionalidade(codigo, papel))
        for codigo in MAPA_FUNCIONALIDADES
    }


def pode_editar_matriz(user) -> bool:
    """
    O QUE FAZ: Informa se o usuário pode alterar a matriz RBAC. Só o DEV pode.
    POR QUE FAZ: A matriz é única para todas as lojas; a mudança feita pelo ADMIN de uma afetaria as demais.
    """
    return get_grupo_usuario(user) == 4


def validar_alteracao_matriz(autor, funcionalidade: str, papel: str, concedido: bool) -> tuple[bool, str]:
    """
    O QUE FAZ: Aplica as salvaguardas mandatórias do Doc ① §17.4 antes de salvar qualquer alternância de switch.
    REGRAS DE SALVAGUARDA:
      1. accounts.matriz e accounts.atribuir_perfis não podem ser concedidos a perfis operacionais (Grupos 0 e 1).
      2. Só o Desenvolvedor (Grupo 4) altera a matriz; o Administrador apenas consulta.
      3. A coluna do Desenvolvedor (Grupo 4) tem permissões ativas e fixas para evitar auto-bloqueio acidental.
      4. Nenhuma permissão é concedida a um perfil acima do teto definido em TETO_FUNCIONALIDADES.
    """
    if not autor or not autor.is_authenticated:
        return False, "Usuário não autenticado."

    if not pode_editar_matriz(autor):
        return False, "Acesso negado: apenas o Desenvolvedor pode alterar a Matriz RBAC."

    # Salvaguarda 3: Desenvolvedor (Grupo 4) não pode ter permissões revogadas no sistema
    if papel == 'DEV':
        return False, "As permissões da coluna do Desenvolvedor (Grupo 4) são fixas e protegidas contra bloqueio acidental."

    # Salvaguarda 1: accounts.matriz e accounts.atribuir_perfis NUNCA delegáveis a 0 e 1
    if funcionalidade in [FUNC_ACCOUNTS_MATRIZ, FUNC_ACCOUNTS_ATRIBUIR_PERFIS]:
        if papel in ['USUARIO', 'SUPERVISOR'] and concedido:
            return False, "Salvaguarda de Segurança (Doc ① §17.4): As permissões de governança (accounts.matriz e accounts.atribuir_perfis) não podem ser delegadas a perfis operacionais."

    # Verifica se a funcionalidade é válida no catálogo
    if funcionalidade not in MAPA_FUNCIONALIDADES:
        return False, f"Funcionalidade desconhecida: '{funcionalidade}'."

    # Salvaguarda 4: a matriz não concede acima do teto fixo da funcionalidade
    if concedido and not pode_ser_concedida(funcionalidade, papel):
        return False, "Esta permissão não pode ser concedida a este perfil: o limite é fixo pelas regras de negócio."

    return True, ""


class RBACFuncionalidadeRequiredMixin(AccessMixin):
    """Mixin para CBVs que exige determinada funcionalidade do RBAC."""
    funcionalidade_requerida = None

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if self.funcionalidade_requerida and not tem_funcionalidade(request.user, self.funcionalidade_requerida):
            raise PermissionDenied(f"Acesso negado: funcionalidade '{self.funcionalidade_requerida}' necessária.")

        return super().dispatch(request, *args, **kwargs)


def require_funcionalidade(codigo_funcionalidade: str):
    """Decorador de função para validação RBAC de views."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                from django.shortcuts import redirect
                from django.conf import settings
                return redirect(f"{settings.LOGIN_URL}?next={request.path}")
            if not tem_funcionalidade(request.user, codigo_funcionalidade):
                raise PermissionDenied(f"Acesso negado: funcionalidade '{codigo_funcionalidade}' necessária.")
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator
