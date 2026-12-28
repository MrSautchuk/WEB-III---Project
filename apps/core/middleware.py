# Os códigos foram gerados com auxilio de I.A.
"""Cabeçalhos que o Django não envia (cabeçalho de segurança.md, §2 e §4.2)."""
from django.conf import settings
from django.utils.cache import add_never_cache_headers, patch_cache_control

PERMISSIONS_POLICY_PADRAO = {        # () = negado a todos; (self) = só a própria origem
    'accelerometer': '()', 'autoplay': '()', 'camera': '()', 'display-capture': '()',
    'encrypted-media': '()', 'fullscreen': '(self)', 'geolocation': '()', 'gyroscope': '()',
    'magnetometer': '()', 'microphone': '()', 'midi': '()', 'payment': '()',
    'picture-in-picture': '()', 'publickey-credentials-get': '(self)', 'screen-wake-lock': '()',
    'usb': '()', 'xr-spatial-tracking': '()',
}
OBSOLETOS = ('X-XSS-Protection', 'Expect-CT', 'Feature-Policy', 'X-Powered-By')


class CabecalhosSegurancaMiddleware:
    """Fica depois do AuthenticationMiddleware. Não sobrescreve o que a view já definiu."""

    def __init__(self, get_response):
        self.get_response = get_response
        politica = {**PERMISSIONS_POLICY_PADRAO, **getattr(settings, 'SEGURANCA_PERMISSIONS_POLICY', {})}
        self.permissions = ', '.join(f'{recurso}={valor}' for recurso, valor in politica.items())
        self.reporting = ', '.join(f'{n}="{u}"' for n, u in settings.SEGURANCA_REPORTING_ENDPOINTS.items())

    def __call__(self, request):
        resposta = self.get_response(request)
        resposta.setdefault('Permissions-Policy', self.permissions)
        resposta.setdefault('Cross-Origin-Resource-Policy', 'same-origin')
        resposta.setdefault('Cross-Origin-Embedder-Policy-Report-Only', 'require-corp')
        if self.reporting:
            resposta.setdefault('Reporting-Endpoints', self.reporting)
        resposta.setdefault('X-Permitted-Cross-Domain-Policies', 'none')
        for nome in OBSOLETOS:
            if nome in resposta:
                del resposta[nome]
        usuario = getattr(request, 'user', None)
        if 'Cache-Control' not in resposta:
            if usuario is not None and usuario.is_authenticated:
                add_never_cache_headers(resposta)      # tela com login não fica guardada no navegador nem no proxy
            elif "'nonce-" in resposta.get('Content-Security-Policy', ''):
                patch_cache_control(resposta, private=True)     # proxy ou CDN repetiria o nonce para todos
        return resposta
