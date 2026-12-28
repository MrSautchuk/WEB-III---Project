# cabeçalho de segurança.md — Cabeçalhos de Segurança HTTP, CSP com Nonce e CORS

**Versão:** 3.4 (alinhada ao `agent_instructions_django.md` v3.4)  
**Posição no padrão:** **Anexo ①-A** do `agent_instructions_django.md` (Doc ①). Detalha as Seções 12, 13 e 14 do Doc ① e tem a **mesma autoridade normativa** dele. Fica em `padrao/`, ao lado do Doc ① (Doc ① §0.4).  
**Valores do projeto:** `project_spec.md` (Doc ②) §10.3. **Exceções:** Doc ② §10.2.  
**Meta:** nota **A+** no [securityheaders.com](https://securityheaders.com) e no Mozilla HTTP Observatory, **sem** `'unsafe-inline'` e **sem** `'unsafe-eval'` em nenhuma diretiva.

Linguagem normativa (DEVE, RECOMENDADO, PODE): Doc ① §0.6.

---

## 0. Por que este anexo existe

Os cabeçalhos de segurança são a primeira coisa que um avaliador externo enxerga, e boa parte deles **não tem setting no Django** (Permissions-Policy, Cross-Origin-Resource-Policy, Cross-Origin-Embedder-Policy, Reporting-Endpoints). Sem uma regra única, cada projeto chega a uma nota diferente. Este anexo fixa:

1. a **tabela-mestre** dos cabeçalhos: valor, quem envia, obrigatoriedade (§2);
2. a **CSP com nonce** e o endpoint de relatórios (§3);
3. o **middleware** que completa o que o Django não envia (§4);
4. a política de **CORS** (§5);
5. os **parâmetros** que o projeto pode ajustar (§6), os **testes** (§7) e a **verificação externa** (§8).

---

## 1. Leitura do relatório de referência

A referência é o relatório do securityheaders.com sobre o próprio securityheaders.com (nota **A+**; arquivo `securityheaders - csp - nonces - cors.png`, nesta pasta). O que ele mostra e o que este padrão adota:

| Cabeçalho no relatório | Valor no relatório | Avaliação | Neste padrão |
| :--- | :--- | :--- | :--- |
| `Content-Security-Policy` | `script-src` com **hash** `sha256-…` e hosts; `style-src` com `'unsafe-inline'`; `report-uri` e `report-to` | Avaliado (A+) | **Mais estrito:** `script-src` e `style-src` com **nonce**, sem `'unsafe-inline'` (§3) |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains; preload` | Avaliado | Igual em produção; `preload` só por decisão registrada (difícil de reverter) |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Avaliado | `same-origin` (mais estrito); o valor do relatório é exceção aceitável |
| `X-Frame-Options` | `SAMEORIGIN` | Avaliado | `DENY` + `frame-ancestors 'none'`; `SAMEORIGIN` só por exceção |
| `X-Content-Type-Options` | `nosniff` | Avaliado | Igual |
| `Permissions-Policy` | `accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()` | Avaliado | **Novo na v3.2:** lista maior, tudo negado por padrão (§4.2) |
| `Cross-Origin-Opener-Policy-Report-Only` | `same-origin; report-to="default"` | Informativo | `Cross-Origin-Opener-Policy: same-origin` já **imposto** (setting do Django) |
| `Cross-Origin-Embedder-Policy-Report-Only` | `require-corp; report-to="default"` | Informativo | Igual: começa em Report-Only (§4.2) |
| `Cross-Origin-Resource-Policy` | Ausente ("Upcoming Headers") | Futuro | **Enviado:** `same-origin` (§4.2) |
| `Report-To` / `NEL` | Grupo `default`, coletor externo | Informativo | `Reporting-Endpoints` com endpoint próprio; `NEL` PODE (§3.5) |
| `X-XSS-Protection` | `1; mode=block` | **Obsoleto** | **Não enviar** (o filtro antigo dos navegadores criava vulnerabilidades) |
| `Expect-CT` | `max-age=0` | **Obsoleto** | **Não enviar** |
| `Access-Control-Allow-Origin` | `*` | Alerta ("CORS muito permissivo"; aceito só por ser CDN) | **Ausente por padrão**; allowlist exata quando houver API entre origens (§5) |
| `Server` / `X-Powered-By` | `cloudflare` / `PHP/8.5.12` | Alerta (vazamento de versão) | **Não revelar** produto nem versão (§4.4) |
| `Set-Cookie` | Cookie sem `Secure`/`HttpOnly`/`SameSite` visíveis | — | Doc ① §13.1: `HttpOnly`, `Secure`, `SameSite` sempre |

Conclusão: a nota A+ é o **piso**. O padrão do ecossistema vai além do relatório em CSP (nonce, sem `'unsafe-inline'`), framing (`DENY`), referrer (`same-origin`), COOP/CORP impostos e CORS fechado.

---

## 2. Tabela-mestre de cabeçalhos (baseline do ecossistema)

| # | Cabeçalho | Valor-padrão | Quem envia | Obrigatoriedade |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `Content-Security-Policy` | Política da §3.1 (nonce, allowlist, `frame-ancestors 'none'`) | `ContentSecurityPolicyMiddleware` (Django ≥ 6.0) | **DEVE** (Report-Only na implantação, depois imposta) |
| 2 | `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` | `SecurityMiddleware` (`SECURE_HSTS_*`) | **DEVE** em produção (só sobre HTTPS); subir aos poucos (Doc ① §12.3) |
| 3 | `X-Content-Type-Options` | `nosniff` | `SecurityMiddleware` | **DEVE** |
| 4 | `X-Frame-Options` | `DENY` | `XFrameOptionsMiddleware` | **DEVE** |
| 5 | `Referrer-Policy` | `same-origin` | `SecurityMiddleware` | **DEVE** |
| 6 | `Permissions-Policy` | Recursos negados (§4.2) | `CabecalhosSegurancaMiddleware` (`core`) | **DEVE** |
| 7 | `Cross-Origin-Opener-Policy` | `same-origin` | `SecurityMiddleware` | **DEVE** |
| 8 | `Cross-Origin-Resource-Policy` | `same-origin` | `CabecalhosSegurancaMiddleware` | **DEVE** |
| 9 | `Cross-Origin-Embedder-Policy` | `require-corp`, primeiro como `-Report-Only` | `CabecalhosSegurancaMiddleware` | RECOMENDADO |
| 10 | `Reporting-Endpoints` | `csp="https://<SITE_DOMINIO>/seguranca/relatorios/csp/"` | `CabecalhosSegurancaMiddleware` | RECOMENDADO |
| 11 | `Cache-Control` | `no-store` (via `add_never_cache_headers`) em respostas autenticadas sem política própria | `CabecalhosSegurancaMiddleware` | **DEVE** |
| 12 | `Clear-Site-Data` | `"cache", "cookies", "storage"` na resposta do logout | View de logout | RECOMENDADO |
| 13 | `X-Permitted-Cross-Domain-Policies` | `none` | `CabecalhosSegurancaMiddleware` | PODE |
| 14 | `Access-Control-*` (CORS) | **Ausentes** | `django-cors-headers`, só se houver API entre origens (§5) | **DEVE** ficar ausente por padrão |
| 15 | `X-XSS-Protection`, `Expect-CT`, `Feature-Policy` | **Não enviar** | — | **DEVE** (obsoletos; `Feature-Policy` foi substituído pela `Permissions-Policy`) |
| 16 | `Server`, `X-Powered-By` | Sem produto nem versão | Proxy/servidor de aplicação (§4.4) | **DEVE** |

O `SecurityMiddleware`, o `XFrameOptionsMiddleware` e os demais middlewares nativos **não podem ser removidos** (Doc ① §12.2).

---

## 3. CSP com nonce

### 3.1. Política-base

```python
# settings.py — CSP (Django >= 6.0). Fase inicial: SECURE_CSP_REPORT_ONLY; depois a mesma política em SECURE_CSP.
from django.utils.csp import CSP

CDN = 'https://cdn.jsdelivr.net'          # hosts adicionais: Doc ② §10.3
RELATORIO_CSP = '/seguranca/relatorios/csp/'

POLITICA_CSP = {
    'default-src': [CSP.SELF],
    'script-src': [CSP.SELF, CSP.NONCE, CDN],
    'style-src': [CSP.SELF, CSP.NONCE, CDN],
    'img-src': [CSP.SELF, 'data:'],
    'font-src': [CSP.SELF, CDN],
    'connect-src': [CSP.SELF],
    'object-src': [CSP.NONE],
    'base-uri': [CSP.SELF],
    'form-action': [CSP.SELF],
    'frame-ancestors': [CSP.NONE],
    'frame-src': [CSP.NONE],              # liberar hosts exatos só por necessidade (ex.: pagamento)
    'worker-src': [CSP.SELF],
    'manifest-src': [CSP.SELF],
    'upgrade-insecure-requests': not DEBUG,
    'report-uri': [RELATORIO_CSP],        # Firefox ainda só usa report-uri
    'report-to': 'csp',                   # nome do endpoint em Reporting-Endpoints (§4.2)
}
SECURE_CSP_REPORT_ONLY = POLITICA_CSP     # fase 1 (coleta)
# SECURE_CSP = POLITICA_CSP               # fase 2 (imposta), depois de zerar as violações

MIDDLEWARE += ['django.middleware.csp.ContentSecurityPolicyMiddleware']
TEMPLATES[0]['OPTIONS']['context_processors'] += ['django.template.context_processors.csp']
```

Proibido em qualquer diretiva: `'unsafe-inline'`, `'unsafe-eval'`, `'unsafe-hashes'`, `*`, esquemas soltos (`https:`, `http:`) e `data:` em `script-src`. `'wasm-unsafe-eval'` só por exceção registrada.

### 3.2. Regras do nonce

1. **Gerado pelo Django a cada resposta** (`secrets.token_urlsafe(16)`, 128 bits). Nunca fixo, nunca reaproveitado, nunca gravado em log.
2. **Uso nos templates:** `<script nonce="{{ csp_nonce }}" src="{% static 'js/app.js' %}" defer></script>`. Todo `<script>` dos templates leva o nonce.
   - **Nada embutido na página:** código em `static/js/`, estilo em `static/css/`. Valor do servidor vai por `data-*` ou `json_script`, nunca escrito dentro do código. O arquivo lê os `data-*` por `document.currentScript.dataset`.
   - **Exceção:** só quando não houver como separar em arquivo. Exige as três coisas: registro no Doc ② §10.3 com o motivo, entrada na lista do teste (§7) e **nonce obrigatório**. `style=` e `on*=` nunca são exceção, porque não aceitam nonce.
   - **Navegação parcial** (HTMX ou JavaScript que troca só o miolo da tela): só executa `<script src>` com o nonce daquela resposta; código embutido é descartado. Não reenvia formulário que a tela já tratou (`event.defaultPrevented`) e nunca leva o `csrfmiddlewaretoken` para o endereço, que fica em histórico e log.
3. O nonce é **preguiçoso**: o Django só o coloca no cabeçalho se ele foi usado na renderização. Como as cascas do tema usam o nonce nos seus `<script>`, toda página HTML o recebe.
4. **Cache:** página com nonce **nunca** vai para cache compartilhado (CDN ou proxy), senão o nonce se repete para todos. Página autenticada: `no-store` (§2, linha 11). Página pública: `Cache-Control: private`, posto pelo middleware (§4.2), ou cache só de partes sem nonce.
5. O nonce **não** protege conteúdo injetado dentro de um script que já tem nonce: dados para JavaScript sempre por `json_script` (Doc ① §15.3).
6. **Estilos por JavaScript:** alterar `elemento.style.propriedade` (CSSOM) é permitido pela CSP, e é o que o Bootstrap e o seletor de cores do tema fazem. `setAttribute('style', …)` e HTML com `style=` são bloqueados.
7. **Exceção por view:** `@csp_override(...)` e `@csp_report_only_override(...)` (`django.views.decorators.csp`) só com exceção registrada no Doc ② §10.2.
8. **Hash** (`'sha256-…'`) PODE autorizar um script inline fixo de terceiro que não aceite nonce (como faz o relatório de referência). Registrar o hash e a origem no Doc ② §10.3.
9. **`'strict-dynamic'`** PODE ser usado quando um script com nonce carrega outros (ex.: gerenciador de tags). Com ele, os navegadores modernos ignoram a allowlist de hosts em `script-src`. Mantê-la mesmo assim, para navegadores antigos.
10. **Django < 6.0:** `django-csp` (dependência justificada, Doc ① §7.7), com `{{ request.csp_nonce }}` nos templates.

### 3.3. Implantação gradual

1. **Report-Only** desde o primeiro commit do projeto (`SECURE_CSP_REPORT_ONLY`). Os relatórios chegam ao endpoint da §3.4.
2. Corrigir as violações (estilo e script inline, hosts esquecidos).
3. **Impor** (`SECURE_CSP`) antes do primeiro deploy público. As duas podem coexistir: a imposta (atual) e uma Report-Only mais estrita (a próxima versão da política).

### 3.4. Endpoint de relatórios de CSP

| Item | Regra |
| :--- | :--- |
| Rota | `POST /seguranca/relatorios/csp/` (app `core`), pública |
| CSRF | `@csrf_exempt`: o navegador envia o relatório sem token. É a **segunda exceção** permitida no Doc ① §13.3, porque a rota só registra em log e não altera estado |
| Tipos aceitos | `application/csp-report` e `application/reports+json`; outros → `415` |
| Limites | Corpo de até 16 KiB (senão `413`); rate limit de 60/min por IP (Doc ① §19.4) |
| O que registrar | Diretiva violada, URI bloqueada e página, **sem query string** e sem amostra de código; nada de corpo completo, cookies ou cabeçalhos |
| Resposta | `204` sempre (inclusive com JSON malformado, que só gera log) |
| Coletor externo | PODE (ex.: report-uri.com, como no relatório de referência): o host entra em `report-uri` e é registrado no Doc ② §10.3 |

### 3.5. Terceiros (gerenciador de tags, analytics, reCAPTCHA, pagamento)

1. Cada host entra **por diretiva**, exato (`https://js.stripe.com`, nunca `*.stripe.com` sem necessidade), e é registrado no Doc ② §10.3 com a finalidade.
2. Carregadores (ex.: Google Tag Manager) usam nonce e, se preciso, `'strict-dynamic'` (§3.2, item 9).
3. `frame-src` só com os hosts que realmente precisam de iframe (ex.: pagamento, desafio anti-robô).
4. `NEL` (*Network Error Logging*) PODE ser usado com o mesmo coletor; não é exigido para a nota.

---

## 4. Demais cabeçalhos: implementação

### 4.1. Settings do `SecurityMiddleware` (já no baseline do Doc ① §12.3)

```python
SECURE_HSTS_SECONDS = env.int('SECURE_HSTS_SECONDS', default=0 if DEBUG else 3600)   # meta: 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool('SECURE_HSTS_INCLUDE_SUBDOMAINS', default=False)
SECURE_HSTS_PRELOAD = env.bool('SECURE_HSTS_PRELOAD', default=False)                 # decisão registrada
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'
```

### 4.2. Middleware complementar do `core`

```python
# apps/core/middleware.py — cabeçalhos que o Django não envia (cabeçalho de segurança.md §2 e §4.2)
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
    """Depois de AuthenticationMiddleware na lista MIDDLEWARE. Não sobrescreve o que a view já definiu."""

    def __init__(self, get_response):
        self.get_response = get_response
        politica = {**PERMISSIONS_POLICY_PADRAO, **getattr(settings, 'SEGURANCA_PERMISSIONS_POLICY', {})}
        self.permissions = ', '.join(f'{recurso}={valor}' for recurso, valor in politica.items())
        self.corp = getattr(settings, 'SEGURANCA_CORP', 'same-origin')
        self.coep = getattr(settings, 'SEGURANCA_COEP', 'require-corp')
        self.coep_cabecalho = ('Cross-Origin-Embedder-Policy'
                               + ('-Report-Only' if getattr(settings, 'SEGURANCA_COEP_REPORT_ONLY', True) else ''))
        endpoints = getattr(settings, 'SEGURANCA_REPORTING_ENDPOINTS', {})
        self.reporting = ', '.join(f'{nome}="{url}"' for nome, url in endpoints.items())

    def __call__(self, request):
        resposta = self.get_response(request)
        resposta.setdefault('Permissions-Policy', self.permissions)
        resposta.setdefault('Cross-Origin-Resource-Policy', self.corp)
        if self.coep:
            resposta.setdefault(self.coep_cabecalho, self.coep)
        if self.reporting:
            resposta.setdefault('Reporting-Endpoints', self.reporting)
        resposta.setdefault('X-Permitted-Cross-Domain-Policies', 'none')
        for nome in OBSOLETOS:
            if nome in resposta:
                del resposta[nome]
        usuario = getattr(request, 'user', None)
        if 'Cache-Control' not in resposta:
            if usuario is not None and usuario.is_authenticated:
                add_never_cache_headers(resposta)      # no-store em resposta autenticada sem política própria
            elif "'nonce-" in resposta.get('Content-Security-Policy', ''):
                patch_cache_control(resposta, private=True)     # proxy ou CDN repetiria o nonce para todos
        return resposta
```

```python
# settings.py
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # 'corsheaders.middleware.CorsMiddleware',   # só com API entre origens (§5), antes do CommonMiddleware
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'apps.core.erros.LoginObrigatorioMiddleware',               # Doc ① §20.5: nega por padrão; destino do 401
    'apps.core.middleware.CabecalhosSegurancaMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'apps.accounts.middleware.SessaoSeguraMiddleware',          # Doc ① §16.8; depois do MessageMiddleware, pois cria mensagem
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django.middleware.csp.ContentSecurityPolicyMiddleware',
    'django_ratelimit.middleware.RatelimitMiddleware',          # Doc ① §19.2
]
SEGURANCA_PERMISSIONS_POLICY = {}        # ex.: {'camera': '(self)'} se o produto ler QR code (Doc ② §10.3)
SEGURANCA_CORP = 'same-origin'           # 'same-site' se estáticos vierem de subdomínio próprio
SEGURANCA_COEP = 'require-corp'          # '' desliga; 'credentialless' é alternativa
SEGURANCA_COEP_REPORT_ONLY = True        # imposta só depois de zerar violações
SEGURANCA_REPORTING_ENDPOINTS = {'csp': f'https://{SITE_DOMINIO}/seguranca/relatorios/csp/'}
```

**COEP e a CDN:** com `require-corp`, só carregam recursos de outra origem que respondam com CORS ou com `Cross-Origin-Resource-Policy: cross-origin`. Bootstrap e Bootstrap Icons via jsDelivr são carregados com `crossorigin="anonymous"` e SRI (Doc ① §14.6), ou seja, em modo CORS, e funcionam. Imagens de outros hosts quebram: por isso o COEP começa em Report-Only.

### 4.3. Logout

A resposta do logout (POST) envia `Clear-Site-Data: "cache", "cookies", "storage"`, para o navegador descartar cache, cookies e armazenamento local da origem.

### 4.4. Servidor, proxy e arquivos estáticos

1. **Uma só fonte por cabeçalho:** a aplicação envia os cabeçalhos desta tabela, inclusive em desenvolvimento e nos testes. O proxy **não** os duplica: dois cabeçalhos CSP viram a interseção das duas políticas, e dois HSTS diferentes geram comportamento imprevisível.
2. **Sem versão exposta:** o proxy não revela produto nem versão (ex.: `server_tokens off;` no nginx) e não repassa `X-Powered-By`. O Django não envia `X-Powered-By`.
3. **Estáticos e mídia servidos pelo proxy** recebem lá, no mínimo, `X-Content-Type-Options: nosniff`, `Cross-Origin-Resource-Policy` e cache longo com nome versionado. Nunca `Access-Control-Allow-Origin: *`.
   - **Com WhiteNoise**, que responde antes do middleware do `core`: `WHITENOISE_ALLOW_ALL_ORIGINS = False` (o padrão dele é aberto) e `WHITENOISE_ADD_HEADERS_FUNCTION`, uma **função** no `settings.py`, acrescentando `Cross-Origin-Resource-Policy`.
   - **Com gunicorn**, que se identifica no cabeçalho `Server`: `gunicorn.conf.py` na raiz com `gunicorn.SERVER = 'web'`.
4. **CDN ou proxy reverso** (ex.: Cloudflare, como no relatório de referência) pode acrescentar cabeçalhos. Conferir o resultado final na verificação externa (§8).

---

## 5. CORS (Cross-Origin Resource Sharing)

**Princípio:** **mesma origem por padrão.** O Django não envia cabeçalhos `Access-Control-*`, e assim o navegador bloqueia leituras vindas de outros sites. Fica assim enquanto o produto não tiver API consumida por outra origem.

Quando houver necessidade (SPA em outro domínio, aplicativo, extensão de navegador):

1. **Biblioteca:** `django-cors-headers` (dependência por plano, Doc ① §7.7), com `corsheaders` em `INSTALLED_APPS` e `CorsMiddleware` o mais alto possível, antes do `CommonMiddleware`.
2. **Allowlist exata:** `CORS_ALLOWED_ORIGINS` lida do `.env`, com esquema e sem barra final (`https://app.exemplo.com.br`, `chrome-extension://<id>`). **Proibido** `CORS_ALLOW_ALL_ORIGINS = True`. `CORS_ALLOWED_ORIGIN_REGEXES` só com expressão ancorada (`^…$`) e justificativa.
3. **Só na API:** `CORS_URLS_REGEX = r'^/api/.*$'`. Páginas HTML nunca recebem CORS.
4. **Credenciais:** `CORS_ALLOW_CREDENTIALS = False` por padrão. Para ligar, é preciso exceção registrada, cookies `SameSite=None; Secure` e a origem em `CSRF_TRUSTED_ORIGINS`. Preferir token (Doc ① §18.2) a cookie em API entre origens.
5. **Mínimo necessário:** métodos e cabeçalhos permitidos só os usados pela API; `CORS_PREFLIGHT_MAX_AGE = 600`.
6. **`Access-Control-Allow-Origin: *`** (como no relatório de referência) só para recurso **público e sem credenciais** (ex.: fonte ou arquivo estático numa CDN). Nunca em rota autenticada.
7. **CORS não é autorização:** a API continua autenticando e autorizando cada requisição (Doc ① §17). CORS também não substitui o CSRF.

```python
# settings.py — CORS, somente se houver API entre origens (Doc ② §10.3)
INSTALLED_APPS += ['corsheaders']
MIDDLEWARE.insert(1, 'corsheaders.middleware.CorsMiddleware')    # logo depois do SecurityMiddleware
CORS_ALLOWED_ORIGINS = env.list('CORS_ALLOWED_ORIGINS', default=[])
CORS_URLS_REGEX = r'^/api/.*$'
CORS_ALLOW_CREDENTIALS = False
CORS_ALLOW_METHODS = ('GET', 'POST', 'PATCH', 'DELETE', 'OPTIONS')
CORS_PREFLIGHT_MAX_AGE = 600
```

---

## 6. Parâmetros do projeto (registrados no Doc ② §10.3)

| Parâmetro | Padrão do ecossistema | Quando mudar |
| :--- | :--- | :--- |
| Hosts adicionais por diretiva da CSP | Só a CDN de Bootstrap/Icons | Terceiros usados pelo produto (§3.5) |
| Hash de script inline de terceiro | Nenhum | Script fixo que não aceita nonce |
| `'strict-dynamic'` | Não | Carregador de scripts com nonce |
| `frame-src` | `'none'` | Pagamento, desafio anti-robô, vídeo incorporado |
| `frame-ancestors` / `X-Frame-Options` | `'none'` / `DENY` | Pré-visualização na própria origem (`'self'` / `SAMEORIGIN`), como exceção |
| `Referrer-Policy` | `same-origin` | `strict-origin-when-cross-origin`, como exceção (ex.: analytics) |
| `Permissions-Policy` | Tudo negado, exceto `fullscreen` e `publickey-credentials-get` na própria origem | Recurso usado pelo produto (ex.: `camera=(self)`) |
| `Cross-Origin-Resource-Policy` | `same-origin` | `same-site` com estáticos em subdomínio próprio |
| `Cross-Origin-Embedder-Policy` | `require-corp` em Report-Only | Impor, ou trocar por `credentialless` |
| HSTS | 3600 s no início; meta de 31536000 s com `includeSubDomains` | `preload`, por decisão registrada |
| Coletor de relatórios | Endpoint próprio (§3.4) | Coletor externo |
| CORS | Desligado | Lista de origens da API (§5) |

---

## 7. Testes automatizados

Fazem parte dos testes mínimos do Doc ① §22.1 (teste 6).

```python
# apps/core/tests/test_cabecalhos.py
import re

from django.test import TestCase, override_settings
from django.urls import reverse

OBRIGATORIOS = ('X-Content-Type-Options', 'X-Frame-Options', 'Referrer-Policy', 'Permissions-Policy',
                'Cross-Origin-Opener-Policy', 'Cross-Origin-Resource-Policy')
PROIBIDOS = ('X-XSS-Protection', 'Expect-CT', 'Feature-Policy', 'X-Powered-By')


def _csp(resposta) -> str:
    return resposta.headers.get('Content-Security-Policy') or resposta.headers['Content-Security-Policy-Report-Only']


class CabecalhosSegurancaTests(TestCase):
    def test_obrigatorios_presentes_e_obsoletos_ausentes(self):
        r = self.client.get(reverse('accounts:login'))
        for nome in OBRIGATORIOS:
            self.assertIn(nome, r.headers, nome)
        for nome in PROIBIDOS:
            self.assertNotIn(nome, r.headers, nome)
        self.assertEqual(r.headers['X-Frame-Options'], 'DENY')

    def test_csp_sem_unsafe_e_com_nonce_novo_a_cada_resposta(self):
        r1, r2 = self.client.get(reverse('accounts:login')), self.client.get(reverse('accounts:login'))
        politica = _csp(r1)
        self.assertNotRegex(politica, r"'unsafe-(inline|eval|hashes)'")
        self.assertIn("frame-ancestors 'none'", politica)
        n1 = re.search(r"'nonce-([^']+)'", politica).group(1)
        n2 = re.search(r"'nonce-([^']+)'", _csp(r2)).group(1)
        self.assertNotEqual(n1, n2)
        self.assertIn(f'nonce="{n1}"', r1.content.decode())

    @override_settings(SECURE_HSTS_SECONDS=31536000, SECURE_HSTS_INCLUDE_SUBDOMAINS=True, SECURE_SSL_REDIRECT=False)
    def test_hsts_em_https(self):
        r = self.client.get(reverse('accounts:login'), secure=True)
        self.assertEqual(r.headers['Strict-Transport-Security'], 'max-age=31536000; includeSubDomains')

    def test_sem_cors_por_padrao(self):
        r = self.client.get(reverse('accounts:login'), headers={'Origin': 'https://atacante.exemplo'})
        self.assertNotIn('Access-Control-Allow-Origin', r.headers)
```

Acrescentar também, sem servidor publicado:

- **nada embutido:** percorrer os templates (menos os de e-mail) e falhar com `<style>`, `style=`, `on*=`, `javascript:` ou `<script>` sem `src` e sem nonce; `application/json` é permitido. As exceções ficam em uma lista no próprio teste, vazia por padrão;
- **CDN:** todo `<script>` e `<link>` de CDN com `integrity` e `crossorigin`;
- **página pública e login em HTTPS**, com HSTS de um ano: todos os cabeçalhos da §2, `Cache-Control` com `private` ou `no-store` e HTTP redirecionado para HTTPS;
- **estáticos** sem `Access-Control-Allow-Origin`;
- **check de deploy** que avisa quando `SECURE_HSTS_SECONDS` fica abaixo de 31536000.

Com CORS ligado, acrescentar: origem fora da lista não recebe `Access-Control-Allow-Origin`; origem da lista recebe o valor **exato** (nunca `*`); rota fora de `/api/` não recebe cabeçalho CORS; *preflight* (`OPTIONS`) devolve só os métodos permitidos. Acrescentar também: resposta autenticada traz `Cache-Control` com `no-store`, e o endpoint de relatórios responde `204`, recusa corpo acima de 16 KiB e aplica rate limit.

---

## 8. Verificação externa

1. **Local**, antes do PR, com o servidor de produção (não o `runserver`), `DEBUG=False` e um domínio de exemplo em `ALLOWED_HOSTS`: `curl -s -o /dev/null -D - -H 'Host: <dominio>' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/`. Conferir a página pública, o login, um erro 404 e um arquivo estático. A nota só existe em endereço público: esta conferência antecipa o resultado, não o substitui.
2. **Homologação e produção**, a cada deploy que mexa em cabeçalhos, CSP ou proxy:
   - [securityheaders.com](https://securityheaders.com), com **"Hide results"** marcado (o resultado não fica público) e **"Follow redirects"** marcado. Meta: **A+**.
   - Mozilla HTTP Observatory. Meta: **A+**.
3. Registrar a data e a nota na entrada do `makesystemagent.md` (Doc ④) e no Doc ② §10.3. Nota abaixo de A+ é pendência de segurança.
4. A nota é uma **conferência**, não o objetivo: um A+ com `'unsafe-inline'` (aceito pela ferramenta) continua **fora** deste padrão.

---

## 9. Checklist

- [ ] CSP em Report-Only desde o primeiro commit; imposta antes do primeiro deploy público; sem `'unsafe-*'`.
- [ ] Nada embutido nos templates; todo `<script>` com `nonce="{{ csp_nonce }}"`; exceção registrada e com nonce; nenhuma página com nonce em cache compartilhado.
- [ ] Endpoint de relatórios de CSP com limite de corpo, rate limit e log sem dados sensíveis.
- [ ] `CabecalhosSegurancaMiddleware` ativo: Permissions-Policy, CORP, COEP (Report-Only), Reporting-Endpoints, `no-store` em resposta autenticada.
- [ ] Cabeçalhos obsoletos (`X-XSS-Protection`, `Expect-CT`, `Feature-Policy`) e `X-Powered-By` ausentes; proxy e servidor de aplicação sem produto nem versão; estáticos sem CORS aberto.
- [ ] HSTS de produção com meta de 1 ano; `preload` só por decisão registrada.
- [ ] CORS ausente; se houver API entre origens, allowlist exata, só em `/api/`, sem credenciais por padrão.
- [ ] Testes da §7 passando.
- [ ] securityheaders.com e Observatory com **A+**, registrados no Doc ④ e no Doc ② §10.3.

---

## 10. Registro de alterações

### v3.4

- Alinhamento de versão com o Doc ① e nomes de arquivos em minúsculas; o anexo passa a ficar em `padrao/` (Doc ① §0.4).
- **Nada embutido** (§3.2): código e estilo só em arquivo; exceção exige registro, entrada na lista do teste e nonce. Navegação parcial descarta código embutido.
- **Fora do alcance da nota A+** (§4.2 e §4.4): página pública com nonce em `Cache-Control: private`; WhiteNoise sem CORS aberto; gunicorn sem o nome do produto.
- **Conferência antes de publicar** (§7 e §8): testes e medição local com o servidor de produção.

### v3.3

- Ordem dos middlewares: `SessaoSeguraMiddleware` passa para **depois** do `MessageMiddleware`. Na ordem anterior, a sessão expirada causava erro 500 em vez de levar ao login.

### v3.2

- Criação do anexo, a partir do relatório de referência do securityheaders.com (A+). Tabela-mestre de cabeçalhos; CSP com nonce (Django ≥ 6.0) e endpoint de relatórios; `Permissions-Policy`, `Cross-Origin-Resource-Policy`, `Cross-Origin-Embedder-Policy` e `Reporting-Endpoints` por middleware do `core`; `Cache-Control: no-store` em respostas autenticadas; `Clear-Site-Data` no logout; cabeçalhos obsoletos removidos; política de CORS (mesma origem por padrão, allowlist exata com `django-cors-headers` quando necessário); parâmetros do projeto, testes e verificação externa.
