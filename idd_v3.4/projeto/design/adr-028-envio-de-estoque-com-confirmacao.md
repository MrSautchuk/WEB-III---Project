# ADR 028 — Envio de estoque com confirmação, nova tentativa e aviso

> **Declaração de uso de IA:** este conteúdo foi produzido com auxílio de IA.

## 1. Contexto

Depois de uma venda, o Hub precisa enviar o saldo novo aos canais; com saldo zero, é isso que encerra a venda (RN-05). O código marcava o anúncio como "Enviado" antes de falar com o canal e ignorava a recusa. Shopee, Magalu e Amazon registravam sucesso sem enviar nada. O envio ocorria com a venda ainda sendo gravada.

## 2. Decisão

1. **O envio só sai depois de a venda estar gravada.** O pedido de envio é gravado junto com ela, então não se perde se o processo cair.
2. **"Enviado" exige a confirmação do canal** ou de uma pessoa que ajustou o saldo direto nele.
3. **Falha é tentada de novo** após 1, 2, 5, 15, 30 e 60 minutos, e depois a cada hora, até o canal aceitar.
4. **O aviso vale para todos os marketplaces.** Canal sem integração de estoque não simula sucesso: vira tarefa manual, com aviso. Só conta fictícia simula.
5. **Uma linha por anúncio**, sempre com o saldo mais novo. Venda durante um envio provoca outro envio.
6. **A nova tentativa nunca publica mais do que há** no momento.

## 3. Alternativa Descartada

- **Fila com Celery ou similar:** exigiria pacote e serviço novos para uma tarefa que um comando agendado resolve.
- **Repetir na hora, dentro da requisição:** prenderia a resposta ao marketplace e não cobriria uma queda longa.
- **Pausar o anúncio quando o envio falha:** depende da mesma comunicação que falhou.
- **Só avisar, sem repetir:** deixaria para a pessoa uma falha que costuma passar sozinha.

## 4. Implementação

- `apps/anuncios/envio_estoque.py` e o modelo `EnvioEstoque`: única porta de envio após a venda.
- `manage.py reenviar_estoque`: nova tentativa. Agendado a cada minuto ou com `--continuo`.
- Tela "Estoque a confirmar" (`anuncio_envio_list`), com a permissão `marketplaces.sincronizar_manual`, e aviso no topo.
- `ESTOQUE_INTEGRADO` em cada conector: canal novo nasce como não integrado e gera aviso.
- Comprova-se em `apps/anuncios/test_envio_estoque.py`, que percorre todos os canais registrados.

## 5. Consequência

- **Ganho:** a falha deixa de parecer sucesso, e o seller sabe em que canal agir.
- **Custo:** sem o agendamento, a nova tentativa automática não ocorre; restam o aviso e o botão "Tentar agora".
- **Limite:** Shopee, Magalu e Amazon dependem de ajuste manual até terem integração. Preço e publicação nesses canais ainda são simulados.

**Commit:** `c27099d`.
