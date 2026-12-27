# Os códigos foram gerados com auxilio de I.A.
"""Apoio aos testes: envio de webhook assinado e login com a 2FA concluída."""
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


def entrar(cliente, usuario=None, **credenciais):
    """Sessão completa (2FA concluída) para testar outras funcionalidades, sem desligar a 2FA.
    O fluxo real é coberto por apps/accounts/test_conta.py."""
    if usuario is not None:
        cliente.force_login(usuario)
        entrou = True
    else:
        entrou = cliente.login(**credenciais)
    sessao = cliente.session            # cada acesso devolve um objeto novo: guardar antes de alterar
    sessao['mfa_ok'] = True
    sessao.save()
    return entrou
