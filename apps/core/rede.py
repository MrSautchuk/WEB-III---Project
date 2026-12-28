# Os códigos foram gerados com auxilio de I.A.
"""IP do cliente: a única leitura do projeto (agent_instructions_django.md, Seção 19.3)."""
import ipaddress
import logging

from django.conf import settings
from django.core.checks import Tags, Warning, register

logger = logging.getLogger(__name__)
SEM_IP = '0.0.0.0'


def _endereco(texto):
    """Aceita IPv4, IPv6, porta e IPv4 escrito como IPv6. Inválido: None."""
    texto = (texto or '').strip()
    if texto.startswith('['):
        texto = texto[1:].split(']')[0]
    elif texto.count(':') == 1:
        texto = texto.split(':')[0]
    try:
        ip = ipaddress.ip_address(texto)
    except ValueError:
        return None
    return getattr(ip, 'ipv4_mapped', None) or ip


def _proxy(ip) -> bool:
    return any(ip in ipaddress.ip_network(p) for p in settings.PROXIES_CONFIAVEIS if p != 'unix')


def ip_cliente(request) -> str:
    """IP verdadeiro: X-Forwarded-For só vale quando a conexão vem de um proxy declarado."""
    bruto = request.META.get('REMOTE_ADDR', '')
    remoto = _endereco(bruto)
    pelo_proxy = _proxy(remoto) if remoto else (not bruto and 'unix' in settings.PROXIES_CONFIAVEIS)
    if pelo_proxy:
        for item in reversed(request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')):
            ip = _endereco(item)
            if ip is None:
                logger.warning('X-Forwarded-For ausente ou inválido vindo do proxy')
                break
            if not _proxy(ip):
                return str(ip)
    return str(remoto) if remoto else SEM_IP


def rede_cliente(request) -> str:
    """Faixa do IP: /24 no IPv4 e /64 no IPv6."""
    ip = ipaddress.ip_address(ip_cliente(request))
    return str(ipaddress.ip_network(f'{ip}/{24 if ip.version == 4 else 64}', strict=False))


@register(Tags.security, deploy=True)
def checar_proxies(app_configs, **kwargs):
    if settings.PROXIES_CONFIAVEIS or settings.CONEXAO_DIRETA:
        return []
    return [Warning('Nenhum proxy declarado: atrás de um proxy, todos os visitantes teriam o mesmo IP.',
                    hint='Defina PROXIES_CONFIAVEIS ou, se o servidor recebe conexões diretas, CONEXAO_DIRETA=True.',
                    id='core.W010')]


@register(Tags.security, deploy=True)
def checar_admin(app_configs, **kwargs):
    if settings.ADMIN_URL != 'admin' or not settings.HTTPS_OBRIGATORIO:
        return []
    return [Warning('O Admin está no endereço padrão /admin/, o primeiro que os robôs procuram.',
                    hint='Defina ADMIN_URL no .env com um caminho próprio.', id='core.W011')]


HSTS_UM_ANO = 31536000


@register(Tags.security, deploy=True)
def checar_hsts(app_configs, **kwargs):
    if not settings.HTTPS_OBRIGATORIO or settings.SECURE_HSTS_SECONDS >= HSTS_UM_ANO:
        return []
    return [Warning('HSTS abaixo de um ano: a nota A+ não se sustenta.',
                    hint='Com o HTTPS estável, suba SECURE_HSTS_SECONDS no .env até 31536000.', id='core.W012')]
