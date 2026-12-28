# ADR 023 — Conta de segurança ligada ao usuário padrão do Django

> **Declaração de uso de IA:** este conteúdo foi produzido com auxílio de IA.

## 1. Contexto

O padrão (Doc ① §16.1 e §10.4) pede um usuário customizado, com UUID e campos de conta (2FA, senha temporária, versão da sessão), criado antes da primeira migração. Este projeto nasceu com o `auth.User` e já tem migrações aplicadas e usuários gravados nos bancos da equipe.

## 2. Decisão

Manter o `auth.User` e guardar os campos de conta em `accounts.ContaSeguranca`, um para um com o usuário, criada no primeiro uso. As regras do Doc ① §16 valem por inteiro; só muda a tabela em que os campos ficam.

## 3. Alternativa Descartada

- **Trocar para `accounts.User` agora:** obrigaria toda a equipe a refazer o banco e as migrações que apontam para `auth.User`, com risco para os dados e sem ganho de segurança.
- **Pôr os campos no `PerfilUsuario`:** ele descreve papel e loja. Um usuário sem perfil, como um superusuário criado no terminal, ficaria sem 2FA.

## 4. Implementação

| Peça | Arquivo |
| :--- | :--- |
| `ContaSeguranca` e `PoliticaAcesso` | `apps/accounts/models.py` |
| Etapas do login (2FA, troca obrigatória) e expiração | `apps/accounts/middleware.py` |
| Senha temporária, revogação, avisos e auditoria | `apps/accounts/servicos.py` |
| TOTP e códigos de recuperação | `apps/accounts/totp.py`, `apps/accounts/mfa.py` |
| Argon2id com pepper | `apps/accounts/hashers.py`, `apps/accounts/pepper.py` |

Comprova-se em `apps/accounts/test_conta.py`.

## 5. Consequência

- **Ganho:** a equipe só roda `migrate`; ninguém refaz o banco.
- **Custo:** uma consulta a mais por requisição, e o identificador do usuário continua sequencial. As rotas usam o `public_id` do perfil, que não é sequencial.

**Commit:** `499f355`.
