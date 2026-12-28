# Os códigos foram gerados com auxilio de I.A.
"""Recebe do navegador os avisos do que a CSP bloqueou (cabeçalho de segurança.md, §3.4). Só registra em log."""
import json
import logging
from urllib.parse import urlsplit

from django.contrib.auth.decorators import login_not_required
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .ratelimit import bloqueio_restante, registrar_falha
from .rede import rede_cliente

logger = logging.getLogger(__name__)
TIPOS = ('application/csp-report', 'application/reports+json')
TAMANHO_MAXIMO = 16 * 1024
LIMITE = (60, 60)


def _limpar(valor) -> str:
    """Sem query string (pode ter dados pessoais) e sem quebra de linha (não forja entrada de log)."""
    partes = urlsplit(str(valor or '')[:500])
    texto = f'{partes.scheme}://{partes.netloc}{partes.path}' if partes.netloc else partes.path or partes.scheme
    return ''.join(c for c in texto if c.isprintable())[:200]


# Exceção ao CSRF (Doc ① §13.3): o navegador envia o relatório sem token, e a rota não altera estado
@login_not_required
@csrf_exempt
@require_POST
def relatorio_csp(request):
    if request.content_type not in TIPOS:
        return HttpResponse(status=415)
    try:
        tamanho = int(request.META.get('CONTENT_LENGTH') or 0)
    except ValueError:
        tamanho = 0
    if not 0 < tamanho <= TAMANHO_MAXIMO:
        return HttpResponse(status=413)
    rede = rede_cliente(request)
    if bloqueio_restante(request, 'relatorio_csp', rede, *LIMITE):
        return HttpResponse(status=429)
    registrar_falha(request, 'relatorio_csp', rede, *LIMITE)
    try:
        dados = json.loads(request.body)
        itens = dados if isinstance(dados, list) else [dados]
        for item in itens[:10]:
            r = item.get('body') or item.get('csp-report') or {}
            logger.warning('CSP bloqueou %s: %s em %s',
                           _limpar(r.get('effectiveDirective') or r.get('effective-directive') or r.get('violated-directive')),
                           _limpar(r.get('blockedURL') or r.get('blocked-uri')),
                           _limpar(r.get('documentURL') or r.get('document-uri')))
    except (ValueError, AttributeError, TypeError):
        logger.warning('Relatório de CSP malformado')
    return HttpResponse(status=204)
