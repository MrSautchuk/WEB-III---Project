# ADR 027 — Estoque virtual por SKU e pedido retido

> **Declaração de uso de IA:** este conteúdo foi produzido com auxílio de IA.

## 1. Contexto

Dois canais podem vender a última unidade ao mesmo tempo. A RN-05 dizia que o saldo negativo era bloqueado, mas o código tinha duas baixas diferentes: uma gravava o negativo e a outra o apagava, ajustando o saldo para zero. Em nenhuma delas o seller decidia o que fazer com a venda.

## 2. Decisão

1. **O estoque real nunca fica negativo, e só ele é publicado nos canais.** O banco recusa o contrário.
2. **O estoque virtual não disponibiliza produto para venda.** Ele registra as unidades vendidas antes de o canal processar o estoque zerado, para que a venda não seja cancelada sem uma ação deliberada.
3. **Ativação em dois níveis:** o módulo `estoque_virtual` vem ligado em todas as lojas, e só o `DEV` o desliga; o SKU nasce desativado, e **cabe ao `ADMIN` da loja decidir** quais ativar. O nível do SKU permite tratar de forma diferente um produto de reposição rápida e um fora de linha.
4. **Fora da regra, o pedido fica retido** até o seller aceitar, atender com estoque real ou cancelar. Nenhuma venda é cancelada automaticamente.
5. **Entrada abate primeiro o virtual**, cobrindo os pedidos mais antigos; só o resto soma ao real.
6. **Com negativo pendente**, o SKU e a loja não desativam o recurso.
7. **Uma única baixa** para todos os canais.

O funcionamento completo está em `regras_de_negocio.md` §7.2.

## 3. Alternativa Descartada

- **Módulo desligado até o `DEV` ligar:** faria a decisão de negócio da loja depender do `DEV`.
- **Estoque virtual único para a loja:** trataria de igual modo produtos com reposição muito diferente.
- **Publicar real + virtual:** venderia de propósito o que não existe.
- **Limite de quantidade por SKU:** chegou a ser codificado e foi retirado antes da entrega. O virtual só recebe a venda que escapou antes de o canal encerrar; limitar não evitaria a venda, só a deixaria retida.
- **Cancelar a venda sem saldo:** tiraria a decisão do seller.
- **Permitir real negativo:** misturaria o saldo físico com a dívida de vendas.

## 4. Implementação

- `apps/catalogo/estoque.py`: única entrada e saída de unidades por venda, ajuste e edição do saldo.
- `apps/pedidos/services.py` (baixa), `retencao.py` (decisões) e `BaixaItemPedido`, que guarda por SKU quanto saiu do real, foi ao virtual ou está retido.
- `apps/catalogo/views_estoque_virtual.py`: tela com filtros e edição na linha.
- Permissões `catalogo.estoque_virtual` (`ADMIN` e `DEV`, com teto fixo) e `pedidos.retido_decidir` (também `SUPERVISOR`).
- Comprova-se em `apps/pedidos/test_estoque_virtual.py`.

## 5. Consequência

- **Ganho:** a venda sem saldo fica visível e depende de decisão; os dois processamentos seguem a mesma regra.
- **Custo:** o pedido retido exige atenção rápida, porque o prazo do marketplace continua correndo.
- **O Hub não avisa o marketplace:** cancelar no Hub não cancela no canal, e o cancelamento feito no canal ainda não chega ao Hub.
- **Saldo negativo anterior** é migrado para o virtual, com o SKU ativado.

- **Encerrar a venda no canal** depende do envio do saldo, tratado no ADR 028.

**Commit:** `e98640a`.
