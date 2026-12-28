# Os códigos foram gerados com auxilio de I.A.
"""Vetores oficiais do TOTP e conferência estrutural do QR. Copie para apps/accounts/ e ajuste o import."""
import base64
import hashlib
from unittest import TestCase

try:
    from apps.accounts import qr, totp
except ImportError:
    import qr
    import totp


class TotpTests(TestCase):
    def test_vetores_rfc_6238(self):
        segredo = base64.b32encode(b'12345678901234567890').decode()
        for instante, esperado in ((59, '94287082'), (1111111109, '07081804'), (1111111111, '14050471'),
                                   (1234567890, '89005924'), (2000000000, '69279037'), (20000000000, '65353130')):
            self.assertEqual(totp.codigo(segredo, instante // 30, digitos=8), esperado)

    def test_tolerancia_de_um_passo(self):
        segredo = totp.novo_segredo()
        for passo, aceito in ((97, None), (98, None), (99, 99), (100, 100), (101, 101), (102, None)):
            self.assertEqual(totp.verificar(segredo, totp.codigo(segredo, passo), agora=100 * 30), aceito)
        self.assertIsNone(totp.verificar(segredo, 'abc123', agora=100 * 30))


class QrTests(TestCase):
    # Impressão das matrizes lidas por um leitor independente (zxing-cpp). Mudou o desenho? Leia de novo antes de trocar.
    LIDAS = {15: '0e63541336b65c03', 60: '7853dcfaad22e51e', 80: '72cc7a5aa02fe28a', 120: '58d6727589c8cba6', 150: 'e9d9fa1d0476b223', 180: '8605132ebafc09eb', 213: '651616cb267aabee'}

    def test_desenho_igual_ao_que_foi_lido(self):
        for tamanho, esperado in self.LIDAS.items():
            m = qr.matriz('otpauth://totp/'.ljust(tamanho, 'a'))
            self.assertEqual(hashlib.sha256(repr(m).encode()).hexdigest()[:16], esperado, tamanho)

    def test_texto_maior_que_o_limite_nao_gera_imagem(self):
        self.assertTrue(qr.data_uri('a' * 213))
        self.assertEqual(qr.data_uri('a' * 214), '')

    def test_imagem_sem_script_nem_estilo(self):
        self.assertTrue(qr.data_uri('x').startswith('data:image/svg+xml;base64,'))
        for proibido in ('script', 'style', 'href'):
            self.assertNotIn(proibido, qr.svg('x'))
