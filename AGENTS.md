# Instruções para agentes

Projeto: `hub_central_marketplaces`. Toda a documentação fica em [`idd_v3.4/`](idd_v3.4/readme.md).

**Primeira leitura, sempre, inclusive em projeto novo: `idd_v3.4/projeto/makesystemagent.md`.** Ele diz onde o trabalho parou e é onde **toda alteração é registrada**. Se ainda não tiver a entrada #001, crie-a antes de qualquer outra alteração.

Depois, antes de propor ou alterar qualquer coisa, leia nesta ordem:

1. `idd_v3.4/padrao/agent_instructions_django.md` e `idd_v3.4/padrao/cabeçalho de segurança.md` (regras);
2. `idd_v3.4/projeto/project_spec.md` e `idd_v3.4/projeto/regras_de_negocio.md` (o que o sistema faz);
3. `idd_v3.4/projeto/design/readme.md` (decisões já tomadas).

**Peça confirmação antes de mudar a versão do Python ou do Django, sempre** (Seção 22.2 das regras). Não edite `idd_v3.4/padrao/`. Documento novo fica em `idd_v3.4/projeto/`, nunca na raiz (Seção 0.4 das regras). **Nenhuma alteração está concluída sem a entrada no `makesystemagent.md`.** Responda em português do Brasil.
