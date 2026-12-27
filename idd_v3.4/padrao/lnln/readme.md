# LNLN 1.0.2 para Django

Identificador interno que as pessoas conseguem ler, ditar e digitar: 16 caracteres, exibidos como `Q9N5-S3F4-V6F3-Z3K5`, com
verificador contra erro de digitação.

> **O LNLN não elimina IDOR nem BOLA e não autoriza ninguém.** Toda consulta continua conferindo a permissão. Nas rotas, use sempre UUIDv4.
> Quando e como usar no projeto: `agent_instructions_django.md`, Seção 10.4.

## Origem

| Item | Valor |
| :-- | :-- |
| Repositório oficial | <https://github.com/osnrjr/lnln> |
| Versão e commit | 1.0.2, `bb1b4c1` |
| O que há aqui | Só o necessário para Python e Django |
| O que ficou só na origem | Motores e exemplos em outras linguagens, SQL para outros bancos, versão em inglês, PDF, análise, ferramentas e o conjunto de 80.195 entradas |

**Motor sem alterações.** `lnln.py` e `registro.py` são idênticos aos da origem e não devem ser editados aqui. Por isso, o comentário deles
ainda cita `LNLN.md`; nesta pasta, o arquivo é `lnln.md`. SHA-256 para conferência:

```text
6e67313b44facda700ce3b901b0b44f3add967487b3d12160d1264a06916ed18  referencia/python/lnln.py
3fa039d31fbe6134d111ff50a1468be98e303787f939144060891f777f05acc3  referencia/python/registro.py
```

**Diferenças em relação à origem:**

- nomes de arquivos em minúsculas e links da especificação para o repositório oficial;
- `test_lnln.py` sem a classe `EntradasTests`, que depende de arquivos não copiados;
- **resposta a código inválido** (27/12/2026): a seção 10.5 e o teste 4 da seção 14.2 passam a prever o aviso de erro de digitação, e a
  exigir a mesma resposta para inexistente e sem permissão. O exemplo em Python acompanha.

Correção no motor é feita na origem e copiada de novo.

## Conteúdo

| Arquivo | Para quê |
| :-- | :-- |
| [`lnln.md`](lnln.md) | Especificação: formato, chave, registro de tipos, colisões, IDOR e BOLA |
| [`referencia/python/lnln.py`](referencia/python/lnln.py) | Motor: gerar e validar |
| [`referencia/python/registro.py`](referencia/python/registro.py) | Registro de tipos e linha de comando |
| [`referencia/python/test_lnln.py`](referencia/python/test_lnln.py) | Testes do motor e do registro |
| [`referencia/exemplo/`](referencia/exemplo) | Consulta segura e teste com dois usuários, em Python com SQLite |
| [`vetores-teste.json`](vetores-teste.json) | Casos obrigatórios, lidos pelos testes |

## Testar

A partir desta pasta:

```bash
(cd referencia/python && python3 -m unittest test_lnln.py)
```

```bash
(cd referencia/exemplo && python3 -m unittest test_loja.py)
```

## Autor e licença

Copyright (c) 2026 **Oscar Neris** ([osnrjr](https://github.com/osnrjr)). Código e vetores: [MIT](license). Textos e figuras:
[CC BY 4.0](license-cc-by-4.0.txt). Ao copiar o motor para um projeto, leve junto o arquivo `license`.
