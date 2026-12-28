# regras_de_negocio.md — Regras de Negócio, Multi-Tenant, RBAC e Definições Funcionais

**Projeto:** Hub Central de Gestão e Integração de Marketplaces
**Versão:** 1.2 (MVP)
**Disciplina:** Desenvolvimento Web III — FATEC Olímpia (2026/2), Prof. Me. José Ceron
**Ambiente:** WSL 2 (Ubuntu) em `~/projetos/django/<nome_do_projeto>/`
**Diretrizes Superiores:** `agent_instructions_django.md` (padrão global de ambiente) → `project_spec.md` (arquitetura técnica) → **este documento** (domínio, RBAC, RF/RN)

---

## 0. Nota de Consolidação e Precedência

Este é o arquivo referenciado pela §0.4 do `project_spec.md` como fonte **exclusiva** de escopo funcional, regras de negócio (RN), requisitos funcionais (RF) e modelagem de domínio. Ele consolida em uma única fonte:

- A visão de arquitetura e o escopo de MVP descritos em `Documentacao_Alinhamento_Hub.txt`;
- O rascunho técnico de domínio (matriz RBAC, RF, RN, modelagem preliminar) previamente esboçado como `regras_de_negocio.md`;
- As definições adicionais de multi-tenancy e hierarquia de perfis de acesso fornecidas pela equipe.

**Regra de precedência:** este documento **não** define nada sobre ambiente, isolamento de máquina, Git, `.venv` ou segredos — isso é responsabilidade exclusiva do `agent_instructions_django.md`. Também não redefine o padrão visual, a estrutura de pastas ou a Definition of Done — isso permanece em `project_spec.md`. Em caso de dúvida sobre "onde" algo deve ser implementado (camada, pasta, padrão de botão), consulte `project_spec.md`; em caso de dúvida sobre "o que" o sistema deve fazer e "quem" pode fazer o quê, a fonte é este arquivo.

---

## 1. Visão Geral do Negócio

O sistema é um **Hub Centralizador Multi-Tenant** para gestão de catálogo, preços e estoque, atuando como **Fonte Única da Verdade (Single Source of Truth)** para múltiplas lojas (tenants), sem depender de integração com ERP.

Cada loja cadastrada no Hub mantém seus próprios produtos, categorias, usuários e credenciais de integração com marketplaces, de forma isolada das demais lojas.

O canal de integração prioritário do MVP é o **Mercado Livre** ([developers.mercadolivre.com.br](https://developers.mercadolivre.com.br/pt_br)). A arquitetura de domínio, entretanto, é desenhada para comportar múltiplos canais simultaneamente (Shopee e Magalu estão no backlog — Seção 13), replicando o mesmo fluxo:

```text
                     ┌────────────────────────────┐
                     │        HUB CENTRAL          │
   Dados do Produto  │  (Fonte única da verdade)   │  Envio do fluxo de dados
   Atualização Preço │                              │─────────────────────────▶ Mercado Livre
   Estoque           │   Loja A · Loja B · Loja C   │─────────────────────────▶ Shopee (backlog)
                     │                              │─────────────────────────▶ Magalu (backlog)
                     └──────────────▲───────────────┘
                                    │
                     Webhook de venda / pedido (RF-06)
                                    │
                            Marketplace integrado
```

Sem ERP, **toda** manutenção de dados (preço, estoque, descrição) ocorre manualmente ou via automações internas do próprio Hub — não há sincronização automática com nenhum sistema externo de gestão.

---

## 2. Modelo Multi-Tenant (Lojas)

### 2.1. Conceito de Tenant

Cada **Loja** cadastrada é um tenant isolado. Nenhuma entidade de domínio (usuário, produto, categoria, log) pode ser lida, criada ou alterada fora do escopo da própria loja — exceto pelo perfil `DEV`, que possui visão global.

### 2.2. Exemplo Ilustrativo

O exemplo abaixo é apenas didático, para fixar o conceito de isolamento — não representa dados reais:

| Loja (Tenant) | Slug | Usuários vinculados (exemplos) | Visibilidade cruzada |
|---|---|---|---|
| Loja A | `loja-a` | 1 ADMIN, 1 SUPERVISOR, N USUÁRIO | Loja A não enxerga dados de B/C |
| Loja B | `loja-b` | 1 ADMIN, N USUÁRIO | Loja B não enxerga dados de A/C |
| Loja C | `loja-c` | 1 ADMIN, 1 SUPERVISOR, N USUÁRIO | Loja C não enxerga dados de A/B |
| — | — | Usuário(s) `DEV` | Enxerga e opera em A, B e C |

### 2.3. Isolamento de Dados (ver RN-01)

Toda consulta feita por managers/views deve filtrar obrigatoriamente por `loja=request.user.perfil.loja`, exceto quando `request.user.perfil.papel == 'DEV'`. Esse filtro é mandatório em produtos, categorias, histórico de preços e logs de sincronização/auditoria.

### 2.4. Escopo de Cadastro de Loja

O **cadastro, edição e ativação de uma nova Loja (tenant)** — incluindo o registro das credenciais de integração com o Mercado Livre (`meli_client_id`, `meli_client_secret`, tokens) — é uma operação restrita **exclusivamente ao perfil `DEV`**. Nenhum outro perfil, incluindo `ADMIN`, pode criar ou desativar uma loja. Isso é intencional: `ADMIN` administra o conteúdo *dentro* de uma loja já provisionada, mas o provisionamento do tenant em si é uma operação de escopo geral do sistema (RF-01).

---

## 3. Perfis de Usuário e RBAC (Grupos de Utilizadores)

### 3.1. Princípio de Exclusividade

Todo usuário do sistema (`auth.User`) **deve** estar vinculado a exatamente **um** registro de perfil (`PerfilUsuario`), com exatamente **um** papel entre `DEV`, `ADMIN`, `SUPERVISOR` e `USUARIO` (ver RN-03). Não existe usuário sem papel, nem usuário com mais de um papel simultâneo.

### 3.2. Definição dos Perfis

**DEV — Escopo Geral (todas as Lojas)**
Acesso irrestrito, tanto em definições de desenvolvimento (Django Admin, configuração técnica, criação de tenants) quanto em qualquer regra administrativa que venha a ser definida em qualquer loja. É o único perfil que enxerga e atua sobre múltiplas lojas simultaneamente. `loja` é `null` neste perfil, pois seu escopo não é vinculado a um único tenant.

**ADMIN — Escopo da Loja vinculada**
Acesso geral **dentro da sua própria loja**, incluindo qualquer regra administrativa definida para aquele tenant: gestão de usuários da loja (criar/editar `SUPERVISOR` e `USUARIO`, mas nunca `DEV`), CRUD completo de produtos e categorias, alteração de preço/estoque e disparo de sincronização/publicação de anúncios.

**SUPERVISOR — Escopo intermediário**
Acesso intermediário entre `ADMIN` e `USUÁRIO`, dentro da sua própria loja: pode visualizar usuários (mas não criar/editar/desativar), tem CRUD completo de produtos e categorias, altera preço e estoque, e pode disparar sincronização e publicação de anúncios. Não gerencia usuários nem configura credenciais de integração da loja.

**USUÁRIO — Escopo restrito**
O perfil com maiores restrições, dentro da sua própria loja: sem qualquer acesso à gestão de usuários; pode criar e editar produtos e categorias, porém com restrições (ver 3.3 e Seção 5); não altera preço de venda (apenas visualiza); pode realizar apenas uma baixa pontual de estoque (ex.: registro de avaria/perda), não ajustes gerais; visualiza logs de sincronização, mas não os dispara.

### 3.3. Matriz de Permissões por Ação

| Ação | DEV | ADMIN | SUPERVISOR | USUÁRIO |
|---|:---:|:---:|:---:|:---:|
| Criar / editar / desativar Loja (Tenant) | ✅ (global) | ❌ | ❌ | ❌ |
| Configurar credenciais de integração (Mercado Livre) da loja | ✅ | ✅ (só a própria) | ❌ | ❌ |
| Criar / editar usuário `ADMIN` | ✅ | ❌ | ❌ | ❌ |
| Criar / editar usuário `SUPERVISOR` ou `USUARIO` | ✅ | ✅ (só na própria loja) | ❌ | ❌ |
| Visualizar lista de usuários da loja | ✅ | ✅ | ✅ (view only) | ❌ |
| Criar / editar Categoria de Produto | ✅ | ✅ | ✅ | ✅ (com restrições, §5.3) |
| Criar / editar Produto (dados descritivos: nome, SKU, descrição, categoria) | ✅ | ✅ | ✅ | ✅ (com restrições, §5.3) |
| Excluir Produto / Categoria | ✅ | ✅ | ✅ | ❌ |
| Alterar Preço de Venda | ✅ | ✅ | ✅ | ❌ (visualiza apenas) |
| Ajustar Estoque (entrada/correção geral) | ✅ | ✅ | ✅ | ❌ (visualiza apenas) |
| Baixa pontual de estoque (avaria/perda) | ✅ | ✅ | ✅ | ✅ |
| Disparar publicação de anúncio no marketplace | ✅ | ✅ | ✅ | ❌ |
| Disparar sincronização manual (preço/estoque) | ✅ | ✅ | ✅ | ❌ |
| Visualizar Logs de Sincronização | ✅ (todas as lojas) | ✅ (própria loja) | ✅ (própria loja) | ✅ (própria loja, view only) |
| Visualizar Auditoria | ✅ (todas as lojas) | ✅ (própria loja) | ✅ (própria loja) | ❌ |
| Consultar a matriz de permissões (RBAC) | ✅ | ✅ (view only) | ❌ | ❌ |
| Alterar a matriz de permissões (RBAC) | ✅ (vale para todas as lojas) | ❌ | ❌ | ❌ |
| Acessar Django Admin | ✅ | ❌ | ❌ | ❌ |

> Esta matriz é a fonte oficial de decisão para `@login_required` + checagem de papel em views, e para os testes de **Ownership Check** exigidos em `project_spec.md` (§6.6 e §11).

### 3.4. Regras de Atribuição de Papel

- Somente `DEV` pode atribuir o papel `DEV` a um usuário.
- `ADMIN` só pode criar/editar usuários com papel `SUPERVISOR` ou `USUARIO`, e apenas dentro da própria loja.
- Nenhum usuário pode alterar o próprio papel.
- A troca de papel de um usuário deve gerar registro em `LogAuditoria`.

---

## 4. Cadastro de Usuários — Regras Específicas (RF-02)

- Toda conta de usuário é obrigatoriamente vinculada a **uma única Loja** e a **um único papel**, exceto o papel `DEV`, cuja `loja` é `null` (escopo global).
- `PerfilUsuario` possui relação `OneToOne` com `auth.User` — um usuário Django nunca pode ter mais de um perfil ativo (RN-03).
- O cadastro de usuário dentro de uma loja é permitido a `DEV` (qualquer loja) e a `ADMIN` (apenas a sua própria loja), conforme a matriz da Seção 3.3.
- `SUPERVISOR` e `USUÁRIO` não possuem, em nenhuma hipótese, acesso à criação ou edição de outros usuários.

---

## 5. Cadastro de Produtos e Categorias — Regras Específicas (RF-03)

### 5.1. Campos Mínimos do Produto

`id` (interno), `sku`, `nome`, `descricao`, `preco` (base), `estoque` (saldo), `status`, `categoria` (FK), `loja` (FK), `meli_item_id` (ID do anúncio vinculado no Mercado Livre), `status_sincronizacao`.

### 5.2. Regras de Unicidade e Validação

- **RN-02:** `sku` é único por loja (`unique_together = ['loja', 'sku']`) — lojas diferentes podem reutilizar o mesmo SKU sem conflito.
- **RN-06:** nenhum produto pode ser salvo ou sincronizado com `preco <= 0` ou `estoque < 0`. Preço **vazio** significa "a definir": o produto pode ser salvo, mas não ativado, publicado nem sincronizado.
- **RN-10:** preço de venda abaixo do custo de aquisição só é salvo com confirmação explícita dos valores exibidos.

### 5.3. Restrições do Perfil `USUÁRIO` sobre Produtos/Categorias

O perfil `USUÁRIO` pode criar e editar os campos **descritivos** do produto (nome, SKU, descrição, categoria, status), mas:

- **não** pode alterar `preco` (campo somente leitura para este perfil);
- **não** pode fazer ajuste geral de `estoque`, apenas registrar uma baixa pontual (ex.: perda/avaria), sempre com motivo obrigatório e registro em `LogAuditoria`;
- **não** pode excluir produtos ou categorias.

---

## 6. Integração com Marketplaces — Mercado Livre (Prioridade do MVP)

### 6.1. Ordem de Prioridade Funcional

A **primeira função ativa de integração** a ser implementada é a **Atualização de Preços** (RF-05) via API do Mercado Livre — ou seja, o fluxo de "Hub → Marketplace" (preço local mudou → `PUT /items/{item_id}`) tem prioridade de desenvolvimento sobre a publicação automatizada de novos anúncios (RF-04). A documentação oficial de referência é a [API do Mercado Livre](https://developers.mercadolivre.com.br/pt_br).

### 6.2. Credenciais por Loja

Cada Loja mantém suas próprias credenciais Mercado Livre (`meli_client_id`, `meli_client_secret`, `meli_access_token`, `meli_refresh_token`), reforçando o isolamento multi-tenant: nenhuma loja compartilha ou reutiliza credenciais de outra.

### 6.3. Publicação de Anúncios (RF-04)

Após a atualização de preços estar estável, o sistema deve automatizar o disparo e a criação de anúncios no(s) marketplace(s) integrados a partir do cadastro do produto no Hub.

### 6.4. Extensibilidade Futura

A camada de integração deve ser desenhada de forma desacoplada (ex.: um serviço por canal) para permitir a adição de Shopee e Magazine Luiza no futuro (Seção 13) sem reescrever a lógica central de preço/estoque.

---

## 7. Sincronização de Estoque (Event-Driven)

### 7.1. Webhook de Vendas (RF-06)

Endpoint público `/webhook/mercadolivre/` recebe notificações (`orders_v2` / `shipments`) do Mercado Livre. `services.processar_webhook_venda(payload)` valida autenticidade e identifica a Loja/Item correspondente.

### 7.2. Baixa de Estoque e Estoque Virtual (RF-07 / RN-05)

A baixa ocorre sob `transaction.atomic()` com `select_for_update()`, pela mesma regra em todos os canais. Decisão no ADR 027.

**Os dois saldos**

- **Estoque real:** unidades físicas. Nunca fica negativo, e só ele é publicado nos canais. Em 0, a venda encerra.
- **Estoque virtual:** unidades já vendidas sem saldo real. Vai de 0 para baixo. Não soma ao estoque e não disponibiliza produto para venda.

**Para que serve**

O virtual cobre só o intervalo entre o real chegar a 0 e o canal encerrar as vendas. Ao zerar, o Hub pede ao canal o saldo 0 e só considera enviado o que ele confirmar (§7.3); o virtual nunca é publicado nem reabre a venda. As vendas que escaparem nesse intervalo **entram todas**, sem limite de quantidade, se o SKU estiver ativado.

**Ativação**

- **Na loja:** o módulo Estoque Virtual vem ligado em todas. Só o `DEV` pode desligá-lo.
- **No SKU:** nasce desativado. O `ADMIN` da loja decide quais ativar na tela Catálogo → Estoque Virtual. O `DEV` também tem acesso; `SUPERVISOR` e `USUARIO`, não. A tela filtra por SKU ou nome, situação, saldo e categoria.

**Venda maior que o real**

As unidades reais existentes saem do estoque. A falta segue a tabela, e o seller é avisado:

| Situação do SKU | O que acontece com a falta |
|---|---|
| Virtual ativo na loja e no SKU | Entra como negativo no virtual; o pedido segue |
| Virtual desligado na loja ou no SKU | Pedido **retido** |

**Pedido retido: decisão do seller**

| Decisão | Condição | Efeito |
|---|---|---|
| Aceitar | Virtual ativo na loja e no SKU | A falta entra no virtual (o SKU foi ativado depois da venda) |
| Atender | O estoque real cobre a falta | Baixa do real |
| Cancelar | Pedido retido, ou com unidades no virtual | Some o negativo do pedido; as unidades reais voltam |

Nenhuma venda é cancelada automaticamente. A retenção existe só no Hub: o prazo do marketplace continua correndo, e o cancelamento precisa ser feito também no canal.

**Entrada de unidades** (nota, balanço ou devolução)

Abate primeiro o virtual, cobrindo os pedidos mais antigos. Só depois de zerá-lo soma ao real. Exemplo:

| Momento | Real | Virtual |
|---|---|---|
| Antes | 1 | 0 |
| Venda de 5 | 0 | -4 |
| Entrada de 3 | 0 | -1 |
| Entrada de 10 | 9 | 0 |

A entrada não libera pedidos retidos sozinha: o seller escolhe atender.

**Virtual negativo é pedido que precisa de tratamento.** Enquanto não for zerado, por entrada ou balanço:

- o SKU não pode ser desativado nem excluído;
- a loja não pode desligar o módulo.

### 7.3. Broadcast Multi-Canal (RF-08)

Depois que a venda é gravada, o Hub envia o saldo novo a todos os anúncios do produto, inclusive ao que vendeu (ADR 028):

1. **Só conta como enviado o que o canal confirmar.** Até lá, o anúncio fica pendente.
2. **Se falhar, o Hub tenta de novo** após 1, 2, 5, 15, 30 e 60 minutos e, depois, a cada hora. Isso exige o comando `reenviar_estoque` agendado no servidor.
3. **O seller é avisado no topo da tela**, com o nome do canal, em **qualquer marketplace**. A tela "Estoque a confirmar" mostra o motivo e permite tentar na hora ou informar que o saldo já foi ajustado no canal.

| Canal | Envio do estoque |
|---|---|
| Mercado Livre | Pela API, com confirmação e nova tentativa |
| Shopee, Magalu e Amazon | Ainda sem integração: o Hub avisa, e a pessoa ajusta o saldo direto no canal |

Enquanto o canal não confirma, ele pode continuar vendendo. Essas vendas seguem a §7.2.

---

## 8. Regras de Negócio (RN) — Lista Consolidada

A coluna **Situação no código** foi conferida em 27/12/2026, por leitura do código. Regra marcada como parcial ou a conferir **não pode ser tratada como garantida** pelo sistema.

| ID | Regra | Situação no código |
|---|---|---|
| RN-01 | Isolamento multi-tenant rigoroso: toda entidade de domínio (Categoria, Produto, Variação, HistoricoPreco, LogSincronizacao, LogAuditoria) possui FK obrigatória para Loja; consultas filtram por `loja=request.user.perfil.loja`, salvo papel `DEV`. | Implementada. `apps/core/test_rotas.py` testa todas as rotas com UUID, as telas, os filtros e os códigos enviados em formulários. O Django Admin, restrito à equipe do sistema, fica fora da varredura |
| RN-02 | Unicidade de SKU por loja: `unique_together = ['loja', 'sku']`. | Implementada (`unique_together`) |
| RN-03 | Unicidade de perfil por usuário: um `auth.User` possui no máximo um `PerfilUsuario` ativo, com papel exclusivo entre `DEV`, `ADMIN`, `SUPERVISOR`, `USUARIO`. | Implementada (`OneToOneField`) |
| RN-04 | Fonte única da verdade (sem ERP): nenhuma alteração de estoque/preço é aceita de fontes externas não autenticadas; toda alteração manual gera `LogAuditoria`. | A conferir: não verificado se **toda** alteração manual gera auditoria |
| RN-05 | O estoque real nunca fica negativo, e só ele é publicado para venda. Ao zerar, o Hub envia 0 aos canais, tenta de novo até a confirmação e avisa o seller enquanto ela não vier, em qualquer marketplace (§7.3). A venda que escapar antes disso entra como negativo no estoque virtual, se ele estiver ativo na loja e no SKU. Fora disso, o pedido fica retido até a decisão do seller. Nenhuma venda é cancelada automaticamente. Funcionamento na §7.2. | Implementada, com testes (`apps/pedidos/test_estoque_virtual.py`) e restrição no banco. Duas vendas simultâneas só são exercitadas no painel `/testes/`, fora da suíte |
| RN-06 | Bloqueio de dados inválidos: nenhum produto é salvo/sincronizado com `preco <= 0` ou `estoque < 0`. Preço vazio significa "a definir" e impede ativar, publicar e sincronizar. | **Preço:** implementada no formulário, no model, no banco e nos conectores, com testes (`apps/catalogo/test_preco.py`). **Estoque real negativo:** barrado no formulário, na baixa e no banco (RN-05) |
| RN-07 | Criação de Loja (tenant) é operação exclusiva do perfil `DEV`. | Implementada (`DevRequiredMixin`) |
| RN-08 | Atribuição do papel `DEV` a um usuário é operação exclusiva de outro usuário `DEV`. | Implementada (`pode_criar_usuario`, `pode_alterar_papel`) |
| RN-09 | O perfil `USUÁRIO` não altera `preco` de produto nem faz ajuste geral de `estoque` — apenas baixa pontual justificada. | Implementada no formulário e nas telas de estoque; a matriz RBAC não pode ampliar esse limite, com testes (`apps/accounts/test_matriz.py`) |
| RN-10 | Preço de venda abaixo do custo de aquisição exige confirmação explícita no cadastro e na edição; a confirmação vale só para os valores exibidos e é registrada na auditoria. Sem custo informado, não há comparação. | Implementada no formulário de produto, com testes. Não cobre o Django Admin nem o preço digitado ao publicar um anúncio |
| RN-11 | Margem mínima: anúncio ou campanha com margem líquida abaixo da margem mínima de segurança da loja só é ativado com confirmação explícita, registrada na auditoria. | **Não implementada.** O simulador só avisa (`ALERTA_ELASTICIDADE` ou `PREJUIZO`); nada impede ativar ou publicar |
| RN-12 | Trava de limite na sincronização (ADR-007): queda de preço acima de 50%, alta acima de 100% ou zeramento de estoque em lote (mais de 5 itens ou mais de 50% do lote) exigem confirmação. | **Parcial.** A trava de preço funciona no serviço, com testes, mas a sincronização manual pelas telas envia `forcar=True` e passa por cima dela. A trava de lote existe e tem testes, mas nenhuma tela ou serviço a chama. Limite por janela de tempo e *circuit breaker* por falhas da API não existem |

---

## 9. Requisitos — Lista Consolidada

Esta seção reúne, desde 27/12/2026, os requisitos que estavam no `requisitos.md` (catálogo da disciplina Desenvolvimento Web III, Sprint 3). **A numeração abaixo é a única em vigor**; a correspondência com a antiga está na §9.4.

### 9.1. Requisitos Funcionais (RF)

| ID | Funcionalidade | Perfil Mínimo |
|---|---|---|
| RF-01 | Gestão de Tenants (Lojas): cadastro, edição e isolamento dos dados de cada loja (RN-01). | DEV |
| RF-02 | Gestão de Usuários: criação de contas vinculadas a uma loja e a um único papel. | ADMIN (loja) / DEV (global) |
| RF-03 | CRUD de Categorias e Produtos. | USUÁRIO (loja), com restrições — §5.3 |
| RF-04 | Anúncios: publicação no Mercado Livre e vínculo de produtos a anúncios, inclusive kits (composição de vários produtos em um anúncio). | SUPERVISOR (loja) |
| RF-05 | Atualização de Preços no marketplace (primeira função ativa — §6.1). | SUPERVISOR (loja) |
| RF-06 | Webhook de Vendas: endpoint público para eventos `orders_v2` / `shipments`, com assinatura e idempotência. | Sistema / Externo |
| RF-07 | Baixa automática de estoque após evento de venda. | Sistema / Services |
| RF-08 | Sincronização multi-canal (broadcast) de saldo remanescente. | Sistema / Services |
| RF-09 | Autenticação por credenciais e 2FA, com acesso conforme o papel. O token JWT está previsto, mas nenhuma rota o emite. | Todos |
| RF-10 | Conexão da loja com os marketplaces (OAuth 2.0), com credenciais criptografadas. | Conforme a matriz RBAC (`project_spec.md` §6.3) |
| RF-11 | Simulador de viabilidade: comissões, frete, custos e margem líquida. | Conforme a matriz RBAC (`project_spec.md` §6.3) |

### 9.2. User Stories

| RF | User Story (Como / Quero / Para) | Módulo | Prioridade |
|---|---|---|---|
| RF-01 / RN-01 | **Como** lojista de uma organização, **quero** que todos os meus produtos, pedidos, integrações e relatórios financeiros sejam estritamente isolados da minha loja, **para** impedir qualquer vazamento de dados entre empresas distintas na mesma infraestrutura. | `apps.tenancy` | Essencial (P0) |
| RF-03 / RF-04 (kits) | **Como** gestor de catálogo, **quero** cadastrar produtos simples, variações de SKU e kits compostos por múltiplos itens, **para** que o estoque dos componentes unitários seja abatido corretamente quando um kit for vendido em um marketplace. | `apps.catalogo` | Alta (P1) |
| RF-04 | **Como** lojista, **quero** vincular produtos do meu catálogo local a anúncios específicos em múltiplos marketplaces parceiros, **para** atualizar títulos, preços e status de forma centralizada. | `apps.anuncios` | Alta (P1) |
| RF-06 | **Como** sistema integrado, **quero** receber notificações assíncronas de vendas originadas nos marketplaces e validar sua assinatura HMAC e idempotência, **para** garantir que nenhum pedido seja processado em duplicidade. | `apps.pedidos` | Essencial (P0) |
| RF-07 / RF-08 | **Como** lojista, **quero** que uma venda em qualquer canal reduza imediatamente e atomicamente o estoque local e envie o saldo atualizado para todos os outros canais integrados, **para** prevenir o risco operacional de ruptura de estoque. | `apps.pedidos` / `apps.catalogo` | Essencial (P0) |
| RF-09 / RF-02 | **Como** lojista ou administrador, **quero** autenticar via credenciais seguras ou token Bearer JWT e ter acesso restrito conforme meu papel (DEV, ADMIN, SUPERVISOR, USUARIO), **para** garantir que dados sensíveis da loja não sejam expostos a operadores não autorizados. | `apps.accounts` | Essencial (P0) |
| RF-10 | **Como** lojista, **quero** conectar minhas contas de vendedores (Mercado Livre, Shopee, Amazon) autorizando tokens OAuth2 e salvando credenciais com criptografia, **para** permitir a sincronização automatizada sem expor chaves de API. | `apps.marketplaces` | Essencial (P0) |
| RF-11 | **Como** vendedor multicanal, **quero** simular o preço de venda de um anúncio deduzindo comissões de marketplace, frete e custos fixos/variáveis, **para** identificar a margem líquida real e evitar prejuízos antes de ativar uma campanha. | `apps.financeiro` | Alta (P1) |

No código, o kit é modelado no anúncio (`AnuncioComposicao`, ADR-009), e não no cadastro do produto. A RF-05 não tinha *user story* no catálogo.

### 9.3. Requisitos Não-Funcionais (RNF)

| ID | Requisito | Descrição e métrica de aceite | Situação (27/12/2026) |
|---|---|---|---|
| RNF-01 | Segurança criptográfica em repouso | Tokens OAuth2, senhas de aplicação e segredos de webhook gravados no banco são criptografados com Fernet (AES-128-CBC com HMAC-SHA256). | Campo criptografado em uso (`EncryptedTextField`); conferência de todos os campos pendente |
| RNF-02 | Desempenho | Endpoints da API e telas respondem a requisições locais em menos de 200 ms, em condições normais. | Não medido |
| RNF-03 | Cobertura de testes | Cobertura mínima de 40%, conferida pelo CI em cada Pull Request. | Mínimo definido no `pyproject.toml`; não conferido se o CI de fato reprova abaixo dele |
| RNF-04 | Idempotência de eventos | Retransmissão de webhook não gera baixa de estoque duplicada. | Implementada pela chave única (loja, canal, pedido). O texto original previa hash SHA-256 do payload, que não é usado para isso |
| RNF-05 | Diretrizes FATEC Web III | Política de IA declarada, lint com Ruff e papéis rotativos do Scrum no Taiga.io, onde os requisitos são rastreados. | Cabeçalho de IA e Ruff em uso; o Taiga fica fora do repositório |

### 9.4. Correspondência com a numeração antiga do `requisitos.md`

| Antigo | Atual | | Antigo | Atual |
|---|---|---|---|---|
| RF-01 | RF-09 e RF-02 | | RF-07 | RF-06 |
| RF-02 | RF-01 e RN-01 | | RF-08 | RF-07 e RF-08 |
| RF-03 | RF-03 e RF-04 (kits) | | RN-01 | RN-01 |
| RF-04 | RF-10 | | RN-02 | RN-11 |
| RF-05 | RF-11 | | RN-03 | RN-12 |
| RF-06 | RF-04 | | RN-04 | RN-05 |

Os RNF mantêm os números. Cartões do Taiga e entregas anteriores a 27/12/2026 usam a numeração antiga.

---

## 10. Modelagem de Dados Preliminar (models.py)

**Loja (Tenant)**
`nome` (CharField), `slug` (SlugField, unique), `ativo` (BooleanField), `criado_em` (DateTimeField), `meli_client_id`, `meli_client_secret`, `meli_access_token`, `meli_refresh_token`.

**PerfilUsuario**
`usuario` (OneToOneField → `auth.User`, cascade), `loja` (ForeignKey → Loja, `null=True` apenas para papel `DEV`), `papel` (CharField, choices: `DEV`, `ADMIN`, `SUPERVISOR`, `USUARIO`).

**Categoria**
`loja` (FK), `nome` (CharField), `slug` (SlugField).

**Produto**
`loja` (FK), `categoria` (FK), `sku` (CharField), `nome` (CharField), `descricao` (TextField), `preco` (DecimalField), `estoque` (IntegerField), `meli_item_id` (CharField), `status_sincronizacao` (CharField, choices).

**LogSincronizacao / LogAuditoria**
`loja` (FK), `produto` (FK), `evento` (CharField), `payload` (JSONField), `status` (CharField), `criado_em` (DateTimeField).

---

## 11. Fluxos de Serviços (services.py)

**Atualização Manual de Preço**
1. `ADMIN`/`SUPERVISOR` edita o preço via formulário validado (`forms.py`).
2. `services.atualizar_preco_produto(produto, novo_preco, usuario)` grava histórico sob transação atômica.
3. Dispara `PUT /items/{item_id}` para a API do Mercado Livre.
4. Registra retorno em `LogSincronizacao` e atualiza status na interface.

**Webhook de Vendas (Event-Driven)**
1. Endpoint `/webhook/mercadolivre/` recebe notificação JSON.
2. `services.processar_webhook_venda(payload)` valida autenticidade e identifica Loja/Item.
3. Executa `Produto.objects.select_for_update()` sob `transaction.atomic()` e abate a quantidade vendida.
4. Dispara atualização de estoque para os demais anúncios/marketplaces vinculados (RF-08).

---

## 12. Ordem de Prioridade de Implementação (Roadmap do MVP)

1. CRUD de Loja (Tenant) — escopo `DEV` (RF-01).
2. Cadastro de Usuários com RBAC (RF-02).
3. Cadastro de Produtos e Categorias (RF-03).
4. **Integração Mercado Livre — Atualização de Preços** (RF-05) — primeira função ativa de integração externa.
5. Publicação automatizada de Anúncios (RF-04).
6. Webhook de Vendas e Baixa Automática de Estoque (RF-06 / RF-07).
7. Broadcast Multi-Canal (RF-08) — efeito pleno apenas com um segundo marketplace integrado.

---

## 13. Backlog Futuro (Fora do Escopo do MVP)

- **Motor de Inteligência Financeira:** validação algorítmica de viabilidade de campanhas promocionais, cruzando preço de venda, taxas da plataforma, custos fixos/variáveis e margem líquida.
- **Integração com Novos Canais:** conectores para Shopee e Magazine Luiza, reutilizando a arquitetura desacoplada de integração (§6.4).
- **Módulo de Conciliação Financeira:** fechamento de repasses de marketplaces e taxas de envio.

---

## 14. Relação com Outros Documentos do Projeto

| Assunto | Onde consultar |
|---|---|
| Ambiente, Git, `.venv`, segredos, fluxo de branches/PR | `agent_instructions_django.md` |
| Estrutura de pastas, `settings.py`, padrão visual (Bootstrap), Estratégia de Testes, Definition of Done | `project_spec.md` |
| Domínio, RBAC, multi-tenant, RF/RN/RNF, *user stories*, modelagem, fluxos de serviço | Este documento |

---

## 15. Registro de Alterações

### v1.2 — 27/12/2026
- RN-05 reescrita com o estoque virtual por SKU e o pedido retido (§7.2, ADR 027). Agora está codificada e testada.

### v1.1 — 27/12/2026
- Incorporado o `requisitos.md`, que deixou de existir como arquivo: RF-09 a RF-11, *user stories*, RNF-01 a RNF-05, RN-11 e RN-12, com a tabela de correspondência (§9.4).
- Situação da RN-05 corrigida: constava como implementada, mas o saldo negativo não é bloqueado.

### v1.0
- Consolidação inicial a partir de `Documentacao_Alinhamento_Hub.txt`, do rascunho técnico anterior (`regras_de_negocio.md`) e das definições adicionais de multi-tenancy e hierarquia de perfis (`DEV`, `ADMIN`, `SUPERVISOR`, `USUARIO`).
- Adicionada Matriz de Permissões por Ação (§3.3).
- Adicionada Ordem de Prioridade de Implementação (§12), definindo a Atualização de Preços via Mercado Livre como primeira função ativa de integração.
- Explicitada a restrição de criação de Loja (tenant) ao perfil `DEV` (RN-07) e de atribuição do papel `DEV` a outro `DEV` (RN-08).
