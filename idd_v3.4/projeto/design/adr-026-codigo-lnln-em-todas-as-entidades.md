# ADR 026 — Código LNLN em todas as entidades

> **Declaração de uso de IA:** este conteúdo foi produzido com auxílio de IA.

## 1. Contexto

As páginas usam UUID no endereço, que ninguém lê nem dita. Cada cadastro tinha um código diferente (SKU, número do marketplace, CNPJ) ou nenhum. O Doc ① §10.4 oferece o LNLN: 16 caracteres, com verificador contra erro de digitação. O responsável decidiu que **toda entidade que tenha ID** o recebe.

## 2. Decisão

1. **Toda tabela do projeto que tem ID tem um código LNLN.** O critério é ter ID, e não ter endereço público. Eram 24 na entrega; a baixa do pedido por SKU (ADR 027) é a 25ª:
   - **cadastros:** loja, usuário, conta de marketplace, categoria, produto, anúncio, composição do anúncio, vínculo de anúncio do cadastro legado, taxas da loja e parâmetros do canal;
   - **vendas:** pedido e item do pedido;
   - **logs e históricos:** auditoria, evento de webhook, sincronização, histórico de preço, histórico do anúncio e contador de buscas por código;
   - **configurações:** módulo da loja, tema, visibilidade do site, regra da matriz RBAC, política de acesso e segurança da conta.
2. **A chave do banco não muda.** Continua a PK inteira interna, com UUID nas rotas. `LNLNModel` só acrescenta o campo `codigo`, em vez do modelo-base com UUID do padrão.
3. **Uma busca só**, no topo do sistema. O código informa a entidade. A busca confere a permissão, o módulo e a loja de quem pede e leva à página pelo UUID. Visibilidade do site e contador de buscas não têm tela: o `DEV` vê uma ficha só de leitura.
4. SKU, número do marketplace e as buscas atuais continuam.
5. **Não há tabela única de códigos:** nenhuma entidade usa tipo reservado ou compartilhado. O sistema recusa gravar se isso mudar sem criá-la.

O código **não é autorização**. Código inexistente e código sem permissão recebem a mesma resposta.

## 3. Alternativa Descartada

- **Só no pedido:** manteria um código diferente em cada cadastro.
- **Só nas 14 entidades com `public_id`:** deixava de fora configurações e históricos, que também têm ID.
- **Trocar a chave do banco por UUID:** exigiria refazer todas as relações, sem ganho para quem usa.
- **Um campo de busca por tela:** a pessoa precisaria saber de que cadastro é o código.

## 4. Implementação

- Motor em `libs/lnln/`, copiado sem alteração; tipos em `tipos.json`, versionado e nunca editado à mão.
- `apps/core/codigos.py` (campo, gravação e `CHECK`), `busca_codigo.py` (limites), `views_codigo.py` (permissões e destinos) e `models.py` (contagem das falhas, sem o código, apagada após 90 dias).
- Migrações em pares: criar e preencher; depois, tornar único e conferido pelo banco. As demais tabelas com ID entraram em um segundo par.
- Sincronização e históricos ganharam também `public_id`, usado para abrir o registro exato.
- Comprova-se em `apps/core/test_codigos.py`.

## 5. Consequência

- **Ganho:** um formato único para citar qualquer registro, com aviso de erro de digitação.
- **Custo:** `LNLN_CHAVE` obrigatória no `.env`; 24 colunas e índices novos.
- **`bulk_create`** não gera o código: o banco recusa a gravação.
- **Fora da decisão:** tabelas do Django e de bibliotecas, que não são do projeto. O login (`auth.User`) é uma delas; o código da pessoa fica no `PerfilUsuario`.
- **Entidade nova** precisa de tipo registrado, `LNLNModel` e entrada em `ENTRADAS`. Um teste falha se faltar.

**Commit:** `bf3d408`.
