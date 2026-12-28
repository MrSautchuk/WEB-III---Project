# project_spec.md — Especificação do Projeto/Produto (PRD + TRD mínimo)

**Projeto:** Hub Central de Gestão e Integração de Marketplaces  
**Versão do modelo:** 3.4 (alinhada ao `agent_instructions_django.md` v3.4)  
**Versão deste documento:** 1.0 (27/12/2026), preenchida a partir do `regras_de_negocio.md` (que hoje inclui o antigo `requisitos.md`), dos ADRs e do código. As marcas **[PREENCHER]** que restam dependem de decisão da equipe  
**Ambiente:** WSL 2 (Ubuntu) em `~/projetos/django/hub_central_marketplaces/`  
**Diretriz superior:** `agent_instructions_django.md` (Doc ①)  
**Posição no padrão:** Documento ② de 4 — o **mínimo geral** do projeto/produto, ponto de partida para as especificidades do aplicativo. Os demais: ① `agent_instructions_django.md` (com o Anexo ①-A `cabeçalho de segurança.md`), ③ `dev_environment_guidelines.txt` e ④ `makesystemagent.md`; as decisões ficam no caderno `projeto/design/`.

---

## 0. Como Usar Este Documento

### 0.1. Papel

Este documento reúne:

- o **PRD** (Documento de Requisitos do Produto): visão, perfis, escopo, AppFlow, landing page e briefing de design (§1–§6);
- o **TRD mínimo do projeto** (Documento de Requisitos Técnicos): topologia, dados, autenticação, parâmetros e testes (§7–§11);
- a **governança** do projeto: Definition of Done, gatilhos de decisão (os ADRs ficam em `projeto/design/`) e changelog (§12–§14).

É um **modelo reutilizável**, já no lugar certo da pasta IDD (`projeto/`, Doc ① §0.4): substitua os `<placeholders>` e preencha as marcas **[PREENCHER]**. O texto em citação (`>`) é orientação e pode ser removido depois de preenchido.

### 0.2. O que NÃO repetir aqui

Tudo o que o Doc ① já define (ambiente, Git, baseline de segurança, mecanismos de RBAC, CSP, rate limit etc.) **não é copiado**. Aqui se registra apenas:

- o **valor** próprio do projeto (**[PREENCHER]**);
- a **exceção** justificada a uma regra do Doc ① (§10);
- o que depende de **produto, público, marca, dados ou negócio**.

Onde estiver **[PADRÃO]**, vale o Doc ① sem alteração.

### 0.3. Mapa de domínios deste documento

| Domínio | Seções | Conteúdo |
| :--- | :--- | :--- |
| **PRODUTO (PRD)** | §1–§6 | Visão e escopo; AppFlow e onboarding; landing e páginas públicas; briefing de design e tema; menus; perfis e matriz RBAC. |
| **PROJETO TÉCNICO (TRD mínimo)** | §7–§11 | Topologia; dados e identificadores; autenticação e integrações; parâmetros e exceções de segurança; testes. |
| **GOVERNANÇA** | §12–§14 | Definition of Done; gatilhos e índice de decisões (`projeto/design/`); changelog. |
| **ANEXOS** | A–C | Casca fina, `base.css` e context processor do tema; `.env.example`; checklist de preenchimento. |

### 0.4. Documentos do projeto

| Arquivo | Conteúdo |
| :--- | :--- |
| `project_spec.md` | Este documento. |
| `makesystemagent.md` | Doc ④: registro de cada alteração feita por agentes (regra RA-001), ponto de partida de cada sessão (Doc ① §7.8). |
| `projeto/design/` | Caderno de decisões: `readme.md` (índice) e `adr-nnn-*.md`, cada um com o que se decidiu, **o que foi ajustado e como foi programado** (Doc ① §7.9). |
| `regras_de_negocio.md` | **Exclusivo** de regras de negócio (RN), requisitos funcionais (RF), *user stories* e requisitos não funcionais (RNF). Nenhuma RN é duplicada neste documento. |
| `apps/<app>/README.md` | Documentação individual de cada app (Doc ① §9.3). |
| `architecture.md` · `database.md` · `api.md` · `testing.md` · `security.md` | Opcionais; só quando o conteúdo não couber aqui. |
| `arquitetura.md` | Arquitetura do sistema e modelo C4. |
| `decisoes.md` | Matriz resumida dos ADRs, para avaliação. A fonte da lista é `design/readme.md`. |
| `backlog/` | Anotações, diagramas e apresentações da equipe, sem valor normativo. |
| `manuais/manual-usuario.md` | Manual de operação para o lojista. |
| `planos/plano-motor-inteligencia-financeira.md` | Plano do motor de inteligência financeira. |
| `referencias/api-mercado-livre/` | Material de consulta da API do Mercado Livre. |

---

# PARTE I — DOMÍNIO: PRODUTO (PRD)

---

## 1. Visão e Escopo

### 1.1. Identificação

| Item | Valor |
| :--- | :--- |
| Nome do produto | Hub Central de Marketplaces |
| Descrição em uma frase | Painel multi-tenant que centraliza catálogo, preços, estoque e pedidos de lojas que vendem em vários marketplaces. |
| Cliente / patrocinador | Projeto acadêmico da FATEC Olímpia (Desenvolvimento Web III e ILP-037, 2026/2) |
| Público final | Pequenos e médios lojistas e gestores de e-commerce multicanal |
| Status | Em desenvolvimento |

### 1.2. Problema e objetivos

| Objetivo | Indicador de sucesso |
| :--- | :--- |
| Evitar ruptura de estoque entre canais | Venda em um canal baixa o estoque local e propaga o saldo aos demais |
| Evitar venda com prejuízo | Margem líquida projetada antes de ativar preço ou campanha |
| Isolar os dados de cada loja | Nenhum acesso entre lojas, comprovado por teste |
| Metas numéricas de uso | **[PREENCHER]** |

### 1.3. Perfis de usuário (visão de produto)

| Perfil | Interno/Externo | Objetivo principal | Canal |
| :--- | :-: | :--- | :--- |
| Desenvolvedor (`DEV`) | Interno | Provisionar lojas e manter a plataforma | Web |
| Administrador (`ADMIN`) | Interno à loja | Administrar usuários, integrações e conteúdo da loja | Web |
| Supervisor (`SUPERVISOR`) | Interno à loja | Operar catálogo, preços e sincronização | Web |
| Usuário (`USUARIO`) | Interno à loja | Consultar e registrar baixa pontual de estoque | Web |

> Os códigos, a ordem de privilégio e a matriz de permissões ficam na §6.

### 1.4. Escopo

| Dentro do escopo (versão atual) | Fora do escopo |
| :--- | :--- |
| Lojas, usuários e RBAC; catálogo e kits; contas de marketplace; anúncios; webhooks de venda e baixa de estoque; simulador financeiro; logs e auditoria; temas; API REST | Integração com ERP; conciliação financeira de repasses |

O Mercado Livre é o canal prioritário. Shopee, Magalu e Amazon têm classe de conector (ADR-005), com a integração real no backlog.

Premissas e restrições: política de IA da disciplina (cabeçalho em cada arquivo de código, ADR-021); repositório público; LGPD. Orçamento e prazo após a entrega acadêmica: **[PREENCHER]**.

### 1.5. Módulos (apps)

| App | Responsabilidade | Reutilizável? | Depende de | readme |
| :--- | :--- | :-: | :--- | :-: |
| `core` | Utilitários transversais: criptografia, resolvedor de tenant, MongoDB e testes de concorrência | Sim | — | ☑ |
| `accounts` | Catálogo de funcionalidades e matriz RBAC | Sim | `core`, `tenancy` | ☑ |
| `site` | Landing, visibilidade pública e temas | Sim | `core`, `tenancy` | ☑ |
| `tenancy` | Lojas, módulos por loja, perfis e gestão de usuários | Não | `core` | ☑ |
| `marketplaces` | Contas, OAuth, conectores, webhooks, logs de sincronização e **auditoria** | Não | `core`, `tenancy` | ☑ |
| `catalogo` | Categorias, produtos, estoque e histórico de preços | Não | `tenancy` | ☑ |
| `anuncios` | Anúncios, composição de kits e histórico de sincronização | Não | `catalogo`, `marketplaces` | ☑ |
| `pedidos` | Pedidos de venda, itens e baixa automática de estoque | Não | `catalogo`, `marketplaces` | ☑ |
| `financeiro` | Taxas, parâmetros por canal e simulador promocional | Não | `catalogo`, `tenancy` | ☑ |
| `mockar_dados` | Dados simulados; só desenvolvimento | Não | `core`, `tenancy` | ☑ |

O app `audit` do padrão não existe: a auditoria fica em `marketplaces.LogAuditoria`.

### 1.6. Requisitos funcionais

Resumo, com os IDs do `regras_de_negocio.md` (§9):

| ID | Módulo | Resumo (uma linha) |
| :--- | :--- | :--- |
| RF-01 | `tenancy` | Gestão de lojas (tenants) |
| RF-02 | `tenancy` | Gestão de usuários com uma loja e um papel |
| RF-03 | `catalogo` | Cadastro de categorias e produtos |
| RF-04 | `anuncios` | Publicação de anúncios no Mercado Livre |
| RF-05 | `catalogo` / `marketplaces` | Atualização de preços no marketplace |
| RF-06 | `pedidos` / `marketplaces` | Webhook de vendas |
| RF-07 | `pedidos` | Baixa automática de estoque após a venda |
| RF-08 | `marketplaces` | Propagação do saldo aos demais canais |
| RF-09 | `accounts` | Autenticação e acesso conforme o papel |
| RF-10 | `marketplaces` | Conexão OAuth com os marketplaces |
| RF-11 | `financeiro` | Simulador de viabilidade e margem |

### 1.7. Requisitos não funcionais do produto

| Tema | Meta |
| :--- | :--- |
| Desempenho | Resposta local em até 200 ms em condições normais (RNF-02; ainda não medido) |
| Disponibilidade | **[PREENCHER]** |
| Acessibilidade | WCAG 2.1 AA (sugerido) |
| Navegadores/dispositivos | **[PREENCHER]** |
| Idioma e fuso | `pt-br`, `America/Sao_Paulo` |
| Retenção de dados | **[PREENCHER]** (ver §8.6) |
| Cobertura de testes | Mínimo de 40% (RNF-03; `pyproject.toml`) |

### 1.8. Marcos e critérios de aceite

| Marco | Entrega | Critério de aceite |
| :--- | :--- | :--- |
| Sprint 1 | Base Django, modelos centrais e cadastros | Concluída |
| Sprint 2 | Integrações de marketplace, simulação e front-end | Concluída |
| Sprint 3 | API REST, JWT, testes e CI | `README.md`: em andamento |
| Sprint 4 | Deploy em nuvem e entrega final | **[PREENCHER]** |

---

## 2. AppFlow e Onboarding

### 2.1. AppFlow (mapa de navegação por jornada)

> O AppFlow deve ser desenvolvido para **cada produto**. Parta do esqueleto e adicione as jornadas de cada perfil.

```mermaid
flowchart LR
    V[Visitante] --> LP["Landing /"]
    LP --> LG[Login]
    LG -->|local ou OAuth| MV["Verificar ou cadastrar 2FA (todos)"]
    MV --> TS{"Deve trocar a senha?"}
    TS -->|sim| TR[Trocar senha]
    TS -->|não| H[Home do perfil]
    TR --> H
    LG --> RP["Esqueci minha senha: Modo A por e-mail ou instruções do Modo B"]
    H --> M1["<Módulo 1>"]
    H --> M2["<Módulo 2>"]
    H --> PF["Meu Perfil / Segurança da conta"]
```

| Jornada | Perfil | Entrada | Passos principais | Saída | Rotas |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Entrar | Todos | `/auth/login/` | Usuário e senha → painel | Painel da loja | `login`, `home` |
| Cadastrar produto | Conforme a matriz (§6.3) | Produtos | Formulário → validação → gravação | Detalhe do produto | `produto_list`, `produto_create`, `produto_detail` |
| Conectar conta do Mercado Livre | `ADMIN`, `DEV` | Canais / Contas | Nova conta → autorização OAuth → callback | Conta conectada | `conta_marketplace_create`, `mercadolivre_autorizar`, `mercadolivre_callback` |
| Publicar e sincronizar anúncio | `SUPERVISOR`, `ADMIN`, `DEV` | Anúncios | Composição → revisão → envio | Status da sincronização | `anuncio_create`, `anuncio_detail`, `anuncio_sincronizar` |
| Receber venda | Sistema | Webhook | Validação → pedido → baixa atômica → propagação | Pedido registrado | `webhook_global`, `webhook_individual` |
| Simular campanha | `SUPERVISOR`, `ADMIN`, `DEV` | Precificação | Produto e canal → margem projetada | Decisão de preço | `simulador_promocional` |

### 2.2. Onboarding de navegação

Apresenta ao usuário, no primeiro acesso, onde estão as funções do seu perfil.

| Perfil | Gatilho | Passos (ex.: tour da NAVBAR, painel inicial, primeira ação) | Saída |
| :--- | :--- | :--- | :--- |
| **[PREENCHER]** | Primeiro login | | Marcado como concluído por usuário |

Requisitos: pode ser pulado e reaberto; acessível por teclado; **não bloqueia** tarefas; o conteúdo respeita o RBAC (só mostra o que o perfil pode usar); JavaScript em arquivo estático (compatível com a CSP, Doc ① §14).

### 2.3. Estados e feedback

Padronizar estados vazio, carregando, erro e sucesso. Mensagens ao usuário via `django.contrib.messages` (ver `MESSAGE_TAGS`, Anexo A).

---

## 3. Landing Page e Páginas Públicas

### 3.1. Papel

Página institucional na rota raiz `/`, **antes do login** (Doc ① §11.1). Apresenta o produto, seus benefícios e características, e conduz ao botão **Login**. Sua exibição é **controlada pelo RBAC** (`site.visibilidade_publica`): com a visibilidade ativa, `/` é a landing; desativada, `/` é a tela de login.

### 3.2. Estrutura

| Seção | Conteúdo | Obrigatória |
| :--- | :--- | :-: |
| Hero | Proposta de valor + botão Login destacado | Sim |
| Apresentação do produto | O que é e para quem | Sim |
| Benefícios | **[PREENCHER]** | Sim |
| Características / Como funciona | **[PREENCHER]** | Sim |
| Credibilidade | Instituição, parceiros, números | Opcional |
| Perguntas frequentes | **[PREENCHER]** | Opcional |
| Chamada final | Botão Login | Sim |
| Rodapé | Contato, institucional, política de privacidade (LGPD) | Sim |

### 3.3. Tom e conteúdo

Tom de voz: **[PREENCHER]** (ex.: sério e acolhedor para serviço público). Texto dos títulos, benefícios e chamadas: **[PREENCHER]**.

### 3.4. Requisitos técnicos

- Acessível sem autenticação e sem dados privados; quando a visibilidade estiver desativada, as páginas controláveis respondem `404`.
- Sem `style=`/`onclick=` inline; CSS/JS estáticos; compatível com a CSP.
- `title`, `meta description` e Open Graph.
- Responsiva e leve; imagens com `alt`.

### 3.5. Visibilidade das páginas públicas

Mecanismo no Doc ① §11.1.

| Item | Valor |
| :--- | :--- |
| Estado inicial da visibilidade | Ativa **[PADRÃO]** / outro: **[PREENCHER]** |
| Páginas públicas controláveis | Landing; apresentação; institucional; perguntas frequentes **[PREENCHER]** |
| Controle | Interruptor geral e, opcionalmente, *flag* por página **[PREENCHER]** |
| Sempre acessíveis (não controláveis) | Login, recuperação de senha, páginas de erro, política de privacidade/termos |
| Autenticado em `/` | Visibilidade ativa: landing com "Ir para o sistema"; desativada: home do perfil **[PADRÃO]** |
| Páginas ocultas respondem | `404` **[PADRÃO]** |
| Escopo da configuração | Global, com configuração opcional por loja |
| Quem altera | Só o `DEV`, porque vale para o sistema inteiro (ADR 025) |

---

## 4. Briefing de Design (UI/UX)

### 4.1. Identidade

| Item | Valor |
| :--- | :--- |
| Nome e logotipo | Hub Central de Marketplaces; logotipo: **[PREENCHER]** |
| Personalidade da marca | **[PREENCHER]** |
| Referências visuais | **[PREENCHER]** |

### 4.2. Tema do produto

> O **mecanismo** (dez modelos, seis tons, quatro cores, tela de escolha e eixos de estilo) está no Doc ① §11.5 a §11.12. Aqui o produto escolhe o que usa. Decisão: ADR 024.

| Item | Valor |
| :--- | :--- |
| Modelos habilitados | Todos, de T01 a T10, nos seis tons |
| Tema padrão | **T10 no tom Escuro** (`MODELO_PADRAO` e `TOM_PADRAO` em `apps/site/utils_tema.py`) |
| Cores padrão do T10 | Fundos `#5E7FBF` · Destaques `#2F7BFF`. Escritas e Barras são calculadas |
| Cor de marca obrigatória? | Não. O azul é o ponto de partida; cada loja pode escolher outro tema |
| T10 Outro | Habilitado, com todas as paletas sugeridas |
| Eixos de estilo padrão | Raio suave · sombra suave · densidade confortável · movimento discreto · tipografia sans · ícones em contorno |
| Quem altera o tema | `site.tema_editar`: `ADMIN`, só o da própria loja, e `DEV` |
| Escopo da configuração | Por loja; sem escolha, vale o tema geral e, sem ele, o padrão acima |
| Preferência pessoal | Claro, Escuro ou o tom da loja, só para a própria pessoa |
| Restaurar padrão | Volta ao tema padrão e às cores definidos acima |

Contraste mínimo, regras de derivação e validação: Doc ① §11.7. Os tokens ficam em `/tema.css` e o fallback em `static/css/base.css` (Anexo A).

### 4.3. Tipografia

Por padrão, a pilha de fontes **do sistema** definida pelo modelo (Doc ① §11.10). Fonte de marca externa (ex.: Google Fonts) é **exceção**: o host entra na CSP e é registrado na §10.2.

| Item | Valor |
| :--- | :--- |
| Fonte de marca | Não / **[PREENCHER]** |
| Escala | h1…h6, corpo, `small` **[PREENCHER]** |

### 4.4. Componentes e semântica

| Componente | Classe / Padrão | Utilização obrigatória |
| :--- | :--- | :--- |
| Botão de confirmação | `btn btn-success` | Salvar, gravar, submeter. |
| Botão de cancelamento | `btn btn-danger` | Cancelar edição, excluir. |
| Botão neutro / retorno | `btn btn-outline-secondary` | Voltar, limpar filtros. |
| Botão de ação / novo | `btn btn-primary` | Novo cadastro, exportar, ações de toolbar. |
| Entradas | `.form-control`, `.form-select` | Campos de formulário. |
| Container de telas | `card` + `card-body` | Formulários e tabelas. |
| Status | `badge` com cor semântica | Estados de fluxo. |
| Excluir/alterar estado | Formulário POST com `{% csrf_token %}` | Nunca link GET. |

As cores de cada classe de botão vêm dos tokens do tema (Doc ① §11.7). Páginas de domínio **não** usam cor fixa nem estilo próprio.

### 4.5. Layout e informação progressiva

Casca: **navbar + toolbar + conteúdo + rodapé** (herdada de `base.html`).

Padrão opcional de informação progressiva em níveis, para listagens ricas:

1. Lista principal limpa e objetiva.
2. Seta de expansão in-line para conferência rápida, sem perder a posição de rolagem.
3. Botão "Detalhes" abrindo **Offcanvas** lateral (35% a 45% da tela) com abas e menu contextual "Mais Ações".
4. Opção "Ver completo", abrindo a página dedicada com o dossiê integral.

Adotado neste projeto? **[PREENCHER: sim/não]**

**Layout padrão por tipo de página.** Variantes e descrições: Doc ① §11.11. O padrão sai do modelo escolhido na §4.2; preencha apenas se o produto fixar outra variante.

| Tipo de página | Variante padrão do produto | Observações |
| :--- | :--- | :--- |
| Casca autenticada | `topo` (`layouts/shell/topo.html`) | Única variante implementada |
| Landing/apresentação | **[PREENCHER]** | |
| Login | **[PREENCHER]** | A ordem do formulário é fixa (Doc ① §16.2). |
| Lista/relatório | **[PREENCHER]** | Visão adicional (ex.: kanban, alternável com a tabela): **[PREENCHER]** |
| Formulário | **[PREENCHER]** | |
| Detalhe/dossiê | **[PREENCHER]** | |
| Painel | **[PREENCHER]** | |
| Erro / estado vazio | **[PREENCHER]** | |

### 4.6. Telas-chave

| Tela | Perfil | Rota (`name`) | Componentes principais | Observações |
| :--- | :--- | :--- | :--- | :--- |
| Login | Visitante | `accounts:login` | Formulário na ordem do Doc ① §16.2: Usuário/e-mail → Senha → (Lembrar-me) → **Entrar** → *Esqueci minha senha* → "ou" e login social → cadastro | Link "Esqueci minha senha" **abaixo** do botão Entrar |
| Verificar 2FA | Autenticado pela senha | `accounts:mfa_verificar` | Código de 6 dígitos ou código de recuperação | Doc ① §16.5 |
| Cadastrar 2FA | Todo usuário no primeiro login (2FA obrigatória para todos) | `accounts:mfa_cadastrar` | QR code (SVG) + chave em texto + confirmação por código | Segredo nunca reexibido |
| Códigos de recuperação | Titular | `accounts:mfa_codigos` | 10 códigos exibidos uma vez | `Cache-Control: no-store` |
| Trocar senha (obrigatória ou voluntária) | Titular | `accounts:senha_trocar` | Senha atual (ou temporária) → nova → confirmação | Bloqueia o resto do sistema enquanto `deve_trocar_senha` |
| Recuperar senha (Modo A) | Visitante | Views nativas de *password reset* | E-mail → resposta neutra → link de uso único | Só com Modo A habilitado (§9.2) |
| Instruções do Modo B | Visitante | **[PREENCHER]** | A quem recorrer, sem formulário | Quando o Modo A estiver desabilitado |
| Redefinir senha de usuário (Modo B) | `accounts.redefinir_senha` | **[PREENCHER]** | Busca do usuário → confirmação → senha temporária exibida **uma vez** | Alvo de nível igual ou inferior |
| Retomar sessão | Titular, com a sessão bloqueada por inatividade | `accounts:retomar` | Senha + Sair | Doc ① §16.8 |
| Segurança do acesso | `accounts.politica_acesso` | **[PREENCHER]** | Tempo máximo de login e inatividade (1–7200 min) | Doc ① §16.8 |
| Segurança da conta | Titular | **[PREENCHER]** | Trocar senha, 2FA, códigos de recuperação, encerrar outras sessões | Dropdown do perfil |
| **[PREENCHER]** | | | | |

### 4.7. Acessibilidade e responsividade

Mobile-first; foco visível; rótulos em todos os campos; navegação por teclado; alvos de toque adequados; sem informação transmitida só por cor.

### 4.8. Páginas de erro

Kit de erros criado **no início do projeto**, antes da primeira funcionalidade de domínio (Doc ① §20.2). **Autenticação ≠ autorização:** `401` = não se sabe quem é; `403` = sabe-se quem é, mas falta a funcionalidade; `404` = o objeto não existe **ou** está fora do escopo do usuário (Doc ① §17.2).

O destino de cada erro é **configuração** (`ERROS_DESTINO`, Doc ① §20.5): `pagina:<rota>` mostra a página do erro com a ação para a rota; `redirecionar:<rota>` leva à rota. Só rotas internas nomeadas; o destino depende do código e do público, **nunca do objeto pedido**. API responde sempre JSON.

| Erro | Mensagem e tom | Destino — anônimo | Destino — autenticado | Ação sugerida |
| :--- | :--- | :--- | :--- | :--- |
| 400 / CSRF | "Não foi possível entender o pedido" / "A página expirou" | Página | Página | Recarregar a página |
| 401 | "Entre para continuar" (usada se o destino virar página; na API, JSON) | `redirecionar:login` (com `next`) | — | Entrar |
| 403 | Sem permissão para a página | `pagina:site:raiz` | `pagina:home` | Voltar; solicitar acesso |
| 404 | Página não encontrada | `pagina:site:raiz` | `pagina:home` | Voltar ao início |
| 429 | "Muitas tentativas", com o tempo de espera | `pagina:site:raiz` | `pagina:home` | Aguardar (`Retry-After`) |
| 500 | "Algo deu errado do nosso lado" (sem banco nem sessão, só `erros.css`) | Página fixa | Página fixa | Tentar novamente mais tarde |

Destinos editáveis como dado por `site.paginas_erro` (Doc ① §20.5, item 7): **não**; ficam em `hub/settings.py`.

### 4.9. Implementação base

Casca fina `templates/base.html`, variantes em `templates/layouts/`, componentes em `templates/componentes/`, `static/css/base.css` e a rota `/tema.css`: **Anexo A**.

---

## 5. Navegação e Menus (NAVBAR)

Regras do Doc ① §11.2: toda função de usuário tem item de menu **na aplicação** (o Django Admin é só backoffice); menus agrupados por assunto e funções correlatas; visibilidade vinda do RBAC.

**NAVBAR pública:** marca + botão **Login** destacado no canto superior direito.  
**NAVBAR autenticada:** menus por grupo + nome/avatar + notificações com badge + dropdown (`Meu Perfil`, `Configurações`, `Sair` via POST).

| Grupo de menu | Item | Rota (`name`) | Funcionalidade RBAC | Perfis |
| :--- | :--- | :--- | :--- | :--- |
| Painel | Início | `home` | Autenticação | Todos |
| Lojas | Lojas | `loja_list` | `tenancy.loja_ver` | 4 |
| Catálogo | Produtos | `produto_list` | `catalogo.produto_ver` | Todos |
| Catálogo | Categorias | `categoria_list` | `catalogo.produto_ver` | Todos |
| Marketplaces | Canais / Contas | `canal_list` | `marketplaces.conector_ver` | 1, 3, 4 |
| Marketplaces | Anúncios | `anuncio_list` | `anuncios.anuncio_ver` | Todos |
| Marketplaces | Estoque a confirmar | `anuncio_envio_list` | `marketplaces.sincronizar_manual` | 1, 3, 4 |
| Pedidos | Pedidos | `pedido_list` | `pedidos.pedido_ver` | Todos |
| Catálogo | Estoque Virtual (com o módulo ligado na loja) | `estoque_virtual_list` | `catalogo.estoque_virtual` | 3, 4 |
| Precificação | Simulador Promocional | `simulador_promocional` | `financeiro.simulador_acessar` | 1, 3, 4 |
| Precificação | Taxas das Lojas | `taxas_loja_list` | `financeiro.taxas_editar` | 3, 4 |
| Precificação | Parâmetros dos Canais | `parametro_canal_list` | `financeiro.parametros_canais` | 3, 4 |
| Logs | Logs de Integração | `log_sincronizacao_list` | `core.logs_ver` | Todos |
| Logs | Logs de Auditoria | `log_auditoria_list` | `core.auditoria_ver` | 1, 3, 4 |
| Administração | Usuários | `usuario_list` | Papel (sem chave na matriz) | 1 (só consulta), 3, 4 |
| Administração | Matriz RBAC | `accounts:matriz` | `accounts.matriz` | 3 (só consulta), 4 |
| Administração | Aparência (tema) | `site:aparencia` | `site.tema_editar` | 3, 4 (delegável) |
| Administração | Visibilidade pública | `site:visibilidade` (tela ainda não criada) | `site.visibilidade_publica` | 4 (não delegável) |
| Administração | Usuários (redefinir senha, revogar 2FA) | **[PREENCHER]** | `accounts.redefinir_senha` | 3, 4 (delegável) |
| Administração | Segurança do acesso | **[PREENCHER]** | `accounts.politica_acesso` | 4 (geral) |
| Administração | Páginas de erro (se editável) | **[PREENCHER]** | `site.paginas_erro` | 4 (geral) |
| Dropdown do perfil | Segurança da conta | **[PREENCHER]** | Titular (só autenticação) | Todos |

O menu segue a matriz RBAC e os módulos ativos da loja (`templates/layouts/shell/topo.html`). A coluna Perfis mostra o padrão da matriz, salvo indicação.

---

## 6. Perfis, Autorização e Matriz RBAC do Projeto

### 6.1. Perfis

Mecanismo no Doc ① §17.4. O número identifica o **grupo**; a **ordem de privilégio** é declarada na coluna própria (1 = maior).

| Grupo | Nome | Ordem de privilégio | Escopo de dados | Observações |
| :-: | :--- | :-: | :--- | :--- |
| 0 | Usuário (`USUARIO`) | 4 | Própria loja | |
| 1 | Supervisor (`SUPERVISOR`) | 3 | Própria loja | |
| 2 | — | — | — | Não usado neste projeto |
| 3 | Administrador (`ADMIN`) | 2 | Própria loja | Não cria `ADMIN` nem `DEV` |
| 4 | Desenvolvedor (`DEV`) | 1 | Todas as lojas | Único perfil sem loja vinculada |

**Escopo da atribuição e superadministrador** (relevante se o modo de tenancy não for `single`, §8.8): padrão = superadministrador é o grupo 4 com escopo global; o Administrador atua só no seu tenant. Decisão do produto: **[PADRÃO]** (RN-07 e RN-08 do `regras_de_negocio.md`).

### 6.2. Usuários externos

Usuários fora da escala interna (cidadão, cliente, paciente etc.): não existem neste projeto. Padrão: perfil externo/portal, com escopo restrito aos **próprios** dados, página individual para consulta e nenhuma visibilidade da matriz.

### 6.3. Matriz de funcionalidades

Parâmetros globais: valem para **todas as lojas**. Estado em 27/12/2026, gerado de `apps/accounts/rbac.py` e conferido com o banco local, sem diferenças.

- **Ligado:** o perfil tem a permissão.
- **Desligado:** não tem, mas o DEV pode ligar na tela da matriz.
- **Bloqueado:** não tem, e a matriz não consegue ligar (teto fixo).
- **DEV:** sempre ligado; não pode ser desligado.

| Módulo | Permissão | Código | `USUARIO` (0) | `SUPERVISOR` (1) | `ADMIN` (3) | `DEV` (4) |
| :--- | :--- | :--- | :-: | :-: | :-: | :-: |
| Aparência & Identidade Visual | Personalizar Tema & Cores | `site.tema_editar` | Desligado | Desligado | Ligado | Ligado |
| Aparência & Identidade Visual | Visibilidade Pública | `site.visibilidade_publica` | Bloqueado | Bloqueado | Bloqueado | Ligado |
| Governança & Identidade | Matriz RBAC | `accounts.matriz` | Bloqueado | Bloqueado | Ligado | Ligado |
| Governança & Identidade | Atribuir Perfis Hierárquicos | `accounts.atribuir_perfis` | Bloqueado | Bloqueado | Ligado | Ligado |
| Governança & Identidade | Redefinir Credenciais de Acesso | `accounts.alterar_senha` | Bloqueado | Bloqueado | Ligado | Ligado |
| Governança & Identidade | Segurança do Acesso | `accounts.politica_acesso` | Bloqueado | Bloqueado | Bloqueado | Ligado |
| Tenancy (Lojas) | Consultar Lojas | `tenancy.loja_ver` | Bloqueado | Bloqueado | Bloqueado | Ligado |
| Tenancy (Lojas) | Cadastrar Novas Lojas | `tenancy.loja_criar` | Bloqueado | Bloqueado | Bloqueado | Ligado |
| Tenancy (Lojas) | Configurar Parâmetros de Lojas | `tenancy.loja_editar` | Bloqueado | Bloqueado | Bloqueado | Ligado |
| Catálogo & Estoque | Gerenciar Categorias | `catalogo.categoria_gerenciar` | Ligado | Ligado | Ligado | Ligado |
| Catálogo & Estoque | Visualizar Produtos & Custos | `catalogo.produto_ver` | Ligado | Ligado | Ligado | Ligado |
| Catálogo & Estoque | Cadastrar Produtos | `catalogo.produto_criar` | Ligado | Ligado | Ligado | Ligado |
| Catálogo & Estoque | Editar Produtos & Preços | `catalogo.produto_editar` | Ligado | Ligado | Ligado | Ligado |
| Catálogo & Estoque | Excluir Produtos | `catalogo.produto_excluir` | Bloqueado | Ligado | Ligado | Ligado |
| Catálogo & Estoque | Definir Estoque Virtual | `catalogo.estoque_virtual` | Bloqueado | Bloqueado | Ligado | Ligado |
| Marketplaces & Conectores | Visualizar Canais Integrados | `marketplaces.conector_ver` | Desligado | Ligado | Ligado | Ligado |
| Marketplaces & Conectores | Configurar Credenciais & Conectores | `marketplaces.conector_configurar` | Bloqueado | Bloqueado | Ligado | Ligado |
| Marketplaces & Conectores | Disparar Sincronização Manual | `marketplaces.sincronizar_manual` | Bloqueado | Ligado | Ligado | Ligado |
| Anúncios | Consultar Anúncios & SKUs | `anuncios.anuncio_ver` | Ligado | Ligado | Ligado | Ligado |
| Anúncios | Publicar e Gerenciar Anúncios | `anuncios.anuncio_publicar` | Bloqueado | Ligado | Ligado | Ligado |
| Anúncios | Ajustar Precificação nos Canais | `anuncios.preco_ajustar` | Bloqueado | Ligado | Ligado | Ligado |
| Pedidos & Expedição | Visualizar Pedidos & Vendas | `pedidos.pedido_ver` | Ligado | Ligado | Ligado | Ligado |
| Pedidos & Expedição | Registrar Baixa Pontual de Estoque | `pedidos.pedido_baixar_estoque` | Ligado | Ligado | Ligado | Ligado |
| Pedidos & Expedição | Decidir Pedidos Retidos | `pedidos.retido_decidir` | Bloqueado | Ligado | Ligado | Ligado |
| Precificação & Parâmetros Financeiros | Acessar Simulador Financeiro | `financeiro.simulador_acessar` | Desligado | Ligado | Ligado | Ligado |
| Precificação & Parâmetros Financeiros | Configurar Taxas das Lojas | `financeiro.taxas_editar` | Desligado | Desligado | Ligado | Ligado |
| Precificação & Parâmetros Financeiros | Configurar Parâmetros dos Marketplaces | `financeiro.parametros_canais` | Desligado | Desligado | Ligado | Ligado |
| Telemetria, Logs e Ferramentas | Consultar Logs de Integração | `core.logs_ver` | Ligado | Ligado | Ligado | Ligado |
| Telemetria, Logs e Ferramentas | Consultar Logs de Auditoria | `core.auditoria_ver` | Desligado | Ligado | Ligado | Ligado |
| Telemetria, Logs e Ferramentas | Gerador de Dados Mock | `core.mockar_dados` | Bloqueado | Bloqueado | Bloqueado | Ligado |
| Telemetria, Logs e Ferramentas | Painel e Execução de Testes | `core.testes_executar` | Bloqueado | Bloqueado | Bloqueado | Ligado |

Total de 31 permissões. Ligadas: `USUARIO` 8, `SUPERVISOR` 16, `ADMIN` 24, `DEV` 31.

**Regras fixas, sem chave na matriz:**

| Ação | `USUARIO` (0) | `SUPERVISOR` (1) | `ADMIN` (3) | `DEV` (4) |
| :--- | :-: | :-: | :-: | :-: |
| Alterar a matriz RBAC (`accounts.matriz` só permite consultar) | Não | Não | Não | Sim |
| Ver a lista de usuários | Não | Sim | Sim | Sim |
| Alterar o preço do produto (RN-09) | Não | Sim | Sim | Sim |
| Fazer ajuste geral de estoque (RN-09; exige também `catalogo.produto_editar`) | Não | Sim | Sim | Sim |
| Excluir categoria (exige também `catalogo.categoria_gerenciar`) | Não | Sim | Sim | Sim |
| Criar ou editar `ADMIN` e atribuir o papel `DEV` | Não | Não | Não | Sim |
| Acessar dados de outra loja | Não | Não | Não | Sim |

**Prevista no Doc ①, ainda sem código:** `site.paginas_erro`. A `accounts.redefinir_senha` do padrão corresponde hoje à `accounts.alterar_senha`.

**Manutenção:** o banco guarda os ajustes, e cada ambiente tem o seu. Toda mudança definitiva feita na matriz deve ser registrada aqui e em `apps/accounts/rbac.py`.

**Como a matriz é aplicada:** o servidor confere a permissão em cada tela, e menus e botões seguem a mesma decisão (variável `rbac` nos templates). `apps/accounts/test_matriz.py` retira e devolve cada permissão e falha se uma nova ficar sem efeito.

**Teto fixo** (`TETO_FUNCIONALIDADES`): a matriz pode restringir qualquer perfil, exceto o DEV, mas não concede acima destes limites:

| Só pode ser concedida a | Funcionalidades |
| :--- | :--- |
| DEV | `site.visibilidade_publica`, `accounts.politica_acesso`, `tenancy.loja_*`, `core.mockar_dados`, `core.testes_executar` |
| ADMIN e DEV | `accounts.matriz`, `accounts.atribuir_perfis`, `accounts.alterar_senha`, `marketplaces.conector_configurar`, `catalogo.estoque_virtual` |
| SUPERVISOR, ADMIN e DEV | `catalogo.produto_excluir`, `pedidos.retido_decidir`, `anuncios.anuncio_publicar`, `anuncios.preco_ajustar`, `marketplaces.sincronizar_manual` |

A matriz também não altera a separação entre lojas nem permite ao `USUARIO` mudar preço ou fazer ajuste geral de estoque (RN-09).

**Limites conhecidos:**

- A matriz é global: toda mudança vale para todas as lojas. Por isso, só o DEV altera.
- `site.visibilidade_publica` ainda não tem tela.
- O que vale para todas as lojas é exclusivo do DEV enquanto não houver RBAC por tenant (ADR 025).
- A lista de usuários segue o papel (SUPERVISOR, ADMIN e DEV), sem chave na matriz.

**Nível da matriz: sistema — só o DEV altera (DP-09):**

- **Regra:** a matriz deste projeto é de sistema. Pelo Doc ① §17.6, só o DEV altera, e o ADMIN consulta. Era uma exceção deste projeto e passou a ser a regra do padrão v3.4.
- **Motivo:** a matriz é única para todas as lojas, então a mudança do ADMIN de uma afetaria as demais. Além disso, o ADMIN poderia religar para si uma permissão retirada.
- **Condição para mudar:** para dar esse controle ao ADMIN, é necessário **antes desenvolver o RBAC por tenant**: regras gravadas por loja sobre um padrão do DEV, com migração, tela e testes de isolamento, e uma trava para o ADMIN não ampliar as próprias permissões. Até lá, não liberar a edição.

**Alternativa preferida — novo nível de usuário:** se uma loja precisar de um perfil com outras permissões, basta criar um nível novo, sem desenvolver o RBAC por tenant. O DEV define as permissões na matriz e mantém o controle e a conformidade. O nível existe para todas as lojas, mas só tem efeito para quem o receber. Exige código, não só cadastro:

- papel novo em `PapelUsuarioEnum` e em `apps/accounts/rbac.py` (grupo, coluna, padrões e teto); o grupo 2 está livre;
- lugar na ordem de privilégio (§6.1), quem pode atribuí-lo e as regras fixas de `apps/tenancy/permissions.py`;
- migração das opções do campo `papel` e testes.

O RBAC por tenant só se justifica se as lojas precisarem de permissões diferentes para o **mesmo** perfil ou se o próprio ADMIN tiver de administrá-las.

### 6.4. Elevação e segregação de funções

Regras de elevação e de edição da matriz: **[PADRÃO]** (Doc ① §17.4), e a edição é exclusiva do DEV (§6.3).

Segregação específica do produto (o que cada perfil operacional **não** pode acessar): **[PREENCHER]**.

### 6.5. Política de respostas por classe de recurso

| Recurso | Identificador | Resposta ao não autorizado | Justificativa |
| :--- | :--- | :-: | :--- |
| **[PREENCHER]** (ex.: registro privado de outro usuário) | UUID | `404` | Evita enumeração. |
| **[PREENCHER]** (ex.: tela de configuração global) | — | `403` | Existência conhecida. |

### 6.6. Revisão IDOR / BOLA

Bateria obrigatória do Doc ① §17.7: fixture A1/A2/A3/B1/S, **catálogo de segregação** (toda rota com UUID), sentinela de rotas e sentinela de autorização. Em multi-tenant, a bateria roda também **entre tenants** (A × B).

| Recurso / rota (`name`) | Escopo permitido | Queryset escopado? | No catálogo de segregação? | Teste entre tenants? |
| :--- | :--- | :-: | :-: | :-: |
| Todas as rotas com UUID (`SeparacaoEntreLojasTests.CATALOGO`, em `apps/core/test_rotas.py`) | Própria loja; `DEV`, todas | ☑ | ☑ | ☑ |
| `loja_detail_uuid`, `loja_update_uuid`, `loja_modulos_uuid` | Só `DEV` | N/A | ☑ (`SO_DEV`) | ☑ |

Registro de outra loja responde `404`, igual a inexistente. `403` fica para quem enxerga o registro, mas não pode fazer a ação.

**Login por padrão:** toda rota exige login (`LoginRequiredMiddleware`). A rota pública declara `@login_not_required` e entra em `PUBLICAS`, em `apps/core/test_rotas.py`:

| Rota pública | Motivo |
| :--- | :--- |
| `/` e `/apresentacao/` | Página de apresentação; visitante só a vê com a visibilidade pública ligada |
| `tema.css` e arquivos estáticos | Visual da apresentação e do login |
| Entrar, sair e recuperar a senha | A pessoa ainda não entrou, ou a sessão já expirou |
| Webhooks dos marketplaces | Quem chama é o marketplace; vale a assinatura ou a confirmação na API dele |
| `/seguranca/relatorios/csp/` | O navegador envia sem login; só grava no log, com limite de envios |

Rota sem permissão na matriz, por valer para qualquer perfil (conta própria, painel, documentação da API), entra em `SO_LOGIN`, no mesmo arquivo.

**Exceções do catálogo** (`EXCECOES`: rota com UUID pública por desenho, ex.: link de convite assinado):

| Rota | Por que é pública | Proteção que substitui o escopo |
| :--- | :--- | :--- |
| `webhook_individual` | O marketplace envia o aviso para o endereço da conta | Assinatura ou confirmação do pedido na API do canal |

**Entradas que recebem LNLN** (`LNLN_ENTRADAS`, Doc ① §17.7). O código vai no corpo da requisição, nunca na rota:

| Entrada (`name`) | Entidade | Escopo permitido | Testes 39 e 40? |
| :--- | :--- | :--- | :-: |
| `buscar_codigo` (`/codigos/buscar/`) | Todas as do §8.2; o código informa qual | O da página de destino: permissão da matriz, módulo ativo e loja da pessoa (`ENTRADAS`, em `apps/core/views_codigo.py`) | ☑ |

**Rotas com parâmetro de texto que não é LNLN** (`ROTAS_DE_TEXTO`, ex.: slug de página, token de recuperação de senha):

| Rota | O que o texto é |
| :--- | :--- |
| `loja_detail`, `loja_update`, `loja_modulos` | Nome da loja no endereço (`slug`), só para o `DEV` |
| `password_reset_confirm` | Usuário e token do link de recuperação de senha |
| `webhook_global`, `webhook_individual`, `webhook_mercadolivre_slug` | Canal do marketplace |
| Arquivos estáticos | Caminho do arquivo |

---

# PARTE II — DOMÍNIO: PROJETO TÉCNICO (TRD MÍNIMO)

---

## 7. Topologia e Estrutura de Arquivos

Arquitetura **modular** (Doc ① §9): `apps/` com apps desacopladas; templates globais com **casca fina e variantes**, e estáticos na raiz. Toda a documentação fica na pasta IDD, separada do código (Doc ① §0.4).

```text
~/projetos/django/<nome_do_projeto>/
├── .venv/                   # Ambiente virtual (ignorado no Git)
├── .env                     # Credenciais locais (ignorado no Git)
├── .env.example             # Nomes das variáveis, sem valores
├── .gitignore               # .venv/, .env, *.pyc, __pycache__/, *.log, .DS_Store, media/, staticfiles/ (+ db.sqlite3 se SQLite local; Doc ① §4.7)
├── requirements.txt         # Dependências de produção (Doc ① §3.2)
├── requirements.dev.txt     # Só desenvolvimento; começa com -r requirements.txt
├── tipos.json               # Registro de tipos do LNLN: versionado, nunca editado à mão (Doc ① §10.4)
├── libs/lnln/               # Motor do LNLN: lnln.py, registro.py e license, copiados sem alteração
├── manage.py
├── AGENTS.md                # Aponta para a pasta IDD (Doc ① §0.4)
├── idd_vX.Y/                # Documentação; a versão do padrão está no nome
│   ├── readme.md
│   ├── padrao/              # Docs ①, ①-A e ③, lnln/ e temas/: não editar no projeto
│   └── projeto/
│       ├── project_spec.md      # Este documento (Doc ②)
│       ├── makesystemagent.md   # Doc ④: registro de alterações por agentes (RA-001)
│       ├── regras_de_negocio.md # RF/RN/RNF e user stories
│       ├── backlog/             # Material de apoio da equipe
│       └── design/              # Caderno de decisões: readme.md (índice) + adr-nnn-*.md (Doc ① §7.9)
│
├── templates/
│   ├── base.html            # Casca fina: {% extends shell_template %} (Anexo A)
│   ├── layouts/             # Variantes de layout (Doc ① §11.11)
│   │   ├── _assets.html     # Links de CSS: Bootstrap, base.css, /tema.css
│   │   ├── shell/           # topo · lateral · lateral_recolhivel
│   │   ├── landing/         # hero_centralizado · hero_dividido · faixas
│   │   ├── login/           # cartao · dividido · coluna
│   │   └── lista/ · formulario/ · detalhe/ · painel/ · erro/
│   ├── componentes/         # Lista, formulário, detalhe, cartão, painel (uma implementação por variante)
│   ├── partials/            # _navbar_menus.html, _messages.html
│   └── 400.html · 401.html · 403.html · 403_csrf.html · 404.html · 429.html · 500.html   # kit de erros (Doc ① §20.2)
│
├── static/
│   ├── css/base.css         # Estrutura; consome tokens (fallback = tema Profissional)
│   └── js/                  # app.js, validacao.js, onboarding.js, seletor-cor.js, tema-preview.js (sem JS inline)
│
├── <pacote_de_config>/      # Módulo gerado pelo startproject
│   ├── settings.py          # django-environ; baseline do Doc ① §12 e Anexo ①-A; ERROS_DESTINO; limites de entrada
│   ├── urls.py              # Rotas centrais, handlers de erro
│   ├── asgi.py
│   └── wsgi.py
│
└── apps/
    ├── __init__.py
    ├── core/                # Cripto, UUIDModel, tenant, erros.py (kit e destinos), ratelimit.py, limites.py,
    │                        # rede.py, codigos.py e busca_codigo.py (LNLN),
    │                        # arquivos.py (ZIP seguro), cookies.py, middleware de cabeçalhos, testes/ (segregação, paridade)
    ├── accounts/            # Usuário (UUID), RBAC, login, 2FA (totp.py), recuperação A/B, senha temporária,
    │                        # troca obrigatória, PoliticaAcesso, SessaoSeguraMiddleware, signals.py, servicos.py
    ├── audit/               # Histórico auditável
    ├── site/                # Landing, institucional, tema (ConfigTema), visibilidade pública, /tema.css
    └── <dominio>/           # App(s) do produto
        ├── migrations/
        ├── admin.py · apps.py · forms.py · models.py · services.py
        ├── urls.py · views.py · tests.py (ou tests/)
        ├── templates/<dominio>/
        ├── static/<dominio>/
        └── README.md        # Obrigatório (Doc ① §9.3)
```

Configuração mínima em `settings.py`: `TEMPLATES[0]['DIRS'] = [BASE_DIR / 'templates']`, `STATICFILES_DIRS = [BASE_DIR / 'static']`, apps registradas como `apps.<nome>` e o context processor do tema (Anexo A.5). Também: `AUTH_USER_MODEL = 'accounts.User'`, com os campos de conta do Doc ① §16.1, definido **antes da primeira migração** (§8.3); `PASSWORD_HASHERS` com Argon2id em primeiro lugar (Doc ① §16.1); lista `MIDDLEWARE` na ordem do Anexo ①-A §4.2.

---

## 8. Dados, Identificadores e Persistência

### 8.1. SGBD

- **Local:** SQLite (`db.sqlite3`) na raiz, no filesystem nativo do WSL (ext4), protegido pelo `.gitignore`.
- **Produção:** PostgreSQL, por `DATABASE_URL` (previsto no `README.md`; hospedagem: **[PREENCHER]**).
- **MongoDB Atlas:** logs analíticos de sincronização e histórico de eventos, por `MONGODB_URI` (ADR-017).
- Esquema só por migrações (`makemigrations` / `migrate`). Nunca editar o banco manualmente.

### 8.2. Identificadores: UUIDv4 e LNLN

Mecanismo no Doc ① §10.4. Entidades que expõem identificador (todas, por padrão):

| Entidade | Exposta em | UUID como PK? | LNLN? (classe no `tipos.json`) |
| :--- | :--- | :-: | :--- |
| Loja, usuário (`PerfilUsuario`), conta de marketplace, categoria, produto, anúncio, pedido, taxas da loja, parâmetros do canal | URLs | Não: PK inteira com `public_id` | Sim (ADR 026) |
| Composição do anúncio, vínculo do cadastro legado, item do pedido, baixa do pedido por SKU, log de auditoria, evento de webhook | Dentro da página do registro principal ou da lista de logs | Não: PK inteira com `public_id` | Sim (ADR 026) |
| Log de sincronização, histórico de preço e histórico do anúncio | Lista de logs ou ficha do registro principal | Não: PK inteira com `public_id` | Sim (ADR 026) |
| Módulo da loja, tema, regra da matriz RBAC, política de acesso, segurança da conta | Tela da própria configuração | Não: PK inteira, fora das URLs | Sim (ADR 026) |
| Visibilidade do site e contador de buscas por código | Ficha da busca, só para o `DEV` | Não: PK inteira, fora das URLs | Sim (ADR 026) |
| Tabelas do Django e de bibliotecas | Não são do projeto | Não | Não |

As rotas, os filtros e os formulários usam o `public_id` (UUIDv4); o número interno não sai para a tela (`apps/core/escolhas.py`). As rotas de loja também aceitam `slug`.

**LNLN** é obrigatório em toda entidade que tenha ID (Doc ① §10.4). O tipo de cada classe não se copia aqui: a fonte é o `tipos.json`.

### 8.3. Usuário customizado

Modelo de usuário customizado, com PK UUID e os **campos de conta** do Doc ① §16.1 (`deve_trocar_senha`, `senha_temporaria_expira_em`, `senha_alterada_em`, `sessao_versao`, `mfa_*`), criado **antes da primeira migração** (Doc ① §10.4 e §23.4), com `AUTH_USER_MODEL` apontando para ele (padrão sugerido: `accounts.User`): não se aplica. **Neste projeto:** mantém o `auth.User`, com dados já gravados; os campos de conta ficam em `accounts.ContaSeguranca` (um para um) e o perfil, em `tenancy.PerfilUsuario` (ADR-023). A ordem de bootstrap está no `dev_environment_guidelines.txt` (PARTE 4 e PARTE 6, Fluxo 2).

### 8.4. Transações e invariantes críticas

| Invariante | Onde é garantida | Teste |
| :--- | :--- | :-: |
| Baixa de estoque sem saldo negativo e sem corrida | `select_for_update()` em `transaction.atomic()` (ADR-008), regra única em `apps/catalogo/estoque.py` e restrição no banco (ADR 027) | Saldo: ☑. Corrida: só no painel `/testes/`, falta na suíte |
| Pedido externo processado uma só vez | Chave de idempotência por loja, canal e pedido (ADR-008) | ☑ |
| SKU único por loja | Unicidade `('loja', 'sku')` | ☑ |
| Preço maior que zero, ou vazio ("a definir"); produto ativo exige preço (RN-06) | `CheckConstraint` no banco, `clean()` do model e barreira comum nos conectores | ☑ |
| Preço abaixo do custo só com confirmação (RN-10) | `ProdutoForm` e auditoria (`ALERTA_PRECO_ABAIXO_CUSTO`) | ☑ |

### 8.5. Máquinas de estado

| Entidade | Estados e transições permitidas | Exige justificativa em |
| :--- | :--- | :--- |
| Pedido de venda | Estados: `PAGO`, `ENVIADO`, `ENTREGUE`, `CANCELADO`. Transições: **[PREENCHER]** | **[PREENCHER]** |
| Produto | Estados: `RASCUNHO`, `ATIVO`, `INATIVO`. Transições: **[PREENCHER]** | — |
| Sincronização de anúncio | Status derivado do estado dos anúncios (ADR-011) | — |

### 8.6. Classificação de dados (LGPD)

| Dado / campo | Classe (comum / pessoal / sensível) | Cifrado (Fernet)? | Retenção | Acesso (perfis) |
| :--- | :--- | :-: | :--- | :--- |
| Tokens OAuth, `app_secret` e `webhook_secret` da conta de marketplace | Credencial | Sim | **[PREENCHER]** | Uso interno; nunca exibidos |
| Nome, usuário e e-mail dos operadores | Pessoal | Não | **[PREENCHER]** | 3, 4 |
| Dados do comprador recebidos nos pedidos | Pessoal | **[PREENCHER]** | **[PREENCHER]** | Conforme a matriz |

### 8.7. Arquivos enviados

| Item | Valor |
| :--- | :--- |
| Tipos permitidos (allowlist, extensão **e** tipo real) | **[PREENCHER]** |
| Teto por arquivo | Até 5 MiB **[PADRÃO]**; menor por campo, se couber: **[PREENCHER]** (Doc ① §15.4) |
| Acima de 5 MiB | Só com ADR (`ENTRADA_LIMITES_ADR`): **[PREENCHER ou "não"]** |
| Armazenamento | Fora de diretório público; nome UUID; **conteúdo fora do banco** (o banco grava só metadados) |
| Arquivos compactados | Não aceitos **[PADRÃO]** / aceitos com `ler_zip_seguro` (Doc ① §15.5): **[PREENCHER]** |
| Rate limit de envio e de processamento pesado | Doc ① §19.4 **[PADRÃO]** / valores próprios na §10.1 |
| Entrega de documento sensível | Endpoint autenticado com streaming **ou** URL pré-assinada com expiração (Doc ① §15.6) |

### 8.8. Tenancy (declaração do produto)

Mecanismo e contrato: Doc ① §10.6. **Sem declaração, o projeto é `single`.**

| Item | Valor |
| :--- | :--- |
| Modo (`TENANCY_MODE`) | `row`: banco compartilhado, com cada registro ligado a uma loja (ADR-003). É o valor do `settings.py`; outro modo impede a inicialização |
| ADR da decisão | ADR-003, em `projeto/design/`, citado em `TENANCY_ADR` (§13) |
| Bateria de segregação entre tenants | Obrigatória fora de `single` (Doc ① §17.7; §6.6) |
| Resolução do tenant | Vínculo do usuário (`perfil.loja`), por `get_tenant`; quem não tem loja recebe `None`, nunca a primeira loja |
| Avisos do topo | Só os da própria loja; o DEV sem loja recebe os de todas, com o nome da loja |
| Dados globais compartilhados (sem escopo) | Matriz RBAC; tema e visibilidade quando não houver configuração da loja |
| Configurações por tenant | Tema · visibilidade pública · credenciais OAuth (cifradas no banco) · módulos ativos · taxas e parâmetros por canal |
| Superadministrador entre tenants | Grupo 4 com escopo global **[PADRÃO]** |
| **Nível da matriz RBAC** | **Sistema:** só o DEV altera (§6.3; Doc ① §17.6) |
| Migração `single` → `row` prevista? | Não se aplica |

| Entidade | Escopo (global / tenant) | Unicidade por escopo? |
| :--- | :--- | :-: |
| `Loja`, `RegraRBAC`, `WebhookEventLog` | Global | — |
| `Categoria`, `Produto`, `HistoricoPreco`, `ContaMarketplace`, `PedidoVenda`, `LogAuditoria`, `LogSincronizacao`, `ConfiguracaoTaxasLoja`, `ParametroCanalMarketplace`, `ModuloLoja` | Tenant (`loja`) | ☐ |
| `Anuncio`, `AnuncioComposicao`, `AnuncioMarketplace`, `EnvioEstoque`, `ItemPedidoVenda` | Tenant, pelo registro pai | ☐ |
| `PerfilUsuario` | Tenant; sem loja só para `DEV` | ☐ |

### 8.9. Matriz de validação de campos

Todo campo de entrada é validado **no Front e no Back** a partir do mesmo form/serializer, **limitado** (teto padrão de até 5 MiB por requisição ou arquivo; menor é permitido), sanitizado no Back e conferido por teste de paridade (Doc ① §15.2, §15.4 e §15.8). Campo sem linha nesta matriz é pendência.

- **Fonte única:** a regra é escrita no campo ou no model; `apps/core/validacao.py` a repete no HTML. Todo formulário usa o `EntradaMixin`.
- **Navegador:** `static/js/validacao.js` mostra o aviso ao lado do campo. Sem JavaScript, valem os avisos do próprio navegador.
- **Texto recebido:** Unicode NFC, sem caractere de controle ou invisível e sem espaço sobrando. Senhas e chaves não são alteradas.
- **Teste:** `apps/core/test_validacao.py` percorre as telas, envia valores fora de cada limite e confere a recusa, o aviso na tela e que nada foi gravado.
- **Fora da tabela:** os módulos da loja, que são só botões de ligar e desligar.

| Formulário | Campo | Tipo | Obrigatório | Limite no navegador e no servidor |
| :--- | :--- | :--- | :-: | :--- |
| `accounts.EntrarForm` | `username` | texto | ✔ | até 150 caracteres |
| `accounts.EntrarForm` | `password` | senha ou chave | ✔ | até 128 caracteres |
| `accounts.TrocarSenhaForm` | `old_password` | senha ou chave | ✔ | até 128 caracteres |
| `accounts.TrocarSenhaForm` | `new_password1` | senha ou chave | ✔ | de 10 a 128 caracteres; diferente da atual |
| `accounts.TrocarSenhaForm` | `new_password2` | senha ou chave | ✔ | até 128 caracteres; igual à nova senha |
| `accounts.RedefinirPeloLinkForm` | `new_password1` | senha ou chave | ✔ | de 10 a 128 caracteres |
| `accounts.RedefinirPeloLinkForm` | `new_password2` | senha ou chave | ✔ | até 128 caracteres; igual à nova senha |
| `accounts.CodigoForm` | `codigo` | texto | ✔ | até 20 caracteres |
| `accounts.ConfirmarIdentidadeForm` | `senha` | senha ou chave | ✔ | até 128 caracteres |
| `accounts.ConfirmarIdentidadeForm` | `codigo` | texto | ✔ | até 20 caracteres |
| `accounts.RecuperarSenhaForm` | `email` | e-mail | ✔ | até 254 caracteres |
| `accounts.PoliticaAcessoForm` | `tempo_login_minutos` | número | ✔ | de 1 a 7200 |
| `accounts.PoliticaAcessoForm` | `inatividade_minutos` | número | ✔ | de 0 a 7200; não maior que o tempo de login |
| `anuncios.AnuncioForm` | `conta` | escolha | ✔ | só as opções da lista |
| `anuncios.AnuncioForm` | `item_id_externo` | texto | ✔ | até 64 caracteres |
| `anuncios.AnuncioForm` | `titulo` | texto | ✔ | até 255 caracteres |
| `anuncios.AnuncioForm` | `sku_vendedor` | texto | ✖ | até 100 caracteres |
| `anuncios.AnuncioForm` | `preco_venda` | número | ✔ | de 0,01 a 99999999,99, 2 casas |
| `anuncios.AnuncioForm` | `status` | escolha | ✔ | só as opções da lista |
| `anuncios.AnuncioComposicaoItemForm` | `produto` | escolha | ✔ | só as opções da lista |
| `anuncios.AnuncioComposicaoItemForm` | `quantidade` | número | ✔ | de 1 a 1000000 |
| `anuncios.AnuncioComposicaoForm` | `produto` | escolha | ✔ | só as opções da lista |
| `anuncios.AnuncioComposicaoForm` | `quantidade` | número | ✔ | de 1 a 1000000 |
| `catalogo.CategoriaForm` | `loja` | escolha | ✔ | só as opções da lista |
| `catalogo.CategoriaForm` | `nome` | texto | ✔ | até 100 caracteres |
| `catalogo.CategoriaForm` | `slug` | texto | ✖ | até 120 caracteres; formato próprio |
| `catalogo.CategoriaForm` | `descricao` | texto | ✖ | até 10000 caracteres |
| `catalogo.CategoriaForm` | `ativo` | sim ou não | ✖ | — |
| `catalogo.ProdutoForm` | `loja` | escolha | ✔ | só as opções da lista |
| `catalogo.ProdutoForm` | `categoria` | escolha | ✔ | só as opções da lista |
| `catalogo.ProdutoForm` | `sku` | texto | ✔ | até 60 caracteres |
| `catalogo.ProdutoForm` | `nome` | texto | ✔ | até 200 caracteres |
| `catalogo.ProdutoForm` | `descricao` | texto | ✖ | até 10000 caracteres |
| `catalogo.ProdutoForm` | `preco` | número | ✖ | de 0,01 a 99999999,99, 2 casas |
| `catalogo.ProdutoForm` | `estoque` | número | ✔ | de 0 a 1000000 |
| `catalogo.ProdutoForm` | `status` | escolha | ✔ | só as opções da lista |
| `catalogo.ProdutoForm` | `custo_aquisicao` | número | ✖ | de 0 a 99999999,99, 2 casas |
| `catalogo.ProdutoForm` | `custo_embalagem` | número | ✖ | de 0 a 99999999,99, 2 casas |
| `catalogo.ProdutoForm` | `modalidade_full` | sim ou não | ✖ | — |
| `catalogo.ProdutoForm` | `confirmar_preco_abaixo_custo` | oculto | ✖ | até 100 caracteres |
| `catalogo.AnuncioMarketplaceForm` | `conta_marketplace` | escolha | ✔ | só as opções da lista |
| `catalogo.AnuncioMarketplaceForm` | `item_id_externo` | texto | ✔ | até 100 caracteres |
| `catalogo.AnuncioMarketplaceForm` | `status_anuncio` | escolha | ✔ | só as opções da lista |
| `catalogo.AnuncioMarketplaceForm` | `preco_sincronizado` | número | ✖ | de 0,01 a 99999999,99, 2 casas |
| `catalogo.AnuncioMarketplaceForm` | `link_anuncio` | endereço | ✖ | até 500 caracteres |
| `catalogo.ProdutoBaixaAvariaForm` | `quantidade` | número | ✔ | de 1 a 1000000 |
| `catalogo.ProdutoBaixaAvariaForm` | `tipo_baixa` | escolha | ✔ | só as opções da lista |
| `catalogo.ProdutoBaixaAvariaForm` | `justificativa` | texto | ✔ | até 200 caracteres |
| `catalogo.ProdutoAjusteEstoqueForm` | `novo_estoque` | número | ✔ | de 0 a 1000000 |
| `catalogo.ProdutoAjusteEstoqueForm` | `tipo_ajuste` | escolha | ✔ | só as opções da lista |
| `catalogo.ProdutoAjusteEstoqueForm` | `justificativa` | texto | ✔ | até 200 caracteres |
| `catalogo.ProdutoSincronizacaoLoteForm` | `produtos_ids` | oculto | ✔ | até 4000 caracteres |
| `catalogo.PublicarAnuncioForm` | `conta_marketplace` | escolha | ✔ | só as opções da lista |
| `catalogo.PublicarAnuncioForm` | `listing_type_id` | escolha | ✔ | só as opções da lista |
| `catalogo.PublicarAnuncioForm` | `preco` | número | ✔ | de 0,01 a 99999999,99, 2 casas |
| `catalogo.PublicarAnuncioForm` | `category_id` | texto | ✖ | até 50 caracteres |
| `financeiro.ConfiguracaoTaxasLojaForm` | `aliquota_imposto` | número | ✔ | de 0 a 1, 4 casas |
| `financeiro.ConfiguracaoTaxasLojaForm` | `custo_embalagem_padrao` | número | ✔ | de 0 a 99999999,99, 2 casas |
| `financeiro.ConfiguracaoTaxasLojaForm` | `margem_minima_seguranca` | número | ✔ | de 0 a 1, 4 casas |
| `financeiro.ConfiguracaoTaxasLojaForm` | `custos_fixos_mensais` | número | ✖ | de 0 a 9999999999,99, 2 casas |
| `financeiro.TaxasDoCanalForm` | `comissao` | número | ✔ | de 0 a 1, 4 casas |
| `financeiro.TaxasDoCanalForm` | `frete_piso` | número | ✔ | de 0 a 99999999,99, 2 casas |
| `financeiro.TaxasDoCanalForm` | `frete_acima` | número | ✔ | de 0 a 99999999,99, 2 casas |
| `financeiro.TaxasDoCanalForm` | `taxa_fixa` | número | ✔ | de 0 a 99999999,99, 2 casas |
| `financeiro.ParametroCanalMarketplaceForm` | `loja` | escolha | ✔ | só as opções da lista |
| `financeiro.ParametroCanalMarketplaceForm` | `marketplace` | escolha | ✔ | só as opções da lista |
| `financeiro.ParametroCanalMarketplaceForm` | `comissao_padrao` | número | ✔ | de 0 a 1, 4 casas |
| `financeiro.ParametroCanalMarketplaceForm` | `frete_gratis_piso` | número | ✔ | de 0 a 99999999,99, 2 casas |
| `financeiro.ParametroCanalMarketplaceForm` | `taxa_frete_acima_limite` | número | ✔ | de 0 a 99999999,99, 2 casas |
| `financeiro.ParametroCanalMarketplaceForm` | `taxa_fixa_abaixo_limite` | número | ✔ | de 0 a 99999999,99, 2 casas |
| `marketplaces.ContaMarketplaceForm` | `loja` | escolha | ✔ | só as opções da lista |
| `marketplaces.ContaMarketplaceForm` | `canal` | escolha | ✔ | só as opções da lista |
| `marketplaces.ContaMarketplaceForm` | `apelido_conta` | texto | ✔ | até 100 caracteres |
| `marketplaces.ContaMarketplaceForm` | `ativo` | sim ou não | ✖ | — |
| `marketplaces.ContaMarketplaceForm` | `tipo_aplicacao` | escolha | ✖ | só as opções da lista |
| `marketplaces.ContaMarketplaceForm` | `app_key_or_id` | texto | ✖ | até 100 caracteres; exigido no aplicativo próprio |
| `marketplaces.ContaMarketplaceForm` | `app_secret` | senha ou chave | ✖ | até 4096 caracteres; exigido no aplicativo próprio |
| `marketplaces.ContaMarketplaceForm` | `webhook_secret` | senha ou chave | ✖ | até 4096 caracteres |
| `site.TemaForm` | `modelo` | escolha | ✔ | só as opções da lista |
| `site.TemaForm` | `tom` | escolha | ✔ | só as opções da lista |
| `site.TemaForm` | `cor_fundos` | texto | ✖ | até 7 caracteres |
| `site.TemaForm` | `cor_destaques` | texto | ✖ | até 7 caracteres |
| `tenancy.LojaForm` | `nome` | texto | ✔ | até 150 caracteres |
| `tenancy.LojaForm` | `slug` | texto | ✖ | até 150 caracteres; formato próprio |
| `tenancy.LojaForm` | `cnpj` | texto | ✔ | até 20 caracteres |
| `tenancy.LojaForm` | `inscricao_estadual` | texto | ✖ | até 30 caracteres |
| `tenancy.LojaForm` | `telefone` | texto | ✖ | até 20 caracteres |
| `tenancy.LojaForm` | `email` | e-mail | ✖ | até 254 caracteres |
| `tenancy.LojaForm` | `cep` | texto | ✖ | até 10 caracteres |
| `tenancy.LojaForm` | `endereco` | texto | ✖ | até 255 caracteres |
| `tenancy.LojaForm` | `numero` | texto | ✖ | até 20 caracteres |
| `tenancy.LojaForm` | `complemento` | texto | ✖ | até 100 caracteres |
| `tenancy.LojaForm` | `bairro` | texto | ✖ | até 100 caracteres |
| `tenancy.LojaForm` | `cidade` | texto | ✖ | até 100 caracteres |
| `tenancy.LojaForm` | `estado` | escolha | ✖ | só as opções da lista |
| `tenancy.LojaForm` | `ativo` | sim ou não | ✖ | — |
| `tenancy.UsuarioCreateForm` | `username` | texto | ✔ | até 150 caracteres; formato próprio |
| `tenancy.UsuarioCreateForm` | `first_name` | texto | ✖ | até 150 caracteres |
| `tenancy.UsuarioCreateForm` | `last_name` | texto | ✖ | até 150 caracteres |
| `tenancy.UsuarioCreateForm` | `email` | e-mail | ✖ | até 254 caracteres |
| `tenancy.UsuarioCreateForm` | `papel` | escolha | ✔ | só as opções da lista |
| `tenancy.UsuarioCreateForm` | `loja` | escolha | ✖ | só as opções da lista; exigido, menos para DEV |
| `tenancy.UsuarioCreateForm` | `is_active` | sim ou não | ✖ | — |
| `tenancy.UsuarioUpdateForm` | `username` | texto | ✔ | até 150 caracteres |
| `tenancy.UsuarioUpdateForm` | `first_name` | texto | ✖ | até 150 caracteres |
| `tenancy.UsuarioUpdateForm` | `last_name` | texto | ✖ | até 150 caracteres |
| `tenancy.UsuarioUpdateForm` | `email` | e-mail | ✖ | até 254 caracteres |
| `tenancy.UsuarioUpdateForm` | `is_active` | sim ou não | ✖ | — |
| `tenancy.UsuarioUpdateForm` | `papel` | escolha | ✔ | só as opções da lista |
| `tenancy.UsuarioUpdateForm` | `loja` | escolha | ✖ | só as opções da lista |

**Operações com revisão e confirmação antes de gravar** (Doc ① §15.7):

| Operação | Tela de revisão mostra | Confirmação |
| :--- | :--- | :--- |
| Preço abaixo do custo de aquisição | Preço e custo que serão gravados | Marcação expressa, válida só para aquele par de valores |
| Ajuste e baixa de estoque | Saldo ou quantidade, motivo e justificativa | Janela de confirmação; o servidor valida de novo |
| Exclusão de produto, categoria e conta | O registro que será excluído | Tela própria, com POST e CSRF |

---

## 9. Autenticação, Integrações e Segredos do Projeto

### 9.1. Login

- **Login local (usuário e senha): [PADRÃO]**, obrigatório.
- Provedores OAuth 2.0/2.1 (`django-allauth`):

| Provedor | Habilitado | Escopos | Armazena tokens? | Variáveis `.env` |
| :--- | :-: | :--- | :-: | :--- |
| Google | ☐ | | ☐ | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` |
| Microsoft | ☐ | | ☐ | **[PREENCHER]** |
| Apple | ☐ | | ☐ | **[PREENCHER]** |

Se armazenar tokens: **Fernet em repouso** (Doc ① §16.4). Com tenancy diferente de `single`, as credenciais do provedor por tenant ficam cifradas (Fernet) no banco (Doc ① §10.6; §8.8). Página "Wizard" de configuração das chaves: **[PREENCHER: sim/não]**.

### 9.2. Senha e recuperação

Dois modos (Doc ① §16.3): **A** por e-mail, quando houver e-mail e provedor; **B** redefinição por usuário com privilégio, com **senha temporária gerada pelo sistema na troca** e troca obrigatória no próximo acesso.

| Item | Valor |
| :--- | :--- |
| Modo A (`ACCOUNTS_RECUPERACAO_EMAIL`) | Habilitado **[PADRÃO]**. Com `DEBUG=False` e sem provedor, a tela mostra as instruções do Modo B |
| Provedor de e-mail (`EMAIL_PROVEDOR`, `django-anymail`) | `console`; escolha adiada para a publicação, por decisão de 27/12/2026 (ex.: `brevo`, `mailgun`, `amazon_ses`; `console` em desenvolvimento) |
| Remetente (`DEFAULT_FROM_EMAIL`) | **[PREENCHER]** |
| Domínio dos links (`SITE_DOMINIO`) | **[PREENCHER]** |
| `PASSWORD_RESET_TIMEOUT` | 900 s (15 min) **[PADRÃO]** |
| Modo B: quem redefine | `accounts.alterar_senha`: `ADMIN` (própria loja) e `DEV`; nunca a própria conta; 10 por hora por operador |
| Validade da senha temporária | 24 h **[PADRÃO]** |
| A quem recorrer (instruções do Modo B) | **[PREENCHER]** (setor, ramal ou e-mail de suporte) |
| Primeira senha de contas novas | Senha temporária gerada pelo sistema, exibida uma vez |
| KMS (pepper das senhas) | Sem KMS por enquanto: o pepper fica no `.env` de cada ambiente, com chave própria e cópia separada da do banco. **Motivo:** o projeto ainda não tem hospedagem definida. O aviso `accounts.W003` lembra da pendência; a passagem para o KMS não redefine senhas (Doc ① §16.1) |
| Cofre de segredos | **[PREENCHER]** antes da primeira publicação; de preferência, o da hospedagem (Doc ① §18.4) |
| Política de senha (validadores) | Doc ① §16.1, mínimo de 10 caracteres **[PADRÃO]** |

### 9.3. Sessão, 2FA e expiração do login

| Item | Valor |
| :--- | :--- |
| Tempo máximo de login | 480 min **[PADRÃO]** (faixa 1–7200) |
| Expiração por inatividade | 60 min **[PADRÃO]**; 30 min recomendados em computador compartilhado (até o tempo máximo; 0 desliga) |
| Retomada após inatividade | Só com a senha, dentro do tempo máximo **[PADRÃO]** (Doc ① §16.8) |
| Quem altera (tela Segurança do acesso) | `accounts.politica_acesso`: só o `DEV`, porque o valor é único para todas as lojas |
| "Lembrar-me" no login | Usado; desmarcado, a sessão some ao fechar o navegador (Doc ① §16.2) |
| `SESSION_COOKIE_AGE` | Teto técnico de 7200 min **[PADRÃO]** (Doc ① §12.3) |
| 2FA obrigatória para | **Todos os usuários** (grupos 0 a 4 e externos) **[PADRÃO]** |
| Isenção de 2FA | Nenhuma **[PADRÃO]**. Nenhum grupo isento neste projeto |
| Desligamento temporário | `MFA_OBRIGATORIA=False` no `.env` local, só com `DEBUG=True`; homologação e produção sempre com 2FA **[PADRÃO]** (Doc ① §16.5, item 2) |
| Implementação da 2FA | Módulo próprio `accounts/totp.py` (TOTP, RFC 6238) **[PADRÃO]**. Outra só por ADR, cumprindo segredo cifrado e códigos só em hash (teste 24 com varredura do banco); `django-two-factor-auth` não é aceito como vem (Doc ① §16.5, item 9) |
| QR code da 2FA | Módulo próprio `accounts/qr.py` (SVG), com a chave em texto e o link para o aplicativo **[PADRÃO]** |

### 9.4. Integrações e webhooks

| Integração | Direção | Autenticação | Segredo (`.env`) | Assinatura `X-Signature` |
| :--- | :--- | :--- | :--- | :-: |
| Mercado Livre | Entrada/Saída | OAuth 2.0 | `MERCADOLIVRE_CORE_CLIENT_ID`, `MERCADOLIVRE_CORE_CLIENT_SECRET`, `MERCADOLIVRE_GLOBAL_WEBHOOK_SECRET` | HMAC (`security_webhook.py`) |
| Shopee | Entrada/Saída | Conector em `connectors/shopee.py`; integração real: backlog | `SHOPEE_GLOBAL_WEBHOOK_SECRET` | HMAC (`security_webhook.py`) |
| Magalu | Entrada/Saída | Conector em `connectors/magalu.py`; integração real: backlog | `MAGALU_GLOBAL_WEBHOOK_SECRET` | HMAC (`security_webhook.py`) |
| MongoDB Atlas | Saída | URI de conexão | `MONGODB_URI` | N/A |

### 9.5. Variáveis de ambiente específicas

Além do conjunto-base do Doc ① §18.4, listar aqui (sem valores) e no `.env.example`: `DATABASE_URL`, `MONGODB_URI`, `ADMIN_URL`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `SECURE_HSTS_SECONDS`, `SIMULAR_ROTAS_MOCK`, `LOGIN_DEBUG*`, `VIACEP_URL` e as da §9.4.

---

## 10. Parâmetros de Segurança e Exceções ao Doc ①

### 10.1. Parâmetros do projeto

Preencha apenas o que **diferir** do baseline; o restante é **[PADRÃO]**.

| Parâmetro | Baseline (Doc ①) | Valor do projeto |
| :--- | :--- | :--- |
| Hosts adicionais na CSP | Somente a CDN em allowlist | Ver §10.3 |
| `frame-ancestors` / `X_FRAME_OPTIONS` | `'none'` / `DENY` | **[PADRÃO]** |
| HSTS (`SECURE_HSTS_SECONDS`) | 3600, elevando até 31536000 | 3600, ligado só com endereço externo |
| Proxies confiáveis (`PROXIES_CONFIAVEIS`) ou conexão direta (`CONEXAO_DIRETA`) | Nenhum declarado: cabeçalhos ignorados e aviso `core.W010` | **[PREENCHER]** |
| Cache do rate limit | Redis no ambiente local e em produção | **[PADRÃO]** |
| Rate limit: login (só falhas) | Conta + rede: 5 em 5 min e 10 em 15 min. Rede: 100 em 15 min. Conta: 20/hora, só alerta | **[PADRÃO]** |
| Rate limit: recuperação de senha (Modo A) | 20/hora por IP (`429`) e 3/hora por e-mail (resposta neutra) | **[PADRÃO]** |
| Rate limit: verificação e troca de dispositivo da 2FA | 5 erros → 15 min | **[PADRÃO]** |
| Rate limit: troca de senha (senha atual errada) | 10/hora | **[PADRÃO]** |
| Rate limit: redefinição por operador (Modo B) | 10/hora por operador | **[PADRÃO]** |
| Rate limit: envio de arquivo | 10/min e 60/hora por usuário | **[PADRÃO]** |
| Rate limit: processamento pesado (descompactar, importar, gerar PDF) | 5/min e 30/hora por usuário | **[PADRÃO]** |
| Rate limit: download sensível | 30/min por usuário | **[PADRÃO]** |
| Rate limit: API | 60/min por usuário | **[PADRÃO]** |
| Rate limit: rota pública com código próprio | 20/hora por código + rede; 200/hora por rede | **[PADRÃO]** |
| Rate limit: cadastro / convite | 5/hora por e-mail ou código + rede; 50/hora por rede | **[PADRÃO]** |
| Rate limit: busca por LNLN (por usuário) | Inválido: 20/min. Não encontrado: 5/min. Rede: 100 em 15 min | **[PADRÃO]** |
| Busca por LNLN: alertas | Sem permissão: 3 em 10 min. Total: `LNLN_ALERTA_TOTAL`, 10 vezes a média normal | 100 por minuto, até calibrar com o uso real |
| Busca por LNLN: modo (`LNLN_BUSCA_MODO`) | `bloquear`; `observar` só na calibração | **[PADRÃO]** |
| Prazo para apagar os contadores de busca por LNLN (LGPD) | Definido por projeto (Doc ① §21.1) | 90 dias (`LNLN_EVENTOS_DIAS`), proposta a confirmar |
| Rate limit: callback OAuth | 20/min por IP | **[PADRÃO]** |
| Rate limit: chamadas à API do marketplace (sincronizar, publicar) | Não definido | 30/min por usuário |
| Rate limit: webhook | 60/min por origem | 300/min por rede: cada canal avisa todas as lojas pelos mesmos IPs |
| Rate limit: páginas públicas e API anônima | 120/min por rede | **[PADRÃO]** |
| Corpo da requisição (`DATA_UPLOAD_MAX_MEMORY_SIZE`) | 1 MiB (teto padrão: até 5 MiB; menor é permitido) | **[PADRÃO]** |
| Campos / arquivos por requisição (`DATA_UPLOAD_MAX_NUMBER_FIELDS` / `_FILES`) | 500 / 10 | **[PADRÃO]** |
| JSON recebido ou gravado | Por campo | 64 KiB; pedidos e webhooks 256 KiB; até 20 níveis. Log maior é resumido, não recusado |
| Endereço da página / itens por lote / quantidade / senha | Por campo | 4 KiB / 100 / 1.000.000 / 128 caracteres |
| Teto por arquivo (`ENTRADA_ARQUIVO_MAX_BYTES`) | 5 MiB; cada campo pode ser menor | Não se aplica: o sistema não recebe arquivos |
| Limite acima de 5 MiB | Só com ADR (`ENTRADA_LIMITES_ADR`) | **[PREENCHER ou "não"]** |
| Limite de corpo no proxy (`client_max_body_size`) | Maior limite da aplicação + margem (ex.: 6 MiB) | **[PREENCHER]** |
| Expiração do token de acesso (se houver API) | 15 min (Doc ① §18.2) | **[PADRÃO]** |
| Refresh token (se houver API): sem uso / máximo | Gestão: 60 min / 8 h. Cliente no celular: 7 / 30 dias, só como exceção no §10.2. Entre servidores: 30 dias desde o último uso, com revogação imediata | **[PADRÃO]** |
| Expiração de URL pré-assinada de documento sensível | 5 min (sugestão, Doc ① §15.6) | **[PADRÃO]** |
| `ADMIN_URL` | Não padrão | **[PREENCHER]** |
| Modo de tenancy (`TENANCY_MODE`) | `single` | `row` (ver §8.8) |
| Cache de `/tema.css` | URL versionada, cache longo | **[PADRÃO]** |
| Ordem do formulário de login | Doc ① §16.2 | **[PADRÃO]** |
| Tempo máximo de login / inatividade | 480 / 60 min | **[PADRÃO]** (ver §9.3) |
| Destinos dos erros (`ERROS_DESTINO`) | Doc ① §20.5 | **[PADRÃO]** (ver §4.8) |

### 10.2. Registro de exceções

Qualquer desvio de uma regra do Doc ① (ex.: `frame-ancestors 'self'` para pré-visualizar documento em iframe; cookie legível por JavaScript) **precisa** de uma linha aqui. Exceção sem justificativa **não é aprovada**.

| ID | Regra do Doc ① relaxada | Motivo | Risco e mitigação | Responsável | Data | Revisão |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EXC-001 | | | | | | |

### 10.3. Cabeçalhos de segurança, CSP e CORS

Padrão e mecanismo no **Anexo ①-A** (`cabeçalho de segurança.md`). Preencha só o que mudar; relaxamento é exceção (§10.2).

| Parâmetro | Padrão do ecossistema | Valor do projeto |
| :--- | :--- | :--- |
| Hosts adicionais por diretiva da CSP (com finalidade) | Só a CDN de Bootstrap/Icons | `cdn.jsdelivr.net`: também HTMX, Alpine.js (versão para CSP), Swagger e Redoc. `fonts.googleapis.com` (`style-src`) e `fonts.gstatic.com` (`font-src`): fontes. `http2.mlstatic.com` (`img-src`): fotos dos anúncios do Mercado Livre |
| CSP por loja | Uma só para o sistema | **Uma só**: todas as lojas usam o mesmo endereço |
| Script ou estilo embutido (exceções, com nonce) | Nenhum | **Nenhum**, inclusive no Swagger e no Redoc |
| Hash de script inline de terceiro | Nenhum | **[PADRÃO]** |
| `'strict-dynamic'` | Não | **[PADRÃO]** |
| `frame-src` | `'none'` | **[PADRÃO]** |
| `frame-ancestors` / `X-Frame-Options` | `'none'` / `DENY` | **[PADRÃO]** |
| `Referrer-Policy` | `same-origin` | **[PADRÃO]** |
| `Permissions-Policy` (recursos liberados) | Tudo negado, exceto `fullscreen` e `publickey-credentials-get` na própria origem | **[PADRÃO]** |
| `Cross-Origin-Resource-Policy` | `same-origin` | **[PADRÃO]** |
| `Cross-Origin-Embedder-Policy` | `require-corp` em Report-Only | **[PADRÃO]** |
| HSTS | 3600 s no início; meta de 31536000 s com `includeSubDomains` | 3600 s; o check `core.W012` avisa enquanto não chegar a 31536000 s |
| HTTPS, cookies `Secure` e `__Host-` | Fora do ambiente local | Ligados sozinhos quando `ALLOWED_HOSTS` tem endereço externo; não há chave para desligar |
| Coletor de relatórios | Endpoint próprio | **[PADRÃO]** |
| CORS (origens da API) | Desligado | Desligado |
| CSP imposta (fim do Report-Only) | Antes do primeiro deploy público | Data: 27/12/2026 |
| Nota securityheaders.com / Observatory | **A+** / **A+** | Pendente: só se mede em endereço público. Cabeçalhos conferidos com gunicorn em 27/12/2026 |

### 10.4. Inventário de cookies

Todo token e toda chave sensível em cookie é **`HttpOnly`**, `Secure` (fora do local) e com `SameSite` (Doc ① §13.1). Cookie novo nasce pelo helper `apps/core/cookies.py` e entra nesta tabela. Cookie fora do inventário é defeito; cookie legível por JavaScript só sem valor sensível e com exceção na §10.2.

| Cookie (produção / local) | Finalidade | HttpOnly | Secure | SameSite | Validade | Valor sensível? |
| :--- | :--- | :-: | :-: | :-: | :--- | :-: |
| `__Host-sessionid` / `sessionid` | Sessão | ✔ | ✔ | `Lax` | Expiração do login (§9.3) | Sim |
| `__Host-csrftoken` / `csrftoken` | Proteção CSRF | ✔ | ✔ | `Lax` | Padrão do Django | Sim |
| **[PREENCHER]** | | | | | | |

---

## 11. Estratégia de Testes

- **Localização:** `apps/<app>/tests.py` (ou pacote `tests/`), executáveis por app (`python manage.py test apps.<app>`, Doc ① §9.2).
- **Escopo mínimo obrigatório:**
  - integridade de modelos e métodos de cálculo;
  - regras de negócio críticas e serviços em `services.py`;
  - **isolamento de acesso (ownership/BOLA):** usuário A não manipula recurso de B;
  - rotas, códigos HTTP e permissões de views;
  - **testes de segurança do Doc ① §22.1** (os 41 testes mínimos), entre eles:
    - autenticação ≠ autorização (`401` → `403` → `404`);
    - bateria de segregação IDOR/BOLA com sentinelas, inclusive entre tenants;
    - paridade Front × Back e todo campo limitado;
    - limites de entrada e ZipBomb com rate limit;
    - cookies `HttpOnly`;
    - cabeçalhos e CSP com nonce;
    - kit e destinos de erro;
    - ciclo da conta: 2FA, recuperação A/B, senha temporária, troca obrigatória e expiração;
    - rate limit;
    - LNLN: autorização, limites e banco (39 a 41);
    - tema e login;
    - caderno de decisões.
- **Específicos do produto:**

| Regra crítica | Teste |
| :--- | :--- |
| Isolamento entre lojas (RN-01) | ☑ |
| Saldo real nunca negativo, estoque virtual e pedido retido (RN-05) | ☑ |
| Baixa de estoque concorrente (RN-05) | ☐ (hoje só no painel `/testes/`) |
| Pedido repetido não baixa estoque duas vezes (ADR-008) | ☑ |
| Cálculo de margem (ADR-010) | ☑ |

---

# PARTE III — GOVERNANÇA

---

## 12. Definition of Done (DoD)

Para considerar qualquer funcionalidade finalizada antes de abrir Pull Request (complementa o Doc ① §23.5):

- [ ] Lógica de negócio conforme `regras_de_negocio.md`; regras em `forms.py`/`services.py`, views enxutas.
- [ ] Identificadores UUIDv4; objeto buscado por queryset escopado; verificações na ordem `401` → `403` → `404` (Doc ① §17.2) e resposta conforme §6.5.
- [ ] Rota nova com UUID no **catálogo de segregação** e coberta pela bateria IDOR/BOLA (§6.6; entre tenants, se não for `single`); view com autorização declarada.
- [ ] Entidade nova com ID tem LNLN, fora da rota, e a entrada que o recebe está na §6.6 com os testes 39 e 40 do Doc ① §22.1.
- [ ] Funcionalidade registrada na matriz RBAC (§6.3) e no menu da NAVBAR (§5).
- [ ] Interface herda de `templates/base.html` e preenche apenas blocos e componentes do tema (sem estilo, cor fixa nem estrutura de casca), respeita o padrão de botões (§4.4) e **não usa JS/CSS inline** (CSP).
- [ ] Formulário de login, se criado ou alterado, segue a ordem do Doc ① §16.2.
- [ ] Entrada validada **no Front e no Back** a partir do mesmo form, sanitizada e confirmada antes de gravar; campos na matriz (§8.9) e teste de paridade passando; dados sensíveis cifrados (§8.6).
- [ ] **Todo campo limitado**; nada acima do teto padrão de 5 MiB sem ADR; arquivo no armazenamento, nunca no banco; envio e processamento pesado com rate limit (§8.7, §10.1).
- [ ] Cookie novo criado pelo helper do `core` (`HttpOnly`) e registrado no inventário (§10.4).
- [ ] Ação que altera estado usa POST + CSRF; endpoints sensíveis com rate limit (§10.1); acessos relevantes auditados e sem segredos em logs (Doc ① §21).
- [ ] Testes automatizados cobrindo cenários válidos, inválidos e controle de acesso.
- [ ] Migrações geradas e aplicadas sem conflitos.
- [ ] Novas variáveis documentadas no `.env.example`.
- [ ] Dependência nova no arquivo **decidido pelo usuário**: `requirements.txt` ou só `requirements.dev.txt` (Doc ① §7.7).
- [ ] `README.md` da app atualizado.
- [ ] Se o modo de tenancy não for `single`: modelos com escopo declarados (§8.8), unicidade por escopo e teste de isolamento entre tenants.
- [ ] Exceções ao Doc ① registradas na §10.2.
- [ ] `python manage.py check --deploy` sem avisos injustificados.
- [ ] Padrão de projeto, se aplicado, escolhido pelo problema (método do Doc ① §10.7) e com teste do ganho.
- [ ] Decisão estruturante ou gatilho da §13 registrado em ADR em `projeto/design/`, com o índice atualizado.
- [ ] Entrada registrada no `makesystemagent.md` (Doc ④) no mesmo commit/PR.
- [ ] Conventional Commits e salvaguardas do Doc ① observados.

---

## 13. Decisões Arquiteturais (ADR)

Os ADRs ficam na pasta **`projeto/design/`** (Doc ① §7.9), um por arquivo (`adr-nnn-<titulo>.md`), com cinco seções:

1. Contexto;
2. Decisão;
3. **Alternativa Descartada**;
4. Consequência;
5. Commit.

ADR novo inclui também, na Decisão, **o que foi ajustado e como foi programado** (Doc ① §7.9).

**Regra deste projeto:** a seção **Alternativa Descartada** é **obrigatória**, por exigência da avaliação (`design/historico_git_marco1.md` §4). O índice `projeto/design/readme.md` é a fonte única da lista. Esta seção registra só os **gatilhos** e o ADR que responde a cada um.

| Gatilho obrigatório (Doc ① §7.9) | Ativo? | ADR |
| :--- | :-: | :--- |
| Tenancy diferente de `single` (citado em `TENANCY_ADR`) | ☑ | ADR-003 |
| PK inteira com `public_id` | ☑ | A registrar |
| Índice cego para campo cifrado | ☐ | |
| Implementação de 2FA diferente do padrão, ou isenção de 2FA para algum grupo ou perfil (§9.3) | ☐ | |
| Limite acima de 5 MiB ou binário no banco (citado em `ENTRADA_LIMITES_ADR`) | ☐ | |
| Dependência que muda a arquitetura | ☑ | ADR-017 (MongoDB); API REST: a registrar |
| Exceção estrutural ou permanente ao Doc ① ou ao Anexo ①-A | ☑ | Usuário padrão do Django (§8.3): a registrar |

ADR **recomendado** para toda decisão estruturante do produto: padrão de projeto (com o método do Doc ① §10.7), modelagem central, integração externa, sincronização e concorrência.

---

## 14. Registro de Alterações

### Projeto v1.0 (27/12/2026)

- Primeiro preenchimento, a partir das regras de negócio, dos requisitos, dos ADRs e do código. O arquivo anterior, na raiz, era o modelo v3.1 em branco.

### Modelo v3.4

- **Dependências** separadas entre produção e desenvolvimento, com destino decidido pelo usuário (Doc ① §3.2 e §7.7): árvore da §7, item na §12 e no Anexo C.
- **Nomes de arquivos** em minúsculas dentro da pasta IDD; `AGENTS.md`, `README.md`, `CONTRIBUTING.md`, `SECURITY.md` e `LICENSE` mantêm o nome convencional (Doc ① §0.4).
- **Documentos novos** listados na §0.4, em `projeto/` (Doc ① §0.4).
- **Pasta IDD:** este documento passa a ficar em `projeto/`, e os ADRs, em `projeto/design/` (§0.4, §7 e §13).

### Modelo v3.3

- **LNLN** (Doc ① §10.4): entradas que o recebem (§6.6), entidades (§8.2), limites e alertas (§10.1), testes 39 a 41 (§11), item na §12 e variáveis no Anexo B.
- **Sessão e tokens** (Doc ① §29): link de redefinir senha em 15 min, senha temporária em 24 h, retomada após inatividade, prazos do token de acesso e do refresh token (§4.6, §9.2, §9.3 e §10.1).
- **Rate limit, IP real, pepper e segredos** (Doc ① §29): novos valores na §10.1, provedor do KMS e do cofre na §9.2 e variáveis no Anexo B.

### Modelo v3.2

- **Alinhamento** com o Doc ① v3.2; padrão com 4 documentos, o Anexo ①-A e o caderno `docs/design/` (§0.4, §7).
- **Ciclo da conta:**
  - AppFlow com 2FA e troca obrigatória (§2.1);
  - telas de 2FA, troca de senha, recuperação A/B, Modo B, Segurança do acesso e Segurança da conta (§4.6);
  - recuperação em dois modos com `django-anymail` e senha temporária (§9.2);
  - sessão, 2FA e expiração do login (§9.3), com 2FA obrigatória para todos e desligável só em desenvolvimento local;
  - menus e matriz com `accounts.redefinir_senha`, `accounts.politica_acesso` e `site.paginas_erro` (§5, §6.3).
- **Erros:** kit no início do projeto, autenticação ≠ autorização e destino de cada erro por público (§4.8).
- **Segregação:** revisão IDOR/BOLA com catálogo de segregação, exceções e teste entre tenants (§6.6, §8.8).
- **Entrada:**
  - nova matriz de validação de campos e lista de operações com confirmação (§8.9);
  - arquivos com teto padrão de até 5 MiB (menor é permitido), conteúdo fora do banco e arquivos compactados (§8.7);
  - novos parâmetros de limites e de rate limit, incluindo envio de arquivo e processamento pesado (§10.1).
- **Novas §10.3** (cabeçalhos, CSP e CORS, com a nota A+) **e §10.4** (inventário de cookies `HttpOnly`).
- **§11:** 33 testes mínimos. **§12:** DoD com ordem 401/403/404, catálogo de segregação, paridade, limites, cookies, padrão de projeto, ADR e Doc ④. **§13:** ADRs passam para `docs/design/`; aqui ficam só os gatilhos.

### Modelo v3.1

- **Alinhamento de versão:** o modelo passa a acompanhar a numeração do `agent_instructions_django.md` (Doc ①). A estrutura já refletia as integrações da v3.1 do Doc ① (temas, login, visibilidade pública, tenancy, renumeração dos documentos); esta versão conferiu e alinhou o restante.
- **§7:** comentário do `.gitignore` alinhado ao Doc ① §4.7; `AUTH_USER_MODEL` e Argon2id na configuração mínima; indicação dos Documentos ① e ③ na pasta do ecossistema.
- **§8.3:** referência à ordem de bootstrap (usuário com UUID antes da primeira migração).
- **§10.1:** escopos mínimos de rate limit completos (cadastro/convite, callback OAuth, webhook, páginas públicas e API anônima), limites de entrada, expiração de JWT e de URL pré-assinada.
- **§11:** lista dos 19 testes mínimos do Doc ① §22.1 e comando de execução por app.
- **§12:** DoD com POST + CSRF, rate limit e auditoria (Doc ① §23.5).
- **Anexo A.3:** nomes de rota do login/logout com namespace (`accounts:login`, `accounts:logout`), coerentes com a §4.6 e o Doc ① §9.2.
- **Anexo B:** variáveis opcionais de sobrescrita do baseline (comentadas).
- **Anexo C:** itens de conferência de versão, `.gitignore` e `AUTH_USER_MODEL`.

### Modelo v2.1

- **Renumeração dos documentos:** este passa a ser o **Documento ②** (especificação do projeto); o `dev_environment_guidelines.txt` passa a ser o Documento ③. Referências atualizadas.
- **Temas de design:** a §4.2 deixa de ser uma tabela fixa de cores e passa a registrar o **tema do produto** (modelos habilitados, padrão, paleta, quem altera, escopo). Nova tabela de **layout padrão por tipo de página** (§4.5).
- **Visibilidade das páginas públicas** (§3.5), controlada pelo RBAC; `/` é landing ou login conforme o estado.
- **Login:** ordem do formulário registrada em §4.6 e no DoD.
- **Tenancy:** nova §8.8 (declaração do produto), parâmetro `TENANCY_MODE` e itens de DoD/ADR.
- **RBAC:** novas funcionalidades `site.tema_editar` e `site.visibilidade_publica`, escopo e superadministrador (§6).
- **Topologia (§7) e Anexo A:** `base.html` passa a ser **casca fina** (`{% extends shell_template %}`), com variantes em `templates/layouts/`, componentes em `templates/componentes/`, `static/css/base.css` e rota `/tema.css` (substitui `theme.css`).

### Modelo v2.0

- Reestruturado por domínios: **Produto (PRD)**, **Projeto Técnico (TRD mínimo)** e **Governança**.
- Incluídos PRD, **AppFlow e onboarding**, **landing page**, **briefing de design** (paleta, tipografia, componentes, telas), menus da NAVBAR e **perfis/matriz RBAC** como seções do projeto.
- Arquitetura alterada de **app único** para **apps modulares** em `apps/`, com readme por app.
- Incluídas as seções de dados (UUIDv4, classificação LGPD, arquivos), autenticação/integrações e **parâmetros e exceções de segurança** (§10).
- `base.html` reescrito para ser **compatível com CSP** (sem CSS inline), com Bootstrap/Icons fixados e SRI; tokens movidos para `static/css/theme.css`.
- Correções do modelo anterior: tokens `--bs-primary` não recoloriam `.btn-primary` no Bootstrap 5.3 (agora mapeados em `theme.css`); `message.tags` `error` não corresponde à classe `danger` (agora via `MESSAGE_TAGS`); removida a classe inexistente `fs-7`.
- Corrigida a referência inconsistente a `regras_de_negocio_e_outras_definicoes.md`: o arquivo oficial é **`regras_de_negocio.md`**.

### Modelo v1.0

- Versão inicial: app único, `base.html` com estilos inline, estratégia de testes e DoD.

---

# ANEXOS

---

## Anexo A — Casca fina, `base.css` e ajustes de settings

Implementação de referência do Doc ① §11.5. **Só a variante de casca `topo` é codificada aqui**; as demais variantes (`lateral`, `lateral_recolhivel`, landing, login, lista, formulário, detalhe, painel, erro) são descritas no Doc ① §11.11 e implementam o **mesmo contrato de blocos**.

### A.1. `templates/base.html` (casca fina)

```html
{% extends shell_template %}
```

`shell_template` é fornecido pelo context processor do tema (A.5), por exemplo `layouts/shell/topo.html`. Páginas de domínio continuam estendendo `base.html` e preenchendo apenas os blocos `title`, `meta`, `extra_head`, `page_title`, `page_subtitle`, `toolbar_actions`, `navbar_notifications`, `content` e `extra_js`.

### A.2. `templates/layouts/_assets.html`

```html
{% load static %}
<!-- Bootstrap 5.3.3 e Icons 1.11.3: versão fixa. Preencher integrity (SRI) com o hash oficial de cada arquivo. -->
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
      rel="stylesheet" crossorigin="anonymous" integrity="<SRI_BOOTSTRAP_CSS>">
<link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css"
      rel="stylesheet" crossorigin="anonymous" integrity="<SRI_ICONS_CSS>">
<link href="{% static 'css/base.css' %}" rel="stylesheet">
<link href="{% url 'site:tema_css' %}?v={{ tema_versao }}" rel="stylesheet">
```

> A página `500.html` **não** usa este arquivo: carrega só Bootstrap e `base.css`, sem `/tema.css` e sem context processors (Doc ① §11.12, item 7).

### A.3. `templates/layouts/shell/topo.html` (variante `topo`)

```html
{% load static %}
<!DOCTYPE html>
<html lang="pt-br" data-bs-theme="{{ tema.bs_theme }}" data-tema="{{ tema.slug }}"
      data-raio="{{ tema.raio }}" data-sombra="{{ tema.sombra }}" data-densidade="{{ tema.densidade }}"
      data-movimento="{{ tema.movimento }}" data-tipografia="{{ tema.tipografia }}" data-icones="{{ tema.icones }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}<Nome do Produto>{% endblock %}</title>
    {% block meta %}{% endblock %}
    {% include "layouts/_assets.html" %}
    {% block extra_head %}{% endblock %}
</head>
<body>
    <a class="visually-hidden-focusable" href="#conteudo">Ir para o conteúdo</a>

    <!-- NAVBAR -->
    <nav class="navbar navbar-expand-lg app-navbar sticky-top shadow-sm" data-bs-theme="{{ tema.navbar_bs }}">
        <div class="container-fluid px-4">
            <a class="navbar-brand d-flex align-items-center gap-2 fw-bold" href="/">
                <i class="bi bi-layers-fill"></i> <Nome do Produto>
            </a>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse"
                    data-bs-target="#navMenu" aria-controls="navMenu" aria-expanded="false" aria-label="Alternar menu">
                <span class="navbar-toggler-icon"></span>
            </button>

            <div class="collapse navbar-collapse" id="navMenu">
                <ul class="navbar-nav me-auto mb-2 mb-lg-0">
                    {% if user.is_authenticated %}
                        {# menu_grupos vem de um context processor alimentado pelo RBAC (Doc ① §11.2) #}
                        {% for grupo in menu_grupos %}
                        <li class="nav-item dropdown">
                            <a class="nav-link dropdown-toggle" href="#" role="button"
                               data-bs-toggle="dropdown" aria-expanded="false">
                                <i class="bi {{ grupo.icone }}"></i> {{ grupo.titulo }}
                            </a>
                            <ul class="dropdown-menu">
                                {% for item in grupo.itens %}
                                <li><a class="dropdown-item" href="{{ item.url }}">{{ item.titulo }}</a></li>
                                {% endfor %}
                            </ul>
                        </li>
                        {% endfor %}
                    {% endif %}
                </ul>

                <ul class="navbar-nav ms-auto align-items-center">
                    {% if user.is_authenticated %}
                        {% block navbar_notifications %}{% endblock %}
                        <li class="nav-item dropdown">
                            <a class="nav-link dropdown-toggle d-flex align-items-center gap-2"
                               href="#" role="button" data-bs-toggle="dropdown" aria-expanded="false">
                                <i class="bi bi-person-circle fs-5"></i> {{ user.get_full_name|default:user.get_username }}
                            </a>
                            <ul class="dropdown-menu dropdown-menu-end shadow">
                                <li><a class="dropdown-item" href="#"><i class="bi bi-person me-2"></i>Meu Perfil</a></li>
                                <li><a class="dropdown-item" href="#"><i class="bi bi-gear me-2"></i>Configurações</a></li>
                                <li><hr class="dropdown-divider"></li>
                                <li>
                                    <form method="post" action="{% url 'accounts:logout' %}" class="d-inline">
                                        {% csrf_token %}
                                        <button type="submit" class="dropdown-item text-danger">
                                            <i class="bi bi-box-arrow-right me-2"></i>Sair
                                        </button>
                                    </form>
                                </li>
                            </ul>
                        </li>
                    {% else %}
                        <li class="nav-item">
                            <a class="btn btn-sm btn-login fw-semibold" href="{% url 'accounts:login' %}">
                                <i class="bi bi-box-arrow-in-right"></i> Login
                            </a>
                        </li>
                    {% endif %}
                </ul>
            </div>
        </div>
    </nav>

    <!-- TOOLBAR -->
    <header class="app-toolbar">
        <div class="container-fluid px-4 d-flex justify-content-between align-items-center">
            <div>
                <h1 class="h4 mb-0 fw-bold">{% block page_title %}Visão Geral{% endblock %}</h1>
                <small class="text-muted">{% block page_subtitle %}{% endblock %}</small>
            </div>
            <div class="d-flex gap-2">{% block toolbar_actions %}{% endblock %}</div>
        </div>
    </header>

    <!-- MENSAGENS -->
    <div class="container-fluid px-4">
        {% for message in messages %}
            <div class="alert alert-{{ message.tags|default:'info' }} alert-dismissible fade show" role="alert">
                {{ message }}
                <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Fechar"></button>
            </div>
        {% endfor %}
    </div>

    <!-- CONTEÚDO -->
    <main id="conteudo" class="container-fluid px-4 mb-5">
        {% block content %}{% endblock %}
    </main>

    <footer class="py-3 text-center text-muted small">
        <div class="container-fluid">&copy; 2026 <Nome do Produto> — Todos os direitos reservados.</div>
    </footer>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"
            crossorigin="anonymous" integrity="<SRI_BOOTSTRAP_JS>"></script>
    <script src="{% static 'js/app.js' %}" defer></script>
    {% block extra_js %}{% endblock %}
</body>
</html>
```

> Os nomes de URL `accounts:login` e `accounts:logout` pressupõem `app_name = 'accounts'` (Doc ① §9.2, item 6); ajuste-os se o projeto usar outro namespace. Scripts inline, quando inevitáveis, usam `nonce="{{ csp_nonce }}"` (Doc ① §14). O formulário de login (variantes de `layouts/login/`) segue a ordem do Doc ① §16.2.

### A.4. `static/css/base.css`

Estrutura estática que **consome** os tokens. Os valores de `:root` são o *fallback* (tema Profissional, T05); o `/tema.css` redefine as variáveis `--tema-*`.

```css
:root {
  /* Fallback = T05 Profissional. /tema.css redefine estes valores. */
  --tema-fundo: #F8FAFC;  --tema-destaque: #1E3A8A;  --tema-escrita: #0F172A;
  --tema-destaque-rgb: 30, 58, 138;
  --tema-superficie: #FFFFFF;  --tema-borda: #E2E8F0;  --tema-escrita-suave: #475569;
  --tema-destaque-hover: #1A3278;  --tema-sobre-destaque: #FFFFFF;

  /* Semânticas: fora das três cores (Doc ① §11.7) */
  --sem-sucesso: #16A34A;  --sem-sucesso-hover: #15803D;
  --sem-perigo: #DC2626;   --sem-perigo-hover: #B91C1C;
  --sem-alerta: #D97706;

  /* Eixos de estilo: valores-padrão; os atributos data-* ajustam */
  --raio: .375rem;  --sombra: 0 1px 3px rgba(0, 0, 0, .06);  --espaco: 1;  --duracao: .15s;

  /* Mapeamento para o Bootstrap */
  --bs-primary: var(--tema-destaque);  --bs-primary-rgb: var(--tema-destaque-rgb);
  --bs-secondary: var(--tema-escrita-suave);
  --bs-success: var(--sem-sucesso);  --bs-danger: var(--sem-perigo);  --bs-warning: var(--sem-alerta);
  --bs-body-bg: var(--tema-fundo);   --bs-body-color: var(--tema-escrita);
  --bs-border-color: var(--tema-borda);
  --bs-link-color: var(--tema-destaque);  --bs-link-color-rgb: var(--tema-destaque-rgb);
  --bs-border-radius: var(--raio);
}

/* Eixos de estilo (Doc ① §11.10) */
[data-raio="reto"] { --raio: 0; }          [data-raio="suave"] { --raio: .375rem; }
[data-raio="arredondado"] { --raio: 1rem; } [data-raio="pilula"] { --raio: 2rem; }
[data-sombra="nenhuma"] { --sombra: none; }
[data-sombra="suave"] { --sombra: 0 1px 3px rgba(0, 0, 0, .08); }
[data-sombra="marcada"] { --sombra: 0 6px 18px rgba(0, 0, 0, .18); }
[data-sombra="difusa"] { --sombra: 0 10px 30px rgba(0, 0, 0, .06); }
[data-densidade="compacta"] { --espaco: .75; }
[data-densidade="confortavel"] { --espaco: 1; }
[data-densidade="ampla"] { --espaco: 1.35; }
[data-movimento="nenhum"] { --duracao: 0s; }
[data-movimento="discreto"] { --duracao: .15s; }
[data-movimento="expressivo"] { --duracao: .35s; }
[data-tipografia="arredondada"] { --bs-body-font-family: ui-rounded, "Trebuchet MS", "Segoe UI", sans-serif; }
[data-tipografia="serifa-titulos"] h1, [data-tipografia="serifa-titulos"] h2,
[data-tipografia="serifa-titulos"] h3 { font-family: Georgia, "Times New Roman", serif; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition-duration: 0s !important; animation-duration: 0s !important; scroll-behavior: auto !important; }
}

/* No Bootstrap 5.3 os botões usam variáveis próprias: remapear explicitamente. */
.btn-primary {
  --bs-btn-color: var(--tema-sobre-destaque);  --bs-btn-hover-color: var(--tema-sobre-destaque);
  --bs-btn-bg: var(--tema-destaque);  --bs-btn-border-color: var(--tema-destaque);
  --bs-btn-hover-bg: var(--tema-destaque-hover);  --bs-btn-hover-border-color: var(--tema-destaque-hover);
  --bs-btn-active-bg: var(--tema-destaque-hover); --bs-btn-active-border-color: var(--tema-destaque-hover);
  --bs-btn-disabled-bg: var(--tema-destaque);     --bs-btn-disabled-border-color: var(--tema-destaque);
}
.btn-success {
  --bs-btn-color: #fff;  --bs-btn-hover-color: #fff;
  --bs-btn-bg: var(--sem-sucesso);  --bs-btn-border-color: var(--sem-sucesso);
  --bs-btn-hover-bg: var(--sem-sucesso-hover);  --bs-btn-hover-border-color: var(--sem-sucesso-hover);
  --bs-btn-active-bg: var(--sem-sucesso-hover); --bs-btn-active-border-color: var(--sem-sucesso-hover);
  --bs-btn-disabled-bg: var(--sem-sucesso);     --bs-btn-disabled-border-color: var(--sem-sucesso);
}
.btn-danger {
  --bs-btn-color: #fff;  --bs-btn-hover-color: #fff;
  --bs-btn-bg: var(--sem-perigo);  --bs-btn-border-color: var(--sem-perigo);
  --bs-btn-hover-bg: var(--sem-perigo-hover);  --bs-btn-hover-border-color: var(--sem-perigo-hover);
  --bs-btn-active-bg: var(--sem-perigo-hover); --bs-btn-active-border-color: var(--sem-perigo-hover);
  --bs-btn-disabled-bg: var(--sem-perigo);     --bs-btn-disabled-border-color: var(--sem-perigo);
}

body { min-height: 100vh; display: flex; flex-direction: column; }
.app-navbar { background: var(--tema-destaque); }
.btn-login { background: var(--tema-sobre-destaque); color: var(--tema-destaque); border: 1px solid var(--tema-sobre-destaque); }
.app-toolbar { background: var(--tema-superficie); border-bottom: 1px solid var(--tema-borda);
               padding: calc(.75rem * var(--espaco)) 0; margin-bottom: calc(1.5rem * var(--espaco)); }
.btn { font-weight: 500; display: inline-flex; align-items: center; gap: .375rem;
       transition: background-color var(--duracao), box-shadow var(--duracao), transform var(--duracao); }
.card { background: var(--tema-superficie); border: 1px solid var(--tema-borda);
        border-radius: var(--raio); box-shadow: var(--sombra); }
.form-label { font-weight: 600; font-size: .875rem; }
.form-control:focus, .form-select:focus { border-color: var(--tema-destaque);
        box-shadow: 0 0 0 .25rem rgba(var(--tema-destaque-rgb), .2); }
footer { margin-top: auto; border-top: 1px solid var(--tema-borda); background: var(--tema-superficie); }
```

### A.5. Ajustes em `settings.py` e context processor

```python
from django.contrib.messages import constants as messages
MESSAGE_TAGS = {messages.ERROR: 'danger'}   # alert-danger no Bootstrap

TENANCY_MODE = env('TENANCY_MODE', default='row')   # Doc ① §10.6
TENANCY_ADR = 'ADR-003'             # obrigatório se TENANCY_MODE != 'single' (§13)
ENTRADA_LIMITES_ADR = ''            # só se algum limite passar do teto padrão de 5 MiB (§13)
MFA_OBRIGATORIA = env.bool('MFA_OBRIGATORIA', default=True)   # 2FA para todos; False só com DEBUG=True (§9.3)
MESSAGE_STORAGE = 'django.contrib.messages.storage.session.SessionStorage'   # sem cookie de mensagens (§10.4)

# Destino de cada erro (§4.8; Doc ① §20.5) — repetir o padrão ou ajustar por público
ERROS_DESTINO = {
    'anonimo': {401: 'redirecionar:accounts:login', 403: 'pagina:site:inicio', 404: 'pagina:site:inicio'},
    'autenticado': {403: 'pagina:site:home', 404: 'pagina:site:home'},
}

TEMPLATES[0]['OPTIONS']['context_processors'] += [
    'apps.site.context_processors.tema',
]
```

Contrato do context processor `apps.site.context_processors.tema` (**nunca levanta exceção**: em qualquer falha devolve o tema padrão, Doc ① §11.5):

| Variável | Conteúdo |
| :--- | :--- |
| `tema` | `slug`, `bs_theme` (`light`/`dark`, pela luminância dos Fundos), `navbar_bs` (`light`/`dark`, pela cor de texto sobre Destaque), `raio`, `sombra`, `densidade`, `movimento`, `tipografia`, `icones` |
| `tema_versao` | Hash da versão atual do `/tema.css` |
| `shell_template` | Casca escolhida (ex.: `layouts/shell/topo.html`) |
| `menu_grupos` | Menus da NAVBAR já filtrados pelo RBAC |

---

## Anexo B — `.env.example` do projeto

```env
# Núcleo (Doc ① §4 e §18.4)
SECRET_KEY=
DEBUG=False
ALLOWED_HOSTS=
CSRF_TRUSTED_ORIGINS=
ADMIN_URL=
SITE_DOMINIO=
TENANCY_MODE=row
# MFA_OBRIGATORIA=False   # só no .env de desenvolvimento local (DEBUG=True); ignorada em produção (§9.3)

# Criptografia e assinaturas (FIELD_ENCRYPTION_KEY obrigatória: segredo da 2FA)
FIELD_ENCRYPTION_KEY=
HMAC_KEY=
JWT_SIGNING_KEY=
# SECRET_KEY_FALLBACKS=                # só durante a troca da SECRET_KEY (Doc ① §18.4)

# LNLN (Doc ① §10.4): 64 dígitos hexadecimais, próprios deste projeto
LNLN_CHAVE=
LNLN_BUSCA_MODO=bloquear              # observar, só durante a calibração
# LNLN_ALERTA_TOTAL=100                # falhas por minuto, somando todos
# LNLN_EVENTOS_DIAS=90                 # guarda das buscas que falharam (LGPD)

# Pepper das senhas (Doc ① §16.1): em produção, função do KMS sempre que possível; sem KMS, v1=<chave de 32 ou mais caracteres>
PASSWORD_PEPPERS=
PEPPER_VERSAO=v1
PEPPER_PROVEDOR=apps.accounts.pepper.local

# Cache compartilhado (rate limit em produção)
REDIS_URL=redis://127.0.0.1:6379/1

# Origem das requisições (Doc ① §19.3): endereços exatos dos proxies, ou conexão direta
PROXIES_CONFIAVEIS=
CONEXAO_DIRETA=False

# E-mail via django-anymail (§9.2; Doc ① §16.9)
EMAIL_PROVEDOR=
DEFAULT_FROM_EMAIL=
ACCOUNTS_RECUPERACAO_EMAIL=True
# Chave do provedor (ex.: ANYMAIL_BREVO_API_KEY=)
# SMTP, se EMAIL_PROVEDOR=smtp:
EMAIL_HOST=
EMAIL_PORT=
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=

# OAuth (por provedor habilitado, §9.1)
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=

# Webhooks (§9.4)
WEBHOOK_SECRET_NOME=

# Opcionais: sobrescrevem o baseline do Doc ① §12.3. Descomente só para alterar e NÃO deixe vazias
# (valor vazio quebra a conversão numérica/booleana). Valores finais do projeto: §10.1.
# SECURE_SSL_REDIRECT=
# SECURE_HSTS_SECONDS=
# SECURE_HSTS_INCLUDE_SUBDOMAINS=
# SECURE_HSTS_PRELOAD=
# DATA_UPLOAD_MAX_MEMORY_SIZE=          # até 5242880 (5 MiB) sem ADR; menor é permitido
# DATA_UPLOAD_MAX_NUMBER_FIELDS=
# DATA_UPLOAD_MAX_NUMBER_FILES=
# ENTRADA_ARQUIVO_MAX_BYTES=            # até 5242880 (5 MiB) sem ADR; menor é permitido

# Específicas do projeto (§9.5)
```

---

## Anexo C — Checklist de Preenchimento do Modelo

- [ ] `<nome_do_projeto>`, `<Nome do Produto>` e `<pacote_de_config>` substituídos.
- [ ] §1 (visão, perfis, escopo, módulos) preenchida.
- [ ] §2 AppFlow e onboarding desenhados por perfil.
- [ ] §3 landing definida (conteúdo e tom) e **§3.5 visibilidade pública** (estado inicial e páginas controláveis).
- [ ] §4.2 **tema do produto** (modelos habilitados, padrão, paleta, quem altera) e §4.5 layouts por tipo de página.
- [ ] §4 restante (identidade, tipografia, componentes, telas, incluindo as da conta) preenchido; **§4.8 kit de erros e destinos** definidos no início do projeto.
- [ ] §5 menus da NAVBAR (incluindo Aparência, Visibilidade pública, Usuários, Segurança do acesso e Segurança da conta) e §6 perfis/matriz RBAC preenchidos; **§6.6 catálogo de segregação** e entradas que recebem LNLN iniciados.
- [ ] §8 UUID e LNLN, usuário customizado (com campos de conta), classificação de dados e arquivos (teto até 5 MiB) definidos; **§8.8 tenancy declarado** (`single` se nada for dito); **§8.9 matriz de validação** iniciada.
- [ ] §9 provedores OAuth, recuperação de senha (Modos A e B, provedor de e-mail), sessão, 2FA, expiração do login e integrações definidos.
- [ ] §10 parâmetros, exceções, cabeçalhos/CSP/CORS (§10.3) e inventário de cookies (§10.4) registrados.
- [ ] `regras_de_negocio.md` criado e referenciado em §1.6.
- [ ] `templates/layouts/` e `templates/componentes/` conforme o Doc ① §11.5; todas as variantes de casca em uso implementam o contrato de blocos.
- [ ] SRI preenchido em `layouts/_assets.html` e no script do Bootstrap.
- [ ] readme criado para cada app.
- [ ] `AGENTS.md` na raiz e `IDD_DIR` no `settings.py` apontando para a pasta IDD (Doc ① §0.4).
- [ ] `makesystemagent.md` (Doc ④) com a entrada #001.
- [ ] Caderno `projeto/design/` com os gatilhos da §13 conferidos.
- [ ] **Versão do modelo** (cabeçalho) igual à versão do Doc ① em vigor (3.4).
- [ ] `requirements.txt` (produção) e `requirements.dev.txt` (desenvolvimento) separados, com o destino de cada pacote decidido pelo usuário (Doc ① §3.2 e §7.7).
- [ ] `.gitignore` conforme o Doc ① §4.7 (e `db.sqlite3` se SQLite local).
- [ ] `AUTH_USER_MODEL` com UUID definido antes da primeira migração (§8.3).
