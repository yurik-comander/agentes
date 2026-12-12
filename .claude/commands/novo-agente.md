---
description: Cria um novo agente a partir da spec aprovada
argument-hint: <nome-do-agente>
---

Vamos criar o agente "$ARGUMENTS".

1. Leia `agents/$ARGUMENTS/spec.md`. Se não existir ou estiver incompleta, pare e me avise o que falta.
2. Verifique em `registry/agents.md` se há outro agente "em construção". Se houver, pare e me avise.
3. Proponha um plano (arquivos, schema de entrada/saída, casos de teste, tecnologia) e aguarde minha aprovação antes de escrever código.
4. Depois de aprovado: crie prompt.md, agent.py e tests/cases.yaml, usando `core/telemetry.py`.
5. Rode os testes e me mostre: casos aprovados/total, tokens e custo médio por execução.
6. Chame o subagente `revisor-de-agente` e aplique os ajustes.
7. Atualize `registry/agents.md` e o CHANGELOG. Não faça commit sem eu pedir.
