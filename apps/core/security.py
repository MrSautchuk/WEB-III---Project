# Os códigos foram gerados com auxilio de I.A.

# Início do bloco de docstring que documenta o propósito criptográfico, algoritmo e estratégia de chave do módulo
"""
O QUE FAZ: Camada criptográfica em repouso utilizando o padrão Fernet (AES-128-CBC + HMAC-SHA256).
POR QUE FAZ: Protege chaves de API, segredos de aplicação, tokens de sessão OAuth e chaves de validação de webhooks no banco de dados.
SEGURANÇA: A chave vem só de FIELD_ENCRYPTION_KEY, no .env. Sem ela, ou inválida, o sistema não inicia.
"""
# Fim do bloco de documentação arquitetural do módulo

import logging

# Importa a cifra simétrica Fernet e a exceção InvalidToken da biblioteca cryptography
from cryptography.fernet import Fernet, InvalidToken, MultiFernet

# Importa as configurações globais do projeto Django (settings.py)
from django.conf import settings

# Importa o módulo de modelos ORM do Django para construção de campos customizados de banco de dados
from django.db import models

logger = logging.getLogger(__name__)
PREFIXO = 'gAAAA'          # todo texto cifrado pelo Fernet começa assim


def get_fernet_instance() -> MultiFernet:
    """Cifra com a primeira chave e decifra com qualquer uma da lista. A validade é conferida ao iniciar (settings)."""
    return MultiFernet([Fernet(chave) for chave in settings.FIELD_ENCRYPTION_KEYS])


get_fernet_cipher = get_fernet_instance


# Declaração do campo customizado herdando de TextField para proteção de dados sensíveis em repouso
class EncryptedTextField(models.TextField):
    # Início do bloco de docstring descrevendo a finalidade de segurança do campo no ORM
    """
    O QUE FAZ: Campo de modelo Django que criptografa strings em UTF-8 com Fernet antes de persistir no banco e decifra ao recuperar.
    POR QUE FAZ: Previne vazamento e exposição de tokens e segredos em repouso (banco de dados, dumps, logs SQL).
    """
    # Fim do bloco de docstring do campo customizado

    # Descrição legível do tipo de campo para exibição em interfaces administrativas ou inspeção de modelos
    description = "Campo de texto com criptografia simétrica Fernet em repouso"

    # Método interceptor do Django executado no momento de preparar o valor para escrita no banco de dados
    def get_prep_value(self, value):
        """Criptografa o texto antes de persistir no banco de dados."""
        # Executa a preparação padrão do TextField original
        value = super().get_prep_value(value)

        # Se o valor a gravar for nulo ou uma string vazia, retorna sem modificações
        if value is None or value == "":
            return value

        # Garante que o valor a ser cifrado seja tratado como string
        if not isinstance(value, str):
            value = str(value)

        # Obtém o cifrador Fernet configurado para o sistema
        cipher = get_fernet_instance()

        # Já cifrado (ou cifrado com chave que não está no .env): grava como está, sem cifrar de novo
        if value.startswith(PREFIXO):
            return value
        # Falha ao cifrar interrompe a gravação: segredo nunca vai em texto puro para o banco
        return cipher.encrypt(value.encode('utf-8')).decode('utf-8')

    # Método interceptor chamado pelo ORM do Django ao ler o dado bruto retornado do banco de dados
    def from_db_value(self, value, expression, connection):
        """Descriptografa o texto ao carregar do banco de dados."""
        # Se o valor armazenado no banco for nulo ou vazio, propaga o próprio valor
        if value is None or value == "":
            return value

        # Obtém a instância ativa do cifrador
        cipher = get_fernet_instance()

        # Inicia bloco protegido para tentar a decifragem do ciphertext
        try:
            # Decifra a string obtida do banco de dados convertendo-a para bytes
            decrypted_bytes = cipher.decrypt(value.encode('utf-8'))
            # Converte os bytes decifrados em texto legível formatado em UTF-8
            return decrypted_bytes.decode('utf-8')
        # Captura tokens inválidos ou falhas de formatação (ex.: registros antigos sem criptografia)
        except (InvalidToken, Exception):
            # Fallback gracioso para o valor original caso já esteja em texto plano ou legado
            # Retorna o dado tal como lido do banco, preservando dados legados não cifrados
            if value.startswith(PREFIXO):
                logger.error('Segredo cifrado com chave ausente no .env: rode manage.py recifrar_segredos')
            return value

    # Método de conversão chamado pelo Django durante validações de formulários e atribuições manuais no modelo
    def to_python(self, value):
        """Garante consistência de decriptografia e compatibilidade no formulário/ORM."""
        # Se o valor for nulo ou vazio, retorna imediatamente
        if value is None or value == "":
            return value

        # Se o valor recebido for uma string
        if isinstance(value, str):
            # Recupera a cifra simétrica Fernet
            cipher = get_fernet_instance()
            # Tenta verificar se o dado recebido é um ciphertext Fernet que precisa ser decifrado
            try:
                decrypted_bytes = cipher.decrypt(value.encode('utf-8'))
                # Retorna a versão decifrada em texto plano
                return decrypted_bytes.decode('utf-8')
            # Se não for um token cifrado válido, deduz que já é o texto plano em memória
            except (InvalidToken, Exception):
                # Retorna o próprio valor textual
                return value

        # Para outros tipos de dados, converte e retorna em formato de string
        return str(value)
