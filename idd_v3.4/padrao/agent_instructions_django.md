# agent_instructions_django.md — Padrão Global do Ecossistema Django (Ambiente, Processo, Arquitetura e Segurança de Aplicação)

**Versão:** 3.4, de 27/12/2026 (Seção 29)  
**Aplica-se a:** todos os projetos Django do ecossistema (`~/projetos/django/`), desenvolvidos em WSL 2 (Windows + Ubuntu).  
**Posição no padrão de projeto (4 documentos):**

| Nº | Documento | Papel |
| :-: | :--- | :--- |
| ① | `agent_instructions_django.md` (este) | **Padrão global normativo** — vale para qualquer projeto Django do ecossistema. |
| ①-A | `cabeçalho de segurança.md` | **Anexo normativo do Doc ①**: cabeçalhos de segurança HTTP, CSP com nonce e CORS (meta A+ no securityheaders.com). Mesma autoridade do Doc ①. |
| ② | `project_spec.md` | **Mínimo geral do projeto/produto** — modelo a preencher; ponto de partida para as especificidades de cada aplicativo. |
| ③ | `dev_environment_guidelines.txt` | Registro narrativo do ambiente (referência humana; não normativo). |
| ④ | `makesystemagent.md` | **Registro consolidado de alterações por agentes** (regra RA-001) — fica em `projeto/`; **primeira leitura de todo agente**, em toda sessão e em projeto novo (Seção 7.8). |
| — | `projeto/design/` (`readme.md` + `modelo-adr.md`) | **Caderno de decisões (ADR)** — índice e modelo: o que se decidiu, o que foi ajustado e como foi programado (Seção 7.9). |

---

## 0. Escopo, Autoridade e Hierarquia Documental

### 0.1. Finalidade

Este documento estabelece as regras globais e mandatórias para:

- configuração do ambiente de desenvolvimento e isolamento do sistema;
- gerenciamento do ambiente Python e das dependências;
- proteção de credenciais e fluxo de trabalho Git;
- salvaguardas e protocolo de operação para agentes de IA;
- **arquitetura global de aplicação** (modularidade, camadas, identificadores, *tenancy-ready*, páginas públicas e **sistema de temas**);
- **baseline de segurança da aplicação Django** (HTTP, sessão, CSP, entrada validada no Front e no Back, autenticação, autorização, criptografia, rate limiting, erros, auditoria);
- **ciclo de vida da conta** (verificação em duas etapas, recuperação de senha em dois modos, senha temporária, troca obrigatória no primeiro acesso e tempo de expiração do login);
- **registro de decisões** (ADR em `projeto/design/`) e **escolha de padrões de projeto** pelo problema a resolver (Seção 10.7).

Ele é o **padrão global do ecossistema Django**. Foi consolidado a partir de três sistemas já construídos sob este ecossistema, extraindo o que se repete (e deve ser decidido uma única vez) e deixando para o Doc ② somente o que depende de produto.

O documento não define regras de negócio, requisitos funcionais, marca, conteúdo, perfis nomeados nem a matriz de permissões concreta de nenhum produto.

---

### 0.2. Mapa de domínios

Este documento está dividido em quatro domínios. Cada domínio responde a uma pergunta diferente e tem um dono diferente para o *valor* final.

| Domínio | Seções | Pergunta que responde | Onde fica o valor específico |
| :--- | :--- | :--- | :--- |
| **A — Ambiente e Processo** | §1–§8 | Onde e como desenvolver, versionar e operar com segurança? | Não há: é igual em todo projeto. |
| **B — Arquitetura Global de Aplicação** | §9–§11 | Como estruturar apps, camadas, identificadores, tenancy, interface-base, navegação e temas? | Doc ② (apps, menus, tema padrão, modelo de tenancy). |
| **C — Segurança Global da Aplicação** | §12–§21 | Qual o piso de segurança de qualquer aplicação Django do ecossistema? | Doc ② §10 (parâmetros e exceções justificadas). |
| **D — Qualidade, Entrega e Governança** | §22–§29 | Como testar, listar dependências, validar e relacionar-se com os docs do projeto? | Doc ② §11–§13. |

Para uma visão por assunto (em vez de por seção), consulte a tabela da Seção 0.5.

---

### 0.3. O que este documento NÃO cobre

Permanecem em documentação específica de cada projeto ou ambiente:

- infraestrutura de produção (hospedagem, proxy reverso, certificados, balanceamento, WAF/CDN, containers e orquestração, CI/CD);
- SGBD de produção, backup e recuperação de desastres;
- modelos de dados, regras de negócio e requisitos funcionais;
- contratos de APIs e integrações de domínio;
- marca, conteúdo, telas e **escolhas de tema** (modelo padrão, paleta, layouts) do briefing de design; o *mecanismo* de temas é global (Seções 11.5 a 11.12);
- perfis nomeados, hierarquia e matriz RBAC concreta;
- modelo de tenancy do produto (o contrato neutro é global, Seção 10.6);
- valores finais de parâmetros (limites de rate limit, tempo de sessão, hosts adicionais de CSP etc.);
- estratégia de testes específica do projeto;
- qualquer outra característica exclusiva de um projeto individual.

> **Mudança na v3.0:** HSTS, CSP, CSRF, cabeçalhos de segurança, autenticação, autorização, JWT/HMAC e rate limiting **deixaram** a lista de itens "não cobertos". Agora este documento define o **baseline** (valor-padrão seguro e mecanismo); o projeto só registra valores próprios ou exceções justificadas no Doc ②.
>
> **Mudança na v3.2:** 2FA, recuperação de senha (e-mail via `django-anymail` e redefinição por usuário com privilégio), senha temporária, troca obrigatória no primeiro acesso, tempo de expiração do login, `django-ratelimit` como biblioteca-padrão, validação de entrada no Front e no Back, limites de entrada e de gravação (teto padrão de até 5 MiB), cabeçalhos de segurança (Anexo ①-A), kit e destinos de erro e a bateria de segregação IDOR/BOLA passam a ter mecanismo e valores-padrão definidos aqui. O projeto registra só os valores próprios (Doc ② §9 e §10). As decisões do projeto passam a ter pasta própria (`projeto/design/`, Seção 7.9), e a escolha de padrão de projeto segue o método da Seção 10.7.

---

### 0.4. Hierarquia de documentos e Estrutura de Contexto

```text
~/projetos/
├── django/                                     <-- Diretório do Ecossistema Django
│   ├── idd_vX.Y/                              <-- IDD: origem do padrão, com os modelos em branco
│   │
│   ├── <nome_do_projeto_A>/                    <-- Raiz do Repositório Git do Projeto A
│   │   ├── AGENTS.md                          <-- Aponta para a pasta IDD (indicá-lo ao agente no início da sessão)
│   │   ├── idd_vX.Y/                          <-- IDD: cópia usada por este projeto, versionada no Git
│   │   │   ├── readme.md                      <-- O que é a pasta, versão e por onde começar
│   │   │   ├── padrao/                        <-- INSTRUÇÕES DE DESENVOLVIMENTO: iguais em todo projeto
│   │   │   │   ├── agent_instructions_django.md      ① PADRÃO GLOBAL NORMATIVO DJANGO
│   │   │   │   ├── cabeçalho de segurança.md         ①-A Anexo normativo: cabeçalhos HTTP, CSP com nonce, CORS
│   │   │   │   ├── dev_environment_guidelines.txt    ③ Referência narrativa de ambiente (não normativa)
│   │   │   │   ├── modelo-agents.md                  Modelo do AGENTS.md da raiz
│   │   │   │   ├── lnln/                             Especificação e motor do LNLN (§10.4)
│   │   │   │   ├── totp_2fa/                         2FA própria: TOTP (RFC 6238) e QR code (§16.5)
│   │   │   │   └── temas/                            Referências visuais dos temas
│   │   │   └── projeto/                       <-- DOCUMENTAÇÃO DE PROJETO: só deste sistema
│   │   │       ├── project_spec.md                   ② PRD + TRD mínimo do projeto/produto
│   │   │       ├── makesystemagent.md                ④ Registro de alterações por agentes (RA-001)
│   │   │       ├── regras_de_negocio.md              RF/RN detalhados
│   │   │       ├── design/                           Caderno de decisões: índice + adr-nnn-*.md (§7.9)
│   │   │       ├── (opcionais) architecture.md · database.md · api.md · testing.md · security.md
│   │   │       └── (quando houver) planos/ · manuais/ · referencias/
│   │   ├── .venv/                             <-- Ambiente virtual isolado (ignorado no Git)
│   │   ├── .env                               <-- Credenciais locais (ignorado no Git)
│   │   ├── .env.example
│   │   ├── .gitignore
│   │   ├── requirements.txt                   <-- Dependências de produção (§3.2)
│   │   ├── requirements.dev.txt               <-- Só desenvolvimento; inclui o de produção (§3.2)
│   │   ├── manage.py
│   │   └── apps/<app>/README.md               <-- Documentação individual de cada app (§9.3)
│   │
│   └── <nome_do_projeto_B>/                    <-- Raiz do Repositório Git do Projeto B
│
├── nodejs/                                    <-- Outros Ecossistemas (Exemplo)
└── rust/
```

**Pasta IDD** (Instruções de Desenvolvimento e Documentação de Projeto em Django). A raiz do projeto fica só com o que faz o sistema funcionar; a documentação fica na pasta IDD:

1. **A versão está no nome da pasta** (`idd_v` + versão), para ser vista sem abrir nenhum arquivo.
2. **`padrao/` não é editada no projeto.** Mudança no padrão é feita na origem, em `~/projetos/django/`, com versão nova. Valor ou exceção do projeto vai em `projeto/`.
3. **`projeto/` nunca é sobrescrita** por uma versão nova do padrão. Os modelos em branco são usados só na criação do projeto.
4. **Referências sem a versão:** nestes documentos, caminho que começa com `padrao/` ou `projeto/` parte da pasta IDD. No projeto, o nome completo da pasta aparece só no `AGENTS.md` e em `IDD_DIR`, no `settings.py` (Seção 12.3).
5. **Ficam na raiz**, por exigência de ferramenta ou deste padrão: `AGENTS.md`, `manage.py`, `requirements.txt`, `requirements.dev.txt`, `.env.example`, `.gitignore`, `tipos.json` e os arquivos lidos pela plataforma Git (`README.md`, `LICENSE`, `CONTRIBUTING.md` e `SECURITY.md`).
6. **Mudar de versão no projeto:**
   - renomear a pasta com `git mv`;
   - substituir `padrao/` pela da versão nova;
   - trazer para `projeto/` o que mudou nos modelos, **mesclando** e sem perder o que foi preenchido;
   - corrigir o `AGENTS.md` e o `IDD_DIR`;
   - executar os testes e registrar no Doc ④.

**Documentos novos:** todo documento criado durante o desenvolvimento DEVE ficar em `projeto/`, nunca na raiz nem em `padrao/`. Antes de criar, conferir se o conteúdo cabe em um documento que já existe.

| Tipo de documento | Onde fica |
| :--- | :--- |
| Decisão estruturante | `projeto/design/`, como ADR (Seção 7.9) |
| Requisito ou regra de negócio | `projeto/regras_de_negocio.md` |
| Plano ou estudo de funcionalidade | `projeto/planos/` |
| Manual do usuário ou de operação | `projeto/manuais/` |
| Material de terceiros (ex.: documentação de uma API externa) | `projeto/referencias/` |
| Outro assunto | `projeto/<assunto>.md` |

- **Pastas:** `planos/`, `manuais/` e `referencias/` só são criadas com o primeiro documento.
- **Índice:** todo documento novo entra na tabela da §0.4 do `project_spec.md`, no mesmo commit. O ADR entra só no índice do caderno.
- **Exceções:** o `README.md` de cada app fica junto do código (Seção 9.3), e os arquivos do item 5 acima ficam na raiz.
- **Fora do Git:** documento com segredos, dados pessoais, dados reais de cliente ou falhas ainda abertas NÃO DEVE ser versionado.

Precedência de instrução:

```text
Padrões e instruções superiores da plataforma/agente
                    │
                    ▼
       ① padrao/agent_instructions_django.md
             PADRÃO GLOBAL
                    │
                    ▼
       ② projeto/project_spec.md  ──►  projeto/regras_de_negocio.md · readme de cada app
                    │
                    ▼
       ④ projeto/makesystemagent.md  ──►  ponto de partida da sessão (registro; não cria regra)
                    │
                    ▼
             Tarefa específica
```

O Doc ④ **não é fonte de regra**: registra o que foi feito, o ponto de partida e as decisões já tomadas. Ele nunca afrouxa o Doc ① nem o Doc ②.

**Nomes de arquivos e pastas:** dentro da pasta IDD, DEVEM ser escritos só em **minúsculas** (ex.: `project_spec.md`, `projeto/design/adr-001-<titulo>.md`). **Fora dela**, os documentos que não fazem parte da IDD mantêm o nome convencional, em maiúsculas, que as ferramentas e a plataforma Git procuram: `AGENTS.md`, `README.md` (o da raiz e o de cada app), `CONTRIBUTING.md`, `SECURITY.md` e `LICENSE`. O Linux diferencia maiúsculas de minúsculas e o Windows não: nunca criar dois nomes que só mudem nisso, porque viram dois arquivos no Git e um só no Windows. Toda referência usa o nome exato do arquivo.

Exceções, que mantêm o nome original:

- nome exigido por ferramenta ou linguagem (ex.: `Dockerfile`, `Cargo.toml`, `Package.swift`, classes Java);
- arquivo copiado sem alteração de terceiros ou de outro repositório, quando o nome antigo for necessário para ele funcionar.

Renomear arquivo já versionado usa `git mv`, com as referências atualizadas no mesmo commit.

**Mapa PRD / TRD:**

| Documento de requisitos | Onde vive |
| :--- | :--- |
| **TRD global** (requisitos técnicos comuns a todo projeto) | ① este documento |
| **PRD do produto** (visão, perfis, escopo, AppFlow, landing, design) | ② `project_spec.md` §1–§6, com RF/RN detalhados em `regras_de_negocio.md` |
| **TRD do projeto** (topologia, dados, integrações, parâmetros, testes) | ② `project_spec.md` §7–§11 |

Documentos de um projeto podem **acrescentar** regras. Não podem eliminar ou enfraquecer uma regra global; qualquer desvio é uma **exceção registrada e justificada** no Doc ② §10.

---

### 0.5. Critério de classificação: o que é Doc ① e o que é Doc ②

Regra de decisão:

> Se vale para **qualquer** projeto Django do ecossistema sem alteração, é Doc ①. Se depende de produto, público, marca, dados ou negócio, é Doc ②. Quando houver um padrão seguro com ajuste possível, o **padrão** fica no Doc ① e o **valor/ajuste** fica no Doc ②.

| Assunto | Doc ① define (padrão) | Doc ② define (projeto/produto) |
| :--- | :--- | :--- |
| **CSP** | Diretivas-base restritivas, allowlist, **nonce**, report-only → enforce, `frame-ancestors 'none'`, endpoint de relatórios (Anexo ①-A §3) | Hosts adicionais; relaxamentos (ex.: `frame-ancestors 'self'` / `SAMEORIGIN`) com justificativa |
| **Cabeçalhos de segurança e CORS** | Tabela-mestre (HSTS, nosniff, Referrer-Policy, **Permissions-Policy**, COOP, CORP, COEP, `no-store`), obsoletos proibidos, CORS fechado por padrão, meta A+ (Anexo ①-A) | Recursos liberados na Permissions-Policy, origens de CORS, nota obtida (Doc ② §10.3) |
| **Páginas de erro e destinos** | Kit 400/401/403/404/429/500 criado **no início do projeto**; destino configurável de cada erro (página ou rota interna); API sempre JSON | Destino de cada erro por público, texto e tom (Doc ② §4.8) |
| **Cookies e sessão** | `HttpOnly` + `Secure` + `SameSite`; tokens fora de `localStorage` | Tempo de vida da sessão; exceções documentadas |
| **UUIDv4** | Regra, modelo base e rotas `<uuid:id>` | Lista de entidades que expõem identificador |
| **LNLN** | Em toda entidade com ID: coluna, motor, busca pelo corpo da requisição, limites e testes (Seção 10.4) | Entidades com LNLN, entradas que o recebem, limites calibrados (Doc ② §6.6, §8.2 e §10.1) |
| **Rate limiting** | `django-ratelimit` como biblioteca-padrão, helper no `core`, chaves, resposta 429, falha fechada, escopos mínimos, valores iniciais | Valores finais por rota |
| **Validação de entrada** | Validação no **Front e no Back** a partir da mesma fonte (form), sanitização no Back, confirmação do dado antes de gravar, teste de paridade Front × Back | Matriz de campos e regras próprias do produto (Doc ② §8.9) |
| **RBAC** | Mecanismo, matriz como dado, regras de elevação, default deny | Perfis nomeados, ordem de privilégio, matriz concreta, segregação de funções |
| **401 / 403 / 404** | Política de respostas e padrão de queryset escopado (IDOR/BOLA) | Classificação por recurso |
| **Cripto e segredos** | Argon2id, Fernet, HMAC/JWT, assinatura de webhooks, chaves no `.env` | Campos cifrados, provedores OAuth, integrações |
| **Menus / NAVBAR** | Toda função na aplicação (não só no Admin), agrupada por assunto, visibilidade por RBAC | Estrutura concreta de menus |
| **Landing / páginas públicas** | Rota `/` pública quando a visibilidade estiver ativa (RBAC: `site.visibilidade_publica`); `/` é o login quando desativada; requisitos técnicos | Estado inicial da visibilidade, páginas controláveis, conteúdo, benefícios, características, tom |
| **Páginas de erro** | Handlers 400/403/404/500, página e destino do 401, página do 429; `DEBUG=False`; sem vazar rotas | Texto, identidade, tom e destinos |
| **Dependências** | Dois arquivos, produção e desenvolvimento; o agente inspeciona e sugere, o usuário decide (Seções 3.2 e 7.7) | Pacotes do produto e o arquivo de cada um (registro no Doc ④) |
| **Modularidade** | Regras de app desacoplado e readme por app | Catálogo de apps do projeto |
| **Design / temas** | Sistema de temas: 10 modelos em 6 tons, quatro cores (Fundos, Destaques, Escritas, Barras), seletor de cores, 20 paletas, eixos de estilo, variantes de layout, CSS gerado, `base.html` como casca fina | Modelos habilitados, tema padrão, paleta e cores de marca, layouts por tipo de página, quem altera |
| **AppFlow / Onboarding** | Exige que existam | Fluxos, jornadas e tour do produto |
| **Regras de negócio** | — | `regras_de_negocio.md` |
| **Login** | Ordem do formulário (Esqueci minha senha abaixo do botão Entrar); login local + OAuth; fluxo senha → 2FA → troca obrigatória → home | Provedores habilitados, tela de login do produto |
| **2FA (TWOFACTOR)** | TOTP (RFC 6238) + códigos de recuperação; obrigatória para **todos os usuários**, desligável só em desenvolvimento local (`MFA_OBRIGATORIA` com `DEBUG=True`); segredo cifrado; códigos só em hash; bloqueio por erros | Isenção de algum grupo ou do perfil externo, nunca dos grupos 3 e 4 (exceção + ADR, Doc ② §9.3) |
| **Recuperação de senha** | Dois modos: **A** por e-mail (`django-anymail`), quando houver e-mail; **B** redefinição por usuário com privilégio, com senha temporária gerada na troca | Modo A habilitado ou não, provedor e remetente, validade da senha temporária, quem pode redefinir (Doc ② §9.2) |
| **Primeiro acesso** | Troca obrigatória de senha sempre que a senha não foi escolhida pelo titular | Primeira senha de contas novas: senha temporária ou convite (Doc ② §9.2) |
| **Expiração do login** | Tempo máximo de login + inatividade, aplicados no servidor; limites 1–7200 min; padrões 480/60; retomada só com a senha após inatividade; tokens de API na Seção 18.2 | Valores do produto e quem altera (Doc ② §9.3) |
| **Tenancy** | Contrato neutro (`TENANCY_MODE`, resolvedor, regras de preparação); padrão `single` | Modo escolhido, resolução do tenant, entidades com escopo, ADR |
| **Padrões de projeto** | Método: problema → padrão → peças → tripé; tabela de sinais dos 28 padrões; quando não usar; teste que prova o ganho (Seção 10.7) | Padrões aplicados, registrados no ADR ou no readme da app |
| **Decisões (ADR)** | Pasta `projeto/design/`, índice, cinco seções (Contexto, Decisão, **o que foi ajustado e como foi programado**, Consequência, Commit), gatilhos obrigatórios, teste do caderno (Seção 7.9) | Os ADRs do produto e os gatilhos adotados (Doc ② §13) |
| **Limites de entrada e de gravação** | Todo campo limitado; teto padrão de corpo, arquivo e gravação no banco **até 5 MiB** (geralmente entre 1 e 5 MiB; menor é permitido); acima disso só com ADR; rate limit combinado contra ZipBomb e ataques de esgotamento; helpers e *system check* no `core` (Seções 15.4, 15.5 e 19.4) | Limites por campo e por tipo de arquivo (Doc ② §8.9 e §10.1) |

---

### 0.6. Linguagem normativa

- **DEVE / NÃO DEVE:** obrigação. Desvio só como exceção registrada (Doc ② §10).
- **RECOMENDADO:** prática esperada; desvio exige apenas justificativa curta.
- **PODE:** opcional.

Todos os agentes de IA comunicam decisões, planos e relatórios em **português**, salvo pedido diferente do usuário.

---

### 0.7. Precedência sobre o material de referência

O arquivo (Doc ③):

`dev_environment_guidelines.txt`

(anteriormente nomeado `Ambiente_de_desenvolvimento_-_Django_-_Definição_do_fluxo_de_desenvolvimento_e_definições_de_segurança_e_escopo_básico.txt`)

é o documento de análise, referência técnica e registro do processo que deu origem ao domínio de ambiente deste padrão.

Ele pode ser consultado para:

- compreender o contexto das decisões;
- consultar explicações mais detalhadas;
- consultar o fluxo original;
- recuperar comandos e procedimentos de referência.

**O arquivo `.txt` não constitui fonte normativa de instruções operacionais para agentes de IA.**

Em caso de divergência entre o `.md` e o `.txt`, este documento prevalece.

Um agente de IA **não deve tratar a leitura do `.txt` como requisito obrigatório antes de executar uma tarefa**, quando as regras necessárias já estiverem definidas neste `.md`.

---

# PARTE A — DOMÍNIO: AMBIENTE E PROCESSO

*(§1–§8: válido para todo projeto, sem variação.)*

---

## 1. Bootstrap Único da Máquina Host

Esta seção deve ser executada **uma única vez por máquina**, antes de existir qualquer projeto Django.

Não repita estes passos a cada novo projeto.

---

### 1.1. Instalação de base no Windows

Executar o PowerShell como Administrador:

```powershell
# Instalar o WSL com Ubuntu
wsl --install -d Ubuntu
wsl --version

# Instalar o Git no Windows
# Utilizado para operações do host Windows quando necessário.
winget install --id Git.Git -e --source winget
git --version

# Instalar o VS Code
winget install --id Microsoft.VisualStudioCode -e --source winget
code --version

# Instalar a extensão oficial de conexão com WSL
code --install-extension ms-vscode-remote.remote-wsl
```

Ferramentas adicionais de CLI de terceiros são opcionais e permanecem fora do escopo mínimo deste documento.

Qualquer ferramenta adicional que venha a ser adotada como padrão global deverá ser avaliada e documentada separadamente.

---

### 1.2. Instalação de ferramentas nativas no Linux/WSL

No terminal Ubuntu/WSL:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install python3 python3-pip python3-venv python3-dev build-essential git -y
```

---

### 1.3. Quando repetir esta seção

Esta seção deve ser executada novamente somente quando:

- uma nova máquina for configurada;
- o ambiente WSL precisar ser reconstruído;
- houver uma alteração deliberada no padrão global de infraestrutura do ambiente.

Ela **não deve ser repetida para cada novo projeto Django**.

---

## 2. Topologia de Isolamento e Arquitetura de Execução

### 2.1. Regra de localização dos arquivos

Todos os projetos Django, seus arquivos de código, bancos locais e ambientes virtuais DEVEM residir no sistema de arquivos nativo do WSL 2, alocados dentro da pasta dedicada ao ecossistema Django.

O caminho padrão obrigatório é:

```text
~/projetos/django/<nome_do_projeto>/
```

ou:

```text
/home/<usuario>/projetos/django/<nome_do_projeto>/
```

É terminantemente proibido:
1. Criar projetos Django soltos diretamente na raiz de `~/projetos/`.
2. Utilizar partições montadas do Windows como local de desenvolvimento (ex: `/mnt/c/Users/...`).

O código Django, o ambiente virtual e os arquivos de desenvolvimento devem permanecer no filesystem Linux nativo (`ext4`).

---

### 2.2. Papel de cada camada

#### Windows Host

O Windows atua principalmente como camada de interface e host das ferramentas visuais, incluindo:

- VS Code;
- Windows Terminal;
- PowerShell;
- demais ferramentas GUI.

#### WSL 2 / Ubuntu

O WSL 2 constitui o ambiente de desenvolvimento Linux, contendo:

- Python;
- compiladores;
- bibliotecas nativas;
- ambiente virtual Python;
- Git utilizado no desenvolvimento;
- código dos projetos;
- bancos de dados locais;
- demais dependências de desenvolvimento.

#### VS Code + WSL

O VS Code deve utilizar a integração oficial com WSL.

A abertura do projeto deve ser realizada a partir do diretório específico do projeto no terminal Linux:

```bash
cd ~/projetos/django/<nome_do_projeto>
code .
```

---

## 3. Gerenciamento do Ambiente Virtual Python e Dependências

### 3.1. Isolamento de pacotes com `.venv`

Todo projeto Django DEVE possuir seu próprio ambiente virtual Python contido em sua respectiva pasta raiz.

Antes de executar:

- `manage.py`;
- scripts Python;
- testes;
- linters;
- ferramentas Python;
- `pip`;

o ambiente virtual correspondente ao projeto deve estar ativo.

O prompt do terminal deve apresentar:

```text
(.venv)
```

Ativação:

```bash
source .venv/bin/activate
```

É proibida a instalação de dependências do projeto por `pip` fora do ambiente virtual.

Se o sistema impedir a instalação global devido a restrições de ambiente gerenciado, deve-se utilizar ou criar o `.venv`.

---

### 3.2. Gerenciamento e registro de dependências

O projeto DEVE manter **dois arquivos de dependências**, versionados e com versões fixadas (`==`):

| Arquivo | O que contém | Onde é instalado |
| :--- | :--- | :--- |
| `requirements.txt` | **Produção:** só o que a aplicação precisa para ser preparada, iniciar e funcionar com `DEBUG=False` | Todos os ambientes; em homologação e produção, **só este** |
| `requirements.dev.txt` | **Desenvolvimento:** começa com `-r requirements.txt` e acrescenta teste, linter, depuração, auditoria e dados de exemplo | Máquina local e integração contínua |

```text
# requirements.dev.txt
-r requirements.txt
# abaixo, só o que é exclusivo de desenvolvimento, com versão fixada
```

**Por que separar:** pacote que a produção não usa é superfície de ataque sem benefício. O caso mais grave é o depurador interativo (ex.: o do Werkzeug), que, exposto, permite executar código no servidor.

**Regras:**

1. **Quem escolhe o arquivo é o usuário.** O agente inspeciona, sugere e aguarda (Seção 7.7).
2. Cada pacote fica em **um só** arquivo. O `requirements.dev.txt` já recebe os de produção pela linha `-r`.
3. As dependências trazidas por um pacote ficam no mesmo arquivo que ele. Se a produção também precisar de uma delas, ela fica no `requirements.txt`.
4. Homologação e produção **NÃO DEVEM** instalar o `requirements.dev.txt`.
5. App exclusiva de desenvolvimento **NÃO DEVE** estar em `INSTALLED_APPS`, `MIDDLEWARE` nem nas rotas com `DEBUG=False`. Código de produção não a importa.
6. **`pip freeze > requirements.txt` só é permitido na criação do projeto**, antes de instalar qualquer ferramenta de desenvolvimento. Depois disso, o comando copiaria as ferramentas locais para a produção.

**Registrar um pacote, depois da decisão do usuário:**

```bash
pip freeze > /tmp/antes.txt                      # 1. fotografia do ambiente
pip install <pacote>                             # 2. instalação autorizada
pip freeze | diff /tmp/antes.txt -               # 3. o que entrou (>) ou mudou de versão (< e >)
# 4. copiar as linhas novas (nome==versão) para o arquivo que o usuário escolheu e
#    corrigir, no arquivo em que já estiver, a versão que mudou
```

**Inspecionar** (só leitura): lista o que está instalado e não consta em nenhum dos dois arquivos com a mesma versão.

```bash
pip freeze | grep -vixFf <(cat requirements.txt requirements.dev.txt)
```

**Comprovar** que a produção funciona sem as ferramentas de desenvolvimento, em ambiente temporário:

```bash
python3 -m venv /tmp/venv-producao
/tmp/venv-producao/bin/pip install -r requirements.txt
/tmp/venv-producao/bin/pip check
/tmp/venv-producao/bin/python manage.py check --deploy    # com variáveis de produção simuladas
```

Outra ferramenta de gerenciamento PODE ser adotada pelo projeto, desde que mantenha a separação, as versões fixadas e a decisão do usuário.

---

### 3.3. Fluxo para projetos clonados

Ao clonar um repositório Django existente, `.venv` e `.env` não devem estar no Git por design.

Eles devem ser recriados localmente.

Fluxo:

```bash
# 1. Ir para a pasta do ecossistema Django
cd ~/projetos/django

# 2. Clonar o repositório
git clone <URL_DO_REPOSITORIO>

# 3. Entrar na pasta do projeto recém-clonado
cd <nome_do_projeto>

# 4. Criar o ambiente virtual local
python3 -m venv .venv

# 5. Ativar o ambiente virtual
source .venv/bin/activate

# 6. Atualizar pip
pip install --upgrade pip

# 7. Instalar as dependências registradas pelo projeto (produção + desenvolvimento)
pip install -r requirements.dev.txt
```

Se o projeto ainda não tiver o `requirements.dev.txt`, instale o `requirements.txt` e proponha a separação (Seção 7.7).

---

### 3.4. Criação e configuração do `.env` em projeto clonado

Antes de criar ou preencher o `.env`, verifique se existe:

```text
.env.example
```

Esse arquivo documenta as variáveis necessárias ao projeto.

Nunca adivinhe variáveis exigidas pela aplicação.

Nunca copie o `.env` de outro projeto.

Nunca utilize credenciais de produção em um ambiente local de desenvolvimento.

A `SECRET_KEY` deve ser exclusiva para o ambiente local daquele projeto/clone.

Gerar uma nova chave:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Variáveis adicionais, como:

```text
DB_PASSWORD
API_KEY
SERVICE_TOKEN
```

devem ser obtidas a partir da documentação específica do projeto ou de seu `.env.example`.


---

## 4. Segurança do Ambiente de Desenvolvimento, Variáveis de Ambiente e `.env`

### 4.1. Natureza da segurança definida neste documento

As regras desta seção tratam de:

- proteção básica do ambiente de desenvolvimento;
- proteção de credenciais;
- prevenção de exposição acidental de segredos;
- segurança do processo de desenvolvimento;
- segurança operacional durante utilização de agentes de IA.

Esta seção (Domínio A) trata da segurança do **ambiente e do processo**. O baseline de segurança da **aplicação** Django está na Parte C (§12–§21); valores específicos e exceções do projeto são registrados no Doc ② §10.

---

### 4.2. Isolamento de credenciais

É terminantemente proibido inserir diretamente no código-fonte:

- `SECRET_KEY`;
- senhas;
- credenciais de banco;
- chaves de API;
- tokens;
- credenciais de serviços;
- outros segredos.

Não devem ser armazenados diretamente em arquivos como:

```text
settings.py
models.py
views.py
scripts/
testes/
```

quando representarem valores secretos reais.

---

### 4.3. Arquivo `.env`

As configurações sensíveis e variáveis dinâmicas de desenvolvimento devem permanecer no arquivo físico:

```text
.env
```

localizado na raiz do projeto, no mesmo nível do:

```text
manage.py
```

O `.env` não deve ser versionado.

---

### 4.4. Integração com `django-environ`

O padrão global adotado para estes projetos Django utiliza `django-environ` para gerenciamento das variáveis de ambiente.

O `settings.py` deve utilizar conversão tipada das variáveis quando aplicável.

Para valores booleanos, é obrigatório utilizar conversão explícita.

Nunca utilizar:

```python
DEBUG = env('DEBUG')
```

como única forma de interpretar um booleano.

Utilizar:

```python
import environ
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False)
)

environ.Env.read_env(BASE_DIR / '.env')

SECRET_KEY = env('SECRET_KEY')
DEBUG = env.bool('DEBUG', default=False)
```

---

### 4.5. `DEBUG`

`DEBUG=False` é o valor padrão do código e do `.env.example`. `DEBUG=True` é uma escolha **só do `.env` local**, em servidor acessado apenas pela própria máquina.

**Trava obrigatória:** a aplicação NÃO DEVE iniciar com `DEBUG=True` e algum endereço externo em `ALLOWED_HOSTS` (domínio, túnel como o ngrok, IP de rede ou `*`). O `settings.py` levanta `ImproperlyConfigured` (Seção 12.3). O aviso do `check --deploy` não basta: ele não impede a publicação.

O valor padrão utilizado pelo código deve ser seguro:

```python
DEBUG = env.bool('DEBUG', default=False)
```

`DEBUG=False` é obrigatório em qualquer ambiente exposto (Seção 20.1). O baseline de configuração de segurança da aplicação (HTTPS, HSTS, cookies, CSP etc.) está na Seção 12; a infraestrutura de produção (hospedagem, proxy reverso, certificados) permanece em documentação específica do projeto.

Um agente de IA não deve presumir que uma configuração de desenvolvimento possa ser utilizada em produção.

---

### 4.6. `.env.example`

Todo projeto deve manter:

```text
.env.example
```

versionado no Git.

Esse arquivo deve conter os nomes das variáveis necessárias, mas não valores reais ou segredos.

Exemplo:

```env
SECRET_KEY=
DEBUG=False
DB_PASSWORD=
API_KEY=
```

Sempre que uma nova variável de ambiente for adicionada ao projeto, o `.env.example` deve ser atualizado no mesmo commit.

O `.env.example` é a variante documentacional destinada ao versionamento.

O `.env` físico permanece local e não deve ser commitado.

---

### 4.7. `.gitignore`

Antes de qualquer operação de `git add` ou `git commit`, o arquivo `.gitignore` deve existir na raiz do projeto.

O conjunto mínimo global deve conter:

```gitignore
.venv/
.env
*.pyc
__pycache__/
*.log
.DS_Store
media/
staticfiles/
```

Arquivos específicos do projeto podem ser adicionados posteriormente conforme suas necessidades.

Por exemplo, se o projeto utilizar SQLite local:

```gitignore
db.sqlite3
```

deve ser incluído.


---

## 5. Identidade e Privacidade do Git

### 5.1. Política geral de e-mail

Para evitar exposição desnecessária de endereço de e-mail pessoal em históricos e repositórios públicos do GitHub, o padrão global recomendado é utilizar o endereço mascarado `noreply` fornecido pelo próprio GitHub.

Formato:

```text
ID+usuario@users.noreply.github.com
```

Cada colaborador deve utilizar seu próprio alias.

---

### 5.2. Configuração genérica

A configuração deve utilizar os dados correspondentes à própria conta:

```bash
git config --global user.name "SEU_USUARIO_GITHUB"
git config --global user.email "SEU_ID+SEU_USUARIO@users.noreply.github.com"
```

**Não deve existir neste documento global um endereço específico de uma conta individual.**

Os valores concretos devem ser obtidos pelo próprio colaborador nas configurações da sua conta GitHub.

---

### 5.3. Verificação obrigatória

Antes de realizar commits:

```bash
git config user.email
```

O endereço retornado deve utilizar:

```text
users.noreply.github.com
```

Se retornar um endereço pessoal ou estiver vazio, o agente de IA deve interromper a operação e informar o problema ao usuário.

Um agente de IA não deve configurar arbitrariamente um endereço pessoal para resolver a ausência de configuração.

---

## 6. Fluxo de Trabalho Git

### 6.1. Isolamento de branches

É expressamente proibido desenvolver ou realizar commits diretamente na branch principal:

```text
main
```

ou:

```text
master
```

Todo trabalho deve ocorrer em uma branch específica.

Padrão:

```text
tipo/descricao-kebab-case
```

Tipos globais:

```text
feat/
fix/
refactor/
style/
docs/
test/
chore/
```

Exemplos:

```text
feat/modulo-produtos
fix/erro-autenticacao
refactor/estrutura-servicos
style/ajustes-layout
docs/atualizacao-documentacao
test/cobertura-produtos
chore/atualizacao-dependencias
```

---

### 6.2. Início de uma tarefa nova

```bash
git checkout main
git pull origin main
git switch -c tipo/nome-da-branch
```

---

### 6.3. Retomada de tarefa em andamento

```bash
git checkout tipo/nome-da-branch
git pull origin main
```

A atualização da branch de trabalho deve preservar as alterações locais.

Em caso de conflito, seguir as regras da Seção 7.

---

### 6.4. Auditoria antes do commit

Antes de preparar alterações:

```bash
git status
git diff
```

Verificar especialmente:

- `.env`;
- `.venv`;
- tokens;
- credenciais;
- logs;
- arquivos temporários;
- dados de teste sensíveis;
- informações pessoais;
- artefatos de depuração.

Somente depois da inspeção:

```bash
git add .
```

Após o staging, executar novamente:

```bash
git status
```

e verificar o conteúdo que será enviado ao commit.

---

### 6.5. Conventional Commits

As mensagens de commit devem seguir:

```text
tipo(escopo-opcional): descrição concisa no imperativo
```

Exemplos:

```bash
git commit -m "feat(auth): implementa autenticacao baseada em tokens JWT"
```

```bash
git commit -m "fix(settings): adiciona conversao booleana para flag DEBUG"
```

```bash
git commit -m "chore(deps): atualiza requirements com django-environ"
```

---

### 6.6. Publicação da branch

Primeiro envio:

```bash
git push -u origin tipo/nome-da-branch
```

Envios subsequentes:

```bash
git push
```

O push da branch de trabalho pode ser utilizado como mecanismo de preservação remota do trabalho em andamento.

---

### 6.7. Conclusão da tarefa

A funcionalidade deve ser concluída através de Pull Request.

Fluxo:

```text
branch de trabalho
       │
       ▼
     push
       │
       ▼
 Pull Request
       │
       ▼
 revisão humana
       │
       ▼
    merge
       │
       ▼
     main
```

O merge deve ocorrer através da plataforma remota e após revisão adequada.

Depois do merge:

```bash
git checkout main
git pull origin main
git branch -d tipo/nome-da-branch
git fetch --prune
```

---

## 7. Salvaguardas para Agentes de IA em Operações Git

### 7.1. Princípio de autorização

A capacidade técnica de executar um comando **não equivale à autorização para executá-lo**.

Um agente de IA deve respeitar as regras deste documento mesmo quando possua permissões técnicas suficientes para ignorá-las.

---

### 7.2. Comandos que exigem confirmação explícita

Um agente de IA **NUNCA deve executar por iniciativa própria**:

```text
git push --force
git push -f
git push --force-with-lease
git reset --hard
git clean -fd
git branch -D
git push origin --delete <branch>
git rebase
git commit --amend
```

quando a operação puder resultar em perda de trabalho, reescrita de histórico ou alteração destrutiva.

**Mudar a versão do Python ou do Django** também exige confirmação explícita do usuário, a cada vez, inclusive em correção de segurança (Seção 22.2).

Antes de executar uma dessas operações, o agente deve:

1. interromper a operação;
2. explicar ao usuário o que o comando fará;
3. informar a consequência potencial;
4. solicitar confirmação explícita;
5. somente prosseguir após a confirmação.

---

### 7.3. Pull Requests e merge

Um agente de IA não deve aprovar ou realizar merge de Pull Request sem revisão humana quando isso estiver sob sua capacidade de execução.

A revisão humana constitui uma barreira adicional contra:

- código incorreto;
- alterações inesperadas;
- exposição de segredos;
- alterações destrutivas;
- mudanças não solicitadas.

---

### 7.4. Erros e conflitos

Se um comando Git falhar ou resultar em conflito, o agente deve:

1. preservar o estado atual;
2. informar o erro ao usuário;
3. apresentar opções possíveis;
4. aguardar orientação quando uma ação puder causar perda de dados.

O agente não deve tentar resolver automaticamente o problema utilizando comandos destrutivos.

---

### 7.5. Arquivos locais protegidos

Um agente não deve excluir sem confirmação explícita:

```text
.env
db.sqlite3
.venv/
```

mesmo que a exclusão pareça ser uma solução para um problema de ambiente.

A existência de um problema técnico não autoriza automaticamente a remoção de dados locais.

---

### 7.6. Protocolo de plano e confirmação (toda iteração)

A cada nova tarefa/prompt, o agente DEVE:

1. **Ler** este documento, o `project_spec.md` (Doc ②), o `regras_de_negocio.md`, o índice `projeto/design/readme.md` (e os ADRs afetados), os `README.md` dos apps afetados e o `makesystemagent.md` (Doc ④: §2 Ponto de Partida e a entrada mais recente) antes de propor qualquer mudança.
2. **Apresentar um plano de ação detalhado** antes de executar: arquivos afetados, migrações, dependências novas (com justificativa e arquivo de destino, Seção 7.7), riscos, testes previstos e, quando houver, o **padrão de projeto** escolhido pelo método da Seção 10.7 e o **ADR** a registrar (Seção 7.9).
3. **Aguardar confirmação humana explícita.** Sem confirmação, o agente apenas lê e analisa. Não cria nem altera arquivos, não instala pacotes, não gera/aplica migrações e não executa comandos destrutivos.
4. **Comunicar em português.**
5. **Reportar ao final:** o que foi feito, resultado dos testes e pendências, e **registrar a alteração no Doc ④** (Seção 7.8).

O usuário pode dispensar o plano prévio para uma tarefa, de forma explícita. Essa dispensa **nunca** afrouxa a Seção 7.2.

---

### 7.7. Dependências novas

Nenhuma dependência é adicionada sem constar no plano aprovado, com: finalidade, alternativa em biblioteca padrão/Django, impacto de segurança e **arquivo de destino** (Seção 3.2). Toda adição atualiza o arquivo escolhido no mesmo commit (Conventional Commit `chore(deps)`).

#### Produção ou desenvolvimento: o agente sugere, o usuário decide

A cada ferramenta ou biblioteca nova, o agente DEVE:

1. **Inspecionar** onde ela é usada: importações, `INSTALLED_APPS`, `MIDDLEWARE`, rotas, comandos de preparação e de início da aplicação, e as dependências que ela traz.
2. **Sugerir** um dos arquivos, com o motivo, pela tabela abaixo.
3. **Perguntar e aguardar** a resposta do usuário:

   > A ferramenta `<pacote>` serve para `<finalidade>` e é usada em `<onde>`. Ela deve entrar no `requirements.txt` (produção e desenvolvimento) ou apenas no `requirements.dev.txt` (só desenvolvimento)? Sugiro `<arquivo>`, porque `<motivo>`.

4. **Registrar** no arquivo escolhido e anotar a decisão no Doc ④ (Seção 7.8).

| Pergunta | Sugestão |
| :--- | :--- |
| A aplicação precisa dela para ser preparada, iniciar, migrar ou atender com `DEBUG=False`? | `requirements.txt` |
| Só serve para testar, depurar, formatar, analisar, auditar ou gerar dados de exemplo? | `requirements.dev.txt` |
| Só a produção usa (ex.: cliente do Redis, driver do banco, servidor de aplicação)? | `requirements.txt` |
| Serve aos dois ambientes? | `requirements.txt`, sem repetir no outro |
| Não foi possível confirmar o uso? | Nenhum: informar a dúvida e aguardar |

**O que o agente NÃO DEVE fazer sem a decisão expressa do usuário:**

- incluir, remover ou mover pacote entre os dois arquivos;
- tratar a aprovação genérica do plano como escolha, se o arquivo de destino não estava escrito nele;
- interpretar falta de resposta como autorização;
- sobrescrever qualquer dos arquivos com `pip freeze`.

**Verificação contínua:** o agente repete a inspeção da Seção 3.2 antes de todo merge que altere dependências e antes de cada publicação. Se encontrar pacote no arquivo errado, sem registro ou sem uso, **apresenta a lista com a sugestão para cada um e aguarda**. O mesmo vale para projeto existente com um só `requirements.txt`: a separação é proposta item a item e só é feita depois da decisão do usuário.

#### Versão: testar, congelar e só depois propor outra

Vale para todo pacote dos dois arquivos:

1. **Escolher** a versão estável mais recente compatível com o projeto. Versão de teste não entra.
2. **Testar** com ela: suíte de testes, `pip check` e `pip-audit`.
3. **Congelar** exatamente a versão testada, com `==` (ex.: `redis==8.2.1`). `>=`, `~=` e pacote sem versão NÃO DEVEM ficar nos arquivos.
4. **Manter** a congelada, mesmo que saia outra maior. O `pip-audit` e os avisos automáticos (ex.: Dependabot) indicam quando propor a troca.
5. **Atualizar** repetindo os passos 1 a 3 e registrando no Doc ④. Versão com mudanças incompatíveis entra em plano aprovado. Os demais pacotes não exigem confirmação a cada atualização, desde que os testes e a auditoria passem; **Python e Django sempre exigem** (Seção 22.2).

`pip freeze` serve para consultar a versão instalada; só gera o `requirements.txt` na criação do projeto (Seção 3.2).

As dependências marcadas como **Sempre** na Seção 22.2 já são decisão do ecossistema, inclusive o destino (`requirements.txt`): entram no plano apenas como item de instalação, sem nova justificativa. Atualizar a versão de um pacote não muda o seu arquivo. A versão do Python e do Django só muda com confirmação do usuário (Seção 22.2).

---

### 7.8. Registro de alterações por agentes (`makesystemagent.md`, regra RA-001)

Todo projeto mantém em `projeto/` o `makesystemagent.md` (Doc ④), que nasce do modelo da pasta IDD (Seção 0.4).

1. **É a primeira leitura do agente, antes deste documento, em toda sessão e também em projeto novo.** O `AGENTS.md` da raiz abre com essa ordem.
2. **Projeto novo:** a entrada **#001** é a primeira alteração do agente, antes de criar app, configuração ou código. Começar sem ela é descumprimento da RA-001; se acontecer, o agente para, registra o que já fez e só então continua.
3. **Ao iniciar a sessão:** ler o §2 (Ponto de Partida Atual) e a entrada mais recente; conferir com o repositório (`git status`, `git log --oneline -5`, branch atual). Havendo divergência, **prevalece o repositório**, e a divergência vira uma entrada nova antes de qualquer outra alteração.
4. **Ao terminar qualquer alteração** (código, documentação, configuração, dependências, migrações, estáticos, templates, testes): nova entrada no registro (modelo do próprio Doc ④) e §2 atualizado, **no mesmo commit/PR** da alteração.
5. **Alteração sem entrada não está concluída:** o agente confere o registro antes de dizer que terminou.
6. Passo não executado (commit, push, PR, merge, teste): registrar `N/A — motivo` ou `Pendente — motivo`.
7. **O registro só cresce:** correção é uma entrada nova que cita a anterior.
8. Nunca registrar segredos, senhas (inclusive temporárias), tokens, chaves, dados pessoais ou dados reais de cliente.
9. O registro não substitui a Seção 7: commit, push, PR e merge continuam dependendo de pedido e de autorização humana.

---

### 7.9. Caderno de decisões (ADR) em `projeto/design/`

Todo projeto mantém a pasta **`projeto/design/`** com os registros de decisão de arquitetura (ADR). A seção "Alternativa Descartada" não é obrigatória. No lugar dela, cada ADR registra **o que foi ajustado e como foi programado** para cumprir a decisão.

**Papel de cada documento:**

| Documento | Guarda | Não guarda |
| :--- | :--- | :--- |
| `project_spec.md` (Doc ②) | Requisitos e valores do produto (PRD + TRD mínimo); gatilhos de ADR adotados (§13) | O porquê e o como de cada decisão |
| `projeto/design/adr-nnn-*.md` | **Uma decisão por arquivo:** o problema, o que se decidiu, o que foi ajustado, como foi programado, ganhos e custos, commits | Histórico de sessões |
| `projeto/design/readme.md` | **Índice** de todos os ADRs (fonte única da lista) | Conteúdo das decisões |
| `makesystemagent.md` (Doc ④) | Cada alteração, em ordem; decisões pequenas que não exigem ADR; citação do ADR quando houver | O texto do ADR |

**Estrutura da pasta:**

```text
projeto/design/
├── readme.md                          índice (modelo do ecossistema)
├── modelo-adr.md                      modelo das cinco seções (não é um ADR)
├── adr-001-<titulo-em-kebab-case>.md
├── adr-002-<titulo-em-kebab-case>.md
└── <imagens e anexos>                 nomeados pelo ADR (ex.: adr-007-fluxo.png)
```

**As cinco seções obrigatórias de cada ADR** (título: `# ADR NNN — <título da decisão>`):

| Seção | Conteúdo |
| :--- | :--- |
| **1. Contexto** | O problema real de arquitetura, regra de negócio ou exigência deste padrão que motivou a decisão. |
| **2. Decisão** | A solução adotada e como ela protege a regra ou invariante. Valores e parâmetros escolhidos. |
| **3. Implementação: o que foi ajustado e como foi programado** | **Ajustes:** lista de ações, cada uma com o caminho do arquivo (apps, models, migrações, settings, templates, estáticos, `.env.example`); item ainda não feito fica como `☐` pendente. **Programação:** classes, funções e fluxo, com trechos curtos quando ajudarem. Quando a decisão aplica um **padrão de projeto**, segue o método da Seção 10.7: problema → padrão (com "quando não usar" conferido) → peças → tripé de cada peça. **Comprovação:** testes e *system checks* que provam a decisão. |
| **4. Consequência** | **Ganhos reais** e **custos e limitações assumidas**. |
| **5. Commit** | Hash curto (7 dígitos) e mensagem do commit principal, commits complementares, PR e entrada do Doc ④ (`#NNN`). Enquanto não houver commit: `Pendente — motivo`. |
| 6. Histórico de Evolução *(quando houver revisão)* | Uma subseção por versão (`Versão 1 — …`, `Versão 2 — …`), com o que mudou e por quê. |

Alternativas estudadas podem constar no Contexto, em poucas linhas, **sem obrigação de justificar o descarte**.

**Regras:**

1. **Numeração única e crescente:** `ADR-001`, `ADR-002`… Um número é uma decisão; nunca dois arquivos com o mesmo número. O código da decisão é escrito em maiúsculas (`ADR-001`); o nome do arquivo, em minúsculas (`adr-001-….md`).
2. **Revisão da mesma decisão:** no próprio arquivo, com a nota `> **Revisão (vN):** …` logo abaixo do título e a Seção 6 preenchida. O texto anterior que mudar de sentido fica preservado na Seção 6.
3. **Decisão nova que substitui outra:** novo número. O ADR antigo recebe no topo `> **Substituído pelo ADR NNN.**` e **não é apagado**.
4. **Índice sempre atualizado** no mesmo commit/PR do ADR: Identificador · Título da decisão · Padrão/tema central · Commit · Arquivo (link **relativo**, ex.: `[ADR-003](adr-003-tenancy-row.md)`).
5. **O agente redige, o humano decide:** o ADR entra no plano da tarefa (Seção 7.6). A decisão só é registrada como tomada depois da confirmação humana. A Seção 3 é atualizada conforme a implementação avança, e a Seção 5 quando houver commit.
6. **ADR é obrigatório** para:
   - modo de tenancy diferente de `single` (Seção 10.6), citado em `TENANCY_ADR` no `settings.py`;
   - PK inteira com `public_id` (Seção 10.4);
   - índice cego para campo cifrado (Seção 18.1);
   - implementação de 2FA diferente do padrão, ou isenção de 2FA para algum grupo ou perfil (Seção 16.5);
   - limite de entrada acima do teto padrão de 5 MiB, ou arquivo/binário gravado no banco (Seção 15.4), citado em `ENTRADA_LIMITES_ADR`;
   - dependência que muda a arquitetura (fila, cache obrigatório, outro banco, armazenamento externo);
   - qualquer exceção estrutural ou permanente a este documento ou ao Anexo ①-A.
7. **ADR é recomendado** para toda decisão estruturante do produto: padrão de projeto adotado, modelagem central, integração externa, estratégia de sincronização ou de concorrência.
8. **Baseline não é ADR do projeto:** o que este documento já decide não é reaberto por ADR. Reabrir exige revisão do Doc ①.
9. Nunca registrar segredos, senhas, tokens, chaves, dados pessoais ou dados reais de cliente. Usar exemplos fictícios.
10. Declaração de uso de IA no ADR, quando o contexto exigir (ex.: acadêmico): uma linha em citação logo abaixo do título.
11. Conventional Commit para documentação de decisão: `docs(adr): registrar ADR-00N <assunto>`.

**Teste do caderno** (no `core`, junto da suíte do projeto):

```python
# apps/core/tests/test_caderno_design.py — coerência do caderno de decisões (Seção 7.9)
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

PASTA = Path(settings.IDD_DIR) / 'projeto' / 'design'
SECOES = ('## 1. Contexto', '## 2. Decisão', '## 3. Implementação', '## 4. Consequência', '## 5. Commit')


def adrs():
    return sorted(PASTA.glob('adr-[0-9][0-9][0-9]-*.md'))


class CadernoDesignTests(SimpleTestCase):
    def test_numeracao_unica(self):
        numeros = [arquivo.name[:7] for arquivo in adrs()]
        self.assertEqual(len(numeros), len(set(numeros)), 'dois arquivos com o mesmo número de ADR')

    def test_cinco_secoes_e_indice(self):
        indice = (PASTA / 'readme.md').read_text(encoding='utf-8')
        for arquivo in adrs():
            texto = arquivo.read_text(encoding='utf-8')
            with self.subTest(adr=arquivo.name):
                for secao in SECOES:
                    self.assertRegex(texto, rf'(?m)^{re.escape(secao)}', f'falta a seção "{secao}"')
                self.assertIn(f']({arquivo.name})', indice, 'ADR fora do índice')

    def test_gatilhos_ativos_citam_adr_existente(self):
        gatilhos = {'TENANCY_ADR': getattr(settings, 'TENANCY_MODE', 'single') != 'single',
                    'ENTRADA_LIMITES_ADR': False}            # este é exigido pelo check core.E002
        for nome, obrigatorio in gatilhos.items():
            codigo = getattr(settings, nome, '')
            with self.subTest(setting=nome):
                if obrigatorio:
                    self.assertTrue(codigo, f'{nome} é obrigatório neste modo')
                if codigo:
                    self.assertEqual(len(list(PASTA.glob(f'{codigo.lower()}-*.md'))), 1, f'{codigo}: ausente ou duplicado em projeto/design/')
```

O modelo do índice (`projeto/design/readme.md`) e o do ADR (`projeto/design/modelo-adr.md`) já vêm na pasta IDD, copiada na criação do projeto (Seção 23.1).

---

## 8. Segurança do Processo de Desenvolvimento

Esta seção estabelece controles globais relacionados ao processo de desenvolvimento.

Ela trata do **processo**; a segurança da aplicação está na Parte C (§12–§21).

Os controles globais incluem:

```text
Credenciais
   │
   ├── não hardcode
   ├── .env local
   └── .env.example sem segredos

Código
   │
   ├── Git
   ├── branches
   ├── revisão
   └── histórico

Agente de IA
   │
   ├── autorização explícita
   ├── proteção contra operações destrutivas
   └── revisão humana

Ambiente
   │
   ├── WSL 2
   ├── filesystem Linux
   └── .venv isolado
```

O baseline de segurança da aplicação Django está na Parte C (§12–§21); valores específicos e exceções do projeto ficam no Doc ② §10.

---

# PARTE B — DOMÍNIO: ARQUITETURA GLOBAL DE APLICAÇÃO

*(§9–§11: como estruturar. Os valores e a composição concreta do projeto ficam no Doc ②.)*

---

## 9. Arquitetura Modular e Desacoplamento

### 9.1. Princípio

O sistema DEVE ser modular, com o **máximo de desacoplamento possível**. Em Django/Python, quanto melhor separadas estiverem as aplicações e funcionalidades, mais fácil é reaproveitar uma app em novos projetos. Por isso, **documentar cada app individualmente é obrigatório** (Seção 9.3).

---

### 9.2. Regras de desacoplamento

1. **Localização:** apps ficam em `apps/<nome_app>/`, cada uma com `AppConfig` próprio (`name = 'apps.<nome_app>'`), `models`, `services`, `forms`, `views`, `urls`, `templates`, `static` e `tests` internos.
2. **Direção de dependência:** apps de domínio dependem de `core`; `core` nunca depende de app de domínio. É proibida importação circular.
3. **Entre apps de domínio:** comunicação por `services` públicos, sinais ou interfaces declaradas no readme. Evitar importar `models`/`views` de outra app de domínio.
4. **Usuário:** usar `settings.AUTH_USER_MODEL` e `get_user_model()`; nunca importar a classe de usuário diretamente. Relações por string (`'app.Model'`).
5. **Configuração:** chaves de settings da app prefixadas (`<APP>_...`) e lidas com `getattr(settings, 'CHAVE', padrao)`. A app funciona com valores-padrão seguros.
6. **Namespacing:** templates em `templates/<app>/`, estáticos em `static/<app>/`, URLs com `app_name`, nomes de rota estáveis.
7. **RBAC:** as funcionalidades (permissões) expostas pela app são declaradas na própria app e registradas na matriz (Seção 17.4).
8. **Testes:** dentro da app, executáveis isoladamente (`python manage.py test apps.<nome_app>`).
9. **Sem regra de produto em app reutilizável.** Regras específicas ficam em app de domínio do projeto.
10. **Tenancy:** a app declara quais modelos têm escopo de tenant e funciona em modo `single` sem alteração (Seção 10.6).

---

### 9.3. Documentação individual de cada app

Cada app possui `apps/<nome_app>/README.md` com, no mínimo:

| Item | Conteúdo |
| :--- | :--- |
| Finalidade | O que a app faz e o que **não** faz. |
| Dependências | Outras apps, pacotes e chaves de settings/`.env`. |
| Modelos | Entidades, relações, identificadores (UUID e LNLN) e **quais têm escopo de tenant** (Seção 10.6). |
| Serviços públicos | Funções/classes que outras apps podem chamar. |
| URLs e permissões | Rotas (`name`) e funcionalidades RBAC exigidas. |
| Instalação em novo projeto | `INSTALLED_APPS`, `urls`, settings, migrações. |
| Testes e changelog | Como rodar e histórico de mudanças. |

Uma app nova ou alterada sem readme atualizado **não está concluída** (Doc ② §12, Definition of Done).

---

### 9.4. Catálogo de apps reutilizáveis (proposta)

| App | Responsabilidade |
| :--- | :--- |
| `core` | Utilitários transversais: criptografia (Fernet), model-base com UUID e timestamps, LNLN (`core/codigos.py` e `core/busca_codigo.py`, Seções 10.4 e 19.4), resolvedor de tenant, handlers de erro, helper de rate limit sobre `django-ratelimit` (`core/ratelimit.py`), **normalizadores e validadores compartilhados** (Seção 15.2), configuração de e-mail (Seção 16.9). |
| `accounts` | Usuário customizado (UUID), perfis, matriz RBAC, login local, OAuth, **2FA**, **recuperação de senha (modos A e B)**, **senha temporária e troca obrigatória**, **política de acesso (expiração do login)** e middleware de sessão segura. |
| `audit` | Histórico auditável (quem, quando, o quê, origem). |
| `site` | Landing/apresentação (com visibilidade controlada pelo RBAC), páginas institucionais, páginas de erro, **tema (`ConfigTema`)** e configurações do site. |
| `<dominio>` | Apps específicas do produto (Doc ② §1.5). |

---

## 10. Camadas, Dados e Identificadores

### 10.1. Camadas

| Arquivo | Responsabilidade |
| :--- | :--- |
| `models.py` | Persistência e invariantes de dados. |
| `forms.py` | Entrada e validação de interface. |
| `services.py` | Regras de negócio, cálculos e orquestração. |
| `views.py` | Controladores enxutos: recebem, delegam, respondem. |

---

### 10.2. Transações e concorrência

Operações críticas que envolvem múltiplos registros ou invariantes (conflito de recursos, capacidade, saldo, estado) DEVEM usar `django.db.transaction.atomic()` e barrar a operação com **erro claro**, nunca com aviso ignorável. Quando possível, reforçar a invariante também no banco (Seção 10.5). Observação: `select_for_update()` não tem efeito em SQLite.

---

### 10.3. Máquinas de estado e histórico

Transições de status são validadas em `services.py` contra uma tabela explícita de transições permitidas. Toda transição grava histórico auditável (quem, quando, de → para) e, quando a regra exigir (ex.: recusa), **justificativa obrigatória**.

---

### 10.4. Identificadores: UUIDv4

Para mitigar enumeração de recursos (IDOR/BOLA) e fingerprinting temporal:

1. Todo identificador exposto (URLs, APIs, templates) de **usuários e recursos do sistema** é **UUIDv4**, com o módulo nativo (`import uuid`), sem dependência extra. A regra vale principalmente para rotas públicas e se estende a todos os recursos.
2. Modelo-base em `core`:

```python
import uuid
from django.db import models

class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True
```

3. Rotas usam `<uuid:id>`. `<int:pk>` é proibido em rotas de recursos.
4. O **usuário customizado com chave UUID deve existir antes da primeira migração** (`AUTH_USER_MODEL`); alterá-lo depois é custoso.
5. **UUID não é autorização.** Continuam obrigatórias as checagens de propriedade/permissão (Seção 17.3).
6. UUID não é segredo nem token de acesso. Tokens seguem a Seção 18.
7. Alternativa aceita: PK inteira interna + campo `public_id` UUID, quando uma app exigir PK sequencial. Registrar em ADR (Seção 7.9).
8. **Número sequencial nunca aparece para as pessoas.** O código que elas leem, ditam ou digitam é o LNLN, abaixo, que toda entidade com ID tem.

#### LNLN: o código que as pessoas leem

O LNLN é um identificador de 16 caracteres, com verificador contra erro de digitação (ex.: `Q9N5-S3F4-V6F3-Z3K5`). **Este é o único ponto do padrão que informa a pasta e a versão:** `padrao/lnln/`, **versão 1.0.2**. A pasta traz só o necessário para Python e Django; os demais motores e materiais estão no repositório oficial, <https://github.com/osnrjr/lnln>. Formato, pesos e cálculo estão em `lnln/lnln.md` e não são copiados aqui; os demais trechos dizem "LNLN (Seção 10.4)".

| Identificador | Onde aparece | Pode ser visto? |
| :--- | :--- | :-: |
| Chave sequencial | Em lugar nenhum fora do banco | **Não**: entrega o vizinho |
| **UUIDv4** | Rota da página e da API: `/pedidos/<uuid>/` | Sim |
| **LNLN** | Tela, recibo, atendimento e campo de busca | Sim |

1. **Obrigatório em toda entidade que tenha ID**, isto é, todo modelo do projeto com chave própria, inclusive usuário, configuração, histórico, log e tabela de apoio (Doc ② §8.2). O critério é ter ID, e não aparecer na tela nem ter endereço público. **Fora da regra**, por não serem do projeto ou não terem ID próprio:
   - tabelas do Django e de bibliotecas;
   - tabela de ligação criada automaticamente por `ManyToManyField` (com modelo próprio em `through`, a regra vale);
   - `CodigoEmitido`, cuja chave já é o código.
   - Onde o registro é mostrado, o código aparece junto. Entidade sem tela tem o código no banco, e a busca pode mostrar uma ficha só com campos não sensíveis.
2. **Nunca em rota nem em *query string*.** A busca envia o LNLN no corpo da requisição (`POST`) e, se a pessoa tiver permissão, leva à página pelo UUID.
3. **Não elimina IDOR nem BOLA e não é autorização.** Continua valendo o queryset escopado (Seção 17.3). O LNLN evita que o próximo código seja deduzido; o limite de tentativas (Seção 19.4) e o registro (Seção 21.1) tornam a busca visível.
4. **Ordem de implantação:** (1) autorização em todo acesso a registro, a única que corrige IDOR e BOLA; (2) teste com dois usuários, usando o código verdadeiro do outro; (3) LNLN no lugar do número exposto; (4) limite de tentativas; (5) registro e alerta. Não apresentar o LNLN como proteção sem os dois primeiros.
5. **No banco,** só a forma de texto: 16 caracteres, maiúsculas, sem hífen, com `UNIQUE` e `CHECK` (Seção 10.5). Não usar `BIGINT`. O hífen é só de exibição.
6. **Motor:** copiar, **sem alterar**, `lnln.py` e `registro.py` (de `padrao/lnln/referencia/python/`) e o `license` para `libs/lnln/` do projeto. O hash dos dois módulos está em `lnln/readme.md`. Na tela, o form confere só o tamanho e a forma (`maxlength` e `pattern`, Seção 15.2); o **verificador é conferido no servidor**, pelo motor em Python, que avisa do erro de digitação (Seção 19.4). Não se copia motor em outra linguagem para o projeto.
7. **Tipos:** cada classe tem o seu, sorteado uma vez e guardado em `tipos.json`, na raiz do projeto. O arquivo **é versionado** e nunca é editado à mão: perdê-lo é pior do que perder a chave.
8. **`LNLN_CHAVE`** é própria de cada projeto, fica no `.env` e não é a mesma de nenhuma função de segurança (Seção 18.4).

```bash
python libs/lnln/registro.py chave                                     # copiar o resultado para LNLN_CHAVE, no .env
python libs/lnln/registro.py novo tipos.json                           # uma vez, no início do projeto
python libs/lnln/registro.py registrar tipos.json pedido --env .env    # a cada classe nova
python libs/lnln/registro.py conferir tipos.json                       # também nos testes automáticos
```

```python
# settings.py — LNLN (Seção 10.4)
LNLN_CHAVE = env('LNLN_CHAVE')                                     # sem valor padrão: sem ela, o sistema não inicia
LNLN_REGISTRO = BASE_DIR / 'tipos.json'
LNLN_ENTRADAS = ['loja:buscar']                                    # toda rota que recebe LNLN no corpo (Seção 17.7)
LNLN_BUSCA_MODO = env('LNLN_BUSCA_MODO', default='bloquear')       # 'observar' só durante a calibração (Seção 19.4)
LNLN_ALERTA_TOTAL = env.int('LNLN_ALERTA_TOTAL', default=100)      # falhas por minuto, somando todos
```

O `UUIDModel` fica em `apps/core/base.py`, e `apps/core/models.py` importa `CodigoEmitido`, para que as migrações o encontrem:

```python
# apps/core/codigos.py — LNLN no Django: motor, coluna, CHECK e gravação (Seção 10.4)
import sys
from functools import cache

from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.db.models import Q, Value
from django.db.models.functions import Length, Mod, Ord, Substr

from .base import UUIDModel                                  # o modelo-base acima

sys.path.insert(0, str(settings.BASE_DIR / 'libs' / 'lnln'))     # cópia, sem alterações, de lnln.py e registro.py
import lnln  # noqa: E402
from registro import Registro  # noqa: E402


@cache
def registro() -> Registro:
    """Tipos do projeto (tipos.json). Lido uma vez por processo; registrar classe nova exige reiniciar."""
    return Registro(settings.LNLN_REGISTRO, settings.LNLN_CHAVE)


def estrutura_lnln(campo: str) -> Q:
    """16 caracteres, letra e número alternados, e verificador certo. Vale em PostgreSQL, MySQL/MariaDB e SQLite."""
    letra = {i: Ord(Substr(campo, i, 1)) for i in range(1, 17)}
    pesos = (*lnln.PESOS[:2], 224, 232, *lnln.PESOS[2:])
    soma = Value(25)
    for i, peso in enumerate(pesos, start=1):
        soma = soma + Value(peso) * letra[i]
    regra = Q(models.lookups.Exact(Length(campo), 16)) & Q(models.lookups.Exact(Mod(soma, Value(233)), 0))
    for i in range(1, 17):
        menor, maior = (65, 90) if i % 2 else (49, 57)           # A–Z e 1–9, em código ASCII
        regra &= Q(models.lookups.GreaterThanOrEqual(letra[i], menor)) & Q(models.lookups.LessThanOrEqual(letra[i], maior))
    return regra & ~Q(models.lookups.Exact(Substr(campo, 3, 2), Value('Z9')))


class CodigoEmitido(models.Model):
    """Tabela única: só recebe códigos de classes que dividem o tipo com outra (reservados e compartilhados)."""
    codigo = models.CharField(max_length=16, primary_key=True)
    classe = models.CharField(max_length=100)

    class Meta:
        app_label = 'core'


class LNLNModel(UUIDModel):
    """Base de toda entidade do projeto: UUID nas rotas e LNLN para as pessoas. Quem herda declara LNLN_CLASSE e `class Meta(LNLNModel.Meta)`."""
    LNLN_CLASSE = ''                                             # nome da classe no tipos.json
    codigo = models.CharField(max_length=16, unique=True, editable=False, blank=True)

    class Meta:
        abstract = True
        constraints = [models.CheckConstraint(condition=estrutura_lnln('codigo'), name='%(app_label)s_%(class)s_lnln')]

    @property
    def codigo_exibicao(self) -> str:
        return registro().exibir(self.codigo, self.LNLN_CLASSE)

    def full_clean(self, exclude=None, **kwargs):
        """O código nasce no save(); antes disso não há o que validar."""
        super().full_clean(exclude=set(exclude or ()) | (set() if self.codigo else {'codigo'}), **kwargs)

    def save(self, *args, **kwargs):
        if self.codigo:
            return super().save(*args, **kwargs)

        def gravar(codigo: str, tabela_unica: bool) -> bool:
            self.codigo = codigo
            try:
                with transaction.atomic():                       # dentro de outra transação, é um SAVEPOINT
                    if tabela_unica:
                        CodigoEmitido.objects.create(codigo=codigo, classe=self.LNLN_CLASSE)
                    super(LNLNModel, self).save(*args, **kwargs)
                return True
            except IntegrityError:
                self.codigo = ''
                repetido = (type(self)._base_manager.filter(codigo=codigo).exists()
                            or CodigoEmitido.objects.filter(codigo=codigo).exists())
                if repetido:
                    return False                                 # o motor sorteia outro
                raise                                            # a recusa foi de outra restrição

        registro().emitir(self.LNLN_CLASSE, gravar)
```

```python
# apps/loja/models.py — exemplo de uso
class Pedido(LNLNModel):
    LNLN_CLASSE = 'pedido'
    dono = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta(LNLNModel.Meta):                                  # sem isto, o CHECK não é herdado
        ordering = ['-id']
```

- Modelo com outras restrições soma as duas: `constraints = [*LNLNModel.Meta.constraints, ...]`. Declarar só as próprias perde o `CHECK` do código.
- **Tabela que já tem registros:** duas migrações. A primeira cria a coluna nula e gera o código de cada linha; a segunda a torna única, obrigatória e com o `CHECK`.
- `bulk_create` não passa por `save()`: sem o código preenchido, o `CHECK` recusa a gravação. Em lote, gerar os códigos antes e tratar a repetição.
- O UUID e o LNLN não se derivam um do outro.

---

### 10.5. Integridade no banco

"Valide no banco": usar `NOT NULL`, `UNIQUE`, `CheckConstraint`, chaves estrangeiras com `on_delete` deliberado. Alterações de esquema apenas por migrações formais (`makemigrations` / `migrate`); nunca editar o arquivo de banco manualmente.

**Coluna do LNLN:** `CharField(max_length=16, unique=True)`, que o Django cria como `varchar(16)`, com o `CheckConstraint` de `estrutura_lnln()` (Seção 10.4). O `CHECK` garante os 16 caracteres exatos, em maiúsculas, e o verificador certo, inclusive em importações, scripts e gravações diretas. O resultado equivale ao `CHAR(16)` da especificação. O tipo não entra no `CHECK`, porque uma classe pode ter códigos de um tipo anterior.

---

### 10.6. Tenancy: contrato neutro (preparação)

**Princípio.** Tenancy (atender várias organizações em uma mesma instalação) é uma **decisão arquitetural de cada produto**, declarada no Doc ② §8.8. Este documento **não escolhe o modelo**: fixa um contrato neutro e o padrão `single`. Sem declaração no Doc ②, o projeto é `single`.

**Modos reconhecidos:**

| Modo | Isolamento | Posição neste padrão |
| :--- | :--- | :--- |
| `single` | Uma instalação por cliente; nenhum código de tenancy | **Padrão** |
| `row` | Mesmo banco e esquema, com coluna de escopo | **Único modo com referência neste documento** |
| `schema` | Um *schema* por tenant (exige PostgreSQL, inclusive em desenvolvimento) | Somente por ADR (Seção 7.9) e biblioteca justificada no plano (ex.: `django-tenants`). Contradiz o SQLite local do padrão, e o ADR deve tratar disso. |
| `database` | Um banco por tenant (roteador de bancos) | Somente por ADR |

**Contrato do resolvedor** (em `apps/core`):

1. Setting `TENANCY_MODE` lida do `.env` (`single` | `row` | `schema` | `database`; padrão `single`).
2. Função única `get_tenant(request)`, que devolve o tenant da requisição. Em `single`, devolve sempre o mesmo tenant fixo. Nos demais modos, resolve por subdomínio, prefixo de caminho ou vínculo do usuário, conforme o Doc ② §8.8.
3. Tarefas em segundo plano, comandos de gerenciamento e testes recebem o tenant **explicitamente**. Não há estado global compartilhado.
4. Modo diferente de `single` exige ADR (Seção 7.9), citado em `TENANCY_ADR` no `settings.py`. Mudar o `TENANCY_MODE` de um projeto em uso exige ADR e migração planejada; não é uma troca de `.env`.

**Escopo é mais uma dimensão do queryset escopado** (Seção 17.3). Em `row`, os modelos com escopo herdam de um modelo-base do `core` (campo de tenant + gerenciador que filtra pelo tenant corrente). Em `single`, o campo **não é criado** (evita custo), mas valem as regras de preparação abaixo.

**Regras de preparação (valem em qualquer modo, inclusive `single`):**

1. Unicidade pensada **por escopo** (`UniqueConstraint` composto), e não global, quando o dado puder se repetir entre organizações (código, slug, número).
2. Configurações do sistema guardadas como **dado com escopo** (tenant, com *fallback* global), e não como constantes no código: tema (Seção 11.12), visibilidade das páginas públicas (Seção 11.1), parâmetros do produto e credenciais de integração.
3. **Prefixo de escopo** em caminhos de arquivos (Seção 15.5), chaves de cache e chaves de rate limit (Seção 19.3).
4. **Campo de escopo** no registro de auditoria (Seção 21.1) e no contexto das tarefas em segundo plano.
5. A app declara no readme quais modelos têm escopo (Seção 9.3).

**Segurança:**

1. O tenant **nunca** vem de dado informado pelo cliente (cabeçalho, parâmetro, corpo) sem checagem do vínculo do usuário com aquele tenant.
2. Vazamento entre tenants é a forma mais grave de BOLA: responde `404` (Seção 17.2) e tem teste obrigatório (Seção 22.1).
3. Operação **entre tenants** só por perfil de escopo global (Seção 17.6), sempre auditada.
4. Credenciais de integração por tenant (ex.: OAuth) ficam **cifradas com Fernet no banco** (Seção 18.1), e não no `.env`.

**Evolução híbrida por camada** (maioria dos tenants em banco compartilhado e alguns isolados): fora deste padrão; o contrato acima não a impede.

---

### 10.7. Padrões de projeto: onde aplicar

O padrão de projeto é escolhido pelo **problema concreto que o código precisa resolver**, nunca por preferência. Para cada um dos 28 padrões, o catálogo do método traz:

- o problema;
- o conceito;
- as peças;
- quando não usar;
- a consequência;
- o tripé de cada peça;
- o código "antes" e "depois".

Quando a pasta existir, o agente consulta o catálogo.

**Método, em quatro passos, para cada questão a resolver:**

1. **Problema:** descrever o sintoma no código (ex.: `if/elif` que cresce a cada regra nova, classe com três motivos para mudar, laço que pergunta o tipo).
2. **Padrão:** escolher pelo sinal (tabela abaixo) e conferir a coluna **quando não usar**. Padrão sem problema que o justifique é cerimônia e não entra.
3. **Peças (onde aplicar):** nomear a classe, a função e o arquivo de cada papel do padrão (ex.: Strategy → contexto, interface da estratégia, estratégias).
4. **Tripé de cada peça:** **o que faz** · **por que este padrão** · **o que acontece se mudar** (o efeito de remover a peça ou voltar ao código antigo).

| Sinal no código (problema) | Padrão | Onde aplicar no projeto Django | Quando não usar |
| :--- | :--- | :--- | :--- |
| Atributo aceita qualquer valor; a regra só existe na cabeça de quem programa | **Encapsulamento** | No model: `validators` e `clean()` (nunca *setter* em campo, que quebra ModelForm, Admin e ORM). Em objeto de domínio puro: `@property` com *setter* que valida. Dado derivado é propriedade calculada | Atributo sem regra |
| `if/elif` por tipo ou categoria decide o comportamento | **Polimorfismo** | Subclasses que sobrescrevem métodos (classes de domínio ou *proxy models*) | Categorias que só diferem num número (atributo ou tabela basta); herança só para relação É-UM |
| Uma classe calcula, formata e grava (vários motivos para mudar) | **SRP + OCP** | Negócio em `models.py`/`services.py`; apresentação em formatadores e templates; infraestrutura em repositórios e integrações | Uma classe por método é tão ruim quanto juntar tudo |
| A view mistura regra e apresentação; testar a conta exige chamar a view | **Camada de Service** | `services.py` (Seção 10.1) com view fina | View que só lista e renderiza |
| O template decide status, rótulo e formato no meio do desenho | **MVVM (ViewModel)** | Função ou classe que prepara o contexto de exibição (`apresentacao.py`); template sem lógica | Tela que mostra o dado como está; regra de negócio fica no Service |
| Cada parte cria a própria configuração, e os valores divergem | **Singleton** | Em Django, `settings` e variável de módulo já são únicos; Singleton de classe só se inevitável | Quase sempre: é estado global escondido e dificulta testes (prefira injetar a dependência) |
| `if/elif` para **criar** o objeto certo no meio do algoritmo | **Factory Method** | Fábrica de conectores e canais (ex.: `conector_para(conta)`) | Um tipo só, ou dicionário `{nome: Classe}` |
| Cada peça de uma família pergunta o formato (cabeçalho, linha, rodapé) | **Abstract Factory** | Exportações (PDF, CSV, HTML) e kits de componentes por canal | Uma família só, ou uma peça só |
| Construção com muitos campos posicionais, em ordem certa e sem valores-padrão | **Builder** | Montagem de objeto complexo (relatório, e-mail, *payload* de API) | Poucos campos: argumentos nomeados resolvem |
| Cópia campo a campo que esquece campos novos | **Prototype** | Duplicar registro ou modelo (novo UUID; sem copiar escopo e auditoria indevidos) | Objeto simples; atenção à cópia rasa |
| Uma classe por combinação de duas dimensões (tipo × formato) | **Bridge** | Abstração e implementação independentes (ex.: tipo de relatório × saída) | Só uma dimensão varia |
| O código pergunta com `isinstance` se é item ou grupo e se chama de novo | **Composite** | Árvore real, em que um grupo contém grupos (categorias aninhadas, kits de kits) | Lista plana, inclusive N:M de um nível (a tabela associativa basta) |
| Pilha de *flags* e `if` somando extras, sem combinação dinâmica | **Decorator** | Extras combináveis sobre um objeto (preço com adicionais, enriquecimento de resposta) | Extras fixos (lista + `sum()`); não confundir com o `@decorator` do Python |
| Cada tela repete a orquestração de vários subsistemas na ordem certa | **Facade** | Serviço que orquestra (ex.: `concluir_atendimento()` em `services.py`) | Um ou dois passos; fachada que executa regra vira "objeto deus" |
| Milhares de objetos iguais na memória | **Flyweight** | Objetos imutáveis compartilhados (tabelas de referência em cache) | Poucos objetos, ou objetos que mudam |
| Cada ponto de uso repete cache e checagem de permissão em volta da chamada | **Proxy** | Acesso controlado (cache, permissão, carga preguiçosa); o queryset escopado controla o acesso aos dados (Seção 17.3) | Acesso simples. O Proxy **controla** o acesso; o Decorator **acrescenta** comportamento |
| Alçadas ou etapas num `if/elif` que cresce | **Chain of Responsibility** | Aprovação por alçada; *pipeline* de validação ou de tratamento | Poucas regras fixas; garantir quem trata no fim da cadeia |
| A ação altera e some, sem registro para desfazer, enfileirar ou auditar | **Command** | Ações com histórico e desfazer, tarefas enfileiradas, ações em lote auditadas | Ação simples que nunca será desfeita nem enfileirada |
| Condição fixa no código que o negócio quer mudar sem publicar | **Interpreter** | Regras configuráveis por uma linguagem pequena (filtros, elegibilidade) | Linguagem grande (use biblioteca de *parsing*) ou regra que não muda |
| Laço que lê a estrutura interna por índice | **Iterator** | Percurso especial com gerador (`yield`); `QuerySet.iterator()` em grandes volumes | Lista e dicionário já são iteráveis |
| Componentes que se conhecem e se alteram diretamente | **Mediator** | Coordenação de componentes (formulário com campos interdependentes, eventos de tela) | Dois ou três objetos; evitar "objeto deus" |
| Código externo copia campos internos para "voltar atrás" | **Memento** | *Snapshots* e versões (histórico antes/depois, restaurar versão) | Estado grande com muitas versões. O Command desfaz **uma** ação; o Memento volta o estado **inteiro** |
| A função chama cada interessado, um por um | **Observer** | `signals` do Django ou eventos de domínio, com efeito idempotente e `transaction.on_commit` para efeito externo | Um interessado único e fixo (chame direto); cadeias de observadores escondem o fluxo |
| A mesma escada de `if/elif` sobre `status` repetida em vários métodos | **State** | Ciclo de vida com comportamento por estado (objetos de estado com interface comum) | Poucos estados e uma regra: enum + tabela de transições (Seção 10.3) basta |
| `if/elif` por regra, política ou modalidade que cresce | **Strategy** | Políticas de cálculo (desconto, tarifa, frete), conectores intercambiáveis; em Python, a estratégia pode ser uma função | Uma regra só, que nunca varia |
| Cópias do mesmo roteiro com um passo diferente | **Template Method** | Roteiro com passos fixos e ganchos (as *class-based views* do Django seguem esse padrão) | Só um passo varia: Strategy. Template Method usa herança; Strategy usa composição |
| Cada operação nova percorre os tipos perguntando o tipo | **Visitor** | Várias operações sobre uma estrutura de tipos estável (exportar, totalizar, validar árvore) | Tipos que mudam muito: prefira polimorfismo |

**Regras:**

1. **Nome certo:** antes de chamar a solução por um nome de padrão, conferir os requisitos estruturais dele (ex.: Composite exige recursão; State exige objetos de estado com interface comum). Nome de padrão usado de forma ampla é defeito de documentação.
2. **Nomes no código** seguem o papel no padrão quando ajudarem a leitura (`Politica…`, `…Adapter`, `conector_para`), em português, como o restante do código do projeto.
3. **Registro:** decisão estruturante → ADR (Seção 7.9), com o método completo na Seção 3 do ADR. Aplicação local → `README.md` da app (Seção 9.3) e entrada do Doc ④.
4. **Teste que prova o ganho:** cada padrão aplicado tem teste do que ele promete. Exemplos:
   - Strategy: política nova sem editar o contexto.
   - Observer: interessado novo sem editar o emissor.
   - Adapter: cliente testado com dublê do terceiro.
   - State: transição proibida recusada.

**Tripé de uma peça** (modelo):

| Peça | O que faz | Por que (padrão) | O que acontece se mudar |
| :--- | :--- | :--- | :--- |
| `Cobranca.valor()` | Pega o total do item e devolve o valor depois da política aplicada | Strategy: as regras variam; cada uma é uma classe, e o contexto delega, sem `if` | Voltando ao `if/elif`, toda política nova reabre a classe (perde o OCP) |

---

## 11. Interface Base, Navegação e Temas

### 11.1. Páginas públicas (landing e apresentação)

A página inicial pública apresenta o produto, seus benefícios e características. O conteúdo é definido no Doc ② §3. Sua exibição é **controlada pelo RBAC**:

| Visibilidade pública | Rota `/` | Páginas públicas controláveis |
| :--- | :--- | :--- |
| **Ativa** | Landing/apresentação, com botão **Login** destacado | Acessíveis sem autenticação |
| **Desativada** | **Tela de login** | Respondem `404` (e não `403`), pela política anti-enumeração da Seção 17.2 |

Regras:

1. A visibilidade é uma **configuração com escopo** (Seção 10.6), alterada somente por quem tem a funcionalidade `site.visibilidade_publica` (Seção 17.5). Padrão do ecossistema: **ativa**; cada produto declara o valor inicial no Doc ② §3.
2. Pode haver um interruptor geral e, opcionalmente, uma *flag* por página pública (ex.: landing ativa e página institucional oculta).
3. **Nunca** ficam sob esse controle: login, recuperação de senha, páginas de erro e política de privacidade/termos (LGPD).
4. Com a visibilidade desativada, a NAVBAR pública não exibe links para as páginas ocultas, e o usuário já autenticado que acessa `/` vai direto para a home do seu perfil. Com a visibilidade ativa, o autenticado vê a landing com um atalho "Ir para o sistema" (ajustável no Doc ② §3).
5. Alterar a visibilidade é registrado na auditoria (Seção 21.1) e invalida o cache dessas páginas.
6. Requisitos técnicos: acessível sem autenticação, sem dados privados, compatível com a CSP (Seção 14), título e `meta description`.

---

### 11.2. Menus e NAVBAR

- Todas as funcionalidades de usuário DEVEM estar acessíveis por menus da **aplicação**, e não somente via Django Admin.
- Os menus da NAVBAR são **agrupados por assunto e funções correlatas**.
- Links e visibilidade derivam da **mesma fonte do RBAC** (Seção 17.4). Ocultar um item **não** protege a rota; a verificação é sempre no backend.
- As configurações do site (**Aparência/tema** e **Visibilidade pública**) e de acesso (**Usuários** e **Segurança do acesso**) são itens do grupo **Administração**, visíveis conforme a matriz.
- NAVBAR pública: botão Login. NAVBAR autenticada: nome, avatar, notificações com badge e dropdown de perfil com **Meu Perfil**, **Segurança da conta** (trocar senha, 2FA e códigos de recuperação) e **Sair via POST**.

---

### 11.3. Django Admin

O Admin é ferramenta de backoffice técnico e **não substitui** a interface do produto. Regras:

- URL não padrão, lida de `ADMIN_URL` no `.env`;
- acesso restrito a perfis técnicos/administrativos (`is_staff` + RBAC);
- coberto pelo mesmo **rate limit/lockout** de login (Seção 19);
- coberto pelo middleware de sessão segura: **2FA concluída**, troca obrigatória de senha e expiração do login valem também no Admin (Seções 16.5, 16.6 e 16.8);
- somente sobre HTTPS.

---

### 11.4. Base visual

- `templates/base.html` é uma **casca fina**: a estrutura vem do tema ativo (Seção 11.5). As cores vêm do `/tema.css` gerado pela aplicação, e a estrutura estática vem de `static/css/base.css`.
- Bootstrap 5 e Bootstrap Icons por **CDN, com versão fixada e SRI** (`integrity` com o hash oficial da versão, `crossorigin="anonymous"`). Sem Node.js no WSL.
- **Nada embutido na página:** sem `style="..."`, `onclick="..."`, `<style>` ou `<script>` com código. JS e CSS só em arquivos estáticos. Exceção apenas para `<script>` ou `<style>`, registrada no Doc ② §10.3 e com **nonce obrigatório** (Anexo ①-A §3.2).
- Tipografia: pilhas de fontes do sistema, por padrão. Fonte web externa é exceção: o host entra na CSP e é registrado no Doc ② §10.
- O tema padrão do produto, os modelos habilitados e o briefing de design são definidos no Doc ② §4.

---

### 11.5. Sistema de temas: princípio e arquitetura

**Objetivo:** trocar cores, estilo e layout do sistema **inteiro** sem editar nenhuma página de domínio.

| Camada | Papel | Muda com o tema? |
| :--- | :--- | :-: |
| Tokens (variáveis CSS) | Quatro cores (Fundos, Destaques, Escritas, Barras) e derivados, no tom escolhido | Sim (`/tema.css`) |
| Eixos de estilo (atributos `data-*` em `<html>`) | Raio, sombra, densidade, movimento, tipografia, ícones | Sim |
| HTMLs-base (cascas e tipos de página) | Estrutura de layout, em variantes (Seção 11.11) | Sim (escolhe a variante) |
| Componentes de UI | Lista, formulário, detalhe, cartão, painel | Sim (uma implementação por variante) |
| **Páginas de domínio** | Conteúdo e dados | **Não** |

Regras de contrato:

1. Páginas de domínio **não contêm estilo, cor fixa nem estrutura de casca**. Elas estendem `base.html` e preenchem os **blocos nomeados**: `title`, `meta`, `extra_head`, `page_title`, `page_subtitle`, `toolbar_actions`, `navbar_notifications`, `content`, `extra_js`. **Toda variante de casca implementa o mesmo conjunto de blocos.**
2. `base.html` estende a casca escolhida pelo tema (`{% extends shell_template %}`, com `shell_template` fornecido por um context processor).
3. Lista, formulário, detalhe e painel são **componentes** (inclusão ou tag) com uma implementação por variante. A página de domínio entrega dados e rótulos, não markup de layout.
4. Trocar tema, cor ou layout **não exige alterar, regenerar nem retestar manualmente** as páginas de domínio. Um teste automatizado garante isso (Seção 22.1).
5. O context processor do tema **nunca falha**: com configuração ausente, inválida ou indisponível, aplica o tema padrão (Profissional, T01, no Tom 3).
6. O **tom** define se o tema é claro ou escuro (Tom 5 e Escuro têm texto claro), e `data-bs-theme` (`light`/`dark`) em `<html>` faz os componentes do Bootstrap (formulários, dropdowns, tabelas) acompanharem.

---

### 11.6. Catálogo de modelos de design (10)

Cada modelo é um **preset** (cores, eixos de estilo e layouts padrão) e existe em **6 tons**: Claro, Tom 2, **Tom 3** (padrão), Tom 4, Tom 5 e Escuro. **T10 Outro** é o modelo livre. Imagem única dos 60 resultados: `temas/temas.md`.

A paleta abaixo traz os dois extremos do modelo. Os tons intermediários e a cor **Barras** são calculados por `temas/temas.py`.

| ID | Modelo | Personalidade e uso | Aparência (forma, tipografia, superfícies, ícones) | Movimento | Extremos (Fundos · Destaques · Escritas) |
| :-: | :--- | :--- | :--- | :--- | :--- |
| T01 | **Profissional** (padrão do ecossistema) | Corporativo equilibrado; uso geral e sistemas internos | Cantos suaves; sombras muito leves; sans do sistema; densidade confortável; ícones de contorno | Discreto | Claro: `#F8FAF8` · `#1B4D3E` · `#1A202C`<br>Escuro: `#121816` · `#3FA37F` · `#E6ECE9` |
| T02 | **Sofisticado** | Elegante e contido; institucional e consultoria | Cantos suaves; sem sombras (filetes finos); títulos serifados e corpo sans; muito espaço em branco; ícones de contorno fino | Transições lentas e suaves | Claro: `#FAF8FB` · `#6B21A8` · `#2E1065`<br>Escuro: `#17131D` · `#A855F7` · `#F3E8FF` |
| T03 | **Sóbrio** | Neutro e formal; governo, jurídico, financeiro | Cantos retos ou mínimos; sem sombras; bordas finas; sans do sistema; densidade compacta; ícones de contorno | Nenhum | Claro: `#F8FAFC` · `#334155` · `#0F172A`<br>Escuro: `#0F172A` · `#94A3B8` · `#F8FAFC` |
| T04 | **Animado** | Dinâmico e energético; produtos de consumo e comunidades | Cantos arredondados; sombras marcadas, cartões que "flutuam"; sans arredondada; ícones preenchidos | **Expressivo**: entrada de elementos, elevação no hover, transições entre telas | Claro: `#FFF5F8` · `#BE185D` · `#4C0519`<br>Escuro: `#1E1216` · `#F43F5E` · `#FFE4E6` |
| T05 | **Alegre** | Vivo e acolhedor; serviços ao cidadão, educação, públicos amplos | Cantos bem arredondados; botões em pílula; sombras suaves; sans arredondada; ícones preenchidos | Micro-interações discretas | Claro: `#FCF9F5` · `#D96B0A` · `#292524`<br>Escuro: `#1A1715` · `#EA8A28` · `#F5F5F4` |
| T06 | **Luxuoso** | Exclusivo; produtos de alto valor | Dourado e bronze; cantos retos; filetes e detalhes no tom de Destaque; títulos serifados; muito espaço; ícones de contorno fino | Fades lentos | Claro: `#FAF8F5` · `#8A6A1F` · `#292524`<br>Escuro: `#1A1713` · `#D4A437` · `#FEF9C3` |
| T07 | **SoftClean** | Leve e limpo; bem-estar, saúde e cuidado | Cantos arredondados; sombras difusas muito suaves; sans em peso leve; muito espaço; ícones de contorno | Discreto | Claro: `#F0F7FF` · `#0284C7` · `#0C4A6E`<br>Escuro: `#0C1824` · `#38BDF8` · `#E0F2FE` |
| T08 | **Noturno** | Índigo profundo; uso prolongado | Sem preto puro; bordas luminosas sutis no lugar de sombras; cantos suaves; ícones de contorno | Discreto | Claro: `#F5F6FC` · `#4338CA` · `#1E1B4B`<br>Escuro: `#101426` · `#818CF8` · `#EEF2FF` |
| T09 | **Acessível** | Alto contraste e leitura facilitada | Bordas de 2 px; foco reforçado; texto-base maior; espaçamento amplo; ícones sempre com rótulo; contraste de texto ≥ 7:1 (AAA) | **Nenhum** | Claro: `#FFFFFF` · `#0047AB` · `#000000`<br>Escuro: `#0A0A0A` · `#4DA3FF` · `#FFFFFF` |
| T10 | **Outro** | Modelo livre | Traz os eixos e layouts do Profissional e uma paleta inicial própria, azul vivo, no tom **Escuro**; libera **Fundos e Destaques** (Seções 11.8 e 11.9), os eixos de estilo (Seção 11.10) e os layouts (Seção 11.11) | Livre | Inicial, no Escuro: Fundos `#5E7FBF` · Destaques `#2F7BFF`; depois, livre |

Regras:

1. **Personalizar:** nos modelos T01 a T09 as cores, os eixos e os layouts são os do preset. Qualquer alteração passa pelo botão **Personalizar**, que copia o preset para **T10 Outro** e libera a edição. Os presets permanecem canônicos.
2. Em qualquer modelo, o movimento respeita `prefers-reduced-motion` (Seção 11.12).
3. Todos os modelos atendem os mínimos de contraste da Seção 11.7 nos 6 tons.
4. O tom é escolhido junto com o modelo e vale em qualquer um, sem passar por **Personalizar**.
5. **T01 Profissional** é o padrão do ecossistema só quando o projeto não declara outro. O modelo e o tom declarados no Doc ② §4.2 **prevalecem**: ninguém, inclusive agente de IA, os devolve ao padrão do ecossistema sem pedido do responsável.

---

### 11.7. As quatro cores: Fundos, Destaques, Escritas e Barras

| Campo | O que controla |
| :--- | :--- |
| **Fundos** | Fundo da página e base das superfícies (cartões, painéis) |
| **Destaques** | Botões primários, links, foco, itens selecionados, ênfases |
| **Escritas** | Texto principal; base do texto atenuado |
| **Barras** | Menu, NAVBAR e cabeçalhos de painel. Sempre **automática**, calculada do Destaque |

**Quem escolhe o quê.** Em T01 a T09 as quatro cores são do modelo. No **T10**, a pessoa escolhe as duas que dão identidade e o sistema calcula as outras duas:

| Cor | No T10 |
| :--- | :--- |
| **Fundos** | A pessoa escolhe matiz e intensidade; o **tom** define o brilho |
| **Destaques** | A pessoa escolhe; só vale o brilho que atinge **4,5:1** sobre o fundo e o cartão. Fora disso, o sistema usa o mais próximo que passa, no mesmo matiz, e avisa |
| **Escritas** e **Barras** | Variam sozinhas, conforme a escolha e o tom. Não são editáveis |

Assim, nenhuma escolha resulta em texto abaixo de 4,5:1.

Não há quinta cor: uma cor a mais escolhida à mão só criaria novas combinações ilegíveis.

**Derivados**, gerados no servidor de forma determinística (e portanto testável): superfície, borda, campo, texto atenuado, link, botão e seu hover, anel de foco e texto sobre botão e sobre Barras. Cada um é **medido e ajustado** (só a luminosidade, sem mudar o matiz) até atingir o mínimo; misturar cores sem medir é defeito. Cálculo de referência: `temas/temas.py`, copiado para `apps/site/temas.py`.

**Cores semânticas** (sucesso, perigo, alerta, informação) **não fazem parte das quatro cores**: são fixas e ajustadas automaticamente para manter contraste com os Fundos. Assim, um Destaque verde não se confunde com "sucesso", e a informação nunca é transmitida só por cor. Botão semântico usa a cor da **superfície** como texto, nunca branco fixo: nos tons escuros a cor semântica é clara.

**Contraste (WCAG 2.1):**

| Par | Mínimo | Se reprovar |
| :--- | :--- | :--- |
| Escritas × Fundos | 4,5:1 (7:1 no modelo Acessível) | Automático |
| Destaques × Fundos | 3:1 (4,5:1 no Acessível e no T10) | T10: usa o brilho mais próximo que passa. Valor recebido fora do seletor: o servidor aplica o mesmo ajuste |
| Texto × Barras | 4,5:1 | Automático |
| Barras × Fundos | 1,5:1 (separação visual) | Automático |
| Texto atenuado, link e cores semânticas × fundo e superfícies; texto sobre botão | 4,5:1 (texto atenuado: 7:1 no Acessível, sobre fundo e cartão) | Automático |
| Borda dos campos | 3:1 | Automático |

A tela mostra a razão de cada par e sugere a correção automática mais próxima (ajusta a luminosidade preservando o matiz). Exemplo: `#5B3961` sobre `#59ADFF` resulta em 4,0:1 e é reprovado.

---

### 11.8. Seletor de cores (componente)

No T10, **Fundos** e **Destaques** têm, cada um, um campo com **amostra e valor hexadecimal visíveis**. Clicar abre o seletor, num diálogo "Editar cores" com botões **OK** e **Cancelar**. O seletor é um componente próprio, descrito a seguir.

1. **Área principal 2D:** o eixo horizontal é o **matiz** (espectro do vermelho ao vermelho) e o vertical é a **saturação** (do tom vivo, no topo, ao branco, na base). O cursor circular é arrastável por mouse ou toque e escolhe matiz e saturação.
2. **Barra vertical de brilho**, ao lado da área, do claro ao preto, com marcador circular arrastável. Em Destaques, a faixa que não atinge 4,5:1 aparece **listrada** e não é aceita; em Fundos a barra não aparece, porque o brilho vem do tom.
3. **Amostra** grande da cor atual.
4. **Campo Hexadecimal** (`#RRGGBB`), **sempre exibido** com a cor selecionada e atualizado ao vivo. Aceita com ou sem `#`, em 3 ou 6 dígitos, e normaliza para maiúsculas.
5. **Seletor de modo de entrada**, com **RGB** como padrão e os campos **Vermelho, Verde e Azul** (0–255). Os modos HSB e HSL são opcionais.
6. **Nome da cor** em *tooltip* (pt-BR) ao mover o cursor sobre a área ("Vermelho", "Azul claro", "Roxo escuro"), obtido da cor nomeada mais próxima em uma tabela de nomes.
7. **Cores básicas:** linha fixa de 12 amostras (rosa-salmão, vermelho, tons de marrom, ciano claro, ciano e tons de azul).
8. **Cores personalizadas:** 6 espaços tracejados e botão **+** que salva a cor atual no próximo espaço livre (ao encher, substitui a mais antiga). Persistidas **por usuário**, como conveniência pessoal.
9. **Indicador de contraste** do par em edição (razão e aprovado/reprovado), conforme a Seção 11.7.
10. **Teclado e acessibilidade:** setas movem o cursor (1 unidade; `Shift` = 10), `Tab` percorre os campos, `Esc` cancela; `role="dialog"` com foco preso e rótulos ARIA em português. Tudo é possível sem mouse pelos campos Hexadecimal e RGB.
11. **Implementação:** JS estático próprio, sem biblioteca externa e **sem estilo inline** (cursor e amostra são posicionados por CSSOM/variáveis CSS). Sem JavaScript, o campo cai para `<input type="color">` mais o campo Hexadecimal.
12. Ao abrir o seletor a partir de uma paleta sugerida (Seção 11.9), ele parte da cor atual da paleta. Alterar qualquer cor marca a paleta como **Personalizada**.

---

### 11.9. Paletas sugeridas (20)

As paletas valem no **T10 Outro**. Selecionar uma aplica Fundos e Destaques à **pré-visualização** (e ao sistema somente após **Aplicar**), e o restante é calculado (Seção 11.7). São **sugestões**: a pessoa pode ajustar as duas cores pelo seletor (Seção 11.8) ou começar do zero.

| ID | Paleta | Fundos | Destaques |
| :-: | :--- | :--- | :--- |
| P01 | Oceano | `#ADBCCD` | `#0B5FA5` |
| P02 | Floresta | `#B7C3B7` | `#1F6B3A` |
| P03 | Terracota | `#C9BCB0` | `#B4502B` |
| P04 | Lavanda | `#B7ADCD` | `#6D3FC4` |
| P05 | Grafite | `#BCBCBE` | `#3F3F46` |
| P06 | Areia | `#C8C0B2` | `#9A6B1F` |
| P07 | Cereja | `#CDADB0` | `#B3123A` |
| P08 | Menta | `#B1C8C2` | `#0F766E` |
| P09 | Céu | `#ADBECD` | `#0369A1` |
| P10 | Pôr do sol | `#CDBEAD` | `#C2410C` |
| P11 | Ameixa | `#C3B7C3` | `#7A2E7E` |
| P12 | Esmeralda noturna | `#B3C6C1` | `#34D399` |
| P13 | Índigo noturno | `#B1B7C9` | `#8AB4FF` |
| P14 | Bordô e creme | `#CDBEAD` | `#7B1E3A` |
| P15 | Rosa chá | `#CDADB3` | `#BE185D` |
| P16 | Turquesa | `#ADCCCA` | `#0E7490` |
| P17 | Oliva | `#C2C4B6` | `#5B6B1F` |
| P18 | Cobalto | `#ADB5CD` | `#1D4ED8` |
| P19 | Névoa | `#B6BBC3` | `#4B6584` |
| P20 | Alto contraste | `#BDBDBD` | `#0033A0` |

---

### 11.10. Eixos de estilo

Além das cores, o estilo tem seis eixos. Cada modelo define seus valores (Seção 11.6); em T10 Outro todos são livres. São aplicados por atributos `data-*` em `<html>` lidos por `base.css`, sem regenerar páginas.

| Eixo | Atributo | Opções | Efeito |
| :--- | :--- | :--- | :--- |
| Raio dos cantos | `data-raio` | `reto`, `suave`, `arredondado`, `pilula` | Cartões, botões, campos |
| Sombra | `data-sombra` | `nenhuma` (só bordas), `suave`, `marcada`, `difusa` | Profundidade das superfícies |
| Densidade | `data-densidade` | `compacta`, `confortavel`, `ampla` | Espaçamentos e altura de campos e linhas |
| Movimento | `data-movimento` | `nenhum`, `discreto`, `expressivo` | Duração e tipo de transições |
| Tipografia | `data-tipografia` | `sans`, `arredondada`, `serifa-titulos` | Pilha de fontes **do sistema** |
| Ícones | `data-icones` | `contorno`, `preenchido` | Variante do ícone escolhida pelos componentes |

---

### 11.11. Variantes de layout por HTML-base

Cada HTML-base tem **variantes** de layout: não apenas cor, mas a **estrutura** da página muda. A variante é escolhida por tipo de página (padrão do modelo, ajustável em T10 Outro). As páginas de domínio não mudam (Seção 11.5).

| HTML-base | Variante | Descrição |
| :--- | :--- | :--- |
| **Casca autenticada** (`shell`) | `topo` | NAVBAR superior fixa, toolbar da página abaixo, conteúdo em largura total |
| | `lateral` | Menu em barra lateral fixa à esquerda; barra superior mínima (busca, notificações, perfil); toolbar dentro do conteúdo |
| | `lateral-recolhivel` | Barra lateral que recolhe para ícones (rótulos em *tooltip*), com o estado memorizado por usuário |
| **Landing/apresentação** | `hero-centralizado` | Proposta de valor centrada com botão Login, seções empilhadas |
| | `hero-dividido` | Texto e chamada de um lado, área visual estática (imagem/ilustração) do outro |
| | `faixas` | Página única em faixas alternadas por seção, com âncoras no topo |
| **Login** | `cartao` | Cartão centralizado sobre o fundo |
| | `dividido` | Tela dividida: painel de marca (logo, frase, cor de Destaque) e formulário |
| | `coluna` | Formulário em coluna lateral estreita sobre fundo de marca |
| **Lista/relatório** | `tabela` | Tabela com cabeçalho fixo, ordenação e paginação |
| | `cartoes` | Grade de cartões com os campos-chave e ações |
| | `compacta` | Lista densa com expansão in-line por seta, sem perder a rolagem |
| **Formulário** | `coluna-unica` | Campos em uma coluna |
| | `duas-colunas` | Campos agrupados em duas colunas |
| | `passos` | Etapas com indicador de progresso e validação por etapa |
| **Detalhe/dossiê** | `abas` | Página dedicada com abas (Resumo, Histórico, Documentos etc.) |
| | `drawer` | Painel lateral (*offcanvas*, 35% a 45% da largura) com abas e "Mais Ações", e link "Ver completo" |
| | `secoes` | Rolagem contínua com índice lateral de âncoras |
| **Painel (dashboard)** | `grade-de-cartoes` | Indicadores e gráficos em grade |
| | `faixa-e-tabela` | Faixa de indicadores no topo e tabela/lista abaixo |
| | `colunas-2-1` | Coluna principal larga e coluna lateral de avisos e atalhos |
| **Erro / estado vazio** | `minimo` | Texto e ação |
| | `ilustrado` | Ilustração SVG estática, texto e ação |
| | `com-atalhos` | Sugestões de áreas permitidas ao perfil (na 404, sem expor rotas não autorizadas) |
| **Conta** (perfil, configurações, recuperação de senha, 2FA, troca de senha) | — | Reutiliza as variantes de **Login** (recuperação, verificação e cadastro da 2FA, troca obrigatória de senha) e de **Formulário** (perfil, configurações, Segurança da conta) |

Observações: em telas pequenas, todas as cascas viram menu deslizante (*offcanvas*). Uma visão adicional de lista definida pelo produto (ex.: kanban, alternável com a tabela) é declarada no Doc ② §4.5. A ordem do formulário de login vale em **todas** as variantes de Login (Seção 16.2).

**Layout padrão por modelo:**

| Modelo | Casca | Landing | Login | Lista | Formulário | Detalhe | Painel | Erro |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T01 Profissional | `topo` | `hero-centralizado` | `cartao` | `tabela` | `duas-colunas` | `abas` | `colunas-2-1` | `com-atalhos` |
| T02 Sofisticado | `lateral` | `faixas` | `dividido` | `tabela` | `duas-colunas` | `abas` | `colunas-2-1` | `minimo` |
| T03 Sóbrio | `topo` | `hero-centralizado` | `cartao` | `tabela` | `coluna-unica` | `abas` | `faixa-e-tabela` | `minimo` |
| T04 Animado | `topo` | `hero-dividido` | `dividido` | `cartoes` | `passos` | `drawer` | `grade-de-cartoes` | `ilustrado` |
| T05 Alegre | `topo` | `hero-dividido` | `dividido` | `cartoes` | `passos` | `drawer` | `grade-de-cartoes` | `ilustrado` |
| T06 Luxuoso | `lateral` | `faixas` | `dividido` | `tabela` | `duas-colunas` | `secoes` | `colunas-2-1` | `minimo` |
| T07 SoftClean | `lateral-recolhivel` | `hero-centralizado` | `cartao` | `cartoes` | `coluna-unica` | `drawer` | `grade-de-cartoes` | `ilustrado` |
| T08 Noturno | `lateral-recolhivel` | `hero-centralizado` | `cartao` | `compacta` | `duas-colunas` | `abas` | `colunas-2-1` | `minimo` |
| T09 Acessível | `topo` | `hero-centralizado` | `cartao` | `tabela` | `coluna-unica` | `secoes` | `faixa-e-tabela` | `minimo` |
| T10 Outro | Parte do T01 Profissional; todas as variantes livres | | | | | | | |

---

### 11.12. Configuração, permissão e operação do tema

1. **Armazenamento:** `ConfigTema`, um **dado com escopo** (Seção 10.6), na app `site`: modelo e tom (listas fechadas), Fundos e Destaques do T10 (`#RRGGBB`), eixos de estilo, variante por tipo de página e versão. Escritas, Barras e os derivados **não são gravados**: o servidor os calcula.
2. **Permissão (RBAC):** funcionalidade `site.tema_editar` (Seção 17.5). Padrão: grupos 3 e 4; **delegável** a outros perfis pela matriz. Vale só para o tema do próprio tenant; o tema geral é exclusivo do Desenvolvedor (Seção 17.6). A tela fica no item **Aparência** do grupo Administração.
3. **Fluxo:** escolher o modelo e o tom → (opcional) **Personalizar** → escolher uma paleta sugerida e/ou editar Fundos e Destaques no seletor (com o hexadecimal visível) → ajustar eixos e layouts → **Aplicar**. A pré-visualização acompanha cada passo, ao vivo.
4. **Tela de escolha (obrigatória):** a escolha do tema DEVE ser feita em uma tela com visualização ao vivo, que segue `temas/exemplo-dinamico.html`. Um menu ou lista que aplica o tema direto, sem mostrar o resultado antes, **não atende**. A tela tem, no mínimo:
   - os 10 modelos e os 6 tons, cada um com a amostra das suas cores, trocados com um clique;
   - um sistema de exemplo navegável (painel, tabela, formulário com campos e botões, alerta) no tema em escolha;
   - as quatro cores com o hexadecimal e a tabela de contraste, com a razão e o mínimo de cada par;
   - no T10, as paletas e os seletores de Fundos e Destaques; em T01 a T09, o botão **Personalizar**;
   - **Aplicar**, **Cancelar** e **Restaurar padrão**, com o modelo e o tom em uso identificados.

   As variáveis são aplicadas por CSSOM em JS estático. O JavaScript serve só à prévia: ao **Aplicar**, o servidor recebe as escolhas, valida e recalcula com `temas.py`, e um teste compara os dois cálculos. O exemplo é a referência de comportamento; no sistema, scripts e estilos vão para arquivos estáticos. Sem iframe, sem estilo inline, compatível com a CSP. Nada muda para os demais usuários até o **Aplicar**.
5. **Restaurar padrão:** volta ao modelo e à paleta padrão do produto (Doc ② §4.2), com confirmação por POST.
6. **Entrega do CSS:** `/tema.css` é uma rota **pública** (a tela de login precisa dela), gerada **somente** de valores validados: hexadecimal `^#[0-9A-Fa-f]{6}$` e opções de listas fechadas. **Nunca** interpolar texto livre. Servida com `Content-Type: text/css`, URL versionada (`?v=<hash>`) e cache longo; a versão muda a cada **Aplicar**. A CSP já cobre (`style-src 'self'`), sem exceção.
7. **Resiliência:** configuração ausente, inválida ou indisponível aplica o tema padrão. A página `500` usa apenas `base.css` (fallback do tema Profissional) e não consulta o banco.
8. **E-mails** transacionais (ex.: recuperação de senha, aviso de senha redefinida) usam os valores do tema ativo em estilo inline (a CSP não se aplica a e-mail). O layout do e-mail é fixo; só as cores variam. O envio segue a Seção 16.9 (`django-anymail`).
9. **Auditoria:** quem, quando e valores antes/depois, com o escopo (Seção 21.1).
10. **Escopo:** global; por tenant quando o modo não for `single` (Seção 10.6).
11. **Preferência individual** por usuário (ex.: modo escuro pessoal) não faz parte deste padrão: o tema é do sistema.
12. **Acessibilidade:** `prefers-reduced-motion` é honrado em qualquer modelo; o foco é sempre visível; nenhuma informação é transmitida só por cor.

---

# PARTE C — DOMÍNIO: SEGURANÇA GLOBAL DA APLICAÇÃO

*(§12–§21: piso de segurança de toda aplicação Django do ecossistema. Valores específicos e exceções: Doc ② §10.)*

---

## 12. Princípios e Hardening de Settings

### 12.1. Princípios

- **Seguro por padrão:** todo valor-padrão do código é o seguro; relaxar exige exceção registrada (Doc ② §10).
- **Negar por padrão** (default deny) e **menor privilégio**.
- **Defesa em profundidade:** nenhuma camada confia na anterior.
- **Falhar fechado:** na dúvida, negar.

O limite deste baseline é a aplicação. Infraestrutura de produção (proxy, certificados, WAF) segue em documentação do projeto.

---

### 12.2. Middlewares de segurança do Django

O Django já trata boa parte da segurança por middlewares. Eles DEVEM permanecer habilitados e na ordem gerada pelo `startproject`: `SecurityMiddleware`, `SessionMiddleware`, `CsrfViewMiddleware`, `AuthenticationMiddleware`, `XFrameOptionsMiddleware`. Pode-se reforçar; **remover é proibido**. A tarefa do projeto é **verificar e endurecer os valores** (HSTS, CSRF, cookies, cabeçalhos), conforme a Seção 12.3.

---

### 12.3. Baseline de settings

```python
# settings.py — baseline de segurança (valores seguros por padrão; DEBUG apenas local)
# no topo do arquivo: from django.core.exceptions import ImproperlyConfigured
DEBUG = env.bool('DEBUG', default=False)
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=[])           # nunca ['*'] fora do local
CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS', default=[])  # com esquema: https://dominio

# Trava (Seção 4.5): DEBUG=True só inicia com endereços desta máquina
_externos = sorted(set(ALLOWED_HOSTS) - {'localhost', '127.0.0.1', '::1', '[::1]', 'testserver'})
if DEBUG and _externos:
    raise ImproperlyConfigured(f'DEBUG=True com endereço externo em ALLOWED_HOSTS: {_externos}. Use DEBUG=False.')

# Transporte (HTTPS)
SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=not DEBUG)
SECURE_HSTS_SECONDS = env.int('SECURE_HSTS_SECONDS', default=0 if DEBUG else 3600)  # elevar até 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool('SECURE_HSTS_INCLUDE_SUBDOMAINS', default=False)
SECURE_HSTS_PRELOAD = env.bool('SECURE_HSTS_PRELOAD', default=False)

# Cookies, sessão e CSRF
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True                     # token CSRF chega ao JS pelo DOM (Seção 13.1)
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_NAME = 'sessionid' if DEBUG else '__Host-sessionid'   # prefixo __Host- exige HTTPS
CSRF_COOKIE_NAME = 'csrftoken' if DEBUG else '__Host-csrftoken'
SESSION_COOKIE_AGE = 7200 * 60                  # teto técnico; limite real na Seção 16.8
SECRET_KEY_FALLBACKS = env.list('SECRET_KEY_FALLBACKS', default=[])   # só durante a troca da SECRET_KEY (Seção 18.4)
PASSWORD_RESET_TIMEOUT = 15 * 60                # link de redefinir senha (Seção 16.3); sem esta linha, o Django usa 3 dias
MFA_OBRIGATORIA = env.bool('MFA_OBRIGATORIA', default=True)   # 2FA para todos; False só vale com DEBUG=True (Seção 16.5)

# Documentação do projeto (Seção 0.4): única linha do código com o nome da pasta IDD; usada pelo teste do caderno (Seção 7.9)
IDD_DIR = BASE_DIR / 'idd_v3.4'

# Cabeçalhos (declarados explicitamente, mesmo coincidindo com defaults do Django)
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_REFERRER_POLICY = 'same-origin'
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin'

# Limites de entrada e de gravação (Seção 15.4): teto padrão até 5 MiB, menor é permitido; acima, só com ADR (check core.E002)
MIB = 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = env.int('DATA_UPLOAD_MAX_MEMORY_SIZE', default=1 * MIB)   # corpo sem arquivos
DATA_UPLOAD_MAX_NUMBER_FIELDS = env.int('DATA_UPLOAD_MAX_NUMBER_FIELDS', default=500)
DATA_UPLOAD_MAX_NUMBER_FILES = env.int('DATA_UPLOAD_MAX_NUMBER_FILES', default=10)
ENTRADA_ARQUIVO_MAX_BYTES = env.int('ENTRADA_ARQUIVO_MAX_BYTES', default=5 * MIB)       # teto por arquivo
ENTRADA_LIMITES_ADR = ''        # ex.: 'ADR-004' quando um limite passar do teto padrão (Seção 7.9)
```

Regras associadas:

1. **HSTS:** em produção, iniciar com valor baixo, validar o HTTPS em todo o domínio e só então elevar até 1 ano. `SECURE_HSTS_PRELOAD` somente com decisão consciente (é de difícil reversão).
2. **Proxy reverso:** `SECURE_PROXY_SSL_HEADER` só pode ser definido quando houver proxy confiável que **sobrescreve** o cabeçalho; nunca por padrão. Valor concreto → Doc ② §10.
3. Os valores `same-origin` de Referrer-Policy e COOP, e `DENY` de frames, são o padrão. Relaxamentos (ex.: `SAMEORIGIN`) pertencem ao projeto e exigem exceção registrada.
4. `python manage.py check --deploy`, com variáveis de produção simuladas, não pode apontar avisos de segurança sem justificativa. É item do Doc ② §12 (DoD).
5. Os cabeçalhos que o Django **não** envia por setting (`Permissions-Policy`, `Cross-Origin-Resource-Policy`, `Cross-Origin-Embedder-Policy`, `Reporting-Endpoints`, `no-store` em resposta autenticada) vêm do `CabecalhosSegurancaMiddleware` do `core`, conforme o **Anexo ①-A** (`cabeçalho de segurança.md`), que também traz a ordem completa da lista `MIDDLEWARE`.

---

## 13. Cookies, Sessão e CSRF

### 13.1. Cookies

- Cookie de sessão, tokens (acesso, refresh, JWT, "lembrar dispositivo", convite) e **quaisquer chaves sensíveis em cookies** DEVEM ter **`HttpOnly`**, `Secure` (HTTPS) e `SameSite` (`Lax` por padrão; `Strict` quando o fluxo permitir). Objetivo: impedir roubo/sequestro de sessão por script injetado.
- Tokens **nunca** em `localStorage`, `sessionStorage`, URL ou HTML.
- **CSRF também `HttpOnly`:** `CSRF_COOKIE_HTTPONLY = True`. O token chega ao JavaScript pelo DOM (`{% csrf_token %}` ou `<meta name="csrf-token">`), nunca pela leitura do cookie. `CSRF_USE_SESSIONS = True` é alternativa aceita.
- **Prefixo `__Host-`** em produção (`SESSION_COOKIE_NAME = '__Host-sessionid'`, `CSRF_COOKIE_NAME = '__Host-csrftoken'`): o navegador só aceita o cookie com `Secure`, `Path=/` e sem `Domain`, o que impede subdomínio de sobrescrevê-lo. Em desenvolvimento (HTTP) usar os nomes sem prefixo.
- **Um único caminho para gravar cookie:** código do projeto não chama `response.set_cookie()` diretamente; usa o helper `apps.core.cookies.definir_cookie(resposta, nome, valor, max_age)`, que aplica `httponly=True`, `secure=not settings.DEBUG` e `samesite='Lax'` e assina o valor quando for token (`set_signed_cookie`).
- **Inventário de cookies** no Doc ② §10.4: nome, finalidade, flags, validade e se contém dado sensível. Cookie fora do inventário é defeito.
- **Mensagens do Django** (`messages`): o cookie herda as flags da sessão; RECOMENDADO `MESSAGE_STORAGE = 'django.contrib.messages.storage.session.SessionStorage'`, que dispensa o cookie.
- Exceção: cookie que o JavaScript **precise** ler (ex.: preferência de interface sem valor sensível). Nunca token ou chave. Registrar no Doc ② §10.2.
- **Teste obrigatório:** em todos os fluxos de conta (login, 2FA, troca e recuperação de senha, logout) e nas rotas que gravam cookie, todo `Set-Cookie` tem `HttpOnly`, `SameSite` e, com configuração de produção, `Secure` (Seção 22.1).

---

### 13.2. Sessão

- Rotacionar a sessão no login e invalidá-la no logout (comportamento nativo do Django, não contornar).
- Ao trocar a senha: manter a sessão corrente com `update_session_auth_hash` e **encerrar todas as outras** sessões do usuário (`sessao_versao`, Seção 16.8).
- Tempo máximo de login e expiração por inatividade: mecanismo na Seção 16.8; valores no Doc ② §9.3. `SESSION_COOKIE_AGE` é apenas o **teto técnico**; o limite real é aplicado no servidor a cada requisição.
- Estado de autenticação parcial (senha certa, 2FA pendente; troca de senha pendente) fica **na sessão do servidor**, nunca em cookie legível ou parâmetro de URL.

---

### 13.3. CSRF

- `CsrfViewMiddleware` sempre ativo. Todo formulário POST contém `{% csrf_token %}`; chamadas AJAX enviam `X-CSRFToken`.
- `@csrf_exempt` é proibido, com **duas** exceções: endpoint de webhook autenticado por assinatura HMAC (Seção 18.3) e endpoint de **relatórios de CSP**, que só registra em log, com limite de corpo e rate limit (Anexo ①-A §3.4).

---

### 13.4. Métodos HTTP

- **Nunca** alterar estado via GET/HEAD. Alteração, exclusão e logout são sempre **POST** (ou PUT/PATCH/DELETE em APIs), sobre **HTTPS**.
- Usar `@require_POST` / `require_http_methods` e tratar o `405`.
- "Excluir" é um formulário POST com confirmação, nunca um link.

---

## 14. CSP e Clickjacking

### 14.1. Princípio

A CSP DEVE ser **restrita e baseada em allowlist (whitelist), nunca em blacklist**: `default-src` restritivo, fontes explícitas por diretiva, sem `*`, sem `'unsafe-inline'` e sem `'unsafe-eval'`.

---

### 14.2. Baseline de diretivas

| Diretiva | Baseline |
| :--- | :--- |
| `default-src` | `'self'` |
| `script-src` | `'self'` + nonce + hosts de CDN em allowlist |
| `style-src` | `'self'` + nonce + hosts de CDN em allowlist |
| `img-src` | `'self'` `data:` |
| `font-src` | `'self'` + host da CDN de fontes/ícones |
| `connect-src` | `'self'` |
| `object-src` | `'none'` |
| `base-uri` | `'self'` |
| `form-action` | `'self'` |
| `frame-ancestors` | `'none'` |
| `frame-src` | `'none'` (hosts exatos só por necessidade) |
| `worker-src` / `manifest-src` | `'self'` |
| `upgrade-insecure-requests` | ativa em produção |
| `report-uri` / `report-to` | Endpoint próprio de relatórios (Anexo ①-A §3.4) |

---

### 14.3. Implementação por versão do Django

- **Django ≥ 6.0:** suporte nativo (`ContentSecurityPolicyMiddleware`, `SECURE_CSP`, `SECURE_CSP_REPORT_ONLY`, nonce pelo context processor `django.template.context_processors.csp`).
- **Django < 6.0:** `django-csp` (dependência a justificar no plano).

```python
# Django >= 6.0
from django.utils.csp import CSP

CDN = 'https://cdn.jsdelivr.net'
SECURE_CSP_REPORT_ONLY = {   # fase inicial; migrar a mesma política para SECURE_CSP ao impor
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
}
# MIDDLEWARE += ['django.middleware.csp.ContentSecurityPolicyMiddleware']
# TEMPLATES[...]['OPTIONS']['context_processors'] += ['django.template.context_processors.csp']
```

Em templates, o nonce é usado como `<script nonce="{{ csp_nonce }}">`. Páginas que usam nonce **não podem ser servidas de cache compartilhado**.

---

### 14.4. Implantação gradual

1. Publicar em **Report-Only** e coletar violações.
2. Corrigir templates (remover `style=`/`onclick=` inline, mover scripts para arquivos estáticos).
3. Impor (`SECURE_CSP`).

---

### 14.5. Anti-clickjacking e embed

- A aplicação NÃO pode ser embutida (iframe) em outro site: `frame-ancestors 'none'` + `X_FRAME_OPTIONS = 'DENY'` (compatibilidade com navegadores antigos).
- Relaxar para a própria origem (`'self'` / `SAMEORIGIN`) só quando o produto exigir (ex.: pré-visualização de documento em iframe). É particularidade do projeto: exceção registrada no Doc ② §10.

---

### 14.6. Recursos de terceiros

CDN somente em allowlist exata, **versão fixa**, com **SRI** e `crossorigin="anonymous"`. Adicionar um host novo à CSP é mudança de segurança e exige registro no Doc ② §10.

---

### 14.7. Cabeçalhos de segurança, nonce e CORS (Anexo ①-A)

O detalhamento normativo está no **`cabeçalho de segurança.md`** (Anexo ①-A). Resumo do que é obrigatório:

1. **Tabela-mestre** de cabeçalhos: CSP, HSTS, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, **`Permissions-Policy`**, `Cross-Origin-Opener-Policy`, **`Cross-Origin-Resource-Policy`**, `Cross-Origin-Embedder-Policy` (Report-Only no início) e `Cache-Control: no-store` em respostas autenticadas.
2. **Nada embutido**, e **nonce** novo a cada resposta em todo `<script>`; exceção embutida só registrada e com nonce; página com nonce nunca em cache compartilhado.
3. **Proibidos:** `'unsafe-inline'`, `'unsafe-eval'` e os cabeçalhos obsoletos `X-XSS-Protection`, `Expect-CT` e `Feature-Policy`; nenhuma versão de servidor exposta (`Server`, `X-Powered-By`).
4. **CORS fechado por padrão** (nenhum `Access-Control-*`). API entre origens só com `django-cors-headers`, allowlist exata, restrita a `/api/` e sem credenciais por padrão. CORS não é autorização.
5. **Meta:** A+ no securityheaders.com e no Mozilla Observatory, verificada a cada deploy que mexa em cabeçalhos e registrada no Doc ④.

---

## 15. Entrada de Dados: Validação, Sanitização e Limites

### 15.1. Injeção de SQL

O ORM do Django trata SQL por parâmetros; **usar sempre o ORM**. `raw()`, `extra()` e `cursor.execute()` só com parâmetros ligados (`%s`), nunca com concatenação ou f-string, e com revisão explícita.

---

### 15.2. Validação em todas as camadas: Front e Back

**Princípio:** todo campo de entrada é validado **no Front e no Back**. O Front orienta o usuário (resposta imediata, menos envios inválidos); **o Back decide**. Validação de Front **nunca** é controle de segurança: qualquer requisição pode ser montada sem passar pela página.

| Camada | Onde | O que valida | Papel |
| :--- | :--- | :--- | :--- |
| **Front** | Atributos HTML5 gerados pelo próprio form do Django (`required`, `maxlength`, `minlength`, `min`, `max`, `step`, `type`, `pattern`) e JS estático (`static/js/validacao.js`) | Obrigatoriedade, tamanho, faixa, formato, confirmação entre campos | Orientação ao usuário |
| **Entrada (Back)** | Forms e serializers: campos, validadores, `clean_<campo>()`, `clean()`; parâmetros de GET/rota/cabeçalhos/cookies/uploads | Tipo, tamanho, formato, domínio de valores, regras entre campos; **sanitização** (Seção 15.3) | **Autoridade** |
| **Transporte (DTO)** | Objetos tipados entregues a `services.py` (dataclass, Pydantic ou serializer) | Services recebem dados já validados e tipados, **nunca** `request.POST`/`request.GET` cru | Contrato |
| **Serviço / modelo** | `services.py` + `full_clean()` imediatamente antes de gravar | Invariantes de negócio e de estado | **Confirmação do dado** (Seção 15.7) |
| **Banco** | Constraints (Seção 10.5) | Invariantes que sobrevivem a qualquer caminho de escrita | Última barreira |

Nenhuma camada confia na anterior.

Regras:

1. **Fonte única:** as regras do Front saem do **mesmo** form/serializer do Back. O Django já renderiza `required`, `maxlength`, `minlength`, `min`, `max`, `step` e `type` (`email`, `url`, `number`, `date`) a partir da definição do campo. Regras extras (ex.: `pattern`) entram em `widget.attrs` **no form**, ao lado do validador equivalente do Back (ex.: `RegexValidator`). É proibido escrever regra de validação só no template ou só no JS.
2. **Mensagens em português** nos dois lados. O Front PODE usar `setCustomValidity` e as classes de validação do Bootstrap (`novalidate` no `<form>` + `was-validated`), sempre em JS/CSS estáticos (Seção 14).
3. **Sem JavaScript**, o formulário continua funcionando: os atributos HTML5 e o Back garantem a validação.
4. **Erros do Back** voltam no mesmo formulário (`form.errors`; status `200` na web, `400`/`422` na API), com os valores digitados preservados (exceto senhas) e foco no primeiro campo com erro.
5. **Todo campo tem regra declarada:** tipo, tamanho máximo e obrigatoriedade explícitos (Seção 15.4). Campo sem regra é defeito.
6. **APIs:** o serializer é o Back. O cliente (SPA, aplicativo, extensão) replica as regras a partir do esquema publicado (ex.: OpenAPI), com a mesma exigência de paridade (Seção 15.8).
7. Validadores e normalizadores compartilhados ficam em `apps/core/validacao.py` (ex.: CPF/CNPJ, telefone, CEP, nome), cada um com a contraparte de Front declarada junto.

---

### 15.3. Sanitização e saída

- **Sanitizar no Back**, no `clean_<campo>()` ou em normalizador compartilhado do `core`, antes do DTO: `strip`, Unicode NFC, remoção de caracteres de controle e de largura zero, colapso de espaços internos em nomes e títulos, domínio do e-mail em minúsculas, só dígitos em documentos e telefones; validar por **allowlist** de formato.
- O Front PODE normalizar por conforto (aparar espaços, máscara de entrada), mas o Back **repete** tudo.
- **Grava-se sempre o dado normalizado**, nunca o valor bruto da requisição.
- Escapar na saída: autoescape dos templates ativo; `|safe` e `mark_safe` proibidos com conteúdo vindo de usuário.
- HTML rico, se inevitável, só por sanitizador em allowlist (ex.: `nh3`), justificado no plano.
- Dados para JavaScript via `json_script`; sem `eval` e sem `innerHTML` com dado externo.

---

### 15.4. Limites de entrada e de gravação no banco

**Todo campo de entrada é limitado**, e a gravação no banco só aceita **volumes baixos**. O **teto padrão é de até 5 MiB**, geralmente entre 1 e 5 MiB conforme o tipo de entrada. **Limites menores são permitidos** e preferidos sempre que o dado couber; acima de 5 MiB, só com ADR. Isso impede negação de serviço, estouro de pilha, recursividade injetada e crescimento descontrolado do banco. Limite ausente é defeito.

O tamanho limita **cada requisição**; o **rate limit** (Seção 19.4) limita **quantas** requisições cada usuário ou IP faz no tempo. Os dois atuam **em conjunto**: o volume e o processamento máximos por ator são o teto multiplicado pela taxa (ex.: 5 MiB × 10 envios/min = 50 MiB/min). Sem rate limit, um teto baixo não impede ZipBomb repetida nem esgotamento de disco, CPU ou memória por repetição (Seção 15.5).

| Entrada | Limite (Front e Back) | Padrão | Sem ADR |
| :--- | :--- | :--- | :--- |
| Texto curto (`CharField`) | `max_length` no model e no form → `maxlength` no HTML | Conforme o dado (ex.: nome 150, e-mail 254) | Obrigatório |
| Texto longo (`TextField`) | Helper `texto_longo()`: `max_length` (vira `maxlength`) **e** `MaxLengthValidator` no model, porque o `TextField` do Django não aplica `max_length` sozinho | 10.000 caracteres | Até 100.000 caracteres |
| Número, data, valor | `min_value`/`max_value` no form; validadores no model; `CheckConstraint` na invariante crítica (Seção 10.5) | Conforme o domínio | Obrigatório |
| Lista e escolha múltipla | Número máximo de itens no form/serializer | 100 itens | Conforme o domínio |
| JSON (`JSONField` e corpo de API) | Validador `TamanhoMaximoJSON` (bytes serializados e profundidade); `RecursionError`/`ValueError` na leitura viram `400` | 64 KiB; profundidade 10 | Até o limite do corpo |
| Corpo da requisição sem arquivos | `DATA_UPLOAD_MAX_MEMORY_SIZE`; acima → `400` (kit de erros, Seção 20) | **1 MiB** | **Até 5 MiB** (menor é permitido) |
| Número de campos / de arquivos por requisição | `DATA_UPLOAD_MAX_NUMBER_FIELDS` / `DATA_UPLOAD_MAX_NUMBER_FILES`; acima → `400` | 500 / 10 | Conforme o produto |
| Arquivo enviado | Campos `ArquivoLimitado`/`ImagemLimitada`: o mesmo teto vai para o Front (`data-max-bytes`, `accept`) e para o Back (validador `TamanhoMaximoArquivo`) | **5 MiB** (teto `ENTRADA_ARQUIVO_MAX_BYTES`); cada campo pode ser menor | **Até 5 MiB** (menor é permitido) |
| Listagem | `page_size` máximo | 100 | Conforme o produto |
| Borda (proxy) | `client_max_body_size` (ou equivalente) = maior limite da aplicação + margem | 6 MiB | Complemento, nunca substituto |

**Gravação no banco:**

1. **Conteúdo de arquivo não vai para o banco.** O arquivo vai para o armazenamento (Seção 15.5), e o banco grava só os metadados: UUID, tipo real, tamanho, hash SHA-256, nome original sanitizado e dono/escopo.
2. **`BinaryField` e binário em base64 dentro de texto ou JSON são proibidos**, salvo por ADR (Seção 7.9). Com ADR, o campo tem `max_length` de no máximo 5 MiB.
3. **Nenhum valor isolado gravado passa do limite do seu campo**, e nenhuma requisição grava mais que o limite do corpo somado aos arquivos permitidos.
4. **Acima de 5 MiB, o dado não passa pela aplicação nem pelo banco:** exige ADR com outro desenho (ex.: envio direto ao armazenamento por URL pré-assinada, processamento assíncrono). O ADR é citado em `ENTRADA_LIMITES_ADR`.
5. Os limites de cada campo e de cada tipo de arquivo constam da matriz de validação (Doc ② §8.9). Os valores globais do produto ficam no Doc ② §10.1.

**Front:** os atributos saem do próprio form (Seção 15.2). Para arquivos, o JS estático `static/js/validacao.js` confere `files[i].size` contra `data-max-bytes` e usa `setCustomValidity()` para bloquear o envio. Isso só orienta o usuário; o Back continua sendo a autoridade.

```javascript
// static/js/validacao.js — teto de arquivo no Front (o Back valida de novo)
document.addEventListener('change', (evento) => {
  const campo = evento.target;
  if (campo.type !== 'file' || !campo.dataset.maxBytes) return;
  const limite = Number(campo.dataset.maxBytes);
  const grande = [...campo.files].some((arquivo) => arquivo.size > limite);
  campo.setCustomValidity(grande ? `Arquivo acima de ${(limite / 1048576).toLocaleString('pt-BR')} MB.` : '');
  campo.reportValidity();
});
```

**Implementação de referência** (validada no Django 6.1):

```python
# apps/core/limites.py — limites de entrada e de gravação (Seção 15.4)
import json

from django import forms
from django.conf import settings
from django.core.checks import Error, Tags, register
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator
from django.db import models
from django.utils.deconstruct import deconstructible
from django.utils.translation import gettext_lazy as _

MIB = 1024 * 1024
TETO_PADRAO = 5 * MIB          # teto sem ADR; geralmente 1 a 5 MiB, e menor é permitido (Seção 7.9)


def _mb(n):
    return f'{n / MIB:g}'.replace('.', ',')


@deconstructible
class TamanhoMaximoArquivo:
    """Rejeita arquivo acima do teto. Sem argumento, lê ENTRADA_ARQUIVO_MAX_BYTES na validação (não na migração)."""

    def __init__(self, max_bytes=None):
        self.max_bytes = max_bytes

    def __call__(self, arquivo):
        limite = self.max_bytes or settings.ENTRADA_ARQUIVO_MAX_BYTES
        if arquivo.size > limite:
            raise ValidationError(_('O arquivo tem mais de %(mb)s MB.'),
                                  code='arquivo_acima_do_limite', params={'mb': _mb(limite)})

    def __eq__(self, outro):
        return isinstance(outro, TamanhoMaximoArquivo) and self.max_bytes == outro.max_bytes


def _profundidade(valor):
    maior, pilha = 0, [(valor, 1)]
    while pilha:
        atual, nivel = pilha.pop()
        if isinstance(atual, (dict, list)):
            maior = max(maior, nivel)
            pilha.extend((filho, nivel + 1) for filho in (atual.values() if isinstance(atual, dict) else atual))
    return maior


@deconstructible
class TamanhoMaximoJSON:
    """Teto do JSON gravado: bytes serializados e profundidade de aninhamento."""

    def __init__(self, max_bytes=64 * 1024, profundidade=10):
        self.max_bytes, self.profundidade = max_bytes, profundidade

    def __call__(self, valor):
        if len(json.dumps(valor, ensure_ascii=False).encode()) > self.max_bytes:
            raise ValidationError(_('O conteúdo passa do limite permitido.'), code='json_acima_do_limite')
        if _profundidade(valor) > self.profundidade:
            raise ValidationError(_('O conteúdo tem aninhamento demais.'), code='json_profundo')

    def __eq__(self, outro):
        return isinstance(outro, TamanhoMaximoJSON) and vars(self) == vars(outro)


def texto_longo(max_chars=10_000, **kwargs):
    """TextField limitado no Front (maxlength) e no model. O TextField do Django não aplica max_length sozinho."""
    return models.TextField(max_length=max_chars, validators=[MaxLengthValidator(max_chars)], **kwargs)


class _LimiteDeArquivo:
    """Um teto só para o Front (data-max-bytes, accept) e o Back (validador); nunca acima do teto global."""

    def __init__(self, *, max_bytes=None, tipos=(), **kwargs):
        teto = settings.ENTRADA_ARQUIVO_MAX_BYTES
        self.max_bytes = min(max_bytes or teto, teto)
        self.tipos = tuple(tipos)
        super().__init__(**kwargs)
        self.validators.append(TamanhoMaximoArquivo(self.max_bytes))

    def widget_attrs(self, widget):
        attrs = super().widget_attrs(widget)
        attrs['data-max-bytes'] = str(self.max_bytes)
        if self.tipos:
            attrs['accept'] = ','.join(self.tipos)
        return attrs


class ArquivoLimitado(_LimiteDeArquivo, forms.FileField):
    pass


class ImagemLimitada(_LimiteDeArquivo, forms.ImageField):
    pass


@register(Tags.security)
def checar_limites_de_entrada(app_configs, **kwargs):
    erros, adr = [], getattr(settings, 'ENTRADA_LIMITES_ADR', '')
    for nome in ('DATA_UPLOAD_MAX_MEMORY_SIZE', 'ENTRADA_ARQUIVO_MAX_BYTES',
                 'DATA_UPLOAD_MAX_NUMBER_FIELDS', 'DATA_UPLOAD_MAX_NUMBER_FILES'):
        valor = getattr(settings, nome, None)
        if valor is None:
            erros.append(Error(f'{nome} ausente ou None (sem limite).', id='core.E002'))
        elif nome.endswith(('_SIZE', '_BYTES')) and valor > TETO_PADRAO and not adr:
            erros.append(Error(f'{nome} = {valor} acima do teto padrão de 5 MiB.', id='core.E002',
                               hint='Ajuste o valor ou registre a decisão em projeto/design/ e cite-a em ENTRADA_LIMITES_ADR.'))
    return erros
```

Uso no model e no form:

```python
# apps/<app>/models.py
from apps.core.limites import TamanhoMaximoArquivo, TamanhoMaximoJSON, texto_longo

class Documento(ModeloBase):
    titulo = models.CharField(max_length=150)
    observacao = texto_longo(2_000, blank=True)
    arquivo = models.FileField(upload_to=caminho_por_uuid, validators=[TamanhoMaximoArquivo()])
    metadados = models.JSONField(default=dict, validators=[TamanhoMaximoJSON(max_bytes=8 * 1024)])

# apps/<app>/forms.py
class DocumentoForm(forms.ModelForm):
    arquivo = ArquivoLimitado(max_bytes=2 * MIB, tipos=('application/pdf', '.pdf'))

    class Meta:
        model = Documento
        fields = ['titulo', 'observacao', 'arquivo']
```

**Teste estrutural de limites** (junto da Seção 15.8): percorre os models das apps do projeto e falha se houver `TextField` sem `MaxLengthValidator`, `FileField`/`ImageField` sem `TamanhoMaximoArquivo`, `JSONField` sem `TamanhoMaximoJSON` ou `BinaryField` fora das exceções registradas em ADR.

```python
# apps/core/tests/test_limites.py — todo campo gravado tem limite (Seção 15.4)
from django.apps import apps
from django.core.validators import MaxLengthValidator
from django.db import models
from django.test import SimpleTestCase

from apps.core.limites import TamanhoMaximoArquivo, TamanhoMaximoJSON

EXIGIDO = ((models.TextField, MaxLengthValidator), (models.FileField, TamanhoMaximoArquivo),
           (models.JSONField, TamanhoMaximoJSON))
BINARIOS_COM_ADR = frozenset()          # ex.: {'assinatura.Assinatura.imagem'} com ADR citado


class LimitesDeCamposTests(SimpleTestCase):
    def test_todo_campo_de_conteudo_tem_limite(self):
        for modelo in apps.get_models():
            if not modelo.__module__.startswith('apps.'):
                continue
            for campo in modelo._meta.local_fields:
                rotulo = f'{modelo._meta.label}.{campo.name}'
                with self.subTest(campo=rotulo):
                    if isinstance(campo, models.BinaryField):
                        self.assertIn(rotulo, BINARIOS_COM_ADR, 'binário no banco só com ADR')
                    for classe, validador in EXIGIDO:
                        if isinstance(campo, classe):
                            self.assertTrue(any(isinstance(v, validador) for v in campo.validators),
                                            f'sem {validador.__name__}')
```

---

### 15.5. Uploads e arquivos compactados

- Limitar tamanho **por arquivo** com `TamanhoMaximoArquivo` no model e `ArquivoLimitado`/`ImagemLimitada` no form, até o teto padrão de 5 MiB ou menos (Seção 15.4). Atenção: `FILE_UPLOAD_MAX_MEMORY_SIZE` só define quando o arquivo vai para disco; **não é um limite**, e `DATA_UPLOAD_MAX_MEMORY_SIZE` **não conta** o conteúdo dos arquivos.
- O conteúdo do arquivo vai para o armazenamento (`MEDIA_ROOT` fora do diretório público, ou armazenamento de objetos); o banco grava só os metadados (Seção 15.4).
- Validar extensão **e** tipo real (assinatura/magic bytes) contra allowlist de tipos.
- Renomear com UUID; nunca usar o nome enviado pelo cliente; nunca montar caminho de disco a partir dele (path traversal).
- Imagens: manter `Image.MAX_IMAGE_PIXELS` do Pillow e verificar a imagem (`verify()`).
- **ZipBomb:** preferir não aceitar arquivos compactados. Se necessário, usar o leitor seguro abaixo. Ele limita o tamanho total descompactado **contando os bytes reais** (o cabeçalho pode mentir), a razão de compressão e o número de entradas. Também recusa compactado dentro de compactado, caminho com `..`, caminho absoluto e entrada cifrada, e nunca extrai para o disco.
- Arquivos enviados ficam fora de qualquer diretório público.
- Com tenancy diferente de `single`, o caminho de armazenamento é prefixado pelo escopo do tenant (Seção 10.6).

**Ataques de esgotamento de recursos: tamanho e rate limit em conjunto.** O limite de tamanho barra a requisição isolada. O rate limit barra a **repetição**, que esgota disco, CPU e memória mesmo com cada envio dentro do teto. Todo ponto de entrada abaixo tem **as duas** defesas:

| Ataque | Limite de tamanho e forma | Rate limit (escopo da Seção 19.4) |
| :--- | :--- | :--- |
| ZipBomb (compactado que explode ao abrir) | Teto do arquivo; `ler_zip_seguro` (descompactado real, razão, entradas, sem aninhamento) | Processamento pesado |
| Bomba de imagem (milhões de pixels num arquivo pequeno) | Teto do arquivo; `Image.MAX_IMAGE_PIXELS`; `verify()` antes de abrir de novo | Envio de arquivo |
| Bomba de XML (*billion laughs*, entidade externa) | `defusedxml` em todo XML recebido; teto do corpo/arquivo | Processamento pesado |
| JSON gigante ou profundo | `DATA_UPLOAD_MAX_MEMORY_SIZE`; `TamanhoMaximoJSON` | API |
| Planilha ou CSV gigante | Teto do arquivo; máximo de linhas e de colunas; `csv.field_size_limit` | Processamento pesado |
| Muitos campos ou arquivos numa requisição | `DATA_UPLOAD_MAX_NUMBER_FIELDS` / `DATA_UPLOAD_MAX_NUMBER_FILES` | Escopo da rota |
| ReDoS (expressão regular catastrófica) | Tamanho máximo **antes** da regex; regex sem repetição aninhada | Escopo da rota |
| Geração pesada (PDF, relatório, exportação) | Máximo de páginas/linhas por geração | Processamento pesado |
| Repetição de envios dentro do teto | Volume por ator = teto × taxa; limpeza de arquivos órfãos | Envio de arquivo |

```python
# apps/core/arquivos.py — leitura segura de arquivo compactado (Seção 15.5)
import zipfile

from django.core.exceptions import ValidationError

MIB = 1024 * 1024
LIMITES_ZIP = {'entradas': 100, 'descompactado': 20 * MIB, 'razao': 100, 'bloco': 64 * 1024}
COMPACTADOS = ('.zip', '.gz', '.tgz', '.bz2', '.xz', '.7z', '.rar', '.tar')


def ler_zip_seguro(arquivo, limites=LIMITES_ZIP):
    """Entrega (nome, conteúdo) de cada entrada, contando os bytes REAIS lidos. Nunca extrai para o disco."""
    try:
        zf = zipfile.ZipFile(arquivo)
    except zipfile.BadZipFile:
        raise ValidationError('Arquivo compactado inválido.', code='zip_invalido') from None
    with zf:
        entradas = [info for info in zf.infolist() if not info.is_dir()]
        if len(entradas) > limites['entradas']:
            raise ValidationError('O arquivo compactado tem entradas demais.', code='zip_entradas')
        total = 0
        for info in entradas:
            partes = info.filename.replace('\\', '/').split('/')
            if info.filename.startswith(('/', '\\')) or '..' in partes or info.filename.lower().endswith(COMPACTADOS):
                raise ValidationError('Entrada não permitida no arquivo compactado.', code='zip_entrada')
            if info.flag_bits & 0x1:
                raise ValidationError('Arquivo compactado com senha não é aceito.', code='zip_cifrado')
            if info.file_size > limites['razao'] * max(info.compress_size, 1):
                raise ValidationError('Razão de compressão suspeita.', code='zip_razao')
            blocos = []
            with zf.open(info) as origem:            # o cabeçalho pode mentir: conta o que sai de fato
                while bloco := origem.read(limites['bloco']):
                    total += len(bloco)
                    if total > limites['descompactado']:
                        raise ValidationError('Conteúdo descompactado acima do limite.', code='zip_total')
                    blocos.append(bloco)
            yield info.filename, b''.join(blocos)
```

Testado no Django 6.1: uma ZipBomb de 200 MiB (199 KiB compactada) é recusada por razão de compressão. Também são recusados caminho com `..`, compactado aninhado, excesso de entradas, arquivo inválido e soma real acima do limite. O que for **gravado** a partir do conteúdo descompactado continua sujeito aos limites da Seção 15.4.

---

### 15.6. Documentos sensíveis

Documentos sensíveis (saúde, financeiros, pessoais) são servidos **somente** por endpoint autenticado e autorizado (streaming, `FileResponse`) ou por URL pré-assinada de expiração curta (sugestão: 5 minutos, via `django.core.signing`). Nunca link direto ou público. Enviar `X-Content-Type-Options: nosniff`. Acessos são auditados (Seção 21).

---

### 15.7. Confirmação do dado antes de gravar

1. **Revalidação no ponto de escrita:** o serviço que grava chama `full_clean()` do modelo (ou valida o DTO) dentro de `transaction.atomic()`, imediatamente antes do `save()`. `bulk_create()`, `bulk_update()` e `QuerySet.update()` não chamam `full_clean()` nem `save()`: o serviço valida cada item antes, e as constraints do banco cobrem o restante.
2. **Nada é gravado sem validação:** proibido `Model.objects.create(**request.POST)` ou equivalente; `form.save()` só depois de `is_valid()`; `commit=False` apenas para completar campos definidos pelo servidor, seguido de nova validação.
3. **Revisão pelo usuário antes de gravar:** em operações críticas ou irreversíveis (valores financeiros, exclusões, envio a terceiros, importação em lote, alteração de dado sensível), a tela mostra **o dado normalizado que será gravado** (e não o que foi digitado) e pede confirmação explícita por POST. Entre a revisão e a confirmação, os dados ficam no servidor (sessão ou rascunho). Se forem reenviados pelo navegador, vão assinados (`django.core.signing`) e são **revalidados por completo**, nunca aceitos por virem de campo oculto. A lista dessas operações fica no Doc ② §8.9.
4. **Confirmação depois de gravar:** a resposta de sucesso (mensagem, tela de detalhe ou JSON da API) mostra o valor **lido do banco** depois do commit, e não o eco da requisição. Assim o usuário confere o que ficou gravado, já normalizado.
5. **Importação em lote:** validar o arquivo inteiro antes de gravar (pré-visualização com os erros por linha); gravar tudo ou nada (`atomic`) ou com relatório explícito das linhas rejeitadas.
6. **Concorrência** (RECOMENDADO): confirmar com controle de versão (ex.: `versao` ou `atualizado_em` conferido no `UPDATE`), para não sobrescrever a alteração de outra pessoa feita entre a revisão e a confirmação.

---

### 15.8. Verificação de paridade Front × Back (obrigatória)

Todo campo de entrada é **verificado** quanto a estar validado no Front **e** no Back. São três instrumentos:

1. **Matriz de validação de campos** (Doc ② §8.9): por formulário, cada campo com tipo, obrigatoriedade, tamanho/faixa/formato, regra de Front, regra de Back, constraint no banco, sanitização e teste. Campo sem linha na matriz é pendência.
2. **Teste automatizado de paridade**, por formulário, com o helper do `core`:
   - **Limite:** todo campo de texto tem `max_length` e todo campo de arquivo tem teto (`ArquivoLimitado`/`ImagemLimitada`, Seção 15.4). Campo sem limite falha o teste.
   - **Front:** renderiza a página e confere que cada campo traz os atributos correspondentes às regras do Back (`required` ↔ `required`; `maxlength`/`minlength` ↔ `max_length`/`min_length`; `max`/`min` ↔ `max_value`/`min_value`; `data-max-bytes` ↔ teto do arquivo; `type` ↔ classe do campo).
   - **Back:** envia POST direto, **sem passar pelo Front**, com um valor que viola cada regra (vazio, acima do máximo, fora da faixa, formato inválido) e confere o erro no campo e que **nada foi gravado** (contagem e, em edição, conteúdo inalterados).
   - **Sanitização:** envia valores com espaços nas bordas, caracteres de controle e Unicode não normalizado e confere que o banco guardou o valor normalizado.
3. **Revisão:** formulário novo ou alterado sem a linha da matriz e sem o teste de paridade **não está concluído** (Seção 23.5; Doc ② §12).

Helper de referência:

```python
# apps/core/testes/paridade.py — paridade Front × Back (Seção 15.8)
from html.parser import HTMLParser

from django import forms
from django.core.files.uploadedfile import SimpleUploadedFile

TIPOS = ((forms.EmailField, 'email'), (forms.URLField, 'url'), (forms.IntegerField, 'number'))  # Decimal/Float herdam de Integer


class _Campos(HTMLParser):
    def __init__(self):
        super().__init__()
        self.attrs = {}

    def handle_starttag(self, tag, attrs):
        dados = dict(attrs)
        if tag in ('input', 'select', 'textarea') and dados.get('name'):
            self.attrs.setdefault(dados['name'], dados)


def esperado_no_front(campo: forms.Field) -> dict:
    """Atributos que o HTML precisa ter para espelhar as regras do Back (None = atributo booleano)."""
    # Mesma regra do Django: <select> sem opção vazia não leva 'required' (já tem sempre um valor).
    exige = campo.required and campo.widget.use_required_attribute(campo.initial)
    esperado = {'required': None} if exige else {}
    for regra, atributo in (('max_length', 'maxlength'), ('min_length', 'minlength'),
                            ('max_value', 'max'), ('min_value', 'min'), ('max_bytes', 'data-max-bytes')):
        if getattr(campo, regra, None) is not None:
            esperado[atributo] = str(getattr(campo, regra))
    for classe, tipo in TIPOS:
        if isinstance(campo, classe):
            esperado['type'] = tipo
            break
    return esperado


def valores_invalidos(campo: forms.Field) -> list:
    invalidos = [''] if campo.required else []
    if getattr(campo, 'max_length', None):
        invalidos.append('x' * (campo.max_length + 1))
    if getattr(campo, 'max_value', None) is not None:
        invalidos.append(str(campo.max_value + 1))
    if getattr(campo, 'min_value', None) is not None:
        invalidos.append(str(campo.min_value - 1))
    if isinstance(campo, forms.EmailField):
        invalidos.append('nao-e-um-email')
    if getattr(campo, 'max_bytes', None):
        invalidos.append(SimpleUploadedFile('acima.bin', b'0' * (campo.max_bytes + 1)))
    return invalidos


def sem_limite(campo: forms.Field) -> bool:
    """Texto sem max_length ou arquivo sem teto (Seção 15.4)."""
    if isinstance(campo, forms.FileField):
        return not getattr(campo, 'max_bytes', None)
    return isinstance(campo, forms.CharField) and not campo.max_length


class ParidadeMixin:
    """Em um TestCase: self.assert_paridade(url, form, dados_validos, Modelo)."""

    def assert_paridade(self, url, form, dados_validos, modelo, ignorar=()):
        parser = _Campos()
        parser.feed(self.client.get(url).content.decode())
        for nome, campo in form.fields.items():
            if nome in ignorar or campo.widget.is_hidden:
                continue
            with self.subTest(lado='limite', campo=nome):
                self.assertFalse(sem_limite(campo), f'{nome}: campo sem limite')
            with self.subTest(lado='front', campo=nome):
                self.assertIn(nome, parser.attrs, f'{nome}: campo ausente no HTML')
                for atributo, valor in esperado_no_front(campo).items():
                    self.assertIn(atributo, parser.attrs[nome], f'{nome}: falta {atributo} no Front')
                    if valor is not None:
                        self.assertEqual(parser.attrs[nome][atributo], valor, f'{nome}: {atributo} diverge do Back')
            for invalido in valores_invalidos(campo):
                with self.subTest(lado='back', campo=nome, valor=str(invalido)[:20]):
                    for valor in dados_validos.values():      # arquivo já lido volta ao início a cada POST
                        if hasattr(valor, 'seek'):
                            valor.seek(0)
                    antes = modelo.objects.count()
                    resposta = self.client.post(url, {**dados_validos, nome: invalido})
                    self.assertIn(resposta.status_code, (200, 400, 422))
                    self.assertEqual(modelo.objects.count(), antes, f'{nome}: valor inválido foi gravado')
```

Campos com widget próprio (máscara, seletor de cores, editor rico) entram em `ignorar` e ganham teste específico, sem deixar de constar na matriz.

---

## 16. Autenticação

> **Autenticação ≠ Autorização.** Autenticar prova *quem* é; a Seção 17 decide *o que pode*.

### 16.1. Senhas: Argon2id, política e campos de conta

- `PASSWORD_HASHERS` com `apps.accounts.hashers.Argon2PepperPasswordHasher` (Argon2id com salt e pepper, abaixo) **em primeiro lugar**, seguido do `Argon2PasswordHasher` do Django e dos demais (para migrar hashes antigos no próximo login); `argon2-cffi` no `requirements.txt`.
- `AUTH_PASSWORD_VALIDATORS` ativos: similaridade com atributos do usuário, tamanho mínimo (padrão do ecossistema: **10** caracteres), senhas comuns e senhas só numéricas. O produto pode endurecer (Doc ② §9.2), nunca afrouxar.
- Senhas, **inclusive as temporárias**, nunca vão para log, auditoria, e-mail, mensagem *flash* persistida, URL ou resposta. Única exceção: a exibição da senha temporária **uma vez** ao operador que a gerou (Seção 16.7).
- **Campos de conta** no usuário customizado. São criados junto com ele, **antes da primeira migração** (Seção 10.4), com `editable=False` e nunca expostos em formulário ou serializer:

| Campo | Tipo | Finalidade |
| :--- | :--- | :--- |
| `deve_trocar_senha` | booleano, padrão `False` | Troca obrigatória no próximo acesso (Seção 16.6) |
| `senha_temporaria_expira_em` | data/hora, nulo | Validade da senha temporária (Seção 16.7) |
| `senha_alterada_em` | data/hora, nulo | Última troca feita pelo próprio titular |
| `sessao_versao` | inteiro, padrão `0` | Incrementar encerra todas as sessões do usuário (Seção 16.8) |
| `mfa_ativa` | booleano | 2FA cadastrada e confirmada |
| `mfa_segredo_cifrado` | texto limitado (`CharField`, `max_length=255`) | Segredo TOTP cifrado com Fernet (Seção 18.1) |
| `mfa_ultimo_passo` | inteiro grande | Último passo TOTP aceito (anti-reuso) |
| `mfa_codigos` | JSON limitado (`TamanhoMaximoJSON(max_bytes=4 * 1024)`, Seção 15.4) | Hashes dos códigos de recuperação |

**Salt e pepper.**

- **Salt:** sorteado pelo Django para cada senha (128 bits) e guardado junto do hash. É automático: não criar à mão.
- **Pepper:** segredo único do sistema, **fora do banco**. Se só o banco vazar, as senhas não podem ser testadas sem ele. Não protege as senhas digitadas durante uma invasão do servidor.
- **Ordem:** Argon2id com salt e, sobre o resultado, HMAC-SHA256 com o pepper. É a mesma em todos os ambientes; só muda quem calcula:

| Ambiente | Onde fica o pepper | Quem calcula o HMAC |
| :--- | :--- | :--- |
| Desenvolvimento e testes | `.env` local, com valor próprio (`PASSWORD_PEPPERS`). Usar um KMS também aqui, se houver, é incentivado | o Django |
| Homologação e produção, **recomendado** | **KMS**, que faz a conta e não entrega a chave (Seção 18.4) | o KMS |
| Homologação e produção **sem KMS** | `.env` do servidor, com valor próprio e a justificativa no Doc ② §9.2 | o Django |

- **Em produção, usar KMS sempre que possível.** Quem invade o servidor lê o `.env` e o banco juntos; com o KMS, a chave não sai do serviço. O agente **DEVE** explicar isso ao usuário e propor o KMS.
- **Sem KMS, o pepper PODE ficar no `.env`**, também em produção. Ele continua protegendo o caso mais comum, o vazamento só do banco (cópia, *SQL injection*). Condições: chave própria de cada ambiente, arquivo legível só pelo usuário do serviço, cópia guardada **separada da do banco** e o motivo registrado no Doc ② §9.2. O *check* `accounts.W003` lembra da pendência a cada `manage.py check`.
- **Passar do `.env` para o KMS** não exige redefinir senhas: criar a versão nova no KMS e seguir a "Troca do pepper", abaixo. A função do provedor atende às duas versões até a antiga sair de uso.
- **O banco guarda** identificador do hasher, versão do pepper, parâmetros do Argon2id, salt e hash final. **Nunca** vão para banco, log ou auditoria: a senha, o pepper e o **resultado do Argon2id antes do HMAC**, com o qual as senhas poderiam ser testadas sem o pepper.
- **Sem pepper, o sistema não inicia** (`validar_configuracao()` no `ready()` do `AppConfig` de `accounts`). Testes e integração contínua usam um pepper próprio, sem valor real.
- **KMS fora do ar:** o login responde `503` com mensagem neutra e tempo máximo de espera (sugestão: 3 s), e não conta como senha errada. Quem já está logado continua. A queda momentânea é risco aceito.
- O provedor do KMS é escolha de cada projeto (Doc ② §9.2). Ele entra no código como uma função `(versao, dados) -> bytes` com HMAC-SHA256, indicada em `PEPPER_PROVEDOR`; ela converte erro ou demora em `PepperIndisponivel`.
- Códigos de recuperação da 2FA: preferir o HMAC com `HMAC_KEY` (Seção 16.5, item 5). Com o hasher do Django, cada conferência faria uma chamada ao KMS por código.

```python
# settings.py — senhas
PASSWORD_HASHERS = [
    'apps.accounts.hashers.Argon2PepperPasswordHasher',
    'django.contrib.auth.hashers.Argon2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
]
PEPPER_PROVEDOR = env('PEPPER_PROVEDOR', default='apps.accounts.pepper.local')   # recomendado em produção: função do KMS
PEPPER_VERSAO = env('PEPPER_VERSAO', default='v1')                    # curta: o hash precisa caber em 128 caracteres
PASSWORD_PEPPERS = env.dict('PASSWORD_PEPPERS', default={})           # sem KMS: v1=chave,v2=chave
```

```python
# apps/accounts/pepper.py — quem calcula o HMAC do pepper (Seção 16.1)
import hashlib
import hmac

from django.conf import settings
from django.core.checks import Tags, Warning, register
from django.core.exceptions import ImproperlyConfigured
from django.utils.module_loading import import_string

LOCAL = 'apps.accounts.pepper.local'


class PepperIndisponivel(Exception):
    """O serviço não respondeu. O login responde 503 neutro e não conta como senha errada."""


def local(versao: str, dados: bytes) -> bytes:
    """Só desenvolvimento e testes: a chave vem do .env."""
    try:
        chave = settings.PASSWORD_PEPPERS[versao].encode()
    except KeyError as erro:
        raise PepperIndisponivel(f'versão {versao} sem chave') from erro
    return hmac.digest(chave, dados, hashlib.sha256)


def calcular(versao: str, dados: bytes) -> bytes:
    return import_string(settings.PEPPER_PROVEDOR)(versao, dados)


def validar_configuracao():
    """Chamada no ready() do AppConfig: sem pepper, o sistema não inicia."""
    if settings.PEPPER_PROVEDOR == LOCAL and len(settings.PASSWORD_PEPPERS.get(settings.PEPPER_VERSAO, '')) < 32:
        raise ImproperlyConfigured('PASSWORD_PEPPERS sem chave de 32 ou mais caracteres para a versão atual.')


@register(Tags.security)
def checar_pepper(app_configs, **kwargs):
    """Não impede o início: lembra que, fora do desenvolvimento, o KMS é o recomendado."""
    if settings.DEBUG or settings.PEPPER_PROVEDOR != LOCAL:
        return []
    return [Warning('O pepper das senhas está no .env. Quem invadir o servidor lê o .env e o banco juntos.',
                    hint='Sempre que possível, use um KMS e indique a função dele em PEPPER_PROVEDOR.',
                    id='accounts.W003')]
```

```python
# apps/accounts/hashers.py — Argon2id com salt e, sobre o resultado, HMAC-SHA256 com o pepper (Seção 16.1)
import base64

from django.conf import settings
from django.contrib.auth.hashers import Argon2PasswordHasher, must_update_salt
from django.utils.crypto import constant_time_compare

from .pepper import calcular


class Argon2PepperPasswordHasher(Argon2PasswordHasher):
    """Guarda: argon2_pepper$<versão>$argon2id$v=19$m=…,t=…,p=…$<salt>$<HMAC>. O hash do Argon2id nunca é guardado."""

    algorithm = 'argon2_pepper'

    def _aplicar(self, argon, versao):
        """argon = 'argon2id$v=19$m=…$<salt>$<hash>'; o último campo dá lugar ao HMAC."""
        mac = base64.b64encode(calcular(versao, argon.encode())).decode().rstrip('=')
        return f"{self.algorithm}${versao}${argon.rsplit('$', 1)[0]}${mac}"

    def _separar(self, encoded):
        _, versao, argon = encoded.split('$', 2)
        return versao, argon

    def encode(self, password, salt):
        argon = super().encode(password, salt).removeprefix(f'{self.algorithm}$')
        return self._aplicar(argon, settings.PEPPER_VERSAO)

    def decode(self, encoded):
        versao, argon = self._separar(encoded)
        return {**super().decode(f'{self.algorithm}${argon}'), 'pepper': versao}

    def verify(self, password, encoded):
        versao, _ = self._separar(encoded)
        dados = self.decode(encoded)
        p = dados['params']
        argon = self._load_library().low_level.hash_secret(
            password.encode(), dados['salt'].encode('latin1'), time_cost=p.time_cost, memory_cost=p.memory_cost,
            parallelism=p.parallelism, hash_len=p.hash_len, type=p.type, version=p.version,
        ).decode('ascii').removeprefix('$')
        return constant_time_compare(self._aplicar(argon, versao), encoded)

    def must_update(self, encoded):
        dados = self.decode(encoded)
        atual, novo = dados['params'], self.params()
        novo.salt_len = atual.salt_len
        return (dados['pepper'] != settings.PEPPER_VERSAO or atual != novo
                or must_update_salt(dados['salt'], self.salt_entropy))

    def envolver(self, encoded):
        """Protege um hash do Argon2 do Django já gravado, sem conhecer a senha."""
        return self._aplicar(encoded.removeprefix('argon2$'), settings.PEPPER_VERSAO)
```

**Projeto que já tem senhas.** Aplicar `envolver()` a cada hash que comece por `argon2$`, em lotes, **substituindo** o valor antigo, que não pode ficar em outra coluna. Os demais algoritmos são atualizados no próximo login. Cópias antigas do banco continuam sem pepper e devem ser guardadas ou descartadas com esse cuidado.

**Troca do pepper.**

1. **Só por motivo** (suspeita de vazamento, chave que possa ter sido copiada, mudança do `.env` para o KMS), e não por calendário.
2. Criar a versão nova e mudar `PEPPER_VERSAO`. A nova grava, a antiga só confere, e cada hash é atualizado no próximo login da pessoa.
3. Quem não entrar em **12 meses** (prazo ajustável) tem a senha trocada por uma aleatória e usa a recuperação de senha. **Não** usar `set_unusable_password()`: o Django deixaria de enviar o link a essa conta.
4. Destruir a versão antiga só quando nenhum hash a usar, depois de algumas semanas desativada.
5. Vazaram o pepper **e** o banco: trocar já todas as senhas por aleatórias, encerrar as sessões e avisar os titulares.

Perder o pepper obriga todos a redefinir a senha. No KMS, proteger a chave contra exclusão; no `.env`, manter cópia separada da do banco.

---

### 16.2. Login

- **Login com usuário e senha é obrigatório.** OAuth 2.0/2.1 é complementar (opcional por produto): o sistema não fica dependente só de provedor externo.
- Mensagens de erro genéricas (não revelar se o usuário existe). Logout por POST. Rate limit e lockout (Seção 19), inclusive no Admin.
- `next` sempre validado com `url_has_allowed_host_and_scheme`; destino inválido vai para a home do perfil.
- **Ordem do formulário de login (padrão obrigatório em qualquer variante de layout, Seção 11.11):**

| # | Elemento | Observação |
| :-: | :--- | :--- |
| 1 | Usuário / e-mail | `autocomplete="username"` |
| 2 | Senha | `autocomplete="current-password"`; botão mostrar/ocultar |
| 3 | Lembrar-me | Somente se o produto usar (item "Lembrar-me" abaixo) |
| 4 | Botão **Entrar** | Ação principal |
| 5 | Link **Esqueci minha senha** | **Abaixo do botão**: é um recurso menos usado |
| 6 | Divisor "ou" e botões de login social (OAuth) | Somente se habilitados |
| 7 | Link de cadastro ou solicitação de acesso | Somente se existir |

**"Esqueci minha senha" nunca fica entre o campo de usuário e o de senha.** Nessa posição ele quebra o fluxo de teclado (usuário → `Tab` → senha → `Enter`), atrapalha os gerenciadores de senha, que esperam os dois campos consecutivos, e dá peso visual a um recurso raro. A ordem no código (DOM) é igual à ordem visual, sem `tabindex` positivo. O link permanece agrupado com as credenciais locais, acima do divisor do OAuth. O link existe mesmo quando a recuperação por e-mail está desabilitada (Seção 16.3).

**Fluxo depois da senha correta** (aplicado pelo middleware de sessão segura, Seção 16.8):

```text
senha correta ─► 2FA: verificar, ou cadastrar se ainda não cadastrada (16.5; exigida de todos)
              ─► troca obrigatória de senha, se deve_trocar_senha (16.6)
              ─► onboarding (Doc ② §2.2) ou home do perfil
```

1. Cada etapa só começa depois da anterior. Enquanto houver etapa pendente, o middleware **nega por padrão**: só passam as rotas da etapa, o logout, os estáticos e `/tema.css`. Qualquer outra rota (inclusive o Admin e a landing) redireciona para a etapa pendente (web) ou responde `403` com o código `etapa_pendente` (API).
2. **Lembrar-me:** desmarcado, o cookie de sessão expira ao fechar o navegador (`request.session.set_expiry(0)`); marcado, expira no tempo máximo de login. Nos dois casos valem os limites do servidor (Seção 16.8).
3. **Senha temporária vencida** (Seção 16.7): somente **depois** de a senha ser conferida como correta, a tela informa que a senha temporária venceu e orienta a pedir nova redefinição. Antes disso, a mensagem é a genérica.
4. Login com sucesso e com falha são auditados (Seção 21.1); o bloqueio por excesso de falhas também.

---

### 16.3. Recuperação de senha: dois modos

| Modo | Quando está disponível | Quem inicia | Resultado |
| :--- | :--- | :--- | :--- |
| **A — por e-mail** | Habilitado no Doc ② §9.2, **provedor de e-mail configurado** (Seção 16.9) e conta **com e-mail** | O próprio titular, pelo link "Esqueci minha senha" | Link de uso único; o titular escolhe a nova senha |
| **B — por usuário com privilégio** | **Sempre** | Quem tem `accounts.redefinir_senha` (Seção 17.5) | **Senha temporária gerada na troca** + troca obrigatória no próximo acesso (Seções 16.6 e 16.7) |

O Modo B sempre existe: é o caminho para contas sem e-mail, para produtos sem provedor de e-mail e para quem perdeu o acesso à própria caixa de e-mail.

**Modo A — por e-mail:**

1. Views nativas do Django: `PasswordResetView`, `PasswordResetDoneView`, `PasswordResetConfirmView` e `PasswordResetCompleteView`, com templates próprios (variantes de Login, Seção 11.11) e e-mail em texto e HTML (`subject_template_name`, `email_template_name`, `html_email_template_name`).
2. Token nativo (`default_token_generator`): perde a validade quando a senha muda (uso efetivamente único) e ao fim do `PASSWORD_RESET_TIMEOUT` (padrão: **900 s, 15 min**), declarado no baseline (Seção 12.3).
   - O Django confere o prazo também ao **enviar** a senha nova: ele inclui a chegada do e-mail, a abertura do link e a digitação.
   - O e-mail e a tela informam o prazo. Link vencido leva a uma página com o botão para pedir outro.
   - A configuração vale para o sistema todo. Link que precise de prazo maior (convite, redefinição em massa) usa token próprio (`django.core.signing`, com `max_age` e uso único), sem aumentar o `PASSWORD_RESET_TIMEOUT`.
3. **Resposta idêntica** (mesma página e mesmo status) quer o e-mail exista ou não, quer a conta esteja inativa ou sem e-mail. Estourar o limite **por e-mail** também devolve a resposta neutra, sem enviar; estourar o limite **por IP** devolve `429` (Seção 19.4).
4. O domínio do link vem do `.env` (`SITE_DOMINIO`, passado como `domain_override`, com `use_https = not DEBUG`). Nunca do cabeçalho `Host` sem validação.
5. `post_reset_login = False` (padrão do Django): depois de redefinir, o titular entra pelo login normal e **passa pela 2FA**. A redefinição por e-mail **não** desativa a 2FA.
6. Ao concluir: `deve_trocar_senha=False`, `senha_temporaria_expira_em=None`, `senha_alterada_em=agora`, `sessao_versao += 1` (encerra todas as sessões), contadores de falha de login da conta zerados, auditoria e aviso "sua senha foi alterada" por e-mail (sem a senha).
7. Envio pelo `django-anymail` (Seção 16.9), depois do commit da transação. Falha de envio vai para o log e não muda a resposta.
8. **Modo A desabilitado** (sem provedor ou por decisão do produto): o link "Esqueci minha senha" continua no formulário e leva a uma página com as instruções do Modo B (a quem recorrer, Doc ② §9.2), sem formulário e sem revelar contas.

**Modo B — por usuário com privilégio:** Seção 16.7.

---

### 16.4. OAuth 2.0 / 2.1 (django-allauth)

- Fluxo **Authorization Code** com **PKCE** quando o provedor suportar; sem *implicit flow*; redirect URIs exatos.
- `client_id`/`client_secret` no `.env`, nunca no código. Com tenancy diferente de `single`, as credenciais por tenant ficam **cifradas com Fernet no banco** (Seção 10.6).
- **Não armazenar tokens** do provedor, a menos que o produto precise chamar APIs dele em nome do usuário (`SOCIALACCOUNT_STORE_TOKENS` fica falso por padrão). Se armazenar, **token e refresh token cifrados com Fernet em repouso** (Seção 18.1).
- Escopos mínimos. Não vincular conta social a conta existente por e-mail não verificado.
- A **2FA vale também depois do login social** (Seção 16.5); a expiração do login também (Seção 16.8). A troca obrigatória de senha não se aplica a conta sem senha utilizável.
- Provedores habilitados: Doc ② §9. Uma página técnica tipo "Wizard" para guiar a configuração das chaves PODE existir, restrita a perfil técnico e sem exibir segredos já gravados.

---

### 16.5. Verificação em duas etapas (2FA / TWOFACTOR)

1. **Método:** TOTP (RFC 6238): HMAC-SHA1, 6 dígitos, passo de 30 s, tolerância de ±1 passo. Compatível com os aplicativos autenticadores comuns (Google Authenticator, Microsoft Authenticator, FreeOTP, 1Password etc.). SMS e e-mail **não** são aceitos como segundo fator.
2. **Obrigatoriedade: todos os usuários.** A 2FA é exigida de todo usuário com login: grupos 0 a 4 e usuários externos (Seção 17.4). Isentar um grupo ou o perfil externo é decisão do responsável, registrada como exceção no Doc ② §10.2 e por ADR (Seção 7.9); os grupos 3 e 4 **nunca** são isentos.
   - **Desligamento temporário, só em desenvolvimento local:** `MFA_OBRIGATORIA=False` no `.env` desliga a 2FA de todos **apenas com `DEBUG=True`**. Com `DEBUG=False` (homologação, produção e qualquer servidor acessível de fora), a chave é ignorada, a 2FA continua exigida e o *system check* `accounts.E001` acusa a configuração. Em desenvolvimento, o aviso `accounts.W001` lembra que ela está desligada.
   - **Testes automatizados não desligam a 2FA:** os testes de outras funcionalidades entram pelo helper `entrar()` (abaixo), e o fluxo real da 2FA é coberto pelo teste 24 (Seção 22.1).
3. **Cadastro:** segredo de 160 bits (`secrets.token_bytes(20)`, em Base32), mostrado como QR code (URI `otpauth://`) e como chave em texto, em grupos de 4. Só é ativado depois de um código válido. Enquanto pendente, o segredo fica só na sessão do servidor; ativado, é gravado **cifrado com Fernet** em `mfa_segredo_cifrado`.
4. **Verificação:** cada código vale uma única vez (`mfa_ultimo_passo`: passo igual ou anterior ao último aceito é recusado); comparação em tempo constante (`hmac.compare_digest`); **5 códigos errados bloqueiam por 15 min** (por usuário, Seção 19.4); falhas e bloqueios auditados.
5. **Códigos de recuperação:** 10 códigos de uso único, com 10 ou mais caracteres de um alfabeto sem caracteres ambíguos, exibidos **uma vez** (resposta com `Cache-Control: no-store`) e guardados só como hash (HMAC-SHA256 com chave dedicada, ou o hasher do Django). Usar um código é auditado e avisa o titular por e-mail. Gerar novos códigos invalida os anteriores.
6. **Trocar de dispositivo** (pelo titular): exige a senha atual e um código válido do dispositivo atual (ou um código de recuperação). O novo segredo só substitui o anterior depois de confirmado por um código. O titular **não** desativa a 2FA, porque ela é obrigatória para todos (item 2).
7. **Revogar** (perda do dispositivo): ação de quem tem `accounts.redefinir_senha` (Seção 16.7, item 7). Apaga o segredo e os códigos, incrementa `sessao_versao`, audita e avisa o titular. O cadastro de um novo dispositivo é exigido no próximo login.
8. **Sessão:** depois da verificação, `mfa_ok=True` na sessão do servidor. Enquanto `mfa_exigida()` for verdadeira, nenhuma rota protegida (nem o Admin) abre sem `mfa_ok`.
9. **Implementação.** Padrão do ecossistema: módulo próprio `apps/accounts/totp.py`, **só biblioteca padrão** (`hmac`, `hashlib`, `base64`, `struct`, `secrets`), baseado na **RFC 6238** (TOTP) e testado com os vetores oficiais dela. Outra implementação **só por ADR** (Seção 7.9), e só se cumprir os itens 1 a 8, comprovado pelo teste 24 com a varredura do banco. O `django-two-factor-auth` (sobre o `django-otp`) **não é aceito como vem**: grava o segredo TOTP e os códigos de recuperação legíveis no banco (contraria os itens 3 e 5), seus templates carregam scripts de CDN (contraria o Anexo ①-A) e a versão 1.18 não declara suporte ao Django 6. O `allauth.mfa`, quando o projeto já usa o `django-allauth` no login, segue a mesma regra. O QR code também é **próprio**: `apps/accounts/qr.py` desenha o SVG no servidor, entregue como `data:` em `<img>`, compatível com a CSP. Biblioteca de terceiro para o TOTP ou para o QR (`pyotp`, `segno`, `qrcode`) só por ADR, e gerar o QR em serviço externo é proibido, porque entregaria o segredo. Copie os dois módulos e o teste de `padrao/totp_2fa/`, sem alterar; a chave em texto é sempre exibida.

Implementação de referência da obrigatoriedade (item 2) e dos helpers de teste (teste 24 e demais testes com login):

```python
# apps/accounts/mfa.py — 2FA para todos (Seção 16.5, item 2)
from django.conf import settings
from django.core.checks import Error, Tags, Warning, register


def mfa_exigida() -> bool:
    """2FA para todos. Só o desenvolvimento local (DEBUG=True) pode desligá-la; na dúvida, exige."""
    return settings.MFA_OBRIGATORIA or not settings.DEBUG


@register(Tags.security)
def checar_2fa(app_configs, **kwargs):
    if settings.MFA_OBRIGATORIA:
        return []
    if settings.DEBUG:
        return [Warning('2FA desligada (MFA_OBRIGATORIA=False): vale só neste ambiente de desenvolvimento local.',
                        hint='Religue antes de testar o fluxo de login.', id='accounts.W001')]
    return [Error('MFA_OBRIGATORIA=False só vale com DEBUG=True; aqui ela é ignorada e a 2FA continua exigida.',
                  hint='Remova MFA_OBRIGATORIA do .env deste ambiente.', id='accounts.E001')]
```

```python
# apps/accounts/apps.py
from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = 'apps.accounts'

    def ready(self):
        from . import mfa, signals  # noqa: F401  (registra o check da 2FA e o sinal de login)
        from .pepper import validar_configuracao
        validar_configuracao()      # sem pepper, o sistema não inicia (Seção 16.1)
```

```python
# apps/core/testes/acesso.py — login nos testes e varredura de segredos (Seção 16.5)
import base64

from django.db import connection


def entrar(cliente, usuario):
    """Sessão completa (2FA concluída) para testar outras funcionalidades, sem desligar a 2FA.
    O fluxo real da 2FA (cadastro, código, código de recuperação) é coberto pelo teste 24."""
    cliente.force_login(usuario)           # dispara user_logged_in → marcar_sessao (mfa_ok=False)
    sessao = cliente.session               # cada acesso devolve um objeto novo: guardar antes de alterar
    sessao['mfa_ok'] = True
    sessao.save()
    return cliente


def texto_do_banco() -> str:
    """Todo o conteúdo do banco, em minúsculas, para procurar segredos gravados em claro."""
    partes = []
    with connection.cursor() as cursor:
        for tabela in connection.introspection.table_names():
            cursor.execute(f'SELECT * FROM {connection.ops.quote_name(tabela)}')
            for linha in cursor.fetchall():
                for valor in linha:
                    if isinstance(valor, (bytes, memoryview)):
                        valor = bytes(valor)
                        partes += [valor.hex(), valor.decode('latin-1')]
                    elif valor is not None:
                        partes.append(str(valor))
    return '\n'.join(partes).lower()


def formas_do_segredo(segredo_base32: str) -> set[str]:
    """Formas em que um segredo TOTP vazado apareceria: Base32, hex e bytes."""
    bruto = base64.b32decode(segredo_base32 + '=' * (-len(segredo_base32) % 8))
    return {segredo_base32.lower().rstrip('='), bruto.hex(), bruto.decode('latin-1').lower()}
```

```python
# apps/accounts/tests/test_2fa_repouso.py — teste 24: nada da 2FA em claro no banco (itens 3 e 5)
from django.test import TestCase

from apps.core.testes.acesso import formas_do_segredo, texto_do_banco


class SegredoEmRepousoTests(TestCase):
    def test_banco_sem_segredo_nem_codigo_em_claro(self):
        # helper do projeto: percorre as telas reais de cadastro e de códigos e devolve o que foi exibido
        segredo, codigos = cadastrar_2fa_pelas_telas(self.client, self.usuario)
        banco = texto_do_banco()
        for forma in formas_do_segredo(segredo):
            self.assertNotIn(forma, banco)
        for codigo in codigos:
            for forma in (codigo.lower(), codigo.replace('-', '').lower()):
                self.assertNotIn(forma, banco)
```

---

### 16.6. Primeiro acesso e troca obrigatória de senha

1. **Regra:** uma senha só é de uso contínuo quando foi **escolhida pelo próprio titular**. Toda senha definida por outra pessoa ou por um processo liga `deve_trocar_senha=True`: conta criada por usuário com privilégio, conta criada por comando, *seed* ou importação, e senha redefinida no Modo B (Seção 16.7).
2. **Não exigem troca:** o `createsuperuser` no ambiente local (o titular digita a própria senha) e o **convite por link** (token assinado com `django.core.signing`, validade padrão de 72 h, uso único), em que o titular escolhe a senha ao aceitar. A forma de criar contas é declarada no Doc ② §9.2.
3. **Bloqueio:** com `deve_trocar_senha`, depois da senha e da 2FA, o middleware só libera a tela de troca, as rotas da 2FA, o logout, os estáticos e `/tema.css` (Seção 16.2, item 1). O onboarding do produto vem **depois** da troca.
4. **Tela "Definir nova senha"** (variante de Login): senha atual (a temporária), nova senha e confirmação, com `autocomplete="current-password"` e `autocomplete="new-password"`. Validadores da Seção 16.1 no Back e, para orientação, no Front (Seção 15.2). A nova senha precisa ser **diferente** da atual.
5. **Ao concluir:** `deve_trocar_senha=False`, `senha_temporaria_expira_em=None`, `senha_alterada_em=agora`, `sessao_versao += 1` e `update_session_auth_hash` (fica só a sessão corrente). A troca é auditada e o titular recebe aviso por e-mail, quando houver.
6. **Trocar a própria senha** fora do primeiro acesso: em **Segurança da conta**, com as mesmas regras dos itens 4 e 5 e o limite de senhas atuais erradas (Seção 19.4).

---

### 16.7. Senha temporária e redefinição por usuário com privilégio (Modo B)

1. **Quem pode:** quem tem `accounts.redefinir_senha` (Seção 17.5), com a 2FA concluída na sessão. O alvo **nunca** é o próprio operador (ele usa "Trocar minha senha") e tem nível de privilégio **igual ou inferior** ao do operador (ordem do Doc ② §6.1). O Administrador (3) não redefine a senha de um Desenvolvedor (4) (Seção 17.4). RECOMENDADO: pedir a senha do operador antes da ação (reautenticação).
2. **A senha temporária é criada pelo sistema no momento da redefinição:** gerada com `secrets`, com 16 ou mais caracteres de um alfabeto sem caracteres ambíguos (ex.: `KX7M-Q2RD-9HTW-B4NP`), e aprovada pelos validadores da Seção 16.1. O operador **não escolhe nem digita** a senha, e nenhuma senha temporária é reaproveitada.
3. **Efeitos, numa única transação** (`transaction.atomic`): `set_password`, `deve_trocar_senha=True`, `senha_temporaria_expira_em = agora + validade` (padrão: **24 h**; valor no Doc ② §9.2), `sessao_versao += 1` (encerra todas as sessões do alvo) e contadores de falha de login do alvo zerados (desbloqueia a conta).
4. **Exibição:** uma única vez, ao operador, na tela de confirmação (POST → redirecionamento → GET; guardada cifrada na sessão do operador e apagada na primeira leitura; resposta com `Cache-Control: no-store`). O operador repassa a senha por um canal fora do sistema (pessoalmente ou por telefone). **Nunca** por e-mail, log, auditoria, mensagem *flash* persistida, URL ou notificação.
5. **Aviso ao titular** por e-mail (Seção 16.9), quando houver e-mail: a senha foi redefinida por um operador, a senha temporária será entregue por ele e deve ser trocada no primeiro acesso; quem não reconhece a ação deve avisar o suporte. **Sem a senha.**
6. **Senha temporária vencida** não entra (Seção 16.2, item 3): é preciso uma nova redefinição.
7. **Revogar a 2FA** do alvo (perda do dispositivo) é uma ação separada, com as mesmas regras de permissão, auditoria e aviso (Seção 16.5, item 7).
8. **Auditoria:** operador, alvo, data, validade e origem (IP), sem a senha (Seção 21.1). Rate limit do operador: Seção 19.4.

---

### 16.8. Tempo de expiração do login (sessão segura)

1. **Dois limites**, aplicados **no servidor a cada requisição** pelo middleware `apps.accounts.middleware.SessaoSeguraMiddleware` (depois de `AuthenticationMiddleware` **e** de `MessageMiddleware`, porque cria mensagem ao expirar):

| Limite | Contado a partir de | Padrão do ecossistema | Faixa permitida |
| :--- | :--- | :-: | :-: |
| **Tempo máximo de login** | `login_em`, gravado na sessão no login | 480 min (8 h) | 1 a 7200 min |
| **Inatividade** | `ultima_atividade`, atualizada nas requisições autenticadas | 60 min | 0 (desligada) a 7200 min, nunca maior que o tempo máximo |

   Em **computador compartilhado** (recepção, balcão, caixa), a inatividade RECOMENDADA é de **30 min**.

2. **Política como dado:** modelo `PoliticaAcesso` (registro único da instalação), editado só pelo Desenvolvedor, com `accounts.politica_acesso`, na tela **Segurança do acesso** (alcance geral, Seção 17.6). `CheckConstraint` no banco reforça as faixas. A leitura usa cache curto e devolve o **padrão seguro (480/60) se o banco falhar**. Alterações são auditadas.
3. `SESSION_COOKIE_AGE` é só o **teto técnico** (`7200 * 60`). `ultima_atividade` é gravada com granularidade de 60 s, para não reescrever a sessão a cada requisição.
4. **Versão da sessão:** `sessao_versao` do usuário é copiada para a sessão no login; se divergir, a sessão termina na hora. Incrementar em: troca de senha, senha temporária, revogação da 2FA, desativação do usuário, mudança de grupo/perfil e na ação "Encerrar sessões em outros dispositivos" (Segurança da conta).
5. **Ao passar do tempo máximo** (ou divergir a versão da sessão): logout, mensagem neutra ("Sua sessão expirou. Entre novamente.") e redirecionamento ao login com `next` validado (web), ou `401` (API).
6. **Ao passar só da inatividade:** a sessão fica **bloqueada**, e o titular a retoma apenas com a **senha**, sem repetir a 2FA, enquanto não passar do tempo máximo.
   - Enquanto bloqueada, nada abre além da tela de retomada, do logout, dos estáticos e de `/tema.css`. API: `401` com o código `sessao_bloqueada`.
   - Retomar **não** renova o tempo máximo de login e troca o identificador da sessão (`cycle_key`).
   - Cinco senhas erradas encerram a sessão. Sessão sem a 2FA concluída e conta sem senha utilizável (login social) não são retomadas: fazem o login completo.
7. **Consulta automática não é atividade:** requisição feita pela tela sem ação da pessoa (atualização periódica, notificações) envia `X-Consulta-Automatica: 1` e não renova `ultima_atividade`. Sem isso, uma aba aberta nunca ficaria inativa.
8. **Falha fechada:** erro ao ler a política aplica 480/60; nunca dispensa expiração, 2FA ou troca de senha. O tempo máximo não pode ser desligado, e nenhum dos dois limites depende de permissão do usuário.
9. **Aviso antes de bloquear por inatividade:** PODE existir (JS estático, compatível com a CSP). "Continuar conectado" faz uma requisição autenticada que renova `ultima_atividade`; **nunca** renova o tempo máximo de login.
10. Vale para o Admin e para o login social. Tokens de API/JWT seguem a própria expiração (Seção 18.2).

Implementação de referência (mínima; o projeto adapta nomes de rota e o prefixo de API):

```python
# apps/accounts/signals.py — marca a sessão no login
import time
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

@receiver(user_logged_in)
def marcar_sessao(sender, request, user, **kwargs):
    agora = int(time.time())
    request.session.update({'login_em': agora, 'ultima_atividade': agora,
                            'sessao_versao': user.sessao_versao, 'mfa_ok': False})
```

```python
# apps/accounts/middleware.py — expiração do login, 2FA e troca obrigatória (Seções 16.2, 16.5, 16.6 e 16.8)
import time
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse

from .mfa import mfa_exigida
from .models import politica_vigente      # {'tempo_login_minutos': 480, 'inatividade_minutos': 60}

LIVRES_SEMPRE = ('accounts:logout', 'site:tema_css')
LIVRES_2FA = LIVRES_SEMPRE + ('accounts:mfa_cadastrar', 'accounts:mfa_verificar', 'accounts:mfa_codigos')
LIVRES_TROCA = LIVRES_2FA + ('accounts:senha_trocar',)
LIVRES_RETOMAR = LIVRES_SEMPRE + ('accounts:retomar',)
GRANULARIDADE = 60      # segundos entre gravações de ultima_atividade


def _api(request) -> bool:
    return request.path.startswith('/api/')


def _livre(request, nomes) -> bool:
    return request.path.startswith(settings.STATIC_URL) or request.path in {reverse(n) for n in nomes}


class SessaoSeguraMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if not user.is_authenticated:
            return self.get_response(request)
        s, agora, p = request.session, int(time.time()), politica_vigente()

        inativa = p['inatividade_minutos'] and agora - s.get('ultima_atividade', 0) > p['inatividade_minutos'] * 60
        retomavel = s.get('mfa_ok') and user.has_usable_password()
        expirou = (
            s.get('sessao_versao') != user.sessao_versao or not user.is_active
            or agora - s.get('login_em', 0) > p['tempo_login_minutos'] * 60
            or (inativa and not retomavel)
        )
        if expirou:                                    # falha fechada: sessão sem marcas também expira
            logout(request)
            if _api(request):
                return JsonResponse({'erro': 'sessao_expirada'}, status=401)
            messages.info(request, 'Sua sessão expirou. Entre novamente.')
            return redirect(f"{reverse('accounts:login')}?{urlencode({'next': request.get_full_path()})}")
        if inativa:                                    # bloqueada: só a senha retoma (item 6)
            if _livre(request, LIVRES_RETOMAR):
                return self.get_response(request)
            if _api(request):
                return JsonResponse({'erro': 'sessao_bloqueada'}, status=401)
            return redirect(f"{reverse('accounts:retomar')}?{urlencode({'next': request.get_full_path()})}")
        automatica = request.headers.get('X-Consulta-Automatica') == '1'      # item 7
        if not automatica and agora - s.get('ultima_atividade', 0) >= GRANULARIDADE:
            s['ultima_atividade'] = agora

        etapa = None
        if not s.get('mfa_ok'):
            if mfa_exigida():
                etapa = ('accounts:mfa_verificar' if user.mfa_ativa else 'accounts:mfa_cadastrar', LIVRES_2FA)
            else:
                s['mfa_ok'] = True                     # 2FA desligada no desenvolvimento local (Seção 16.5, item 2)
        if etapa is None and user.deve_trocar_senha:
            etapa = ('accounts:senha_trocar', LIVRES_TROCA)
        if etapa and not _livre(request, etapa[1]):    # nega por padrão enquanto houver etapa pendente
            if _api(request):
                return JsonResponse({'erro': 'etapa_pendente'}, status=403)
            return redirect(etapa[0])
        return self.get_response(request)
```

```python
# apps/accounts/views.py — retomada da sessão bloqueada por inatividade (item 6)
import time

from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, resolve_url
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.ratelimit import limpar_falhas, registrar_falha


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def retomar(request):
    destino = request.POST.get('next') or request.GET.get('next') or ''
    if not url_has_allowed_host_and_scheme(destino, {request.get_host()}, require_https=request.is_secure()):
        destino = resolve_url('site:home')
    if request.method == 'GET':
        return render(request, 'accounts/retomar.html', {'next': destino})
    conta = str(request.user.pk)
    if request.user.check_password(request.POST.get('senha', '')):
        limpar_falhas('retomar', conta)
        request.session.cycle_key()                            # novo identificador; login_em não muda
        request.session['ultima_atividade'] = int(time.time())
        return redirect(destino)
    if registrar_falha(request, 'retomar', conta, maximo=5, janela=900):
        logout(request)
        return redirect('accounts:login')
    return render(request, 'accounts/retomar.html', {'next': destino, 'erro': 'Senha incorreta.'}, status=400)
```

Alternativa aceita: não chamar `login()` antes da 2FA (usuário "pendente" guardado na sessão do servidor), como fazem `django-two-factor-auth` e `allauth.mfa`. A troca obrigatória e a expiração continuam no middleware.

---

### 16.9. E-mails de conta: `django-anymail`

1. **Uso:** todo e-mail transacional da conta (recuperação de senha do Modo A, avisos de senha alterada e de senha redefinida, uso de código de recuperação da 2FA, convite) sai pelo `django-anymail`, com o provedor escolhido no `.env` (`EMAIL_PROVEDOR`): `brevo`, `mailgun`, `postmark`, `resend`, `sendgrid`, `amazon_ses`, `mailjet`, `sparkpost` etc. Também são aceitos `smtp` (backend SMTP do Django) e `console` (desenvolvimento).
2. **Configuração:** `INSTALLED_APPS += ['anymail']`. No Django ≥ 6.1, `MAILERS = {'default': {'BACKEND': 'anymail.backends.<provedor>.EmailBackend'}}` (o `EMAIL_BACKEND` está em descontinuação a partir da 6.1). No Django < 6.1, `EMAIL_BACKEND = 'anymail.backends.<provedor>.EmailBackend'`. As chaves do provedor ficam **só no `.env`**, como `ANYMAIL_<CHAVE>` (ex.: `ANYMAIL_BREVO_API_KEY`), e são lidas para `settings.ANYMAIL`.
3. **Ambientes:** desenvolvimento com `console` (padrão com `DEBUG=True`); testes com `locmem` (`django.core.mail.outbox`). Em produção, `console` é proibido: RECOMENDADO um *system check* do `core` que acuse erro com `DEBUG=False` e provedor `console`.
4. **Remetente:** `DEFAULT_FROM_EMAIL` com domínio verificado no provedor (SPF, DKIM e DMARC são infraestrutura do projeto).
5. **Envio:** depois do commit da transação (`transaction.on_commit`). Falha de envio vai para o log, sem o conteúdo do e-mail nem o token, e **nunca** muda a resposta ao usuário.
6. **Conteúdo:** texto e HTML, cores do tema (Seção 11.12, item 8), só os dados necessários e links absolutos com o domínio do `.env` (`SITE_DOMINIO`). **Nunca** senha (nem temporária), segredo de 2FA ou código de recuperação.
7. **Webhooks de rastreamento** do anymail (entrega, devolução), se usados, seguem a Seção 18.3 (assinatura) e têm rate limit.
8. **Sem provedor de e-mail em produção:** o Modo A fica desabilitado e só o Modo B atende (Seção 16.3).

```python
# settings.py — e-mail (Seção 16.9)
import os

INSTALLED_APPS += ['anymail']
EMAIL_PROVEDOR = env('EMAIL_PROVEDOR', default='console' if DEBUG else 'smtp')
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='nao-responda@localhost')
SITE_DOMINIO = env('SITE_DOMINIO', default='127.0.0.1:8000')
ACCOUNTS_RECUPERACAO_EMAIL = env.bool('ACCOUNTS_RECUPERACAO_EMAIL', default=True)   # Modo A (Doc ② §9.2)

_BACKENDS = {'console': 'django.core.mail.backends.console.EmailBackend',
             'smtp': 'django.core.mail.backends.smtp.EmailBackend'}
MAILERS = {'default': {'BACKEND': _BACKENDS.get(EMAIL_PROVEDOR, f'anymail.backends.{EMAIL_PROVEDOR}.EmailBackend')}}
# Com 'smtp', acrescentar 'OPTIONS' (host, port, username, password, use_tls) lidas do .env.
# Django < 6.1: EMAIL_BACKEND = MAILERS['default']['BACKEND']
ANYMAIL = {k.removeprefix('ANYMAIL_'): v for k, v in os.environ.items() if k.startswith('ANYMAIL_') and v}
```

---

## 17. Autorização

### 17.1. Princípio

Toda view, API, relatório e download verifica **ativamente** se quem requisita tem autorização. Ocultar um item de menu não protege a rota.

---

### 17.2. Política de respostas: 401, 403, 404, 429

> **Autenticação ≠ Autorização.** `401` responde "**quem é você?**" (falta identidade válida e completa). `403` e `404` respondem "**você pode?**" (a identidade é conhecida, mas falta permissão). Nunca usar `403` para quem não está autenticado, nem `401` para quem está autenticado sem permissão.

| Situação | Pergunta que falhou | Resposta |
| :--- | :--- | :--- |
| Não autenticado, ou autenticação incompleta (2FA pendente, sessão expirada), API ou cliente de máquina | Autenticação | `401` + `WWW-Authenticate`. |
| Não autenticado, view web | Autenticação | Destino configurado para o `401` (Seção 20.5); padrão: redirecionamento (302) ao login com `next` validado. |
| Autenticado sem a **funcionalidade** (RBAC), cuja existência é pública/conhecida (ex.: área administrativa genérica) | Autorização de função | `403`. |
| Autenticado com a funcionalidade, mas o **objeto** é de outro usuário/escopo, ou a existência dele não deve ser conhecida | Autorização de objeto | `404`, **idêntico** ao de recurso inexistente (mesmo corpo e status). Evita enumeração de recursos e usuários. |
| Limite de requisições excedido | — | `429` + `Retry-After`. |

**Ordem obrigatória das verificações** (em toda view, API, relatório e download):

```text
1. Autenticação completa?        não → 401 (web: destino do 401)      [antes de qualquer consulta ao objeto]
2. Tem a funcionalidade (RBAC)?  não → 403                            [antes de qualquer consulta ao objeto]
3. Objeto no escopo do usuário?  não → 404 idêntico ao inexistente    [queryset escopado, Seção 17.3]
4. Ação permitida no estado do objeto? não → 403 ou 409, conforme a regra de negócio
```

Consequências que os testes conferem (Seção 17.7): a resposta dos passos 1 e 2 **não depende** de o UUID existir (anônimo ou sem permissão recebe a mesma resposta para objeto existente, alheio e inexistente); e só o passo 3 consulta o objeto. A classificação por recurso fica no Doc ② §6.5.

---

### 17.3. IDOR e BOLA: padrão de queryset escopado

- Todo objeto é buscado por queryset **já filtrado** pelo requisitante/escopo (ex.: `Model.objects.visible_to(user)` + `get_object_or_404`). `Model.objects.get(id=...)` sem escopo em view é proibido.
- A checagem de propriedade vale para **consulta, edição e exclusão**, e também para listagens, exportações, ações em lote e opções de formulário (`ModelChoiceField` com queryset escopado).
- UUID e LNLN (Seção 10.4) dificultam adivinhar, mas **não substituem** a checagem.
- **Tenancy:** quando o modo não for `single`, o tenant é parte do escopo do queryset (Seção 10.6). Acessar dado de outro tenant é BOLA e responde `404`.
- **Gerenciador escopado falha fechado:** em modo diferente de `single`, o gerenciador-padrão (`objects`) dos modelos com escopo filtra pelo tenant corrente e **levanta erro** quando não há tenant no contexto, em vez de devolver tudo. Acesso entre tenants só por um gerenciador nomeado e explícito (ex.: `Modelo.todos_os_tenants`), restrito a comandos e ao superadministrador (Seção 17.6) e sempre auditado.
- **Atribuição em massa:** campos de escopo e de propriedade (`tenant`, `dono`, `criado_por`, `grupo`) **nunca** vêm da requisição: são definidos pelo servidor e ficam fora dos `fields` de forms e serializers.
- **Testes obrigatórios e reforçados:** Seção 17.7.

---

### 17.4. Padrão RBAC (mecanismo)

1. **Escala numerada de grupos** (padrão do ecossistema: 0 a 4). O número **identifica o grupo e não é ordem de privilégio**; a ordem é declarada no Doc ② §6.1. Os grupos **3 (Administrador)** e **4 (Desenvolvedor)** são reservados, com sentido fixo no ecossistema; **0 a 2** são perfis operacionais com nomes definidos pelo produto.
2. **Matriz Funcionalidade × Perfil como dado**, editável por toggle/checkbox. É a **fonte única** para checagem no backend, visibilidade de menus e templates. Padrão: negar.
3. **Verificação central, no servidor e a cada requisição:** mixin/decorator (ex.: `RBACRequiredMixin`, `@require_funcionalidade('codigo')`) e template tag. Toda requisição, por qualquer método, consulta a matriz em vigor para o perfil de quem pede; permissão que a tela mostra desligada e o servidor não confere é **falha de segurança**. Regra fixa no código só pode **restringir** além da matriz (teto), nunca ser uma segunda fonte que a ignore. Proibido espalhar `if user.groups...` pelo código.
4. **Regras de elevação e edição:**
   - ninguém atribui perfil acima do próprio nível de privilégio;
   - o Desenvolvedor (4) atribui qualquer perfil; o Administrador (3) atribui até o 3;
   - ninguém edita as **próprias** permissões; o Administrador não altera as permissões do grupo 4;
   - perfis operacionais não editam a matriz; a interface da matriz é visível somente para 3 e 4;
   - **quem altera a matriz depende do nível dela** (declaração obrigatória, Seção 17.6): em nível de **sistema**, somente o Desenvolvedor (4), e o Administrador (3) apenas consulta; em nível de **tenant**, o Administrador altera só a do próprio tenant.
5. **Proteção do último** Administrador/Desenvolvedor (não pode ser removido ou rebaixado).
6. **Segregação de funções** por produto (ex.: perfil operacional sem acesso a configurações globais ou a dados sensíveis): Doc ② §6.4.
7. Toda alteração de perfil ou de matriz é **auditada** (Seção 21) e invalida caches.
8. **Usuário externo** (cidadão, cliente, paciente etc.) fica **fora** da escala interna: modelado como perfil externo/portal com escopo restrito aos próprios dados (Doc ② §6.2).
9. **Funcionalidades reservadas** do ecossistema (Seção 17.5) e **escopo da atribuição** em tenancy (Seção 17.6).

---

### 17.5. Funcionalidades reservadas do ecossistema

Nomes fixos, registrados na matriz (Seção 17.4) por apps do ecossistema. Padrão: negar, exceto onde indicado.

| Funcionalidade | Permite | Padrão | Delegável? |
| :--- | :--- | :-: | :-: |
| `accounts.matriz` | Ver a matriz RBAC. **Alterar** depende do nível dela (Seção 17.6): de sistema, só o grupo 4; de tenant, também o 3, no próprio tenant | Grupos 3 e 4 | **Não** |
| `accounts.atribuir_perfis` | Atribuir perfis (com as regras de elevação da Seção 17.4) | Grupos 3 e 4 | Não |
| `accounts.redefinir_senha` | Redefinir a senha de outro usuário com **senha temporária** (Modo B) e revogar a 2FA dele (Seção 16.7), para alvo de nível igual ou inferior | Grupos 3 e 4 | Sim |
| `accounts.politica_acesso` | Alterar o tempo máximo de login e a inatividade (Seção 16.8). Alcance **geral** | **Só o grupo 4** | **Não** |
| `site.tema_editar` | Alterar o tema do **próprio tenant** (Seção 11.12). O tema geral é só do grupo 4 | Grupos 3 e 4 | Sim |
| `site.visibilidade_publica` | Ativar/desativar as páginas públicas (Seção 11.1). Alcance **geral** | **Só o grupo 4** | **Não** |
| `site.paginas_erro` | Alterar o destino de cada erro, quando a configuração for editável como dado (Seção 20.5, item 7). Alcance **geral** | **Só o grupo 4** | **Não** |

As de alcance **geral** são travadas por código no grupo 4 (Seção 17.6). Nas funcionalidades delegáveis, a matriz pode conceder o acesso a outros perfis (ex.: `accounts.redefinir_senha` a um perfil de suporte). A delegação **nunca** dispensa as regras de alvo da Seção 16.7 nem as de elevação da Seção 17.4. Esses itens aparecem no menu **Administração** somente para quem os possui.

---

### 17.6. Escopo da atribuição e superadministrador (tenancy)

- A atribuição de perfil a um usuário carrega **escopo** (global ou tenant), quando o modo de tenancy não for `single` (Seção 10.6).
- **Superadministrador** é um perfil com escopo **global**. Por padrão é o grupo 4; o produto pode estender ao grupo 3 no Doc ② §6.1.
- O Administrador de um tenant atua **somente** no seu tenant. Qualquer operação entre tenants é auditada (Seção 21.1).

**Nível da matriz RBAC: definição obrigatória antes de construir ou ajustar o projeto.** O Doc ② §8.8 declara um dos dois níveis. Sem declaração, vale **sistema**.

| Nível | A matriz vale para | Quem altera | Administrador (3) |
| :--- | :--- | :--- | :--- |
| **Sistema** (padrão) | Todos os tenants e usuários da instalação | **Somente o Desenvolvedor (4)** | Consulta, sem alterar |
| **Tenant** | Cada tenant tem as suas regras, sobre um padrão definido pelo Desenvolvedor | O Desenvolvedor, em todos; o Administrador, **só no próprio tenant** | Altera, com os limites abaixo |

- **Motivo:** em uma matriz única, a mudança feita pelo Administrador de um tenant vale para os demais. Ele também poderia religar para si uma permissão que lhe foi retirada. A separação dos dados entre tenants não impede isso.
- **Em `single`**, a matriz é sempre de sistema, e a mesma regra vale.
- **Condições para o nível de tenant**, todas prontas **antes** de liberar a alteração ao Administrador: regra gravada com o tenant e unicidade por tenant; consulta e cache da permissão com o tenant na chave; gravação limitada ao tenant da sessão, nunca ao informado na requisição; teto definido pelo Desenvolvedor, que o Administrador não ultrapassa; bloqueio para ampliar as próprias permissões ou as do próprio perfil; auditoria; testes de isolamento entre tenants.
- **Alternativa mais simples, a avaliar primeiro:** criar um **novo nível de usuário**, configurado pelo Desenvolvedor na matriz de sistema. O nível de tenant só se justifica se os tenants precisarem de permissões diferentes para o **mesmo** perfil, ou se o próprio Administrador tiver de administrá-las.
- **Projeto existente:** antes de fazer a matriz valer onde ela não era consultada, listar as regras gravadas em cada ambiente e o que passará a ser bloqueado, para o responsável decidir. Classificar também o alcance de cada funcionalidade já registrada.

**Funcionalidade geral é exclusiva do Desenvolvedor, por código.** Com matriz de **sistema** e mais de um tenant (loja, cliente, unidade) na mesma instalação, a permissão dada a um perfil vale nos tenants de todos. Por isso:

1. **Toda funcionalidade declara o alcance** ao ser registrada: **`geral`**, quando o efeito atinge mais de um tenant ou a instalação inteira, ou **`tenant`**, quando grava só no tenant de quem age. **Sem declaração, vale `geral`.**
2. **`geral` é habilitada unicamente para o grupo 4.** Não fica disponível para o Administrador nem para os perfis abaixo dele: não há menu, tela nem ação.
3. **Nem o Desenvolvedor consegue atribuí-la a outro perfil.** O bloqueio fica no código, não na matriz, para impedir uma atribuição por engano. São três travas, todas obrigatórias: a chave aparece **desabilitada** na tela; o servidor **recusa a gravação**, seja quem for o autor; e a **checagem da permissão ignora** registro gravado acima do teto (banco antigo, importação, comando ou edição direta).
4. **Mudar o alcance exige alterar o código**, com revisão, teste e ADR. Só vira `tenant` depois que o dado passar a ser gravado por tenant.
5. **O mesmo assunto pode ter as duas partes.** Exemplo: o tema de cada tenant é do seu Administrador; o tema geral, que vale para quem não escolheu, é só do Desenvolvedor. A tela confere o alcance do registro, além da funcionalidade.
6. **Consultar não é alterar:** o Administrador pode ver a matriz (`accounts.matriz`), sem mudar nada.
7. **Instalação de um só tenant:** não há outro tenant a proteger. O Doc ② §6.3 pode declarar como `tenant` a visibilidade pública, as páginas de erro e a política de acesso. A alteração da matriz continua só com o Desenvolvedor.

```python
# apps/accounts/rbac.py — teto fixo por alcance (Seção 17.6)
GERAL, TENANT = 'geral', 'tenant'
DESENVOLVEDOR = 4

ALCANCE = {                                   # funcionalidade ausente daqui é tratada como GERAL
    'accounts.politica_acesso': GERAL,
    'site.visibilidade_publica': GERAL,
    'site.paginas_erro': GERAL,
    'accounts.matriz': TENANT,                # só consulta; alterar segue o nível da matriz
    'accounts.atribuir_perfis': TENANT,
    'accounts.redefinir_senha': TENANT,
    'site.tema_editar': TENANT,
}


def pode_receber(funcionalidade: str, grupo: int) -> bool:
    """Teto fixo: usado pela tela (chave desabilitada), pela gravação e pela checagem."""
    return grupo == DESENVOLVEDOR or ALCANCE.get(funcionalidade, GERAL) == TENANT


def tem_permissao(funcionalidade: str, grupo: int, matriz: dict) -> bool:
    if grupo == DESENVOLVEDOR:
        return True
    return pode_receber(funcionalidade, grupo) and matriz.get((funcionalidade, grupo), False)   # o teto vem antes do dado


def gravar_permissao(funcionalidade: str, grupo: int, concedido: bool, matriz: dict) -> None:
    if concedido and not pode_receber(funcionalidade, grupo):
        raise PermissionDenied('Funcionalidade geral: exclusiva do Desenvolvedor.')            # vale também para ele
    matriz[(funcionalidade, grupo)] = concedido
```

No exemplo, `matriz` representa a tabela da matriz. Quem pode alterá-la continua sendo conferido antes, pela tabela de níveis acima.

---

### 17.7. Segregação de dados: bateria de testes IDOR/BOLA (reforçada em multi-tenant)

**Princípio:** segregação não se presume; **prova-se por teste**, rota a rota. A bateria abaixo é obrigatória em todo projeto. Em `single`, o "escopo B" é outro usuário (ou outra unidade de propriedade). Em `row`, `schema` ou `database`, ela roda **duas vezes**: entre usuários do mesmo tenant **e** entre tenants.

**Fixture padrão de segregação** (`apps/core/testes/segregacao.py`):

| Ator | Escopo | Uso |
| :--- | :--- | :--- |
| A1 | Tenant A, perfil operacional | Quem tenta o acesso indevido |
| A2 | Tenant A, mesmo perfil de A1 | Dono dos objetos "de outro usuário do mesmo tenant" |
| A3 | Tenant A, Administrador (3) | Confere que o administrador do tenant não sai do próprio tenant |
| B1 | Tenant B, mesmo perfil de A1 | Dono dos objetos "de outro tenant", com dados **espelhados** (mesmos nomes, códigos e slugs de A) |
| S | Superadministrador (Seção 17.6) | Único que atravessa tenants, sempre com auditoria |

Os dados espelhados pegam o erro de unicidade global (Seção 10.6) e o filtro feito por código ou slug em vez de escopo.

**Cobertura obrigatória** (cada linha vale entre usuários e, em multi-tenant, entre tenants):

| # | Vetor | Resultado esperado |
| :-: | :--- | :--- |
| 1 | Detalhe, edição, exclusão e ações (GET e POST) por UUID de objeto alheio | `404` **indistinguível** do UUID inexistente (mesmo status e mesmo corpo, desconsiderando nonce e token CSRF); objeto alheio **inalterado** |
| 2 | Listagens, busca, autocomplete, filtros e paginação | Nenhum registro alheio; totais e contagens sem os registros alheios |
| 3 | Painéis, indicadores, gráficos e agregações (`count`, `sum`) | Números calculados só sobre o escopo do requisitante |
| 4 | Exportações (CSV, PDF, planilha) e relatórios | Nenhuma linha alheia |
| 5 | Ações em lote (IDs enviados na requisição) | IDs alheios ignorados ou rejeitados; nada alheio alterado |
| 6 | Campos de escolha (`ModelChoiceField`, FK em serializer) com UUID alheio | Erro de validação no campo; nada gravado |
| 7 | Atribuição em massa (`tenant`, `dono`, `criado_por` enviados no POST) | Valor ignorado; o servidor define o escopo |
| 8 | Arquivos: download, miniatura e URL pré-assinada de outro escopo | `404`; URL assinada carrega o escopo no conteúdo assinado e é recusada fora dele |
| 9 | Troca de tenant forjada (cabeçalho, parâmetro, subdomínio, cookie) sem vínculo | Tenant não muda; `404` |
| 10 | Cache (página, fragmento, consulta) | Conteúdo de A nunca servido a B (chave com prefixo de escopo) |
| 11 | Tarefas em segundo plano e comandos | Recebem o tenant explícito; executar para A não lê nem grava B |
| 12 | Django Admin com usuário de tenant | Listas e formulários do Admin só com o próprio tenant |
| 13 | APIs (incluindo `OPTIONS`, `HEAD` e versões antigas de rota) | Mesmas respostas das linhas 1 a 7 |
| 14 | Administrador do tenant (A3) e superadministrador (S) | A3 não alcança B; S alcança, e a operação é auditada (Seção 21.1) |
| 15 | **Anônimo** (e sessão com 2FA pendente) em rota de objeto: UUID próprio, alheio e inexistente | Mesma resposta de `401` para os três (web: o mesmo destino); a existência do objeto não vaza |
| 16 | **Sem a funcionalidade** (RBAC) em rota de objeto: UUID próprio, alheio e inexistente | `403` idêntico para os três; o objeto nem é consultado (Seção 17.2, ordem) |
| 17 | **Escalada vertical (BFLA):** cada perfil em cada rota de funcionalidade que a matriz não lhe concede, por GET e POST | `403`; nada alterado. O teste é gerado a partir da própria matriz RBAC |
| 18 | Parâmetros indiretos: UUID alheio em *query string*, corpo JSON, cabeçalho ou campo oculto (ex.: `?pedido=<uuid>`, `{"cliente_id": …}`) | Ignorado ou `404`/erro de validação; nada alheio lido ou gravado |
| 19 | **LNLN verdadeiro de outra pessoa** em toda entrada que o aceita: busca, corpo JSON, campo oculto, filtro, importação e exportação | Resposta **igual** à do código inexistente; nada alheio lido, alterado ou excluído. Código com erro de digitação recebe o aviso próprio, que não depende de o código existir (Seção 19.4). O dono, com o mesmo código, encontra o registro |
| 20 | **Muitos LNLN, quase todos inexistentes** | `429` com `Retry-After` acima do limite; um único alerta por período; colega na mesma rede continua trabalhando; nem a resposta nem o momento do bloqueio revelam se o código existe |

**Varredura automática de rotas (teste sentinela):** o teste percorre **todas** as rotas do projeto que recebem UUID e falha se alguma não estiver no catálogo de segregação. Assim, uma rota nova não entra sem teste. Exceções (rota com UUID pública por desenho) são listadas e justificadas no Doc ② §6.6.

```python
# apps/core/testes/segregacao.py — IDOR/BOLA (Seção 17.7)
import re
import uuid

from django.forms.models import model_to_dict
from django.urls import URLResolver, get_resolver, reverse
from django.urls.converters import UUIDConverter

VOLATEIS = re.compile(rb'nonce="[^"]*"|name="csrfmiddlewaretoken" value="[^"]*"')


def _tem_uuid(padrao) -> bool:
    return any(isinstance(c, UUIDConverter) for c in getattr(padrao, 'converters', {}).values())


def rotas_com_uuid(resolver=None, ns='', herdou=False):
    """Nomes ('app:rota') de todas as rotas cujo caminho recebe um UUID."""
    for p in (resolver or get_resolver()).url_patterns:
        if isinstance(p, URLResolver):
            yield from rotas_com_uuid(p, f'{ns}{p.namespace}:' if p.namespace else ns, herdou or _tem_uuid(p.pattern))
        elif p.name and (herdou or _tem_uuid(p.pattern)):
            yield f'{ns}{p.name}'


class SegregacaoMixin:
    """setUp do projeto cria a fixture (A1, A2, A3, B1, S) e self.cliente_a1 autenticado como A1 por entrar() (Seção 16.5).

    CATALOGO = {'app:rota': fabrica}; fabrica(self) cria o objeto no escopo alheio (A2 ou B1)
    e devolve (objeto, kwargs_da_rota). EXCECOES: rotas com UUID públicas por desenho (Doc ② §6.6).
    """
    CATALOGO: dict = {}
    EXCECOES: frozenset = frozenset()

    def test_toda_rota_com_uuid_tem_teste_de_segregacao(self):
        faltam = set(rotas_com_uuid()) - set(self.CATALOGO) - set(self.EXCECOES)
        self.assertFalse(faltam, f'Rotas com UUID sem teste de segregação: {sorted(faltam)}')

    def test_objeto_alheio_responde_404_indistinguivel_e_fica_inalterado(self):
        for rota, fabrica in self.CATALOGO.items():
            objeto, kwargs = fabrica(self)
            antes = model_to_dict(objeto)
            falsos = {k: (uuid.uuid4() if isinstance(v, uuid.UUID) else v) for k, v in kwargs.items()}
            for metodo in ('get', 'post'):
                with self.subTest(rota=rota, metodo=metodo):
                    chamar = getattr(self.cliente_a1, metodo)
                    alheio = chamar(reverse(rota, kwargs=kwargs))
                    inexistente = chamar(reverse(rota, kwargs=falsos))
                    if alheio.status_code == 405:
                        continue
                    self.assertEqual(alheio.status_code, 404, f'{rota}: objeto alheio alcançável')
                    self.assertEqual(inexistente.status_code, 404)
                    self.assertEqual(VOLATEIS.sub(b'', alheio.content), VOLATEIS.sub(b'', inexistente.content),
                                     f'{rota}: 404 distinguível (permite enumeração)')
            objeto.refresh_from_db()                     # DoesNotExist aqui = objeto alheio foi excluído
            self.assertEqual(model_to_dict(objeto), antes, f'{rota}: objeto alheio foi alterado')
```

**LNLN: três testes sentinela.** A varredura acima só enxerga UUID. O LNLN não entra em rota, então:

1. **nenhuma rota pode recebê-lo.** O teste falha se alguma tiver parâmetro que aceitaria um LNLN (`str`, `slug`, `path` ou `re_path`). As que recebem outro texto, como slug ou token, são listadas em `ROTAS_DE_TEXTO` e justificadas no Doc ② §6.6;
2. **toda entrada que o recebe no corpo está em `LNLN_ENTRADAS` e tem teste.** `buscar_codigo()` (Seção 19.4) recusa uma rota fora da lista, e o teste exige a mesma lista no catálogo;
3. **toda entidade com ID tem LNLN** (Seção 10.4). O teste falha se um modelo do projeto não herdar de `LNLNModel` ou não tiver o `CHECK`.

```python
# apps/core/testes/lnln.py — LNLN: nunca na rota, e a mesma resposta para código alheio e inexistente (Seção 17.7)
import re

from django.apps import apps
from django.conf import settings
from django.urls import URLResolver, get_resolver, reverse
from django.urls.resolvers import RegexPattern

from apps.core.codigos import CodigoEmitido, LNLNModel, lnln, registro

from .segregacao import VOLATEIS

AMOSTRA = 'Q9N5S3F4V6F3Z3K5'


def _aceita_lnln(padrao) -> bool:
    if isinstance(padrao, RegexPattern):
        return padrao.regex.groups > 0                           # re_path com parâmetro: conferir à mão
    return any(re.fullmatch(c.regex, AMOSTRA) for c in padrao.converters.values())


def rotas_com_texto(resolver=None, ns='', herdou=False):
    """Rotas com parâmetro que aceitaria um LNLN (str, slug, path ou re_path). int e uuid não aceitam."""
    for p in (resolver or get_resolver()).url_patterns:
        aceita = herdou or _aceita_lnln(p.pattern)
        if isinstance(p, URLResolver):
            if p.namespace != 'admin':
                yield from rotas_com_texto(p, f'{ns}{p.namespace}:' if p.namespace else ns, aceita)
        elif aceita:
            yield f'{ns}{p.name or p.pattern}'


class LNLNMixin:
    """
    ENTRADAS_LNLN = {'app:rota': fabrica}; fabrica(self) devolve (objeto_alheio, cliente_do_dono).
    ROTAS_DE_TEXTO: rotas com parâmetro de texto que não é LNLN (slug, token), justificadas no Doc ② §6.6.
    """
    ENTRADAS_LNLN: dict = {}
    ROTAS_DE_TEXTO: frozenset = frozenset()

    def test_toda_entidade_com_id_tem_lnln(self):
        for m in apps.get_models():                              # não inclui as tabelas de ligação automáticas
            if m.__module__.startswith('apps.') and m is not CodigoEmitido:
                with self.subTest(modelo=m._meta.label):
                    self.assertTrue(issubclass(m, LNLNModel) and m.LNLN_CLASSE in registro().tipos)
                    self.assertTrue(any(c.name.endswith('_lnln') for c in m._meta.constraints), 'falta o CHECK')

    def test_nenhuma_rota_recebe_lnln(self):
        sobram = set(rotas_com_texto()) - set(self.ROTAS_DE_TEXTO)
        self.assertFalse(sobram, f'Rotas que aceitariam um LNLN: {sorted(sobram)}. Use <uuid:id>.')

    def test_toda_entrada_de_lnln_tem_teste(self):
        self.assertEqual(set(settings.LNLN_ENTRADAS), set(self.ENTRADAS_LNLN))

    def test_so_o_erro_de_digitacao_tem_resposta_propria(self):
        def com_erro(codigo):                                    # troca o último número: o verificador deixa de conferir
            return codigo[:-1] + ('1' if codigo[-1] != '1' else '2')

        for rota, fabrica in self.ENTRADAS_LNLN.items():
            objeto, cliente_dono = fabrica(self)
            certo, inexistente = objeto.codigo, registro().gerar(objeto.LNLN_CLASSE)
            respostas = {}
            with self.subTest(rota=rota):
                for caso, codigo in (('alheio', certo), ('inexistente', inexistente),
                                     ('alheio com erro', com_erro(certo)), ('inexistente com erro', com_erro(inexistente))):
                    r = self.cliente_a1.post(reverse(rota), {'codigo': codigo})
                    corpo = VOLATEIS.sub(b'', r.content).replace(codigo.encode(), b'').replace(lnln.formatar(codigo).encode(), b'')
                    respostas[caso] = (r.status_code, r.headers.get('Location'), corpo)
                self.assertEqual(respostas['alheio'], respostas['inexistente'], f'{rota}: revela que o código existe')
                self.assertEqual(respostas['alheio com erro'], respostas['inexistente com erro'], f'{rota}: o aviso revela que o código existe')
                self.assertEqual(respostas['alheio com erro'][0], 400, f'{rota}: falta o aviso de erro de digitação')
                do_dono = cliente_dono.post(reverse(rota), {'codigo': certo})
                self.assertNotEqual(do_dono.status_code, respostas['alheio'][0], 'o dono também foi recusado: rota quebrada?')
                self.assertEqual(self.cliente_a1.get(reverse(rota), {'codigo': certo}).status_code, 405)
```

A linha 19 usa o código **verdadeiro** de propósito: supõe que ele já vazou. A linha 20 prova outra coisa, que a busca por tentativa é contida. Uma não substitui a outra.

**Autorização declarada em toda rota (prevenção, além do teste):**

1. **Negar por padrão na autenticação:** `django.contrib.auth.middleware.LoginRequiredMiddleware` (Django ≥ 5.1) ativo, com subclasse do `core` cujo `handle_no_permission` aplica o destino do `401` (Seção 20.5). Rotas públicas são marcadas uma a uma com `@login_not_required` (login, recuperação de senha, landing, `/tema.css`, páginas de erro, relatório de CSP).
2. **Negar por padrão na autorização:** toda view **autenticada** declara a funcionalidade exigida (`@require_funcionalidade('codigo')` ou `RBACRequiredMixin`), ou se declara explicitamente "só autenticação" (`@somente_autenticado`, ex.: Meu Perfil). O decorator/mixin marca a view com um atributo (ex.: `view.autorizacao = 'modulo.acao'`).
3. **Teste sentinela de autorização:** percorre todas as rotas (como `rotas_com_uuid`, sem o filtro de UUID) e falha se alguma view não tiver a marca de autorização, nem a de pública. Uma rota nova sem regra de acesso não passa no teste.
4. **Teste da matriz (linha 17):** para cada funcionalidade da matriz e cada perfil sem ela, as rotas marcadas com a funcionalidade respondem `403`.
5. **Teste do efeito da matriz:** para cada funcionalidade, desligar bloqueia a requisição e religar libera. Falha se uma funcionalidade nova não tiver efeito em nenhuma rota.
6. **Teste do nível da matriz (Seção 17.6):** em nível de sistema, a alteração enviada pelo Administrador direto ao servidor responde `403` e nada muda. Em nível de tenant, a mudança no tenant A não altera nenhuma permissão no tenant B, e o Administrador não amplia as próprias.
7. **Teste do alcance (Seção 17.6):** para cada funcionalidade `geral` e cada perfil abaixo do Desenvolvedor, a gravação enviada **pelo próprio Desenvolvedor** é recusada, e um registro criado direto no banco não libera nada. Funcionalidade registrada sem alcance declarado falha o teste.

**Testes estruturais** (rodam uma vez, no `core`):

1. Todo modelo com campo de escopo usa o gerenciador escopado como `_default_manager` (introspecção com `django.apps.apps.get_models()`).
2. Sem tenant no contexto, o gerenciador escopado levanta erro (falha fechada).
3. Nenhum form ou serializer expõe campo de escopo ou de propriedade (`tenant`, `dono`, `criado_por`).
4. Toda chave de cache e de rate limit criada pelos helpers do `core` contém o prefixo de escopo.
5. Busca no código (RECOMENDADO, na revisão do PR): `objects.get(`, `.raw(`, `.extra(` e `cursor.execute(` em views ou services sem escopo explícito.

Tentativas repetidas de acesso a objeto alheio (muitas respostas `404` para o mesmo usuário em pouco tempo) PODEM gerar evento de segurança na auditoria (Seção 21.1), sem mudar a resposta. Nas entradas que recebem LNLN, o registro e o alerta são **obrigatórios** (Seção 19.4).

---

## 18. Criptografia e Integridade

### 18.1. Dados sensíveis em repouso: Fernet

Camada de serviço em `apps/core` com `cryptography.fernet`:

```python
# apps/core/crypto.py
from cryptography.fernet import Fernet, MultiFernet
from django.conf import settings

def _fernet() -> MultiFernet:
    # settings.FIELD_ENCRYPTION_KEYS = env.list('FIELD_ENCRYPTION_KEY')
    # A primeira chave cifra; todas decifram (rotação sem perda de dados).
    return MultiFernet([Fernet(k) for k in settings.FIELD_ENCRYPTION_KEYS])

def encrypt(texto: str) -> str:
    return _fernet().encrypt(texto.encode()).decode()

def decrypt(token: str) -> str:
    return _fernet().decrypt(token.encode()).decode()
```

Regras:

1. A chave vem **exclusivamente do `.env`** (`FIELD_ENCRYPTION_KEY`); gerar com `Fernet.generate_key()`; uma por ambiente; nunca no código, no banco ou em log.
2. Backup da chave **separado** do backup do banco. Perder a chave é perder os dados.
3. Cifrar: tokens OAuth e refresh tokens, segredos de integração, dados sensíveis (LGPD) conforme a classificação do Doc ② §8.6.
4. Campo cifrado não é pesquisável nem ordenável. Se precisar de busca por igualdade, usar índice cego (HMAC do valor) por decisão registrada em ADR (Seção 7.9).
5. Fernet **não** é para senhas: senhas usam Argon2id (Seção 16.1).

---

### 18.2. HMAC e tokens assinados

- Assinaturas com **HMAC-SHA256**; comparar com `hmac.compare_digest`.
- Tokens pontuais internos (link de download, confirmação): **preferir `django.core.signing`** (`signing.dumps(..., salt=...)`, `max_age`), sem dependência extra.
- **JWT** apenas quando houver API/interoperabilidade: assinado **HS256**, expiração curta (acesso: **15 min**), chave dedicada `JWT_SIGNING_KEY` (≥ 32 bytes aleatórios, distinta da `SECRET_KEY`). Validar `alg` explicitamente (rejeitar `none` e troca de algoritmo), `exp`, `iss`, `aud`. No navegador, só em cookie `HttpOnly`, nunca em `localStorage`. A biblioteca (PyJWT ou, com DRF, simplejwt) é justificada no plano.

**Sessão, token de acesso e refresh token.** Sistema web comum usa **sessão** (Seção 16.8) e não precisa de tokens. O token de acesso autoriza cada chamada da API; o refresh token serve só para obter outro token de acesso.

| Token emitido pelo sistema | Sem uso | Máximo |
| :--- | :-: | :-: |
| **Acesso** | — | **15 min** |
| **Refresh: gestão, com funcionários (padrão)** | 60 min | 8 h desde o login, igual à sessão |
| **Refresh: cliente, no próprio celular** (exceção registrada no Doc ② §10.2) | 7 dias | 30 dias desde o login |
| **Refresh: integração entre servidores** | 30 dias desde o último uso | sem prazo final, com **revogação imediata** e revisão periódica das integrações ativas |

Regras do refresh token:

1. **Rotativo:** cada uso emite um novo e invalida o anterior, numa única transação com trava (`select_for_update`). O novo **não** estende o prazo máximo do login.
2. **Reuso é sinal de roubo:** se um já usado reaparecer, revogar todos os daquele login, auditar e avisar o titular.
3. **Revogação:** logout, troca de senha, desativação da conta e mudança de `sessao_versao` revogam os refresh tokens. O token de acesso já emitido vale até vencer, no máximo 15 min; ação sensível confere também `sessao_versao`.
4. **Armazenamento no servidor:** só o hash. No aplicativo, o armazenamento seguro do aparelho (Keychain ou Keystore).
5. **Aplicativo de cliente:** pagar e trocar e-mail ou senha pedem a senha ou a 2FA de novo, mesmo com o acesso válido.

**Tokens recebidos de outro sistema** seguem o prazo **dele**: ler o `expires_in` da resposta, sem fixá-lo no código; guardar os dois cifrados com Fernet (Seção 18.1); renovar uma vez por conta, com trava; e gravar o novo refresh token na mesma transação.

Referência dos prazos: NIST SP 800-63B-4, que com dois fatores recomenda até 24 h no total e 1 h sem uso, e no nível básico até 30 dias. O prazo do aplicativo de cliente só combina com o nível básico; por isso é exceção.

---

### 18.3. Webhooks

1. Assinatura **obrigatória** em `X-Signature` (HMAC-SHA256 sobre o corpo **bruto**), com segredo por integração no `.env`.
2. Verificar **antes** de qualquer parse ou acesso a banco; falhou, abortar (`401`/`403`).
3. Validar carimbo de tempo (janela curta) e idempotência quando o provedor permitir (anti-replay).
4. `@csrf_exempt` somente aqui. Aplicar limite de corpo e rate limit. Logs sem payload sensível.

---

### 18.4. Gestão de chaves

`SECRET_KEY`, `FIELD_ENCRYPTION_KEY`, `HMAC_KEY`, `JWT_SIGNING_KEY`, chaves do provedor de e-mail e segredos de webhook são **distintos entre si** e nunca reutilizados para outra finalidade. Todos listados (sem valor) no `.env.example`. Conjunto-base de variáveis do ecossistema:

```env
SECRET_KEY=
DEBUG=False
ALLOWED_HOSTS=
CSRF_TRUSTED_ORIGINS=
ADMIN_URL=
SITE_DOMINIO=

# Criptografia (FIELD_ENCRYPTION_KEY é obrigatória: segredo da 2FA, Seção 16.5)
FIELD_ENCRYPTION_KEY=
HMAC_KEY=
JWT_SIGNING_KEY=

# LNLN (Seção 10.4): 64 dígitos hexadecimais, próprios do projeto
LNLN_CHAVE=
LNLN_BUSCA_MODO=bloquear

# Cache compartilhado (rate limit em produção, Seção 19.3)
REDIS_URL=redis://127.0.0.1:6379/1

# E-mail (Seção 16.9)
EMAIL_PROVEDOR=
DEFAULT_FROM_EMAIL=
ACCOUNTS_RECUPERACAO_EMAIL=True
# Provedor via django-anymail (ex.: ANYMAIL_BREVO_API_KEY=)
# SMTP, se EMAIL_PROVEDOR=smtp:
EMAIL_HOST=
EMAIL_PORT=
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
```

`HMAC_KEY` (≥ 32 bytes aleatórios) assina índices cegos e os hashes dos códigos de recuperação da 2FA, quando o projeto não usar o hasher do Django para eles.

`LNLN_CHAVE` participa só do sorteio dos códigos (Seção 10.4). **Não é segredo de segurança:** não assina, não cifra, não autentica e não vai para o KMS. Mesmo assim, é própria do projeto, fica fora do repositório e não repete nenhuma das outras. Trocá-la ou perdê-la não muda nenhum código já emitido.

**Onde ficam os segredos**

| Segredo | Desenvolvimento | Homologação e produção |
| :--- | :--- | :--- |
| Pepper das senhas (Seção 16.1) | `.env` local | **KMS** (recomendado); sem KMS, `.env` do servidor com justificativa |
| `SECRET_KEY`, senha do banco, chaves de cifragem, de e-mail e de APIs | `.env` local | **cofre de segredos**, lido uma vez, ao iniciar |

- **KMS e cofre são serviços diferentes.** O KMS faz a conta e não entrega a chave. O cofre entrega o segredo, que fica na memória do sistema. Se o sistema precisa do segredo em si, cofre; se só precisa de uma conta feita com ele, KMS.
- O cofre entrega os segredos como variáveis de ambiente do processo; o código continua a lê-los com `django-environ`. Se ele cair, o sistema em execução continua, mas não reinicia.
- Cada ambiente tem valores próprios. Segredo de produção nunca é usado fora dela.
- A credencial que abre o KMS ou o cofre tem só a permissão necessária. Se a hospedagem for do mesmo provedor, usar a identidade do servidor, sem arquivo de credencial. Ativar o registro de acessos.
- Provedor: escolha do projeto (Doc ② §9.2), de preferência o da hospedagem. Conferir se o KMS faz HMAC-SHA256: Google Cloud e AWS fazem; o da Oracle, em 12/2026, não.
- **Banco:** sem acesso pela internet, conexão com TLS, usuário do Django sem poderes de administrador e cópias de segurança cifradas, com a chave guardada em outro lugar.

**Troca periódica** (não altera as senhas das pessoas; a do pepper está na Seção 16.1)

| Segredo | Como trocar | Sessões abertas |
| :--- | :--- | :--- |
| `SECRET_KEY`, rotina | A nova em `SECRET_KEY` e a antiga em `SECRET_KEY_FALLBACKS`; retirar a antiga depois do tempo máximo de login | Continuam |
| `SECRET_KEY`, vazada | Trocar **sem** manter a antiga | Encerradas, de propósito: a pessoa entra com a mesma senha |
| Senha do banco, e-mail e APIs | Criar a nova, publicar e só então desligar a antiga | Continuam |
| Chaves de cifragem (Fernet) | A nova em primeiro lugar, cifrar tudo de novo por comando e retirar a antiga | Continuam |

---

## 19. Rate Limiting na Aplicação

### 19.1. O que é e por que na aplicação

Rate limiting restringe quantas requisições uma **chave** (IP, usuário, token, e-mail, endpoint) pode fazer numa **janela de tempo**. Ao exceder, a resposta é `429 Too Many Requests` com `Retry-After`.

Ele **não pode ser delegado só à borda** (proxy/WAF/CDN). A borda enxerga IP e volume; a aplicação conhece **identidade, rota e resultado de negócio** (tentativas de login por usuário, reset por e-mail, downloads por usuário). A borda complementa; não substitui.

---

### 19.2. Como aplicar na aplicação

**Biblioteca-padrão do ecossistema: `django-ratelimit`** (dependência **Sempre**, Seção 22.2). Ela conta requisições no `cache` do Django com incremento atômico e serve para os dois usos:

1. **Decorator por view** (`@ratelimit`) para limitar volume em rotas sensíveis (recuperação de senha, cadastro, páginas públicas, downloads, webhooks).
2. **Lockout por falhas** (login, 2FA, senha atual na troca): helper `apps/core/ratelimit.py` sobre `django_ratelimit.core.get_usage`, que conta **só as falhas** com chave composta e zera a contagem no acerto. Cobre também o **Django Admin**.
3. **Throttling** de API: throttles do DRF, se usado, ou o mesmo helper.

| Módulo do `core` | Trata de |
| :--- | :--- |
| `ratelimit.py` | **quantas vezes**: login, 2FA, senha, rotas públicas |
| `rede.py` | **quem é o cliente**: IP verdadeiro e faixa de rede (Seção 19.3) |
| `limites.py` | **qual tamanho**: texto, JSON e arquivos (Seção 15.4) |

Um só arquivo de rate limit por projeto. Limite de negócio (ex.: quantidade por canal de venda) fica na app a que pertence.

`django-axes` (lockout) e implementação própria sobre o `cache` são alternativas aceitas **por plano** (Seção 7.7), desde que cumpram a Seção 19.3.

Settings do baseline:

```python
# settings.py — rate limit (Seção 19)
INSTALLED_APPS += ['django_ratelimit']
CACHES = {'default': env.cache('REDIS_URL', default='locmemcache://')}   # Redis no ambiente local e em produção
IS_TESTING = 'test' in sys.argv or 'pytest' in sys.modules               # no topo do arquivo: import sys
if IS_TESTING:                         # os testes não dependem do Redis nem apagam os contadores reais
    CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
RATELIMIT_ENABLE = env.bool('RATELIMIT_ENABLE', default=True)
RATELIMIT_USE_CACHE = 'default'
RATELIMIT_FAIL_OPEN = False            # cache fora do ar bloqueia, em vez de liberar (falhar fechado)
RATELIMIT_VIEW = 'apps.core.views.limite_excedido'    # resposta 429 própria, com Retry-After
MIDDLEWARE += ['django_ratelimit.middleware.RatelimitMiddleware']   # sem ele, block=True vira 403
RATELIMIT_IP_META_KEY = 'apps.core.rede.ip_cliente'   # nunca 'HTTP_X_FORWARDED_FOR': seria lido sem conferir o proxy
PROXIES_CONFIAVEIS = env.list('PROXIES_CONFIAVEIS', default=[])      # endereços ou faixas exatas da borda; 'unix' = socket local
CONEXAO_DIRETA = env.bool('CONEXAO_DIRETA', default=False)           # True só se não houver proxy na frente

SILENCED_SYSTEM_CHECKS = []
if CACHES['default']['BACKEND'] == 'django.core.cache.backends.redis.RedisCache':
    SILENCED_SYSTEM_CHECKS += ['django_ratelimit.W001']   # Redis nativo do Django: compartilhado e atômico
if (DEBUG or IS_TESTING) and CACHES['default']['BACKEND'].endswith('LocMemCache'):
    SILENCED_SYSTEM_CHECKS += ['django_ratelimit.E003', 'django_ratelimit.W001']   # só em testes e no local sem Redis
```

Volume por view:

```python
from django_ratelimit.decorators import ratelimit

@ratelimit(key='ip', rate='20/h', method='POST', block=True)     # excedeu → RATELIMIT_VIEW (429)
def recuperar_senha(request):
    ...
```

Lockout por falhas (contrato do helper `apps/core/ratelimit.py`):

| Função | Faz |
| :--- | :--- |
| `consumir(request, escopo, identificador, limite, janela)` | Conta uma requisição; devolve `(permitido, segundos_restantes)` |
| `registrar_falha(request, escopo, identificador, maximo, janela)` | Conta uma falha; devolve `True` quando a conta acaba de ser bloqueada |
| `bloqueio_restante(request, escopo, identificador, maximo, janela)` | Segundos de bloqueio que faltam (0 = liberado), sem contar tentativa |
| `limpar_falhas(escopo, identificador)` | Zera a contagem (acerto, senha redefinida no Modo B) |
| `alertar(request, escopo)` | Registra o evento e avisa os responsáveis: **um** alerta por chave e período |
| `resposta_429(request, segundos)` | Página/JSON neutros com `Retry-After` |

O grupo da chave leva o escopo do tenant, e o identificador (e-mail, IP) entra só como hash: nenhum dado pessoal fica legível no cache.

**Modos.** Escopo novo em **rota de trabalho** PODE começar em `observar` (registra e não bloqueia) até ser calibrado, e depois passa a `bloquear`. Conta, senha, 2FA, dinheiro, envio de arquivo e processamento pesado bloqueiam desde o início.

---

### 19.3. Requisitos técnicos

- **Cache compartilhado** com incremento atômico (ex.: Redis ou Memcached): **obrigatório** em produção e o padrão também no ambiente local, para que os dois se comportem igual. `LocMemCache` é por processo: aceitável só em testes e, sem Redis, no local com `DEBUG=True`. Com `DEBUG=False`, o `check` do `django-ratelimit` acusa `E003` para `LocMemCache`, e **esse erro não é silenciado**.
- **Falhar fechado:** `RATELIMIT_FAIL_OPEN = False`. Com o cache fora do ar, conta, senha, 2FA e dinheiro **recusam**, com espera curta. Rota de trabalho limitada pelo helper **libera** e registra no log. O helper trata a exceção do Redis, que a biblioteca não captura e viraria erro 500.
- Ferramentas de limpeza de cache **não** podem zerar os contadores de rate limit (isso liberaria quem está bloqueado): limpar por prefixo ou usar um alias de cache dedicado.
- **IP real: uma só função**, `apps.core.rede.ip_cliente`, usada pelo rate limit, pela auditoria, pelo captcha e pelos pagamentos. O primeiro endereço de `X-Forwarded-For` pode ser inventado por quem faz a requisição.
  - Conexão que não vem de proxy declarado: vale `REMOTE_ADDR`, e os cabeçalhos são ignorados.
  - Conexão que vem: ler a lista da direita para a esquerda e usar o primeiro endereço que não seja proxy.
  - `CF-Connecting-IP` e `X-Real-IP` seguem a mesma regra: só valem vindos do proxy.
  - `PROXIES_CONFIAVEIS` traz endereços exatos ou as faixas oficiais da borda, nunca uma faixa larga como `10.0.0.0/8`. Sem declaração, o check `core.W010` avisa no `check --deploy`: atrás de um proxy, todos os visitantes teriam o mesmo IP.
- **Borda:** o limite da aplicação não substitui o do proxy ou da CDN, que absorve volume. O servidor de origem aceita conexões só da borda.
- **A conta vem antes do IP.** Uma empresa inteira, ou muitos celulares, podem sair pelo mesmo endereço. O login usa chave **composta** (conta + rede), conta **só as falhas** e deixa a rede sozinha com teto alto (Seção 19.4). "Rede" é a faixa do IP: `/24` no IPv4 e `/64` no IPv6.
- Com tenancy diferente de `single`, a chave do rate limit inclui o escopo do tenant: um tenant não consome a cota de outro.
- Mensagens de bloqueio genéricas; bloqueios registrados em log, sem dados sensíveis.

```python
# apps/core/rede.py — IP do cliente: a única leitura do projeto (Seção 19.3)
import ipaddress
import logging

from django.conf import settings
from django.core.checks import Tags, Warning, register

logger = logging.getLogger(__name__)
SEM_IP = '0.0.0.0'


def _endereco(texto):
    """Aceita IPv4, IPv6, porta e IPv4 escrito como IPv6 (::ffff:198.51.100.7). Inválido: None."""
    texto = (texto or '').strip()
    if texto.startswith('['):                       # [2001:db8::1]:443
        texto = texto[1:].split(']')[0]
    elif texto.count(':') == 1:                     # 198.51.100.7:50001
        texto = texto.split(':')[0]
    try:
        ip = ipaddress.ip_address(texto)
    except ValueError:
        return None
    return getattr(ip, 'ipv4_mapped', None) or ip


def _proxy(ip) -> bool:
    return any(ip in ipaddress.ip_network(p) for p in settings.PROXIES_CONFIAVEIS if p != 'unix')


def ip_cliente(request) -> str:
    bruto = request.META.get('REMOTE_ADDR', '')
    remoto = _endereco(bruto)
    pelo_proxy = _proxy(remoto) if remoto else (not bruto and 'unix' in settings.PROXIES_CONFIAVEIS)
    if pelo_proxy:                                  # só aqui o cabeçalho é lido, da direita para a esquerda
        for item in reversed(request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')):
            ip = _endereco(item)
            if ip is None:                          # daqui para a esquerda, nada é confiável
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
```

---

### 19.4. Escopos mínimos e valores iniciais

Valores de partida, parametrizados por `.env`/settings. Os finais ficam no Doc ② §10.

| Escopo | Chave | Limite inicial sugerido |
| :--- | :--- | :--- |
| Login (inclui Admin): conta + rede | conta + rede | 5 falhas em 5 min; 10 em 15 min → bloqueia |
| Login: conta sozinha | conta | 20 falhas por hora → **só alerta**: bloquear deixaria um estranho trancar o dono |
| Login: rede sozinha | rede | 100 falhas em 15 min → bloqueia (só contra volume) |
| Verificação da 2FA (código ou código de recuperação) | usuário | 5 códigos errados → bloqueio de 15 min |
| Trocar o dispositivo da 2FA | usuário | 5 tentativas erradas → bloqueio de 15 min |
| Troca de senha (senha atual errada) | usuário | 10 por hora |
| Recuperação de senha (Modo A) | IP; e-mail (hash) | 20/hora por IP (`429`), porque uma empresa inteira pode sair pelo mesmo IP; 3/hora por e-mail (resposta neutra, sem envio) |
| Retomada da sessão bloqueada por inatividade | usuário | 5 senhas erradas em 15 min → encerra a sessão |
| Redefinição por usuário com privilégio (Modo B) e revogação de 2FA | operador | 10 por hora |
| Cadastro / convite | e-mail ou código + rede; rede | 5/hora; 50/hora por rede |
| Rota pública com código próprio (cotação, convite, pedido) | código + rede; rede | 20/hora; 200/hora por rede |
| **Busca por LNLN:** código inválido | usuário | 20 por minuto |
| **Busca por LNLN:** válido, mas não encontrado (inexistente **ou** sem permissão, no mesmo contador) | usuário | 5 por minuto |
| **Busca por LNLN:** todas as falhas | rede | 100 em 15 min (só contra volume) |
| **Busca por LNLN:** existente, sem permissão | usuário | 3 em 10 min → **só alerta** |
| **Busca por LNLN:** total do sistema | todos | `LNLN_ALERTA_TOTAL` por minuto → **só alerta**; calibrar em 10 vezes a média normal |
| Callback OAuth | IP | 20/min |
| Webhook | origem | 60/min |
| Envio de arquivo (upload) | usuário; IP | 10/min e 60/hora por usuário; anônimo só onde o produto liberar, 5/hora por IP |
| Processamento pesado (descompactar, importar planilha/CSV/XML, gerar PDF/relatório, processar imagem) | usuário | 5/min e 30/hora; uma execução por vez por usuário quando o processamento for assíncrono |
| Download de documento sensível | usuário | 30/min |
| API autenticada | usuário/token | 60/min |
| Páginas públicas e API anônima | rede | 120/min |

São pontos de partida, **não medidos** em sistema real: calibrar com o uso de cada produto.

**Limite conhecido:** ataque ao login dividido entre muitas redes só gera alerta. Captcha por suspeita e 2FA cobrem essa parte.

```python
# apps/core/ratelimit.py — camadas do login (Seção 19.4); contam só as falhas
from .rede import rede_cliente

CAMADAS_LOGIN = (      # nome, partes da chave, máximo, janela em segundos, bloqueia?
    ('conta_rede_5min', ('conta', 'rede'), 5, 5 * 60, True),
    ('conta_rede_15min', ('conta', 'rede'), 10, 15 * 60, True),
    ('conta_1h', ('conta',), 20, 60 * 60, False),        # só alerta: bloquear deixaria um estranho trancar o dono
    ('rede_15min', ('rede',), 100, 15 * 60, True),       # teto alto: só contra volume
)


def _chave(request, conta, partes):
    valores = {'conta': conta.strip().lower(), 'rede': rede_cliente(request)}
    return '|'.join(valores[p] for p in partes)


def login_bloqueado(request, conta) -> int:
    """Segundos de espera (0 = liberado). Chamar antes de conferir a senha; não conta tentativa."""
    return max(bloqueio_restante(request, f'login_{nome}', _chave(request, conta, partes), maximo, janela)
               for nome, partes, maximo, janela, bloqueia in CAMADAS_LOGIN if bloqueia)


def login_falhou(request, conta):
    for nome, partes, maximo, janela, bloqueia in CAMADAS_LOGIN:
        if registrar_falha(request, f'login_{nome}', _chave(request, conta, partes), maximo, janela):
            alertar(request, f'login_{nome}')            # um alerta por chave e período


def login_acertou(request, conta):
    for nome, partes, *_ in CAMADAS_LOGIN:
        if partes == ('conta', 'rede'):
            limpar_falhas(f'login_{nome}', _chave(request, conta, partes))
```

**Busca por LNLN** (Seção 10.4)

- **São duas respostas, e só duas,** dadas pelo servidor:

  | Situação | Status | Mensagem |
  | :--- | :-: | :--- |
  | **Inválido:** a forma ou o verificador não confere | `400` | "Confira o código digitado." |
  | **Inexistente ou sem permissão** | `404` | "Não encontrado.", **igual nos dois casos** |

- **O aviso de digitação não revela nada:** a conferência usa só o código digitado e um cálculo público, sem a chave e **sem consultar o banco**. Quem ataca já consegue fazê-la sozinho. Ele NÃO DEVE dizer se existe código parecido, sugerir a correção nem informar a classe ou o tipo.
- **Base:** seção 10.5 do `lnln/lnln.md`, ajustada nesta cópia em 27/12/2026.
- **O aviso não dispensa o limite:** código inválido continua contando (20 por minuto por usuário e no total da rede).
- **Inexistente e sem permissão bloqueiam pelo mesmo contador.** Com limites diferentes, o momento do bloqueio diria quais códigos existem. A distinção fica só no alerta e no registro interno.
- **O alerta pelo total é obrigatório:** o limite por pessoa, sozinho, não contém um ataque dividido entre muitas contas ou redes.
- **Calibração:** começar com `LNLN_BUSCA_MODO=observar`, que registra e alerta sem bloquear, e passar a `bloquear` antes de abrir o sistema ao público.
- **Sem login,** pedir um segundo dado junto do código (ex.: e-mail do pedido) e usar os limites da linha "Rota pública com código próprio". `buscar_codigo()` supõe pessoa autenticada.
- Quem já tem o código verdadeiro acerta na primeira tentativa, e nenhum limite percebe. Só a autorização barra.

```python
# apps/core/busca_codigo.py — busca por LNLN: dono, limite e registro (Seção 19.4)
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from apps.audit.models import somar_evento

from .codigos import registro
from .ratelimit import alertar, bloqueio_restante, registrar_falha
from .rede import rede_cliente

LIMITES_CODIGO = (     # nome, eventos que contam, parte da chave, máximo, janela em segundos, bloqueia?
    ('codigo_invalido', ('INVALIDO',), 'usuario', 20, 60, True),
    ('codigo_nao_encontrado', ('INEXISTENTE', 'SEM_PERMISSAO'), 'usuario', 5, 60, True),   # juntos, de propósito
    ('codigo_rede', ('INVALIDO', 'INEXISTENTE', 'SEM_PERMISSAO'), 'rede', 100, 15 * 60, True),
    ('codigo_sem_permissao', ('SEM_PERMISSAO',), 'usuario', 3, 10 * 60, False),            # só alerta
    ('codigo_total', ('INEXISTENTE', 'SEM_PERMISSAO'), 'sistema', settings.LNLN_ALERTA_TOTAL, 60, False),
)


class CodigoInvalido(Exception):
    """Erro de digitação: a view responde 400 com "Confira o código digitado.". Não diz nada sobre o banco."""


class MuitasTentativas(Exception):
    """A view responde com resposta_429(request, erro.segundos)."""

    def __init__(self, segundos: int):
        self.segundos = segundos
        super().__init__(segundos)


def buscar_codigo(request, escopo, digitado: str):
    """
    Objeto do código digitado ou None. `escopo` é o queryset JÁ filtrado por quem pede (Seção 17.3).
    Inexistente e sem permissão devolvem o mesmo None; só o registro interno os distingue.
    Código com erro de digitação levanta CodigoInvalido, sem consultar a tabela.
    """
    rota = request.resolver_match.view_name
    if rota not in settings.LNLN_ENTRADAS:
        raise ImproperlyConfigured(f'{rota} recebe LNLN e não está em LNLN_ENTRADAS (Seção 17.7).')
    chaves = {'usuario': str(request.user.pk), 'rede': rede_cliente(request), 'sistema': 'todos'}
    if settings.LNLN_BUSCA_MODO != 'observar':
        espera = max(bloqueio_restante(request, nome, chaves[parte], maximo, janela)
                     for nome, _, parte, maximo, janela, bloqueia in LIMITES_CODIGO if bloqueia)
        if espera:
            raise MuitasTentativas(espera)

    r = registro().validar(digitado[:64], escopo.model.LNLN_CLASSE)
    if not r:
        evento = 'INVALIDO'                                      # não consulta o banco
    else:
        objeto = escopo.filter(codigo=r.canonico).first()
        if objeto:
            return objeto
        # Segunda consulta, sem escopo: só para o registro interno. O resultado NÃO sai desta função.
        existe = escopo.model._base_manager.filter(codigo=r.canonico).exists()
        evento = 'SEM_PERMISSAO' if existe else 'INEXISTENTE'

    somar_evento(evento, chaves['usuario'], chaves['rede'], rota)
    for nome, eventos, parte, maximo, janela, _ in LIMITES_CODIGO:
        if evento in eventos and registrar_falha(request, nome, chaves[parte], maximo, janela):
            alertar(request, nome)                               # um alerta por chave e período
    if evento == 'INVALIDO':
        raise CodigoInvalido
    return None
```

```python
@require_POST                                                    # o código vai no corpo, nunca na URL
@require_funcionalidade('loja.pedido_ver')
def buscar_pedido(request):
    try:
        pedido = buscar_codigo(request, Pedido.objects.filter(dono=request.user), request.POST.get('codigo', ''))
    except MuitasTentativas as erro:
        return resposta_429(request, erro.segundos)
    except CodigoInvalido:                                       # volta à tela da busca, com o aviso no campo
        return render(request, 'loja/buscar.html', {'erro': 'Confira o código digitado.'}, status=400)
    if pedido is None:
        return render(request, 'loja/codigo_nao_encontrado.html', status=404)     # inexistente ou sem permissão: a mesma
    return redirect('loja:pedido', id=pedido.id)                 # segue pelo UUID
```

---

## 20. Erros, `DEBUG=False` e Páginas de Erro

### 20.1. `DEBUG`

`DEBUG=False` em qualquer ambiente exposto. Com `DEBUG=True`, o Django mostra a página técnica de 404 **listando todas as rotas** e tracebacks com configurações: isso é **proibido fora do ambiente local**, e a trava da Seção 4.5 impede a inicialização.

Com `DEBUG=False`, os arquivos estáticos precisam ter sido gerados (`python manage.py collectstatic --noinput`). Com armazenamento por manifesto, sem isso toda página responde `500`.

---

### 20.2. Kit de erros: criado no início do projeto

As páginas de erro **não são acabamento**: fazem parte da fundação (marco M1) e ficam prontas **antes da primeira funcionalidade de domínio**, porque toda regra de autenticação (401) e de autorização (403/404) depende delas desde o primeiro dia.

| Código | Quando (Seção 17.2) | Template | Origem no Django |
| :-: | :--- | :--- | :--- |
| `400` | Requisição malformada | `templates/400.html` | `handler400` |
| `401` | **Autenticação** ausente, incompleta ou expirada | `templates/401.html` (se o destino for página) | Não existe `handler401`: subclasse do `LoginRequiredMiddleware` e mixins do `core` chamam `responder_erro(request, 401)` |
| `403` | **Autorização** de função negada (falta a funcionalidade) | `templates/403.html` | `handler403` (`PermissionDenied`) |
| `403` (CSRF) | Token CSRF ausente ou inválido | `templates/403_csrf.html` ("a página expirou; recarregue") | `CSRF_FAILURE_VIEW` |
| `404` | Inexistente **ou** fora do escopo (autorização de objeto) | `templates/404.html` (variantes pública e autenticada) | `handler404` (`Http404`) |
| `429` | Limite de requisições | `templates/429.html` (com `Retry-After`) | `RATELIMIT_VIEW` e helper `resposta_429` (Seção 19.2) |
| `500` | Erro interno | `templates/500.html`, **autossuficiente** (sem context processors, sem banco, só `base.css`) | `handler500` (`django.views.defaults.server_error`) |

Regras comuns: status HTTP correto (nunca `200` com texto de erro), `Cache-Control: no-store`, nenhum dado do recurso pedido, compatível com a CSP, no tema ativo (exceto a 500) e com o tom do Doc ② §4.8. Com exceção da 500, as páginas herdam do `base.html`.

---

### 20.3. 404 personalizada

Construir **uma ou mais** páginas 404 (ex.: variante pública e autenticada):

- mesma página para recurso inexistente e recurso não autorizado (Seção 17.2);
- sem listagem de rotas, sem stack trace;
- pode ser "inteligente" (busca, atalhos para áreas permitidas ao perfil), **sem expor rotas não autorizadas**;
- tom e identidade conforme o Doc ② §4.8.

---

### 20.4. Logs de erro

Detalhes de erro vão para o `logging` do servidor, **nunca para a resposta**.

---

### 20.5. Destino de cada erro (configuração)

Para onde cada erro leva o usuário é **configuração**, declarada no Doc ② §4.8 e lida de `settings.ERROS_DESTINO`. Há duas ações possíveis, sempre para uma **rota interna nomeada**:

| Ação | Efeito |
| :--- | :--- |
| `pagina:<rota>` | Mostra a página do erro com o status certo; o botão principal ("Voltar ao início", "Entrar") leva à `<rota>` |
| `redirecionar:<rota>` | Responde `302` para a `<rota>`; no `401` acrescenta `?next=` validado. O código original vai para o log |

```python
# settings.py — destino de cada erro (valores do projeto: Doc ② §4.8)
ERROS_DESTINO = {
    'anonimo': {
        401: 'redirecionar:accounts:login',   # Autenticação: vai ao login e volta ao destino depois
        403: 'pagina:site:inicio',
        404: 'pagina:site:inicio',            # página 404 pública; botão leva a "/"
    },
    'autenticado': {
        403: 'pagina:site:home',              # Autorização de função: página 403; botão leva à home do perfil
        404: 'pagina:site:home',              # página 404 autenticada, com atalhos permitidos pelo RBAC
    },
}
```

Regras:

1. **Só rotas internas nomeadas**, nunca URL livre (evita *open redirect*). Um *system check* do `core` (`core.E001`) faz `reverse()` de cada destino na inicialização e falha se algum não existir ou se a ação não for `pagina`/`redirecionar`.
2. **O destino depende só do código do erro e do público** (anônimo ou autenticado), **nunca do objeto pedido**. Assim o `404` de objeto alheio continua indistinguível do `404` de objeto inexistente (Seção 17.2).
3. **API** (`/api/` ou `Accept: application/json`): sempre JSON com o status (`{"erro": "nao_autenticado"}`), nunca redirecionamento nem página. O `401` leva `WWW-Authenticate` com o esquema da API (ex.: `Bearer`).
4. **Página 401** (quando o destino for `pagina:`): status `401` com `WWW-Authenticate` de esquema não interativo (ex.: `Session`), para o navegador não abrir a janela de senha; o botão "Entrar" leva ao login com `next`.
5. **403 e 404 como página** são o padrão RECOMENDADO: o status fica visível para monitoramento e para o usuário. Redirecionar `403`/`404` é permitido, mas o código original vai para o log.
6. **Etapas da conta não são erro:** 2FA pendente, troca obrigatória de senha e sessão expirada seguem a Seção 16.2/16.8 (redirecionamento para a etapa ou `401` na API).
7. **Editável como dado** (PODE): o produto pode mover `ERROS_DESTINO` para um modelo com escopo na app `site` (Seção 10.6), editado por quem tem `site.paginas_erro` (Seção 17.5), com escolha **restrita a uma lista fechada de rotas** e alteração auditada. Sem configuração válida, vale o padrão acima.

Implementação de referência:

```python
# apps/core/erros.py — páginas e destinos de erro (Seções 17.2 e 20.5)
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.middleware import LoginRequiredMiddleware
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.cache import add_never_cache_headers

CODIGOS_API = {400: 'requisicao_invalida', 401: 'nao_autenticado', 403: 'sem_permissao',
               404: 'nao_encontrado', 429: 'limite_excedido'}
PADRAO = 'pagina:site:inicio'


def _api(request) -> bool:
    return request.path.startswith('/api/') or 'application/json' in request.headers.get('Accept', '')


def responder_erro(request, status: int):
    if _api(request):
        resposta = JsonResponse({'erro': CODIGOS_API[status]}, status=status)
    else:
        usuario = getattr(request, 'user', None)
        publico = 'autenticado' if usuario is not None and usuario.is_authenticated else 'anonimo'
        acao, rota = settings.ERROS_DESTINO.get(publico, {}).get(status, PADRAO).split(':', 1)
        if acao == 'redirecionar':
            destino = reverse(rota)
            if status == 401:
                destino += '?' + urlencode({'next': request.get_full_path()})
            return redirect(destino)
        resposta = render(request, f'{status}.html', {'acao_url': reverse(rota)}, status=status)
    if status == 401:
        resposta['WWW-Authenticate'] = 'Bearer' if _api(request) else 'Session'
    add_never_cache_headers(resposta)
    return resposta


def erro_400(request, exception=None):
    return responder_erro(request, 400)


def erro_403(request, exception=None):
    return responder_erro(request, 403)


def erro_404(request, exception=None):
    return responder_erro(request, 404)


class LoginObrigatorioMiddleware(LoginRequiredMiddleware):
    """Nega por padrão (Django >= 5.1): rota sem @login_not_required exige autenticação; o 401 segue o destino."""

    def handle_no_permission(self, request, view_func):
        return responder_erro(request, 401)
```

```python
# <pacote_de_config>/urls.py
handler400 = 'apps.core.erros.erro_400'
handler403 = 'apps.core.erros.erro_403'
handler404 = 'apps.core.erros.erro_404'
handler500 = 'django.views.defaults.server_error'      # renderiza 500.html sem contexto
# settings.py: CSRF_FAILURE_VIEW = 'apps.core.erros.falha_csrf'; RATELIMIT_VIEW usa responder_erro(request, 429)
# MIDDLEWARE: 'apps.core.erros.LoginObrigatorioMiddleware' logo depois do AuthenticationMiddleware
```

---

## 21. Auditoria, Logs e Dados Pessoais

### 21.1. Eventos auditáveis mínimos

Login (sucesso e falha), bloqueios e alertas de rate limit, troca de segredo ou de versão do pepper (sem os valores), alteração de perfil ou de matriz, alteração do **tema** e da **visibilidade das páginas públicas**, ações destrutivas, aprovações/recusas com justificativa, **acesso a documentos sensíveis**, uso de endpoints administrativos e operações **entre tenants**.

**Eventos de conta** (Seção 16), sempre **sem** senha, código, segredo ou token: pedido e conclusão de recuperação por e-mail (o pedido é registrado sem revelar se a conta existe); **senha temporária gerada** (operador, alvo, validade); troca de senha (obrigatória ou voluntária); 2FA cadastrada, verificada com falha, bloqueada, desativada, revogada por operador e uso de código de recuperação; sessões encerradas por versão; alteração da política de acesso (tempo de login e inatividade); alteração dos destinos de erro, quando editáveis.

**Eventos de busca por LNLN** (Seção 19.4): código inválido, **válido mas inexistente** e **existente sem permissão**, com hora, usuário, rede e rota.

- Somar em contadores por hora, e não gravar uma linha por tentativa: um ataque encheria o banco. É a única exceção ao registro só de acréscimo, abaixo.
- **Nunca gravar o código digitado,** nem no contador nem no log.
- Falha ao registrar não derruba a página.
- Usuário e rede são dados pessoais (LGPD): apagar depois do prazo definido no Doc ② §10.1.

```python
# apps/audit/models.py — eventos de busca por código, somados por hora (Seção 21.1)
import logging

from django.db import models, transaction
from django.db.models import F
from django.utils import timezone

from apps.core.codigos import LNLNModel

logger = logging.getLogger(__name__)


class EventoCodigo(LNLNModel):
    """Uma linha por evento, usuário, rede, rota e hora. Nunca guarda o código digitado."""
    LNLN_CLASSE = 'evento_codigo'
    hora = models.DateTimeField()
    evento = models.CharField(max_length=20)                     # INVALIDO, INEXISTENTE ou SEM_PERMISSAO
    usuario = models.CharField(max_length=36)
    rede = models.CharField(max_length=43)
    rota = models.CharField(max_length=100)
    total = models.PositiveIntegerField(default=0)

    class Meta(LNLNModel.Meta):
        constraints = [*LNLNModel.Meta.constraints,
                       models.UniqueConstraint(fields=['hora', 'evento', 'usuario', 'rede', 'rota'], name='evento_codigo_unico')]


def somar_evento(evento: str, usuario: str, rede: str, rota: str) -> None:
    hora = timezone.now().replace(minute=0, second=0, microsecond=0)
    try:
        with transaction.atomic():
            linha, _ = EventoCodigo.objects.get_or_create(hora=hora, evento=evento, usuario=usuario, rede=rede, rota=rota[:100])
            EventoCodigo.objects.filter(pk=linha.pk).update(total=F('total') + 1)
    except Exception:                                            # falha ao registrar não derruba a página
        logger.exception('Não foi possível registrar o evento de busca por código')
```

Registro **somente de acréscimo** (imutável): quem, quando, o quê, origem (IP, por `apps.core.rede.ip_cliente`), objeto (UUID), **escopo (tenant)** e, quando pertinente, antes/depois.

---

### 21.2. Logs sem segredos

Nunca registrar senhas, tokens, chaves, corpo sensível de webhook ou dados clínicos/pessoais. Mascarar quando necessário.

---

### 21.3. Dados pessoais (LGPD)

- Minimização: coletar o necessário.
- Classificar campos (comum/sensível) no Doc ② §8.6; cifrar os sensíveis em repouso (Seção 18.1).
- Acesso por necessidade, via RBAC. Base legal e retenção são definidas pelo produto; validar com o responsável jurídico.

---

# PARTE D — DOMÍNIO: QUALIDADE, ENTREGA E GOVERNANÇA

---

## 22. Testes e Dependências Globais

### 22.1. Testes mínimos de segurança (todo projeto)

| # | Teste |
| :-: | :--- |
| 1 | **Segregação IDOR/BOLA (bateria da Seção 17.7):** teste sentinela (toda rota com UUID está no catálogo) e `404` indistinguível com objeto alheio inalterado, entre usuários e, em multi-tenant, entre tenants; linhas 1 a 20 da cobertura. |
| 2 | **Autenticação ≠ autorização:** sem autenticação → `401` (web: destino configurado), com resposta igual para UUID próprio, alheio e inexistente; sem a funcionalidade → `403`, também igual para os três (ordem da Seção 17.2). |
| 3 | **RBAC:** cada perfil × funcionalidades críticas; negar por padrão; **escalada vertical (BFLA)** gerada a partir da matriz; **sentinela de autorização** (toda view tem funcionalidade declarada ou é marcada como pública). |
| 4 | **Matriz:** elevação acima do próprio nível e autoedição de permissões são barradas; desligar bloqueia e religar libera; a alteração respeita o **nível da matriz** (de sistema, só o Desenvolvedor; de tenant, sem efeito nos outros); funcionalidade **geral** não é concedida a nenhum outro perfil, nem pelo Desenvolvedor (Seções 17.6 e 17.7). |
| 5 | **Páginas e destinos de erro** com `DEBUG=False`: 400, 401, 403, 404, 429 e 500 com o status certo e o destino de `ERROS_DESTINO`; API em JSON; 404 sem listar rotas; `no-store`; *system check* recusa destino inválido. |
| 6 | **Cabeçalhos (Anexo ①-A §7):** obrigatórios presentes (incluindo `Permissions-Policy` e `Cross-Origin-Resource-Policy`), obsoletos ausentes, CSP sem `'unsafe-*'` e com **nonce novo a cada resposta** igual ao do HTML, `frame-ancestors 'none'`, HSTS com configuração de produção, sem CORS por padrão. |
| 7 | **Cookies:** em login, 2FA, troca/recuperação de senha, logout e toda rota que grava cookie, cada `Set-Cookie` tem `HttpOnly`, `SameSite` e, em produção, `Secure`; nenhum token fora de cookie `HttpOnly` (Seção 13.1). |
| 8 | GET não altera estado (`405` em rotas de alteração). |
| 9 | **Rate limit** devolve `429` (limpar o cache entre testes). |
| 10 | **Limites de entrada:** corpo/arquivo acima do limite é rejeitado. |
| 11 | **Webhook** com assinatura inválida aborta antes de tocar o banco. |
| 12 | `check --deploy` sem avisos injustificados. |
| 13 | **Tema:** Destaque do T10 abaixo de 4,5:1 é trocado pelo mais próximo que passa; nenhum tema é gravado com contraste reprovado; valor fora de `#RRGGBB` ou opção fora da lista fechada é rejeitado (sem injeção de CSS). Os 10 modelos e as 20 paletas passam na Seção 11.7 nos 6 tons, inclusive os derivados. No T10, cores extremas (branco, preto, amarelo) também passam, e a prévia mostra as mesmas cores que o servidor grava. |
| 14 | **Tema:** `/tema.css` é público, versionado e `text/css`; trocar tema, cor ou layout muda o CSS e a variante renderizada **sem editar páginas de domínio**; com configuração ausente aplica o padrão. |
| 15 | **Nada embutido:** nenhum template traz `style=`, `on*=`, `<style>` ou `<script>` com código; exceção só registrada e com nonce (Anexo ①-A §7). |
| 16 | **Login:** a ordem do formulário segue a Seção 16.2 (o link "Esqueci minha senha" vem depois do botão Entrar, no DOM). |
| 17 | **Visibilidade pública:** ativa → `/` mostra a landing; desativada → `/` mostra o login e as páginas controláveis respondem `404`; as páginas sempre acessíveis continuam acessíveis. |
| 18 | **Tenancy:** com modo diferente de `single`, usuário de um tenant não acessa recurso, arquivo, exportação nem configuração de outro (`404`); em `single`, o resolvedor devolve o tenant fixo. |
| 19 | **Funcionalidades reservadas:** sem `site.tema_editar`, `site.visibilidade_publica`, `accounts.redefinir_senha`, `accounts.politica_acesso` ou `site.paginas_erro`, as telas e as ações são negadas (Seção 17.2). |
| 20 | **Rate limit (`django-ratelimit`):** login bloqueia por conta + rede e libera no acerto; falhas de uma pessoa não bloqueiam outra na mesma rede; ataque de outra rede não impede o dono de entrar; 25 logins corretos seguidos não são bloqueados; cache fora do ar recusa o login, e a rota de trabalho limitada pelo helper continua respondendo, com registro no log; 2FA bloqueia após 5 códigos errados; recuperação por e-mail responde neutra acima do limite por e-mail e `429` acima do limite por IP; com `DEBUG=False` e `LocMemCache`, o `check` acusa `django_ratelimit.E003`. |
| 21 | **Recuperação por e-mail (Modo A):** resposta idêntica para e-mail existente, inexistente e conta sem e-mail; e-mail enviado pelo backend de teste com link no domínio de `SITE_DOMINIO`; token não funciona duas vezes; após redefinir, as sessões antigas terminam e a 2FA continua exigida; nenhum e-mail contém senha. |
| 22 | **Redefinição por usuário com privilégio (Modo B):** só com `accounts.redefinir_senha`; recusada para si mesmo e para alvo de nível superior (e para o grupo 4 quando o operador é do grupo 3); senha temporária gerada passa nos validadores, aparece uma única vez e não está em log, auditoria nem e-mail; sessões do alvo encerradas; `deve_trocar_senha` ligado. |
| 23 | **Primeiro acesso e troca obrigatória:** com `deve_trocar_senha`, toda rota protegida (inclusive o Admin) leva à troca (API: `403 etapa_pendente`); nova senha igual à atual é recusada; senha temporária vencida não entra; após a troca, só a sessão corrente continua. |
| 24 | **2FA:** vetores do RFC 6238; código reutilizado no mesmo passo é recusado; código de recuperação vale uma vez; **todo usuário** (grupos 0 a 4 e externo) não acessa nada antes de cadastrar a 2FA; com `DEBUG=False`, `MFA_OBRIGATORIA=False` é ignorada e o check acusa `accounts.E001`; troca de dispositivo exige senha atual e código; **varredura do banco** depois do cadastro e da geração dos códigos: nem o segredo TOTP (Base32, hex ou bytes) nem os códigos de recuperação (com ou sem separador) aparecem em claro em nenhuma tabela (`texto_do_banco()`, Seção 16.5). |
| 25 | **Expiração do login:** tempo máximo e inatividade encerram a sessão (relógio simulado); `sessao_versao` diferente encerra; política fora das faixas é recusada pelo form e pela constraint; banco indisponível aplica 480/60; após a inatividade, só a senha retoma, sem renovar o tempo máximo; 5 senhas erradas encerram; `X-Consulta-Automatica` não renova a atividade. |
| 26 | **Fluxo do login:** a ordem senha → 2FA → troca obrigatória → home é respeitada; na etapa pendente, só as rotas liberadas respondem. |
| 27 | **Paridade de validação Front × Back (Seção 15.8):** para cada formulário, os atributos HTML espelham as regras do Back; POST direto com valor inválido em cada campo é recusado e nada é gravado; valores com espaços, caracteres de controle e Unicode não normalizado são gravados normalizados. |
| 28 | **Confirmação do dado (Seção 15.7):** nas operações críticas, gravar sem a confirmação é recusado; dado reenviado e adulterado entre revisão e confirmação é recusado; a resposta de sucesso mostra o valor lido do banco. |
| 29 | **Estrutura da segregação:** todo modelo com escopo usa o gerenciador escopado; sem tenant no contexto, o gerenciador levanta erro; nenhum form/serializer expõe campo de escopo ou de propriedade. |
| 30 | **Relatório de CSP:** o endpoint aceita os tipos de relatório, responde `204`, recusa corpo acima de 16 KiB e aplica rate limit (Anexo ①-A §3.4). |
| 31 | **Limites de entrada e de gravação:** corpo acima de `DATA_UPLOAD_MAX_MEMORY_SIZE` e excesso de campos ou arquivos → `400`; arquivo acima do teto do campo → erro no campo e **nada gravado** (nem no banco nem no armazenamento); todo `TextField`, `FileField`, `JSONField` e `BinaryField` com limite (teste estrutural da Seção 15.4); *system check* `core.E002` sem erros. |
| 32 | **Esgotamento de recursos:** ZipBomb, compactado aninhado e caminho com `..` recusados por `ler_zip_seguro`; rotas de envio de arquivo e de processamento pesado com rate limit (`429` ao estourar) (Seções 15.5 e 19.4). |
| 33 | **Caderno de decisões:** numeração única, cinco seções em cada ADR, todos no índice, gatilhos ativos (`TENANCY_ADR`, `ENTRADA_LIMITES_ADR`) citando ADR existente (Seção 7.9). |
| 34 | **Link de redefinir senha:** aceito dentro de 15 min e recusado depois, inclusive no envio da senha nova (relógio simulado). |
| 35 | **Tokens de API (se houver):** acesso recusado após 15 min; refresh recusado após o prazo sem uso e após o máximo; cada uso invalida o anterior; reuso revoga todos os do login; troca de senha revoga. |
| 36 | **IP real:** cabeçalho forjado é ignorado sem proxy e fora do proxy; com proxy, vale o endereço que ele acrescentou; porta, `::ffff:` e socket local tratados; auditoria e rate limit registram o mesmo IP. |
| 37 | **Pepper:** hash com outro pepper não confere; o resultado do Argon2id não aparece no banco; versão antiga confere e é atualizada no login; `envolver()` mantém a senha válida; sem pepper, o sistema não inicia; pepper no `.env` com `DEBUG=False` inicia e gera o aviso `accounts.W003`; provedor fora do ar responde `503` sem contar falha. |
| 38 | **Troca da `SECRET_KEY`:** com a antiga em `SECRET_KEY_FALLBACKS`, a sessão continua; sem ela, termina, e a mesma senha entra. |
| 39 | **LNLN, autorização:** código verdadeiro de outra pessoa e código inexistente dão a mesma resposta (`404`) em toda entrada; erro de digitação recebe `400` com o aviso, igual para código existente ou não; o dono encontra o registro; nenhuma rota aceita LNLN; toda entrada está em `LNLN_ENTRADAS` e no catálogo (Seção 17.7). |
| 40 | **LNLN, limites:** acima do limite, `429` com `Retry-After`, igual para inexistente e sem permissão; em `observar`, só registro; um alerta por período; colega na mesma rede não é bloqueado; código inválido não consulta a tabela; o código não aparece em contador nem em log (Seção 19.4). |
| 41 | **LNLN, banco:** toda entidade com ID tem o código (Seção 17.7); o `CHECK` recusa minúscula, hífen, tamanho errado e verificador errado em gravação direta (`update()`); código repetido é sorteado de novo sem desfazer a transação de fora; `registro.py conferir tipos.json` sem erros (Seções 10.4 e 10.5). |
| 42 | **Trava do `DEBUG`:** `DEBUG=True` com domínio, túnel ou `*` em `ALLOWED_HOSTS` não inicia; com endereços locais, inicia; `DEBUG=False` com domínio, inicia (Seção 4.5). |

---

### 22.2. Dependências padrão do ecossistema

| Pacote | Quando | Observação |
| :--- | :--- | :--- |
| `Django` **6.1.4 ou superior**, com versão exata fixada | Sempre | Regra abaixo. CSP nativo a partir da 6.0. |
| `django-environ` | Sempre | Padrão de leitura do `.env`. |
| `argon2-cffi` | Sempre | Hasher Argon2id (com pepper, Seção 16.1). |
| Cliente do KMS escolhido | Quando houver KMS (recomendado em produção) | Pepper das senhas (Seções 16.1 e 18.4). |
| `cryptography` | **Sempre** | Fernet: segredo da 2FA (Seção 16.5), senha temporária na sessão do operador, dados sensíveis e tokens. |
| `django-ratelimit` | **Sempre** | Rate limit e lockout (Seção 19.2). `django-axes` ou implementação própria só por plano. |
| `django-anymail` | **Sempre** | E-mails de conta e recuperação de senha do Modo A (Seção 16.9). Sem provedor configurado, o Modo A fica desabilitado. |
| `redis` (cliente Python) | **Sempre** | Cache compartilhado do rate limit (`django.core.cache.backends.redis.RedisCache`, Seção 19.3). É só o cliente; o servidor é à parte (abaixo). |
| `pyotp`, `segno`, `qrcode` | 2FA | **Não usar**: TOTP e QR code são próprios, em `padrao/totp_2fa/` (Seção 16.5, item 9). Só por ADR. |
| `django-two-factor-auth` + `django-otp` | 2FA | **Não aceito como vem** (Seção 16.5, item 9): segredo e códigos legíveis no banco, templates com CDN, sem suporte declarado ao Django 6. Só por ADR, com o teste 24 passando. |
| `django-cors-headers` | API consumida por outra origem | Allowlist exata, só em `/api/` (Anexo ①-A §5). |
| `django-allauth` | OAuth/login social | Seção 16.4. `allauth.mfa` só por ADR, com o teste 24 passando (Seção 16.5, item 9). |
| `PyJWT` (ou simplejwt) | JWT | Justificar; preferir `django.core.signing` em tokens internos. |
| `django-csp` | Apenas Django < 6.0 | Justificar. |
| `Pillow` | Imagens | Seção 15.5. |
| `nh3` | HTML rico | Seção 15.3. |
| `defusedxml` | XML recebido de fora | Bloqueia bomba de XML e entidade externa (Seção 15.5). |
| `django-tenants` (ou equivalente) | Tenancy `schema` | Somente por ADR (Seção 10.6); exige PostgreSQL. |

**Versão do Django: 6.1.4 ou superior.** Era a versão estável mais recente em 27/12/2026 (publicada em 02/12/2026) e exige **Python 3.12 ou superior**.

1. **Projeto novo:** conferir no dia da criação qual é a versão estável mais recente (`pip index versions django`), propor o seu uso e confirmar com o usuário, junto com a versão do Python. Nunca abaixo da 6.1.4. Versão de teste (alfa, beta, candidata) não entra.
2. **Versão exata no `requirements.txt`** (ex.: `Django==6.1.4`), para todos os ambientes terem a mesma. O mínimo é regra do padrão; a versão fixada é a do projeto.
3. **Correção de segurança** (último número, ex.: 6.1.4 → 6.1.5): **propor** a atualização assim que publicada, informando o que ela corrige. Depois da confirmação, atualizar com a suíte de testes e o `pip-audit` passando.
4. **Versão nova com mudanças** (ex.: 6.1 → 6.2): ler as notas de lançamento, levantar os avisos de descontinuação e apresentar o plano (Seção 7.7) antes de pedir a confirmação.
5. **Projeto existente abaixo do mínimo:** propor a atualização antes de aplicar o restante do padrão. Se ela não for possível ou não for autorizada, registrar a exceção no Doc ② §10.2 e em ADR, em versão que ainda receba correções de segurança. As orientações para Django < 6.0 e < 6.1 neste documento valem só para esses casos.

**Confirmação obrigatória para mudar a versão do Python ou do Django.** O agente DEVE perguntar e aguardar a resposta do usuário **antes de cada mudança**, sem exceção para correção de segurança:

> O projeto usa `<Python ou Django>` `<versão atual>`. Proponho a `<versão nova>`, porque `<motivo: correção de segurança, fim do suporte ou recurso necessário>`. Impacto previsto: `<incompatibilidades, migrações, dependências afetadas>`. Posso atualizar?

- Vale para `requirements.txt`, `requirements.dev.txt`, `.venv`, imagem de contêiner, CI e servidor.
- A confirmação vale só para a versão informada. Aprovação genérica do plano, autorização anterior e falta de resposta não valem como confirmação.
- Atualizar outro pacote NÃO DEVE mudar o Django junto: se ele exigir outra versão, parar e perguntar.
- PR automático (ex.: Dependabot) é só uma proposta: o merge depende da mesma confirmação.
- Vulnerabilidade conhecida torna o **aviso** urgente, não a mudança automática. Se o usuário adiar, registrar no Doc ④.
- Depois de confirmada e testada, registrar no Doc ④ a versão anterior, a nova e quem confirmou.

**Redis: cliente e servidor são coisas diferentes, e os dois são necessários.**

| Parte | O que é | Como se instala | Onde |
| :--- | :--- | :--- | :--- |
| **Cliente** (`redis`) | Biblioteca Python que permite ao Django conversar com o Redis. Não guarda dados | `pip`, pelo `requirements.txt` | Todo ambiente: o `requirements.dev.txt` já o inclui por `-r requirements.txt` |
| **Servidor** | Programa que guarda os contadores | Fora do `pip`: `sudo apt install redis-server` no Ubuntu/WSL; serviço instalado ou contratado em produção | Máquina de desenvolvimento e produção, cada uma com o seu |

O endereço do servidor fica em `REDIS_URL`. Cliente sem servidor no ar: o sistema abre, mas o login é recusado (falha fechada, Seção 19.3). O servidor não fica aberto à rede pública. Os testes automatizados dispensam o servidor (Seção 19.2).

**Arquivo de destino:** as dependências **Sempre** ficam no `requirements.txt`. As demais desta tabela, quando adotadas, são de uso da aplicação: a sugestão é o `requirements.txt`, e o usuário confirma. Ferramentas de teste, linter, depuração e auditoria (inclusive o `pip-audit`) têm como sugestão o `requirements.dev.txt`.

Toda dependência nova segue a Seção 7.7. Recomenda-se verificar vulnerabilidades conhecidas das dependências (ex.: `pip-audit`) antes de merge.

---

## 23. Checklists de Validação Obrigatória

### 23.1. Projeto novo

Antes de qualquer alteração:

- [ ] `projeto/makesystemagent.md` lido primeiro e entrada **#001** registrada (Seção 7.8).

Antes do primeiro commit:

- [ ] Projeto localizado em `~/projetos/django/<nome_do_projeto>/`.
- [ ] Projeto armazenado no filesystem nativo do WSL.
- [ ] Repositório Git inicializado no diretório do projeto.
- [ ] `.gitignore` criado.
- [ ] `.env` protegido pelo `.gitignore`.
- [ ] `.venv` protegido pelo `.gitignore`.
- [ ] `.venv` criado na raiz do projeto.
- [ ] `.venv` ativado.
- [ ] Django **6.1.4 ou superior** instalado no ambiente virtual, na versão estável mais recente do dia, com Python 3.12 ou superior, **ambas confirmadas pelo usuário** (Seção 22.2).
- [ ] `django-environ` instalado quando utilizado pelo padrão do projeto.
- [ ] `requirements.txt` só com dependências de produção; `requirements.dev.txt` criado, começando com `-r requirements.txt` (Seção 3.2).
- [ ] Arquivo de destino de cada dependência decidido pelo usuário (Seção 7.7).
- [ ] `settings.py` preparado para variáveis de ambiente.
- [ ] `DEBUG` utilizando conversão booleana explícita.
- [ ] `.env` criado localmente.
- [ ] `SECRET_KEY` gerada exclusivamente para o projeto.
- [ ] `.env.example` criado.
- [ ] `.env.example` não contém valores reais.
- [ ] Git configurado com identidade `noreply`.
- [ ] Dependências **Sempre** da Seção 22.2 instaladas (`django-environ`, `argon2-cffi`, `cryptography`, `django-ratelimit`, `django-anymail`, `redis`) e servidor Redis no ar (Seção 22.2).
- [ ] Pasta IDD copiada de `~/projetos/django/` para a raiz do projeto, `AGENTS.md` criado a partir do `padrao/modelo-agents.md` e `IDD_DIR` no `settings.py` (Seção 0.4).
- [ ] Em `projeto/`: `project_spec.md` (Doc ②) e `makesystemagent.md` (Doc ④) com os `<placeholders>` trocados, cada alteração feita até aqui registrada e `regras_de_negocio.md` criado.
- [ ] Caderno `projeto/design/` com `readme.md` (índice) e `modelo-adr.md` (Seção 7.9).
- [ ] `git status` revisado.
- [ ] `git diff` revisado.
- [ ] Nenhum segredo está no staging.

---

### 23.2. Projeto clonado

Antes de executar o projeto:

- [ ] Repositório clonado em `~/projetos/django/<nome_do_projeto>/`.
- [ ] `.venv` recriado localmente.
- [ ] `.venv` ativado.
- [ ] `requirements.dev.txt` instalado (ele inclui o `requirements.txt`).
- [ ] `.env.example` consultado.
- [ ] `.env` recriado localmente.
- [ ] `SECRET_KEY` nova gerada para o ambiente local.
- [ ] Nenhuma credencial de produção utilizada.
- [ ] Variáveis adicionais identificadas.
- [ ] Migrações executadas conforme necessidade do projeto.
- [ ] Git configurado corretamente.
- [ ] Branch de trabalho verificada.

---

### 23.3. Rotina diária

Antes de trabalhar:

- [ ] Ambiente virtual ativo.
- [ ] Diretório correto (`~/projetos/django/<nome_do_projeto>/`).
- [ ] Branch correta.
- [ ] `git status` verificado.

Antes de commit:

- [ ] `git status` executado.
- [ ] `git diff` executado.
- [ ] `.env` não está no staging.
- [ ] `.venv` não está no staging.
- [ ] Tokens não estão no código.
- [ ] Senhas não estão no código.
- [ ] Logs de depuração não serão persistidos indevidamente.
- [ ] Dados sensíveis não foram adicionados.
- [ ] Dependência nova no arquivo que o **usuário escolheu**, produção ou desenvolvimento (Seção 7.7).
- [ ] Commit segue Conventional Commits.

Antes de merge:

- [ ] Branch publicada.
- [ ] Pull Request criado.
- [ ] Alterações revisadas.
- [ ] Testes apropriados ao projeto executados.
- [ ] Se houve mudança de dependências: inspeção e comprovação da Seção 3.2 executadas, e divergências apresentadas ao usuário.
- [ ] Revisão humana realizada.
- [ ] Merge autorizado.


---

### 23.4. Baseline de segurança (antes da primeira migração e do primeiro deploy)

- [ ] Usuário customizado (`AUTH_USER_MODEL`) com chave UUID **e campos de conta** (Seção 16.1: troca obrigatória, senha temporária, `sessao_versao`, 2FA) criado **antes** da primeira migração.
- [ ] `PASSWORD_HASHERS` com Argon2id e pepper em primeiro lugar (KMS recomendado em produção; sem KMS, `PASSWORD_PEPPERS` no `.env`, com o motivo no Doc ② §9.2); `argon2-cffi` no `requirements.txt`; validadores com mínimo de 10 caracteres.
- [ ] Baseline de settings da Seção 12.3 aplicado; `ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS` via `.env`; `CSRF_COOKIE_HTTPONLY = True` e prefixo `__Host-` em produção.
- [ ] Middlewares de segurança do Django preservados; lista `MIDDLEWARE` na ordem do Anexo ①-A §4.2.
- [ ] CSP **com nonce** em Report-Only desde o início (Anexo ①-A §3), endpoint de relatórios ativo e templates sem `style=`/`onclick=` inline.
- [ ] `CabecalhosSegurancaMiddleware` ativo (Permissions-Policy, CORP, COEP Report-Only, `no-store`); CORS ausente.
- [ ] Bootstrap/Icons com versão fixa e SRI.
- [ ] `FIELD_ENCRYPTION_KEY` e `HMAC_KEY` (e `JWT_SIGNING_KEY`, se aplicável) distintas, geradas localmente e só no `.env`.
- [ ] LNLN (Seção 10.4): `lnln.py` e `registro.py` em `libs/lnln/`, `LNLN_CHAVE` própria no `.env`, `tipos.json` criado e versionado, **toda entidade com ID herda de `LNLNModel`**, inclusive o usuário customizado, e as sentinelas da Seção 17.7 estão ativas.
- [ ] `ADMIN_URL` não padrão e Admin coberto por rate limit/lockout, 2FA e expiração do login.
- [ ] **Kit de erros pronto antes da primeira funcionalidade de domínio:** templates 400, 401, 403, 403 (CSRF), 404, 429 e 500; handlers; `ERROS_DESTINO` declarado e validado pelo *system check*; `LoginObrigatorioMiddleware` (nega por padrão); `DEBUG=False` validado (Seção 20).
- [ ] `django-ratelimit` com `RATELIMIT_FAIL_OPEN = False`, helper `core/ratelimit.py`, camadas do login, `core/rede.py` com `PROXIES_CONFIAVEIS` ou `CONEXAO_DIRETA`, e Redis instalado no ambiente local e previsto para produção (Seção 19).
- [ ] Trava do `DEBUG` no `settings.py`, com teste; `.env.example` com `DEBUG=False` (Seção 4.5).
- [ ] Provedor do cofre de segredos definido e KMS proposto ao usuário antes da primeira publicação; sem KMS, motivo registrado (Seções 16.1 e 18.4).
- [ ] Fluxo de conta completo: login → 2FA (obrigatória para todos; `MFA_OBRIGATORIA` só desliga com `DEBUG=True`) → troca obrigatória → home; recuperação nos Modos A (`django-anymail`) e B (senha temporária); política de acesso 480/60 (Seção 16).
- [ ] Fixture de segregação (A1, A2, A3, B1, S), teste sentinela de rotas com UUID e sentinela de autorização ativos (Seção 17.7).
- [ ] Landing/apresentação conforme a visibilidade pública (Seção 11.1); login local funcionando com a ordem do formulário da Seção 16.2.
- [ ] Tema padrão aplicado, `/tema.css` servido e `base.html` como casca fina (Seção 11.5).
- [ ] Funcionalidades `site.tema_editar` e `site.visibilidade_publica` registradas na matriz (Seção 17.5).
- [ ] `TENANCY_MODE` declarado (padrão `single`) e resolvedor de tenant no `core` (Seção 10.6); se não for `single`, ADR citado em `TENANCY_ADR`.
- [ ] **Nível da matriz RBAC declarado** no Doc ② §8.8 antes da primeira funcionalidade: de sistema, só o Desenvolvedor altera; de tenant, só com as condições da Seção 17.6 prontas. **Alcance de cada funcionalidade declarado** (`geral` ou `tenant`), com o geral travado por código no Desenvolvedor. Testes 5 a 7 da autorização declarada (Seção 17.7) passando.
- [ ] Limites de entrada do baseline (teto padrão de até 5 MiB, `apps/core/limites.py`, *system check* `core.E002`), `static/js/validacao.js` e limite de corpo no proxy (Seção 15.4).
- [ ] Rate limit nos escopos de envio de arquivo e de processamento pesado (Seção 19.4).
- [ ] `python manage.py check --deploy` executado com variáveis de produção simuladas, em ambiente instalado só com o `requirements.txt` (Seção 3.2).
- [ ] Antes do primeiro deploy público: CSP **imposta**, e-mail com provedor real (ou Modo A desabilitado) e **A+** no securityheaders.com e no Observatory, registrados no Doc ④.

---

### 23.5. Cada funcionalidade nova (segurança e arquitetura)

- [ ] Identificadores expostos são UUIDv4; rotas em `<uuid:id>`.
- [ ] Código que pessoas leem ou digitam é LNLN: fora da rota e da *query string*, com `UNIQUE` e `CHECK`; entrada nova em `LNLN_ENTRADAS`, com `buscar_codigo()` e os testes 39 e 40.
- [ ] Ordem das verificações: autenticação (`401`) → funcionalidade (`403`) → objeto escopado (`404`) (Seção 17.2).
- [ ] Objeto buscado por queryset escopado (IDOR/BOLA); rota nova com UUID incluída no **catálogo de segregação** e coberta pela bateria da Seção 17.7 (entre usuários e, em multi-tenant, entre tenants).
- [ ] View com autorização declarada (funcionalidade ou "só autenticação") ou marcada como pública; sentinela de autorização passando.
- [ ] Funcionalidade registrada na matriz RBAC, com o **alcance** declarado (Seção 17.6) e **conferida no servidor a cada requisição** (desligar bloqueia, religar libera), e no menu da NAVBAR, quando aplicável.
- [ ] Entrada validada **no Front e no Back** a partir do mesmo form/serializer, sanitizada no Back e confirmada antes de gravar (Seções 15.2, 15.3 e 15.7); limites de tamanho definidos.
- [ ] Campos do formulário na **matriz de validação** (Doc ② §8.9) e teste de **paridade Front × Back** passando (Seção 15.8).
- [ ] **Todo campo limitado** (texto com `max_length`, `texto_longo()`, arquivo com `ArquivoLimitado`/`ImagemLimitada`, JSON com `TamanhoMaximoJSON`); nada acima do teto padrão de 5 MiB; arquivo no armazenamento, nunca no banco (Seção 15.4).
- [ ] Envio de arquivo, descompactação, importação ou geração pesada com rate limit e defesa da Seção 15.5.
- [ ] Padrão de projeto aplicado só com problema que o justifique, pelo método da Seção 10.7 (problema → padrão → peças → tripé), com teste do ganho.
- [ ] Decisão estruturante ou gatilho da Seção 7.9 registrado em ADR em `projeto/design/`, com índice atualizado.
- [ ] Cookie novo, se houver, criado pelo helper do `core` (`HttpOnly`, `Secure`, `SameSite`) e registrado no inventário (Doc ② §10.4).
- [ ] Ação que altera estado usa POST + CSRF.
- [ ] Dados sensíveis cifrados e fora de logs; acessos relevantes auditados.
- [ ] Endpoints sensíveis com rate limit.
- [ ] Página de domínio sem estilo, cor fixa nem estrutura de casca: só blocos e componentes do tema (Seção 11.5).
- [ ] Se houver escopo de tenant: modelos declarados no readme e unicidade por escopo.
- [ ] readme da app atualizado.
- [ ] Documento novo em `projeto/` e listado na §0.4 do `project_spec.md` (Seção 0.4).
- [ ] Entrada registrada no `makesystemagent.md` (Doc ④) e §2 atualizado (Seção 7.8).

---

## 24. Relação com a Documentação Específica dos Projetos

Este documento é **global e estável**. A origem fica em `~/projetos/django/`, e cada projeto traz a cópia da versão que adota, dentro da pasta IDD (Seção 0.4):

```text
~/projetos/django/<nome_do_projeto>/
            ├── AGENTS.md                     obrigatório (aponta para a pasta IDD)
            ├── apps/<app>/README.md          obrigatório por app (§9.3)
            └── idd_vX.Y/
                 ├── readme.md
                 ├── padrao/                  ① ①-A ③ padrão global, igual em todo projeto
                 └── projeto/
                      ├── project_spec.md       ② obrigatório (PRD + TRD mínimo)
                      ├── makesystemagent.md    ④ obrigatório (registro de alterações por agentes, RA-001)
                      ├── design/               obrigatório (caderno de decisões: readme.md + adr-nnn-*.md, §7.9)
                      ├── regras_de_negocio.md  obrigatório (RF/RN)
                      ├── architecture.md · database.md · api.md · testing.md · security.md   opcionais
                      └── planos/ · manuais/ · referencias/   quando houver (§0.4)
```

- `security.md` é **opcional** e serve apenas para detalhamento que não caiba no Doc ② §10 (parâmetros e exceções).
- Os documentos do projeto podem definir: apps e módulos, modelos e banco, APIs, perfis e matriz, regras de negócio, requisitos, integrações, design e conteúdo.
- Eles **não** podem reabrir o que é baseline global sem exceção registrada.
- Essas definições não devem ser incorporadas a este documento apenas por pertencerem a um projeto. A promoção de uma regra do projeto para o padrão global exige revisão deste documento.

---

## 25. Princípio de Separação entre Global e Projeto

> **O padrão global define como o ambiente, o processo, a arquitetura-base e o piso de segurança funcionam; a documentação do projeto define o que o produto deve construir e com quais valores.**

```text
GLOBAL (Ecossistema Django) — Doc ①
│
├── Onde desenvolver?            WSL 2 / Linux sob ~/projetos/django/
├── Como isolar Python?          .venv individual por projeto
├── Como proteger segredos?      .env / .env.example / chaves distintas
├── Como versionar?              Git / branches / PR
├── Como limitar a IA?           salvaguardas + plano com confirmação
├── Como estruturar?             apps modulares, camadas, UUIDv4
├── Que código a pessoa lê?      LNLN, nunca número sequencial e nunca na rota
├── Como trocar a identidade visual?  sistema de temas (10 modelos, 6 tons, 4 cores, layouts)
├── Como preparar multi-organização?  contrato de tenancy (single por padrão)
├── Qual o piso de segurança?    HTTP, cookies, CSP, entrada, auth, RBAC, cripto, rate limit, erros
├── Como é o ciclo da conta?     2FA, recuperação A/B, senha temporária, troca obrigatória, expiração
├── Como provar a segregação?    bateria IDOR/BOLA com sentinelas (multi-tenant reforçado)
├── Como registrar o trabalho?   makesystemagent.md (Doc ④, RA-001)
├── Como registrar decisões?     projeto/design/ (ADR: o que foi ajustado e como foi programado)
├── Qual padrão de projeto usar? método da Seção 10.7: problema → padrão → peças → tripé
└── Quanto a entrada pode ter?   todo campo limitado; teto padrão até 5 MiB; rate limit em conjunto
```

```text
PROJETO / PRODUTO (~/projetos/django/<nome_do_projeto>/) — Doc ②
│
├── O que o sistema faz e para quem?          PRD
├── Como o usuário navega? Como é a landing?  AppFlow, landing, design
├── Quais perfis e matriz?                    RBAC concreto
├── Matriz de sistema ou de tenant?           Doc ② §8.8 (de sistema, só o Desenvolvedor altera)
├── Qual tema, layouts e visibilidade pública?  Doc ② §3 e §4
├── Qual modelo de tenancy?                   Doc ② §8.8
├── Quais dados, integrações e valores?       TRD do projeto
└── Quais exceções ao baseline, e por quê?    Doc ② §10
```

Essa separação deve ser preservada.

---

## 26. Princípio Geral para Agentes de IA

Ao operar em um projeto Django submetido a este padrão, o agente deve:

1. Respeitar o ambiente WSL e a localização `~/projetos/django/<nome_do_projeto>/`.
2. Utilizar o `.venv` do projeto e evitar instalações globais.
3. Nunca expor ou hardcodar segredos; respeitar `.env` e `.env.example`.
4. Trabalhar em branches apropriadas e revisar alterações antes dos commits.
5. Evitar operações Git destrutivas sem confirmação.
6. Seguir o **protocolo de plano e confirmação** (Seção 7.6) e comunicar em português.
7. Não interpretar o `.txt` como autoridade operacional.
8. Aplicar o **baseline de segurança** (Parte C) por padrão, sem que o usuário precise pedir.
9. Não enfraquecer uma regra global; qualquer desvio é exceção registrada no Doc ② §10.
10. Respeitar o `project_spec.md` e o `regras_de_negocio.md` quando existirem.
11. Não inventar requisitos funcionais ou arquiteturais que não estejam definidos.
12. Não transformar regra específica de projeto em regra global sem revisão deste documento.
13. Tratar **autenticação** (`401`) e **autorização** (`403`/`404`) como verificações distintas, nesta ordem, e provar a segregação de dados por teste (Seções 17.2 e 17.7).
14. Validar toda entrada no Front **e** no Back, a partir da mesma fonte, e conferir a paridade por teste (Seção 15.8).
15. Começar todo projeto pela fundação: kit de erros, cabeçalhos de segurança (Anexo ①-A), fluxo de conta e bateria de segregação, antes da primeira funcionalidade de domínio.
16. Ler e atualizar o `makesystemagent.md` (Doc ④) a cada sessão e a cada alteração (Seção 7.8).
17. Registrar em ADR (`projeto/design/`) toda decisão estruturante e todo gatilho da Seção 7.9, com o que foi ajustado e como foi programado; o humano decide, o agente redige.
18. Aplicar padrão de projeto só quando o problema no código o justificar, pelo método da Seção 10.7.
19. Limitar todo campo de entrada e manter o teto padrão de até 5 MiB, sempre com rate limit nas rotas de envio e de processamento pesado (Seções 15.4, 15.5 e 19.4).
20. Inspecionar as dependências e **perguntar** se cada ferramenta nova vai para o `requirements.txt` ou só para o `requirements.dev.txt`; sugerir, nunca decidir pelo usuário (Seções 3.2 e 7.7).

---

## 27. Limite de Escopo de Segurança

As definições de segurança deste documento são classificadas como:

| Classe | Alcance |
| :--- | :--- |
| **Segurança do ambiente** | Proteção da máquina e do ambiente de desenvolvimento. |
| **Segurança das credenciais** | Segredos, variáveis de ambiente, chaves. |
| **Segurança do processo** | Fluxo Git, revisão, histórico. |
| **Segurança operacional de agentes** | Limitação de ações destrutivas e protocolo de plano/confirmação. |
| **Segurança da aplicação (baseline)** | Parte C: HTTP, sessão, CSP, entrada, autenticação, autorização, criptografia, rate limit, erros, auditoria. |

Continuam **fora** do escopo global: infraestrutura de produção, WAF/CDN, monitoramento, backup e recuperação de desastres, testes de intrusão e a conformidade jurídica completa de cada produto.

---

## 28. Documento de Referência Técnica

O documento `dev_environment_guidelines.txt` permanece como registro de análise, contexto, histórico, racional das decisões e comandos de referência do **domínio de ambiente**. Ele pode conter explicações mais extensas que não são necessárias no documento operacional. Sua existência não implica duplicação de autoridade.

```text
① agent_instructions_django.md  ──►  regras operacionais obrigatórias
              ▲
              │ fundamentado por
              │
③ dev_environment_guidelines.txt  ──►  análise / contexto / referência (não normativo)
```

---

## 29. Registro de Alterações

### v3.4

Revisão de 27/12/2026, com base na decisão do responsável.

- **`makesystemagent.md` é a primeira leitura do agente** (7.8 e 23.1), em toda sessão e em projeto novo; a entrada #001 vem antes de qualquer outra alteração.
- **Nada embutido na página** (11.4, 14.7 e Anexo ①-A): código e estilo só em arquivo; exceção registrada e com nonce obrigatório.
- **2FA sem biblioteca de terceiro** (16.5 e 22.2): módulo próprio em `padrao/totp_2fa/`, com o TOTP da RFC 6238 e o desenho do QR code; `segno`, `pyotp` e `qrcode` só por ADR.
- **Temas** (Seções 11.5 a 11.12): quarta cor **Barras**, **tela de escolha com visualização ao vivo obrigatória** (`temas/exemplo-dinamico.html`), T10 com escolha de Fundos e Destaques e o restante calculado, 6 tons por modelo com Tom 3 como padrão, **Profissional passa a T01** (padrão) e Alegre a T05, T10 com paleta inicial própria (azul vivo, no Escuro), derivados com contraste medido e novas paletas de T01 a T09. Imagem única em `temas/temas.md` e cálculo em `temas/temas.py`.
- **Dependências separadas por ambiente** (3.2): `requirements.txt` só com o que a produção usa; `requirements.dev.txt` com o que é exclusivo de desenvolvimento. `pip freeze > requirements.txt` fica restrito à criação do projeto.
- **Decisão do usuário** (7.7): a cada ferramenta nova, o agente inspeciona, sugere o arquivo, pergunta e aguarda. Não inclui, remove nem move pacote por conta própria.
- **Inspeção e comprovação** (3.2, 23.3 e 23.4): comandos para achar pacote sem registro e para provar que a aplicação funciona só com o `requirements.txt`.
- **Documentos novos** (0.4): ficam em `projeto/`, com lugar definido por tipo e registro no `project_spec.md`.
- **Pasta IDD** (0.4 e 24): a documentação sai da raiz e fica em uma pasta com a versão no nome, dividida em `padrao/` e `projeto/`; `AGENTS.md` na raiz aponta para ela. Os ADRs passam de `docs/design/` para `projeto/design/`, e o teste do caderno (7.9) usa `IDD_DIR` (12.3).
- **Nomes em minúsculas dentro da pasta IDD** (0.4); fora dela, `AGENTS.md`, `README.md`, `CONTRIBUTING.md`, `SECURITY.md` e `LICENSE` mantêm o nome convencional: documentos do padrão renomeados, com as referências e o teste do caderno (7.9) atualizados. O código da decisão continua `ADR-001`; o arquivo passa a `adr-001-….md`.
- **LNLN em toda entidade com ID** (10.4, 17.7, 21.1 e teste 41): antes, só nas que tinham código lido ou digitado por pessoas. O usuário e os contadores de busca também recebem, com teste sentinela. O `LNLNModel` passa a aceitar `full_clean()` antes de salvar.
- **LNLN só em Python** (10.4): a pasta `lnln/` fica reduzida ao uso com Django, com link para o repositório oficial. Sai o motor em JavaScript: a tela confere só a forma, e o servidor confere o verificador. A versão do LNLN continua 1.0.2.
- **Aviso de erro de digitação pelo servidor** (17.7, 19.4 e teste 39): código inválido passa a ter resposta própria (`400`, "Confira o código digitado."). Inexistente e sem permissão continuam com a mesma resposta (`404`). A seção 10.5 da cópia local da especificação foi ajustada no mesmo sentido.
- **Nível da matriz RBAC** (17.4 a 17.7, 22.1, 23.4 e 23.5): definição obrigatória do projeto. Matriz de sistema é alterada só pelo Desenvolvedor; o Administrador só altera matriz de tenant, no próprio tenant. Substitui a regra que permitia aos grupos 3 e 4 editar uma matriz global. A conferência no servidor a cada requisição fica explícita, com teste de efeito.
- **Alcance da funcionalidade** (11.12, 16.8, 17.5 a 17.7, 22.1, 23.4 e 23.5): o que vale para todos os tenants é exclusivo do Desenvolvedor e travado por código. Nem ele consegue atribuí-lo ao Administrador ou a perfis abaixo. `accounts.politica_acesso`, `site.visibilidade_publica` e `site.paginas_erro` deixam de ser do grupo 3.
- **Versões congeladas** (7.7): todo pacote com `==` na versão testada; atualização só depois de testes e auditoria.
- **Versão mínima do Django: 6.1.4** (22.2 e 23.1), com Python 3.12 ou superior, versão exata fixada e regra de atualização. **Mudar a versão do Python ou do Django exige confirmação do usuário**, a cada vez (7.7 e 22.2).
- **Trava do `DEBUG`** (4.5, 12.3, 20.1, 22.1 e 23.4): o sistema não inicia com `DEBUG=True` e endereço externo.
- **Redis também no ambiente local** (19.2, 19.3 e 22.2): o cliente `redis` passa a dependência **Sempre**, com a diferença entre cliente e servidor explicada; cache próprio para os testes; `collectstatic` obrigatório com `DEBUG=False` (20.1).
- Ajustes decorrentes: 0.4, 0.5, 3.3, 7.6, 22.2, 23.1 a 23.5 e 26. As demais regras da v3.3 não mudaram.

### v3.3

Revisão de 25 e 26/12/2026, com base na decisão do responsável.

- **LNLN 1.0.2** (10.4): código que as pessoas leem, ao lado do UUID e nunca na rota; pasta `lnln/` no ecossistema; coluna de 16 caracteres com `UNIQUE` e `CHECK` (10.5); `LNLN_CHAVE` (18.4); limites e alerta da busca (19.4); contadores de eventos (21.1); linhas 19 e 20 da bateria e dois testes sentinela (17.7).
- **Link de redefinir senha:** de 3600 s para **900 s**, agora declarado no baseline (12.3 e 16.3). Antes, o valor constava só no texto, e o Django aplicaria 3 dias.
- **Senha temporária:** de 72 h para **24 h** (16.7). O convite por link continua em 72 h.
- **Inatividade:** a sessão é bloqueada e retomada só com a senha, dentro do tempo máximo; 30 min recomendados em computador compartilhado; consulta automática não conta como atividade; falha fechada explícita (16.8).
- **Refresh token:** prazos por tipo de uso, rotação, detecção de reuso e revogação; token de acesso fixado em 15 min; regra para tokens recebidos de outro sistema (18.2).
- **Pedido de redefinição:** de 3 para **20 por hora por IP**; 3 por hora por e-mail continua (19.4).
- **Ordem dos middlewares:** `SessaoSeguraMiddleware` depois do `MessageMiddleware`; antes, a sessão expirada causava erro 500 (16.8 e Anexo ①-A).
- **Senhas com pepper:** Argon2id com salt e HMAC-SHA256 com pepper, em KMS sempre que possível e, sem ele, no `.env` com o motivo registrado; hasher de referência, migração e troca (16.1).
- **Segredos:** onde ficam por ambiente, diferença entre KMS e cofre, proteção do banco e troca com `SECRET_KEY_FALLBACKS` (18.4).
- **Rate limit do login:** sai "5/min por IP"; entram camadas por conta + rede, que contam só as falhas (19.3 e 19.4). Cadastro, rotas públicas e páginas anônimas deixam de depender só de um teto baixo por IP.
- **IP real:** função única em `apps/core/rede.py`, proxies declarados e check `core.W010` (19.3).
- Testes mínimos passam de 33 para **41** (22.1): ampliados o 1, o 20 e o 25; novos 34 a 41.

### v3.2

- **Padrão com 4 documentos + 1 anexo:** novo **Doc ④ `makesystemagent.md`** (registro de alterações por agentes, regra RA-001; Seções 0.4, 7.6, 7.8, 23 e 24) e novo **Anexo ①-A `cabeçalho de segurança.md`** (cabeçalhos HTTP, CSP com nonce e CORS, com meta A+ no securityheaders.com; Seções 12.3, 13.3 e 14.7).
- **Ciclo de vida da conta** (Seção 16, reescrita):
  - campos de conta no usuário customizado (16.1); política de senha com mínimo de 10 caracteres;
  - fluxo do login senha → 2FA → troca obrigatória → home, com negação por padrão nas etapas pendentes (16.2);
  - **recuperação de senha em dois modos:** **A** por e-mail via **`django-anymail`**, quando houver e-mail e provedor, e **B** por usuário com privilégio (16.3);
  - **2FA (TWOFACTOR)** TOTP com códigos de recuperação, obrigatória para **todos os usuários** e desligável só em desenvolvimento local (16.5); implementação própria, com segredo cifrado e códigos só em hash comprovados por varredura do banco; `django-two-factor-auth` não é aceito como vem;
  - **troca de senha no primeiro acesso** sempre que a senha não foi escolhida pelo titular (16.6);
  - **senha temporária criada pelo sistema no momento da redefinição** por outro usuário, válida por 72 h e mostrada uma única vez (16.7);
  - **tempo de expiração do login** (tempo máximo e inatividade, 480/60, faixa 1–7200 min), com `sessao_versao` e middleware de referência (16.8);
  - e-mails de conta pelo `django-anymail`, com `MAILERS` (Django ≥ 6.1) (16.9).
- **`django-ratelimit` como biblioteca-padrão** (Seção 19.2): settings do baseline, falha fechada, helper de lockout no `core`, novos escopos (2FA, troca de senha, Modo B).
- **Validação de entrada no Front e no Back** (Seção 15): fonte única (o form gera os atributos HTML5), sanitização no Back, **confirmação do dado antes de gravar** (15.7) e **verificação de paridade Front × Back** com helper de teste (15.8).
- **Autenticação ≠ autorização** (Seção 17.2): tabela por pergunta que falhou e **ordem obrigatória das verificações** (401 → 403 → 404).
- **Segregação de dados reforçada** (Seções 17.3 e 17.7): gerenciador escopado que falha fechado, proibição de atribuição em massa de escopo, fixture A1/A2/A3/B1/S, cobertura de 18 vetores, **teste sentinela** de rotas com UUID, **sentinela de autorização**, teste de escalada vertical (BFLA) e testes estruturais; a bateria roda também entre tenants.
- **Páginas de erro no início do projeto** (Seção 20): kit 400/401/403/404/429/500, **destino configurável de cada erro** (`ERROS_DESTINO`, página ou rota interna, por público), *system check*, `LoginObrigatorioMiddleware` (nega por padrão) e implementação de referência.
- **Cookies** (Seção 13.1): tokens e chaves sensíveis sempre `HttpOnly`; `CSRF_COOKIE_HTTPONLY = True`; prefixo `__Host-`; helper único para gravar cookie; inventário no Doc ②; teste em todo `Set-Cookie`.
- **RBAC:** novas funcionalidades reservadas `accounts.redefinir_senha`, `accounts.politica_acesso` e `site.paginas_erro` (Seção 17.5).
- Dependências **Sempre**: `cryptography`, `django-ratelimit` e `django-anymail`; novas opcionais `redis`, `django-cors-headers` e alternativas de 2FA só por ADR (Seção 22.2).
- **Caderno de decisões (ADR)** em `docs/design/` (nova Seção 7.9). A seção "Alternativa Descartada" deixa de ser obrigatória. No lugar dela entra **"Implementação: o que foi ajustado e como foi programado"**, com ajustes, programação e comprovação. Cinco seções obrigatórias (Contexto, Decisão, Implementação, Consequência, Commit) e Histórico de Evolução quando houver revisão. Também: numeração única, índice com links relativos, gatilhos obrigatórios (`TENANCY_ADR`, `ENTRADA_LIMITES_ADR`) e teste do caderno. O Doc ② §13 passa a apontar para a pasta.
- **Padrões de projeto: onde aplicar** (nova Seção 10.7), pelo método: problema → padrão (com "quando não usar" conferido) → peças → tripé de cada peça. Inclui a tabela de sinais dos 28 padrões (5 fundamentos e 23 GoF) com o lugar de cada um num projeto Django, a regra do nome certo (requisitos estruturais conferidos) e o teste que prova o ganho.
- **Limites de entrada e de gravação** (Seção 15.4, reescrita):
  - todo campo é limitado;
  - corpo, arquivo e gravação no banco têm **teto padrão de até 5 MiB**, geralmente entre 1 e 5 MiB; limites menores são permitidos e preferidos, e acima de 5 MiB só com ADR;
  - o conteúdo do arquivo vai para o armazenamento, e o banco grava só metadados;
  - `BinaryField` só com ADR;
  - helpers `texto_longo()`, `TamanhoMaximoArquivo`, `TamanhoMaximoJSON`, `ArquivoLimitado`/`ImagemLimitada` (Front `data-max-bytes` + Back), *system check* `core.E002` e teste estrutural;
  - o helper de paridade (15.8) também acusa campo sem limite e confere o teto de arquivo.
- **Rate limit em conjunto com os limites de tamanho** contra ZipBomb e ataques de esgotamento (Seções 15.4, 15.5 e 19.4): tabela de ataques com as duas defesas, leitor `ler_zip_seguro` (bytes reais, razão, entradas, sem aninhamento) e novos escopos de **envio de arquivo** e **processamento pesado**; nova dependência `defusedxml` para XML recebido.
- Testes mínimos passam de 19 para **33** (Seção 22.1); checklists 23.1, 23.4 e 23.5, auditoria (21.1), variáveis de ambiente (18.4), menus (11.2), Admin (11.3), Seções 24 a 26 e princípios do agente atualizados.

### v3.1

- **Renumeração dos documentos:** ② passa a ser `project_spec.md` (especificação do projeto) e ③ passa a ser `dev_environment_guidelines.txt` (a tratar posteriormente). Todas as referências a "Doc ③" foram trocadas por "Doc ②", inclusive nas entradas anteriores deste registro.
- **Integração 1: sistema de temas** (Seções 11.5 a 11.12). Dez modelos de design (Alegre, Sofisticado, Sóbrio, Animado, Profissional, Luxuoso, SoftClean, Noturno, Acessível e o modelo livre **Outro**); três cores (Fundos, Destaques, Escritas) com validação de contraste WCAG; **seletor de cores** com matiz/saturação, brilho, hexadecimal e RGB; **20 paletas sugeridas**; seis eixos de estilo; **variantes de layout** por HTML-base; troca de tema sem editar as páginas de domínio; permissão `site.tema_editar`.
- **Integração 2: ordem do formulário de login** (Seção 16.2). "Esqueci minha senha" passa a ficar **abaixo do botão Entrar**.
- **Integração 3: visibilidade das páginas públicas via RBAC** (Seções 11.1 e 17.5). Com a visibilidade ativa, `/` é a landing; desativada, `/` é o login. A Seção 11.1 anterior, que fixava a landing na raiz, passa a ser condicional. Funcionalidade `site.visibilidade_publica`.
- **Integração 4: tenancy híbrido** (Seções 10.6 e 17.6). Contrato neutro com `single` como padrão e `row` como referência; `schema` e `database` só por ADR. Regras de preparação válidas em qualquer modo. Propagado para as Seções 9.2, 9.3, 9.4, 15.5, 16.4, 17.3, 19.3, 21.1, 22 e 23.
- Nova Seção 17.5 (funcionalidades reservadas do RBAC) e Seção 17.6 (escopo e superadministrador).
- Testes 13 a 19 na Seção 22.1; novos itens nos checklists 23.4 e 23.5.

### v3.0

- **Reestruturação por domínios:** Parte A (Ambiente e Processo), Parte B (Arquitetura Global), Parte C (Segurança Global da Aplicação) e Parte D (Qualidade, Entrega e Governança). Mapa de domínios na Seção 0.2.
- Criada a **tabela de classificação Doc ① × Doc ②** (Seção 0.5) e o **mapa PRD/TRD** (Seção 0.4).
- **Escopo ampliado:** HSTS, CSP, CSRF, cabeçalhos, autenticação, autorização, JWT/HMAC e rate limiting passam de "não cobertos" a **baseline global**; o projeto registra apenas valores e exceções.
- Nova Seção 7.6 (protocolo de plano e confirmação humana) e 7.7 (dependências novas).
- Nova Seção 9 (modularidade, desacoplamento e readme por app) e catálogo de apps reutilizáveis.
- Nova Seção 10 (camadas, transações, máquinas de estado, **UUIDv4**, integridade no banco).
- Nova Seção 11 (landing pública, NAVBAR com RBAC, hardening do Admin, base visual compatível com CSP).
- Nova Parte C (§12–§21): baseline de settings; cookies `HttpOnly`; CSP em allowlist e anti-clickjacking; validação em três camadas, limites de tamanho e ZipBomb; Argon2id, login local + OAuth 2.0/2.1, recuperação de senha; autorização ≠ autenticação, política 401/403/404, IDOR/BOLA e RBAC; Fernet, HMAC/JWT e webhooks; rate limiting na aplicação (inclusive Admin); `DEBUG=False` e páginas de erro; auditoria e LGPD.
- Nova Seção 22 (testes mínimos de segurança e dependências padrão); checklists 23.4 e 23.5.
- `.gitignore` global passa a incluir `media/` e `staticfiles/`.
- Documento ③ renomeado para `dev_environment_guidelines.txt`; referências atualizadas.
- Seções 4.1, 4.5 e 8 ajustadas para remeter ao novo baseline; Seções 10–14 anteriores reescritas como 24–28.

### v2.2

- Atualizada a topologia de diretórios para acomodar múltiplos ecossistemas de stacks (`~/projetos/django/`, `~/projetos/nodejs/`, etc.).
- Ajustada a localização normativa dos projetos para `~/projetos/django/<nome_do_projeto>/`.
- Atualizado o fluxo de clonagem para execução a partir do diretório `~/projetos/django/`.
- Atualizados os checklists de validação de projetos novos, clonados e rotina diária com a hierarquia de caminhos revisada.
- Adicionado diagrama visual da arquitetura de pastas multi-stack na Seção 0.4.

### v2.1

- Reforçada a definição do documento como padrão global de ambiente e processo de desenvolvimento.
- Mantida a separação entre ambiente global e especificações individuais de cada projeto.
- Criada hierarquia documental explícita para acomodar futuras especificações de projeto.
- Reforçada a precedência do `.md` sobre o documento `.txt`.
- Definido que a consulta ao `.txt` não é obrigatória para agentes quando as regras necessárias já estiverem disponíveis no `.md`.
- Alterada a definição de segurança para deixar explícito que este documento trata de segurança do ambiente, credenciais, processo e operação de agentes, e não da segurança completa da aplicação.
- Reforçada a separação entre segurança global e segurança específica do projeto.
- Tornada a política de `DEBUG` explícita para desenvolvimento local, sem definir configurações de produção.
- Removido o endereço de e-mail específico de uma conta individual, mantendo apenas o padrão genérico `users.noreply.github.com`.
- Mantido o `requirements.txt` como padrão global, permitindo que a estratégia específica de gerenciamento de dependências seja refinada posteriormente por projeto.
- Preservadas as salvaguardas para operações Git destrutivas.
- Preservado o escopo original de Django + WSL 2 + fluxo de desenvolvimento.

### v2.0

- Renomeado de `agent_instructions.md` para `agent_instructions_django.md`.
- Adicionada Seção 0 de escopo.
- Adicionado bootstrap único da máquina.
- Expandido o fluxo de clonagem.
- Adicionada documentação por `.env.example`.
- Separada a política de mascaramento de e-mail do valor específico do ambiente.
- Adicionadas salvaguardas para agentes de IA em operações Git destrutivas.
- Adicionado checklist de onboarding para projetos clonados.

### v1.0

- Versão inicial, destilada do documento histórico de configuração do ambiente Django.
