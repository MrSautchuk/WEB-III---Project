# 2FA própria: TOTP e QR code

Módulo de referência da verificação em duas etapas (Doc ① §16.5). Usa **só a biblioteca padrão do Python**: nenhum pacote de terceiro no cálculo dos códigos nem no desenho do QR code.

## Norma de base

O módulo implementa a **RFC 6238** (*TOTP: Time-Based One-Time Password Algorithm*, IETF): <https://www.rfc-editor.org/rfc/rfc6238>.

- **Cálculo:** HMAC-SHA1 sobre o número do passo de 30 segundos, com 6 dígitos. É o HOTP da RFC 4226 com o tempo no lugar do contador.
- **Comprovação:** os testes usam os vetores oficiais do Apêndice B da RFC 6238 para SHA-1.
- **Uso único** (RFC 6238 §5.2): `verificar` devolve o passo aceito, e o projeto o grava para recusar o mesmo código de novo.
- **Atraso de rede e de relógio** (RFC 6238 §5.2): tolerância de um passo para cada lado.
- **QR code:** a RFC não trata dele. O desenho segue a ISO/IEC 18004, e o conteúdo é a URI `otpauth://`, usada pelos aplicativos autenticadores.

## Arquivos

| Arquivo | O que faz | Destino no projeto |
| :--- | :--- | :--- |
| `totp.py` | Segredo, códigos de 6 dígitos (RFC 6238), conferência com tolerância de um passo e URI `otpauth://` | `apps/accounts/totp.py` |
| `qr.py` | QR code em SVG (ISO/IEC 18004), gerado no servidor | `apps/accounts/qr.py` |
| `test_2fa.py` | Vetores oficiais do RFC 6238 e conferência do desenho | `apps/accounts/test_2fa.py` |

Copie os três **sem alterar**. O que depende do modelo de usuário (segredo cifrado, códigos de recuperação em hash, bloqueio por tentativas, telas) segue a §16.5 e fica no `mfa.py` de cada projeto.

## Uso na tela de cadastro

```python
contexto = {'qr': qr.data_uri(totp.uri(segredo, conta, emissor)), 'chave': segredo_em_grupos_de_4}
```

```html
{% if qr %}<img src="{{ qr }}" width="220" height="220" alt="QR code para o aplicativo autenticador">{% endif %}
```

- A **chave em texto aparece sempre**: serve a quem não pode usar a câmera e quando o texto passa de 213 bytes, caso em que `data_uri` devolve vazio.
- A CSP precisa de `img-src data:` (Anexo ①-A). Não há script nem estilo embutido.
- O QR contém o segredo: a página sai com `Cache-Control: no-store`, e a imagem nunca é gravada, enviada por e-mail ou registrada em log.
- Não gere o QR em site ou API externa: o segredo seria entregue a terceiros.

## Como foi conferido

Um leitor independente (`zxing-cpp`, usado só na conferência) leu 213 textos, de 1 a 213 bytes, nas 10 versões do QR. O teste guarda a impressão de sete desses desenhos; se `qr.py` mudar, a leitura precisa ser refeita.
