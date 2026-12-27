# Os códigos foram gerados com auxilio de I.A.
# Índice Consolidado de Decisões de Arquitetura (ADRs)

> **Disciplina:** Desenvolvimento Web III — FATEC Olímpia (2026/2)  
> **Professor:** Prof. Me. José Ceron  
> **Repositório:** [https://github.com/web3-fatec-olimpia-2026-2/hub_central_marketplace](https://github.com/web3-fatec-olimpia-2026-2/hub_central_marketplace)  
> **Status:** Sprint 3 — Catálogo e Rastreabilidade Arquitetural

---

## 1. Visão Geral das ADRs

Este repositório adota a prática de **Architecture Decision Records (ADRs)** para registrar todas as decisões de design, padrões de projeto (*GoF* e arquiteturais) e trade-offs adotados pela equipe técnica ao longo das sprints.

Os documentos detalhados individuais encontram-se salvos no diretório [`idd_v3.4/projeto/design/`](design/), e a tabela abaixo consolida o índice completo para avaliação docente e auditoria.

---

## 2. Matriz Consolidada de Decisões (ADR-001 a ADR-023)

| Código | Título da Decisão | Padrão / Princípio Envolvido | Problema / Motivação | Decisão Adotada | Documento Completo |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ADR-001** | Decisão de Projeto e Escopo Base | Monólito Modular (Django MTV + REST) | Definir arquitetura que suporte evolução incremental sem sobrecarga inicial de microserviços. | Adoção do Django 5 com apps desacoplados por bounded context e banco relacional. | [Ver ADR-001](design/adr-001-decisao-de-projeto.md) |
| **ADR-002** | Validação de Regras de Negócio na Camada de Domínio | Domain Service / Fat Models vs Clean Services | Centralizar lógicas de cálculo de taxas e comissões impedindo regras espalhadas em controllers. | Criação de serviços especializados de domínio em `services.py`, mantendo views focadas em HTTP. | [Ver ADR-002](design/adr-002-validacao-regras-de-negocio.md) |
| **ADR-003** | Isolamento Estrito Multi-Tenant e RBAC | Shared Database with Discriminator Column (Loja) | Garantir que múltiplos lojistas utilizem a mesma infraestrutura sem risco de vazamento de dados. | Modelo `Loja` com chave estrangeira mandatória em todas as tabelas de negócio e RBAC em 4 papéis. | [Ver ADR-003](design/adr-003-isolamento-multi-tenant-e-rbac.md) |
| **ADR-004** | Segurança e Criptografia de Credenciais OAuth | Criptografia Simétrica em Repouso (Fernet AES-128) | Proteger chaves de API e tokens de lojistas contra extração em caso de dump acidental de banco. | Implementação de campo customizado cifrado com `cryptography.fernet` via chave `FIELD_ENCRYPTION_KEY`. | [Ver ADR-004](design/adr-004-seguranca-e-criptografia-de-credenciais-oauth.md) |
| **ADR-005** | Padrão Strategy para Conectores de Marketplaces | **Strategy Pattern (GoF)** | Suportar integração simultânea com Mercado Livre, Shopee e Amazon com contratos intercambiáveis. | Interface abstrata `BaseMarketplaceConnector` com implementações concretas especializadas por canal. | [Ver ADR-005](design/adr-005-padrao-strategy-para-conectores-de-marketplaces.md) |
| **ADR-006** | Padrão Observer via Django Signals para Estoque | **Observer Pattern (GoF)** | Desacoplar a baixa de estoque da lógica específica de disparo de atualizações para canais externos. | Utilização de `signals` (`post_save`) para notificar os conectores de canais quando o saldo for alterado. | [Ver ADR-006](design/adr-006-padrao-observer-signals-sincronizacao-estoque.md) |
| **ADR-007** | Trava de Limite (Guardrail) na Sincronização | **Trava de Limite** (validação de precondição) | Erro de digitação ou de dados podia publicar preço anômalo ou zerar muitos anúncios de uma vez. | Bloqueio de queda de preço acima de 50%, alta acima de 100% e zeramento em lote, com confirmação do operador. Uso atual: RN-12 do [regras_de_negocio.md](regras_de_negocio.md). | [Ver ADR-007](design/adr-007-padrao-trava-de-limite-guardrail-sincronizacao.md) |
| **ADR-008** | Idempotência e Transações Atômicas em Webhooks | Transações ACID + Deduplicação por Hash SHA-256 | Retransmissões de rede de webhooks de venda causavam risco de múltiplas baixas de estoque para o mesmo pedido. | Verificação de idempotência no cabeçalho do webhook com bloqueio pessimista (`select_for_update`). | [Ver ADR-008](design/adr-008-idempotencia-transacoes-atomicas-webhooks.md) |
| **ADR-009** | Modelagem de Anúncios e Kits de Produtos | Modelagem Relacional N:M (Composição de Kits) | Permitir que um anúncio seja composto por múltiplos itens do estoque sem complexidade recursiva desnecessária. | Tabela intermediária de composição N:M mapeando item componente e quantidade, com validação de saldo. | [Ver ADR-009](design/adr-009-tabela-n-m-anuncio-composicao-nao-composite-gof-recursivo.md) |
| **ADR-010** | Motor de Inteligência Financeira e Precificação | Engine de Precificação com Margem Garantida | Lojistas tinham prejuízos ocultos por comissões escalonadas e custos fixos em campanhas promocionais. | Serviço de projeção matemática que calcula a margem e avisa do prejuízo; o bloqueio da publicação ainda não existe (RN-11). | [Ver ADR-010](design/adr-010-motor-inteligencia-financeira-precificacao.md) |
| **ADR-011** | Estado Derivado e Status Consolidado de Anúncios | **Estado Derivado** (*Derived State*) | Uma única marca de "sincronizado" não representa um produto com vários anúncios. | Status por anúncio (`StatusSincronizacaoEnum`) e status do produto calculado a partir dos anúncios vinculados. | [Ver ADR-011](design/adr-011-padrao-estado-derivado-status-consolidado-anuncios.md) |
| **ADR-012** | Mock Lab e Modo Híbrido com Feature Flags | Service Mocking / Feature Toggle | Depender de APIs reais nos testes tornava o CI lento, instável e sujeito a limites de quota. | Módulo `mockar_dados` com chave `SIMULAR_ROTAS_MOCK=True` permitindo execução offline dos 213 testes em segundos. | [Ver ADR-012](design/adr-012-mocking-modo-hibrido-feature-flags.md) |
| **ADR-013** | Segurança Defensiva e Apresentação de Governança | Defense in Depth & Zero Trust Interno | Proteger a aplicação contra vazamento de segredos, ataques de injeção e violações de compliance da FATEC. | Adoção de Gitleaks no CI, Dependabot, auditoria pip-audit e política em 4 níveis para geração de código com IA. | [Ver ADR-013](design/adr-013-seguranca-defensiva-apresentacao-governanca.md) |
| **ADR-014** | Ergonomia Operacional e Acessibilidade | Design System Acessível (WCAG 2.1) | Proporcionar interface fluida, responsiva e legível para operadores de e-commerce em ambientes de alta carga. | Adoção de paleta com alto contraste, atalhos de teclado, estados de foco evidentes e feedback visual imediato. | [Ver ADR-014](design/adr-014-ergonomia-operacional-e-acessibilidade.md) |
| **ADR-015** | Extração de Service da View AnuncioToggleIgnorar | Domain Service Pattern / Separação de Camadas | Desacoplar regra de negócio e máquina de estados da camada web para viabilizar testes unitários isolados. | Criação do serviço de domínio especializado `AnuncioCicloService` em `services.py`. | [Ver ADR-015](design/adr-015-extrair-service-da-view-anuncio-toggle-ignorar.md) |
| **ADR-016** | Não Adoção do MVVM | Django MVT | — | Uso nativo do MVT do Django. | [Ver ADR-016](design/adr-016-nao-adocao-padrao-mvvm-django-mvt.md) |
| **ADR-017** | Padrão Adapter nos Conectores e MongoDB | **Adapter** | — | Em implantação. | [Ver ADR-017](design/adr-017-adocao-padrao-adapter-conectores-e-mongodb.md) |
| **ADR-018** | Padrão Facade sobre os Serviços | **Facade** | — | Em implantação. | [Ver ADR-018](design/adr-018-adocao-padrao-facade-orquestracao-servicos.md) |
| **ADR-019** | Não Adoção do Decorator (GoF) | Decorator GoF | — | Não aplicado; delimita o uso em Python. | [Ver ADR-019](design/adr-019-nao-adocao-padrao-decorator-gof-python.md) |
| **ADR-020** | Blindagem de Erros (antigo 013b) | Hardening / Sanitização HTTP | — | Páginas de erro sem detalhes internos. | [Ver ADR-020](design/adr-020-blindagem-erros-camada-apresentacao.md) |
| **ADR-021** | Governança de Código e IA (antigo 014b) | Diretrizes FATEC | — | Cabeçalho de atribuição de IA em cada arquivo de código. | [Ver ADR-021](design/adr-021-governanca-codigo-e-conformidade-ia.md) |
| **ADR-022** | Temas Visuais e Grid (antigo 015b) | Client-Side Storage / Grid | — | Grid na página inicial, menu responsivo e temas. | [Ver ADR-022](design/adr-022-ergonomia-operacional-temas-e-grid.md) |
| **ADR-023** | Conta de Segurança Ligada ao Usuário do Django | Extensão um para um / 2FA | — | Mantém o `auth.User`; 2FA e senha temporária em `ContaSeguranca`. | [Ver ADR-023](design/adr-023-conta-de-seguranca-ligada-ao-usuario-do-django.md) |

---

## 3. Síntese dos Padrões GoF Implementados

- **Criação / Estruturação:**
  - *Strategy Pattern* (`ADR-005`): Conectores intercambiáveis de canais.
  - *Composição / N:M* (`ADR-009`): Gestão de kits de produtos e anúncios agrupados.
- **Comportamentais:**
  - *Observer Pattern* (`ADR-006`): Notificação desacoplada de atualização de estoque via signals.
  - *Estado Derivado* (`ADR-011`, não é GoF): status do produto calculado a partir dos anúncios.
- **Resiliência e Infraestrutura:**
  - *Trava de Limite* (`ADR-007`): Bloqueio de variação anômala de preço e de zeramento em lote.
  - *Idempotent Receiver* (`ADR-008`): Deduplicação de transações em webhooks.
