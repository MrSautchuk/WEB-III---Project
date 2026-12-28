# Os códigos foram gerados com auxilio de I.A.
"""
O QUE FAZ: Disponibiliza em todos os templates o dicionário `rbac`, com as permissões do usuário na matriz.
POR QUE FAZ: Menus e botões seguem a mesma decisão aplicada pelo servidor. Esconder é conforto; quem barra é a view.
USO: o ponto do código vira sublinhado, ex.: `{% if rbac.catalogo_produto_criar %}`.
"""

from django.utils.functional import SimpleLazyObject

from .rbac import funcionalidades_do_usuario


def permissoes_rbac(request):
    """Injeta `rbac`, avaliado somente quando o template o utiliza."""
    def montar():
        permissoes = funcionalidades_do_usuario(getattr(request, 'user', None))
        return {codigo.replace('.', '_'): concedido for codigo, concedido in permissoes.items()}
    return {'rbac': SimpleLazyObject(montar)}
