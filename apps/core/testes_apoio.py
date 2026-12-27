# Os códigos foram gerados com auxilio de I.A.
"""Apoio aos testes de webhook: envia o corpo com assinatura HMAC válida."""
import hashlib
import hmac
import json
import time

SEGREDO_TESTE = 'segredo-usado-somente-nos-testes'


def post_assinado(client, url, payload, segredo=SEGREDO_TESTE):
    corpo = json.dumps(payload).encode()
    assinatura = hmac.new(segredo.encode(), corpo, hashlib.sha256).hexdigest()
    return client.post(url, data=corpo, content_type='application/json',
                       HTTP_X_SIGNATURE=f'ts={int(time.time())},v1={assinatura}')
