# Os códigos foram gerados com auxilio de I.A.
"""Lido sozinho pelo gunicorn quando iniciado na raiz do projeto."""
import gunicorn

gunicorn.SERVER = 'web'          # o cabeçalho Server não revela o produto (cabeçalho de segurança.md, §2, linha 16)
