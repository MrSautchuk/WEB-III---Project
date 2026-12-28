# ADR 025 — Configuração geral é exclusiva do DEV

> **Declaração de uso de IA:** este conteúdo foi produzido com auxílio de IA.

## 1. Contexto

A matriz RBAC é uma só para todas as lojas: ainda não existe RBAC por tenant. Uma permissão dada ao `ADMIN` vale para os administradores de todas as lojas. Se ela controlar algo geral, o `ADMIN` de uma loja altera o sistema das outras.

## 2. Decisão

Enquanto não houver RBAC por tenant, **o que vale para todas as lojas só o `DEV` altera**. O `ADMIN` altera apenas o que pertence à própria loja.

| Configuração | Alcance | Quem altera |
| :--- | :--- | :--- |
| Matriz RBAC (o `ADMIN` consulta) | Geral | `DEV` |
| Tempos do login | Geral | `DEV` |
| Visibilidade da página pública | Geral | `DEV` |
| Tema geral | Geral | `DEV` |
| Cadastro de lojas e módulos, simulação e testes | Geral | `DEV` |
| Tema, taxas, parâmetros de canais, integrações e usuários da loja | Própria loja | `ADMIN` e `DEV` |

**Nem o `DEV` consegue conceder um item geral a outro perfil**, para impedir uma atribuição por engano. A chave aparece travada na tela, o servidor recusa a gravação e um registro forçado no banco não tem efeito. Mudar isso exige alterar o código.

## 3. Alternativa Descartada

- **Deixar o `ADMIN` alterar itens gerais:** a mudança de uma loja atingiria as demais.
- **Tirar também o tema da loja do `ADMIN`:** ele é gravado por loja e não afeta as outras.

## 4. Implementação

Teto em `TETO_FUNCIONALIDADES` (`apps/accounts/rbac.py`); tema geral em `AparenciaView` (`apps/site/views.py`). Comprova-se em `apps/accounts/test_matriz.py` e `apps/site/tests.py`.

## 5. Consequência

- **Ganho:** nenhuma loja muda o sistema das outras.
- **Custo:** pedidos sobre itens gerais passam pelo `DEV`.
- **Regra para o futuro:** permissão nova sobre algo geral nasce com o teto do `DEV`. Um teste falha enquanto o alcance dela não for decidido. Rever se o RBAC por tenant for desenvolvido (DP-09).

**Commit:** `5a9aac2`.
